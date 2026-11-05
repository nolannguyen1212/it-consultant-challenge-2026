import random
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Final

from simulator.scenario.catalog import CARRIERS, PRODUCTS, SCHEDULES, STORE_CITIES, Product, departure, local, nov
from simulator.scenario.model import Country
from simulator.scenario.orders import Customer, Line, OrderSpec, WindowCode, delivered, picking, supplied

SEED: Final = 20261116
NORMAL_ORDERS: Final[Mapping[Country, range]] = {
    "SE": range(1101, 1111),
    "DK": range(2101, 2107),
    "NO": range(3101, 3107),
}
CUSTOMER_POOLS: Final[Mapping[Country, tuple[Customer, ...]]] = {
    "SE": (
        Customer("C-1201", "Ahlstrom Builders Ltd", "business"),
        Customer("C-1202", "Bergkvist Renovation Ltd", "business"),
        Customer("C-1203", "Forsberg Roofing Ltd", "business"),
        Customer("C-1204", "Lena Wallin", "consumer"),
    ),
    "DK": (
        Customer("C-2201", "Jensen Tagdaekning ApS", "business"),
        Customer("C-2202", "Sofie Nielsen", "consumer"),
        Customer("C-2203", "Kjaer Byg ApS", "business"),
    ),
    "NO": (
        Customer("C-3201", "Haugen Bygg AS", "business"),
        Customer("C-3202", "Ingrid Dahl", "consumer"),
        Customer("C-3203", "Solberg Tak AS", "business"),
    ),
}
STREETS: Final = ("Example Road", "Sample Street", "Test Avenue", "Fiction Street", "Model Way")
CREATED_TIMES: Final = ("08:15", "09:40", "11:05", "13:30", "15:20")
PICK_TIMES: Final = ("15:00", "15:30", "16:00", "16:30", "17:00")


def normal_orders() -> list[OrderSpec]:
    rng = random.Random(SEED)
    return [
        normal_order(rng, country, str(order_number))
        for country, numbers in NORMAL_ORDERS.items()
        for order_number in numbers
    ]


def normal_order(rng: random.Random, country: Country, order_id: str) -> OrderSpec:
    store_id = rng.choice(sorted(STORE_CITIES[country]))
    promised = nov(rng.randint(16, 20))
    window: WindowCode = rng.choice(("08-12", "12-16"))
    created_at = local(promised - timedelta(days=rng.randint(3, 5)), rng.choice(CREATED_TIMES))
    skus = rng.sample(sorted(PRODUCTS), rng.randint(1, 3))
    lines = tuple(normal_line(rng, index + 1, PRODUCTS[sku], created_at, promised) for index, sku in enumerate(skus))
    dispatched = departure(country, promised) + timedelta(
        minutes=rng.choice(SCHEDULES[country].dispatch_window_minutes)
    )
    window_start = local(promised, "08:00" if window == "08-12" else "12:00")
    return OrderSpec(
        country,
        order_id,
        store_id,
        rng.choice(CUSTOMER_POOLS[country]),
        created_at,
        promised,
        window,
        f"{rng.randint(1, 60)} {rng.choice(STREETS)}, {STORE_CITIES[country][store_id]}",
        lines,
        CARRIERS[int(order_id) % 2],
        delivered(
            created_at + timedelta(minutes=10), dispatched, window_start + timedelta(minutes=5 * rng.randint(6, 42))
        ),
    )


def normal_line(rng: random.Random, line_no: int, product: Product, created_at: datetime, promised: date) -> Line:
    quantity = rng.randint(product.min_quantity, product.max_quantity)
    if product.fulfilled_from == "supplier":
        confirmed = promised - timedelta(days=rng.choice((1, 2)))
        return Line(
            line_no,
            product.sku,
            quantity,
            supplied(created_at + timedelta(minutes=20), local(confirmed, "11:00")),
            ((local(created_at.date() + timedelta(days=1), "10:00"), confirmed),),
        )
    reserved = (
        created_at + timedelta(minutes=5)
        if product.fulfilled_from == "store"
        else local(created_at.date() + timedelta(days=1), "09:00")
    )
    pick_started = local(promised - timedelta(days=1), rng.choice(PICK_TIMES))
    return Line(
        line_no,
        product.sku,
        quantity,
        picking(reserved, pick_started, pick_started + timedelta(minutes=40), pick_started + timedelta(minutes=55)),
    )
