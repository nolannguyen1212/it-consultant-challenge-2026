from datetime import timedelta

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from lookout.api.requests import ClockRequest
from lookout.api.responses import Json, error
from lookout.api.serializers import iso
from lookout.orders.clock import DEMO_END, DEMO_START, PRESETS
from lookout.service import Lookout


def clock_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/clock")
    def get_clock() -> Json:
        return {
            "now": iso(service.now()),
            "start": iso(DEMO_START),
            "end": iso(DEMO_END),
            "presets": [{"name": preset.name, "at": iso(preset.moment)} for preset in PRESETS],
        }

    @router.post("/clock", response_model=None)
    def move_clock(request: ClockRequest) -> Json | JSONResponse:
        preset = next((preset for preset in PRESETS if preset.name == request.preset), None)
        if preset is not None:
            target = preset.moment
        elif request.minutes is not None:
            target = service.now() + timedelta(minutes=request.minutes)
        else:
            return error("invalid_request", "preset or minutes required")
        problem = service.set_clock(target)
        return error("invalid_request", problem) if problem else get_clock()

    @router.post("/reset")
    def reset() -> Json:
        service.reset()
        return get_clock()

    return router
