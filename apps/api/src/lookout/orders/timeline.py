from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Final, Literal

from lookout.shared.model import Customer, EventType, Order, OrderLine, Shipment, SourceData, TimelineEvent

LineStatus = Literal["waiting", "reserved", "picking", "picked", "packed", "ordered", "confirmed", "received"]
ShipmentStatus = Literal["booked", "dispatched", "delivered", "failed"]
OrderStatus = Literal["created", "in_progress", "ready", "dispatched", "partly_delivered", "delivered", "failed"]
STOCK_PROGRESS: Final[Mapping[EventType, LineStatus]] = {
    "stock_reserved": "reserved",
    "pick_started": "picking",
    "picked": "picked",
    "packed": "packed",
}
SUPPLIER_PROGRESS: Final[Mapping[EventType, LineStatus]] = {
    "po_placed": "ordered",
    "supplier_confirmed": "confirmed",
    "goods_received": "received",
}
LINE_STATUS_RANK: Final[Mapping[LineStatus, int]] = {
    "waiting": 0,
    "reserved": 1,
    "picking": 2,
    "picked": 3,
    "packed": 4,
    "ordered": 0,
    "confirmed": 1,
    "received": 2,
}
SHIPMENT_PROGRESS: Final[Mapping[EventType, ShipmentStatus]] = {
    "shipment_booked": "booked",
    "dispatched": "dispatched",
    "delivered": "delivered",
    "delivery_failed": "failed",
}


@dataclass(frozen=True)
class Snapshot:
    source: SourceData
    email_confirmations: tuple[TimelineEvent, ...]
    now: datetime


@dataclass(frozen=True)
class LineView:
    line: OrderLine
    status: LineStatus
    ready_at: datetime | None
    supplier_date: date | None
    events: tuple[TimelineEvent, ...]

    @property
    def ready(self) -> bool:
        return self.ready_at is not None


@dataclass(frozen=True)
class ShipmentView:
    shipment: Shipment
    status: ShipmentStatus
    dispatched_at: datetime | None
    delivered_at: datetime | None


@dataclass(frozen=True)
class OrderView:
    order: Order
    customer: Customer
    shipment: ShipmentView | None
    lines: tuple[LineView, ...]
    events: tuple[TimelineEvent, ...]
    status: OrderStatus
    as_of: datetime

    def line_delivered(self, line: LineView) -> bool:
        return is_line_delivered(line, self.shipment)


def order_views(snapshot: Snapshot) -> list[OrderView]:
    events_by_order = known_events_by_order(snapshot)
    return [
        build_view(snapshot, order, events_by_order.get(order.order_id, []))
        for order in sorted(snapshot.source.orders.values(), key=lambda order: order.order_id)
        if order.created_at <= snapshot.now
    ]


def order_view(snapshot: Snapshot, order_id: str) -> OrderView | None:
    order = snapshot.source.orders.get(order_id)
    if order is None or order.created_at > snapshot.now:
        return None
    return build_view(snapshot, order, known_events_by_order(snapshot).get(order_id, []))


def known_events_by_order(snapshot: Snapshot) -> dict[str, list[TimelineEvent]]:
    grouped: dict[str, list[TimelineEvent]] = defaultdict(list)
    for event in [*snapshot.source.events, *snapshot.email_confirmations]:
        if event.at <= snapshot.now:
            grouped[event.order_id].append(event)
    return grouped


def build_view(snapshot: Snapshot, order: Order, events: Sequence[TimelineEvent]) -> OrderView:
    ordered_events = tuple(sorted(events, key=lambda event: (event.at, event.event_id)))
    shipment = snapshot.source.shipments.get(order.order_id)
    shipment_view = None if shipment is None else build_shipment_view(shipment, ordered_events)
    lines = tuple(build_line_view(line, ordered_events) for line in order.lines)
    return OrderView(
        order=order,
        customer=snapshot.source.customers[order.customer_id],
        shipment=shipment_view,
        lines=lines,
        events=ordered_events,
        status=order_status(lines, shipment_view),
        as_of=snapshot.now,
    )


def build_line_view(line: OrderLine, events: Sequence[TimelineEvent]) -> LineView:
    line_events = tuple(event for event in events if event.line_id == line.line_id)
    progress = SUPPLIER_PROGRESS if line.source == "supplier" else STOCK_PROGRESS
    ready_status: LineStatus = "received" if line.source == "supplier" else "packed"
    status: LineStatus = "ordered" if line.source == "supplier" else "waiting"
    ready_at: datetime | None = None
    supplier_date: date | None = None
    for event in line_events:
        reached = progress.get(event.type)
        if reached is not None and LINE_STATUS_RANK[reached] > LINE_STATUS_RANK[status]:
            status = reached
        if reached == ready_status and ready_at is None:
            ready_at = event.at
        if event.type == "supplier_confirmed":
            supplier_date = event.confirmed_date
    return LineView(line, status, ready_at, supplier_date, line_events)


def build_shipment_view(shipment: Shipment, events: Sequence[TimelineEvent]) -> ShipmentView:
    status: ShipmentStatus = "booked"
    dispatched_at: datetime | None = None
    delivered_at: datetime | None = None
    for event in events:
        if event.shipment_id != shipment.shipment_id or event.type not in SHIPMENT_PROGRESS:
            continue
        status = SHIPMENT_PROGRESS[event.type]
        if event.type == "dispatched":
            dispatched_at = event.at
        if event.type == "delivered":
            delivered_at = event.at
    return ShipmentView(shipment, status, dispatched_at, delivered_at)


def is_line_delivered(line: LineView, shipment: ShipmentView | None) -> bool:
    if shipment is None or shipment.status != "delivered" or shipment.dispatched_at is None:
        return False
    return line.ready_at is not None and line.ready_at < shipment.dispatched_at


def order_status(lines: Sequence[LineView], shipment: ShipmentView | None) -> OrderStatus:
    if shipment is not None and shipment.status == "failed":
        return "failed"
    if shipment is not None and shipment.status == "delivered":
        delivered = all(is_line_delivered(line, shipment) for line in lines)
        return "delivered" if delivered else "partly_delivered"
    if shipment is not None and shipment.status == "dispatched":
        return "dispatched"
    if all(line.ready for line in lines):
        return "ready"
    if any(LINE_STATUS_RANK[line.status] > 0 for line in lines):
        return "in_progress"
    return "created"
