# Risk

Applies the five risk rules. It is the only module that decides an order is at risk. It stores nothing: flags are computed from the order view at the clock time, so they can never get out of step with the data.

## Index

- [Flag](#flag)
- [Evaluation model](#evaluation-model)
- [Rules](#rules)
- [Texts](#texts)
- [Functions](#functions)
- [Tests](#tests)

---

## Flag

```json
{
  "flagId": "SUPPLIER_LATE:1001-3:2026-11-16T07:45:00+01:00",
  "ruleId": "SUPPLIER_LATE",
  "orderId": "1001",
  "storeId": "SE-101",
  "target": { "kind": "line", "lineId": "1001-3" },
  "detectedAt": "2026-11-16T07:45:00+01:00",
  "clearedAt": null,
  "clearReason": null,
  "reason": "Line 3 (Concrete mixer 140 L) confirmed by Mixtek Machines Ltd for Wed 18 Nov, too late for the 06:30 truck that day; promised Wed 18 Nov",
  "suggestedFix": "Split: deliver lines 1, 2 on Wed 18 Nov and line 3 on Thu 19 Nov, or move the whole delivery to Thu 19 Nov",
  "params": { "lineNo": 3, "confirmedDate": "2026-11-18", "suggestedDate": "2026-11-19", "promisedDate": "2026-11-18" }
}
```

A flag is **active** when `clearedAt` is null.

---

## Evaluation model

Each rule is a pure function:

```
rule(order view at t, settings of the order's country, t) -> list of flags
```

- The function looks at the whole history known at `t` and returns every period during which the rule was true, each as one flag.
- `detectedAt` is the moment the rule **became** true: a deadline, or the `at` of a fact. It is never the moment of evaluation.
- `clearedAt` is the `at` of the fact that made it false, or null.

**Why periods and not just "is it true now"**: the clock can jump past both a deadline and the fact that resolves it (for example "reserve by Tuesday 06:30" and "reserved Tuesday 10:05"). Looking only at "now" would miss the problem. With periods, the flag shows as raised at 06:30 and cleared at 10:05 however the clock is moved. The KPIs need these times to measure how early problems were caught.

---

## Rules

`departure` = shipment `plannedDeparture`; `cutoff` = shipment `dispatchCutoff`. A fact counts only if its `at` is at or before `t`; a deadline counts only if it is at or before `t`.

### SUPPLIER_LATE

| Item | Definition |
|---|---|
| Applies to | Each supplier line |
| True while | The latest confirmation's date is **on or after** `promisedDate`, and goods are not received |
| `detectedAt` | `at` of the confirmation that made it true |
| `clearedAt` | `at` of a later confirmation with a date before `promisedDate`, or of `goods_received` if before `departure` |
| `clearReason` | `new_confirmation` or `goods_received` |
| `suggestedDate` | The first weekday after the confirmed date: goods that reach the store that day miss its morning truck. The plan form is prefilled with it |

### STOCK_NOT_RESERVED

| Item | Definition |
|---|---|
| Applies to | Each store or warehouse line |
| Deadline | `departure` − `reserveLeadHours` |
| True while | Deadline passed, no `stock_reserved`, shipment not `dispatched` |
| `detectedAt` | The deadline |
| `clearedAt` | `at` of `stock_reserved` or `dispatched` |
| `clearReason` | `reserved` or `dispatched` |

### PICK_NOT_STARTED

| Item | Definition |
|---|---|
| Applies to | Each store or warehouse line |
| Deadline | `departure` − `pickLeadHours` |
| True while | Deadline passed, no `pick_started`, `picked` or `packed`, shipment not `dispatched` |
| `detectedAt` | The deadline |
| `clearedAt` | `at` of the first picking event or `dispatched` |
| `clearReason` | `picking_started` or `dispatched` |

### NOT_DISPATCHED

| Item | Definition |
|---|---|
| Applies to | The shipment |
| Deadline | `cutoff` |
| True while | Deadline passed, no `dispatched`, no `delivery_failed` |
| `detectedAt` | `cutoff` |
| `clearedAt` | `at` of `dispatched` |
| `clearReason` | `dispatched` |

### DELIVERY_FAILED

| Item | Definition |
|---|---|
| Applies to | The shipment |
| True while | A `delivery_failed` event exists |
| `detectedAt` | `at` of `delivery_failed` |
| `clearedAt` | Never; the failure is a fact. The coordinator handles it with a plan |

### Boundaries

- A fact with `at` exactly at the deadline counts as on time: no flag.
- A deadline exactly at `t` has passed: the flag is raised.
- An order with no shipment has no shipment-based deadline.

---

## Texts

Built from fixed templates and `params`. Dates shown as `Wed 18 Nov`, times as `06:30`. Store screens are in English for the demo audience.

| Rule | Reason | Suggested fix |
|---|---|---|
| SUPPLIER_LATE | Line {lineNo} ({description}) confirmed by {supplierName} for {confirmedDate}; promised {promisedDate}. When the two dates are equal, ", too late for the {departure} truck that day" follows the confirmed date | Split: deliver lines {readyLines} on {promisedDate} and line {lineNo} on {suggestedDate}, or move the whole delivery to {suggestedDate} |
| STOCK_NOT_RESERVED | Line {lineNo} ({description}) not reserved {reserveLeadHours} h before departure ({departure}) | Reserve the stock today, or move it from another location |
| PICK_NOT_STARTED | Line {lineNo} ({description}) not being picked {pickLeadHours} h before departure ({departure}) | Schedule picking on the next shift |
| NOT_DISPATCHED | Shipment {shipmentId} not dispatched by {cutoff} | Contact {carrier} and give the customer a new time |
| DELIVERY_FAILED | Delivery failed: {reason} | Rebook the delivery with the customer |

`readyLines` lists the other lines of the order. If there are none, the split option is left out.

---

## Functions

| Function | Result |
|---|---|
| `evaluate(orderView, settings)` | All flags of one order, sorted by `detectedAt` |
| `listFlags(t, filter)` | Flags of all visible orders; filter by `storeId`, `orderId`, `ruleId`, active |
| `rules()` | Rule ids, readable names and the settings in use |

---

## Tests

- Each rule: raised, cleared, boundary at the deadline, boundary for a fact exactly at the deadline.
- SUPPLIER_LATE with a date equal to the promised date raises a flag; one day before does not.
- SUPPLIER_LATE with two confirmations (late, then on time) gives one flag raised and cleared.
- Evaluating at a time past a deadline and its resolving fact gives the flag with both times.
- Each scenario in [expected results](scenario.md#expected-results) produces exactly the listed flags and times; normal orders produce none; this is the simulator's end-to-end test.
