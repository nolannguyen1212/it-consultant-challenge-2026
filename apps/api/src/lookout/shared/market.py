from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, time, timedelta, timezone
from typing import Final, Literal

from lookout.shared.model import Country, DeliveryWindow

WindowCode = Literal["08-12", "12-16"]
DELIVERY_WINDOWS: Final[Mapping[WindowCode, DeliveryWindow]] = {
    "08-12": DeliveryWindow(time(8), time(12)),
    "12-16": DeliveryWindow(time(12), time(16)),
}
CENTRAL_EUROPEAN_TIME: Final = timezone(timedelta(hours=1))
SATURDAY: Final = 5


@dataclass(frozen=True)
class MarketSettings:
    country: Country
    name: str
    utc_offset: timezone
    planned_departure_time: time
    dispatch_cutoff_time: time
    reserve_lead_hours: int
    pick_lead_hours: int
    delivery_windows: tuple[DeliveryWindow, ...]


@dataclass(frozen=True)
class Store:
    store_id: str
    country: Country
    name: str
    city: str
    phone: str


@dataclass(frozen=True)
class Supplier:
    supplier_id: str
    name: str
    mail_address: str


MARKETS: Final[Mapping[Country, MarketSettings]] = {
    market.country: market
    for market in (
        MarketSettings(
            "SE", "Sweden", CENTRAL_EUROPEAN_TIME, time(6, 30), time(7, 0), 24, 12, tuple(DELIVERY_WINDOWS.values())
        ),
        MarketSettings(
            "DK", "Denmark", CENTRAL_EUROPEAN_TIME, time(6, 0), time(6, 30), 24, 12, tuple(DELIVERY_WINDOWS.values())
        ),
        MarketSettings(
            "NO", "Norway", CENTRAL_EUROPEAN_TIME, time(6, 30), time(7, 0), 36, 12, tuple(DELIVERY_WINDOWS.values())
        ),
    )
}
STORES: Final[Mapping[str, Store]] = {
    store.store_id: store
    for store in (
        Store("SE-101", "SE", "Uppsala Store", "Uppsala", "070-174 06 90"),
        Store("SE-102", "SE", "Vasteras Store", "Vasteras", "070-174 06 91"),
        Store("SE-103", "SE", "Orebro Store", "Orebro", "070-174 06 92"),
        Store("SE-104", "SE", "Norrkoping Store", "Norrkoping", "070-174 06 93"),
        Store("DK-201", "DK", "Copenhagen Store", "Copenhagen", "+45 0000 0201"),
        Store("DK-202", "DK", "Aarhus Store", "Aarhus", "+45 0000 0202"),
        Store("NO-301", "NO", "Oslo Store", "Oslo", "+47 0000 0301"),
        Store("NO-302", "NO", "Bergen Store", "Bergen", "+47 0000 0302"),
    )
}
SUPPLIERS: Final[Mapping[str, Supplier]] = {
    supplier.supplier_id: supplier
    for supplier in (
        Supplier("SUP-201", "Mixtek Machines Ltd", "order@mixtek.example"),
        Supplier("SUP-202", "Roofform Ltd", "anna@roofform.example"),
        Supplier("SUP-203", "Nordic Window Supply", "sales@nordicwindow.example"),
    )
}


def stores_in(country: Country) -> list[Store]:
    return [store for store in STORES.values() if store.country == country]


def find_supplier(supplier_id: str | None) -> Supplier | None:
    return None if supplier_id is None else SUPPLIERS.get(supplier_id)


def window_code(window: DeliveryWindow) -> str:
    return f"{window.start:%H}-{window.end:%H}"


def next_delivery_day(day: date) -> date:
    """The first weekday after `day`. Trucks leave in the morning, so goods that reach the store on `day` go next."""
    following = day + timedelta(days=1)
    while following.weekday() >= SATURDAY:
        following += timedelta(days=1)
    return following
