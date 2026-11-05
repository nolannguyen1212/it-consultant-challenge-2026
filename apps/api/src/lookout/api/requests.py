from datetime import date

from lookout.actions.plans import KeepPromise, PlanContent, PlanType, Rebook, Reschedule, SplitDelivery
from lookout.api.schemas import Schema
from lookout.emails.extraction import ExtractedFields
from lookout.shared.errors import InvalidRequest
from lookout.shared.market import DELIVERY_WINDOWS, WindowCode


class ClockRequest(Schema):
    preset: str | None = None
    minutes: int | None = None


class PlanRequest(Schema):
    type: PlanType
    confirmed_by: str
    deliver_now: list[str] = []
    deferred: list[str] = []
    new_date: date | None = None
    new_window: WindowCode | None = None
    note: str = ""

    def content(self) -> PlanContent:
        if self.type == "keep_promise":
            return KeepPromise(self.note)
        if self.new_date is None or self.new_window is None:
            raise InvalidRequest("newDate and newWindow required")
        window = DELIVERY_WINDOWS[self.new_window]
        if self.type == "split_delivery":
            return SplitDelivery(tuple(self.deliver_now), tuple(self.deferred), self.new_date, window)
        if self.type == "reschedule":
            return Reschedule(self.new_date, window)
        return Rebook(self.new_date, window)


class ReviewRequest(Schema):
    reviewed_by: str
    purchase_order_id: str | None = None
    delivery_date: date | None = None
    quantity: int | None = None

    def fields(self) -> ExtractedFields:
        return ExtractedFields(self.purchase_order_id, self.delivery_date, self.quantity, True, None)
