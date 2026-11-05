from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Self

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from simulator.client import ApiUnavailable, SentBatch
from simulator.demo_week import DEMO_END, DEMO_START, LIVE_END
from simulator.live import DEFAULT_SPEED, SPEEDS, Live, LiveMode, Speed
from simulator.player import InvalidMove, PresetState, StepReport


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, frozen=True)


class AdvanceRequest(Schema):
    preset: str | None = None
    minutes: int | None = None


class PlayRequest(Schema):
    speed: Speed = DEFAULT_SPEED


class PresetSchema(Schema):
    name: str
    at: datetime
    available: bool

    @classmethod
    def of(cls, state: PresetState) -> Self:
        return cls(name=state.preset.name, at=state.preset.moment, available=state.available)


class SentBatchSchema(Schema):
    country: str
    system: str
    accepted: int
    duplicates: int
    quarantined: int

    @classmethod
    def of(cls, sent: SentBatch) -> Self:
        return cls(
            country=sent.country,
            system=sent.system,
            accepted=sent.accepted,
            duplicates=sent.duplicates,
            quarantined=sent.quarantined,
        )


class SimulatorSchema(Schema):
    position: datetime
    demo_start: datetime
    demo_end: datetime
    live_end: datetime
    mode: LiveMode
    speed: Speed
    speeds: list[Speed]
    last_error: str | None
    presets: list[PresetSchema]
    last_step: list[SentBatchSchema]

    @classmethod
    def of(cls, live: Live, report: StepReport | None = None) -> Self:
        state = live.snapshot()
        return cls(
            position=live.player.position(),
            demo_start=DEMO_START,
            demo_end=DEMO_END,
            live_end=LIVE_END,
            mode=state.mode,
            speed=state.speed,
            speeds=list(SPEEDS),
            last_error=state.last_error,
            presets=[PresetSchema.of(state) for state in live.player.presets()],
            last_step=[] if report is None else [SentBatchSchema.of(sent) for sent in report.sent],
        )


def error_response(_: Request, error: Exception) -> JSONResponse:
    if isinstance(error, InvalidMove):
        return JSONResponse({"error": {"code": "invalid_request", "message": str(error)}}, status_code=400)
    if isinstance(error, ApiUnavailable):
        return JSONResponse({"error": {"code": "unavailable", "message": str(error)}}, status_code=503)
    raise error


def create_app(live: Live) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        live.pause()

    app = FastAPI(title="Lookout simulator", lifespan=lifespan)
    app.add_exception_handler(InvalidMove, error_response)
    app.add_exception_handler(ApiUnavailable, error_response)

    @app.get("/simulator")
    def get_state() -> SimulatorSchema:
        return SimulatorSchema.of(live)

    @app.post("/simulator/advance")
    def advance(request: AdvanceRequest) -> SimulatorSchema:
        return SimulatorSchema.of(live, live.player.advance(request.preset, request.minutes))

    @app.post("/simulator/play")
    def play(request: PlayRequest) -> SimulatorSchema:
        live.play(request.speed)
        return SimulatorSchema.of(live)

    @app.post("/simulator/pause")
    def pause() -> SimulatorSchema:
        live.pause()
        return SimulatorSchema.of(live)

    return app
