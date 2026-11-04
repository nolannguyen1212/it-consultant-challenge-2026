from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from lookout.actions.plans import (
    OFFERED_PLANS,
    PLAN_ORDER,
    KeepPromise,
    Plan,
    PlanContent,
    PlanType,
    Reschedule,
    SplitDelivery,
)
from lookout.orders.timeline import OrderView
from lookout.risk.flag import Flag
from lookout.shared.market import MarketSettings

TaskStatus = Literal["open", "plan_confirmed", "resolved"]


@dataclass(frozen=True)
class Task:
    task_id: str
    view: OrderView
    flags: tuple[Flag, ...]
    plans: tuple[Plan, ...]
    status: TaskStatus

    @property
    def active_flags(self) -> tuple[Flag, ...]:
        return tuple(flag for flag in self.flags if flag.active)


def build_task(view: OrderView, flags: Sequence[Flag], plans: Sequence[Plan]) -> Task | None:
    if not flags:
        return None
    visible_plans = tuple(plan for plan in plans if plan.confirmed_at <= view.as_of)
    return Task(f"TASK-{view.order.order_id}", view, tuple(flags), visible_plans, task_status(flags, visible_plans))


def task_status(flags: Sequence[Flag], plans: Sequence[Plan]) -> TaskStatus:
    if plans:
        latest = max(plan.confirmed_at for plan in plans)
        reopened = any(flag.detected_at > latest for flag in flags)
        return "open" if reopened else "plan_confirmed"
    return "resolved" if all(not flag.active for flag in flags) else "open"


def offered_plan_types(task: Task) -> list[PlanType]:
    offered = {plan_type for flag in task.active_flags for plan_type in OFFERED_PLANS[flag.rule_id]}
    return [plan_type for plan_type in PLAN_ORDER if plan_type in offered]


def prefill(task: Task) -> PlanContent | None:
    late = next((flag for flag in task.active_flags if flag.rule_id == "SUPPLIER_LATE"), None)
    if late is None or late.confirmed_date is None:
        return None
    others = tuple(line.line.line_id for line in task.view.lines if line.line.line_id != late.target_id)
    if not others:
        return Reschedule(late.confirmed_date, task.view.order.window)
    return SplitDelivery(others, (late.target_id,), late.confirmed_date, task.view.order.window)


def validate_plan(
    task: Task, content: PlanContent, confirmed_by: str, now: datetime, settings: MarketSettings
) -> str | None:
    if content.type not in offered_plan_types(task):
        return "plan type not offered"
    if not confirmed_by.strip():
        return "confirmedBy required"
    if isinstance(content, KeepPromise):
        return None if content.note.strip() else "note required"
    if content.new_date < now.date():
        return "date in the past"
    if content.new_window not in settings.delivery_windows:
        return "unknown window"
    if isinstance(content, SplitDelivery):
        return validate_split(task, content)
    return None


def validate_split(task: Task, content: SplitDelivery) -> str | None:
    line_ids = {line.line.line_id for line in task.view.lines}
    chosen = [*content.deliver_now, *content.deferred]
    if any(line_id not in line_ids for line_id in chosen):
        return "unknown line"
    if not content.deliver_now or not content.deferred or len(set(chosen)) != len(chosen) or set(chosen) != line_ids:
        return "lines do not add up"
    return None
