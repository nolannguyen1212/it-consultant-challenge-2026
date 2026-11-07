import json
from collections.abc import Callable

import httpx2
import openai

from lookout.emails.extraction import EMPTY_FIELDS, EXTRACTION_INSTRUCTION, LLM_MAX_RETRIES, LlmExtractor, prompt_for
from lookout.shared.model import SupplierEmail
from tests.support import at

EMAIL = SupplierEmail(
    "email-001",
    "anna@roofform.example",
    "Your order PO-1006-1",
    at(16, "09:10"),
    "so the 400 roof tiles will reach your store on Friday 20 November.",
)
ANSWER = {
    "purchaseOrderId": "PO-1006-1",
    "deliveryDate": "2026-11-20",
    "quantity": 400,
    "dateIsExplicit": True,
    "evidence": "so the 400 roof tiles will reach your store on Friday 20 November.",
}
Handler = Callable[[httpx2.Request], httpx2.Response]


def extractor_with(handler: Handler, max_retries: int = 0) -> LlmExtractor:
    client = openai.OpenAI(
        api_key="test-key",
        base_url="https://llm.test/v1/",
        max_retries=max_retries,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    return LlmExtractor(client, "claude-test")


def completion(content: str, finish_reason: str = "stop") -> httpx2.Response:
    choice = {"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": finish_reason}
    body = {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 0,
        "model": "claude-test",
        "choices": [choice],
    }
    return httpx2.Response(200, json=body)


def answering(content: str, finish_reason: str = "stop") -> Handler:
    return lambda _: completion(content, finish_reason)


def test_a_valid_answer_becomes_extracted_fields() -> None:
    result = extractor_with(answering(json.dumps(ANSWER)))(EMAIL)
    assert result.ai_status == "ok"
    assert (result.fields.purchase_order_id, str(result.fields.delivery_date), result.fields.quantity) == (
        "PO-1006-1",
        "2026-11-20",
        400,
    )
    assert result.fields.date_is_explicit is True


def test_only_the_email_is_sent_with_a_structured_output_schema() -> None:
    bodies: list[object] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return completion(json.dumps(ANSWER))

    extractor_with(handler)(EMAIL)
    [body] = bodies
    assert isinstance(body, dict)
    assert body["model"] == "claude-test"
    assert body["messages"] == [
        {"role": "system", "content": EXTRACTION_INSTRUCTION},
        {"role": "user", "content": prompt_for(EMAIL)},
    ]
    response_format = body["response_format"]
    assert isinstance(response_format, dict)
    assert response_format["type"] == "json_schema"


def test_a_vague_answer_keeps_the_missing_date_as_null() -> None:
    vague = {**ANSWER, "deliveryDate": None, "dateIsExplicit": False, "evidence": "early next week"}
    result = extractor_with(answering(json.dumps(vague)))(EMAIL)
    assert (result.ai_status, result.fields.delivery_date, result.fields.date_is_explicit) == ("ok", None, False)


def test_a_server_error_means_the_ai_is_unavailable() -> None:
    result = extractor_with(lambda _: httpx2.Response(503, json={"error": {"message": "overloaded"}}))(EMAIL)
    assert (result.ai_status, result.fields) == ("unavailable", EMPTY_FIELDS)


def test_a_network_failure_means_the_ai_is_unavailable() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("connection refused", request=request)

    assert extractor_with(handler)(EMAIL).ai_status == "unavailable"


def test_a_cut_off_answer_is_invalid_output() -> None:
    result = extractor_with(answering('{"purchaseOrderId": "PO-10', finish_reason="length"))(EMAIL)
    assert (result.ai_status, result.fields) == ("invalid_output", EMPTY_FIELDS)


def test_an_answer_that_is_not_the_schema_is_invalid_output() -> None:
    assert extractor_with(answering("The delivery is on Friday."))(EMAIL).ai_status == "invalid_output"


def test_a_date_that_is_not_iso_is_invalid_output() -> None:
    result = extractor_with(answering(json.dumps({**ANSWER, "deliveryDate": "Friday 20 November"})))(EMAIL)
    assert result.ai_status == "invalid_output"


def test_a_vague_phrase_in_the_date_of_a_vague_answer_means_no_date() -> None:
    vague = {**ANSWER, "deliveryDate": "early next week", "dateIsExplicit": False, "evidence": "early next week"}
    result = extractor_with(answering(json.dumps(vague)))(EMAIL)
    assert (result.ai_status, result.fields.delivery_date, result.fields.date_is_explicit) == ("ok", None, False)
    assert result.fields.purchase_order_id == "PO-1006-1"


def test_a_busy_model_is_retried_before_giving_up() -> None:
    answers = iter([httpx2.Response(503, json={"error": {"message": "overloaded"}}), completion(json.dumps(ANSWER))])
    result = extractor_with(lambda _: next(answers), max_retries=LLM_MAX_RETRIES)(EMAIL)
    assert result.ai_status == "ok"
