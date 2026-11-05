from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Final, Literal

from simulator.scenario.model import Country

LOCAL_OFFSET: Final = timezone(timedelta(hours=1))
CARRIERS: Final = ("Nordfrakt", "Roadline")
FulfilledFrom = Literal["store", "warehouse", "supplier"]


@dataclass(frozen=True)
class Product:
    sku: str
    description: str
    unit: str
    fulfilled_from: FulfilledFrom
    supplier_id: str | None
    min_quantity: int
    max_quantity: int


@dataclass(frozen=True)
class DepartureSchedule:
    departure: time
    dispatch_window_minutes: tuple[int, ...]


PRODUCTS: Final[Mapping[str, Product]] = {
    product.sku: product
    for product in (
        Product("10001", "Cement 25 kg", "bag", "store", None, 10, 60),
        Product("10002", "Rebar 12 mm 6 m", "pcs", "warehouse", None, 10, 40),
        Product("10003", "Concrete mixer 140 L", "pcs", "supplier", "SUP-201", 1, 1),
        Product("10004", "Plasterboard 13 mm", "pcs", "store", None, 10, 60),
        Product("10005", "Timber stud 45x95 3.6 m", "pcs", "store", None, 20, 80),
        Product("10006", "Mineral wool 95 mm", "pack", "warehouse", None, 4, 20),
        Product("10007", "OSB board 12 mm", "pcs", "warehouse", None, 10, 40),
        Product("10008", "Concrete roof tile", "pcs", "supplier", "SUP-202", 200, 600),
        Product("10009", "Window 120x120", "pcs", "supplier", "SUP-203", 1, 6),
        Product("10010", "Wood screws 5x80, box of 500", "box", "store", None, 1, 6),
        Product("10011", "Tile adhesive 15 kg", "bag", "store", None, 2, 10),
        Product("10012", "Decking board 28x120", "pcs", "warehouse", None, 20, 80),
    )
}
SCHEDULES: Final[Mapping[Country, DepartureSchedule]] = {
    "SE": DepartureSchedule(time(6, 30), (5, 10, 15, 20, 25)),
    "DK": DepartureSchedule(time(6, 0), (5, 10, 15, 20, 25)),
    "NO": DepartureSchedule(time(6, 30), (5, 10, 15, 20, 25)),
}
STORE_CITIES: Final[Mapping[Country, Mapping[str, str]]] = {
    "SE": {"SE-101": "Uppsala", "SE-102": "Vasteras", "SE-103": "Orebro", "SE-104": "Norrkoping"},
    "DK": {"DK-201": "Copenhagen", "DK-202": "Aarhus"},
    "NO": {"NO-301": "Oslo", "NO-302": "Bergen"},
}


def at(day: int, clock: str) -> datetime:
    return local(date(2026, 11, day), clock)


def nov(day: int) -> date:
    return date(2026, 11, day)


def local(day: date, clock: str) -> datetime:
    hour, minute = clock.split(":")
    return datetime.combine(day, time(int(hour), int(minute)), LOCAL_OFFSET)


def departure(country: Country, promised: date) -> datetime:
    return datetime.combine(promised, SCHEDULES[country].departure, LOCAL_OFFSET)
