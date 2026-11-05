from fastapi import APIRouter

from lookout.api.requests import ReviewRequest
from lookout.api.schemas import EmailSchema
from lookout.emails.review import ReviewAction
from lookout.service import Lookout


def emails_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["emails"])

    @router.get("/emails")
    def list_emails() -> list[EmailSchema]:
        return [EmailSchema.of(entry) for entry in service.emails()]

    @router.get("/emails/{email_id}")
    def get_email(email_id: str) -> EmailSchema:
        return EmailSchema.of(service.email(email_id))

    @router.post("/emails/{email_id}/{action}")
    def review_email(email_id: str, action: ReviewAction, request: ReviewRequest) -> EmailSchema:
        return EmailSchema.of(service.review(email_id, action, request.fields(), request.reviewed_by))

    return router
