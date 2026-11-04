from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Final, Literal

from lookout.orders.timeline import OrderView
from lookout.risk.flag import RuleId
from lookout.shared.formatting import short_day, window_label
from lookout.shared.model import DeliveryWindow

PlanType = Literal["split_delivery", "reschedule", "rebook", "keep_promise"]
OFFERED_PLANS: Final[Mapping[RuleId, frozenset[PlanType]]] = {
    "SUPPLIER_LATE": frozenset({"split_delivery", "reschedule"}),
    "STOCK_NOT_RESERVED": frozenset({"split_delivery", "reschedule", "keep_promise"}),
    "PICK_NOT_STARTED": frozenset({"split_delivery", "reschedule", "keep_promise"}),
    "NOT_DISPATCHED": frozenset({"reschedule", "rebook", "keep_promise"}),
    "DELIVERY_FAILED": frozenset({"reschedule", "rebook"}),
}
PLAN_ORDER: Final[tuple[PlanType, ...]] = ("split_delivery", "reschedule", "rebook", "keep_promise")


@dataclass(frozen=True)
class SplitDelivery:
    deliver_now: tuple[str, ...]
    deferred: tuple[str, ...]
    new_date: date
    new_window: DeliveryWindow
    type: Literal["split_delivery"] = "split_delivery"


@dataclass(frozen=True)
class Reschedule:
    new_date: date
    new_window: DeliveryWindow
    type: Literal["reschedule"] = "reschedule"


@dataclass(frozen=True)
class Rebook:
    new_date: date
    new_window: DeliveryWindow
    type: Literal["rebook"] = "rebook"


@dataclass(frozen=True)
class KeepPromise:
    note: str
    type: Literal["keep_promise"] = "keep_promise"


PlanContent = SplitDelivery | Reschedule | Rebook | KeepPromise


@dataclass(frozen=True)
class Plan:
    plan_id: str
    order_id: str
    content: PlanContent
    confirmed_by: str
    confirmed_at: datetime


def new_plan_id(order_id: str, existing: Sequence[Plan]) -> str:
    return f"PLAN-{order_id}-{len([plan for plan in existing if plan.order_id == order_id]) + 1}"


def checklist(view: OrderView, content: PlanContent) -> str:
    shipment_id = "the shipment" if view.shipment is None else view.shipment.shipment.shipment_id
    carrier = "the carrier" if view.shipment is None else view.shipment.shipment.carrier
    if isinstance(content, SplitDelivery):
        return (
            f"Book a second shipment for lines {', '.join(content.deferred)} on {short_day(content.new_date)} "
            f"{window_label(content.new_window)}; keep shipment {shipment_id} for lines "
            f"{', '.join(content.deliver_now)}"
        )
    if isinstance(content, Reschedule):
        return f"Move shipment {shipment_id} to {short_day(content.new_date)} {window_label(content.new_window)}"
    if isinstance(content, Rebook):
        return (
            f"Book a new delivery for shipment {shipment_id} on {short_day(content.new_date)} "
            f"{window_label(content.new_window)} with {carrier}"
        )
    return "No change needed"
