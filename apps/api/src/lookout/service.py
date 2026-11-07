from dataclasses import dataclass
from datetime import datetime

from lookout.actions.messages import Message, customer_message
from lookout.actions.plans import Plan, PlanContent, new_plan_id
from lookout.actions.repository import PlanRepository
from lookout.actions.tasks import Task, TaskStatus, build_task, validate_plan
from lookout.emails.checks import Extraction
from lookout.emails.extraction import ExtractedFields
from lookout.emails.repository import EmailRepository
from lookout.emails.review import Review, ReviewAction, ReviewStatus, confirmation_events, review_email, review_status
from lookout.ingest.source_repository import load_source_data
from lookout.kpis.overview import Overview, build_overview
from lookout.kpis.report import Kpis, compute_kpis
from lookout.orders.timeline import OrderView, Snapshot, order_views
from lookout.risk.flag import Flag
from lookout.risk.rules import evaluate
from lookout.shared.clock import Clock
from lookout.shared.database import Database
from lookout.shared.errors import InvalidRequest, NotFound
from lookout.shared.market import MARKETS
from lookout.shared.model import Country, QuarantinedRecord, SourceData, SupplierEmail


@dataclass(frozen=True)
class State:
    now: datetime
    views: dict[str, OrderView]
    flags: dict[str, list[Flag]]
    tasks: dict[str, Task]


@dataclass(frozen=True)
class OrderDetail:
    view: OrderView
    flags: tuple[Flag, ...]
    task: Task | None
    messages: tuple[Message, ...]


@dataclass(frozen=True)
class TaskDetail:
    task: Task
    messages: tuple[Message, ...]


@dataclass(frozen=True)
class EmailEntry:
    email: SupplierEmail
    extraction: Extraction
    review: Review | None
    status: ReviewStatus
    order_id: str | None


def in_scope(view: OrderView, country: Country | None, store_id: str | None) -> bool:
    return (country is None or view.order.country == country) and (store_id is None or view.order.store_id == store_id)


class Lookout:
    def __init__(self, database: Database, clock: Clock) -> None:
        self.database = database
        self.clock = clock
        self.email_repository = EmailRepository(database)
        self.plan_repository = PlanRepository(database)

    def source(self) -> SourceData:
        return load_source_data(self.database.connection())

    def now(self) -> datetime:
        return self.clock.now()

    def state(self) -> State:
        now = self.now()
        source = self.source()
        snapshot = Snapshot(source, confirmation_events(list(self.email_repository.reviews().values()), source), now)
        views = {view.order.order_id: view for view in order_views(snapshot)}
        flags = {order_id: evaluate(view, MARKETS[view.order.country]) for order_id, view in views.items()}
        plans = self.plan_repository.plans()
        tasks = {
            order_id: task
            for order_id, view in views.items()
            if (task := build_task(view, flags[order_id], [plan for plan in plans if plan.order_id == order_id]))
        }
        return State(now, views, flags, tasks)

    def messages(self, order_id: str | None = None) -> tuple[Message, ...]:
        now = self.now()
        return tuple(
            message
            for message in self.plan_repository.messages()
            if message.created_at <= now and (order_id is None or message.order_id == order_id)
        )

    def tasks(self, country: Country | None, store_id: str | None, status: TaskStatus | None) -> list[Task]:
        selected = [
            task
            for task in self.state().tasks.values()
            if in_scope(task.view, country, store_id) and (status is None or task.status == status)
        ]
        return sorted(selected, key=lambda task: (task.status != "open", task.view.order.promised_date, task.task_id))

    def task(self, order_id: str) -> TaskDetail:
        task = self.state().tasks.get(order_id)
        if task is None:
            raise NotFound(f"no task for order {order_id}")
        return TaskDetail(task, self.messages(order_id))

    def confirm_plan(self, order_id: str, content: PlanContent, confirmed_by: str) -> TaskDetail:
        state = self.state()
        task = state.tasks.get(order_id)
        if task is None:
            raise NotFound(f"no task for order {order_id}")
        error = validate_plan(task, content, confirmed_by, state.now, MARKETS[task.view.order.country])
        if error is not None:
            raise InvalidRequest(error)
        plan = Plan(new_plan_id(order_id, self.plan_repository.plans()), order_id, content, confirmed_by, state.now)
        self.plan_repository.save_plan(plan, customer_message(task.view, plan))
        return self.task(order_id)

    def orders(
        self, query: str | None, country: Country | None, store_id: str | None
    ) -> list[tuple[OrderView, tuple[Flag, ...]]]:
        state = self.state()
        needle = (query or "").strip().lower()
        return [
            (view, tuple(state.flags[order_id]))
            for order_id, view in state.views.items()
            if in_scope(view, country, store_id)
            and (not needle or needle in order_id or needle in view.customer.name.lower())
        ]

    def order(self, order_id: str) -> OrderDetail:
        state = self.state()
        view = state.views.get(order_id)
        if view is None:
            raise NotFound(f"order {order_id} not found")
        return OrderDetail(view, tuple(state.flags[order_id]), state.tasks.get(order_id), self.messages(order_id))

    def emails(self) -> list[EmailEntry]:
        now = self.now()
        source = self.source()
        extractions = self.email_repository.extractions()
        reviews = self.email_repository.reviews()
        entries = [
            email_entry(email, extractions[email.email_id], reviews.get(email.email_id), source)
            for email in source.emails.values()
            if email.received_at <= now and email.email_id in extractions
        ]
        return sorted(entries, key=lambda entry: entry.email.received_at, reverse=True)

    def email(self, email_id: str) -> EmailEntry:
        entry = next((entry for entry in self.emails() if entry.email.email_id == email_id), None)
        if entry is None:
            raise NotFound(f"email {email_id} not found")
        return entry

    def review(self, email_id: str, action: ReviewAction, fields: ExtractedFields, reviewed_by: str) -> EmailEntry:
        entry = self.email(email_id)
        review = review_email(entry.extraction, entry.review, action, fields, reviewed_by, self.now(), self.source())
        self.email_repository.save_review(review)
        return self.email(email_id)

    def quarantine(self, country: Country | None) -> list[QuarantinedRecord]:
        now = self.now()
        return [
            record
            for record in self.source().quarantine
            if record.at <= now and (country is None or record.country == country)
        ]

    def kpis(self, country: Country | None, store_id: str | None) -> Kpis:
        state = self.state()
        return compute_kpis(
            state.now,
            [view for view in state.views.values() if in_scope(view, country, store_id)],
            state.flags,
            list(state.tasks.values()),
            self.plan_repository.plans(),
            self.plan_repository.messages(),
            [record for record in self.source().records if country is None or record.country == country],
            store_id,
        )

    def overview(self, country: Country) -> Overview:
        state = self.state()
        return build_overview(
            country,
            [view for view in state.views.values() if view.order.country == country],
            state.flags,
            state.tasks,
        )


def email_entry(email: SupplierEmail, extraction: Extraction, review: Review | None, source: SourceData) -> EmailEntry:
    purchase_order_id = extraction.fields.purchase_order_id
    line = None if purchase_order_id is None else source.supplier_line(purchase_order_id)
    return EmailEntry(
        email, extraction, review, review_status(extraction, review), None if line is None else line.order_id
    )
