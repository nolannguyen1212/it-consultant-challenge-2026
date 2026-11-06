from dataclasses import replace
from datetime import date, time

import pytest

from lookout.emails.checks import CheckName, Extraction, run_checks
from lookout.emails.extraction import EMPTY_FIELDS, AiStatus, ExtractedFields
from lookout.emails.review import Review, ReviewAction, review_email, review_status
from lookout.shared.errors import Conflict, InvalidRequest
from lookout.shared.model import DeliveryWindow, Order, OrderLine, SourceData, SupplierEmail, TimelineEvent
from tests.support import at

LINE = OrderLine("1006-1", "1006", 1, "10008", "Concrete roof tile", 400, "pcs", "supplier", "SUP-202", "PO-1006-1")
ORDER = Order(
    "1006",
    "SE",
    "SE-102",
    "C-1006",
    "business",
    at(13, "08:00"),
    date(2026, 11, 19),
    DeliveryWindow(time(8), time(12)),
    "31 Example Road, Vasteras",
    (LINE,),
)
PO_PLACED = TimelineEvent("evt-po", "1006", "po_placed", at(13, "08:20"), "purchasing", line_id="1006-1")
SOURCE = SourceData({"1006": ORDER}, {}, {}, (PO_PLACED,), (), (), {})
EMAIL = SupplierEmail(
    "email-001",
    "anna@roofform.example",
    "Your order PO-1006-1",
    at(16, "09:10"),
    "Unfortunately we are delayed at the factory,\nso the 400 roof tiles will reach your store on Friday 20 November.",
)
CLEAR = ExtractedFields(
    "PO-1006-1", date(2026, 11, 20), 400, True, "so the 400 roof tiles will reach your store on Friday 20 November."
)


def failed_checks(fields: ExtractedFields, email: SupplierEmail = EMAIL, ai_status: AiStatus = "ok") -> set[CheckName]:
    return {check.name for check in run_checks(email, ai_status, fields, SOURCE) if not check.passed}


def test_a_clear_confirmation_passes_every_check() -> None:
    assert failed_checks(CLEAR) == set()


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        (replace(CLEAR, delivery_date=None), {"date_present", "date_plausible"}),
        (replace(CLEAR, date_is_explicit=False), {"date_explicit"}),
        (replace(CLEAR, delivery_date=date(2026, 11, 12)), {"date_plausible"}),
        (replace(CLEAR, delivery_date=date(2027, 2, 1)), {"date_plausible"}),
        (replace(CLEAR, quantity=300), {"quantity_matches"}),
        (replace(CLEAR, quantity=None), set()),
        (replace(CLEAR, evidence="the tiles will arrive on Monday"), {"evidence_in_email"}),
        (replace(CLEAR, evidence=None), {"evidence_in_email"}),
        (replace(CLEAR, evidence="so the 400 roof tiles   will reach\nyour store"), set()),
        (
            replace(CLEAR, purchase_order_id="PO-9999-1"),
            {"po_known", "sender_matches", "date_plausible", "quantity_matches"},
        ),
    ],
)
def test_each_check_catches_its_own_problem(fields: ExtractedFields, expected: set[CheckName]) -> None:
    assert failed_checks(fields) == expected


def test_a_sender_who_is_not_the_lines_supplier_fails() -> None:
    assert failed_checks(CLEAR, replace(EMAIL, sender="sales@nordicwindow.example")) == {"sender_matches"}


def test_without_an_ai_answer_the_email_needs_manual_entry() -> None:
    failed = failed_checks(EMPTY_FIELDS, ai_status="unavailable")
    assert {"ai_output_valid", "po_known", "date_present"} <= failed


def extraction(fields: ExtractedFields) -> Extraction:
    return Extraction(EMAIL.email_id, "ok", fields, run_checks(EMAIL, "ok", fields, SOURCE))


def review(
    fields: ExtractedFields,
    action: ReviewAction,
    entered: ExtractedFields = EMPTY_FIELDS,
    existing: Review | None = None,
) -> Review:
    return review_email(extraction(fields), existing, action, entered, "Coordinator Vasteras", at(16, "12:00"), SOURCE)


def test_status_comes_from_the_checks() -> None:
    assert review_status(extraction(CLEAR), None) == "ready_to_approve"
    assert review_status(extraction(replace(CLEAR, date_is_explicit=False)), None) == "needs_manual_entry"


def test_approve_keeps_the_extracted_fields_and_is_stamped_with_now() -> None:
    approved = review(CLEAR, "approve")
    assert (approved.decision, approved.delivery_date, approved.reviewed_at) == (
        "approved",
        date(2026, 11, 20),
        at(16, "12:00"),
    )


def test_approve_is_refused_when_a_check_fails() -> None:
    with pytest.raises(Conflict):
        review(replace(CLEAR, delivery_date=None), "approve")


def test_correct_stores_what_the_person_entered() -> None:
    entered = ExtractedFields("PO-1006-1", date(2026, 11, 21), 400, True, None)
    corrected = review(replace(CLEAR, delivery_date=None), "correct", entered)
    assert (corrected.decision, corrected.delivery_date) == ("corrected", date(2026, 11, 21))


@pytest.mark.parametrize(
    "entered",
    [
        ExtractedFields("PO-9999-1", date(2026, 11, 21), None, True, None),
        ExtractedFields("PO-1006-1", None, None, True, None),
        ExtractedFields("PO-1006-1", date(2026, 11, 12), None, True, None),
    ],
)
def test_correct_refuses_an_unknown_po_a_missing_date_or_a_date_before_the_order(entered: ExtractedFields) -> None:
    with pytest.raises(InvalidRequest):
        review(CLEAR, "correct", entered)


def test_a_reviewed_email_cannot_be_reviewed_again() -> None:
    with pytest.raises(Conflict):
        review(CLEAR, "reject", existing=review(CLEAR, "approve"))


def test_a_review_needs_a_reviewer_name() -> None:
    with pytest.raises(InvalidRequest):
        review_email(extraction(CLEAR), None, "approve", EMPTY_FIELDS, "  ", at(16, "12:00"), SOURCE)
