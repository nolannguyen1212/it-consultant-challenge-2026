from simulator.scenario.catalog import at, nov
from simulator.scenario.orders import Customer, Line, OrderSpec, delivered, failed, picking, supplied


def denmark_orders() -> list[OrderSpec]:
    return [
        OrderSpec(
            "DK",
            "2001",
            "DK-201",
            Customer("C-2001", "Hansen Builders ApS", "business"),
            at(12, "10:00"),
            nov(18),
            "12-16",
            "9 Example Road, Copenhagen",
            (
                Line(1, "10004", 30, picking(at(12, "10:05"), at(17, "15:00"), at(17, "15:40"), at(17, "15:55"))),
                Line(2, "10009", 2, supplied(at(12, "10:20"), at(17, "11:00")), ((at(13, "09:00"), nov(17)),)),
            ),
            "Roadline",
            delivered(at(12, "10:30"), at(18, "05:50"), at(18, "13:10")),
        ),
        OrderSpec(
            "DK",
            "2002",
            "DK-202",
            Customer("C-2002", "Mette Lund", "consumer"),
            at(12, "14:00"),
            nov(17),
            "08-12",
            "12 Sample Street, Aarhus",
            (Line(1, "10012", 25, picking(at(13, "09:00"), at(16, "14:00"), at(16, "14:40"), at(16, "14:55"))),),
            "Nordfrakt",
            failed(at(12, "14:10"), at(17, "05:55"), at(17, "10:40")),
            failure_reason="Site gate locked",
        ),
    ]
