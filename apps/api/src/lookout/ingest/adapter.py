import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time
from pathlib import Path
from typing import Final

from lookout.shared.market import DATA_START, SWEDEN
from lookout.shared.model import (
    Customer,
    CustomerType,
    DeliveryWindow,
    EventSource,
    EventType,
    LineSource,
    Order,
    OrderLine,
    QuarantinedRecord,
    QuarantineReason,
    Shipment,
    SourceData,
    SourceName,
    SourceRecord,
    SupplierEmail,
    TimelineEvent,
)

CUSTOMER_TYPES: Final[Mapping[str, CustomerType]] = {"business": "business", "consumer": "consumer"}
LINE_SOURCES: Final[Mapping[str, LineSource]] = {"store": "store", "warehouse": "warehouse", "supplier": "supplier"}
WINDOWS: Final[Mapping[str, DeliveryWindow]] = {
    "08-12": DeliveryWindow(time(8), time(12)),
    "12-16": DeliveryWindow(time(12), time(16)),
}
WAREHOUSE_EVENTS: Final[Mapping[str, EventType]] = {
    "stock_reserved": "stock_reserved",
    "pick_started": "pick_started",
    "picked": "picked",
    "packed": "packed",
}
PURCHASING_EVENTS: Final[Mapping[str, EventType]] = {
    "po_placed": "po_placed",
    "supplier_confirmed": "supplier_confirmed",
    "goods_received": "goods_received",
}
CARRIER_EVENTS: Final[Mapping[str, EventType]] = {
    "shipment_booked": "shipment_booked",
    "dispatched": "dispatched",
    "delivered": "delivered",
    "delivery_failed": "delivery_failed",
}
Record = Mapping[str, object]


class RecordError(Exception):
    def __init__(self, reason: QuarantineReason) -> None:
        super().__init__(reason)
        self.reason: QuarantineReason = reason


@dataclass
class Loaded:
    orders: dict[str, Order] = field(default_factory=dict)
    customers: dict[str, Customer] = field(default_factory=dict)
    shipments: dict[str, Shipment] = field(default_factory=dict)
    events: list[TimelineEvent] = field(default_factory=list)
    quarantine: list[QuarantinedRecord] = field(default_factory=list)
    records: list[SourceRecord] = field(default_factory=list)


RecordLoader = Callable[[Loaded, Record, datetime], None]


def read_source_files(seed_dir: Path) -> SourceData:
    loaded = Loaded()
    for record in read_records(seed_dir / "order-system.json"):
        load_record(loaded, "order_system", record, load_order)
    for record in read_records(seed_dir / "warehouse.json"):
        load_record(loaded, "warehouse", record, load_warehouse_event)
    for record in read_records(seed_dir / "purchasing.json"):
        load_record(loaded, "purchasing", record, load_purchasing_event)
    for record in read_records(seed_dir / "carrier.json"):
        load_record(loaded, "carrier", record, load_carrier_event)
    emails = [parse_email(path) for path in sorted((seed_dir / "supplier-emails").glob("*.txt"))]
    return SourceData(
        orders=loaded.orders,
        customers=loaded.customers,
        shipments=loaded.shipments,
        events=tuple(sorted(loaded.events, key=lambda event: (event.at, event.event_id))),
        quarantine=tuple(loaded.quarantine),
        records=tuple(loaded.records),
        emails={email.email_id: email for email in emails},
    )


def read_records(path: Path) -> list[Record]:
    return as_records(json.loads(path.read_text(encoding="utf-8")))


def as_records(value: object) -> list[Record]:
    if not isinstance(value, list):
        raise ValueError("expected a list of records")
    return [item for item in value if isinstance(item, dict)]


def load_record(loaded: Loaded, source: SourceName, record: Record, load: RecordLoader) -> None:
    try:
        moment = timestamp(record, "created_at" if source == "order_system" else "at")
        load(loaded, record, moment)
    except RecordError as error:
        moment = safe_moment(record)
        loaded.records.append(SourceRecord(source, moment, accepted=False))
        loaded.quarantine.append(
            QuarantinedRecord(source, record_key(record), error.reason, json.dumps(record), moment)
        )
        return
    loaded.records.append(SourceRecord(source, moment, accepted=True))


def record_key(record: Record) -> str:
    line_no = record.get("line_no")
    order_id = str(record.get("order_id"))
    return order_id if line_no is None else f"{order_id}-{line_no}"


def safe_moment(record: Record) -> datetime:
    for key in ("at", "created_at"):
        try:
            return timestamp(record, key)
        except RecordError:
            continue
    return DATA_START


