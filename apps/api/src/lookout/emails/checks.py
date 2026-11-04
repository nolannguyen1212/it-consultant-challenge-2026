from dataclasses import dataclass
from datetime import date, timedelta
from typing import Final, Literal

from lookout.emails.extraction import AiStatus, ExtractedFields, Extractor
from lookout.shared.market import find_supplier
from lookout.shared.model import OrderLine, SourceData, SupplierEmail

CheckName = Literal[
    "ai_output_valid",
    "po_known",
    "sender_matches",
    "date_present",
    "date_explicit",
    "date_plausible",
    "quantity_matches",
    "evidence_in_email",
]
PLAUSIBLE_DAYS_AHEAD: Final = 60


@dataclass(frozen=True)
class CheckResult:
    name: CheckName
    passed: bool


@dataclass(frozen=True)
class Extraction:
    email_id: str
    ai_status: AiStatus
    fields: ExtractedFields
    checks: tuple[CheckResult, ...]

    @property
    def all_checks_pass(self) -> bool:
        return all(check.passed for check in self.checks)


def extract(email: SupplierEmail, source: SourceData, extractor: Extractor) -> Extraction:
    result = extractor(email)
    return Extraction(
        email.email_id, result.ai_status, result.fields, run_checks(email, result.ai_status, result.fields, source)
    )


def run_checks(
    email: SupplierEmail, ai_status: AiStatus, fields: ExtractedFields, source: SourceData
) -> tuple[CheckResult, ...]:
    line = None if fields.purchase_order_id is None else source.supplier_line(fields.purchase_order_id)
    supplier = None if line is None else find_supplier(line.supplier_id)
    ordered_on = None if line is None else purchase_order_date(source, line)
    latest_plausible = (email.received_at + timedelta(days=PLAUSIBLE_DAYS_AHEAD)).date()
    plausible = (
        fields.delivery_date is not None
        and ordered_on is not None
        and ordered_on <= fields.delivery_date <= latest_plausible
    )
    results: dict[CheckName, bool] = {
        "ai_output_valid": ai_status == "ok",
        "po_known": line is not None,
        "sender_matches": supplier is not None and supplier.mail_address == email.sender,
        "date_present": fields.delivery_date is not None,
        "date_explicit": fields.date_is_explicit,
        "date_plausible": plausible,
        "quantity_matches": fields.quantity is None or (line is not None and fields.quantity == line.quantity),
        "evidence_in_email": fields.evidence is not None and normalised(fields.evidence) in normalised(email.body),
    }
    return tuple(CheckResult(name, passed) for name, passed in results.items())


def normalised(text: str) -> str:
    return " ".join(text.split())


def purchase_order_date(source: SourceData, line: OrderLine) -> date | None:
    placed = [event.at.date() for event in source.events if event.line_id == line.line_id and event.type == "po_placed"]
    return min(placed, default=None)
