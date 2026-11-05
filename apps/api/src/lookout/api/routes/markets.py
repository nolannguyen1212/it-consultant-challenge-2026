from fastapi import APIRouter

from lookout.api.schemas import MarketSchema, StatusSchema, SupplierSchema
from lookout.ingest.freshness import FreshnessRepository
from lookout.shared.clock import ClockMode
from lookout.shared.market import MARKETS, SUPPLIERS


def markets_router(freshness: FreshnessRepository, clock: ClockMode) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["markets"])

    @router.get("/status")
    def status() -> StatusSchema:
        return StatusSchema(now=freshness.synced_to(), clock=clock)

    @router.get("/markets")
    def list_markets() -> list[MarketSchema]:
        return [MarketSchema.of(market) for market in MARKETS.values()]

    @router.get("/suppliers")
    def list_suppliers() -> list[SupplierSchema]:
        return [SupplierSchema.of(supplier) for supplier in SUPPLIERS.values()]

    return router
