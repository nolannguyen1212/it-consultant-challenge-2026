import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Final, Literal, Protocol

import openai
from pydantic import BaseModel

from lookout.shared.model import SupplierEmail

AiStatus = Literal["ok", "unavailable", "invalid_output"]
LLM_TIMEOUT_SECONDS: Final = 20.0
EXTRACTION_INSTRUCTION: Final = (
    "You read supplier emails for a construction retailer. Extract the purchase order number, the confirmed "
    "delivery date, the confirmed quantity and the exact sentence the date comes from. Return null for anything "
    "not stated. Set dateIsExplicit to false when the date is vague, such as 'early next week'. Resolve relative "
    "dates against the received date given. Do not guess."
)


@dataclass(frozen=True)
class ExtractedFields:
    purchase_order_id: str | None
    delivery_date: date | None
    quantity: int | None
    date_is_explicit: bool
    evidence: str | None


EMPTY_FIELDS: Final = ExtractedFields(None, None, None, False, None)


@dataclass(frozen=True)
class ExtractorResult:
    ai_status: AiStatus
    fields: ExtractedFields


class Extractor(Protocol):
    def __call__(self, email: SupplierEmail) -> ExtractorResult: ...


def parse_fields(raw: object) -> ExtractedFields | None:
    if not isinstance(raw, dict):
        return None
    purchase_order_id = raw.get("purchaseOrderId")
    delivery_date = raw.get("deliveryDate")
    quantity = raw.get("quantity")
    date_is_explicit = raw.get("dateIsExplicit")
    evidence = raw.get("evidence")
    if not (purchase_order_id is None or isinstance(purchase_order_id, str)):
        return None
    if not (quantity is None or (isinstance(quantity, int) and not isinstance(quantity, bool))):
        return None
    if not isinstance(date_is_explicit, bool) or not (evidence is None or isinstance(evidence, str)):
        return None
    if delivery_date is not None and not isinstance(delivery_date, str):
        return None
    try:
        parsed_date = None if delivery_date is None else date.fromisoformat(delivery_date)
    except ValueError:
        return None
    return ExtractedFields(purchase_order_id, parsed_date, quantity, date_is_explicit, evidence)


def to_result(raw: object) -> ExtractorResult:
    fields = parse_fields(raw)
    return ExtractorResult("invalid_output", EMPTY_FIELDS) if fields is None else ExtractorResult("ok", fields)


class RecordedExtractor:
    def __init__(self, recorded_file: Path) -> None:
        loaded: object = json.loads(recorded_file.read_text(encoding="utf-8"))
        self.recorded: Mapping[str, object] = loaded if isinstance(loaded, dict) else {}

    def __call__(self, email: SupplierEmail) -> ExtractorResult:
        if email.email_id not in self.recorded:
            return ExtractorResult("unavailable", EMPTY_FIELDS)
        return to_result(self.recorded[email.email_id])


class ExtractionOutput(BaseModel):
    purchaseOrderId: str | None
    deliveryDate: str | None
    quantity: int | None
    dateIsExplicit: bool
    evidence: str | None


class LlmExtractor:
    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        self.client = openai.OpenAI(api_key=api_key, base_url=base_url, timeout=LLM_TIMEOUT_SECONDS, max_retries=1)
        self.model = model

    def __call__(self, email: SupplierEmail) -> ExtractorResult:
        prompt = f"Received: {email.received_at.isoformat()}\nSubject: {email.subject}\n\n{email.body}"
        try:
            completion = self.client.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": EXTRACTION_INSTRUCTION},
                    {"role": "user", "content": prompt},
                ],
                response_format=ExtractionOutput,
            )
        except openai.APIError:
            return ExtractorResult("unavailable", EMPTY_FIELDS)
        except ValueError:
            return ExtractorResult("invalid_output", EMPTY_FIELDS)
        parsed = completion.choices[0].message.parsed if completion.choices else None
        if parsed is None:
            return ExtractorResult("invalid_output", EMPTY_FIELDS)
        return to_result(parsed.model_dump())
