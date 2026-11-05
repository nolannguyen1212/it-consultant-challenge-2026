import pytest
from fastapi.testclient import TestClient

from lookout.emails.extraction import EMPTY_FIELDS
from lookout.service import Lookout
from lookout.shared.errors import Conflict

SPLIT_PLAN = {
    "type": "split_delivery",
    "deliverNow": ["1001-1", "1001-2"],
    "deferred": ["1001-3"],
    "newDate": "2026-11-19",
    "newWindow": "08-12",
    "confirmedBy": "Coordinator Uppsala",
}


def test_emails_reach_the_expected_review_status(service: Lookout) -> None:
    service.move_clock("Monday noon", None)
    statuses = {entry.email.email_id: entry.status for entry in service.emails()}
    assert statuses == {"email-001": "ready_to_approve", "email-002": "needs_manual_entry"}
    failed = {
        check.name
        for entry in service.emails()
        if entry.email.email_id == "email-002"
        for check in entry.extraction.checks
        if not check.passed
    }
    assert failed == {"date_present", "date_explicit", "date_plausible"}


def test_approve_is_refused_when_a_check_fails(service: Lookout) -> None:
    service.move_clock("Monday noon", None)
    with pytest.raises(Conflict):
        service.review("email-002", "approve", EMPTY_FIELDS, "Coordinator Orebro")


def test_order_1001_journey(client: TestClient) -> None:
    assert client.get("/api/tasks").json() == []

    client.post("/api/clock", json={"preset": "Monday morning"})
    [task] = client.get("/api/tasks").json()
    assert (task["taskId"], task["status"], task["rules"]) == ("TASK-1001", "open", ["Supplier late"])

    detail = client.get("/api/tasks/1001").json()
    assert detail["prefill"]["deferred"] == ["1001-3"]
    assert detail["order"]["events"][-1]["source"] == "purchasing"

    confirmed = client.post("/api/tasks/1001/plan", json=SPLIT_PLAN).json()
    assert confirmed["status"] == "plan_confirmed"
    assert confirmed["plans"][0]["checklist"].startswith(
        "Book a second shipment for lines 1001-3 on Thu 19 Nov 08:00–12:00"
    )
    assert confirmed["messages"][0]["body"] == (
        "Hello! Your order 1001 from Uppsala Store will arrive in two parts: Cement 25 kg, Rebar 12 mm 6 m on "
        "Wednesday 18 Nov 08:00–12:00, and Concrete mixer 140 L on Thursday 19 Nov 08:00–12:00. "
        "Questions? Call 070-174 06 90."
    )
    assert len(client.get("/api/outbox").json()) == 1


def test_approved_email_raises_a_flag_and_manual_entry_works(client: TestClient) -> None:
    client.post("/api/clock", json={"preset": "Monday noon"})
    approved = client.post("/api/emails/email-001/approve", json={"reviewedBy": "Coordinator Vasteras"}).json()
    assert approved["status"] == "approved"
    assert client.get("/api/tasks/1006").json()["rules"] == ["Supplier late"]

    corrected = client.post(
        "/api/emails/email-002/correct",
        json={"reviewedBy": "Coordinator Orebro", "purchaseOrderId": "PO-1007-1", "deliveryDate": "2026-11-19"},
    ).json()
    assert corrected["status"] == "corrected"
    assert client.get("/api/tasks/1007").status_code == 404


def test_invalid_plan_is_rejected_with_the_failed_check(client: TestClient) -> None:
    client.post("/api/clock", json={"preset": "Monday morning"})
    response = client.post("/api/tasks/1001/plan", json={**SPLIT_PLAN, "deferred": []})
    assert response.status_code == 400
    assert response.json()["error"]["message"] == "lines do not add up"


def test_clock_only_moves_forward_until_reset(client: TestClient) -> None:
    client.post("/api/clock", json={"preset": "Monday noon"})
    assert client.post("/api/clock", json={"preset": "Monday morning"}).status_code == 400
    assert client.post("/api/reset").status_code == 200
    assert client.post("/api/clock", json={"preset": "Monday morning"}).status_code == 200


def test_kpis_at_end_of_week(client: TestClient) -> None:
    client.post("/api/clock", json={"preset": "End of week"})
    kpis = client.get("/api/kpis").json()
    assert kpis["dataQuality"]["denominator"] - kpis["dataQuality"]["numerator"] == 2
    assert kpis["onTimeComplete"]["denominator"] == 17


def test_errors_use_one_typed_shape(client: TestClient) -> None:
    response = client.get("/api/tasks/9999")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": "not_found", "message": "no task for order 9999"}}
