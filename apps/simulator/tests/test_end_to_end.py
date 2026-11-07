from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from lookout.api.app import create_app
from lookout.emails.extraction import EMPTY_FIELDS, ExtractedFields, ExtractorResult
from lookout.shared.config import Config, load_config
from lookout.shared.database import connect, migrate
from lookout.shared.model import SupplierEmail

from simulator.client import LookoutClient
from simulator.player import Player
from simulator.position import PositionStore
from simulator.scenario.build import build_scenario
from simulator.scenario.catalog import at

ANSWERS = {
    "email-001": ExtractedFields(
        "PO-1006-1",
        date(2026, 11, 20),
        400,
        True,
        "so the 400 roof tiles will reach your store on Friday 20 November in the morning.",
    ),
    "email-002": ExtractedFields("PO-1007-1", None, 4, False, "We expect to ship early next week"),
}
EXPECTED_FLAGS = {
    ("1001", "SUPPLIER_LATE", "1001-3", at(16, "07:45"), None),
    ("1002", "STOCK_NOT_RESERVED", "1002-1", at(17, "06:30"), at(17, "10:05")),
    ("1003", "PICK_NOT_STARTED", "1003-1", at(16, "18:30"), at(16, "20:10")),
    ("1003", "PICK_NOT_STARTED", "1003-2", at(16, "18:30"), at(16, "20:10")),
    ("1004", "NOT_DISPATCHED", "SHP-1004", at(17, "07:00"), at(17, "09:30")),
    ("1005", "DELIVERY_FAILED", "SHP-1005", at(16, "11:20"), None),
    ("1006", "SUPPLIER_LATE", "1006-1", at(16, "12:00"), None),
    ("1007", "NOT_DISPATCHED", "SHP-1007", at(20, "07:00"), None),
    ("2002", "DELIVERY_FAILED", "SHP-2002", at(17, "10:40"), None),
    ("3001", "STOCK_NOT_RESERVED", "3001-1", at(17, "18:30"), at(17, "22:00")),
}


class ScenarioExtractor:
    def __call__(self, email: SupplierEmail) -> ExtractorResult:
        fields = ANSWERS.get(email.email_id)
        return ExtractorResult("unavailable", EMPTY_FIELDS) if fields is None else ExtractorResult("ok", fields)


@pytest.fixture
def api(tmp_path: Path) -> Iterator[TestClient]:
    base = load_config()
    config = Config(tmp_path / "lookout.db", base.migrations_dir, "source", "", base.llm_base_url, base.llm_model)
    migrate(connect(config.database_path), config.migrations_dir)
    with TestClient(create_app(config, ScenarioExtractor())) as client:
        yield client


def flags_of(api: TestClient) -> set[tuple[str, str, str, str, str | None]]:
    found: set[tuple[str, str, str, str, str | None]] = set()
    for order in api.get("/api/orders").json():
        for flag in api.get(f"/api/orders/{order['orderId']}").json()["flags"]:
            found.add((flag["orderId"], flag["ruleId"], flag["target"], flag["detectedAt"], flag["clearedAt"]))
    return found


def test_the_demo_week_gives_exactly_the_expected_results(api: TestClient, tmp_path: Path) -> None:
    player = Player(build_scenario(), LookoutClient(api), PositionStore(tmp_path / "simulator.json"))
    player.advance("Monday noon", None)
    statuses = {email["emailId"]: email["status"] for email in api.get("/api/emails").json()}
    assert statuses == {"email-001": "ready_to_approve", "email-002": "needs_manual_entry"}
    assert api.post("/api/emails/email-001/approve", json={"reviewedBy": "Coordinator Vasteras"}).status_code == 200

    player.advance("End of week", None)

    expected = {
        (order_id, rule, target, raised.isoformat(), None if cleared is None else cleared.isoformat())
        for order_id, rule, target, raised, cleared in EXPECTED_FLAGS
    }
    assert flags_of(api) == expected
    quarantine = [(record["country"], record["reason"]) for record in api.get("/api/quarantine").json()]
    assert quarantine == [("SE", "unknown_order"), ("SE", "unknown_event")]
    assert [market["country"] for market in api.get("/api/markets").json()] == ["SE", "DK", "NO"]
    kpis = api.get("/api/kpis", params={"country": "SE"}).json()
    # Nobody entered a date for email-002 here, so order 1007 is only seen when Friday's truck leaves without it.
    assert kpis["caughtDayEarly"] == {"numerator": 3, "denominator": 7, "value": 3 / 7}
    assert [(item["ruleId"], item["orders"]) for item in kpis["notCaughtEarly"]] == [
        ("PICK_NOT_STARTED", 1),
        ("NOT_DISPATCHED", 2),
        ("DELIVERY_FAILED", 1),
    ]
    # 1001 (mixer missing), 1004 (late), 1005 (failed), 1006 (tiles missing) and 1007 (not sent): nobody was told.
    assert kpis["customersInformed"] == {"numerator": 0, "denominator": 5, "value": 0.0}


def test_a_date_entered_for_a_vague_email_flags_the_order_on_monday(api: TestClient, tmp_path: Path) -> None:
    player = Player(build_scenario(), LookoutClient(api), PositionStore(tmp_path / "simulator.json"))
    player.advance("Monday noon", None)
    corrected = api.post(
        "/api/emails/email-002/correct",
        json={"reviewedBy": "Coordinator Orebro", "purchaseOrderId": "PO-1007-1", "deliveryDate": "2026-11-24"},
    )
    assert corrected.status_code == 200, corrected.text
    task = api.get("/api/tasks/1007").json()
    assert task["rules"] == ["Supplier late"]
    assert task["prefill"]["newDate"] == "2026-11-25"


def test_replaying_a_step_changes_nothing(api: TestClient, tmp_path: Path) -> None:
    client = LookoutClient(api)
    first = Player(build_scenario(), client, PositionStore(tmp_path / "a.json")).advance("Demo start", None)
    again = Player(build_scenario(), client, PositionStore(tmp_path / "b.json")).advance("Demo start", None)
    assert sum(sent.accepted for sent in first.sent) > 0
    assert sum(sent.accepted for sent in again.sent) == 0
