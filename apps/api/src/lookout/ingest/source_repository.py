import sqlite3
from collections import defaultdict
from datetime import date, time
from typing import Final, get_args

from lookout.shared.database import closed_value, optional_date, optional_text, parse_moment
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

SOURCE_TABLES: Final = (
    "supplier_emails",
    "quarantine",
    "source_records",
    "events",
    "shipments",
    "order_lines",
    "orders",
    "customers",
)


def save_source_data(connection: sqlite3.Connection, data: SourceData) -> None:
    with connection:
        for table in SOURCE_TABLES:
            connection.execute(f"DELETE FROM {table}")
        connection.executemany(
            "INSERT INTO customers VALUES (?, ?, ?, ?)",
            [(c.customer_id, c.name, c.customer_type, c.phone) for c in data.customers.values()],
        )
        connection.executemany(
            "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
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
                for order in data.orders.values()
            ],
        )
        connection.executemany(
            "INSERT INTO order_lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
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
                for order in data.orders.values()
                for line in order.lines
            ],
        )
        connection.executemany(
            "INSERT INTO shipments VALUES (?, ?, ?, ?, ?)",
            [
                (
                    shipment.shipment_id,
                    shipment.order_id,
                    shipment.carrier,
                    shipment.planned_departure.isoformat(),
                    shipment.dispatch_cutoff.isoformat(),
                )
                for shipment in data.shipments.values()
            ],
        )
        connection.executemany(
            "INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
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
                for event in data.events
            ],
        )
        connection.executemany(
            "INSERT INTO source_records (source, at, accepted) VALUES (?, ?, ?)",
            [(record.source, record.at.isoformat(), int(record.accepted)) for record in data.records],
        )
        connection.executemany(
            "INSERT INTO quarantine (source, record_key, reason, raw, at) VALUES (?, ?, ?, ?, ?)",
            [(q.source, q.record_key, q.reason, q.raw, q.at.isoformat()) for q in data.quarantine],
        )
        connection.executemany(
            "INSERT INTO supplier_emails VALUES (?, ?, ?, ?, ?)",
            [(e.email_id, e.sender, e.subject, e.received_at.isoformat(), e.body) for e in data.emails.values()],
        )


def load_source_data(connection: sqlite3.Connection) -> SourceData:
    customers = {
        str(row[0]): Customer(str(row[0]), str(row[1]), closed_value(row[2], get_args(CustomerType)), str(row[3]))
        for row in connection.execute("SELECT customer_id, name, customer_type, phone FROM customers")
    }
    lines_by_order: dict[str, list[OrderLine]] = defaultdict(list)
    for row in connection.execute(
        "SELECT line_id, order_id, line_no, sku, description, quantity, unit, source, supplier_id, purchase_order_id "
        "FROM order_lines ORDER BY order_id, line_no"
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
            country=str(row[1]),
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
        SourceRecord(closed_value(row[0], get_args(SourceName)), parse_moment(row[1]), bool(row[2]))
        for row in connection.execute("SELECT source, at, accepted FROM source_records ORDER BY id")
    )
    quarantine = tuple(
        QuarantinedRecord(
            closed_value(row[0], get_args(SourceName)),
            str(row[1]),
            closed_value(row[2], get_args(QuarantineReason)),
            str(row[3]),
            parse_moment(row[4]),
        )
        for row in connection.execute("SELECT source, record_key, reason, raw, at FROM quarantine ORDER BY id")
    )
    emails = {
        str(row[0]): SupplierEmail(str(row[0]), str(row[1]), str(row[2]), parse_moment(row[3]), str(row[4]))
        for row in connection.execute(
            "SELECT email_id, sender, subject, received_at, body FROM supplier_emails ORDER BY email_id"
        )
    }
    return SourceData(orders, customers, shipments, events, quarantine, records, emails)
