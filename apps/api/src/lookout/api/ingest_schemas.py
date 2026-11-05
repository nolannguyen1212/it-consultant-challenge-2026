from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict

from lookout.ingest.service import StoredEmails
from lookout.ingest.source_repository import StoredBatch
from lookout.shared.model import QuarantineReason, SupplierEmail


class IngestSchema(BaseModel):
    model_config = ConfigDict(frozen=True)


class RecordsRequest(IngestSchema):
    records: list[dict[str, object]]


class EmailRecord(IngestSchema):
    email_id: str
    sender: str
    subject: str
    received_at: datetime
    body: str

    def to_email(self) -> SupplierEmail:
        return SupplierEmail(self.email_id, self.sender, self.subject, self.received_at, self.body)


class EmailsRequest(IngestSchema):
    emails: list[EmailRecord]


class SyncRequest(IngestSchema):
    synced_to: datetime


class QuarantinedItem(IngestSchema):
    record_key: str
    reason: QuarantineReason


class IngestResult(IngestSchema):
    accepted: int
    duplicates: int
    quarantined: list[QuarantinedItem]

    @classmethod
    def of_batch(cls, stored: StoredBatch) -> Self:
        quarantined = [QuarantinedItem(record_key=item.record_key, reason=item.reason) for item in stored.quarantined]
        return cls(accepted=stored.accepted, duplicates=stored.duplicates, quarantined=quarantined)

    @classmethod
    def of_emails(cls, stored: StoredEmails) -> Self:
        return cls(accepted=stored.accepted, duplicates=stored.duplicates, quarantined=[])


class SyncResult(IngestSchema):
    now: datetime
