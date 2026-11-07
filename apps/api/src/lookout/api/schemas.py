from collections.abc import Sequence
from datetime import date, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from lookout.actions.messages import Message, MessageStatus
from lookout.actions.plans import KeepPromise, Plan, PlanContent, PlanType, SplitDelivery, checklist
from lookout.actions.tasks import Task, TaskStatus, offered_plan_types, prefill
from lookout.emails.checks import CheckName
from lookout.emails.extraction import AiStatus
from lookout.emails.review import Decision, ReviewStatus
from lookout.kpis.overview import Overview, StoreOverview
from lookout.kpis.report import GoNoGoStatus, Kpis, Ratio
from lookout.orders.timeline import LineStatus, OrderStatus, OrderView, ShipmentStatus
from lookout.risk.flag import RULE_NAMES, Flag, RuleId
from lookout.service import EmailEntry, OrderDetail, TaskDetail
from lookout.shared.clock import ClockMode
from lookout.shared.errors import ErrorCode
from lookout.shared.market import MarketSettings, Store, Supplier, stores_in, window_code
from lookout.shared.model import (
    Country,
    CustomerType,
    EventSource,
    EventType,
    LineSource,
    QuarantinedRecord,
    QuarantineReason,
    SourceName,
    TimelineEvent,
)


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, frozen=True)


class ErrorDetail(Schema):
    code: ErrorCode
    message: str


class ErrorBody(Schema):
    error: ErrorDetail


class StatusSchema(Schema):
    now: datetime | None
    clock: ClockMode


class StoreSchema(Schema):
    store_id: str
    country: Country
    name: str
    city: str

    @classmethod
    def of(cls, store: Store) -> Self:
        return cls(store_id=store.store_id, country=store.country, name=store.name, city=store.city)


class MarketSchema(Schema):
    country: Country
    name: str
    stores: list[StoreSchema]

    @classmethod
    def of(cls, market: MarketSettings) -> Self:
        stores = [StoreSchema.of(store) for store in stores_in(market.country)]
        return cls(country=market.country, name=market.name, stores=stores)


class SupplierSchema(Schema):
    supplier_id: str
    name: str
    email: str

    @classmethod
    def of(cls, supplier: Supplier) -> Self:
        return cls(supplier_id=supplier.supplier_id, name=supplier.name, email=supplier.mail_address)


class FlagSchema(Schema):
    flag_id: str
    rule_id: RuleId
    rule_name: str
    order_id: str
    target: str
    detected_at: datetime
    cleared_at: datetime | None
    clear_reason: str | None
    active: bool
    reason: str
    suggested_fix: str

    @classmethod
    def of(cls, flag: Flag) -> Self:
        return cls(
            flag_id=flag.flag_id,
            rule_id=flag.rule_id,
            rule_name=RULE_NAMES[flag.rule_id],
            order_id=flag.order_id,
            target=flag.target_id,
            detected_at=flag.detected_at,
            cleared_at=flag.cleared_at,
            clear_reason=flag.clear_reason,
            active=flag.active,
            reason=flag.reason,
            suggested_fix=flag.suggested_fix,
        )


class EventSchema(Schema):
    event_id: str
    type: EventType
    at: datetime
    source: EventSource
    line_id: str | None
    shipment_id: str | None
    confirmed_date: date | None
    email_id: str | None
    reason: str | None

    @classmethod
    def of(cls, event: TimelineEvent) -> Self:
        return cls(
            event_id=event.event_id,
            type=event.type,
            at=event.at,
            source=event.source,
            line_id=event.line_id,
            shipment_id=event.shipment_id,
            confirmed_date=event.confirmed_date,
            email_id=event.email_id,
            reason=event.reason,
        )


class CustomerSchema(Schema):
    customer_id: str
    name: str
    type: CustomerType
    phone: str


class ShipmentSchema(Schema):
    shipment_id: str
    carrier: str
    planned_departure: datetime
    dispatch_cutoff: datetime
    status: ShipmentStatus


