import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

EmailReaderMode = Literal["recorded", "live"]
GEMINI_OPENAI_BASE_URL: Final = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_LLM_MODEL: Final = "gemini-3.8-flash"
REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[5]


@dataclass(frozen=True)
class Config:
    database_path: Path
    migrations_dir: Path
    seed_dir: Path
    email_reader_mode: EmailReaderMode
    llm_api_key: str
    llm_base_url: str
    llm_model: str


def load_config() -> Config:
    migrations_dir = Path(os.environ.get("MIGRATIONS_DIR", REPOSITORY_ROOT / "migrations"))
    mode = os.environ.get("EMAIL_READER_MODE", "recorded")
    return Config(
        database_path=Path(os.environ.get("DATABASE_PATH", REPOSITORY_ROOT / "data" / "lookout.db")),
        migrations_dir=migrations_dir,
        seed_dir=Path(os.environ.get("SEED_DIR", migrations_dir / "seed")),
        email_reader_mode="live" if mode == "live" else "recorded",
        llm_api_key=os.environ.get("GEMINI_API_KEY", ""),
        llm_base_url=os.environ.get("LLM_BASE_URL", GEMINI_OPENAI_BASE_URL),
        llm_model=os.environ.get("LLM_MODEL", DEFAULT_LLM_MODEL),
    )
