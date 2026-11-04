from fastapi import APIRouter

from lookout.api.responses import Json
from lookout.service import Lookout
from lookout.shared.market import STORES, SUPPLIERS


def reference_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/stores")
    def stores() -> list[Json]:
        return [{"storeId": store.store_id, "name": store.name} for store in STORES.values()]

    @router.get("/suppliers")
    def suppliers() -> list[Json]:
        return [
            {"supplierId": supplier.supplier_id, "name": supplier.name, "email": supplier.mail_address}
            for supplier in SUPPLIERS.values()
        ]

    return router
