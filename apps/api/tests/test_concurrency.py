from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from tests.support import CARRIER, ORDERS, PURCHASING, WAREHOUSE, at, post_records, sync

READERS = 4
ROUNDS = 25


def read_overview(client: TestClient) -> list[int]:
    return [client.get("/api/overview", params={"country": "SE"}).status_code for _ in range(ROUNDS)]


def test_reads_never_see_a_batch_that_is_half_written(client: TestClient) -> None:
    sync(client, at(20, "18:00"))
    with ThreadPoolExecutor(max_workers=READERS + 1) as pool:
        readers = [pool.submit(read_overview, client) for _ in range(READERS)]
        for country, records in ORDERS.items():
            post_records(client, country, "order-system", records)
        for data, system in ((WAREHOUSE, "warehouse"), (PURCHASING, "purchasing"), (CARRIER, "carrier")):
            for country, records in data.items():
                post_records(client, country, system, records)
        statuses = [status for reader in readers for status in reader.result()]
    assert set(statuses) == {200}
