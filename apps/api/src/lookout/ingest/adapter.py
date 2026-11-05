import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Final

from lookout.shared.market import DELIVERY_WINDOWS, STORES, MarketSettings
from lookout.shared.model import (
    Customer,
    CustomerType,
    EventSource,
    EventType,
    LineSource,
    Order,
    OrderLine,
    QuarantinedRecord,
    QuarantineReason,
    Shipment,
    SourceName,
    SourceRecord,
    TimelineEvent,
)

CUSTOMER_TYPES: Final[Mapping[str, CustomerType]] = {"business": "business", "consumer": "consumer"}
LINE_SOURCES: Final[Mapping[str, LineSource]] = {"store": "store", "warehouse": "warehouse", "supplier": "supplier"}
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


@dataclass(frozen=True)
class AcceptedRecord:
    record: SourceRecord
    event: TimelineEvent
    order: Order | None = None
    customer: Customer | None = None
    shipment: Shipment | None = None


@dataclass
class Batch:
    accepted: list[AcceptedRecord] = field(default_factory=list)
    rejected: list[QuarantinedRecord] = field(default_factory=list)


RecordReader = Callable[[Record, datetime], AcceptedRecord]


class CountryAdapter:
    def __init__(self, market: MarketSettings, known_orders: Mapping[str, Order], received_at: datetime) -> None:
        self.market = market
        self.known_orders = dict(known_orders)
        self.received_at = received_at

    def read(self, source: SourceName, records: Sequence[Record]) -> Batch:
        readers: Mapping[SourceName, RecordReader] = {
            "order_system": self.read_order,
            "warehouse": self.read_warehouse_event,
            "purchasing": self.read_purchasing_event,
            "carrier": self.read_carrier_event,
        }
        batch = Batch()
        for record in records:
            try:
                moment = timestamp(record, "created_at" if source == "order_system" else "at")
                accepted = readers[source](record, moment)
            except RecordError as error:
                moment = self.safe_moment(record)
                batch.rejected.append(
                    QuarantinedRecord(
                        self.market.country, source, record_key(record), error.reason, json.dumps(record), moment
                    )
                )
                continue
            if accepted.order is not None:
                self.known_orders[accepted.order.order_id] = accepted.order
            batch.accepted.append(accepted)
        return batch

    def safe_moment(self, record: Record) -> datetime:
        for key in ("at", "created_at"):
            try:
                return timestamp(record, key)
            except RecordError:
                continue
        return self.received_at

    def source_record(self, source: SourceName, moment: datetime) -> SourceRecord:
        return SourceRecord(self.market.country, source, moment, accepted=True)

    def read_order(self, record: Record, moment: datetime) -> AcceptedRecord:
        order_id = text(record, "order_id")
        store_id = text(record, "store_id")
        store = STORES.get(store_id)
        if store is None or store.country != self.market.country:
            raise RecordError("unknown_store")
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
            country=self.market.country,
            store_id=store_id,
            customer_id=customer.customer_id,
            customer_type=customer.customer_type,
            created_at=moment,
            promised_date=calendar_date(record, "promised_date"),
            window=code(DELIVERY_WINDOWS, text(record, "delivery_window"), "invalid_value"),
            address=text(record, "address"),
            lines=tuple(map_line(order_id, line) for line in as_records(raw_lines)),
        )
        event = make_event("order_system", order_id, "order_created", moment)
        return AcceptedRecord(self.source_record("order_system", moment), event, order=order, customer=customer)

    def known_order(self, record: Record) -> Order:
        order = self.known_orders.get(text(record, "order_id"))
        if order is None or order.country != self.market.country:
            raise RecordError("unknown_order")
        return order

    def read_warehouse_event(self, record: Record, moment: datetime) -> AcceptedRecord:
        line = known_line(self.known_order(record), record)
        event_type = code(WAREHOUSE_EVENTS, text(record, "event"), "unknown_event")
        if line.source == "supplier":
            raise RecordError("wrong_line_type")
        event = make_event("warehouse", line.order_id, event_type, moment, line_id=line.line_id)
        return AcceptedRecord(self.source_record("warehouse", moment), event)

    def read_purchasing_event(self, record: Record, moment: datetime) -> AcceptedRecord:
        line = known_line(self.known_order(record), record)
        event_type = code(PURCHASING_EVENTS, text(record, "event"), "unknown_event")
        if line.source != "supplier":
            raise RecordError("wrong_line_type")
        confirmed_date = calendar_date(record, "confirmed_date") if event_type == "supplier_confirmed" else None
        event = make_event(
            "purchasing", line.order_id, event_type, moment, line_id=line.line_id, confirmed_date=confirmed_date
        )
        return AcceptedRecord(self.source_record("purchasing", moment), event)

    def read_carrier_event(self, record: Record, moment: datetime) -> AcceptedRecord:
        order = self.known_order(record)
        event_type = code(CARRIER_EVENTS, text(record, "event"), "unknown_event")
        shipment_id = f"SHP-{order.order_id}"
        shipment = None
        if event_type == "shipment_booked":
            shipment = Shipment(
                shipment_id=shipment_id,
                order_id=order.order_id,
                carrier=text(record, "carrier"),
                planned_departure=timestamp(record, "planned_departure"),
                dispatch_cutoff=datetime.combine(
                    order.promised_date, self.market.dispatch_cutoff_time, self.market.utc_offset
                ),
            )
        reason = text(record, "reason") if event_type == "delivery_failed" else None
        event = make_event("carrier", order.order_id, event_type, moment, shipment_id=shipment_id, reason=reason)
        return AcceptedRecord(self.source_record("carrier", moment), event, shipment=shipment)


def as_records(value: object) -> list[Record]:
    if not isinstance(value, list):
        raise RecordError("missing_field")
    return [item for item in value if isinstance(item, dict)]


def record_key(record: Record) -> str:
    line_no = record.get("line_no")
    order_id = str(record.get("order_id"))
    return order_id if line_no is None else f"{order_id}-{line_no}"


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


def code[K: str, T](mapping: Mapping[K, T], value: str, reason: QuarantineReason) -> T:
    for key, item in mapping.items():
        if key == value:
            return item
    raise RecordError(reason)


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


def known_line(order: Order, record: Record) -> OrderLine:
    line_no = integer(record, "line_no")
    for line in order.lines:
        if line.line_no == line_no:
            return line
    raise RecordError("unknown_line")
