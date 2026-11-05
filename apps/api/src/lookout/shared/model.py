from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Literal

Country = Literal["SE", "DK", "NO"]
CustomerType = Literal["business", "consumer"]
LineSource = Literal["store", "warehouse", "supplier"]
EventSource = Literal["order_system", "warehouse", "purchasing", "carrier", "supplier_email"]
SourceName = Literal["order_system", "warehouse", "purchasing", "carrier"]
EventType = Literal[
    "order_created",
    "stock_reserved",
    "pick_started",
    "picked",
    "packed",
    "po_placed",
    "goods_received",
    "supplier_confirmed",
    "shipment_booked",
    "dispatched",
    "delivered",
    "delivery_failed",
]
QuarantineReason = Literal[
    "unknown_order",
    "unknown_line",
    "unknown_store",
    "wrong_line_type",
    "unknown_event",
    "invalid_value",
    "missing_field",
]


@dataclass(frozen=True)
class DeliveryWindow:
    start: time
    end: time


@dataclass(frozen=True)
class Customer:
    customer_id: str
    name: str
    customer_type: CustomerType
    phone: str


@dataclass(frozen=True)
class OrderLine:
    line_id: str
    order_id: str
    line_no: int
    sku: str
    description: str
    quantity: int
    unit: str
    source: LineSource
    supplier_id: str | None
    purchase_order_id: str | None


@dataclass(frozen=True)
class Order:
    order_id: str
    country: Country
    store_id: str
    customer_id: str
    customer_type: CustomerType
    created_at: datetime
    promised_date: date
    window: DeliveryWindow
    address: str
    lines: tuple[OrderLine, ...]


@dataclass(frozen=True)
class Shipment:
    shipment_id: str
    order_id: str
    carrier: str
    planned_departure: datetime
    dispatch_cutoff: datetime


@dataclass(frozen=True)
class TimelineEvent:
    event_id: str
    order_id: str
    type: EventType
    at: datetime
    source: EventSource
    line_id: str | None = None
    shipment_id: str | None = None
    confirmed_date: date | None = None
    email_id: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class QuarantinedRecord:
    country: Country
    source: SourceName
    record_key: str
    reason: QuarantineReason
    raw: str
    at: datetime


@dataclass(frozen=True)
class SourceRecord:
    country: Country
    source: SourceName
    at: datetime
    accepted: bool


@dataclass(frozen=True)
class SupplierEmail:
    email_id: str
    sender: str
    subject: str
    received_at: datetime
    body: str


@dataclass(frozen=True)
class SourceData:
    orders: Mapping[str, Order]
    customers: Mapping[str, Customer]
    shipments: Mapping[str, Shipment]
    events: tuple[TimelineEvent, ...]
    quarantine: tuple[QuarantinedRecord, ...]
    records: tuple[SourceRecord, ...]
    emails: Mapping[str, SupplierEmail]

    def supplier_line(self, purchase_order_id: str) -> OrderLine | None:
        for order in self.orders.values():
            for line in order.lines:
                if line.purchase_order_id == purchase_order_id:
                    return line
        return None
