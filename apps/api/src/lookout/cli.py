import argparse
from collections.abc import Callable

from lookout.ingest.adapter import read_source_files
from lookout.ingest.seed_generator import write_seed
from lookout.ingest.source_repository import save_source_data
from lookout.service import reset_demo
from lookout.shared.config import Config, load_config
from lookout.shared.database import connect, migrate


def run_migrations(config: Config) -> None:
    applied = migrate(connect(config.database_path), config.migrations_dir)
    print(f"Applied {len(applied)} migration(s): {', '.join(applied) or 'none'}")


def load_seed(config: Config) -> None:
    connection = connect(config.database_path)
    data = read_source_files(config.seed_dir)
    save_source_data(connection, data)
    reset_demo(connection)
    print(f"Loaded {len(data.orders)} orders, {len(data.events)} events, {len(data.quarantine)} quarantined records")


def generate_seed(config: Config) -> None:
    write_seed(config.seed_dir)
    print(f"Seed files written to {config.seed_dir}")


COMMANDS: dict[str, Callable[[Config], None]] = {
    "migrate": run_migrations,
    "seed": load_seed,
    "generate-seed": generate_seed,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="lookout")
    parser.add_argument("command", choices=sorted(COMMANDS))
    COMMANDS[parser.parse_args().command](load_config())


if __name__ == "__main__":
    main()
