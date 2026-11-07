from fastapi.testclient import TestClient

from lookout.api.app import create_app
from lookout.shared.config import Config
from tests.support import at, ingest_dataset, sync

SPLIT_PLAN = {
    "type": "split_delivery",
    "deliverNow": ["1001-1", "1001-2"],
    "deferred": ["1001-3"],
    "newDate": "2026-11-19",
    "newWindow": "08-12",
    "confirmedBy": "Coordinator Uppsala",
}


def test_order_1001_journey(loaded: TestClient) -> None:
    sync(loaded, at(16, "06:00"))
    assert loaded.get("/api/tasks").json() == []

    sync(loaded, at(16, "08:00"))
    [task] = loaded.get("/api/tasks", params={"country": "SE"}).json()
    assert (task["taskId"], task["status"], task["rules"]) == ("TASK-1001", "open", ["Supplier late"])
    assert loaded.get("/api/tasks/1001").json()["prefill"]["deferred"] == ["1001-3"]

    confirmed = loaded.post("/api/tasks/1001/plan", json=SPLIT_PLAN).json()
    assert confirmed["status"] == "plan_confirmed"
    assert confirmed["plans"][0]["checklist"].startswith(
        "Book a second shipment for lines 1001-3 on Thu 19 Nov 08:00–12:00"
    )
    assert confirmed["messages"][0]["body"] == (
        "Hello! Your order 1001 from Uppsala Store will arrive in two parts: Cement 25 kg, Rebar 12 mm 6 m on "
        "Wednesday 18 Nov 08:00–12:00, and Concrete mixer 140 L on Thursday 19 Nov 08:00–12:00. "
        "Questions? Call 070-174 06 90."
    )
    assert len(loaded.get("/api/outbox").json()) == 1
    informed = loaded.get("/api/kpis", params={"country": "SE"}).json()["customersInformed"]
    assert (informed["numerator"], informed["denominator"]) == (1, 1)


def test_emails_need_review_before_they_count(loaded: TestClient) -> None:
    sync(loaded, at(16, "12:00"))
    statuses = {email["emailId"]: email["status"] for email in loaded.get("/api/emails").json()}
    assert statuses == {"email-001": "ready_to_approve", "email-002": "needs_manual_entry"}
    assert loaded.get("/api/tasks/1006").status_code == 404

    refused = loaded.post("/api/emails/email-002/approve", json={"reviewedBy": "Coordinator Orebro"})
    assert refused.status_code == 409

    approved = loaded.post("/api/emails/email-001/approve", json={"reviewedBy": "Coordinator Vasteras"}).json()
    assert approved["status"] == "approved"
    assert loaded.get("/api/tasks/1006").json()["rules"] == ["Supplier late"]

    corrected = loaded.post(
        "/api/emails/email-002/correct",
        json={"reviewedBy": "Coordinator Orebro", "purchaseOrderId": "PO-1007-1", "deliveryDate": "2026-11-19"},
    ).json()
    assert corrected["status"] == "corrected"
    assert loaded.get("/api/tasks/1007").status_code == 404


def test_invalid_plan_is_rejected_with_the_failed_check(loaded: TestClient) -> None:
    sync(loaded, at(16, "08:00"))
    response = loaded.post("/api/tasks/1001/plan", json={**SPLIT_PLAN, "deferred": []})
    assert response.status_code == 400
    assert response.json() == {"error": {"code": "invalid_request", "message": "lines do not add up"}}


def test_overview_and_filters_are_per_country(loaded: TestClient) -> None:
    sync(loaded, at(17, "19:00"))
    norway = loaded.get("/api/overview", params={"country": "NO"}).json()
    assert [store["store"]["storeId"] for store in norway["stores"]] == ["NO-301", "NO-302"]
    assert [alert["orderId"] for alert in norway["latestAlerts"]] == ["3001"]
    assert {task["country"] for task in loaded.get("/api/tasks", params={"country": "SE"}).json()} == {"SE"}
    assert [order["orderId"] for order in loaded.get("/api/orders", params={"country": "NO"}).json()] == ["3001"]


def test_markets_list_three_countries(client: TestClient) -> None:
    markets = client.get("/api/markets").json()
    assert [market["country"] for market in markets] == ["SE", "DK", "NO"]
    assert [store["storeId"] for store in markets[1]["stores"]] == ["DK-201", "DK-202"]


def test_errors_use_one_typed_shape(client: TestClient) -> None:
    response = client.get("/api/tasks/9999")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "no task for order 9999"}}


def test_without_an_api_key_every_email_goes_to_manual_entry(config: Config) -> None:
    with TestClient(create_app(config)) as client:
        ingest_dataset(client)
        sync(client, at(16, "12:00"))
        emails = client.get("/api/emails").json()
        assert {email["status"] for email in emails} == {"needs_manual_entry"}
        assert {email["aiStatus"] for email in emails} == {"unavailable"}
        assert client.get("/api/orders/1001").status_code == 200
