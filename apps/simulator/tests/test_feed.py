from simulator.demo_week import DATA_START, DEMO_END, DEMO_START
from simulator.feed import step
from simulator.scenario.build import build_scenario
from simulator.scenario.catalog import at


def test_steps_split_cleanly() -> None:
    scenario = build_scenario()
    middle = at(17, "12:00")
    whole = step(scenario, DEMO_START, DEMO_END)
    first, second = step(scenario, DEMO_START, middle), step(scenario, middle, DEMO_END)
    count = sum(len(batch.records) for batch in whole.batches)
    assert count == sum(len(batch.records) for batch in [*first.batches, *second.batches])
    assert len(whole.emails) == len(first.emails) + len(second.emails)


def test_orders_are_sent_before_their_events_in_every_country() -> None:
    planned = step(build_scenario(), DATA_START, DEMO_END)
    for country in ("SE", "DK", "NO"):
        systems = [batch.system for batch in planned.batches if batch.country == country]
        assert systems[0] == "order-system"


def test_the_scenario_is_the_same_on_every_build() -> None:
    assert build_scenario() == build_scenario()


def test_every_country_has_orders() -> None:
    orders = [record for record in build_scenario().records if record.system == "order-system"]
    assert {record.country for record in orders} == {"SE", "DK", "NO"}
    assert len(orders) == 7 + 10 + 2 + 6 + 1 + 6
