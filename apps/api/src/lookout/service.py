import sqlite3
from dataclasses import dataclass
from datetime import datetime

from lookout.actions.messages import customer_message
from lookout.actions.plans import Plan, PlanContent, new_plan_id
from lookout.actions.repository import PlanRepository
from lookout.actions.tasks import Task, build_task, validate_plan
from lookout.emails.checks import Extraction, extract
from lookout.emails.extraction import ExtractedFields, Extractor
from lookout.emails.repository import EmailRepository
from lookout.emails.review import Review, ReviewAction, ReviewStatus, confirmation_events, review_email, review_status
from lookout.ingest.source_repository import load_source_data
from lookout.kpis.report import Kpis, compute_kpis
from lookout.orders.clock import DEMO_START, ClockRepository, validate_clock_move
from lookout.orders.timeline import OrderView, Snapshot, order_views
from lookout.risk.flag import Flag
from lookout.risk.rules import evaluate
from lookout.shared.market import SWEDEN, MarketSettings
from lookout.shared.model import SourceData, SupplierEmail


@dataclass(frozen=True)
class DemoState:
    now: datetime
    views: dict[str, OrderView]
    flags: dict[str, list[Flag]]
    tasks: dict[str, Task]


@dataclass(frozen=True)
class EmailEntry:
    email: SupplierEmail
    extraction: Extraction
    review: Review | None
    status: ReviewStatus


def reset_demo(connection: sqlite3.Connection) -> None:
    PlanRepository(connection).clear()
    EmailRepository(connection).clear()
    ClockRepository(connection).reset(DEMO_START)


class Lookout:
    def __init__(self, connection: sqlite3.Connection, extractor: Extractor, settings: MarketSettings = SWEDEN) -> None:
        self.connection = connection
        self.clock = ClockRepository(connection)
        self.email_repository = EmailRepository(connection)
        self.plan_repository = PlanRepository(connection)
        self.extractor = extractor
        self.settings = settings

    @property
    def source(self) -> SourceData:
        return load_source_data(self.connection)

    def now(self) -> datetime:
        return self.clock.now(DEMO_START)

    def state(self) -> DemoState:
        now = self.now()
        source = self.source
        snapshot = Snapshot(source, confirmation_events(list(self.email_repository.reviews().values()), source), now)
        views = {view.order.order_id: view for view in order_views(snapshot)}
        flags = {order_id: evaluate(view, self.settings) for order_id, view in views.items()}
        plans = self.plan_repository.plans()
        tasks = {
            order_id: task
            for order_id, view in views.items()
            if (task := build_task(view, flags[order_id], [plan for plan in plans if plan.order_id == order_id]))
        }
        return DemoState(now, views, flags, tasks)

    def set_clock(self, target: datetime) -> str | None:
        error = validate_clock_move(self.now(), target)
        if error is not None:
            return error
        self.clock.set_now(target)
        self.extract_new_emails(target)
        return None

    def reset(self) -> None:
        reset_demo(self.connection)
        self.extract_new_emails(DEMO_START)

    def extract_new_emails(self, now: datetime) -> None:
        extracted = self.email_repository.extractions()
        source = self.source
        for email in source.emails.values():
            if email.received_at <= now and email.email_id not in extracted:
                self.email_repository.save_extraction(extract(email, source, self.extractor))

    def emails(self) -> list[EmailEntry]:
        now = self.now()
        extractions = self.email_repository.extractions()
        reviews = self.email_repository.reviews()
        entries = [
            EmailEntry(
                email,
                extractions[email.email_id],
                reviews.get(email.email_id),
                review_status(extractions[email.email_id], reviews.get(email.email_id)),
            )
            for email in self.source.emails.values()
            if email.received_at <= now and email.email_id in extractions
        ]
        return sorted(entries, key=lambda entry: entry.email.received_at, reverse=True)

    def review(self, email_id: str, action: ReviewAction, fields: ExtractedFields, reviewed_by: str) -> Review | str:
        extraction = self.email_repository.extractions().get(email_id)
        if extraction is None:
            return "not_found"
        outcome = review_email(
            extraction,
            self.email_repository.reviews().get(email_id),
            action,
            fields,
            reviewed_by,
            self.now(),
            self.source,
        )
        if isinstance(outcome, Review):
            self.email_repository.save_review(outcome)
        return outcome

    def confirm_plan(self, order_id: str, content: PlanContent, confirmed_by: str) -> Plan | str:
        state = self.state()
        task = state.tasks.get(order_id)
        if task is None:
            return "not_found"
        error = validate_plan(task, content, confirmed_by, state.now, self.settings)
        if error is not None:
            return error
        plan = Plan(new_plan_id(order_id, self.plan_repository.plans()), order_id, content, confirmed_by, state.now)
        self.plan_repository.save_plan(plan, customer_message(task.view, plan))
        return plan

    def kpis(self, store_id: str | None) -> Kpis:
        state = self.state()
        return compute_kpis(
            state.now,
            list(state.views.values()),
            state.flags,
            list(state.tasks.values()),
            self.plan_repository.plans(),
            self.plan_repository.messages(),
            self.source.records,
            store_id,
        )
