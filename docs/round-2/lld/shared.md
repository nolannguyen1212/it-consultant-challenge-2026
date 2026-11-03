# Shared Conventions

Rules every component follows. Component documents refer to this one instead of repeating it.

## Index

- [Time](#time)
- [Identifiers](#identifiers)
- [Events](#events)
- [Settling](#settling)
- [APIs](#apis)
- [Shared order model](#shared-order-model)
- [Market settings](#market-settings)
- [Reset](#reset)
- [Logging](#logging)

---

## Time

**Types**

| Type | Format | Example |
|---|---|---|
| Date | `YYYY-MM-DD` | `2026-11-18` |
| ClockTime | `HH:MM`, local to the market | `06:30` |
| Timestamp | ISO 8601 with offset | `2026-11-16T07:45:00+01:00` |

**Rules**

- "Now" always comes from the Clock (`GET /clock`), never from system time.
- Every fact carries two times:

| Field | Meaning | Used by |
|---|---|---|
| `occurredAt` | When it happened in the source system | Screens, KPIs |
| `knownAt` | When the layer could first know it | Rules, as-of reads |

- A read "as of now" returns only facts with `knownAt` at or before now.
- Times without offset (the Swedish warehouse export) are converted with the market time zone at the adapter. Nothing after the adapter sees a time without offset.
- Comparisons between timestamps use the instant, not the text.

---

## Identifiers

| Entity | Format | Example |
|---|---|---|
| Order | Source order number | `1001` |
| Order line | `<orderId>-<lineNo>` | `1001-3` |
| Shipment | Carrier shipment id | `SHP-1001` |
| Purchase order | Purchasing number | `PO-1001-3` |
| Customer | Source customer number | `K-1001` |
| Timeline event | `evt-` + hash of (source, record key, event type, `occurredAt`) | `evt-9f2c...` |
| Flag | `<ruleId>:<orderId>:<target>:<detectedAt>` where target is a line id, shipment id or `order` | `SUPPLIER_LATE:1001:1001-3:2026-11-16T07:45:00+01:00` |
| Task | `TASK-<orderId>-<n>`, `n` counts tasks of that order from 1 | `TASK-1001-1` |
| Plan | `PLAN-<taskId>-<n>` | `PLAN-TASK-1001-1-1` |
| Message | `MSG-<planId>` | `MSG-PLAN-TASK-1001-1-1` |
| Mail | Mailbox id | `mail-002` |
| Domain event | `<producer>-` + hash of (type, causing event id, payload key) | `risk-41ab...` |

Ids are deterministic: the same input always gives the same id. This makes every consumer idempotent and every run of the demo identical.

---

## Events

**Envelope**

| Field | Type | Meaning |
|---|---|---|
| `eventId` | string | Deterministic, unique |
| `type` | string | Name from the catalogue below |
| `producer` | string | Component key |
| `emittedAt` | Timestamp | Clock time when emitted |
| `causationId` | string or null | `eventId` or command id that caused this event |
| `orderKey` | string or null | Order id, used to keep events of one order in order |
| `payload` | object | Event-specific content |

**Delivery**

- At least once. A consumer stores the `eventId`s it has processed and ignores repeats.
- Events with the same `orderKey` are delivered in the order they were emitted.
- A consumer finishes handling an event, including publishing every event it causes, before acknowledging it.

**Catalogue**

| Event | Producer | Consumers | Payload |
|---|---|---|---|
| `ClockAdvanced` | clock | adapter-se, mail-reader, risk | `from`, `to` |
| `ClockReset` | clock | all with state | `start` |
| `SourceFactsIngested` | adapter-se | timeline | `batchId`, `orders[]`, `customers[]`, `shipments[]`, `events[]` |
| `SupplierConfirmationApproved` | mail-reader | timeline | `mailId`, `orderId`, `lineId`, `purchaseOrderId`, `confirmedDate`, `quantity`, `receivedAt`, `reviewedBy`, `reviewedAt` |
| `TimelineUpdated` | timeline | risk | `orderIds[]` |
| `RiskFlagRaised` | risk | tasks | `flag` (see [Risk engine](risk-engine.md#flag)) |
| `RiskFlagCleared` | risk | tasks | `flagId`, `orderId`, `clearedAt`, `clearReason` |
| `PlanConfirmed` | tasks | notify | `taskId`, `planId`, `orderId`, `plan`, `confirmedBy`, `confirmedAt` |

---

## Settling

A clock advance or a user command starts a chain of events. Screens must not reload in the middle of a chain.

```mermaid
flowchart LR
    A["Command or<br/>clock advance"] --> B["Events flow<br/>through components"]
    B --> C{"Every component:<br/>pendingEvents = 0?"}
    C -- no --> B
    C -- yes --> D["Settled:<br/>reply to caller"]
```

- Every component with an event inbox exposes `GET /internal/status` returning `{ pendingEvents, processedEvents }`.
- Because a component publishes the events it causes before acknowledging, the system is settled when every component reports `pendingEvents = 0` at the same time.
- The Clock and the gateway wait for settling before they reply. Timeout: 30 seconds, then reply `unavailable`.

---

## APIs

- JSON request and response bodies; UTF-8.
- Lists are returned whole. The demo data is small, so there is no pagination in the MVP.
- Commands accept an optional `requestId`. The same `requestId` sent twice returns the first result without repeating the effect.
- Error shape:

```json
{ "error": { "code": "conflict", "message": "Task TASK-1001-1 is resolved" } }
```

| Code | HTTP status | When |
|---|---|---|
| `invalid_request` | 400 | Body or parameter fails validation |
| `not_found` | 404 | Id does not exist |
| `conflict` | 409 | Command not allowed in the current state |
| `unavailable` | 503 | Dependency down or settling timed out |

---

## Shared order model

Used by every component after the adapter.

**Order**

| Field | Type | Notes |
|---|---|---|
| `orderId` | string | |
| `country` | `SE`, `DK`, `NO` | |
| `storeId` | string | Ordering store; owns the task |
| `customerId` | string | |
| `customerType` | `B2B`, `B2C` | |
| `createdAt` | Timestamp | |
| `promisedDate` | Date | |
| `deliveryWindow` | `{ from: ClockTime, to: ClockTime }` | |
| `deliveryAddress` | string | |
| `lines` | list of OrderLine | |

**OrderLine**: one variant per source.

| Field | Store | Warehouse | Supplier |
|---|---|---|---|
| `lineId`, `lineNo`, `sku`, `description`, `quantity`, `unit` | yes | yes | yes |
| `source` | `store` | `warehouse` | `supplier` |
| `storeId` | yes | | |
| `warehouseId` | | yes | |
| `supplierId`, `purchaseOrderId` | | | yes |

**Shipment**

| Field | Type |
|---|---|
| `shipmentId` | string |
| `orderId` | string |
| `carrier` | string |
| `plannedDeparture` | Timestamp |
| `dispatchCutoff` | Timestamp |

**Customer**

| Field | Type |
|---|---|
| `customerId` | string |
| `name` | string |
| `type` | `B2B`, `B2C` |
| `phone` | string |
| `language` | string |

**TimelineEvent**: common fields `eventId`, `orderId`, `type`, `occurredAt`, `knownAt`, `source` (`order`, `warehouse`, `purchasing`, `carrier`, `supplier_mail`).

| Type | Target | Extra fields |
|---|---|---|
| `order_created` | order | |
| `stock_reserved`, `pick_started`, `picked`, `packed` | `lineId` | |
| `po_placed`, `goods_received` | `lineId` | |
| `supplier_confirmed` | `lineId` | `confirmedDate`, and `mailId` when the source is `supplier_mail` |
| `shipment_booked`, `dispatched`, `delivered` | `shipmentId` | |
| `delivery_failed` | `shipmentId` | `reason` |

---

## Market settings

One settings record per market, read at start-up by every component that needs it.

**Sweden**

| Setting | Value |
|---|---|
| `timeZone` | Europe/Stockholm |
| `utcOffset` | +01:00 (no daylight-saving change in the demo week) |
| `language` | sv |
| `plannedDepartureTime` | 06:30 |
| `dispatchCutoffTime` | 07:00 |
| `reserveLeadHours` | 24 |
| `pickLeadHours` | 12 |
| `deliveryWindows` | 08:00–12:00, 12:00–16:00 |

**Store directory**

| Store | Name | City | Phone |
|---|---|---|---|
| SE-101 | Butik Uppsala | Uppsala | 070-174 06 90 |
| SE-102 | Butik Västerås | Västerås | 070-174 06 91 |
| SE-103 | Butik Örebro | Örebro | 070-174 06 92 |
| SE-104 | Butik Norrköping | Norrköping | 070-174 06 93 |

**Supplier directory**

| Supplier | Name | Mail address |
|---|---|---|
| LEV-201 | Mixtek Maskin AB | order@mixtek.example |
| LEV-202 | Takform AB | anna@takform.example |
| LEV-203 | Nordic Window Supply | sales@nordicwindow.example |

All names, addresses and numbers are fictional. Phone numbers use the range Sweden reserves for fiction.

---

## Reset

1. The Clock emits `ClockReset { start }`.
2. Every component with state deletes all of its data, including processed event ids.
3. The Clock waits for settling, then emits `ClockAdvanced { from: dataStart, to: start }` so the adapter reads everything known before the demo starts.

`dataStart` and `start` are defined in [Clock](clock.md#state).

---

## Logging

One structured line per handled event, command and rejected record.

| Field | Content |
|---|---|
| `component` | Component key |
| `clock` | Current demo time |
| `kind` | `event`, `command`, `rejected`, `error` |
| `id` | Event id, command id or record key |
| `orderId` | When known |
| `outcome` | `ok`, `ignored_duplicate`, `rejected`, `failed` |
| `reason` | For anything not `ok` |
