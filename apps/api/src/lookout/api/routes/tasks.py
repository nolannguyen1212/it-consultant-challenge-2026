from fastapi import APIRouter

from lookout.actions.tasks import TaskStatus
from lookout.api.requests import PlanRequest
from lookout.api.schemas import TaskSchema, TaskSummarySchema
from lookout.service import Lookout
from lookout.shared.model import Country


def tasks_router(service: Lookout) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["tasks"])

    @router.get("/tasks")
    def list_tasks(
        country: Country | None = None, store_id: str | None = None, status: TaskStatus | None = None
    ) -> list[TaskSummarySchema]:
        return [TaskSummarySchema.of(task) for task in service.tasks(country, store_id, status)]

    @router.get("/tasks/{order_id}")
    def get_task(order_id: str) -> TaskSchema:
        return TaskSchema.of_detail(service.task(order_id))

    @router.post("/tasks/{order_id}/plan")
    def confirm_plan(order_id: str, request: PlanRequest) -> TaskSchema:
        return TaskSchema.of_detail(service.confirm_plan(order_id, request.content(), request.confirmed_by))

    return router
