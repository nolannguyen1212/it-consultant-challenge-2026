from collections.abc import Mapping, Sequence
from datetime import datetime

from fastapi.testclient import TestClient

from lookout.emails.extraction import EMPTY_FIELDS, ExtractedFields, ExtractorResult
from lookout.shared.market import CENTRAL_EUROPEAN_TIME
from lookout.shared.model import SupplierEmail

Record = dict[str, object]


def at(day: int, clock: str = "00:00") -> datetime:
    hour, minute = clock.split(":")
    return datetime(2026, 11, day, int(hour), int(minute), tzinfo=CENTRAL_EUROPEAN_TIME)


def iso(day: int, clock: str) -> str:
    return at(day, clock).isoformat()


def line(line_no: int, description: str, quantity: int, fulfilled_from: str, supplier_id: str | None = None) -> Record:
    record: Record = {
        "line_no": line_no,
        "sku": f"SKU-{line_no}",
        "description": description,
        "quantity": quantity,
        "unit": "pcs",
        "fulfilled_from": fulfilled_from,
    }
    if supplier_id is not None:
        record["supplier_id"] = supplier_id
    return record


def order(order_id: str, store_id: str, created: str, promised: str, lines: Sequence[Record]) -> Record:
    return {
        "order_id": order_id,
        "store_id": store_id,
        "customer": {
            "customer_id": f"C-{order_id}",
            "name": f"Customer {order_id}",
            "type": "business",
            "phone": "070-174 06 05",
        },
        "created_at": created,
        "promised_date": promised,
        "delivery_window": "08-12",
        "address": "1 Example Road",
        "lines": list(lines),
    }


def event(order_id: str, name: str, moment: str, line_no: int | None = None, **extra: str) -> Record:
    record: Record = {"order_id": order_id, "event": name, "at": moment, **extra}
    if line_no is not None:
        record["line_no"] = line_no
    return record


def booked(order_id: str, created: str, departure: str) -> Record:
    return event(order_id, "shipment_booked", created, carrier="Nordfrakt", planned_departure=departure)


def picked(order_id: str, line_no: int, reserved: str, started: str) -> list[Record]:
    return [
        event(order_id, "stock_reserved", reserved, line_no),
        event(order_id, "pick_started", started, line_no),
        event(order_id, "picked", started, line_no),
        event(order_id, "packed", started, line_no),
    ]


ORDERS: Mapping[str, list[Record]] = {
    "SE": [
        order(
            "1001",
            "SE-101",
            iso(13, "10:15"),
            "2026-11-18",
            [
                line(1, "Cement 25 kg", 50, "store"),
                line(2, "Rebar 12 mm 6 m", 20, "warehouse"),
                line(3, "Concrete mixer 140 L", 1, "supplier", "SUP-201"),
            ],
        ),
        order("1002", "SE-102", iso(13, "16:00"), "2026-11-18", [line(1, "Mineral wool 95 mm", 12, "warehouse")]),
        order("1004", "SE-104", iso(12, "09:00"), "2026-11-17", [line(1, "OSB board 12 mm", 24, "warehouse")]),
        order(
            "1006",
            "SE-102",
            iso(13, "08:00"),
            "2026-11-19",
            [line(1, "Concrete roof tile", 400, "supplier", "SUP-202")],
        ),
        order("1007", "SE-103", iso(14, "12:00"), "2026-11-20", [line(1, "Window 120x120", 4, "supplier", "SUP-203")]),
    ],
    "NO": [order("3001", "NO-301", iso(13, "09:00"), "2026-11-19", [line(1, "OSB board 12 mm", 20, "warehouse")])],
}
WAREHOUSE: Mapping[str, list[Record]] = {
    "SE": [
        *picked("1001", 1, iso(13, "10:20"), iso(16, "06:50")),
        *picked("1001", 2, iso(13, "14:00"), iso(17, "13:00")),
        *picked("1002", 1, iso(17, "10:05"), iso(17, "14:00")),
        *picked("1004", 1, iso(13, "09:00"), iso(16, "15:00")),
    ],
    "NO": picked("3001", 1, iso(17, "22:00"), iso(18, "14:00")),
}
PURCHASING: Mapping[str, list[Record]] = {
    "SE": [
        event("1001", "po_placed", iso(13, "10:30"), 3),
        event("1001", "supplier_confirmed", iso(16, "07:45"), 3, confirmed_date="2026-11-18"),
        event("1001", "goods_received", iso(18, "10:00"), 3),
        event("1006", "po_placed", iso(13, "08:20"), 1),
        event("1007", "po_placed", iso(14, "12:15"), 1),
    ],
}
CARRIER: Mapping[str, list[Record]] = {
    "SE": [
        booked("1001", iso(13, "10:40"), iso(18, "06:30")),
        event("1001", "dispatched", iso(18, "06:40")),
        event("1001", "delivered", iso(18, "09:15")),
        booked("1002", iso(13, "16:10"), iso(18, "06:30")),
        booked("1004", iso(12, "09:10"), iso(17, "06:30")),
        event("1004", "dispatched", iso(17, "09:30")),
        booked("1006", iso(13, "08:30"), iso(19, "06:30")),
        booked("1007", iso(14, "12:20"), iso(20, "06:30")),
    ],
    "NO": [booked("3001", iso(13, "09:10"), iso(19, "06:30"))],
}
EMAILS: list[Record] = [
    {
        "email_id": "email-001",
        "sender": "anna@roofform.example",
        "subject": "Your order PO-1006-1",
        "received_at": iso(16, "09:10"),
        "body": (
            "Unfortunately we are delayed at the factory,\n"
            "so the 400 roof tiles will reach your store on Friday 20 November."
        ),
    },
    {
        "email_id": "email-002",
        "sender": "sales@nordicwindow.example",
        "subject": "Your order PO-1007-1",
        "received_at": iso(16, "10:30"),
        "body": "Production is running behind. We expect to ship early next week.",
    },
]
EXTRACTIONS: Mapping[str, ExtractedFields] = {
    "email-001": ExtractedFields(
        "PO-1006-1", at(20).date(), 400, True, "so the 400 roof tiles will reach your store on Friday 20 November."
    ),
    "email-002": ExtractedFields("PO-1007-1", None, 4, False, "We expect to ship early next week."),
}


class FakeExtractor:
    def __call__(self, email: SupplierEmail) -> ExtractorResult:
        fields = EXTRACTIONS.get(email.email_id)
        return ExtractorResult("unavailable", EMPTY_FIELDS) if fields is None else ExtractorResult("ok", fields)


def post_records(client: TestClient, country: str, system: str, records: Sequence[Record]) -> dict[str, object]:
    response = client.post(f"/ingest/{country}/{system}", json={"records": list(records)})
    assert response.status_code == 200, response.text
    body: dict[str, object] = response.json()
    return body


def quarantine_reasons(result: dict[str, object]) -> list[str]:
    items = result.get("quarantined")
    assert isinstance(items, list)
    return [str(item["reason"]) for item in items if isinstance(item, dict)]


def ingest_dataset(client: TestClient) -> None:
    for country, records in ORDERS.items():
        post_records(client, country, "order-system", records)
    for system, data in (("warehouse", WAREHOUSE), ("purchasing", PURCHASING), ("carrier", CARRIER)):
        for country, records in data.items():
            post_records(client, country, system, records)
    assert client.post("/ingest/supplier-emails", json={"emails": EMAILS}).status_code == 200


def sync(client: TestClient, moment: datetime) -> None:
    response = client.post("/ingest/sync", json={"synced_to": moment.isoformat()})
    assert response.status_code == 200, response.text
