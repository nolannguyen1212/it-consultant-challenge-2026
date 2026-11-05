from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from simulator.scenario.catalog import PRODUCTS, departure
from simulator.scenario.model import Country, Payload, SourceRecord, SourceSystem

WindowCode = Literal["08-12", "12-16"]
CustomerType = Literal["business", "consumer"]
Steps = tuple[tuple[str, datetime], ...]


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    customer_type: CustomerType


@dataclass(frozen=True)
class Line:
    line_no: int
    sku: str
    quantity: int
    events: Steps = ()
    confirmations: tuple[tuple[datetime, date], ...] = ()


@dataclass(frozen=True)
class OrderSpec:
    country: Country
    order_id: str
    store_id: str
    customer: Customer
    created_at: datetime
    promised_date: date
    window: WindowCode
    address: str
    lines: tuple[Line, ...]
    carrier: str
    carrier_events: Steps
    failure_reason: str | None = None


def picking(reserved: datetime, pick_started: datetime, picked: datetime, packed: datetime) -> Steps:
    return (("stock_reserved", reserved), ("pick_started", pick_started), ("picked", picked), ("packed", packed))


def supplied(ordered: datetime, goods_received: datetime) -> Steps:
    return (("po_placed", ordered), ("goods_received", goods_received))


def delivered(booked: datetime, dispatched: datetime, delivered_at: datetime) -> Steps:
    return (("shipment_booked", booked), ("dispatched", dispatched), ("delivered", delivered_at))


def failed(booked: datetime, dispatched: datetime, failed_at: datetime) -> Steps:
    return (("shipment_booked", booked), ("dispatched", dispatched), ("delivery_failed", failed_at))


def order_records(spec: OrderSpec, phone: str) -> list[SourceRecord]:
    records = [SourceRecord(spec.country, "order-system", spec.created_at, order_payload(spec, phone))]
    for line in spec.lines:
        system: SourceSystem = "purchasing" if PRODUCTS[line.sku].fulfilled_from == "supplier" else "warehouse"
        records.extend(line_event(spec, system, line, name, moment) for name, moment in line.events)
        records.extend(
            SourceRecord(
                spec.country,
                "purchasing",
                received,
                event_payload(spec.order_id, "supplier_confirmed", received, line.line_no, confirmed.isoformat()),
            )
            for received, confirmed in line.confirmations
        )
    records.extend(carrier_event(spec, name, moment) for name, moment in spec.carrier_events)
    return records


def order_payload(spec: OrderSpec, phone: str) -> Payload:
    lines: list[Payload] = []
    for line in spec.lines:
        product = PRODUCTS[line.sku]
        payload: Payload = {
            "line_no": line.line_no,
            "sku": line.sku,
            "description": product.description,
            "quantity": line.quantity,
            "unit": product.unit,
            "fulfilled_from": product.fulfilled_from,
        }
        if product.supplier_id is not None:
            payload["supplier_id"] = product.supplier_id
        lines.append(payload)
    return {
        "order_id": spec.order_id,
        "store_id": spec.store_id,
        "customer": {
            "customer_id": spec.customer.customer_id,
            "name": spec.customer.name,
            "type": spec.customer.customer_type,
            "phone": phone,
        },
        "created_at": spec.created_at.isoformat(),
        "promised_date": spec.promised_date.isoformat(),
        "delivery_window": spec.window,
        "address": spec.address,
        "lines": lines,
    }


def event_payload(
    order_id: str, name: str, moment: datetime, line_no: int | None = None, confirmed_date: str | None = None
) -> Payload:
    payload: Payload = {"order_id": order_id, "event": name, "at": moment.isoformat()}
    if line_no is not None:
        payload["line_no"] = line_no
    if confirmed_date is not None:
        payload["confirmed_date"] = confirmed_date
    return payload


def line_event(spec: OrderSpec, system: SourceSystem, line: Line, name: str, moment: datetime) -> SourceRecord:
    return SourceRecord(spec.country, system, moment, event_payload(spec.order_id, name, moment, line.line_no))


def carrier_event(spec: OrderSpec, name: str, moment: datetime) -> SourceRecord:
    payload = event_payload(spec.order_id, name, moment)
    if name == "shipment_booked":
        payload["carrier"] = spec.carrier
        payload["planned_departure"] = departure(spec.country, spec.promised_date).isoformat()
    if name == "delivery_failed":
        payload["reason"] = spec.failure_reason
    return SourceRecord(spec.country, "carrier", moment, payload)
