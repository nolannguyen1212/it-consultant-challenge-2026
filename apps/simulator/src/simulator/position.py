import json
from datetime import datetime
from pathlib import Path


class PositionStore:
    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> datetime | None:
        if not self.path.exists():
            return None
        stored: object = json.loads(self.path.read_text(encoding="utf-8"))
        position = stored.get("position") if isinstance(stored, dict) else None
        return datetime.fromisoformat(position) if isinstance(position, str) else None

    def save(self, position: datetime) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"position": position.isoformat()}), encoding="utf-8")
