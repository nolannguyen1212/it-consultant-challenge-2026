from fastapi import APIRouter

from lookout.api.ingest_schemas import EmailsRequest, IngestResult, RecordsRequest, SyncRequest, SyncResult
from lookout.ingest.service import IngestService
from lookout.shared.model import SourceName


def ingest_router(ingest: IngestService) -> APIRouter:
    router = APIRouter(prefix="/ingest", tags=["ingest"])

    def records_route(path: str, source: SourceName) -> None:
        @router.post(f"/{{country}}/{path}", name=f"ingest_{source}")
        def ingest_records(country: str, request: RecordsRequest) -> IngestResult:
            return IngestResult.of_batch(ingest.ingest_records(country, source, request.records))

    records_route("order-system", "order_system")
    records_route("warehouse", "warehouse")
    records_route("purchasing", "purchasing")
    records_route("carrier", "carrier")

    @router.post("/supplier-emails")
    def ingest_emails(request: EmailsRequest) -> IngestResult:
        return IngestResult.of_emails(ingest.ingest_emails([email.to_email() for email in request.emails]))

    @router.post("/sync")
    def sync(request: SyncRequest) -> SyncResult:
        return SyncResult(now=ingest.sync(request.synced_to))

    return router
