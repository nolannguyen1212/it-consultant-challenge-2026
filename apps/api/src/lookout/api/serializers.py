from collections.abc import Sequence
from datetime import date, datetime

from lookout.actions.messages import Message
from lookout.actions.plans import KeepPromise, PlanContent, SplitDelivery, checklist
from lookout.actions.tasks import Task, offered_plan_types, prefill
from lookout.api.responses import Json
from lookout.kpis.report import Kpis, Ratio
from lookout.orders.timeline import OrderView
from lookout.risk.flag import RULE_NAMES, Flag
from lookout.service import EmailEntry
from lookout.shared.model import DeliveryWindow, SourceData, TimelineEvent


def iso(value: datetime | date | None) -> str | None:
    return None if value is None else value.isoformat()


def window_code(window: DeliveryWindow) -> str:
    return f"{window.start:%H}-{window.end:%H}"


def ratio(value: Ratio) -> Json:
    return {"value": value.value, "numerator": value.numerator, "denominator": value.denominator}


def flag_json(flag: Flag) -> Json:
    return {
        "flagId": flag.flag_id,
        "ruleId": flag.rule_id,
        "ruleName": RULE_NAMES[flag.rule_id],
        "orderId": flag.order_id,
        "target": flag.target_id,
        "detectedAt": iso(flag.detected_at),
        "clearedAt": iso(flag.cleared_at),
        "clearReason": flag.clear_reason,
        "active": flag.active,
        "reason": flag.reason,
        "suggestedFix": flag.suggested_fix,
    }


def event_json(event: TimelineEvent) -> Json:
    return {
        "eventId": event.event_id,
        "type": event.type,
        "at": iso(event.at),
        "source": event.source,
        "lineId": event.line_id,
        "shipmentId": event.shipment_id,
        "confirmedDate": iso(event.confirmed_date),
        "emailId": event.email_id,
        "reason": event.reason,
    }


def order_summary(view: OrderView, flags: Sequence[Flag]) -> Json:
    return {
        "orderId": view.order.order_id,
        "storeId": view.order.store_id,
        "customerName": view.customer.name,
        "promisedDate": iso(view.order.promised_date),
        "deliveryWindow": window_code(view.order.window),
        "status": view.status,
        "atRisk": any(flag.active for flag in flags),
    }


def order_json(view: OrderView, flags: Sequence[Flag]) -> Json:
    shipment = view.shipment
    return {
        **order_summary(view, flags),
        "address": view.order.address,
        "customer": {
            "customerId": view.customer.customer_id,
            "name": view.customer.name,
            "type": view.customer.customer_type,
            "phone": view.customer.phone,
        },
        "shipment": None
        if shipment is None
        else {
            "shipmentId": shipment.shipment.shipment_id,
            "carrier": shipment.shipment.carrier,
            "plannedDeparture": iso(shipment.shipment.planned_departure),
            "dispatchCutoff": iso(shipment.shipment.dispatch_cutoff),
            "status": shipment.status,
        },
        "lines": [
            {
                "lineId": line.line.line_id,
                "lineNo": line.line.line_no,
                "description": line.line.description,
                "quantity": line.line.quantity,
                "unit": line.line.unit,
                "source": line.line.source,
                "supplierId": line.line.supplier_id or None,
                "status": line.status,
                "ready": line.ready,
                "supplierDate": iso(line.supplier_date),
            }
            for line in view.lines
        ],
        "events": [event_json(event) for event in view.events],
        "flags": [flag_json(flag) for flag in flags],
        "asOf": iso(view.as_of),
    }


def plan_content_json(content: PlanContent) -> Json:
    if isinstance(content, KeepPromise):
        return {"type": content.type, "note": content.note}
    shared: Json = {
        "type": content.type,
        "newDate": iso(content.new_date),
        "newWindow": window_code(content.new_window),
    }
    if isinstance(content, SplitDelivery):
        return {**shared, "deliverNow": list(content.deliver_now), "deferred": list(content.deferred)}
    return shared


def message_json(message: Message) -> Json:
    return {
        "messageId": message.message_id,
        "orderId": message.order_id,
        "planId": message.plan_id,
        "to": message.recipient,
        "body": message.body,
        "template": message.template,
        "status": message.status,
        "createdAt": iso(message.created_at),
    }


def task_summary(task: Task) -> Json:
    first = task.active_flags[0] if task.active_flags else task.flags[0]
    return {
        "taskId": task.task_id,
        "orderId": task.view.order.order_id,
        "storeId": task.view.order.store_id,
        "customerName": task.view.customer.name,
        "promisedDate": iso(task.view.order.promised_date),
        "deliveryWindow": window_code(task.view.order.window),
        "status": task.status,
        "rules": sorted({RULE_NAMES[flag.rule_id] for flag in task.flags}),
        "reason": first.reason,
        "detectedAt": iso(min(flag.detected_at for flag in task.flags)),
    }


def task_json(task: Task, messages: Sequence[Message]) -> Json:
    suggestion = prefill(task)
    return {
        **task_summary(task),
        "order": order_json(task.view, task.flags),
        "offeredPlans": offered_plan_types(task),
        "prefill": None if suggestion is None else plan_content_json(suggestion),
        "plans": [
            {
                "planId": plan.plan_id,
                "content": plan_content_json(plan.content),
                "confirmedBy": plan.confirmed_by,
                "confirmedAt": iso(plan.confirmed_at),
                "checklist": checklist(task.view, plan.content),
            }
            for plan in task.plans
        ],
        "messages": [message_json(message) for message in messages],
    }


def email_json(entry: EmailEntry, source: SourceData) -> Json:
    fields = entry.extraction.fields
    line = None if fields.purchase_order_id is None else source.supplier_line(fields.purchase_order_id)
    review = entry.review
    return {
        "emailId": entry.email.email_id,
        "from": entry.email.sender,
        "subject": entry.email.subject,
        "receivedAt": iso(entry.email.received_at),
        "body": entry.email.body,
        "status": entry.status,
        "aiStatus": entry.extraction.ai_status,
        "extraction": {
            "purchaseOrderId": fields.purchase_order_id,
            "deliveryDate": iso(fields.delivery_date),
            "quantity": fields.quantity,
            "dateIsExplicit": fields.date_is_explicit,
            "evidence": fields.evidence,
        },
        "checks": [{"check": check.name, "passed": check.passed} for check in entry.extraction.checks],
        "orderId": None if line is None else line.order_id,
        "review": None
        if review is None
        else {
            "decision": review.decision,
            "purchaseOrderId": review.purchase_order_id,
            "deliveryDate": iso(review.delivery_date),
            "quantity": review.quantity,
            "reviewedBy": review.reviewed_by,
            "reviewedAt": iso(review.reviewed_at),
        },
    }


def kpis_json(kpis: Kpis) -> Json:
    return {
        "asOf": iso(kpis.as_of),
        "storeId": kpis.store_id,
        "onTimeComplete": ratio(kpis.on_time_complete),
        "caughtDayEarly": ratio(kpis.caught_day_early),
        "flagsByRule": [
            {"ruleId": count.rule_id, "name": count.name, "active": count.active, "cleared": count.cleared}
            for count in kpis.flags_by_rule
        ],
        "tasksByStatus": dict(kpis.tasks_by_status),
        "customersInformed": ratio(kpis.customers_informed),
        "dataQuality": ratio(kpis.data_quality),
        "goNoGo": [
            {"criterion": item.criterion, "threshold": item.threshold, "status": item.status} for item in kpis.go_no_go
        ],
    }
