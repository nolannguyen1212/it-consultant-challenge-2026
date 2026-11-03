# Task Service

Turns flags into work for the store, records the plan the coordinator chooses, and closes the loop. It never changes the source systems; after a plan is confirmed it tells the coordinator what to do in them.

## Index

- [Interfaces](#interfaces)
- [Data owned](#data-owned)
- [Lifecycle](#lifecycle)
- [Handling flags](#handling-flags)
- [Plans](#plans)
- [Source-system checklist](#source-system-checklist)
- [API](#api)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes**

| Event | Action |
|---|---|
| `RiskFlagRaised` | Open a task or add the flag to the open task |
| `RiskFlagCleared` | Mark the flag cleared on its task; resolve the task if nothing is left |
| `ClockReset` | Delete all owned data |

**Produces**: `PlanConfirmed`.

**Calls**: Order timeline `GET /orders/{orderId}` to validate plans; Clock `GET /clock`.

---

## Data owned

**tasks**

| Field | Type | Key |
|---|---|---|
| `taskId` | string | primary |
| `orderId` | string | index |
| `storeId` | string | index |
| `status` | `open`, `in_progress`, `plan_confirmed`, `resolved` | index |
| `owner` | string or null | |
| `resolution` | `resolved_by_coordinator`, `cleared_by_data` or null | |
| `resolutionNote` | string or null | |
| `createdAt`, `updatedAt` | Timestamp | Clock time |

**task_flags**

| Field | Type | Key |
|---|---|---|
| `taskId`, `flagId` | string | primary (both) |
| `ruleId`, `reason`, `suggestedFix` | string | Copied from the flag |
| `detectedAt` | Timestamp | |
| `clearedAt` | Timestamp or null | |

**plans**

| Field | Type | Key |
|---|---|---|
| `planId` | string | primary |
| `taskId` | string | index |
| `type` | plan type | |
| `content` | object | See [Plans](#plans) |
| `confirmedBy` | string | |
| `confirmedAt` | Timestamp | |

**task_history**: `taskId`, `at`, `change` (`created`, `flag_added`, `flag_cleared`, `assigned`, `plan_confirmed`, `reopened`, `resolved`), `by`, `detail`.

**processed_events**, and processed `requestId`s for commands.

---

## Lifecycle

```mermaid
stateDiagram-v2
    direction LR
    [*] --> open: flag raised
    open --> in_progress: assign
    open --> plan_confirmed: confirm plan
    in_progress --> plan_confirmed: confirm plan
    plan_confirmed --> open: new flag raised
    plan_confirmed --> resolved: resolve
    open --> resolved: all flags cleared
    in_progress --> resolved: all flags cleared
```

| Transition | Trigger | Rule |
|---|---|---|
| to `open` | First flag on an order with no unresolved task | New task `TASK-<orderId>-<n>` |
| `open` to `in_progress` | Assign | `owner` set |
| to `plan_confirmed` | Confirm plan | Plan valid |
| `plan_confirmed` to `open` | New flag raised | The plan may no longer hold; history shows `reopened` |
| to `resolved` | Resolve | Allowed from `plan_confirmed` only |
| to `resolved` automatically | Last active flag cleared, before any plan | `resolution = cleared_by_data` |

A task in `plan_confirmed` is **not** resolved automatically when its flags clear: the plan was agreed with the customer, so the coordinator closes it.

---

## Handling flags

**RiskFlagRaised**

1. Find the unresolved task of the order.
2. None: create a task in `open` with this flag.
3. Found: add the flag. If the task is `plan_confirmed`, move it to `open`.
4. Record history.

**RiskFlagCleared**

1. Set `clearedAt` on the flag in its task.
2. If the task is `open` or `in_progress` and every flag is cleared: resolve with `cleared_by_data`.
3. Record history.

A flag raised and cleared in the same clock step creates the task and resolves it at once. It stays visible in the task list filter "resolved", so the demo can show problems that fixed themselves.

---

## Plans

| Type | Fields | Offered for |
|---|---|---|
| `split_delivery` | `deliverNow` (line ids, keep `promisedDate`); `deferred` (line ids), `newDate`, `newWindow` | SUPPLIER_LATE, STOCK_NOT_RESERVED, PICK_NOT_STARTED |
| `reschedule` | `newDate`, `newWindow` | Every rule |
| `rebook` | `newDate`, `newWindow` | DELIVERY_FAILED, NOT_DISPATCHED |
| `keep_promise` | `note` (what was done to keep the date) | STOCK_NOT_RESERVED, PICK_NOT_STARTED, NOT_DISPATCHED |

**Prefill**: for SUPPLIER_LATE, the screen prefills `split_delivery` with the late line deferred to its `confirmedDate` and the other lines kept. The coordinator can change any field.

**Validation**

| Check | Error |
|---|---|
| Plan type offered for at least one active flag of the task | `invalid_request: plan type not offered` |
| Every line id belongs to the order | `invalid_request: unknown line` |
| `split_delivery`: `deliverNow` and `deferred` both non-empty, no overlap, together every line not yet delivered | `invalid_request: lines do not add up` |
| `newDate` not before the Clock date | `invalid_request: date in the past` |
| `newWindow` is one of the market's delivery windows | `invalid_request: unknown window` |
| `keep_promise`: `note` not empty | `invalid_request: note required` |
| `confirmedBy` present | `invalid_request: confirmedBy required` |

`PlanConfirmed` payload: `taskId`, `planId`, `orderId`, `plan` (type and fields), `confirmedBy`, `confirmedAt`.

---

## Source-system checklist

Shown after a plan is confirmed. The layer is read-only, so these steps are done by the coordinator in the existing systems.

| Plan | Checklist |
|---|---|
| `split_delivery` | Book a second shipment for lines {deferred} on {newDate} {newWindow}; keep shipment {shipmentId} for lines {deliverNow} |
| `reschedule` | Move shipment {shipmentId} to {newDate} {newWindow} |
| `rebook` | Book a new delivery for shipment {shipmentId} on {newDate} {newWindow} with {carrier} |
| `keep_promise` | No change needed |

---

## API

| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/tasks` | | Query `storeId`, `status`; newest `updatedAt` first |
| GET | `/tasks/{taskId}` | | Task with flags, plans, history, checklist |
| POST | `/tasks/{taskId}/assign` | `{ owner, requestId }` | Task |
| POST | `/tasks/{taskId}/plan` | `{ type, ...fields, confirmedBy, requestId }` | Task with plan and checklist |
| POST | `/tasks/{taskId}/resolve` | `{ note, by, requestId }` | Task |
| GET | `/internal/status` | | `{ pendingEvents, processedEvents }` |

Example:

```json
POST /tasks/TASK-1001-1/plan
{ "type": "split_delivery",
  "deliverNow": ["1001-1", "1001-2"],
  "deferred": ["1001-3"], "newDate": "2026-11-19", "newWindow": { "from": "08:00", "to": "12:00" },
  "confirmedBy": "Coordinator Uppsala", "requestId": "req-17" }
```

---

## Errors

| Situation | Response |
|---|---|
| Command on a `resolved` task | `409 conflict` |
| Resolve from `open` or `in_progress` | `409 conflict`: confirm a plan first, or wait for flags to clear |
| Plan fails validation | `400 invalid_request` with the failed check |
| Timeline unavailable while validating | `503 unavailable`; nothing changed |
| Unknown task | `404 not_found` |

---

## Tests

- First flag opens a task; a second flag on the same order joins it.
- Flag cleared before a plan resolves the task with `cleared_by_data`; after a plan it does not.
- New flag on a `plan_confirmed` task reopens it.
- A flag on an order whose task is resolved opens `TASK-<orderId>-2`.
- Every validation check refuses an invalid plan and accepts a valid one.
- Confirm plan emits exactly one `PlanConfirmed`; the same `requestId` twice emits one.
- Scenario: Order 1001 split plan gives the checklist "Book a second shipment for lines 1001-3 on Thu 19 Nov 08:00–12:00".
