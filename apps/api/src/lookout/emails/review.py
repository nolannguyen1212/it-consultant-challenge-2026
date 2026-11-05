import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from lookout.emails.checks import Extraction, purchase_order_date
from lookout.emails.extraction import ExtractedFields
from lookout.shared.errors import Conflict, InvalidRequest
from lookout.shared.model import SourceData, TimelineEvent

Decision = Literal["approved", "corrected", "rejected"]
ReviewStatus = Literal["ready_to_approve", "needs_manual_entry", "approved", "corrected", "rejected"]
ReviewAction = Literal["approve", "correct", "reject"]


@dataclass(frozen=True)
class Review:
    email_id: str
    decision: Decision
    purchase_order_id: str | None
    delivery_date: date | None
    quantity: int | None
    reviewed_by: str
    reviewed_at: datetime


def review_status(extraction: Extraction, review: Review | None) -> ReviewStatus:
    if review is not None:
        return review.decision
    return "ready_to_approve" if extraction.all_checks_pass else "needs_manual_entry"


def review_email(
    extraction: Extraction,
    existing: Review | None,
    action: ReviewAction,
    fields: ExtractedFields,
    reviewed_by: str,
    now: datetime,
    source: SourceData,
) -> Review:
    if existing is not None:
        raise Conflict("email already reviewed")
    if not reviewed_by.strip():
        raise InvalidRequest("reviewer name required")
    status = review_status(extraction, None)
    if action == "approve":
        if status != "ready_to_approve":
            raise Conflict("approve is only allowed when every check passes; enter the fields instead")
        chosen = extraction.fields
        return Review(
            extraction.email_id,
            "approved",
            chosen.purchase_order_id,
            chosen.delivery_date,
            chosen.quantity,
            reviewed_by,
            now,
        )
    if action == "reject":
        return Review(extraction.email_id, "rejected", None, None, None, reviewed_by, now)
    error = validate_correction(fields, source)
    if error is not None:
        raise InvalidRequest(error)
    return Review(
        extraction.email_id,
        "corrected",
        fields.purchase_order_id,
        fields.delivery_date,
        fields.quantity,
        reviewed_by,
        now,
    )


def validate_correction(fields: ExtractedFields, source: SourceData) -> str | None:
    line = None if fields.purchase_order_id is None else source.supplier_line(fields.purchase_order_id)
    if line is None:
        return "unknown purchase order"
    if fields.delivery_date is None:
        return "delivery date required"
    ordered_on = purchase_order_date(source, line)
    if ordered_on is not None and fields.delivery_date < ordered_on:
        return "delivery date is before the purchase order date"
    return None


def confirmation_events(reviews: Sequence[Review], source: SourceData) -> tuple[TimelineEvent, ...]:
    events: list[TimelineEvent] = []
    for review in reviews:
        if review.decision == "rejected" or review.purchase_order_id is None:
            continue
        line = source.supplier_line(review.purchase_order_id)
        if line is None or review.email_id not in source.emails:
            continue
        digest = hashlib.sha1(f"supplier_email|{review.email_id}".encode()).hexdigest()[:12]
        events.append(
            TimelineEvent(
                event_id=f"evt-{digest}",
                order_id=line.order_id,
                type="supplier_confirmed",
                at=review.reviewed_at,
                source="supplier_email",
                line_id=line.line_id,
                confirmed_date=review.delivery_date,
                email_id=review.email_id,
            )
        )
    return tuple(events)
