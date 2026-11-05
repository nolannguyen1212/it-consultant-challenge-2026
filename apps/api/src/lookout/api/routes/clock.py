from fastapi import APIRouter

from lookout.api.requests import ClockRequest
from lookout.api.schemas import ClockSchema
from lookout.service import Lookout


def clock_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["clock"])

    @router.get("/clock")
    def get_clock() -> ClockSchema:
        return ClockSchema.of(service.now())

    @router.post("/clock")
    def move_clock(request: ClockRequest) -> ClockSchema:
        return ClockSchema.of(service.move_clock(request.preset, request.minutes))

    @router.post("/reset")
    def reset() -> ClockSchema:
        service.reset()
        return ClockSchema.of(service.now())

    return router
