from fastapi import APIRouter

from lookout.api.responses import Json
from lookout.api.serializers import iso, kpis_json, message_json
from lookout.service import Lookout


def reports_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/outbox")
    def outbox() -> list[Json]:
        now = service.now()
        return [message_json(message) for message in service.plan_repository.messages() if message.created_at <= now]

    @router.get("/kpis")
    def kpis(store_id: str | None = None) -> Json:
        return kpis_json(service.kpis(store_id))

    @router.get("/quarantine")
    def quarantine() -> list[Json]:
        now = service.now()
        return [
            {
                "source": record.source,
                "recordKey": record.record_key,
                "reason": record.reason,
                "raw": record.raw,
                "at": iso(record.at),
            }
            for record in service.source.quarantine
            if record.at <= now
        ]

    return router
