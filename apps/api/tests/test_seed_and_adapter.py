import json
from datetime import datetime

from lookout.ingest.seed_generator import build_files
from lookout.shared.config import Config
from lookout.shared.market import SWEDEN
from lookout.shared.model import SourceData


def test_committed_seed_matches_generator(config: Config) -> None:
    for relative_path, content in build_files().items():
        assert (config.seed_dir / relative_path).read_text(encoding="utf-8") == content, relative_path


def test_every_order_is_stored_in_the_shared_database(source: SourceData) -> None:
    expected = [str(number) for number in [*range(1001, 1008), *range(1101, 1111)]]
    assert sorted(source.orders) == expected
    assert sorted(source.shipments) == expected


def test_invalid_records_are_quarantined(config: Config, source: SourceData) -> None:
    expected = json.loads((config.seed_dir / "expected-results.json").read_text(encoding="utf-8"))["quarantine"]
    assert [{"source": record.source, "reason": record.reason} for record in source.quarantine] == expected


def test_order_1001_joins_all_four_systems(source: SourceData) -> None:
    systems = {event.source for event in source.events if event.order_id == "1001"}
    assert systems == {"order_system", "warehouse", "purchasing", "carrier"}


def test_supplier_line_and_shipment_are_derived(source: SourceData) -> None:
    line = source.orders["1001"].lines[2]
    assert (line.purchase_order_id, line.supplier_id) == ("PO-1001-3", "SUP-201")
    assert source.shipments["1001"].dispatch_cutoff == datetime(2026, 11, 18, 7, 0, tzinfo=SWEDEN.utc_offset)
