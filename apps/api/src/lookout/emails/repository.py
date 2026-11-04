import json
import sqlite3
from datetime import datetime
from typing import get_args

from lookout.emails.checks import CheckName, CheckResult, Extraction
from lookout.emails.extraction import AiStatus, ExtractedFields
from lookout.emails.review import Decision, Review
from lookout.shared.database import closed_value, optional_date, optional_int, optional_text


class EmailRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def extractions(self) -> dict[str, Extraction]:
        rows = self.connection.execute("SELECT email_id, ai_status, fields, checks FROM extractions").fetchall()
        return {
            str(row[0]): Extraction(
                str(row[0]), ai_status(row[1]), fields_from_json(str(row[2])), checks_from_json(str(row[3]))
            )
            for row in rows
        }

    def save_extraction(self, extraction: Extraction) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT OR REPLACE INTO extractions VALUES (?, ?, ?, ?)",
                (
                    extraction.email_id,
                    extraction.ai_status,
                    fields_to_json(extraction.fields),
                    json.dumps([[check.name, check.passed] for check in extraction.checks]),
                ),
            )

    def reviews(self) -> dict[str, Review]:
        rows = self.connection.execute("SELECT * FROM reviews").fetchall()
        return {
            str(row[0]): Review(
                str(row[0]),
                decision(row[1]),
                optional_text(row[2]),
                optional_date(row[3]),
                optional_int(row[4]),
                str(row[5]),
                datetime.fromisoformat(str(row[6])),
            )
            for row in rows
        }

    def save_review(self, review: Review) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    review.email_id,
                    review.decision,
                    review.purchase_order_id,
                    None if review.delivery_date is None else review.delivery_date.isoformat(),
                    review.quantity,
                    review.reviewed_by,
                    review.reviewed_at.isoformat(),
                ),
            )

    def clear(self) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM reviews")
            self.connection.execute("DELETE FROM extractions")


def ai_status(value: object) -> AiStatus:
    return closed_value(value, get_args(AiStatus))


def decision(value: object) -> Decision:
    return closed_value(value, get_args(Decision))


def check_name(value: object) -> CheckName:
    return closed_value(value, get_args(CheckName))


def fields_to_json(fields: ExtractedFields) -> str:
    return json.dumps(
        {
            "purchaseOrderId": fields.purchase_order_id,
            "deliveryDate": None if fields.delivery_date is None else fields.delivery_date.isoformat(),
            "quantity": fields.quantity,
            "dateIsExplicit": fields.date_is_explicit,
            "evidence": fields.evidence,
        },
        ensure_ascii=False,
    )


def fields_from_json(text: str) -> ExtractedFields:
    raw: object = json.loads(text)
    if not isinstance(raw, dict):
        raise ValueError("stored fields are not an object")
    return ExtractedFields(
        optional_text(raw.get("purchaseOrderId")),
        optional_date(raw.get("deliveryDate")),
        optional_int(raw.get("quantity")),
        raw.get("dateIsExplicit") is True,
        optional_text(raw.get("evidence")),
    )


def checks_from_json(text: str) -> tuple[CheckResult, ...]:
    raw: object = json.loads(text)
    if not isinstance(raw, list):
        raise ValueError("stored checks are not a list")
    return tuple(CheckResult(check_name(item[0]), item[1] is True) for item in raw if isinstance(item, list))
