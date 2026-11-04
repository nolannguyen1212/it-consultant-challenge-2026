import json
from datetime import date, datetime

from lookout.orders.clock import DEMO_END
from lookout.orders.timeline import Snapshot, order_view, order_views
from lookout.risk.flag import Flag
from lookout.risk.rules import evaluate
from lookout.shared.config import Config
from lookout.shared.market import SWEDEN
from lookout.shared.model import SourceData, TimelineEvent


def at(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 11, day, hour, minute, tzinfo=SWEDEN.utc_offset)


def flags_at(source: SourceData, order_id: str, now: datetime, extra: tuple[TimelineEvent, ...] = ()) -> list[Flag]:
    view = order_view(Snapshot(source, extra, now), order_id)
    assert view is not None
    return evaluate(view, SWEDEN)


def email_confirmation(confirmed: date, moment: datetime) -> TimelineEvent:
    return TimelineEvent(
        f"evt-test-{moment.isoformat()}",
        "1007",
        "supplier_confirmed",
        moment,
        "supplier_email",
        line_id="1007-1",
        confirmed_date=confirmed,
    )


def test_scenarios_produce_exactly_the_expected_flags(config: Config, source: SourceData) -> None:
    expected = json.loads((config.seed_dir / "expected-results.json").read_text(encoding="utf-8"))["flags"]
    actual = [
        {
            "orderId": flag.order_id,
            "ruleId": flag.rule_id,
            "target": flag.target_id,
            "raised": flag.detected_at.isoformat(),
            "cleared": None if flag.cleared_at is None else flag.cleared_at.isoformat(),
        }
        for view in order_views(Snapshot(source, (), DEMO_END))
        for flag in evaluate(view, SWEDEN)
    ]
    assert sorted(actual, key=str) == sorted(expected, key=str)


def test_supplier_late_appears_only_once_the_confirmation_is_known(source: SourceData) -> None:
    assert flags_at(source, "1001", at(16, 7, 44)) == []
    [flag] = flags_at(source, "1001", at(16, 8))
    assert (
        flag.reason
        == "Line 3 (Concrete mixer 140 L) confirmed by Mixtek Machines Ltd for Thu 19 Nov; promised Wed 18 Nov"
    )
    assert flag.suggested_fix.startswith("Split: deliver lines 1, 2 on Wed 18 Nov and line 3 on Thu 19 Nov")


def test_deadline_rule_is_raised_at_the_deadline_and_cleared_by_the_fix(source: SourceData) -> None:
    assert flags_at(source, "1002", at(17, 6, 29)) == []
    [raised] = flags_at(source, "1002", at(17, 6, 30))
    assert raised.active
    [cleared] = flags_at(source, "1002", at(17, 12))
    assert (cleared.cleared_at, cleared.clear_reason) == (at(17, 10, 5), "reserved")


def test_jumping_past_a_deadline_and_its_fix_still_records_the_flag(source: SourceData) -> None:
    [flag] = flags_at(source, "1004", at(20, 18))
    assert (flag.detected_at, flag.cleared_at) == (at(17, 7), at(17, 9, 30))


def test_supplier_date_on_the_promised_day_is_late_and_the_day_before_is_not(source: SourceData) -> None:
    promised = source.orders["1007"].promised_date
    late = flags_at(source, "1007", at(16, 13), (email_confirmation(promised, at(16, 12)),))
    on_time = flags_at(source, "1007", at(16, 13), (email_confirmation(date(2026, 11, 19), at(16, 12)),))
    assert [flag.rule_id for flag in late] == ["SUPPLIER_LATE"]
    assert on_time == []


def test_a_later_on_time_confirmation_clears_supplier_late(source: SourceData) -> None:
    events = (email_confirmation(date(2026, 11, 21), at(16, 12)), email_confirmation(date(2026, 11, 19), at(17, 9)))
    [flag] = flags_at(source, "1007", at(17, 10), events)
    assert (flag.cleared_at, flag.clear_reason) == (at(17, 9), "new_confirmation")


def test_background_orders_raise_no_flags(source: SourceData) -> None:
    background = [view for view in order_views(Snapshot(source, (), DEMO_END)) if view.order.order_id >= "1101"]
    assert len(background) == 10
    assert all(evaluate(view, SWEDEN) == [] for view in background)


def test_order_1001_is_partly_delivered_after_wednesday(source: SourceData) -> None:
    view = order_view(Snapshot(source, (), at(18, 12)), "1001")
    assert view is not None
    assert view.status == "partly_delivered"
