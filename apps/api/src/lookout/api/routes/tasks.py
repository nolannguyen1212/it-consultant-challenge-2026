from fastapi import APIRouter
from fastapi.responses import JSONResponse

from lookout.actions.plans import Plan
from lookout.actions.tasks import TaskStatus
from lookout.api.requests import PlanRequest, plan_content
from lookout.api.responses import Json, error, outcome_error
from lookout.api.serializers import task_json, task_summary
from lookout.service import Lookout


def tasks_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/tasks")
    def tasks(store_id: str | None = None, status: TaskStatus | None = None) -> list[Json]:
        state = service.state()
        selected = [
            task
            for task in state.tasks.values()
            if (store_id is None or task.view.order.store_id == store_id) and (status is None or task.status == status)
        ]
        selected.sort(key=lambda task: (task.status != "open", task.view.order.promised_date, task.task_id))
        return [task_summary(task) for task in selected]

    @router.get("/tasks/{order_id}", response_model=None)
    def task(order_id: str) -> Json | JSONResponse:
        found = service.state().tasks.get(order_id)
        if found is None:
            return error("not_found", f"no task for order {order_id}")
        now = service.now()
        messages = [
            message
            for message in service.plan_repository.messages()
            if message.order_id == order_id and message.created_at <= now
        ]
        return task_json(found, messages)

    @router.post("/tasks/{order_id}/plan", response_model=None)
    def confirm_plan(order_id: str, request: PlanRequest) -> Json | JSONResponse:
        content = plan_content(request)
        if isinstance(content, str):
            return error("invalid_request", content)
        outcome = service.confirm_plan(order_id, content, request.confirmedBy)
        if not isinstance(outcome, Plan):
            return outcome_error(outcome)
        return task(order_id)

    return router
