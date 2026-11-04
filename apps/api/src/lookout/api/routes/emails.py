from fastapi import APIRouter
from fastapi.responses import JSONResponse

from lookout.api.requests import ReviewRequest
from lookout.api.responses import Json, error, outcome_error
from lookout.api.serializers import email_json
from lookout.emails.extraction import ExtractedFields
from lookout.emails.review import ReviewAction
from lookout.service import Lookout


def emails_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/emails")
    def emails() -> list[Json]:
        return [email_json(entry, service.source) for entry in service.emails()]

    @router.get("/emails/{email_id}", response_model=None)
    def email(email_id: str) -> Json | JSONResponse:
        entry = next((entry for entry in service.emails() if entry.email.email_id == email_id), None)
        if entry is None:
            return error("not_found", f"email {email_id} not found")
        return email_json(entry, service.source)

    @router.post("/emails/{email_id}/{action}", response_model=None)
    def review(email_id: str, action: ReviewAction, request: ReviewRequest) -> Json | JSONResponse:
        fields = ExtractedFields(request.purchaseOrderId, request.deliveryDate, request.quantity, True, None)
        outcome = service.review(email_id, action, fields, request.reviewedBy)
        return outcome_error(outcome) if isinstance(outcome, str) else email(email_id)

    return router
