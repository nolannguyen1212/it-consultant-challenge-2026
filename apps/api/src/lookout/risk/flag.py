from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Final, Literal

RuleId = Literal["SUPPLIER_LATE", "STOCK_NOT_RESERVED", "PICK_NOT_STARTED", "NOT_DISPATCHED", "DELIVERY_FAILED"]
RULE_NAMES: Final[Mapping[RuleId, str]] = {
    "SUPPLIER_LATE": "Supplier late",
    "STOCK_NOT_RESERVED": "Stock not reserved",
    "PICK_NOT_STARTED": "Picking not started",
    "NOT_DISPATCHED": "Not dispatched",
    "DELIVERY_FAILED": "Delivery failed",
}


@dataclass(frozen=True)
class Flag:
    flag_id: str
    rule_id: RuleId
    order_id: str
    store_id: str
    target_id: str
    detected_at: datetime
    cleared_at: datetime | None
    clear_reason: str | None
    reason: str
    suggested_fix: str
    confirmed_date: date | None = None
    suggested_date: date | None = None

    @property
    def active(self) -> bool:
        return self.cleared_at is None
