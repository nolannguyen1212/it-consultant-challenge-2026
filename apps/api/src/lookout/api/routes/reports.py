from fastapi import APIRouter

from lookout.api.schemas import KpisSchema, MessageSchema, QuarantineSchema
from lookout.service import Lookout


def reports_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["reports"])

    @router.get("/outbox")
    def outbox() -> list[MessageSchema]:
        return MessageSchema.all(sorted(service.messages(), key=lambda message: message.created_at, reverse=True))

    @router.get("/kpis")
    def kpis(store_id: str | None = None) -> KpisSchema:
        return KpisSchema.of(service.kpis(store_id))

    @router.get("/quarantine")
    def quarantine() -> list[QuarantineSchema]:
        return [QuarantineSchema.of(record) for record in service.quarantine()]

    return router
