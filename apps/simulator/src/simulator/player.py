import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from simulator.client import SentBatch
from simulator.demo_week import DATA_START, DEMO_END, PRESETS, Preset, find_preset
from simulator.feed import Batch, step
from simulator.position import PositionStore
from simulator.scenario.model import Scenario, SupplierEmail


class InvalidMove(Exception):
    pass


class Sources(Protocol):
    def send(self, batch: Batch) -> SentBatch: ...

    def send_emails(self, emails: tuple[SupplierEmail, ...]) -> SentBatch: ...

    def sync(self, moment: datetime) -> None: ...


@dataclass(frozen=True)
class PresetState:
    preset: Preset
    available: bool


@dataclass(frozen=True)
class StepReport:
    position: datetime
    sent: tuple[SentBatch, ...]


class Player:
    def __init__(self, scenario: Scenario, sources: Sources, store: PositionStore) -> None:
        self.scenario = scenario
        self.sources = sources
        self.store = store
        self.sending = threading.Lock()

    def position(self) -> datetime:
        return self.store.load() or DATA_START

    def started(self) -> bool:
        return self.store.load() is not None

    def presets(self) -> list[PresetState]:
        position = self.position()
        return [PresetState(preset, preset.moment > position) for preset in PRESETS]

    def advance(self, preset_name: str | None, minutes: int | None) -> StepReport:
        preset = None if preset_name is None else find_preset(preset_name)
        if preset is not None:
            return self.advance_to(preset.moment)
        if minutes is not None:
            return self.advance_to(self.position() + timedelta(minutes=minutes))
        raise InvalidMove("a known preset or a number of minutes is required")

    def advance_to(self, target: datetime) -> StepReport:
        with self.sending:
            return self.send_until(target)

    def send_until(self, target: datetime) -> StepReport:
        position = self.position()
        if target <= position:
            raise InvalidMove("time only moves forward; run make reset to start over")
        if target > DEMO_END:
            raise InvalidMove("the target is after the end of the demo week")
        planned = step(self.scenario, position, target)
        sent = [self.sources.send(batch) for batch in planned.batches]
        if planned.emails:
            sent.append(self.sources.send_emails(planned.emails))
        self.sources.sync(target)
        self.store.save(target)
        return StepReport(target, tuple(sent))
