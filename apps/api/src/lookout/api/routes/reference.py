from fastapi import APIRouter

from lookout.api.schemas import StoreSchema, SupplierSchema
from lookout.shared.market import STORES, SUPPLIERS


def reference_router() -> APIRouter:
    router = APIRouter(prefix="/api", tags=["reference"])

    @router.get("/stores")
    def list_stores() -> list[StoreSchema]:
        return [StoreSchema.of(store) for store in STORES.values()]

    @router.get("/suppliers")
    def list_suppliers() -> list[SupplierSchema]:
        return [SupplierSchema.of(supplier) for supplier in SUPPLIERS.values()]

    return router
