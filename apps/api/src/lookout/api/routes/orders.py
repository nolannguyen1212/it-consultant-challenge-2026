from fastapi import APIRouter

from lookout.api.schemas import OrderDetailSchema, OrderSummarySchema
from lookout.service import Lookout


def orders_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["orders"])

    @router.get("/orders")
    def list_orders(q: str | None = None, store_id: str | None = None) -> list[OrderSummarySchema]:
        return [OrderSummarySchema.of(view, flags) for view, flags in service.orders(q, store_id)]

    @router.get("/orders/{order_id}")
    def get_order(order_id: str) -> OrderDetailSchema:
        return OrderDetailSchema.of_detail(service.order(order_id))

    return router
