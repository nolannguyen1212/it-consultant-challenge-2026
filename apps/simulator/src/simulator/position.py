import json
import os
import threading
from datetime import datetime
from pathlib import Path


class PositionStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.guard = threading.Lock()
        self.position = read_position(path)

    def load(self) -> datetime | None:
        with self.guard:
            return self.position

    def save(self, position: datetime) -> None:
        with self.guard:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            staging = self.path.with_suffix(".tmp")
            staging.write_text(json.dumps({"position": position.isoformat()}), encoding="utf-8")
            os.replace(staging, self.path)
            self.position = position


def read_position(path: Path) -> datetime | None:
    if not path.exists():
        return None
    stored: object = json.loads(path.read_text(encoding="utf-8"))
    position = stored.get("position") if isinstance(stored, dict) else None
    return datetime.fromisoformat(position) if isinstance(position, str) else None
