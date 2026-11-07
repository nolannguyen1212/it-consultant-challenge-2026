import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, time
from typing import get_args

from lookout.ingest.adapter import AcceptedRecord, Batch
from lookout.shared.database import closed_value, optional_date, optional_text, parse_moment, read_snapshot
from lookout.shared.model import (
    Country,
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


@dataclass(frozen=True)
class StoredBatch:
    accepted: int
    duplicates: int
    quarantined: tuple[QuarantinedRecord, ...]


def store_batch(connection: sqlite3.Connection, batch: Batch) -> StoredBatch:
    with connection:
        accepted = sum(store_accepted(connection, record) for record in batch.accepted)
        quarantined = tuple(record for record in batch.rejected if store_rejected(connection, record))
    return StoredBatch(accepted, len(batch.accepted) - accepted, quarantined)


def store_accepted(connection: sqlite3.Connection, accepted: AcceptedRecord) -> bool:
    if accepted.customer is not None:
        connection.execute("INSERT OR IGNORE INTO customers VALUES (?, ?, ?, ?)", customer_row(accepted.customer))
    if accepted.order is not None:
        connection.execute("INSERT OR IGNORE INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", order_row(accepted.order))
        connection.executemany(
            "INSERT OR IGNORE INTO order_lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [line_row(line) for line in accepted.order.lines],
        )
    if accepted.shipment is not None:
        connection.execute("INSERT OR IGNORE INTO shipments VALUES (?, ?, ?, ?, ?)", shipment_row(accepted.shipment))
    inserted = connection.execute(
        "INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", event_row(accepted.event)
    )
    if inserted.rowcount == 0:
        return False
    connection.execute(
        "INSERT INTO source_records (country, source, at, accepted) VALUES (?, ?, ?, ?)",
        source_record_row(accepted.record),
    )
    return True


def store_rejected(connection: sqlite3.Connection, record: QuarantinedRecord) -> bool:
    inserted = connection.execute(
        "INSERT OR IGNORE INTO quarantine (country, source, record_key, reason, raw, at) VALUES (?, ?, ?, ?, ?, ?)",
        (record.country, record.source, record.record_key, record.reason, record.raw, record.at.isoformat()),
    )
    if inserted.rowcount == 0:
        return False
    connection.execute(
        "INSERT INTO source_records (country, source, at, accepted) VALUES (?, ?, ?, ?)",
        (record.country, record.source, record.at.isoformat(), 0),
    )
    return True


def store_email(connection: sqlite3.Connection, email: SupplierEmail) -> bool:
    with connection:
        inserted = connection.execute(
            "INSERT OR IGNORE INTO supplier_emails VALUES (?, ?, ?, ?, ?)",
            (email.email_id, email.sender, email.subject, email.received_at.isoformat(), email.body),
        )
    return inserted.rowcount > 0


def customer_row(customer: Customer) -> tuple[str, str, str, str]:
    return (customer.customer_id, customer.name, customer.customer_type, customer.phone)


def order_row(order: Order) -> tuple[str, str, str, str, str, str, str, str, str]:
    return (
        order.order_id,
        order.country,
        order.store_id,
        order.customer_id,
        order.created_at.isoformat(),
        order.promised_date.isoformat(),
        order.window.start.isoformat("minutes"),
        order.window.end.isoformat("minutes"),
        order.address,
    )


def line_row(line: OrderLine) -> tuple[str, str, int, str, str, int, str, str, str | None, str | None]:
    return (
        line.line_id,
        line.order_id,
        line.line_no,
        line.sku,
        line.description,
        line.quantity,
        line.unit,
        line.source,
        line.supplier_id,
        line.purchase_order_id,
    )


def shipment_row(shipment: Shipment) -> tuple[str, str, str, str, str]:
    return (
        shipment.shipment_id,
        shipment.order_id,
        shipment.carrier,
        shipment.planned_departure.isoformat(),
        shipment.dispatch_cutoff.isoformat(),
    )


def event_row(event: TimelineEvent) -> tuple[str, str, str, str, str, str | None, str | None, str | None, str | None]:
    return (
        event.event_id,
        event.order_id,
        event.type,
        event.at.isoformat(),
        event.source,
        event.line_id,
        event.shipment_id,
        None if event.confirmed_date is None else event.confirmed_date.isoformat(),
        event.reason,
    )


def source_record_row(record: SourceRecord) -> tuple[str, str, str, int]:
    return (record.country, record.source, record.at.isoformat(), int(record.accepted))


def load_source_data(connection: sqlite3.Connection) -> SourceData:
    with read_snapshot(connection):
        customers = {
            str(row[0]): Customer(str(row[0]), str(row[1]), closed_value(row[2], get_args(CustomerType)), str(row[3]))
            for row in connection.execute("SELECT customer_id, name, customer_type, phone FROM customers")
        }
        lines_by_order: dict[str, list[OrderLine]] = defaultdict(list)
        for row in connection.execute(
            "SELECT line_id, order_id, line_no, sku, description, quantity, unit, source, supplier_id, "
            "purchase_order_id FROM order_lines ORDER BY order_id, line_no"
        ):
            lines_by_order[str(row[1])].append(
                OrderLine(
                    line_id=str(row[0]),
                    order_id=str(row[1]),
                    line_no=int(row[2]),
                    sku=str(row[3]),
                    description=str(row[4]),
                    quantity=int(row[5]),
                    unit=str(row[6]),
                    source=closed_value(row[7], get_args(LineSource)),
                    supplier_id=optional_text(row[8]),
                    purchase_order_id=optional_text(row[9]),
                )
            )
        orders = {
            str(row[0]): Order(
                order_id=str(row[0]),
                country=closed_value(row[1], get_args(Country)),
                store_id=str(row[2]),
                customer_id=str(row[3]),
                customer_type=customers[str(row[3])].customer_type,
                created_at=parse_moment(row[4]),
                promised_date=date.fromisoformat(str(row[5])),
                window=DeliveryWindow(time.fromisoformat(str(row[6])), time.fromisoformat(str(row[7]))),
                address=str(row[8]),
                lines=tuple(lines_by_order[str(row[0])]),
            )
            for row in connection.execute(
                "SELECT order_id, country, store_id, customer_id, created_at, promised_date, window_start, window_end, "
                "address FROM orders ORDER BY order_id"
            )
        }
        shipments = {
            str(row[1]): Shipment(str(row[0]), str(row[1]), str(row[2]), parse_moment(row[3]), parse_moment(row[4]))
            for row in connection.execute(
                "SELECT shipment_id, order_id, carrier, planned_departure, dispatch_cutoff FROM shipments"
            )
        }
        events = tuple(
            TimelineEvent(
                event_id=str(row[0]),
                order_id=str(row[1]),
                type=closed_value(row[2], get_args(EventType)),
                at=parse_moment(row[3]),
                source=closed_value(row[4], get_args(EventSource)),
                line_id=optional_text(row[5]),
                shipment_id=optional_text(row[6]),
                confirmed_date=optional_date(row[7]),
                reason=optional_text(row[8]),
            )
            for row in connection.execute(
                "SELECT event_id, order_id, type, at, source, line_id, shipment_id, confirmed_date, reason "
                "FROM events ORDER BY at, event_id"
            )
        )
        records = tuple(
            SourceRecord(
                closed_value(row[0], get_args(Country)),
                closed_value(row[1], get_args(SourceName)),
                parse_moment(row[2]),
                bool(row[3]),
            )
            for row in connection.execute("SELECT country, source, at, accepted FROM source_records ORDER BY id")
        )
        quarantine = tuple(
            QuarantinedRecord(
                closed_value(row[0], get_args(Country)),
                closed_value(row[1], get_args(SourceName)),
                str(row[2]),
                closed_value(row[3], get_args(QuarantineReason)),
                str(row[4]),
                parse_moment(row[5]),
            )
            for row in connection.execute(
                "SELECT country, source, record_key, reason, raw, at FROM quarantine ORDER BY id"
            )
        )
        emails = {
            str(row[0]): SupplierEmail(str(row[0]), str(row[1]), str(row[2]), parse_moment(row[3]), str(row[4]))
            for row in connection.execute(
                "SELECT email_id, sender, subject, received_at, body FROM supplier_emails ORDER BY email_id"
            )
        }
        return SourceData(orders, customers, shipments, events, quarantine, records, emails)
