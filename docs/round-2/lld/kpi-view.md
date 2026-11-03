# KPI View

Measures delivery performance and whether problems were caught early, as of the current demo time. Read-only: it computes on request from other components and stores nothing.

## Index

- [Interfaces](#interfaces)
- [Definitions](#definitions)
- [Go / no-go](#go--no-go)
- [Computation](#computation)
- [API](#api)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes and produces**: no events.

**Calls**

| Component | Endpoint | Used for |
|---|---|---|
| Order timeline | `GET /orders`, `GET /orders/{orderId}` | Delivery outcomes |
| Risk engine | `GET /flags` | Problems and when they were caught |
| Task service | `GET /tasks` | Task status |
| Notification service | `GET /outbox` | Customers informed |
| Country adapter | `GET /adapter/se/status` | Data quality |
| Clock | `GET /clock` | "Now" |

---

## Definitions

An order is **due** when its promised delivery window has ended at or before now.

An order is **on time and complete** when its shipment was delivered on the promised date before the window's end, and every line was delivered (see [derived status](order-timeline.md#derived-status)).

A **problem order** is a due order that is not on time and complete, or any order with at least one flag.

| KPI | Formula | Shown as |
|---|---|---|
| On-time and complete rate | on time and complete ÷ due | Percent, with counts |
| Problems caught a day early | problem orders whose first flag has `detectedAt` at least 24 hours before departure ÷ problem orders | Percent, with counts |
| Flags by rule | Count of flags per `ruleId`, split active and cleared | Bar per rule |
| Tasks by status | Count of tasks per status | Counts |
| Customers informed | Messages `sent` ÷ confirmed plans other than `keep_promise` | Percent, with counts |
| Data quality | Records accepted ÷ records read, over all sources | Percent, with counts |

Every KPI can be filtered by store. Data quality is market-wide only.

---

## Go / no-go

The Round 1 criteria to scale beyond the pilot, shown next to the KPIs.

| Criterion | Threshold | KPI |
|---|---|---|
| Problem deliveries caught a day early | at least 60% | Problems caught a day early |
| Store staff use the task list every day | every store has a task action each day with open tasks | Tasks by status, per store and day |
| Order data accuracy | at least 98% | Data quality |

Each criterion is shown as met, not met, or not enough data (fewer than five problem orders).

---

## Computation

1. Read "now" from the Clock.
2. Read all order summaries, then the views of due orders.
3. Read all flags, tasks, outbox and adapter status.
4. Compute each KPI with the definitions above.

The data set is small, so every request computes from scratch. No caching means no stale numbers after a clock advance.

**Response**

```json
{
  "asOf": "2026-11-20T18:00:00+01:00",
  "storeId": null,
  "onTimeComplete": { "value": 0.896, "numerator": 43, "denominator": 48 },
  "caughtDayEarly": { "value": 0.333, "numerator": 2, "denominator": 6 },
  "flagsByRule": [ { "ruleId": "SUPPLIER_LATE", "active": 2, "cleared": 0 } ],
  "tasksByStatus": { "open": 1, "in_progress": 0, "plan_confirmed": 2, "resolved": 3 },
  "customersInformed": { "value": 1.0, "numerator": 2, "denominator": 2 },
  "dataQuality": { "value": 0.99, "numerator": 380, "denominator": 382 },
  "goNoGo": [ { "criterion": "caught_day_early", "threshold": 0.6, "status": "not_met" } ]
}
```

The numbers in this example are illustrative, not results.

---

## API

| Method | Path | Query | Result |
|---|---|---|---|
| GET | `/kpis` | `storeId` | KPIs as of now |

---

## Errors

| Situation | Response |
|---|---|
| Any called component unavailable | `503 unavailable`; no partial KPIs |
| Denominator zero | `value` null and `numerator`, `denominator` 0 |

---

## Tests

- Each KPI on a hand-built set of orders, flags, tasks and messages.
- An order whose window has not ended is not due.
- Order 1001 after Wednesday counts as not complete; 1004 counts as late; 1005 counts as failed.
- Background orders count as on time and complete.
- Filter by store changes every KPI except data quality.
- Zero denominators return null values.
