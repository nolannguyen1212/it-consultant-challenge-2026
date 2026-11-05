import argparse
import json
import random
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Final, Literal

SEED: Final = 20261116
SEED_DIR: Final = Path(__file__).resolve().parent
LOCAL_OFFSET: Final = timezone(timedelta(hours=1))
PLANNED_DEPARTURE: Final = time(6, 30)
STORE_CITIES: Final = {"SE-101": "Uppsala", "SE-102": "Vasteras", "SE-103": "Orebro", "SE-104": "Norrkoping"}
CARRIERS: Final = ("Nordfrakt", "Roadline")
BACKGROUND_ORDERS: Final = range(1101, 1111)
FulfilledFrom = Literal["store", "warehouse", "supplier"]
WindowCode = Literal["08-12", "12-16"]
CustomerType = Literal["business", "consumer"]
Record = dict[str, object]


@dataclass(frozen=True)
class Product:
    sku: str
    description: str
    unit: str
    fulfilled_from: FulfilledFrom
    supplier_id: str | None
    min_quantity: int
    max_quantity: int


PRODUCTS: Final = {
    product.sku: product
    for product in (
        Product("10001", "Cement 25 kg", "bag", "store", None, 10, 60),
        Product("10002", "Rebar 12 mm 6 m", "pcs", "warehouse", None, 10, 40),
        Product("10003", "Concrete mixer 140 L", "pcs", "supplier", "SUP-201", 1, 1),
        Product("10004", "Plasterboard 13 mm", "pcs", "store", None, 10, 60),
        Product("10005", "Timber stud 45x95 3.6 m", "pcs", "store", None, 20, 80),
        Product("10006", "Mineral wool 95 mm", "pack", "warehouse", None, 4, 20),
        Product("10007", "OSB board 12 mm", "pcs", "warehouse", None, 10, 40),
        Product("10008", "Concrete roof tile", "pcs", "supplier", "SUP-202", 200, 600),
        Product("10009", "Window 120x120", "pcs", "supplier", "SUP-203", 1, 6),
        Product("10010", "Wood screws 5x80, box of 500", "box", "store", None, 1, 6),
        Product("10011", "Tile adhesive 15 kg", "bag", "store", None, 2, 10),
        Product("10012", "Decking board 28x120", "pcs", "warehouse", None, 20, 80),
    )
}


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    customer_type: CustomerType


@dataclass(frozen=True)
class Line:
    line_no: int
    sku: str
    quantity: int
    events: tuple[tuple[str, datetime], ...] = ()
    confirmations: tuple[tuple[datetime, date], ...] = ()


@dataclass(frozen=True)
class OrderSpec:
    order_id: str
    store_id: str
    customer: Customer
    created_at: datetime
    promised_date: date
    window: WindowCode
    address: str
    lines: tuple[Line, ...]
    carrier: str
    carrier_events: tuple[tuple[str, datetime], ...]
    failure_reason: str | None = None


def at(day: int, clock: str) -> datetime:
    hour, minute = clock.split(":")
    return datetime(2026, 11, day, int(hour), int(minute), tzinfo=LOCAL_OFFSET)


def nov(day: int) -> date:
    return date(2026, 11, day)


def picking(
    reserved: datetime, pick_started: datetime, picked: datetime, packed: datetime
) -> tuple[tuple[str, datetime], ...]:
    return (("stock_reserved", reserved), ("pick_started", pick_started), ("picked", picked), ("packed", packed))


def delivered(booked: datetime, dispatched: datetime, delivered_at: datetime) -> tuple[tuple[str, datetime], ...]:
    return (("shipment_booked", booked), ("dispatched", dispatched), ("delivered", delivered_at))


