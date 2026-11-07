import argparse
import json
import tempfile
from dataclasses import replace
from pathlib import Path

from lookout.api.app import create_app
from lookout.shared.config import load_config
from lookout.shared.database import connect, migrate


def main() -> None:
    parser = argparse.ArgumentParser(prog="lookout", description="Lookout API administration")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="apply the SQL migrations to the database")
    openapi_parser = commands.add_parser("openapi", help="write the OpenAPI document of the API")
    openapi_parser.add_argument("path")
    arguments = parser.parse_args()
    config = load_config()
    if arguments.command == "migrate":
        applied = migrate(connect(config.database_path), config.migrations_dir)
        print(f"Applied {len(applied)} migration(s): {', '.join(applied) or 'none'}")
        return
    with tempfile.TemporaryDirectory() as directory:
        app = create_app(replace(config, database_path=Path(directory) / "openapi.db"))
        write_json(Path(arguments.path), app.openapi())


def write_json(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
