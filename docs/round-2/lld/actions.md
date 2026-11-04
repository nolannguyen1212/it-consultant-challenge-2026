# Actions

Turns flags into work for the store, records the plan the coordinator chooses, and writes the customer update. It never changes the source systems; after a plan is confirmed it tells the coordinator what to do in them.

## Index

- [Tables](#tables)
- [Tasks](#tasks)
- [Plans](#plans)
- [Source-system checklist](#source-system-checklist)
- [Customer messages](#customer-messages)
- [Functions](#functions)
- [Tests](#tests)

---

## Tables

Deleted on reset.

| Table | Fields |
|---|---|
| `plans` | `planId`, `orderId`, `type`, `content` (JSON), `confirmedBy`, `confirmedAt` |
| `messages` | `messageId`, `orderId`, `planId`, `to`, `language`, `body`, `template`, `status` (`sent`, `failed`), `createdAt` |

Tasks are not stored; they are computed.

---

## Tasks

One task per order that has at least one flag at time `t`. Id `TASK-<orderId>`.

**Status**, first match wins:

| Status | Condition |
|---|---|
| `open` | A plan exists, but a flag was detected after the latest plan's `confirmedAt` (the plan may no longer hold) |
| `plan_confirmed` | A plan exists |
| `resolved` | No plan, and every flag is cleared (the problem fixed itself in the data) |
| `open` | Otherwise |

A resolved task stays visible under the filter "resolved", so the demo can show problems that cleared on their own.

A task shows: order summary, flags with reason and suggested fix, plans, checklist, messages.

---

## Plans

| Type | Fields | Offered for |
|---|---|---|
| `split_delivery` | `deliverNow` (line ids, keep promised date); `deferred` (line ids), `newDate`, `newWindow` | SUPPLIER_LATE, STOCK_NOT_RESERVED, PICK_NOT_STARTED |
| `reschedule` | `newDate`, `newWindow` | Every rule |
| `rebook` | `newDate`, `newWindow` | DELIVERY_FAILED, NOT_DISPATCHED |
| `keep_promise` | `note` (what was done to keep the date) | STOCK_NOT_RESERVED, PICK_NOT_STARTED, NOT_DISPATCHED |

**Prefill**: for SUPPLIER_LATE, the form is prefilled with `split_delivery`, the late line deferred to its supplier date and the other lines kept. The coordinator can change any field.

**Validation**

| Check | Error |
|---|---|
| Plan type offered for at least one active flag | `plan type not offered` |
| Every line id belongs to the order | `unknown line` |
| `split_delivery`: both lists non-empty, no overlap, together every line | `lines do not add up` |
| `newDate` not before the clock date | `date in the past` |
| `newWindow` is a market delivery window | `unknown window` |
| `keep_promise`: `note` not empty | `note required` |
| `confirmedBy` present | `confirmedBy required` |

All errors use code `invalid_request`. `planId` = `PLAN-<orderId>-<n>`; `confirmedAt` is the clock time.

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

## Customer messages

Created in the same transaction as the plan, unless the plan is `keep_promise`. Built from fixed templates filled with order facts and plan fields only: no free text, no AI. The simulated SMS gateway is the `messages` table, shown as the outbox.

**Templates** (Swedish; English templates follow the same structure)

| Id | Plan | Template |
|---|---|---|
| `split.sv` | `split_delivery` | Hej! Din order {orderId} från {storeName} levereras i två delar: {deliverNowItems} {promisedDate} kl {window}, och {deferredItems} {newDate} kl {newWindow}. Frågor? Ring {storePhone}. |
| `reschedule.sv` | `reschedule` | Hej! Din order {orderId} från {storeName} levereras {newDate} kl {newWindow} i stället för {promisedDate}. Frågor? Ring {storePhone}. |
| `rebook.sv` | `rebook` | Hej! Vi kunde inte leverera din order {orderId}. Ny leverans: {newDate} kl {newWindow}. Frågor? Ring {storePhone}. |

**Formatting**

| Value | Swedish | English |
|---|---|---|
| Date | `onsdag 18/11` | `Wednesday 18 Nov` |
| Window | `08–12` | `08:00–12:00` |
| Items | Line descriptions joined with ", "; more than three become "{n} artiklar" | "{n} items" |

Language: the customer's `language` if a template exists, otherwise the market language. If the customer has no phone or a placeholder cannot be filled, the message is stored as `failed` with nothing sent.

**Example**: order 1001 after the split plan:

> Hej! Din order 1001 från Butik Uppsala levereras i två delar: Cement 25 kg, Armeringsjärn 12 mm 6 m onsdag 18/11 kl 08–12, och Betongblandare 140 L torsdag 19/11 kl 08–12. Frågor? Ring 070-174 06 90.

---

## Functions

| Function | Result |
|---|---|
| `listTasks(t, filter)` | Tasks; filter by `storeId`, status; open first, then earliest promised date |
| `getTask(orderId, t)` | Task with flags, plans, checklist, messages |
| `confirmPlan(orderId, plan, t)` | Stored plan and message; `conflict` if the task does not exist at `t` |
| `listOutbox(t)` | Messages with `createdAt <= t`, newest first |

---

## Tests

- An order with a flag has a task; an order without one has none.
- Flags cleared before a plan give `resolved`; after a plan they give `plan_confirmed`.
- A flag detected after the plan gives `open` again.
- Every validation check refuses an invalid plan and accepts a valid one.
- `keep_promise` stores a plan and no message.
- Each plan type produces the expected text, with no `{` left in the body.
- Order 1001 split plan gives the checklist "Book a second shipment for lines 1001-3 on Thu 19 Nov 08:00–12:00" and exactly the example message above.
