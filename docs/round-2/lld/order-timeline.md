# Order Timeline

Keeps one timeline per order across all source systems and answers "what is the state of this order now". Facts are only ever added; status is computed from them.

## Index

- [Interfaces](#interfaces)
- [Data owned](#data-owned)
- [Handling events](#handling-events)
- [Derived status](#derived-status)
- [API](#api)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes**

| Event | Action |
|---|---|
| `SourceFactsIngested` | Store new orders, customers, shipments and events |
| `SupplierConfirmationApproved` | Store a `supplier_confirmed` event with source `supplier_mail` |
| `ClockReset` | Delete all owned data |

**Produces**: `TimelineUpdated { orderIds }` after each consumed event that changed at least one order.

---

## Data owned

**orders**

| Field | Type | Key |
|---|---|---|
| `orderId` | string | primary |
| `country`, `storeId`, `customerId`, `customerType` | string | index on `storeId` |
| `createdAt` | Timestamp | |
| `promisedDate` | Date | index |
| `windowFrom`, `windowTo` | ClockTime | |
| `deliveryAddress` | string | |

**order_lines**

| Field | Type | Key |
|---|---|---|
| `lineId` | string | primary |
| `orderId` | string | index |
| `lineNo`, `sku`, `description`, `quantity`, `unit` | | |
| `source` | `store`, `warehouse`, `supplier` | |
| `locationId` | string | store, warehouse or supplier id, by `source` |
| `purchaseOrderId` | string or null | unique, supplier lines only |

**shipments**

| Field | Type | Key |
|---|---|---|
| `shipmentId` | string | primary |
| `orderId` | string | unique: one shipment per order in the MVP |
| `carrier` | string | |
| `plannedDeparture`, `dispatchCutoff` | Timestamp | |

**customers**: `customerId` (primary), `name`, `type`, `phone`, `language`.

**events** (append-only)

| Field | Type | Key |
|---|---|---|
| `eventId` | string | primary |
| `orderId` | string | index with `knownAt` |
| `lineId`, `shipmentId` | string or null | |
| `type` | event type | |
| `occurredAt`, `knownAt` | Timestamp | |
| `source` | source system | |
| `data` | object | `confirmedDate`, `mailId` or `reason` |

**processed_events**: `eventId` of every consumed domain event, for idempotency.

---

## Handling events

**SourceFactsIngested**

1. Ignore if the envelope `eventId` is in `processed_events`.
2. Insert orders and lines that do not exist yet. An existing order is not changed.
3. Upsert customers.
4. Insert shipments that do not exist yet.
5. Insert events whose `eventId` is not stored. Each event must refer to a stored order, and its line or shipment to that order; otherwise it is rejected and logged.
6. Record the envelope `eventId`; emit `TimelineUpdated` with the ids of orders that received an order, shipment or event.

Steps 2 to 6 run as one unit: either all of the batch is stored or none.

**SupplierConfirmationApproved**

1. Check that `lineId` exists, is a supplier line, and has `purchaseOrderId` equal to the payload's.
2. Store event `supplier_confirmed` with:

| Field | Value |
|---|---|
| `eventId` | `evt-` + hash of `(supplier_mail, mailId)` |
| `occurredAt` | `receivedAt` (when the supplier wrote) |
| `knownAt` | `reviewedAt` (when a person approved it) |
| `source` | `supplier_mail` |
| `data` | `confirmedDate`, `mailId` |

3. Emit `TimelineUpdated { orderIds: [orderId] }`.

`knownAt` is the approval time because the layer cannot rely on the date before a person has approved it.

---

## Derived status

All status is computed for "now" using only events with `knownAt` at or before now.

**Line status**

```mermaid
stateDiagram-v2
    direction LR
    state "Store or warehouse line" as Stock {
        [*] --> waiting
        waiting --> reserved: stock_reserved
        reserved --> picking: pick_started
        picking --> picked: picked
        picked --> packed: packed
    }
    state "Supplier line" as Supplier {
        [*] --> ordered: po_placed
        ordered --> confirmed: supplier_confirmed
        confirmed --> received: goods_received
        ordered --> received: goods_received
    }
```

A line's status is the furthest state reached; events can arrive in any order (for example `picked` without `pick_started`) and still move the status forward.

| Field | Meaning |
|---|---|
| `ready` | Stock line `packed`, or supplier line `received` |
| `readyAt` | `knownAt` of the event that made it ready |
| `effectiveSupplierDate` | Supplier lines: `confirmedDate` of the latest `supplier_confirmed` by `knownAt`, from either source; null if none |
| `delivered` | Shipment `delivered` and `readyAt` before the shipment's `dispatched` time |

**Shipment status**: `booked`, `dispatched`, `delivered` or `failed`, from the latest carrier event.

**Order status**, first match wins:

| Status | Condition |
|---|---|
| `failed` | Shipment `failed` |
| `delivered` | Shipment `delivered` and every line `delivered` |
| `partly_delivered` | Shipment `delivered` and some line not `delivered` |
| `dispatched` | Shipment `dispatched` |
| `ready` | Every line `ready` |
| `in_progress` | Any line past its first state |
| `created` | Otherwise |

The timeline does not know about flags. "At risk" is added by the gateway from the Risk engine, so the timeline never depends on a later step.

---

## API

| Method | Path | Query | Result |
|---|---|---|---|
| GET | `/orders` | `storeId`, `promisedFrom`, `promisedTo`, `q` (order id or customer name) | Order summaries |
| GET | `/orders/{orderId}` | | Order view |
| GET | `/orders/{orderId}/lines/{lineId}` | | Line with its events and status |
| GET | `/lines` | `purchaseOrderId` | The supplier line for a purchase order |
| GET | `/customers/{customerId}` | | Customer |
| GET | `/internal/status` | | `{ pendingEvents, processedEvents }` |

**Order summary**

```json
{ "orderId": "1001", "storeId": "SE-101", "customerName": "Berglund Mark & Betong AB",
  "promisedDate": "2026-11-18", "deliveryWindow": { "from": "08:00", "to": "12:00" }, "status": "in_progress" }
```

**Order view**

```json
{
  "order": { "orderId": "1001", "promisedDate": "2026-11-18", "...": "..." },
  "customer": { "customerId": "K-1001", "name": "Berglund Mark & Betong AB", "phone": "070-174 06 05", "language": "sv" },
  "shipment": { "shipmentId": "SHP-1001", "carrier": "Nordfrakt", "plannedDeparture": "2026-11-18T06:30:00+01:00", "dispatchCutoff": "2026-11-18T07:00:00+01:00", "status": "booked" },
  "lines": [
    { "lineId": "1001-3", "source": "supplier", "status": "confirmed", "ready": false, "effectiveSupplierDate": "2026-11-19" }
  ],
  "events": [
    { "type": "supplier_confirmed", "lineId": "1001-3", "knownAt": "2026-11-16T07:45:00+01:00", "source": "purchasing", "data": { "confirmedDate": "2026-11-19" } }
  ],
  "status": "in_progress",
  "asOf": "2026-11-16T08:00:00+01:00"
}
```

`events` are sorted by `knownAt`, then `occurredAt`, then `eventId`, so the order is always the same.

---

## Errors

| Situation | Behaviour |
|---|---|
| Batch contains an event for an unknown order, line or shipment | That event is rejected and logged; the rest of the batch is stored |
| Batch fails to store | Nothing is stored; the event is not acknowledged and is delivered again |
| Approval for a line that is not the purchase order's supplier line | Rejected and logged; no event stored |
| Read for an unknown id | `404 not_found` |

---

## Tests

- A batch delivered twice stores everything once and emits `TimelineUpdated` once.
- An existing order in a later batch is not changed.
- An approval stores one event with `knownAt = reviewedAt`; the same approval twice stores one.
- A read before an event's `knownAt` does not show it, and status ignores it.
- Each line status, including events arriving out of order.
- `effectiveSupplierDate` takes the latest confirmation by `knownAt` across purchasing and mail.
- Each order status, including `partly_delivered` for 1001 after Wednesday.
- Event order in the view is stable for equal timestamps.
