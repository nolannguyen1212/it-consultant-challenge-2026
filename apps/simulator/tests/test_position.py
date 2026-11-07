from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

from simulator.demo_week import DEMO_START
from simulator.position import PositionStore

WRITES = 200


def test_readers_never_see_a_half_written_position(tmp_path: Path) -> None:
    store = PositionStore(tmp_path / "simulator.json")
    moments = [DEMO_START + timedelta(minutes=minute) for minute in range(WRITES)]

    def write_all() -> None:
        for moment in moments:
            store.save(moment)

    with ThreadPoolExecutor(max_workers=3) as pool:
        writer = pool.submit(write_all)
        readers = [pool.submit(lambda: [store.load() for _ in range(WRITES)]) for _ in range(2)]
        writer.result()
        seen = [position for reader in readers for position in reader.result()]

    assert all(position is None or position in moments for position in seen)
    assert PositionStore(tmp_path / "simulator.json").load() == moments[-1]


def test_a_new_store_starts_empty(tmp_path: Path) -> None:
    assert PositionStore(tmp_path / "missing.json").load() is None
