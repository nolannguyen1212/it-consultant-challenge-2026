import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Final

from lookout.shared.market import SWEDEN

DEMO_START: Final = datetime(2026, 11, 16, 6, 0, tzinfo=SWEDEN.utc_offset)
DEMO_END: Final = datetime(2026, 11, 22, 23, 59, tzinfo=SWEDEN.utc_offset)


@dataclass(frozen=True)
class Preset:
    name: str
    moment: datetime


PRESETS: Final = (
    Preset("Start", DEMO_START),
    Preset("Monday morning", datetime(2026, 11, 16, 8, 0, tzinfo=SWEDEN.utc_offset)),
    Preset("Monday noon", datetime(2026, 11, 16, 12, 0, tzinfo=SWEDEN.utc_offset)),
    Preset("Monday evening", datetime(2026, 11, 16, 18, 30, tzinfo=SWEDEN.utc_offset)),
    Preset("Tuesday morning", datetime(2026, 11, 17, 7, 0, tzinfo=SWEDEN.utc_offset)),
    Preset("Wednesday noon", datetime(2026, 11, 18, 12, 0, tzinfo=SWEDEN.utc_offset)),
    Preset("End of week", datetime(2026, 11, 20, 18, 0, tzinfo=SWEDEN.utc_offset)),
)


def validate_clock_move(now: datetime, target: datetime) -> str | None:
    if target <= now:
        return "the clock only moves forward; reset first"
    if target > DEMO_END:
        return "the clock cannot move past the end of the demo week"
    return None


class ClockRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def now(self, default: datetime) -> datetime:
        row = self.connection.execute("SELECT now FROM clock WHERE id = 1").fetchone()
        return default if row is None else datetime.fromisoformat(str(row[0]))

    def set_now(self, moment: datetime) -> None:
        with self.connection:
            self.connection.execute("INSERT OR REPLACE INTO clock (id, now) VALUES (1, ?)", (moment.isoformat(),))

    def reset(self, start: datetime) -> None:
        self.set_now(start)
