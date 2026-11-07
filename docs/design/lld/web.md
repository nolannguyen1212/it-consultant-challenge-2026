# Web

The backend serves a JSON API (FastAPI); the frontend is a React and TypeScript single-page app that calls it. Routes call module functions and add no business logic. KPIs are computed on request.

The web app's TypeScript types are generated from the OpenAPI documents of the API and the simulator (`make api-types`), and every call goes through a typed client (`openapi-fetch`), so a change in a response shape fails the type check instead of the screen.

## Index

- [API routes](#api-routes)
- [Screens](#screens)
- [KPIs](#kpis)
- [Navigation](#navigation)
- [Behaviour](#behaviour)
- [Tests](#tests)

---

## API routes

Every read uses "now" from the [clock](index.md#clock). JSON field names are camelCase. Ingest endpoints are described in [Ingest](ingest.md#ingest-endpoints); the web app does not call them.

| Method | Path | Result |
|---|---|---|
| GET | `/api/status` | `{ now, clock }`; `now` is null before the first sync |
| GET | `/api/markets` | Countries with their stores |
| GET | `/api/overview` | Per store: open tasks, at-risk orders, on-time rate; latest alerts. Query `country` |
| GET | `/api/tasks` | Task list; query `country`, `store_id`, `status` |
| GET | `/api/tasks/{orderId}` | Task with order, flags, offered plans, prefilled plan, confirmed plans with checklist, messages |
| POST | `/api/tasks/{orderId}/plan` | Confirms a plan; returns the task |
| GET | `/api/orders` | Order summaries with `atRisk`; query `q` (order id or customer name), `country`, `store_id` |
| GET | `/api/orders/{orderId}` | Order with lines, timeline, flags, task status, messages |
| GET | `/api/emails` | Supplier emails with extraction, checks, status and review |
| GET | `/api/emails/{emailId}` | One email |
| POST | `/api/emails/{emailId}/{action}` | Action `approve`, `correct` or `reject`; body `{ reviewedBy, purchaseOrderId?, deliveryDate?, quantity? }` |
| GET | `/api/outbox` | Customer messages |
| GET | `/api/kpis` | [KPIs](#kpis); query `country`, `store_id` |
| GET | `/api/quarantine` | Records the adapter set aside |

Example:

```json
POST /api/tasks/1001/plan
{ "type": "split_delivery",
  "deliverNow": ["1001-1", "1001-2"],
  "deferred": ["1001-3"], "newDate": "2026-11-19", "newWindow": "08-12",
  "confirmedBy": "Coordinator Uppsala" }
```

---

## Screens

Top bar on every screen: product name, country selector (Sweden, Denmark, Norway), menu (Overview, Tasks, Orders, Supplier emails, Outbox, KPIs, Data quality, Architecture) and "now". Important elements carry a `data-testid` so the demo recording can find and highlight them.

### Overview

User: management and coordinators. Home screen.

| Element | Content |
|---|---|
| Headline | Open tasks, problems caught a day early, on-time and complete, data quality, for the selected country |
| Stores | One row per store: open tasks, at-risk orders, on-time rate, next deliveries at risk; a row opens the task list for that store |
| Latest alerts | Newest flags with time, order, rule and reason; each opens its task |

### Demo bar

User: presenter. Shown only when the web app runs in demo mode, labelled "Simulator", at the bottom of the screen. It calls the [simulator control API](simulator.md#control-api), never the API.

| Element | Content |
|---|---|
| Position | The simulator's position with weekday |
| Presets | The next available presets; earlier ones are not offered |
| Step | +1 hour |
| Live | Play and pause, with a speed selector (1, 5, 15, 60 simulated minutes per second); shows "Live" while playing and the last error if the API was not reachable |

### Task list

User: delivery coordinator.

| Element | Content |
|---|---|
| Store selector | All stores of the selected country |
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

### Supplier email review

User: delivery coordinator.

| Element | Content |
|---|---|
| List | Email, supplier, received time, status |
| Detail | Email text with the evidence sentence highlighted; extracted fields; each check with pass or fail |
| `ready_to_approve` | Fields prefilled; actions approve, edit (switches to correct), reject |
| `needs_manual_entry` | Fields editable, failed checks shown; actions save and approve, reject |

### Data quality

User: management and the central team. The share of records accepted and every record the adapter set aside, with its system, key, reason and the record as received.

### Architecture

User: presenter. The simulator, the four modules of the API, the shared order database, the users and the outside services on one screen, with the three principles: no demo logic in the API, AI assists and rules decide, settings per country.

### Customer outbox

User: presenter. Messages with time, order, phone, text, status.

### KPI view

User: management. The [KPIs](#kpis) for the selected country, a comparison by store, a store filter, and the go / no-go panel.

---

## KPIs

Computed on every request from the other modules at "now". Nothing is stored, so numbers are never stale.

An order is **due** when its promised delivery window has ended at or before now. It is **on time and complete** when its shipment was delivered on the promised date before the window's end and every line was delivered.

A **problem order** is a due order that is not on time and complete, or any order with at least one flag.

| KPI | Formula |
|---|---|
| On-time and complete rate | on time and complete ÷ due |
| Problems caught a day early | problem orders whose first flag was detected at least 24 hours before departure ÷ problem orders |
| Not caught a day early, and why | The other problem orders, counted by the rule of their first flag (or "no alert"), each with the reason it could not come a day earlier: picking is checked 12 h before departure; a missed dispatch or a failed delivery happens on the day |
| Flags by rule | Count per rule, active and cleared |
| Tasks by status | Count per status |
| Affected customers informed | Affected orders whose customer was sent at least one message ÷ affected orders. An order is affected when a confirmed plan changed its promise (any plan but `keep_promise`) or it is due and not on time and complete. A customer whose delivery failed and who was never told keeps it below 100% |
| Data quality | Records accepted ÷ records read |

Each is shown as a percent with its counts. A zero denominator shows "no data". Every KPI can be filtered by country; every KPI except data quality also by store.

**Go / no-go** (criteria to scale beyond the pilot)

| Criterion | Threshold | KPI |
|---|---|---|
| Problem deliveries caught a day early | at least 60% | Problems caught a day early |
| Order data accuracy | at least 98% | Data quality |

Each is shown as met, not met, or not enough data (fewer than five problem orders).

The denominator is every problem order, as in the solution: the 60% target is the share of problems expected to start before dispatch, so a layer that catches every one of those reaches it. A week whose problems mostly start on the delivery day, or at picking, stays below 60%; the "why" table shows that instead of changing the formula.

---

## Navigation

Top menu: Overview, Tasks, Orders, Supplier emails, Outbox, KPIs, Data quality, Architecture. Task detail links to order lookup and back; a reviewed email links to its order.
"Supplier emails" shows how many emails wait for a person (ready to approve or needing manual entry). A task comes only from a flag, and an email changes nothing until a person reviews it, so this count is what asks someone to act on an email such as "we expect to ship early next week".

---

## Behaviour

- After every action the current screen reloads. The web app reads `/api/status` every 2 seconds and reloads the screen when "now" changes, so simulator steps and live mode appear without a manual refresh. The demo bar reads the simulator state on the same interval.
- Times are shown in market local time with weekday (`Mon 16 Nov 07:45`).
- All text, including customer messages, is in English.
- Each rule has a readable name and a consistent colour; every badge also has a word.
- Layout is for laptop width; no mobile layout.
- Errors: `invalid_request` shows the failed check next to the field; `conflict` shows a message and reloads; `unavailable` shows a banner.

---

## Tests

- Demo walk-through with the simulator: Monday morning, open TASK-1001, confirm split, see checklist and message; Monday noon, approve email-001, see TASK-1006 appear; enter email-002 by hand; Tuesday noon, see TASK-2002 under Denmark; Tuesday evening, see TASK-3001 under Norway.
- `atRisk` is true exactly for orders with an active flag.
- Each KPI on a hand-built set of orders, flags and plans; 1001 after Wednesday counts as not complete, 1004 as late, 1005 as failed.
- Every screen renders with no data (before the first sync) without errors.
- The overview counts tasks per store only for the selected country.
