from fastapi import FastAPI

from lookout.api.routes.clock import clock_router
from lookout.api.routes.emails import emails_router
from lookout.api.routes.orders import orders_router
from lookout.api.routes.reference import reference_router
from lookout.api.routes.reports import reports_router
from lookout.api.routes.tasks import tasks_router
from lookout.emails.extraction import Extractor, LlmExtractor, RecordedExtractor
from lookout.service import Lookout
from lookout.shared.config import Config, load_config
from lookout.shared.database import connect


def default_extractor(config: Config) -> Extractor:
    if config.email_reader_mode == "live":
        return LlmExtractor(config.llm_api_key, config.llm_base_url, config.llm_model)
    return RecordedExtractor(config.seed_dir / "recorded-extractions.json")


def create_app(config: Config | None = None, extractor: Extractor | None = None) -> FastAPI:
    settings = config or load_config()
    service = Lookout(connect(settings.database_path), extractor or default_extractor(settings))
    app = FastAPI(title="Lookout")
    app.include_router(clock_router(service))
    app.include_router(tasks_router(service))
    app.include_router(orders_router(service))
    app.include_router(emails_router(service))
    app.include_router(reports_router(service))
    app.include_router(reference_router(service))
    return app
