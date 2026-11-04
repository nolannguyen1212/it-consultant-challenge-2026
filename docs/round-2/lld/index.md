# Round 2: Low-Level Design

Low-level design of the modules in `../hld.md`, precise enough to build them. The MVP is one Python backend and one React frontend. Each backend module is a Python package of plain functions; source data and user actions live in one SQLite file, the shared order database.

## Reading order

1. This page: conventions, shared model, settings
2. [Seed data](seed-data.md): source formats, scenarios, expected results
3. [Ingest](ingest.md): adapter and supplier email reader
4. [Orders](orders.md): timeline, derived status, demo clock
5. [Risk](risk.md): the five rules
6. [Actions](actions.md): tasks, plans, customer messages
7. [Web](web.md): API routes, screens, KPIs

## Modules at a glance

| Module | Depends on | Stores | Computes |
|---|---|---|---|
| Ingest | Seed files, LLM | Orders, lines, shipments, events, quarantine, emails, extractions, reviews | |
| Orders | Ingest tables | Clock time | Order view and status at time `t` |
| Risk | Orders | | Flags at time `t` |
| Actions | Orders, Risk | Plans, messages | Tasks at time `t` |
| Web | All | | Screens, KPIs |

Dependencies only point backwards (Web, Actions, Risk, Orders, Ingest), so there are no cycles.

## Index

- [Time](#time)
- [Identifiers](#identifiers)
- [Shared order model](#shared-order-model)
- [Market settings](#market-settings)
- [API conventions](#api-conventions)
- [Reset](#reset)

---

## Time

| Type | Format | Example |
|---|---|---|
| Date | `YYYY-MM-DD` | `2026-11-18` |
| ClockTime | `HH:MM`, local to the market | `06:30` |
| Timestamp | ISO 8601 with offset | `2026-11-16T07:45:00+01:00` |

- "Now" always comes from the demo clock (see [Orders](orders.md#demo-clock)), never from system time.
- Every fact carries one time, `at`: when the layer could first know it. Rules and screens use only facts with `at` at or before now.
- For a supplier email confirmation, `at` is the time a person approved it, not the time the email arrived.
- Every time carries an offset; timestamps are compared as instants, not as text.

---

## Identifiers

Ids are deterministic, so every run of the demo gives the same ids.

| Entity | Format | Example |
|---|---|---|
| Order | Source order number | `1001` |
| Order line | `<orderId>-<lineNo>` | `1001-3` |
| Shipment | `SHP-<orderId>` | `SHP-1001` |
| Purchase order | `PO-<orderId>-<lineNo>` | `PO-1001-3` |
| Customer | Source customer number | `C-1001` |
| Timeline event | `evt-` + hash of (source, target, type, `at`) | `evt-9f2c...` |
| Flag | `<ruleId>:<target>:<detectedAt>`, target is a line id or shipment id | `SUPPLIER_LATE:1001-3:2026-11-16T07:45:00+01:00` |
| Task | `TASK-<orderId>` | `TASK-1001` |
| Email | File name | `email-001` |

---

## Shared order model

Used by every module after the adapter.

**Order**: `orderId`, `country` (`SE`), `storeId`, `customerId`, `customerType` (`business`, `consumer`), `createdAt`, `promisedDate`, `deliveryWindow { from, to }`, `address`, `lines[]`.

**OrderLine**: `lineId`, `lineNo`, `sku`, `description`, `quantity`, `unit`, `source` (`store`, `warehouse`, `supplier`), `supplierId` and `purchaseOrderId` (supplier lines only).

**Shipment**: `shipmentId`, `orderId`, `carrier`, `plannedDeparture`, `dispatchCutoff`.

**Customer**: `customerId`, `name`, `type`, `phone`.

**TimelineEvent**: `eventId`, `orderId`, `lineId` or `shipmentId`, `type`, `at`, `source` (`order_system`, `warehouse`, `purchasing`, `carrier`, `supplier_email`), plus `confirmedDate`, `emailId` or `reason` when the type needs it.

| Type | Target | Extra |
|---|---|---|
| `order_created` | order | |
| `stock_reserved`, `pick_started`, `picked`, `packed` | line | |
| `po_placed`, `goods_received` | line | |
| `supplier_confirmed` | line | `confirmedDate`; `emailId` when from an email |
| `shipment_booked`, `dispatched`, `delivered` | shipment | |
| `delivery_failed` | shipment | `reason` |

---

## Market settings

One settings object per market, in code.

**Sweden**

| Setting | Value |
|---|---|
| `timeZone` | Europe/Stockholm (+01:00 in the demo week) |
| `plannedDepartureTime` | 06:30 |
| `dispatchCutoffTime` | 07:00 |
| `reserveLeadHours` | 24 |
| `pickLeadHours` | 12 |
| `deliveryWindows` | 08:00–12:00, 12:00–16:00 |

**Stores**

| Store | Name | Phone |
|---|---|---|
| SE-101 | Uppsala Store | 070-174 06 90 |
| SE-102 | Vasteras Store | 070-174 06 91 |
| SE-103 | Orebro Store | 070-174 06 92 |
| SE-104 | Norrkoping Store | 070-174 06 93 |

**Suppliers**

| Supplier | Name | Email address |
|---|---|---|
| SUP-201 | Mixtek Machines Ltd | order@mixtek.example |
| SUP-202 | Roofform Ltd | anna@roofform.example |
| SUP-203 | Nordic Window Supply | sales@nordicwindow.example |

All names, addresses and numbers are fictional. Phone numbers use the range Sweden reserves for fiction.

---

## API conventions

- JSON in and out. Lists are returned whole; the data is small.
- Error shape: `{ "error": { "code": "conflict", "message": "..." } }`

| Code | HTTP status | When |
|---|---|---|
| `invalid_request` | 400 | Body or parameter fails validation |
| `not_found` | 404 | Id does not exist |
| `conflict` | 409 | Action not allowed in the current state |
| `unavailable` | 503 | The LLM did not answer |

---

## Reset

1. Delete plans, messages, reviews and extractions.
2. Set the clock to `start` (Monday 06:00).

Source data is not touched; `make seed` reloads it.