def text(record: Record, key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or value == "":
        raise RecordError("missing_field")
    return value


def integer(record: Record, key: str) -> int:
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise RecordError("missing_field")
    return value


def timestamp(record: Record, key: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(text(record, key))
    except ValueError as error:
        raise RecordError("invalid_value") from error
    if parsed.tzinfo is None:
        raise RecordError("invalid_value")
    return parsed


def calendar_date(record: Record, key: str) -> date:
    try:
        return date.fromisoformat(text(record, key))
    except ValueError as error:
        raise RecordError("invalid_value") from error


def code[T](mapping: Mapping[str, T], value: str, reason: QuarantineReason) -> T:
    if value not in mapping:
        raise RecordError(reason)
    return mapping[value]


def make_event(
    source: EventSource,
    order_id: str,
    event_type: EventType,
    moment: datetime,
    line_id: str | None = None,
    shipment_id: str | None = None,
    confirmed_date: date | None = None,
    reason: str | None = None,
) -> TimelineEvent:
    key = f"{source}|{line_id or shipment_id or order_id}|{event_type}|{moment.isoformat()}"
    return TimelineEvent(
        event_id=f"evt-{hashlib.sha1(key.encode()).hexdigest()[:12]}",
        order_id=order_id,
        type=event_type,
        at=moment,
        source=source,
        line_id=line_id,
        shipment_id=shipment_id,
        confirmed_date=confirmed_date,
        reason=reason,
    )


def load_order(loaded: Loaded, record: Record, moment: datetime) -> None:
    order_id = text(record, "order_id")
    raw_customer = record.get("customer")
    raw_lines = record.get("lines")
    if not isinstance(raw_customer, dict) or not isinstance(raw_lines, list) or not raw_lines:
        raise RecordError("missing_field")
    customer = Customer(
        customer_id=text(raw_customer, "customer_id"),
        name=text(raw_customer, "name"),
        customer_type=code(CUSTOMER_TYPES, text(raw_customer, "type"), "invalid_value"),
        phone=text(raw_customer, "phone"),
    )
    order = Order(
        order_id=order_id,
        country=SWEDEN.country,
        store_id=text(record, "store_id"),
        customer_id=customer.customer_id,
        customer_type=customer.customer_type,
        created_at=moment,
        promised_date=calendar_date(record, "promised_date"),
        window=code(WINDOWS, text(record, "delivery_window"), "invalid_value"),
        address=text(record, "address"),
        lines=tuple(map_line(order_id, line) for line in as_records(raw_lines)),
    )
    loaded.customers[customer.customer_id] = customer
    loaded.orders[order_id] = order
    loaded.events.append(make_event("order_system", order_id, "order_created", moment))


def map_line(order_id: str, record: Record) -> OrderLine:
    line_no = integer(record, "line_no")
    source = code(LINE_SOURCES, text(record, "fulfilled_from"), "invalid_value")
    supplier_id = text(record, "supplier_id") if source == "supplier" else None
    return OrderLine(
        line_id=f"{order_id}-{line_no}",
        order_id=order_id,
        line_no=line_no,
        sku=text(record, "sku"),
        description=text(record, "description"),
        quantity=integer(record, "quantity"),
        unit=text(record, "unit"),
        source=source,
        supplier_id=supplier_id,
        purchase_order_id=f"PO-{order_id}-{line_no}" if source == "supplier" else None,
    )


def known_order(loaded: Loaded, record: Record) -> Order:
    order = loaded.orders.get(text(record, "order_id"))
    if order is None:
        raise RecordError("unknown_order")
    return order


def known_line(order: Order, record: Record) -> OrderLine:
    line_no = integer(record, "line_no")
    for line in order.lines:
        if line.line_no == line_no:
            return line
    raise RecordError("unknown_line")


def load_warehouse_event(loaded: Loaded, record: Record, moment: datetime) -> None:
    line = known_line(known_order(loaded, record), record)
    event_type = code(WAREHOUSE_EVENTS, text(record, "event"), "unknown_event")
    if line.source == "supplier":
        raise RecordError("wrong_line_type")
    loaded.events.append(make_event("warehouse", line.order_id, event_type, moment, line_id=line.line_id))


def load_purchasing_event(loaded: Loaded, record: Record, moment: datetime) -> None:
    line = known_line(known_order(loaded, record), record)
    event_type = code(PURCHASING_EVENTS, text(record, "event"), "unknown_event")
    if line.source != "supplier":
        raise RecordError("wrong_line_type")
    confirmed_date = calendar_date(record, "confirmed_date") if event_type == "supplier_confirmed" else None
    loaded.events.append(
        make_event("purchasing", line.order_id, event_type, moment, line_id=line.line_id, confirmed_date=confirmed_date)
    )


def load_carrier_event(loaded: Loaded, record: Record, moment: datetime) -> None:
    order = known_order(loaded, record)
    event_type = code(CARRIER_EVENTS, text(record, "event"), "unknown_event")
    shipment_id = f"SHP-{order.order_id}"
    if event_type == "shipment_booked":
        loaded.shipments[order.order_id] = Shipment(
            shipment_id=shipment_id,
            order_id=order.order_id,
            carrier=text(record, "carrier"),
            planned_departure=timestamp(record, "planned_departure"),
            dispatch_cutoff=datetime.combine(order.promised_date, SWEDEN.dispatch_cutoff_time, SWEDEN.utc_offset),
        )
    reason = text(record, "reason") if event_type == "delivery_failed" else None
    loaded.events.append(
        make_event("carrier", order.order_id, event_type, moment, shipment_id=shipment_id, reason=reason)
    )


def parse_email(path: Path) -> SupplierEmail:
    header_block, _, body = path.read_text(encoding="utf-8").partition("\n\n")
    headers = dict(line.split(": ", 1) for line in header_block.splitlines() if ": " in line)
    return SupplierEmail(
        email_id=path.stem,
        sender=headers.get("From", ""),
        subject=headers.get("Subject", ""),
        received_at=datetime.fromisoformat(headers["Date"]),
        body=body,
    )