def scenario_orders() -> list[OrderSpec]:
    return [
        OrderSpec(
            "1001",
            "SE-101",
            Customer("C-1001", "Berglund Groundworks Ltd", "business"),
            at(13, "10:15"),
            nov(18),
            "08-12",
            "14 Example Road, Uppsala",
            (
                Line(1, "10001", 50, picking(at(13, "10:20"), at(16, "06:50"), at(16, "07:10"), at(16, "07:25"))),
                Line(2, "10002", 20, picking(at(13, "14:00"), at(17, "13:00"), at(17, "13:40"), at(17, "14:00"))),
                Line(
                    3,
                    "10003",
                    1,
                    (("po_placed", at(13, "10:30")), ("goods_received", at(19, "10:00"))),
                    ((at(16, "07:45"), nov(19)),),
                ),
            ),
            "Nordfrakt",
            delivered(at(13, "10:40"), at(18, "06:40"), at(18, "09:15")),
        ),
        OrderSpec(
            "1002",
            "SE-102",
            Customer("C-1002", "Karin Holm", "consumer"),
            at(13, "16:00"),
            nov(18),
            "12-16",
            "3 Sample Street, Vasteras",
            (
                Line(1, "10006", 12, picking(at(17, "10:05"), at(17, "14:00"), at(17, "14:45"), at(17, "15:00"))),
                Line(2, "10010", 2, picking(at(13, "16:05"), at(17, "16:00"), at(17, "16:20"), at(17, "16:30"))),
            ),
            "Roadline",
            delivered(at(13, "16:10"), at(18, "06:45"), at(18, "13:20")),
        ),
        OrderSpec(
            "1003",
            "SE-103",
            Customer("C-1003", "Dahl Carpentry Ltd", "business"),
            at(12, "11:00"),
            nov(17),
            "08-12",
            "22 Test Avenue, Orebro",
            (
                Line(1, "10004", 40, picking(at(12, "11:05"), at(16, "20:10"), at(16, "21:00"), at(16, "21:15"))),
                Line(2, "10005", 60, picking(at(12, "11:05"), at(16, "20:10"), at(16, "21:10"), at(16, "21:20"))),
            ),
            "Nordfrakt",
            delivered(at(12, "11:10"), at(17, "06:50"), at(17, "08:40")),
        ),
        OrderSpec(
            "1004",
            "SE-104",
            Customer("C-1004", "Strand Contractors Ltd", "business"),
            at(12, "09:00"),
            nov(17),
            "08-12",
            "8 Fiction Street, Norrkoping",
            (Line(1, "10007", 24, picking(at(13, "09:00"), at(16, "15:00"), at(16, "15:50"), at(16, "16:10"))),),
            "Roadline",
            delivered(at(12, "09:10"), at(17, "09:30"), at(17, "12:40")),
        ),
        OrderSpec(
            "1005",
            "SE-101",
            Customer("C-1005", "Per Lund", "consumer"),
            at(11, "14:00"),
            nov(16),
            "08-12",
            "5 Made-up Lane, Uppsala",
            (Line(1, "10012", 30, picking(at(12, "09:00"), at(15, "14:00"), at(15, "14:50"), at(15, "15:10"))),),
            "Nordfrakt",
            (
                ("shipment_booked", at(11, "14:10")),
                ("dispatched", at(16, "06:35")),
                ("delivery_failed", at(16, "11:20")),
            ),
            failure_reason="Nobody on site to receive the delivery",
        ),
        OrderSpec(
            "1006",
            "SE-102",
            Customer("C-1006", "Oak Property Services Ltd", "business"),
            at(13, "08:00"),
            nov(19),
            "08-12",
            "31 Example Road, Vasteras",
            (
                Line(1, "10008", 400, (("po_placed", at(13, "08:20")), ("goods_received", at(20, "10:00")))),
                Line(2, "10005", 30, picking(at(13, "08:05"), at(18, "15:00"), at(18, "15:40"), at(18, "15:55"))),
            ),
            "Roadline",
            delivered(at(13, "08:30"), at(19, "06:40"), at(19, "10:00")),
        ),
        OrderSpec(
            "1007",
            "SE-103",
            Customer("C-1007", "Sara Nystrom", "consumer"),
            at(14, "12:00"),
            nov(20),
            "12-16",
            "17 Sample Street, Orebro",
            (Line(1, "10009", 4, (("po_placed", at(14, "12:15")), ("goods_received", at(19, "15:00")))),),
            "Nordfrakt",
            delivered(at(14, "12:20"), at(20, "06:45"), at(20, "13:30")),
        ),
    ]


