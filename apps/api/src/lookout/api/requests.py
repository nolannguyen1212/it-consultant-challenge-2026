from datetime import date

from pydantic import BaseModel

from lookout.actions.plans import KeepPromise, PlanContent, PlanType, Rebook, Reschedule, SplitDelivery
from lookout.ingest.adapter import WINDOWS


class ClockRequest(BaseModel):
    preset: str | None = None
    minutes: int | None = None


class PlanRequest(BaseModel):
    type: PlanType
    confirmedBy: str
    deliverNow: list[str] = []
    deferred: list[str] = []
    newDate: date | None = None
    newWindow: str | None = None
    note: str = ""


class ReviewRequest(BaseModel):
    reviewedBy: str
    purchaseOrderId: str | None = None
    deliveryDate: date | None = None
    quantity: int | None = None


def plan_content(request: PlanRequest) -> PlanContent | str:
    if request.type == "keep_promise":
        return KeepPromise(request.note)
    window = None if request.newWindow is None else WINDOWS.get(request.newWindow)
    if request.newDate is None or window is None:
        return "newDate and newWindow required"
    if request.type == "split_delivery":
        return SplitDelivery(tuple(request.deliverNow), tuple(request.deferred), request.newDate, window)
    if request.type == "reschedule":
        return Reschedule(request.newDate, window)
    return Rebook(request.newDate, window)
