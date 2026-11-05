from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from lookout.api.routes.clock import clock_router
from lookout.api.routes.emails import emails_router
from lookout.api.routes.orders import orders_router
from lookout.api.routes.reference import reference_router
from lookout.api.routes.reports import reports_router
from lookout.api.routes.tasks import tasks_router
from lookout.api.schemas import ErrorBody, ErrorDetail
from lookout.emails.extraction import Extractor, LlmExtractor, RecordedExtractor
from lookout.service import Lookout
from lookout.shared.config import Config, load_config
from lookout.shared.database import connect
from lookout.shared.errors import ErrorCode, LookoutError

ERROR_STATUS: dict[ErrorCode, int] = {"invalid_request": 400, "not_found": 404, "conflict": 409}


def default_extractor(config: Config) -> Extractor:
    if config.email_reader_mode == "live":
        return LlmExtractor(config.llm_api_key, config.llm_base_url, config.llm_model)
    return RecordedExtractor(config.seed_dir / "recorded-extractions.json")


def error_response(_: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, LookoutError):
        raise error
    body = ErrorBody(error=ErrorDetail(code=error.code, message=error.message))
    return JSONResponse(body.model_dump(by_alias=True), status_code=ERROR_STATUS[error.code])


def create_app(config: Config | None = None, extractor: Extractor | None = None) -> FastAPI:
    settings = config or load_config()
    service = Lookout(connect(settings.database_path), extractor or default_extractor(settings))
    app = FastAPI(title="Lookout")
    app.add_exception_handler(LookoutError, error_response)
    for router in (
        clock_router(service),
        tasks_router(service),
        orders_router(service),
        emails_router(service),
        reports_router(service),
        reference_router(),
    ):
        app.include_router(router)
    return app
