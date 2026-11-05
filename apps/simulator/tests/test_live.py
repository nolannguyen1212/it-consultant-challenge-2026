import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from simulator.app import create_app
from simulator.client import ApiUnavailable, SentBatch
from simulator.demo_week import DEMO_START, LIVE_END
from simulator.feed import Batch
from simulator.live import DEFAULT_SPEED, Live, LiveState
from simulator.player import InvalidMove, Player
from simulator.position import PositionStore
from simulator.scenario.build import build_scenario
from simulator.scenario.model import SupplierEmail


class FakeSources:
    def __init__(self, reachable: bool = True) -> None:
        self.reachable = reachable
        self.synced: list[datetime] = []

    def send(self, batch: Batch) -> SentBatch:
        if not self.reachable:
            raise ApiUnavailable("connection refused")
        return SentBatch(batch.country, batch.system, len(batch.records), 0, 0)

    def send_emails(self, emails: tuple[SupplierEmail, ...]) -> SentBatch:
        return SentBatch("all", "supplier-emails", len(emails), 0, 0)

    def sync(self, moment: datetime) -> None:
        if not self.reachable:
            raise ApiUnavailable("connection refused")
        self.synced.append(moment)


def live_at(tmp_path: Path, start: datetime, sources: FakeSources | None = None) -> Live:
    player = Player(build_scenario(), sources or FakeSources(), PositionStore(tmp_path / "state.json"))
    player.advance_to(start)
    return Live(player, tick_seconds=0.01)


def test_a_tick_moves_forward_by_the_speed(tmp_path: Path) -> None:
    live = live_at(tmp_path, DEMO_START)
    live.speed = 15
    live.mode = "playing"
    assert live.tick() is True
    assert live.player.position() == DEMO_START + timedelta(minutes=15)


def test_live_stops_and_pauses_at_the_live_end(tmp_path: Path) -> None:
    live = live_at(tmp_path, LIVE_END - timedelta(minutes=3))
    live.speed = 5
    live.mode = "playing"
    assert live.tick() is False
    assert (live.player.position(), live.snapshot().mode) == (LIVE_END, "paused")
    with pytest.raises(InvalidMove):
        live.play(5)


def test_live_pauses_and_keeps_the_error_when_the_api_is_down(tmp_path: Path) -> None:
    sources = FakeSources()
    live = live_at(tmp_path, DEMO_START, sources)
    sources.reachable = False
    live.mode = "playing"
    assert live.tick() is False
    assert live.snapshot() == LiveState("paused", DEFAULT_SPEED, "connection refused")
    assert live.player.position() == DEMO_START


def test_playing_runs_in_the_background_until_paused(tmp_path: Path) -> None:
    live = live_at(tmp_path, DEMO_START)
    live.play(60)
    deadline = time.monotonic() + 2
    while live.player.position() == DEMO_START and time.monotonic() < deadline:
        time.sleep(0.01)
    live.pause()
    paused_at = live.player.position()
    time.sleep(0.05)
    assert paused_at > DEMO_START
    assert live.player.position() == paused_at


def test_control_api_plays_pauses_and_refuses_unknown_speeds(tmp_path: Path) -> None:
    live = live_at(tmp_path, DEMO_START)
    with TestClient(create_app(live)) as client:
        assert client.get("/simulator").json()["mode"] == "paused"
        assert client.post("/simulator/play", json={"speed": 7}).status_code == 422
        playing = client.post("/simulator/play", json={"speed": 15}).json()
        assert (playing["mode"], playing["speed"], playing["speeds"]) == ("playing", 15, [1, 5, 15, 60])
        assert client.post("/simulator/pause").json()["mode"] == "paused"
        assert client.post("/simulator/advance", json={"preset": "Monday noon"}).status_code == 200
