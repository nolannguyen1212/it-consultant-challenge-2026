from collections.abc import Callable
from datetime import UTC, datetime
from typing import Final, Literal, Protocol

ClockMode = Literal["source", "system"]
NOTHING_KNOWN: Final = datetime(1970, 1, 1, tzinfo=UTC)


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class SourceClock:
    def __init__(self, synced_to: Callable[[], datetime | None]) -> None:
        self.synced_to = synced_to

    def now(self) -> datetime:
        return self.synced_to() or NOTHING_KNOWN
