from datetime import datetime
from pathlib import Path

import pytest

from simulator.client import SentBatch
from simulator.demo_week import DEMO_END, DEMO_START
from simulator.feed import Batch
from simulator.player import InvalidMove, Player
from simulator.position import PositionStore
from simulator.scenario.build import build_scenario
from simulator.scenario.model import SupplierEmail


class RecordingSources:
    def __init__(self) -> None:
        self.batches: list[Batch] = []
        self.synced: list[datetime] = []

    def send(self, batch: Batch) -> SentBatch:
        self.batches.append(batch)
        return SentBatch(batch.country, batch.system, len(batch.records), 0, 0)

    def send_emails(self, emails: tuple[SupplierEmail, ...]) -> SentBatch:
        return SentBatch("all", "supplier-emails", len(emails), 0, 0)

    def sync(self, moment: datetime) -> None:
        self.synced.append(moment)


def test_advancing_sends_then_syncs_and_saves(tmp_path: Path) -> None:
    sources = RecordingSources()
    player = Player(build_scenario(), sources, PositionStore(tmp_path / "state.json"))
    report = player.advance("Demo start", None)
    assert report.position == DEMO_START
    assert sources.synced == [DEMO_START]
    assert sources.batches
    assert Player(build_scenario(), sources, PositionStore(tmp_path / "state.json")).position() == DEMO_START


def test_time_only_moves_forward(tmp_path: Path) -> None:
    player = Player(build_scenario(), RecordingSources(), PositionStore(tmp_path / "state.json"))
    player.advance("Monday noon", None)
    with pytest.raises(InvalidMove):
        player.advance("Monday morning", None)
    with pytest.raises(InvalidMove):
        player.advance_to(DEMO_END.replace(day=23))
    assert [state.available for state in player.presets()][:3] == [False, False, False]


def test_unknown_preset_is_refused(tmp_path: Path) -> None:
    player = Player(build_scenario(), RecordingSources(), PositionStore(tmp_path / "state.json"))
    with pytest.raises(InvalidMove):
        player.advance("Someday", None)