class LineSchema(Schema):
    line_id: str
    line_no: int
    description: str
    quantity: int
    unit: str
    source: LineSource
    supplier_id: str | None
    status: LineStatus
    ready: bool
    supplier_date: date | None


class MessageSchema(Schema):
    message_id: str
    order_id: str
    plan_id: str
    recipient: str
    body: str
    template: str
    status: MessageStatus
    created_at: datetime

    @classmethod
    def of(cls, message: Message) -> Self:
        return cls(
            message_id=message.message_id,
            order_id=message.order_id,
            plan_id=message.plan_id,
            recipient=message.recipient,
            body=message.body,
            template=message.template,
            status=message.status,
            created_at=message.created_at,
        )

    @classmethod
    def all(cls, messages: Sequence[Message]) -> list[Self]:
        return [cls.of(message) for message in messages]


class OrderSummarySchema(Schema):
    order_id: str
    country: Country
    store_id: str
    customer_name: str
    promised_date: date
    delivery_window: str
    status: OrderStatus
    at_risk: bool

    @classmethod
    def of(cls, view: OrderView, flags: Sequence[Flag]) -> Self:
        return cls(
            order_id=view.order.order_id,
            country=view.order.country,
            store_id=view.order.store_id,
            customer_name=view.customer.name,
            promised_date=view.order.promised_date,
            delivery_window=window_code(view.order.window),
            status=view.status,
            at_risk=any(flag.active for flag in flags),
        )


class OrderSchema(OrderSummarySchema):
    address: str
    customer: CustomerSchema
    shipment: ShipmentSchema | None
    lines: list[LineSchema]
    events: list[EventSchema]
    flags: list[FlagSchema]
    as_of: datetime

    @classmethod
    def of(cls, view: OrderView, flags: Sequence[Flag]) -> Self:
        shipment = view.shipment
        summary = OrderSummarySchema.of(view, flags)
        return cls(
            **summary.model_dump(),
            address=view.order.address,
            customer=CustomerSchema(
                customer_id=view.customer.customer_id,
                name=view.customer.name,
                type=view.customer.customer_type,
                phone=view.customer.phone,
            ),
            shipment=None
            if shipment is None
            else ShipmentSchema(
                shipment_id=shipment.shipment.shipment_id,
                carrier=shipment.shipment.carrier,
                planned_departure=shipment.shipment.planned_departure,
                dispatch_cutoff=shipment.shipment.dispatch_cutoff,
                status=shipment.status,
            ),
            lines=[
                LineSchema(
                    line_id=line.line.line_id,
                    line_no=line.line.line_no,
                    description=line.line.description,
                    quantity=line.line.quantity,
                    unit=line.line.unit,
                    source=line.line.source,
                    supplier_id=line.line.supplier_id,
                    status=line.status,
                    ready=line.ready,
                    supplier_date=line.supplier_date,
                )
                for line in view.lines
            ],
            events=[EventSchema.of(event) for event in view.events],
            flags=[FlagSchema.of(flag) for flag in flags],
            as_of=view.as_of,
        )


class OrderDetailSchema(OrderSchema):
    task_status: TaskStatus | None
    messages: list[MessageSchema]

    @classmethod
    def of_detail(cls, detail: OrderDetail) -> Self:
        return cls(
            **OrderSchema.of(detail.view, detail.flags).model_dump(),
            task_status=None if detail.task is None else detail.task.status,
            messages=MessageSchema.all(detail.messages),
        )


class PlanContentSchema(Schema):
    type: PlanType
    new_date: date | None = None
    new_window: str | None = None
    deliver_now: list[str] | None = None
    deferred: list[str] | None = None
    note: str | None = None

    @classmethod
    def of(cls, content: PlanContent) -> Self:
        if isinstance(content, KeepPromise):
            return cls(type=content.type, note=content.note)
        window = window_code(content.new_window)
        if isinstance(content, SplitDelivery):
            return cls(
                type=content.type,
                new_date=content.new_date,
                new_window=window,
                deliver_now=list(content.deliver_now),
                deferred=list(content.deferred),
            )
        return cls(type=content.type, new_date=content.new_date, new_window=window)


