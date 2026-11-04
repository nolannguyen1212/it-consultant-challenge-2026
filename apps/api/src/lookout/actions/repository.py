import json
import sqlite3
from datetime import date, datetime, time
from typing import get_args

from lookout.actions.messages import Message, MessageStatus
from lookout.actions.plans import KeepPromise, Plan, PlanContent, Rebook, Reschedule, SplitDelivery
from lookout.shared.database import closed_value
from lookout.shared.model import DeliveryWindow


class PlanRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self.connection = connection

    def plans(self) -> list[Plan]:
        rows = self.connection.execute("SELECT * FROM plans ORDER BY confirmed_at, plan_id").fetchall()
        return [
            Plan(
                str(row[0]),
                str(row[1]),
                plan_content_from_json(str(row[2])),
                str(row[3]),
                datetime.fromisoformat(str(row[4])),
            )
            for row in rows
        ]

    def save_plan(self, plan: Plan, message: Message | None) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO plans VALUES (?, ?, ?, ?, ?)",
                (
                    plan.plan_id,
                    plan.order_id,
                    plan_content_to_json(plan.content),
                    plan.confirmed_by,
                    plan.confirmed_at.isoformat(),
                ),
            )
            if message is not None:
                self.connection.execute(
                    "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        message.message_id,
                        message.order_id,
                        message.plan_id,
                        message.recipient,
                        message.body,
                        message.template,
                        message.status,
                        message.created_at.isoformat(),
                    ),
                )

    def messages(self) -> list[Message]:
        rows = self.connection.execute("SELECT * FROM messages ORDER BY created_at DESC").fetchall()
        return [
            Message(
                str(row[0]),
                str(row[1]),
                str(row[2]),
                str(row[3]),
                str(row[4]),
                str(row[5]),
                message_status(row[6]),
                datetime.fromisoformat(str(row[7])),
            )
            for row in rows
        ]

    def clear(self) -> None:
        with self.connection:
            self.connection.execute("DELETE FROM messages")
            self.connection.execute("DELETE FROM plans")


def message_status(value: object) -> MessageStatus:
    return closed_value(value, get_args(MessageStatus))


def window_to_json(window: DeliveryWindow) -> list[str]:
    return [window.start.isoformat("minutes"), window.end.isoformat("minutes")]


def window_from_json(value: object) -> DeliveryWindow:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("stored window is not a pair")
    return DeliveryWindow(time.fromisoformat(str(value[0])), time.fromisoformat(str(value[1])))


def plan_content_to_json(content: PlanContent) -> str:
    if isinstance(content, KeepPromise):
        return json.dumps({"type": content.type, "note": content.note}, ensure_ascii=False)
    shared = {
        "type": content.type,
        "newDate": content.new_date.isoformat(),
        "newWindow": window_to_json(content.new_window),
    }
    if isinstance(content, SplitDelivery):
        return json.dumps({**shared, "deliverNow": list(content.deliver_now), "deferred": list(content.deferred)})
    return json.dumps(shared)


def plan_content_from_json(text: str) -> PlanContent:
    raw: object = json.loads(text)
    if not isinstance(raw, dict):
        raise ValueError("stored plan is not an object")
    plan_type = raw.get("type")
    if plan_type == "keep_promise":
        return KeepPromise(str(raw.get("note", "")))
    new_date = date.fromisoformat(str(raw.get("newDate")))
    new_window = window_from_json(raw.get("newWindow"))
    if plan_type == "split_delivery":
        deliver_now = raw.get("deliverNow")
        deferred = raw.get("deferred")
        if not isinstance(deliver_now, list) or not isinstance(deferred, list):
            raise ValueError("stored split plan is missing lines")
        return SplitDelivery(tuple(map(str, deliver_now)), tuple(map(str, deferred)), new_date, new_window)
    if plan_type == "reschedule":
        return Reschedule(new_date, new_window)
    if plan_type == "rebook":
        return Rebook(new_date, new_window)
    raise ValueError(f"unknown stored plan type {plan_type!r}")
