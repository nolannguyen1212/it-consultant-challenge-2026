# Round 2: Low-Level Design

Low-level design of `../hld.md`, precise enough to build it. The MVP has three apps: the **API** (the product; Python packages of plain functions and one SQLite file, the shared order database), the **simulator** (plays the source systems for the demo) and the **web app**.

## Reading order

1. This page: conventions, shared model, market settings
2. [Simulator](simulator.md): how the demo feeds the API
3. [Scenario](scenario.md): the demo week per country, expected results
4. [Ingest](ingest.md): ingest endpoints, adapter, supplier email reader
5. [Orders](orders.md): clock, timeline, derived status
6. [Risk](risk.md): the five rules
7. [Actions](actions.md): tasks, plans, customer messages
8. [Web](web.md): API routes, screens, KPIs

## Modules at a glance

| App | Module | Depends on | Stores | Computes |
|---|---|---|---|---|
| Simulator | | Scenario, API | Its own position in the demo week | What to send next |
| API | Ingest | LLM | Orders, lines, shipments, events, quarantine, emails, extractions, reviews, data freshness | |
| API | Orders | Ingest tables | | Order view and status at "now" |
| API | Risk | Orders | | Flags at "now" |
| API | Actions | Orders, Risk | Plans, messages | Tasks at "now" |
| API | Routes | All | | JSON for screens, KPIs |
| Web | | API, simulator (demo bar only) | | Screens |

Dependencies inside the API only point backwards (Routes, Actions, Risk, Orders, Ingest), so there are no cycles. The API never calls the simulator.

## Index

- [Time](#time)
- [Identifiers](#identifiers)
- [Shared order model](#shared-order-model)
- [Market settings](#market-settings)
- [API conventions](#api-conventions)
- [Clock](#clock)

---

## Time

| Type | Format | Example |
|---|---|---|
| Date | `YYYY-MM-DD` | `2026-11-18` |
| ClockTime | `HH:MM`, local to the market | `06:30` |
| Timestamp | ISO 8601 with offset | `2026-11-16T07:45:00+01:00` |

- "Now" always comes from the configured [clock](#clock).
- Every fact carries one time, `at`: when the layer could first know it. Rules and screens use only facts with `at` at or before now.
- For a supplier email confirmation, `at` is the time a person approved it, not the time the email arrived.
- Every time carries an offset; timestamps are compared as instants, not as text.
- The API opens one SQLite connection per thread in WAL mode, and reads all source data inside one transaction, so a screen never sees a batch that is half written.

---

## Identifiers

Ids are deterministic, so every run of the demo gives the same ids.

| Entity | Format | Example |
|---|---|---|
| Order | Source order number; 1xxx Sweden, 2xxx Denmark, 3xxx Norway | `1001` |
| Order line | `<orderId>-<lineNo>` | `1001-3` |
| Shipment | `SHP-<orderId>` | `SHP-1001` |
| Purchase order | `PO-<orderId>-<lineNo>` | `PO-1001-3` |
| Customer | Source customer number | `C-1001` |
| Timeline event | `evt-` + hash of (source, target, type, `at`) | `evt-9f2c...` |
| Flag | `<ruleId>:<target>:<detectedAt>`, target is a line id or shipment id | `SUPPLIER_LATE:1001-3:2026-11-16T07:45:00+01:00` |
| Task | `TASK-<orderId>` | `TASK-1001` |
| Email | Mailbox id | `email-001` |
| Store | `<country>-<number>` | `SE-101` |

---

## Shared order model

Used by every module after the adapter.

**Order**: `orderId`, `country` (`SE`, `DK`, `NO`), `storeId`, `customerId`, `customerType` (`business`, `consumer`), `createdAt`, `promisedDate`, `deliveryWindow { from, to }`, `address`, `lines[]`.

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

One settings object per market, in code. The rules read the settings of the order's country, so a difference between countries is a setting, not new code.

| Setting | Sweden (SE) | Denmark (DK) | Norway (NO) |
|---|---|---|---|
| Time zone | Europe/Stockholm | Europe/Copenhagen | Europe/Oslo |
| Offset in the demo week | +01:00 | +01:00 | +01:00 |
| `plannedDepartureTime` | 06:30 | 06:00 | 06:30 |
| `dispatchCutoffTime` | 07:00 | 06:30 | 07:00 |
| `reserveLeadHours` | 24 | 24 | 36 |
| `pickLeadHours` | 12 | 12 | 12 |
| Delivery windows | 08-12, 12-16 | 08-12, 12-16 | 08-12, 12-16 |

**Stores**

| Store | Country | Name | Phone |
|---|---|---|---|
| SE-101 | SE | Uppsala Store | 070-174 06 90 |
| SE-102 | SE | Vasteras Store | 070-174 06 91 |
| SE-103 | SE | Orebro Store | 070-174 06 92 |
| SE-104 | SE | Norrkoping Store | 070-174 06 93 |
| DK-201 | DK | Copenhagen Store | +45 0000 0201 |
| DK-202 | DK | Aarhus Store | +45 0000 0202 |
| NO-301 | NO | Oslo Store | +47 0000 0301 |
| NO-302 | NO | Bergen Store | +47 0000 0302 |

**Suppliers** (shared by all markets)

| Supplier | Name | Email address |
|---|---|---|
| SUP-201 | Mixtek Machines Ltd | order@mixtek.example |
| SUP-202 | Roofform Ltd | anna@roofform.example |
| SUP-203 | Nordic Window Supply | sales@nordicwindow.example |

All names, addresses and numbers are fictional. Swedish phone numbers use the range Sweden reserves for fiction; Danish and Norwegian numbers are deliberately invalid.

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

## Clock

The API reads "now" from one clock, chosen by the setting `CLOCK`:

| `CLOCK` | "Now" is | Used for |
|---|---|---|
| `source` (default) | The data freshness time: the latest time the sources reported they are synced to (`POST /ingest/sync`). Before the first sync nothing is visible | The demo |
| `system` | The server's time | A real rollout |

The data freshness time only moves forward; an earlier time is refused with `conflict`. The API has no reset: starting over means emptying the database (`make reset`) and replaying the sources.