class PlanSchema(Schema):
    plan_id: str
    content: PlanContentSchema
    confirmed_by: str
    confirmed_at: datetime
    checklist: str

    @classmethod
    def of(cls, plan: Plan, view: OrderView) -> Self:
        return cls(
            plan_id=plan.plan_id,
            content=PlanContentSchema.of(plan.content),
            confirmed_by=plan.confirmed_by,
            confirmed_at=plan.confirmed_at,
            checklist=checklist(view, plan.content),
        )


class TaskSummarySchema(Schema):
    task_id: str
    order_id: str
    country: Country
    store_id: str
    customer_name: str
    promised_date: date
    delivery_window: str
    status: TaskStatus
    rules: list[str]
    reason: str
    detected_at: datetime

    @classmethod
    def of(cls, task: Task) -> Self:
        headline = task.active_flags[0] if task.active_flags else task.flags[0]
        return cls(
            task_id=task.task_id,
            order_id=task.view.order.order_id,
            country=task.view.order.country,
            store_id=task.view.order.store_id,
            customer_name=task.view.customer.name,
            promised_date=task.view.order.promised_date,
            delivery_window=window_code(task.view.order.window),
            status=task.status,
            rules=sorted({RULE_NAMES[flag.rule_id] for flag in task.flags}),
            reason=headline.reason,
            detected_at=min(flag.detected_at for flag in task.flags),
        )


class TaskSchema(TaskSummarySchema):
    order: OrderSchema
    offered_plans: list[PlanType]
    prefill: PlanContentSchema | None
    plans: list[PlanSchema]
    messages: list[MessageSchema]

    @classmethod
    def of_detail(cls, detail: TaskDetail) -> Self:
        task = detail.task
        suggestion = prefill(task)
        return cls(
            **TaskSummarySchema.of(task).model_dump(),
            order=OrderSchema.of(task.view, task.flags),
            offered_plans=offered_plan_types(task),
            prefill=None if suggestion is None else PlanContentSchema.of(suggestion),
            plans=[PlanSchema.of(plan, task.view) for plan in task.plans],
            messages=MessageSchema.all(detail.messages),
        )


class ExtractionSchema(Schema):
    purchase_order_id: str | None
    delivery_date: date | None
    quantity: int | None
    date_is_explicit: bool
    evidence: str | None


class CheckSchema(Schema):
    check: CheckName
    passed: bool


class ReviewSchema(Schema):
    decision: Decision
    purchase_order_id: str | None
    delivery_date: date | None
    quantity: int | None
    reviewed_by: str
    reviewed_at: datetime


class EmailSchema(Schema):
    email_id: str
    sender: str
    subject: str
    received_at: datetime
    body: str
    status: ReviewStatus
    ai_status: AiStatus
    extraction: ExtractionSchema
    checks: list[CheckSchema]
    order_id: str | None
    review: ReviewSchema | None

    @classmethod
    def of(cls, entry: EmailEntry) -> Self:
        fields = entry.extraction.fields
        review = entry.review
        return cls(
            email_id=entry.email.email_id,
            sender=entry.email.sender,
            subject=entry.email.subject,
            received_at=entry.email.received_at,
            body=entry.email.body,
            status=entry.status,
            ai_status=entry.extraction.ai_status,
            extraction=ExtractionSchema(
                purchase_order_id=fields.purchase_order_id,
                delivery_date=fields.delivery_date,
                quantity=fields.quantity,
                date_is_explicit=fields.date_is_explicit,
                evidence=fields.evidence,
            ),
            checks=[CheckSchema(check=check.name, passed=check.passed) for check in entry.extraction.checks],
            order_id=entry.order_id,
            review=None
            if review is None
            else ReviewSchema(
                decision=review.decision,
                purchase_order_id=review.purchase_order_id,
                delivery_date=review.delivery_date,
                quantity=review.quantity,
                reviewed_by=review.reviewed_by,
                reviewed_at=review.reviewed_at,
            ),
        )


