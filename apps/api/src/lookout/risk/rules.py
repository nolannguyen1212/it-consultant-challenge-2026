from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Final

from lookout.orders.timeline import LineView, OrderView
from lookout.risk.flag import Flag, RuleId
from lookout.shared.formatting import day_and_time, short_day
from lookout.shared.market import MarketSettings, find_supplier, next_delivery_day
from lookout.shared.model import EventType, TimelineEvent

PICKING_EVENTS: Final[frozenset[EventType]] = frozenset({"pick_started", "picked", "packed"})


@dataclass(frozen=True)
class Resolution:
    moment: datetime
    reason: str


def evaluate(view: OrderView, settings: MarketSettings) -> list[Flag]:
    flags = [flag for line in view.lines if line.line.source == "supplier" for flag in supplier_late(view, line)]
    if view.shipment is not None:
        stock_lines = [line for line in view.lines if line.line.source != "supplier"]
        flags.extend(flag for line in stock_lines if (flag := stock_not_reserved(view, line, settings)))
        flags.extend(flag for line in stock_lines if (flag := pick_not_started(view, line, settings)))
        flags.extend(flag for flag in (not_dispatched(view),) if flag)
        flags.extend(delivery_failed(view))
    return sorted(flags, key=lambda flag: (flag.detected_at, flag.flag_id))


def make_flag(
    view: OrderView,
    rule_id: RuleId,
    target_id: str,
    detected_at: datetime,
    resolution: Resolution | None,
    reason: str,
    suggested_fix: str,
    confirmed_date: date | None = None,
    suggested_date: date | None = None,
) -> Flag:
    return Flag(
        flag_id=f"{rule_id}:{target_id}:{detected_at.isoformat()}",
        rule_id=rule_id,
        order_id=view.order.order_id,
        store_id=view.order.store_id,
        target_id=target_id,
        detected_at=detected_at,
        cleared_at=None if resolution is None else resolution.moment,
        clear_reason=None if resolution is None else resolution.reason,
        reason=reason,
        suggested_fix=suggested_fix,
        confirmed_date=confirmed_date,
        suggested_date=suggested_date,
    )


def departure(view: OrderView) -> datetime | None:
    return None if view.shipment is None else view.shipment.shipment.planned_departure


def shipment_events(view: OrderView, event_type: EventType) -> list[TimelineEvent]:
    return [event for event in view.events if event.type == event_type and event.shipment_id is not None]


def first_resolution(candidates: Sequence[tuple[Sequence[TimelineEvent], str]]) -> Resolution | None:
    resolutions = [Resolution(event.at, reason) for events, reason in candidates for event in events]
    return min(resolutions, key=lambda resolution: resolution.moment, default=None)


def deadline_flag(
    view: OrderView,
    rule_id: RuleId,
    target_id: str,
    deadline: datetime,
    resolution: Resolution | None,
    reason: str,
    suggested_fix: str,
) -> Flag | None:
    if deadline > view.as_of:
        return None
    if resolution is not None and resolution.moment <= deadline:
        return None
    return make_flag(view, rule_id, target_id, deadline, resolution, reason, suggested_fix)


def supplier_late(view: OrderView, line: LineView) -> list[Flag]:
    promised = view.order.promised_date
    planned_departure = departure(view)
    flags: list[Flag] = []
    opened: TimelineEvent | None = None

    def close(resolution: Resolution | None) -> None:
        if opened is not None and opened.confirmed_date is not None:
            flags.append(supplier_late_flag(view, line, opened, opened.confirmed_date, resolution))

    for event in line.events:
        if event.type == "goods_received":
            arrived_in_time = planned_departure is None or event.at < planned_departure
            if opened is not None and arrived_in_time:
                close(Resolution(event.at, "goods_received"))
                opened = None
            break
        if event.type != "supplier_confirmed" or event.confirmed_date is None:
            continue
        late = event.confirmed_date >= promised
        if late and opened is None:
            opened = event
        elif not late and opened is not None:
            close(Resolution(event.at, "new_confirmation"))
            opened = None
    close(None)
    return flags


