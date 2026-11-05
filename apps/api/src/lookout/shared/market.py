from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from typing import Final, Literal

from lookout.shared.model import DeliveryWindow


@dataclass(frozen=True)
class MarketSettings:
    country: str
    utc_offset: timezone
    planned_departure_time: time
    dispatch_cutoff_time: time
    reserve_lead_hours: int
    pick_lead_hours: int
    delivery_windows: tuple[DeliveryWindow, ...]


@dataclass(frozen=True)
class Store:
    store_id: str
    name: str
    city: str
    phone: str


@dataclass(frozen=True)
class Supplier:
    supplier_id: str
    name: str
    mail_address: str


WindowCode = Literal["08-12", "12-16"]
DELIVERY_WINDOWS: Final[Mapping[WindowCode, DeliveryWindow]] = {
    "08-12": DeliveryWindow(time(8), time(12)),
    "12-16": DeliveryWindow(time(12), time(16)),
}

SWEDEN: Final = MarketSettings(
    country="SE",
    utc_offset=timezone(timedelta(hours=1)),
    planned_departure_time=time(6, 30),
    dispatch_cutoff_time=time(7, 0),
    reserve_lead_hours=24,
    pick_lead_hours=12,
    delivery_windows=tuple(DELIVERY_WINDOWS.values()),
)
STORES: Final = {
    store.store_id: store
    for store in (
        Store("SE-101", "Uppsala Store", "Uppsala", "070-174 06 90"),
        Store("SE-102", "Vasteras Store", "Vasteras", "070-174 06 91"),
        Store("SE-103", "Orebro Store", "Orebro", "070-174 06 92"),
        Store("SE-104", "Norrkoping Store", "Norrkoping", "070-174 06 93"),
    )
}
SUPPLIERS: Final = {
    supplier.supplier_id: supplier
    for supplier in (
        Supplier("SUP-201", "Mixtek Machines Ltd", "order@mixtek.example"),
        Supplier("SUP-202", "Roofform Ltd", "anna@roofform.example"),
        Supplier("SUP-203", "Nordic Window Supply", "sales@nordicwindow.example"),
    )
}
DATA_START: Final = datetime(2026, 11, 9, tzinfo=SWEDEN.utc_offset)


def find_supplier(supplier_id: str | None) -> Supplier | None:
    return None if supplier_id is None else SUPPLIERS.get(supplier_id)


def window_code(window: DeliveryWindow) -> str:
    return f"{window.start:%H}-{window.end:%H}"
