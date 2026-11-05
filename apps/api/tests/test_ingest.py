from fastapi.testclient import TestClient

from tests.support import ORDERS, at, event, iso, line, order, post_records, quarantine_reasons, sync


def test_status_has_no_time_before_the_first_sync(client: TestClient) -> None:
    assert client.get("/api/status").json() == {"now": None, "clock": "source"}


def test_valid_records_are_accepted_and_resending_counts_duplicates(client: TestClient) -> None:
    first = post_records(client, "SE", "order-system", ORDERS["SE"])
    again = post_records(client, "SE", "order-system", ORDERS["SE"])
    assert (first["accepted"], first["duplicates"]) == (5, 0)
    assert (again["accepted"], again["duplicates"]) == (0, 5)


def test_each_invalid_record_is_quarantined_with_its_reason(client: TestClient) -> None:
    post_records(client, "SE", "order-system", ORDERS["SE"])
    result = post_records(
        client,
        "SE",
        "warehouse",
        [
            event("9999", "stock_reserved", iso(16, "09:00"), 1),
            event("1001", "stock_reserved", iso(16, "09:00"), 9),
            event("1001", "stock_reserved", iso(16, "09:00"), 3),
            event("1001", "returned", iso(16, "09:00"), 1),
            event("1001", "stock_reserved", "not a time", 1),
        ],
    )
    assert quarantine_reasons(result) == [
        "unknown_order",
        "unknown_line",
        "wrong_line_type",
        "unknown_event",
        "invalid_value",
    ]
    assert result["accepted"] == 0


def test_an_order_must_belong_to_a_store_of_the_country_in_the_path(client: TestClient) -> None:
    result = post_records(
        client,
        "DK",
        "order-system",
        [
            order("2999", "SE-101", iso(13, "10:00"), "2026-11-18", [line(1, "Cement", 1, "store")]),
        ],
    )
    assert result["quarantined"] == [{"record_key": "2999", "reason": "unknown_store"}]


def test_events_cannot_point_to_an_order_of_another_country(client: TestClient) -> None:
    post_records(client, "SE", "order-system", ORDERS["SE"])
    result = post_records(client, "NO", "warehouse", [event("1001", "stock_reserved", iso(16, "09:00"), 1)])
    assert result["quarantined"] == [{"record_key": "1001-1", "reason": "unknown_order"}]


def test_unknown_country_is_not_found(client: TestClient) -> None:
    response = client.post("/ingest/FI/order-system", json={"records": []})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_sync_only_moves_forward(client: TestClient) -> None:
    sync(client, at(16, "12:00"))
    response = client.post("/ingest/sync", json={"synced_to": at(16, "08:00").isoformat()})
    assert response.status_code == 409
    assert client.get("/api/status").json()["now"] == at(16, "12:00").isoformat()


def test_quarantine_is_visible_only_once_its_time_is_known(client: TestClient) -> None:
    post_records(client, "SE", "warehouse", [event("9999", "stock_reserved", iso(16, "09:00"), 1)])
    sync(client, at(16, "08:00"))
    assert client.get("/api/quarantine").json() == []
    sync(client, at(16, "10:00"))
    [record] = client.get("/api/quarantine").json()
    assert (record["country"], record["source"], record["reason"]) == ("SE", "warehouse", "unknown_order")