BACKGROUND_CUSTOMERS: Final = (
    Customer("C-2001", "Ahlstrom Builders Ltd", "business"),
    Customer("C-2002", "Bergkvist Renovation Ltd", "business"),
    Customer("C-2003", "Forsberg Roofing Ltd", "business"),
    Customer("C-2004", "Hedlund Painting Ltd", "business"),
    Customer("C-2005", "Lena Wallin", "consumer"),
    Customer("C-2006", "Johan Sjoberg", "consumer"),
)
STREETS: Final = ("Example Road", "Sample Street", "Test Avenue", "Fiction Street", "Model Way")
CREATED_TIMES: Final = ("08:15", "09:40", "11:05", "13:30", "15:20")
PICK_TIMES: Final = ("15:00", "15:30", "16:00", "16:30", "17:00")
DISPATCH_TIMES: Final = ("06:35", "06:40", "06:45", "06:50", "06:55")


def local(day: date, clock: str) -> datetime:
    hour, minute = clock.split(":")
    return datetime.combine(day, time(int(hour), int(minute)), LOCAL_OFFSET)


def background_line(rng: random.Random, line_no: int, product: Product, created_at: datetime, promised: date) -> Line:
    quantity = rng.randint(product.min_quantity, product.max_quantity)
    if product.fulfilled_from == "supplier":
        confirmed = promised - timedelta(days=rng.choice((1, 2)))
        return Line(
            line_no,
            product.sku,
            quantity,
            (("po_placed", created_at + timedelta(minutes=20)), ("goods_received", local(confirmed, "11:00"))),
            ((local(created_at.date() + timedelta(days=1), "10:00"), confirmed),),
        )
    reserved = (
        created_at + timedelta(minutes=5)
        if product.fulfilled_from == "store"
        else local(created_at.date() + timedelta(days=1), "09:00")
    )
    pick_started = local(promised - timedelta(days=1), rng.choice(PICK_TIMES))
    return Line(
        line_no,
        product.sku,
        quantity,
        picking(reserved, pick_started, pick_started + timedelta(minutes=40), pick_started + timedelta(minutes=55)),
    )


def background_orders(rng: random.Random) -> list[OrderSpec]:
    orders: list[OrderSpec] = []
    for order_number in BACKGROUND_ORDERS:
        store_id = rng.choice(sorted(STORE_CITIES))
        promised = nov(rng.randint(16, 20))
        window: WindowCode = rng.choice(("08-12", "12-16"))
        created_at = local(promised - timedelta(days=rng.randint(3, 5)), rng.choice(CREATED_TIMES))
        skus = rng.sample(sorted(PRODUCTS), rng.randint(1, 3))
        lines = tuple(
            background_line(rng, index + 1, PRODUCTS[sku], created_at, promised) for index, sku in enumerate(skus)
        )
        window_start = local(promised, "08:00" if window == "08-12" else "12:00")
        orders.append(
            OrderSpec(
                str(order_number),
                store_id,
                rng.choice(BACKGROUND_CUSTOMERS),
                created_at,
                promised,
                window,
                f"{rng.randint(1, 60)} {rng.choice(STREETS)}, {STORE_CITIES[store_id]}",
                lines,
                CARRIERS[order_number % 2],
                delivered(
                    created_at + timedelta(minutes=10),
                    local(promised, rng.choice(DISPATCH_TIMES)),
                    window_start + timedelta(minutes=5 * rng.randint(6, 42)),
                ),
            )
        )
    return orders


