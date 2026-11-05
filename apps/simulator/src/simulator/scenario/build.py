from collections import Counter
from collections.abc import Mapping
from typing import Final

from simulator.scenario.catalog import at
from simulator.scenario.denmark import denmark_orders
from simulator.scenario.emails import SUPPLIER_EMAILS
from simulator.scenario.model import Country, Scenario, SourceRecord
from simulator.scenario.normal import normal_orders
from simulator.scenario.norway import norway_orders
from simulator.scenario.orders import event_payload, order_records
from simulator.scenario.sweden import sweden_orders

PHONE_FORMATS: Final[Mapping[Country, str]] = {
    "SE": "070-174 06 {number:02d}",
    "DK": "+45 0000 1{number:03d}",
    "NO": "+47 0000 1{number:03d}",
}
FIRST_PHONE_NUMBER: Final = 5


def build_scenario() -> Scenario:
    phones: dict[str, str] = {}
    issued: Counter[Country] = Counter()
    records: list[SourceRecord] = []
    for spec in [*sweden_orders(), *denmark_orders(), *norway_orders(), *normal_orders()]:
        if spec.customer.customer_id not in phones:
            number = FIRST_PHONE_NUMBER + issued[spec.country]
            phones[spec.customer.customer_id] = PHONE_FORMATS[spec.country].format(number=number)
            issued[spec.country] += 1
        records.extend(order_records(spec, phones[spec.customer.customer_id]))
    records.extend(invalid_records())
    return Scenario(tuple(sorted(records, key=lambda record: record.at)), SUPPLIER_EMAILS)


def invalid_records() -> list[SourceRecord]:
    moment = at(16, "09:00")
    return [
        SourceRecord("SE", "warehouse", moment, event_payload("9999", "stock_reserved", moment, 1)),
        SourceRecord("SE", "carrier", moment, event_payload("1101", "returned_to_sender", moment)),
    ]
