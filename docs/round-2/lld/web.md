# Web

The screens for store staff, management and the presenter, and the API routes behind them. Routes call module functions directly and add no business logic. KPIs are computed here on request.

## Index

- [API routes](#api-routes)
- [Screens](#screens)
- [KPIs](#kpis)
- [Navigation](#navigation)
- [Behaviour](#behaviour)
- [Tests](#tests)

---

## API routes

Every read uses the current clock time.

| Method | Path | Calls |
|---|---|---|
| GET | `/api/clock` | `getClock` |
| POST | `/api/clock` | `{ to }` or `{ preset }` or `{ minutes }`; `setClock` |
| POST | `/api/reset` | [Reset](index.md#reset) |
| GET | `/api/tasks` | `listTasks`; query `storeId`, `status` |
| GET | `/api/tasks/{orderId}` | `getTask` plus `getOrder` |
| POST | `/api/tasks/{orderId}/plan` | `confirmPlan` |
| GET | `/api/orders` | `listOrders`; query `storeId`, `q`; adds `atRisk` when the order has an active flag |
| GET | `/api/orders/{orderId}` | `getOrder` plus flags, task and messages |
| GET | `/api/mails` | `listMails` |
| GET | `/api/mails/{mailId}` | `getMail` |
| POST | `/api/mails/{mailId}/{action}` | `reviewMail`; action `approve`, `correct`, `reject` |
| GET | `/api/outbox` | `listOutbox` |
| GET | `/api/kpis` | [KPIs](#kpis); query `storeId` |
| GET | `/api/quarantine` | `listQuarantine` |

Example:

```json
POST /api/tasks/1001/plan
{ "type": "split_delivery",
  "deliverNow": ["1001-1", "1001-2"],
  "deferred": ["1001-3"], "newDate": "2026-11-19", "newWindow": { "from": "08:00", "to": "12:00" },
  "confirmedBy": "Coordinator Uppsala" }
```

---

## Screens

### Clock bar

User: presenter. Always visible at the top.

| Element | Content |
|---|---|
| Clock | Current demo time with weekday |
| Presets | One button per [preset](orders.md#demo-clock) |
| Step | +1 hour |
| Reset | With a confirmation inside the page |
| Data quality | Count of quarantined records, linking to the list |

### Task list

User: delivery coordinator.

| Element | Content |
|---|---|
| Store selector | All, SE-101 to SE-104 |
| Filter | Open (default), plan confirmed, resolved |
| Row | Order id, customer, promised date and window, rules, first reason, time detected, status |

### Task detail

User: delivery coordinator.

| Element | Content |
|---|---|
| Header | Order, customer, promised date, window, task status |
| Flags | Rule, reason, suggested fix, detected and cleared times |
| Timeline | Order events in time order, with source system shown |
| Plan form | Plan types offered for the active flags; prefilled split for SUPPLIER_LATE |
| After confirm | Source-system checklist; the customer message as sent |

### Order lookup

User: customer-facing staff.

| Element | Content |
|---|---|
| Search | Order id or customer name |
| Result | Order status, at-risk badge, one row per line with status and source |
| Timeline | Every event across all systems, with source and time known |
| Customer updates | Messages sent |

### Supplier mail review

User: delivery coordinator.

| Element | Content |
|---|---|
| List | Mail, supplier, received time, status |
| Detail | Mail text with the evidence sentence highlighted; extracted fields; each check with pass or fail |
| `ready_to_approve` | Fields prefilled; actions approve, edit (switches to correct), reject |
| `needs_manual_entry` | Fields editable, failed checks shown; actions save and approve, reject |

### Customer outbox

User: presenter. Messages with time, order, phone, text (Swedish, with English meaning beside it), status.

### KPI view

User: management. The [KPIs](#kpis), a store filter, and the go / no-go panel.

---

## KPIs

Computed on every request from the other modules at the clock time. Nothing is stored, so numbers are never stale.

An order is **due** when its promised delivery window has ended at or before now. It is **on time and complete** when its shipment was delivered on the promised date before the window's end and every line was delivered.

A **problem order** is a due order that is not on time and complete, or any order with at least one flag.

| KPI | Formula |
|---|---|
| On-time and complete rate | on time and complete ÷ due |
| Problems caught a day early | problem orders whose first flag was detected at least 24 hours before departure ÷ problem orders |
| Flags by rule | Count per rule, active and cleared |
| Tasks by status | Count per status |
| Customers informed | Messages sent ÷ plans other than `keep_promise` |
| Data quality | Records accepted ÷ records read |

Each is shown as a percent with its counts. A zero denominator shows "no data". Every KPI except data quality can be filtered by store.

**Go / no-go** (Round 1 criteria to scale beyond the pilot)

| Criterion | Threshold | KPI |
|---|---|---|
| Problem deliveries caught a day early | at least 60% | Problems caught a day early |
| Order data accuracy | at least 98% | Data quality |

Each is shown as met, not met, or not enough data (fewer than five problem orders).

---

## Navigation

Top menu: Tasks, Orders, Supplier mails, KPIs, Outbox. Task detail links to order lookup and back; a reviewed mail links to its order.

---

## Behaviour

- After every action or clock change, the current screen reloads. No background polling.
- Times are shown in market local time with weekday (`Mon 16 Nov 07:45`).
- Text is in English for the demo audience; customer messages are in Swedish with the English meaning beside them.
- Each rule has a readable name and a consistent colour; every badge also has a word.
- Layout is for laptop width; no mobile layout.
- Errors: `invalid_request` shows the failed check next to the field; `conflict` shows a message and reloads; `unavailable` shows a banner.

---

## Tests

- Demo walk-through: reset, Monday 08:00, open TASK-1001, confirm split, see checklist and message; Monday noon, approve mail-002, see TASK-1006 appear; enter mail-003 by hand.
- `atRisk` is true exactly for orders with an active flag.
- Each KPI on a hand-built set of orders, flags and plans; 1001 after Wednesday counts as not complete, 1004 as late, 1005 as failed.
- Every screen renders with no data without errors.