@dataclass
class SourceFiles:
    orders: list[Record]
    warehouse: list[Record]
    purchasing: list[Record]
    carrier: list[Record]


def order_record(spec: OrderSpec, phone: str) -> Record:
    lines: list[Record] = []
    for line in spec.lines:
        product = PRODUCTS[line.sku]
        record: Record = {
            "line_no": line.line_no,
            "sku": line.sku,
            "description": product.description,
            "quantity": line.quantity,
            "unit": product.unit,
            "fulfilled_from": product.fulfilled_from,
        }
        if product.supplier_id is not None:
            record["supplier_id"] = product.supplier_id
        lines.append(record)
    return {
        "order_id": spec.order_id,
        "store_id": spec.store_id,
        "customer": {
            "customer_id": spec.customer.customer_id,
            "name": spec.customer.name,
            "type": spec.customer.customer_type,
            "phone": phone,
        },
        "created_at": spec.created_at.isoformat(),
        "promised_date": spec.promised_date.isoformat(),
        "delivery_window": spec.window,
        "address": spec.address,
        "lines": lines,
    }


def add_order(files: SourceFiles, spec: OrderSpec, phones: dict[str, str]) -> None:
    phone = phones.setdefault(spec.customer.customer_id, f"070-174 06 {5 + len(phones):02d}")
    files.orders.append(order_record(spec, phone))
    for line in spec.lines:
        target = files.purchasing if PRODUCTS[line.sku].fulfilled_from == "supplier" else files.warehouse
        target.extend(
            {"order_id": spec.order_id, "line_no": line.line_no, "event": event, "at": moment.isoformat()}
            for event, moment in line.events
        )
        files.purchasing.extend(
            {
                "order_id": spec.order_id,
                "line_no": line.line_no,
                "event": "supplier_confirmed",
                "at": received.isoformat(),
                "confirmed_date": confirmed.isoformat(),
            }
            for received, confirmed in line.confirmations
        )
    departure = datetime.combine(spec.promised_date, PLANNED_DEPARTURE, LOCAL_OFFSET)
    for event, moment in spec.carrier_events:
        record: Record = {"order_id": spec.order_id, "event": event, "at": moment.isoformat()}
        if event == "shipment_booked":
            record.update({"carrier": spec.carrier, "planned_departure": departure.isoformat()})
        if event == "delivery_failed":
            record["reason"] = spec.failure_reason
        files.carrier.append(record)


def add_invalid_records(files: SourceFiles) -> None:
    files.warehouse.append(
        {"order_id": "9999", "line_no": 1, "event": "stock_reserved", "at": at(16, "09:00").isoformat()}
    )
    files.carrier.append({"order_id": "1101", "event": "returned_to_sender", "at": at(16, "09:00").isoformat()})


