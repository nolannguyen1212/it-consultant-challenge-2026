from fastapi import APIRouter

from lookout.api.schemas import KpisSchema, MessageSchema, OverviewSchema, QuarantineSchema
from lookout.service import Lookout
from lookout.shared.model import Country


def reports_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["reports"])

    @router.get("/outbox")
    def outbox() -> list[MessageSchema]:
        return MessageSchema.all(sorted(service.messages(), key=lambda message: message.created_at, reverse=True))

    @router.get("/kpis")
    def kpis(country: Country | None = None, store_id: str | None = None) -> KpisSchema:
        return KpisSchema.of(service.kpis(country, store_id))

    @router.get("/overview")
    def overview(country: Country) -> OverviewSchema:
        return OverviewSchema.of(service.overview(country))

    @router.get("/quarantine")
    def quarantine(country: Country | None = None) -> list[QuarantineSchema]:
        return [QuarantineSchema.of(record) for record in service.quarantine(country)]

    return router
