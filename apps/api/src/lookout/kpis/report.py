from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final, Literal

from lookout.actions.messages import Message
from lookout.actions.plans import KeepPromise, Plan
from lookout.actions.tasks import Task, TaskStatus
from lookout.orders.timeline import OrderView
from lookout.risk.flag import RULE_NAMES, Flag, RuleId
from lookout.shared.model import SourceRecord

GoNoGoStatus = Literal["met", "not_met", "not_enough_data"]
CAUGHT_EARLY_HOURS: Final = 24
CAUGHT_EARLY_THRESHOLD: Final = 0.6
DATA_QUALITY_THRESHOLD: Final = 0.98
MIN_PROBLEM_ORDERS: Final = 5


@dataclass(frozen=True)
class Ratio:
    numerator: int
    denominator: int

    @property
    def value(self) -> float | None:
        return None if self.denominator == 0 else self.numerator / self.denominator


@dataclass(frozen=True)
class RuleCount:
    rule_id: RuleId
    name: str
    active: int
    cleared: int


@dataclass(frozen=True)
class NotCaughtEarly:
    """Problem orders not caught a day early, by the rule that saw them first (None: no rule saw them)."""

    rule_id: RuleId | None
    name: str
    orders: int


@dataclass(frozen=True)
class GoNoGo:
    criterion: str
    threshold: float
    status: GoNoGoStatus


@dataclass(frozen=True)
class Kpis:
    as_of: datetime
    store_id: str | None
    on_time_complete: Ratio
    caught_day_early: Ratio
    not_caught_early: tuple[NotCaughtEarly, ...]
    flags_by_rule: tuple[RuleCount, ...]
    tasks_by_status: Mapping[TaskStatus, int]
    customers_informed: Ratio
    data_quality: Ratio
    go_no_go: tuple[GoNoGo, ...]


def window_end(view: OrderView) -> datetime:
    return datetime.combine(view.order.promised_date, view.order.window.end, view.as_of.tzinfo)


def is_due(view: OrderView) -> bool:
    return window_end(view) <= view.as_of


def is_on_time_and_complete(view: OrderView) -> bool:
    if view.shipment is None or view.shipment.delivered_at is None:
        return False
    delivered_at = view.shipment.delivered_at
    on_time = delivered_at.date() == view.order.promised_date and delivered_at <= window_end(view)
    return on_time and all(view.line_delivered(line) for line in view.lines)


def caught_early(view: OrderView, flags: Sequence[Flag]) -> bool:
    if not flags or view.shipment is None:
        return False
    first_detected = min(flag.detected_at for flag in flags)
    return first_detected <= view.shipment.shipment.planned_departure - timedelta(hours=CAUGHT_EARLY_HOURS)


def first_rule(flags: Sequence[Flag]) -> RuleId | None:
    first = min(flags, key=lambda flag: (flag.detected_at, flag.flag_id), default=None)
    return None if first is None else first.rule_id


def not_caught_early(
    problems: Sequence[OrderView], flags_by_order: Mapping[str, Sequence[Flag]]
) -> tuple[NotCaughtEarly, ...]:
    missed = Counter(
        first_rule(flags)
        for view in problems
        if not caught_early(view, flags := flags_by_order.get(view.order.order_id, []))
    )
    rules: list[RuleId | None] = [*RULE_NAMES, None]
    return tuple(
        NotCaughtEarly(rule_id, "No alert" if rule_id is None else RULE_NAMES[rule_id], missed[rule_id])
        for rule_id in rules
        if missed[rule_id]
    )


def compute_kpis(
    now: datetime,
    views: Sequence[OrderView],
    flags_by_order: Mapping[str, Sequence[Flag]],
    tasks: Sequence[Task],
    plans: Sequence[Plan],
    messages: Sequence[Message],
    records: Sequence[SourceRecord],
    store_id: str | None,
) -> Kpis:
    selected = [view for view in views if store_id is None or view.order.store_id == store_id]
    selected_ids = {view.order.order_id for view in selected}
    due = [view for view in selected if is_due(view)]
    problems = [
        view
        for view in selected
        if flags_by_order.get(view.order.order_id) or (is_due(view) and not is_on_time_and_complete(view))
    ]
    flags = [flag for order_id in selected_ids for flag in flags_by_order.get(order_id, [])]
    # A customer must be told when their promise changed (a confirmed plan other than keeping it) or was broken
    # (due, and not delivered on time and complete). Told means at least one message sent to them.
    changed = {
        plan.order_id for plan in plans if plan.confirmed_at <= now and not isinstance(plan.content, KeepPromise)
    }
    told = {message.order_id for message in messages if message.status == "sent" and message.created_at <= now}
    affected = [
        view.order.order_id
        for view in selected
        if view.order.order_id in changed or (is_due(view) and not is_on_time_and_complete(view))
    ]
    known_records = [record for record in records if record.at <= now]
    caught = Ratio(
        sum(caught_early(view, flags_by_order.get(view.order.order_id, [])) for view in problems), len(problems)
    )
    data_quality = Ratio(sum(record.accepted for record in known_records), len(known_records))
    task_counts = Counter(task.status for task in tasks if task.view.order.order_id in selected_ids)
    return Kpis(
        as_of=now,
        store_id=store_id,
        on_time_complete=Ratio(sum(map(is_on_time_and_complete, due)), len(due)),
        caught_day_early=caught,
        not_caught_early=not_caught_early(problems, flags_by_order),
        flags_by_rule=tuple(
            RuleCount(
                rule_id,
                name,
                sum(flag.active for flag in flags if flag.rule_id == rule_id),
                sum(not flag.active for flag in flags if flag.rule_id == rule_id),
            )
            for rule_id, name in RULE_NAMES.items()
        ),
        tasks_by_status={status: task_counts.get(status, 0) for status in ("open", "plan_confirmed", "resolved")},
        customers_informed=Ratio(sum(order_id in told for order_id in affected), len(affected)),
        data_quality=data_quality,
        go_no_go=(
            go_no_go(
                "Problem deliveries caught a day early",
                CAUGHT_EARLY_THRESHOLD,
                caught,
                enough_data=len(problems) >= MIN_PROBLEM_ORDERS,
            ),
            go_no_go(
                "Order data accuracy", DATA_QUALITY_THRESHOLD, data_quality, enough_data=data_quality.denominator > 0
            ),
        ),
    )


def go_no_go(criterion: str, threshold: float, ratio: Ratio, enough_data: bool) -> GoNoGo:
    value = ratio.value
    if not enough_data or value is None:
        return GoNoGo(criterion, threshold, "not_enough_data")
    return GoNoGo(criterion, threshold, "met" if value >= threshold else "not_met")
