import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from lookout.shared.clock import ClockMode

ANTHROPIC_OPENAI_BASE_URL: Final = "https://api.anthropic.com/v1/"
DEFAULT_LLM_MODEL: Final = "claude-haiku-5-5"
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[5]


@dataclass(frozen=True)
class Config:
    database_path: Path
    migrations_dir: Path
    clock: ClockMode
    llm_api_key: str
    llm_base_url: str
    llm_model: str


def load_config() -> Config:
    return Config(
        database_path=Path(os.environ.get("DATABASE_PATH", REPOSITORY_ROOT / "data" / "lookout.db")),
        migrations_dir=Path(os.environ.get("MIGRATIONS_DIR", REPOSITORY_ROOT / "migrations")),
        clock="system" if os.environ.get("CLOCK") == "system" else "source",
        llm_api_key=os.environ.get("LLM_API_KEY", ""),
        llm_base_url=os.environ.get("LLM_BASE_URL", ANTHROPIC_OPENAI_BASE_URL),
        llm_model=os.environ.get("LLM_MODEL", DEFAULT_LLM_MODEL),
    )
