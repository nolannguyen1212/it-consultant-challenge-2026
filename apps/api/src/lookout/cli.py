import argparse

from lookout.shared.config import load_config
from lookout.shared.database import connect, migrate


def main() -> None:
    parser = argparse.ArgumentParser(prog="lookout", description="Lookout API administration")
    parser.add_argument("command", choices=["migrate"])
    parser.parse_args()
    config = load_config()
    applied = migrate(connect(config.database_path), config.migrations_dir)
    print(f"Applied {len(applied)} migration(s): {', '.join(applied) or 'none'}")


if __name__ == "__main__":
    main()
