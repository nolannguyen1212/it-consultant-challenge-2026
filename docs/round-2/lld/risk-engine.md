# Risk Engine

Applies the risk rules and keeps the set of flags. It is the only component that decides an order is at risk. Every flag has one rule, one reason and one suggested fix.

## Index

- [Interfaces](#interfaces)
- [Data owned](#data-owned)
- [Flag](#flag)
- [Evaluation model](#evaluation-model)
- [Rules](#rules)
- [Processing](#processing)
- [Texts](#texts)
- [API](#api)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes**

| Event | Action |
|---|---|
| `TimelineUpdated { orderIds }` | Re-evaluate those orders |
| `ClockAdvanced(from, to)` | Re-evaluate orders with a deadline in `(from, to]` |
| `ClockReset` | Delete all owned data |

**Produces**: `RiskFlagRaised`, `RiskFlagCleared`.

**Calls**: Order timeline `GET /orders/{orderId}`; Clock `GET /clock`.

---

## Data owned

**flags**

| Field | Type | Key |
|---|---|---|
| `flagId` | string | primary, see [identifiers](shared.md#identifiers) |
| `ruleId` | rule id | |
| `orderId` | string | index |
| `storeId` | string | index |
| `target` | `{ kind: line, lineId }`, `{ kind: shipment, shipmentId }` | |
| `status` | `active`, `cleared` | index |
| `detectedAt` | Timestamp | |
| `clearedAt` | Timestamp or null | |
| `clearReason` | string or null | |
| `reason`, `suggestedFix` | string | |
| `params` | object | Values used in the texts |

**deadlines**: when each order must next be looked at because time alone can change a rule result.

| Field | Type | Key |
|---|---|---|
| `orderId` | string | primary with `dueAt` |
| `dueAt` | Timestamp | index |

**processed_events**: for idempotency.

---

## Flag

Payload of `RiskFlagRaised`:

```json
{
  "flagId": "SUPPLIER_LATE:1001:1001-3:2026-11-16T07:45:00+01:00",
  "ruleId": "SUPPLIER_LATE",
  "orderId": "1001",
  "storeId": "SE-101",
  "target": { "kind": "line", "lineId": "1001-3" },
  "detectedAt": "2026-11-16T07:45:00+01:00",
  "reason": "Line 3 (Betongblandare 140 L) confirmed by Mixtek Maskin AB for Thu 19 Nov; promised Wed 18 Nov",
  "suggestedFix": "Split: deliver lines 1, 2 on Wed 18 Nov and line 3 on Thu 19 Nov, or move the whole delivery to Thu 19 Nov",
  "params": { "lineNo": 3, "confirmedDate": "2026-11-19", "promisedDate": "2026-11-18" }
}
```

---

## Evaluation model

Each rule is a pure function:

```
rule(order view, market settings, now) -> list of intervals [detectedAt, clearedAt or open)
```

- The function looks at the whole history known at `now` and returns every period during which the rule was true.
- `detectedAt` is the moment the rule **became** true: a deadline, or the `knownAt` of a fact. It is never the moment of evaluation.
- `clearedAt` is the `knownAt` of the fact that made it false, or open.

```mermaid
flowchart LR
    A["Order view<br/>as of now"] --> B["Rule returns<br/>intervals"]
    B --> C["Compare with<br/>stored flags"]
    C --> D["New interval:<br/>RiskFlagRaised"]
    C --> E["Interval now closed:<br/>RiskFlagCleared"]
    C --> F["No change:<br/>nothing"]
```

**Why intervals**: when the clock jumps past both a deadline and the fact that resolves it (for example "reserve by Tuesday 06:30" and "reserved Tuesday 10:05"), an evaluation that only looked at "now" would see no problem and never raise the flag. With intervals the flag is raised with `detectedAt` 06:30 and cleared at 10:05, exactly as with small steps. Results are the same however the clock is advanced.

---

## Rules

Definitions, with `departure` = shipment `plannedDeparture` and `cutoff` = shipment `dispatchCutoff`. A fact counts only if its `knownAt` is at or before `now`.

### SUPPLIER_LATE

| Item | Definition |
|---|---|
| Applies to | Each supplier line |
| Input | `supplier_confirmed` events of the line in `knownAt` order; `goods_received` |
| True while | The latest confirmation's `confirmedDate` is **on or after** `promisedDate`, and goods are not received |
| `detectedAt` | `knownAt` of the confirmation that made it true |
| `clearedAt` | `knownAt` of a later confirmation with a date before `promisedDate`, or of `goods_received` if before `departure` |
| `clearReason` | `new_confirmation` or `goods_received` |

Several intervals are possible if confirmations move back and forth; each is its own flag.

### STOCK_NOT_RESERVED

| Item | Definition |
|---|---|
| Applies to | Each store or warehouse line |
| Deadline | `departure` − `reserveLeadHours` |
| True while | Deadline passed and no `stock_reserved`, and shipment not `dispatched` |
| `detectedAt` | The deadline |
| `clearedAt` | `knownAt` of `stock_reserved`, or of `dispatched` |
| `clearReason` | `reserved` or `dispatched` |

### PICK_NOT_STARTED

| Item | Definition |
|---|---|
| Applies to | Each store or warehouse line |
| Deadline | `departure` − `pickLeadHours` |
| True while | Deadline passed and no `pick_started`, `picked` or `packed`, and shipment not `dispatched` |
| `detectedAt` | The deadline |
| `clearedAt` | `knownAt` of the first of those picking events, or of `dispatched` |
| `clearReason` | `picking_started` or `dispatched` |

### NOT_DISPATCHED

| Item | Definition |
|---|---|
| Applies to | The shipment |
| Deadline | `cutoff` |
| True while | Deadline passed and no `dispatched` and no `delivery_failed` |
| `detectedAt` | `cutoff` |
| `clearedAt` | `knownAt` of `dispatched` |
| `clearReason` | `dispatched` |

### DELIVERY_FAILED

| Item | Definition |
|---|---|
| Applies to | The shipment |
| True while | A `delivery_failed` event exists |
| `detectedAt` | `knownAt` of `delivery_failed` |
| `clearedAt` | Never; the failure is a fact. The task is closed by the coordinator |

### Boundaries

- A fact with `knownAt` exactly at the deadline counts as on time: no flag.
- A deadline exactly at `now` has passed: the flag is raised.
- An order with no shipment yet has no shipment-based deadline.

---

## Processing

**On `TimelineUpdated { orderIds }`**

1. For each order: read the order view as of now.
2. Run every rule; collect intervals.
3. Reconcile with stored flags of the order:

| Interval | Stored flag | Action |
|---|---|---|
| New `detectedAt` | none | Store `active` (or `cleared` if the interval is already closed); emit `RiskFlagRaised`; if closed, also emit `RiskFlagCleared` |
| Closed | `active` | Set `cleared`; emit `RiskFlagCleared` |
| Same as stored | same | Nothing |

4. Recompute the order's `deadlines`: every rule deadline still in the future, for lines that are not yet past that step.

**On `ClockAdvanced(from, to)`**

1. Select orders with a `deadlines.dueAt` in `(from, to]`.
2. Evaluate them as above.
3. Delete deadlines at or before `to`.

Events for one order are emitted in `detectedAt` order, raised before cleared, so the Task service sees the history in the order it happened.

---

## Texts

Built from fixed templates and the flag `params`. Dates are shown as `Wed 18 Nov`, times as `06:30`. The store screens are in English for the demo audience; customer messages are in the customer's language (see [Notification service](notification-service.md)).

| Rule | Reason | Suggested fix |
|---|---|---|
| SUPPLIER_LATE | Line {lineNo} ({description}) confirmed by {supplierName} for {confirmedDate}; promised {promisedDate} | Split: deliver lines {readyLines} on {promisedDate} and line {lineNo} on {confirmedDate}, or move the whole delivery to {confirmedDate} |
| STOCK_NOT_RESERVED | Line {lineNo} ({description}) not reserved {reserveLeadHours} h before departure ({departure}) | Reserve from {locationId} or another location today |
| PICK_NOT_STARTED | Line {lineNo} ({description}) not being picked {pickLeadHours} h before departure ({departure}) | Schedule picking on the next shift |
| NOT_DISPATCHED | Shipment {shipmentId} not dispatched by {cutoff} | Contact {carrier} and give the customer a new time |
| DELIVERY_FAILED | Delivery failed: {reason} | Rebook the delivery with the customer |

`readyLines` lists the other lines of the order. If the order has no other lines, the split option is left out.

---

## API

| Method | Path | Query | Result |
|---|---|---|---|
| GET | `/flags` | `status`, `storeId`, `orderId`, `ruleId` | Flags, newest `detectedAt` first |
| GET | `/flags/{flagId}` | | One flag |
| GET | `/rules` | | Rule ids, descriptions and the settings in use |
| GET | `/internal/status` | | `{ pendingEvents, processedEvents }` |

---

## Errors

| Situation | Behaviour |
|---|---|
| Timeline unavailable | Event not acknowledged; delivered again |
| Order view missing a shipment | Shipment rules skipped; line rules still run |
| Text template missing a value | Flag still raised; missing value shown as `?` and logged |

---

## Tests

- Each rule: raised, cleared, boundary at the deadline, boundary for a fact exactly at the deadline.
- SUPPLIER_LATE with a date equal to the promised date raises a flag; one day before does not.
- SUPPLIER_LATE with two confirmations (late, then on time) gives one flag raised and cleared.
- A jump past a deadline and its resolving fact raises and clears the flag with the same times as small steps.
- Each scenario in [expected results](source-simulator.md#expected-results) produces exactly the listed flags and times; background orders produce none.
- The same `TimelineUpdated` twice emits nothing the second time.
