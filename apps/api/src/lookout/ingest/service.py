import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from lookout.emails.checks import extract
from lookout.emails.extraction import Extractor
from lookout.emails.repository import EmailRepository
from lookout.ingest.adapter import CountryAdapter, Record
from lookout.ingest.freshness import FreshnessRepository
from lookout.ingest.source_repository import StoredBatch, load_source_data, store_batch, store_email
from lookout.shared.clock import Clock
from lookout.shared.database import Database
from lookout.shared.errors import NotFound
from lookout.shared.market import MARKETS
from lookout.shared.model import SourceName, SupplierEmail


@dataclass(frozen=True)
class StoredEmails:
    accepted: int
    duplicates: int


class IngestService:
    def __init__(self, database: Database, clock: Clock, extractor: Extractor) -> None:
        self.database = database
        self.clock = clock
        self.extractor = extractor
        self.email_repository = EmailRepository(database)
        self.freshness = FreshnessRepository(database)

    @property
    def connection(self) -> sqlite3.Connection:
        return self.database.connection()

    def ingest_records(self, country: str, source: SourceName, records: Sequence[Record]) -> StoredBatch:
        market = next((market for code, market in MARKETS.items() if code == country), None)
        if market is None:
            raise NotFound(f"unknown country {country}")
        adapter = CountryAdapter(market, load_source_data(self.connection).orders, self.clock.now())
        return store_batch(self.connection, adapter.read(source, records))

    def ingest_emails(self, emails: Sequence[SupplierEmail]) -> StoredEmails:
        accepted = 0
        for email in emails:
            if not store_email(self.connection, email):
                continue
            accepted += 1
            self.email_repository.save_extraction(extract(email, load_source_data(self.connection), self.extractor))
        return StoredEmails(accepted, len(emails) - accepted)

    def sync(self, synced_to: datetime) -> datetime:
        return self.freshness.advance(synced_to)
