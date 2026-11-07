import sqlite3
from datetime import datetime

from lookout.shared.database import Database
from lookout.shared.errors import Conflict


class FreshnessRepository:
    def __init__(self, database: Database) -> None:
        self.database = database

    @property
    def connection(self) -> sqlite3.Connection:
        return self.database.connection()

    def synced_to(self) -> datetime | None:
        row = self.connection.execute("SELECT synced_to FROM data_freshness WHERE id = 1").fetchone()
        return None if row is None else datetime.fromisoformat(str(row[0]))

    def advance(self, synced_to: datetime) -> datetime:
        current = self.synced_to()
        if current is not None and synced_to < current:
            raise Conflict(f"sources are already synced to {current.isoformat()}")
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO data_freshness (id, synced_to) VALUES (1, ?)", (synced_to.isoformat(),)
            )
        return synced_to
