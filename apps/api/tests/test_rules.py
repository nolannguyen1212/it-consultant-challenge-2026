from datetime import datetime

from fastapi.testclient import TestClient

from tests.support import at, sync


def flags(client: TestClient, order_id: str, moment: datetime) -> list[dict[str, object]]:
    sync(client, moment)
    response = client.get(f"/api/orders/{order_id}")
    assert response.status_code == 200, response.text
    found: list[dict[str, object]] = response.json()["flags"]
    return found


def test_supplier_late_appears_once_the_confirmation_is_known(loaded: TestClient) -> None:
    assert flags(loaded, "1001", at(16, "07:44")) == []
    [flag] = flags(loaded, "1001", at(16, "08:00"))
    assert flag["ruleId"] == "SUPPLIER_LATE"
    assert flag["reason"] == (
        "Line 3 (Concrete mixer 140 L) confirmed by Mixtek Machines Ltd for Thu 19 Nov; promised Wed 18 Nov"
    )
    assert str(flag["suggestedFix"]).startswith("Split: deliver lines 1, 2 on Wed 18 Nov and line 3 on Thu 19 Nov")


def test_stock_not_reserved_is_raised_at_the_deadline_and_cleared_when_reserved(loaded: TestClient) -> None:
    assert flags(loaded, "1002", at(17, "06:29")) == []
    [raised] = flags(loaded, "1002", at(17, "06:30"))
    assert raised["active"] is True
    [cleared] = flags(loaded, "1002", at(17, "12:00"))
    assert (cleared["clearedAt"], cleared["clearReason"]) == (at(17, "10:05").isoformat(), "reserved")


def test_jumping_past_a_deadline_and_its_fix_still_records_the_flag(loaded: TestClient) -> None:
    [flag] = flags(loaded, "1004", at(20, "18:00"))
    assert (flag["ruleId"], flag["detectedAt"], flag["clearedAt"]) == (
        "NOT_DISPATCHED",
        at(17, "07:00").isoformat(),
        at(17, "09:30").isoformat(),
    )


def test_norway_uses_its_own_reservation_lead_time(loaded: TestClient) -> None:
    assert flags(loaded, "3001", at(17, "18:29")) == []
    [flag] = flags(loaded, "3001", at(17, "23:00"))
    assert (flag["ruleId"], flag["detectedAt"], flag["clearedAt"]) == (
        "STOCK_NOT_RESERVED",
        at(17, "18:30").isoformat(),
        at(17, "22:00").isoformat(),
    )


def test_order_1001_is_partly_delivered_after_wednesday(loaded: TestClient) -> None:
    sync(loaded, at(18, "12:00"))
    assert loaded.get("/api/orders/1001").json()["status"] == "partly_delivered"
