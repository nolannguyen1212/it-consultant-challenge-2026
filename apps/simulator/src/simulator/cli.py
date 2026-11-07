import argparse
import json
from collections.abc import Callable
from pathlib import Path
from typing import Final

import httpx
import uvicorn

from simulator.app import create_app
from simulator.client import LookoutClient
from simulator.config import Config, load_config
from simulator.demo_week import DEMO_START
from simulator.live import Live
from simulator.player import Player
from simulator.position import PositionStore
from simulator.scenario.build import build_scenario
from simulator.scenario.model import COUNTRIES, SOURCE_SYSTEMS

API_READY_TIMEOUT_SECONDS: Final = 60.0


def player_for(config: Config) -> Player:
    client = LookoutClient(httpx.Client(base_url=config.api_url, timeout=60.0))
    return Player(build_scenario(), client, PositionStore(config.state_path))


def serve(config: Config, arguments: argparse.Namespace) -> None:
    player = player_for(config)
    LookoutClient(httpx.Client(base_url=config.api_url)).wait_until_ready(API_READY_TIMEOUT_SECONDS)
    if not player.started():
        player.advance_to(DEMO_START)
        print(f"Sent everything known before {DEMO_START.isoformat()}")
    uvicorn.run(create_app(Live(player)), host=config.host, port=config.port)


def advance(config: Config, arguments: argparse.Namespace) -> None:
    preset: str | None = arguments.preset
    minutes: int | None = arguments.minutes
    report = player_for(config).advance(preset, minutes)
    for sent in report.sent:
        print(
            f"{sent.country} {sent.system}: {sent.accepted} accepted, {sent.duplicates} duplicates, "
            f"{sent.quarantined} quarantined"
        )
    print(f"Sources synced to {report.position.isoformat()}")


def export(config: Config, arguments: argparse.Namespace) -> None:
    target = Path(arguments.directory)
    scenario = build_scenario()
    for country in COUNTRIES:
        for system in SOURCE_SYSTEMS:
            records = [
                record.payload for record in scenario.records if record.country == country and record.system == system
            ]
            write_json(target / country / f"{system}.json", records)
    write_json(target / "supplier-emails.json", [email.payload() for email in scenario.emails])
    print(f"Scenario written to {target}")


def openapi(config: Config, arguments: argparse.Namespace) -> None:
    write_json(Path(arguments.path), create_app(Live(player_for(config))).openapi())


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


COMMANDS: Final[dict[str, Callable[[Config, argparse.Namespace], None]]] = {
    "serve": serve,
    "advance": advance,
    "export": export,
    "openapi": openapi,
}


def main() -> None:
    parser = argparse.ArgumentParser(prog="simulator", description="Plays the source systems for the Lookout demo")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("serve", help="send everything before the demo start, then serve the control API")
    advance_parser = commands.add_parser("advance", help="move the sources forward")
    advance_parser.add_argument("--preset")
    advance_parser.add_argument("--minutes", type=int)
    export_parser = commands.add_parser("export", help="write the scenario as JSON for inspection")
    export_parser.add_argument("directory")
    openapi_parser = commands.add_parser("openapi", help="write the OpenAPI document of the control API")
    openapi_parser.add_argument("path")
    arguments = parser.parse_args()
    COMMANDS[arguments.command](load_config(), arguments)


if __name__ == "__main__":
    main()
