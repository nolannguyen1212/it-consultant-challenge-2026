from dataclasses import dataclass
from datetime import datetime
from typing import Literal

Country = Literal["SE", "DK", "NO"]
SourceSystem = Literal["order-system", "warehouse", "purchasing", "carrier"]
Payload = dict[str, object]
COUNTRIES: tuple[Country, ...] = ("SE", "DK", "NO")
SOURCE_SYSTEMS: tuple[SourceSystem, ...] = ("order-system", "warehouse", "purchasing", "carrier")


@dataclass(frozen=True)
class SourceRecord:
    country: Country
    system: SourceSystem
    at: datetime
    payload: Payload


@dataclass(frozen=True)
class SupplierEmail:
    email_id: str
    sender: str
    subject: str
    received_at: datetime
    body: str

    def payload(self) -> Payload:
        return {
            "email_id": self.email_id,
            "sender": self.sender,
            "subject": self.subject,
            "received_at": self.received_at.isoformat(),
            "body": self.body,
        }


@dataclass(frozen=True)
class Scenario:
    records: tuple[SourceRecord, ...]
    emails: tuple[SupplierEmail, ...]
