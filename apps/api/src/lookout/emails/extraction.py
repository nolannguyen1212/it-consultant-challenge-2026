import logging
from dataclasses import dataclass
from datetime import date
from typing import Final, Literal, Protocol, Self

import openai
from pydantic import BaseModel

from lookout.shared.model import SupplierEmail

AiStatus = Literal["ok", "unavailable", "invalid_output"]
LLM_TIMEOUT_SECONDS: Final = 20.0
LLM_MAX_RETRIES: Final = 3
LOGGER: Final = logging.getLogger(__name__)
EXTRACTION_INSTRUCTION: Final = (
    "You read supplier emails for a construction retailer. Extract the purchase order number, the confirmed "
    "delivery date, the confirmed quantity and the exact sentence the date comes from. Return null for anything "
    "not stated. Give deliveryDate as YYYY-MM-DD, or null when no exact date is stated. Set dateIsExplicit to "
    "false when the date is vague, such as 'early next week'. Resolve relative dates against the received date "
    "given. Do not guess."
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
        # A model sometimes copies a vague phrase such as "early next week" into the date. It said the date is not
        # explicit, so there is no date to keep. A non-ISO date it calls explicit is still a broken answer.
        if date_is_explicit:
            return None
        parsed_date = None
    return ExtractedFields(purchase_order_id, parsed_date, quantity, date_is_explicit, evidence)


def to_result(raw: object) -> ExtractorResult:
    fields = parse_fields(raw)
    return ExtractorResult("invalid_output", EMPTY_FIELDS) if fields is None else ExtractorResult("ok", fields)


class UnavailableExtractor:
    def __call__(self, email: SupplierEmail) -> ExtractorResult:
        return ExtractorResult("unavailable", EMPTY_FIELDS)


class ExtractionOutput(BaseModel):
    purchaseOrderId: str | None
    deliveryDate: str | None
    quantity: int | None
    dateIsExplicit: bool
    evidence: str | None


def prompt_for(email: SupplierEmail) -> str:
    return f"Received: {email.received_at.isoformat()}\nSubject: {email.subject}\n\n{email.body}"


class LlmExtractor:
    def __init__(self, client: openai.OpenAI, model: str) -> None:
        self.client = client
        self.model = model

    @classmethod
    def connect(cls, api_key: str, base_url: str, model: str) -> Self:
        client = openai.OpenAI(
            api_key=api_key, base_url=base_url, timeout=LLM_TIMEOUT_SECONDS, max_retries=LLM_MAX_RETRIES
        )
        return cls(client, model)

    def __call__(self, email: SupplierEmail) -> ExtractorResult:
        try:
            completion = self.client.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": EXTRACTION_INSTRUCTION},
                    {"role": "user", "content": prompt_for(email)},
                ],
                response_format=ExtractionOutput,
            )
        except openai.APIError as error:
            LOGGER.warning("LLM unavailable for %s: %s", email.email_id, type(error).__name__)
            return ExtractorResult("unavailable", EMPTY_FIELDS)
        except (openai.OpenAIError, ValueError) as error:
            LOGGER.warning("LLM answer for %s is not usable: %s", email.email_id, type(error).__name__)
            return ExtractorResult("invalid_output", EMPTY_FIELDS)
        parsed = completion.choices[0].message.parsed if completion.choices else None
        if parsed is None:
            return ExtractorResult("invalid_output", EMPTY_FIELDS)
        return to_result(parsed.model_dump())
