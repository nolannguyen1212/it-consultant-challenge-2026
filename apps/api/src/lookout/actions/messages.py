from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Final, Literal

from lookout.actions.plans import KeepPromise, Plan, Reschedule, SplitDelivery
from lookout.orders.timeline import OrderView
from lookout.shared.formatting import long_day, window_label
from lookout.shared.market import STORES

MessageStatus = Literal["sent", "failed"]
MAX_LISTED_ITEMS: Final = 3


@dataclass(frozen=True)
class Message:
    message_id: str
    order_id: str
    plan_id: str
    recipient: str
    body: str
    template: str
    status: MessageStatus
    created_at: datetime


def customer_message(view: OrderView, plan: Plan) -> Message | None:
    content = plan.content
    if isinstance(content, KeepPromise):
        return None
    store = STORES[view.order.store_id]
    descriptions = {line.line.line_id: line.line.description for line in view.lines}
    if isinstance(content, SplitDelivery):
        template = "split"
        body = (
            f"Hello! Your order {view.order.order_id} from {store.name} will arrive in two parts: "
            f"{items(content.deliver_now, descriptions)} on {long_day(view.order.promised_date)} "
            f"{window_label(view.order.window)}, and {items(content.deferred, descriptions)} on "
            f"{long_day(content.new_date)} {window_label(content.new_window)}. Questions? Call {store.phone}."
        )
    elif isinstance(content, Reschedule):
        template = "reschedule"
        body = (
            f"Hello! Your order {view.order.order_id} from {store.name} will arrive on "
            f"{long_day(content.new_date)} {window_label(content.new_window)} instead of "
            f"{long_day(view.order.promised_date)}. Questions? Call {store.phone}."
        )
    else:
        template = "rebook"
        body = (
            f"Hello! We could not deliver your order {view.order.order_id}. New delivery: "
            f"{long_day(content.new_date)} {window_label(content.new_window)}. Questions? Call {store.phone}."
        )
    status: MessageStatus = "sent" if view.customer.phone else "failed"
    return Message(
        f"MSG-{plan.plan_id}",
        view.order.order_id,
        plan.plan_id,
        view.customer.phone,
        body,
        template,
        status,
        plan.confirmed_at,
    )


def items(line_ids: Sequence[str], descriptions: Mapping[str, str]) -> str:
    if len(line_ids) > MAX_LISTED_ITEMS:
        return f"{len(line_ids)} items"
    return ", ".join(descriptions[line_id] for line_id in line_ids)