def supplier_late_flag(
    view: OrderView, line: LineView, opened: TimelineEvent, confirmed_date: date, resolution: Resolution | None
) -> Flag:
    supplier = find_supplier(line.line.supplier_id)
    supplier_name = "the supplier" if supplier is None else supplier.name
    promised = view.order.promised_date
    # Goods that reach the store on the confirmed day miss that morning's truck: the line can go the day after.
    suggested = next_delivery_day(confirmed_date)
    other_lines = [str(other.line.line_no) for other in view.lines if other.line.line_id != line.line.line_id]
    move = f"move the whole delivery to {short_day(suggested)}"
    split = (
        (
            f"Split: deliver lines {', '.join(other_lines)} on {short_day(promised)} and line {line.line.line_no} on "
            f"{short_day(suggested)}, or {move}"
        )
        if other_lines
        else move.capitalize()
    )
    planned_departure = departure(view)
    truck = "the truck" if planned_departure is None else f"the {planned_departure:%H:%M} truck"
    timing = f", too late for {truck} that day" if confirmed_date == promised else ""
    return make_flag(
        view,
        "SUPPLIER_LATE",
        line.line.line_id,
        opened.at,
        resolution,
        f"Line {line.line.line_no} ({line.line.description}) confirmed by {supplier_name} for "
        f"{short_day(confirmed_date)}{timing}; promised {short_day(promised)}",
        split,
        confirmed_date,
        suggested,
    )


def stock_not_reserved(view: OrderView, line: LineView, settings: MarketSettings) -> Flag | None:
    planned_departure = departure(view)
    if planned_departure is None:
        return None
    resolution = first_resolution(
        [
            ([event for event in line.events if event.type == "stock_reserved"], "reserved"),
            (shipment_events(view, "dispatched"), "dispatched"),
        ]
    )
    return deadline_flag(
        view,
        "STOCK_NOT_RESERVED",
        line.line.line_id,
        planned_departure - timedelta(hours=settings.reserve_lead_hours),
        resolution,
        f"Line {line.line.line_no} ({line.line.description}) not reserved {settings.reserve_lead_hours} h before "
        f"departure ({day_and_time(planned_departure)})",
        "Reserve the stock today, or move it from another location",
    )


def pick_not_started(view: OrderView, line: LineView, settings: MarketSettings) -> Flag | None:
    planned_departure = departure(view)
    if planned_departure is None:
        return None
    resolution = first_resolution(
        [
            ([event for event in line.events if event.type in PICKING_EVENTS], "picking_started"),
            (shipment_events(view, "dispatched"), "dispatched"),
        ]
    )
    return deadline_flag(
        view,
        "PICK_NOT_STARTED",
        line.line.line_id,
        planned_departure - timedelta(hours=settings.pick_lead_hours),
        resolution,
        f"Line {line.line.line_no} ({line.line.description}) not being picked {settings.pick_lead_hours} h before "
        f"departure ({day_and_time(planned_departure)})",
        "Schedule picking on the next shift",
    )


def not_dispatched(view: OrderView) -> Flag | None:
    if view.shipment is None:
        return None
    shipment = view.shipment.shipment
    resolution = first_resolution(
        [
            (shipment_events(view, "dispatched"), "dispatched"),
            (shipment_events(view, "delivery_failed"), "delivery_failed"),
        ]
    )
    return deadline_flag(
        view,
        "NOT_DISPATCHED",
        shipment.shipment_id,
        shipment.dispatch_cutoff,
        resolution,
        f"Shipment {shipment.shipment_id} not dispatched by {shipment.dispatch_cutoff:%H:%M}",
        f"Contact {shipment.carrier} and give the customer a new time",
    )


def delivery_failed(view: OrderView) -> list[Flag]:
    return [
        make_flag(
            view,
            "DELIVERY_FAILED",
            event.shipment_id or "",
            event.at,
            None,
            f"Delivery failed: {event.reason or 'no reason given'}",
            "Rebook the delivery with the customer",
        )
        for event in shipment_events(view, "delivery_failed")
    ]
