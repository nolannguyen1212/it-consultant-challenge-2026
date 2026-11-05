import time
from dataclasses import dataclass
from datetime import datetime
from typing import Final, Protocol

import httpx

from simulator.feed import Batch
from simulator.scenario.model import SupplierEmail

READY_POLL_SECONDS: Final = 0.5


class ApiUnavailable(Exception):
    pass


@dataclass(frozen=True)
class SentBatch:
    country: str
    system: str
    accepted: int
    duplicates: int
    quarantined: int


class HttpResponse(Protocol):
    @property
    def status_code(self) -> int: ...

    @property
    def text(self) -> str: ...

    def json(self) -> object: ...


class HttpSession(Protocol):
    def get(self, url: str) -> HttpResponse: ...

    def post(self, url: str, *, json: object) -> HttpResponse: ...


class LookoutClient:
    def __init__(self, http: HttpSession) -> None:
        self.http = http

    def send(self, batch: Batch) -> SentBatch:
        body = self.post(f"/ingest/{batch.country}/{batch.system}", {"records": list(batch.records)})
        return SentBatch(
            batch.country,
            batch.system,
            count(body, "accepted"),
            count(body, "duplicates"),
            len(items(body, "quarantined")),
        )

    def send_emails(self, emails: tuple[SupplierEmail, ...]) -> SentBatch:
        body = self.post("/ingest/supplier-emails", {"emails": [email.payload() for email in emails]})
        return SentBatch("all", "supplier-emails", count(body, "accepted"), count(body, "duplicates"), 0)

    def sync(self, moment: datetime) -> None:
        self.post("/ingest/sync", {"synced_to": moment.isoformat()})

    def wait_until_ready(self, timeout_seconds: float) -> None:
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            try:
                if self.http.get("/api/status").status_code == 200:
                    return
            except httpx.TransportError:
                pass
            time.sleep(READY_POLL_SECONDS)
        raise ApiUnavailable(f"API not ready after {timeout_seconds} seconds")

    def post(self, path: str, body: dict[str, object]) -> dict[str, object]:
        try:
            response = self.http.post(path, json=body)
        except httpx.TransportError as error:
            raise ApiUnavailable(str(error)) from error
        if response.status_code >= 400:
            raise ApiUnavailable(f"{path} returned {response.status_code}: {response.text}")
        result: object = response.json()
        return result if isinstance(result, dict) else {}


def count(body: dict[str, object], key: str) -> int:
    value = body.get(key)
    return value if isinstance(value, int) else 0


def items(body: dict[str, object], key: str) -> list[object]:
    value = body.get(key)
    return value if isinstance(value, list) else []
