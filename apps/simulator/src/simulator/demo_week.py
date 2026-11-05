from dataclasses import dataclass
from datetime import datetime
from typing import Final

from simulator.scenario.catalog import at


@dataclass(frozen=True)
class Preset:
    name: str
    moment: datetime


DATA_START: Final = at(9, "00:00")
DEMO_START: Final = at(16, "06:00")
DEMO_END: Final = at(22, "23:59")
PRESETS: Final = (
    Preset("Demo start", DEMO_START),
    Preset("Monday morning", at(16, "08:00")),
    Preset("Monday noon", at(16, "12:00")),
    Preset("Monday evening", at(16, "18:30")),
    Preset("Tuesday morning", at(17, "07:00")),
    Preset("Tuesday noon", at(17, "11:00")),
    Preset("Tuesday evening", at(17, "19:00")),
    Preset("Wednesday noon", at(18, "12:00")),
    Preset("End of week", at(20, "18:00")),
)
LIVE_END: Final = at(20, "18:00")


def find_preset(name: str) -> Preset | None:
    return next((preset for preset in PRESETS if preset.name == name), None)
