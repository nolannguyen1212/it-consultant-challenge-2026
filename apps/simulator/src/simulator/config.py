import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]


@dataclass(frozen=True)
class Config:
    api_url: str
    state_path: Path
    host: str
    port: int


def load_config() -> Config:
    return Config(
        api_url=os.environ.get("LOOKOUT_API_URL", "http://127.0.0.1:8000"),
        state_path=Path(os.environ.get("SIMULATOR_STATE", REPOSITORY_ROOT / "data" / "simulator.json")),
        host=os.environ.get("SIMULATOR_HOST", "127.0.0.1"),
        port=int(os.environ.get("SIMULATOR_PORT", "8100")),
    )