EMAILS: Final = {
    "email-001": """From: anna@roofform.example
Date: 2026-11-16T09:10:00+01:00
Subject: Your order PO-1006-1

Hello,

Thank you for your order (your reference PO-1006-1). Unfortunately we are delayed at the factory,
so the 400 roof tiles will reach your store on Friday 20 November in the morning.

We apologise for the delay.

Best regards,
Anna, Roofform Ltd
""",
    "email-002": """From: sales@nordicwindow.example
Date: 2026-11-16T10:30:00+01:00
Subject: Your order PO-1007-1

Hello,

Regarding your order PO-1007-1 (4 windows 120x120): production is running
behind. We expect to ship early next week and will confirm the exact date
as soon as we can.

Best regards,
Nordic Window Supply
""",
}
RECORDED_EXTRACTIONS: Final = {
    "email-001": {
        "purchaseOrderId": "PO-1006-1",
        "deliveryDate": "2026-11-20",
        "quantity": 400,
        "dateIsExplicit": True,
        "evidence": "so the 400 roof tiles will reach your store on Friday 20 November in the morning.",
    },
    "email-002": {
        "purchaseOrderId": "PO-1007-1",
        "deliveryDate": None,
        "quantity": 4,
        "dateIsExplicit": False,
        "evidence": "We expect to ship early next week",
    },
}
EXPECTED_RESULTS: Final = {
    "flags": [
        {
            "orderId": "1001",
            "ruleId": "SUPPLIER_LATE",
            "target": "1001-3",
            "raised": "2026-11-16T07:45:00+01:00",
            "cleared": None,
        },
        {
            "orderId": "1002",
            "ruleId": "STOCK_NOT_RESERVED",
            "target": "1002-1",
            "raised": "2026-11-17T06:30:00+01:00",
            "cleared": "2026-11-17T10:05:00+01:00",
        },
        {
            "orderId": "1003",
            "ruleId": "PICK_NOT_STARTED",
            "target": "1003-1",
            "raised": "2026-11-16T18:30:00+01:00",
            "cleared": "2026-11-16T20:10:00+01:00",
        },
        {
            "orderId": "1003",
            "ruleId": "PICK_NOT_STARTED",
            "target": "1003-2",
            "raised": "2026-11-16T18:30:00+01:00",
            "cleared": "2026-11-16T20:10:00+01:00",
        },
        {
            "orderId": "1004",
            "ruleId": "NOT_DISPATCHED",
            "target": "SHP-1004",
            "raised": "2026-11-17T07:00:00+01:00",
            "cleared": "2026-11-17T09:30:00+01:00",
        },
        {
            "orderId": "1005",
            "ruleId": "DELIVERY_FAILED",
            "target": "SHP-1005",
            "raised": "2026-11-16T11:20:00+01:00",
            "cleared": None,
        },
    ],
    "flagsAfterApproval": [
        {"orderId": "1006", "ruleId": "SUPPLIER_LATE", "target": "1006-1", "emailId": "email-001"},
    ],
    "reviewStatus": {"email-001": "ready_to_approve", "email-002": "needs_manual_entry"},
    "quarantine": [
        {"source": "warehouse", "reason": "unknown_order"},
        {"source": "carrier", "reason": "unknown_event"},
    ],
}


def to_json(value: object) -> str:
    return json.dumps(value, indent=2) + "\n"


def build_files() -> dict[str, str]:
    rng = random.Random(SEED)
    files = SourceFiles([], [], [], [])
    phones: dict[str, str] = {}
    for spec in [*scenario_orders(), *background_orders(rng)]:
        add_order(files, spec, phones)
    add_invalid_records(files)
    outputs = {
        "order-system.json": to_json(files.orders),
        "warehouse.json": to_json(sorted(files.warehouse, key=lambda record: str(record["at"]))),
        "purchasing.json": to_json(sorted(files.purchasing, key=lambda record: str(record["at"]))),
        "carrier.json": to_json(sorted(files.carrier, key=lambda record: str(record["at"]))),
        "recorded-extractions.json": to_json(RECORDED_EXTRACTIONS),
        "expected-results.json": to_json(EXPECTED_RESULTS),
    }
    outputs.update({f"supplier-emails/{email_id}.txt": text for email_id, text in EMAILS.items()})
    return outputs


def write_seed(target: Path) -> None:
    for relative_path, content in build_files().items():
        path = target / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def stale_files(target: Path) -> list[str]:
    return [
        relative_path
        for relative_path, content in build_files().items()
        if not (target / relative_path).exists() or (target / relative_path).read_text(encoding="utf-8") != content
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the simulated source system files.")
    parser.add_argument("--check", action="store_true", help="fail if the committed files differ from the generator")
    if parser.parse_args().check:
        stale = stale_files(SEED_DIR)
        if stale:
            sys.exit(f"Seed files are out of date: {', '.join(stale)}. Run make generate-seed.")
        print("Seed files are up to date")
        return
    write_seed(SEED_DIR)
    print(f"Seed files written to {SEED_DIR}")


if __name__ == "__main__":
    main()