class QuarantineSchema(Schema):
    country: Country
    source: SourceName
    record_key: str
    reason: QuarantineReason
    raw: str
    at: datetime

    @classmethod
    def of(cls, record: QuarantinedRecord) -> Self:
        return cls(
            country=record.country,
            source=record.source,
            record_key=record.record_key,
            reason=record.reason,
            raw=record.raw,
            at=record.at,
        )


class RatioSchema(Schema):
    value: float | None
    numerator: int
    denominator: int

    @classmethod
    def of(cls, ratio: Ratio) -> Self:
        return cls(value=ratio.value, numerator=ratio.numerator, denominator=ratio.denominator)


class RuleCountSchema(Schema):
    rule_id: RuleId
    name: str
    active: int
    cleared: int


class NotCaughtEarlySchema(Schema):
    rule_id: RuleId | None
    name: str
    orders: int


class GoNoGoSchema(Schema):
    criterion: str
    threshold: float
    status: GoNoGoStatus


class TasksByStatusSchema(Schema):
    open: int
    plan_confirmed: int
    resolved: int


class KpisSchema(Schema):
    as_of: datetime
    store_id: str | None
    on_time_complete: RatioSchema
    caught_day_early: RatioSchema
    not_caught_early: list[NotCaughtEarlySchema]
    flags_by_rule: list[RuleCountSchema]
    tasks_by_status: TasksByStatusSchema
    customers_informed: RatioSchema
    data_quality: RatioSchema
    go_no_go: list[GoNoGoSchema]

    @classmethod
    def of(cls, kpis: Kpis) -> Self:
        return cls(
            as_of=kpis.as_of,
            store_id=kpis.store_id,
            on_time_complete=RatioSchema.of(kpis.on_time_complete),
            caught_day_early=RatioSchema.of(kpis.caught_day_early),
            not_caught_early=[
                NotCaughtEarlySchema(rule_id=item.rule_id, name=item.name, orders=item.orders)
                for item in kpis.not_caught_early
            ],
            flags_by_rule=[
                RuleCountSchema(rule_id=count.rule_id, name=count.name, active=count.active, cleared=count.cleared)
                for count in kpis.flags_by_rule
            ],
            tasks_by_status=TasksByStatusSchema(
                open=kpis.tasks_by_status["open"],
                plan_confirmed=kpis.tasks_by_status["plan_confirmed"],
                resolved=kpis.tasks_by_status["resolved"],
            ),
            customers_informed=RatioSchema.of(kpis.customers_informed),
            data_quality=RatioSchema.of(kpis.data_quality),
            go_no_go=[
                GoNoGoSchema(criterion=item.criterion, threshold=item.threshold, status=item.status)
                for item in kpis.go_no_go
            ],
        )


class StoreOverviewSchema(Schema):
    store: StoreSchema
    open_tasks: int
    at_risk_orders: int
    on_time_complete: RatioSchema
    next_at_risk: list[OrderSummarySchema]

    @classmethod
    def of(cls, item: StoreOverview) -> Self:
        return cls(
            store=StoreSchema.of(item.store),
            open_tasks=item.open_tasks,
            at_risk_orders=item.at_risk_orders,
            on_time_complete=RatioSchema.of(item.on_time_complete),
            next_at_risk=[OrderSummarySchema.of(view, flags) for view, flags in item.next_at_risk],
        )


class OverviewSchema(Schema):
    country: Country
    stores: list[StoreOverviewSchema]
    latest_alerts: list[FlagSchema]

    @classmethod
    def of(cls, overview: Overview) -> Self:
        return cls(
            country=overview.country,
            stores=[StoreOverviewSchema.of(item) for item in overview.stores],
            latest_alerts=[FlagSchema.of(flag) for flag in overview.latest_alerts],
        )
