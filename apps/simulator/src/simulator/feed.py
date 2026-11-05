from dataclasses import dataclass
from datetime import datetime

from simulator.scenario.model import COUNTRIES, SOURCE_SYSTEMS, Country, Payload, Scenario, SourceSystem, SupplierEmail


@dataclass(frozen=True)
class Batch:
    country: Country
    system: SourceSystem
    records: tuple[Payload, ...]


@dataclass(frozen=True)
class Step:
    batches: tuple[Batch, ...]
    emails: tuple[SupplierEmail, ...]


def step(scenario: Scenario, after: datetime, until: datetime) -> Step:
    due = [record for record in scenario.records if after < record.at <= until]
    batches = tuple(
        Batch(country, system, tuple(record.payload for record in records))
        for country in COUNTRIES
        for system in SOURCE_SYSTEMS
        if (
            records := sorted(
                (record for record in due if record.country == country and record.system == system),
                key=lambda record: record.at,
            )
        )
    )
    emails = tuple(email for email in scenario.emails if after < email.received_at <= until)
    return Step(batches, emails)
