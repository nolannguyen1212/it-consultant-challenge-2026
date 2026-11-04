import sqlite3
from datetime import date, datetime
from pathlib import Path


def connect(path: Path | str) -> sqlite3.Connection:
    if isinstance(path, Path):
        path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, check_same_thread=False)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def migrate(connection: sqlite3.Connection, migrations_dir: Path) -> list[str]:
    connection.execute("CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY)")
    applied = {str(row[0]) for row in connection.execute("SELECT name FROM schema_migrations")}
    newly_applied: list[str] = []
    for script in sorted(migrations_dir.glob("*.sql")):
        if script.name in applied:
            continue
        with connection:
            connection.executescript(script.read_text(encoding="utf-8"))
            connection.execute("INSERT INTO schema_migrations (name) VALUES (?)", (script.name,))
        newly_applied.append(script.name)
    return newly_applied


def closed_value[T](value: object, allowed: tuple[T, ...]) -> T:
    for option in allowed:
        if option == value:
            return option
    raise ValueError(f"unexpected stored value {value!r}")


def optional_text(value: object) -> str | None:
    return None if value is None else str(value)


def optional_date(value: object) -> date | None:
    return None if value is None else date.fromisoformat(str(value))


def parse_moment(value: object) -> datetime:
    return datetime.fromisoformat(str(value))


def optional_int(value: object) -> int | None:
    return value if isinstance(value, int) else None
