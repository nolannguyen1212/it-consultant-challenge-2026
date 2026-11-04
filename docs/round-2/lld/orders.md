# Orders

One timeline per order across all source systems, the status derived from it, and the demo clock. Facts are only read; status is computed for the clock time.

## Index

- [Demo clock](#demo-clock)
- [Timeline](#timeline)
- [Derived status](#derived-status)
- [Order view](#order-view)
- [Functions](#functions)
- [Tests](#tests)

---

## Demo clock

Holds "now" for the whole app. In a real rollout it is replaced by system time.

| Field | Value |
|---|---|
| `start` | `2026-11-16T06:00:00+01:00`, Monday morning of the demo week |
| `end` | `2026-11-22T23:59:00+01:00` |
| `now` | Stored in a one-row `clock` table; `start` after a reset |

**Presets**

| Preset | Time | What becomes visible |
|---|---|---|
| Start | Monday 06:00 | Orders as before the demo |
| Monday morning | Monday 08:00 | 1001 supplier late |
| Monday noon | Monday 12:00 | 1005 delivery failed; supplier emails for 1006 and 1007 |
| Monday evening | Monday 18:30 | 1003 picking not started |
| Tuesday morning | Tuesday 07:00 | 1002 stock not reserved, 1004 not dispatched |
| Wednesday noon | Wednesday 12:00 | 1001 lines 1 and 2 delivered |
| End of week | Friday 18:00 | All deliveries done; final KPIs |

**Rules**

- Time only moves forward between resets. A target at or before `now`, or after `end`, is refused with `invalid_request`.
- Setting the clock: store `now`, then let the [email reader](ingest.md#email-reader-processing) read emails that arrived by `now`. That is the only work a clock move does.

---

## Timeline

The timeline of an order at time `t` is:

- every source event for the order with `at <= t`, plus
- one `supplier_confirmed` event per approved or corrected email review for the order, with `at` = the review time and `source = supplier_email`.

Events are sorted by `at`, then `eventId`, so the order is always the same.

An order is visible at `t` when its `createdAt <= t`.

---

## Derived status

**Line status**: the furthest state reached, so events arriving out of order still move it forward.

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

| Field | Meaning |
|---|---|
| `ready` | Stock line `packed`, or supplier line `received` |
| `readyAt` | `at` of the event that made it ready |
| `supplierDate` | Supplier lines: `confirmedDate` of the latest `supplier_confirmed`, from purchasing or email; null if none |
| `delivered` | Shipment `delivered` and the line was ready before `dispatched` |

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

---

## Order view

What `getOrder(orderId, t)` returns, and what the rules receive.

```json
{
  "order": { "orderId": "1001", "storeId": "SE-101", "promisedDate": "2026-11-18", "deliveryWindow": { "from": "08:00", "to": "12:00" } },
  "customer": { "customerId": "C-1001", "name": "Berglund Groundworks Ltd", "phone": "070-174 06 05" },
  "shipment": { "shipmentId": "SHP-1001", "carrier": "Nordfrakt", "plannedDeparture": "2026-11-18T06:30:00+01:00", "dispatchCutoff": "2026-11-18T07:00:00+01:00", "status": "booked" },
  "lines": [
    { "lineId": "1001-3", "source": "supplier", "status": "confirmed", "ready": false, "supplierDate": "2026-11-19" }
  ],
  "events": [
    { "type": "supplier_confirmed", "lineId": "1001-3", "at": "2026-11-16T07:45:00+01:00", "source": "purchasing", "confirmedDate": "2026-11-19" }
  ],
  "status": "in_progress",
  "asOf": "2026-11-16T08:00:00+01:00"
}
```

---

## Functions

| Function | Result |
|---|---|
| `getClock()` | `{ now, start, end, presets }` |
| `setClock(to)` | New `now`; runs the email step |
| `listOrders(t, filter)` | Visible orders with status; filter by `storeId`, promised date, order id or customer name |
| `getOrder(orderId, t)` | Order view, or null if not visible |

---

## Tests

- An event with `at` after `t` is not in the view and does not change status.
- An approved review appears as `supplier_confirmed` at the review time; a rejected one does not appear.
- Each line status, including events out of order.
- `supplierDate` takes the latest confirmation across purchasing and email.
- Each order status, including `partly_delivered` for 1001 after Wednesday.
- Event order is stable for equal timestamps.
- The clock refuses a move backwards and a move past `end`.
