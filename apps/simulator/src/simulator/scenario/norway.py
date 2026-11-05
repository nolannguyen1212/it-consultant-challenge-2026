from simulator.scenario.catalog import at, nov
from simulator.scenario.orders import Customer, Line, OrderSpec, delivered, picking


def norway_orders() -> list[OrderSpec]:
    return [
        OrderSpec(
            "NO",
            "3001",
            "NO-301",
            Customer("C-3001", "Berg Construction AS", "business"),
            at(13, "09:00"),
            nov(19),
            "08-12",
            "4 Test Avenue, Oslo",
            (
                Line(1, "10007", 20, picking(at(17, "22:00"), at(18, "14:00"), at(18, "14:45"), at(18, "15:00"))),
                Line(2, "10001", 40, picking(at(13, "09:05"), at(18, "15:00"), at(18, "15:30"), at(18, "15:45"))),
            ),
            "Nordfrakt",
            delivered(at(13, "09:10"), at(19, "06:40"), at(19, "10:20")),
        ),
    ]
