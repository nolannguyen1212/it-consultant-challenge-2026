from fastapi import APIRouter
from fastapi.responses import JSONResponse

from lookout.api.responses import Json, error
from lookout.api.serializers import message_json, order_json, order_summary
from lookout.service import Lookout


def orders_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/orders")
    def orders(q: str | None = None, store_id: str | None = None) -> list[Json]:
        state = service.state()
        query = (q or "").strip().lower()
        return [
            order_summary(view, state.flags[order_id])
            for order_id, view in state.views.items()
            if (store_id is None or view.order.store_id == store_id)
            and (not query or query in order_id or query in view.customer.name.lower())
        ]

    @router.get("/orders/{order_id}", response_model=None)
    def order(order_id: str) -> Json | JSONResponse:
        state = service.state()
        view = state.views.get(order_id)
        if view is None:
            return error("not_found", f"order {order_id} not found")
        now = service.now()
        messages = [
            message_json(message)
            for message in service.plan_repository.messages()
            if message.order_id == order_id and message.created_at <= now
        ]
        found = state.tasks.get(order_id)
        return {
            **order_json(view, state.flags[order_id]),
            "taskStatus": None if found is None else found.status,
            "messages": messages,
        }

    return router
