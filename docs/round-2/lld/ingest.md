# Ingest

Brings outside data into the shared model. Two parts:

- **Swedish adapter**: reads the four source files and translates them. It is the only code that knows Swedish field names, codes and time formats. A new country gets a new adapter; nothing after it changes.
- **Supplier mail reader**: reads supplier emails with AI, checks the result, and lets a person approve it. AI output never reaches the rules without approval.

## Index

- [Tables](#tables)
- [Adapter: load](#adapter-load)
- [Adapter: mapping](#adapter-mapping)
- [Adapter: validation](#adapter-validation)
- [Mail reader: processing](#mail-reader-processing)
- [Mail reader: AI extraction](#mail-reader-ai-extraction)
- [Mail reader: checks](#mail-reader-checks)
- [Mail reader: review](#mail-reader-review)
- [Functions](#functions)
- [Tests](#tests)

---

## Tables

Source data, written once at start-up:

| Table | Content |
|---|---|
| `orders`, `order_lines`, `shipments`, `customers` | [Shared order model](index.md#shared-order-model) |
| `events` | Timeline events; primary key `eventId` |
| `quarantine` | `source`, `recordKey`, `reason`, `raw`, `knownAt` |
| `mails` | `mailId`, `from`, `subject`, `receivedAt`, `body` |

Written during the demo, deleted on reset:

| Table | Content |
|---|---|
| `extractions` | `mailId`, `purchaseOrderId`, `deliveryDate`, `quantity`, `dateIsExplicit`, `evidence`, `aiStatus` (`ok`, `unavailable`, `invalid_output`), `checks[]`, `orderId`, `lineId` |
| `reviews` | `mailId`, `status` (`approved`, `corrected`, `rejected`), final `purchaseOrderId`, `deliveryDate`, `quantity`, `reviewedBy`, `reviewedAt` |

A mail with an extraction and no review is waiting for review.

---

## Adapter: load

Runs once when the application starts, and on demand from a script.

1. Clear the source tables.
2. Read `orders.json` and `customers.json`; map orders, lines and customers.
3. Read `picking.csv`, `purchase-orders.json` and `events.ndjson`; map each record to events and shipments.
4. Validate every record against the orders read in step 2. An invalid record goes to `quarantine`; the rest continue.
5. Read the mail files into `mails`.
6. Write everything in one transaction.

Because every fact keeps its own `knownAt`, loading the whole week at once is safe: screens only see facts known at the clock time.

---

## Adapter: mapping

**Order system**

| Source | Shared model |
|---|---|
| `ordernr` | `orderId` |
| `kundnr` | `customerId` |
| `kundtyp` `FORETAG` / `PRIVAT` | `customerType` `B2B` / `B2C` |
| `butik` | `storeId` |
| `skapad` | `createdAt`; event `order_created` with `occurredAt = knownAt = skapad` |
| `leveransdatum` | `promisedDate` |
| `leveransfonster` `08-12` / `12-16` | `deliveryWindow` `{08:00, 12:00}` / `{12:00, 16:00}` |
| `leveransadress` | `deliveryAddress` |
| `rader[].radnr` | `lineNo`; `lineId = <ordernr>-<radnr>` |
| `rader[].artikelnr`, `benamning`, `antal`, `enhet` | `sku`, `description`, `quantity`, `unit` |
| `rader[].kalla` `BUTIK` / `CENTRALLAGER` / `LEVERANTOR` | `source` `store` / `warehouse` / `supplier`; `locationId = plats` |
| supplier lines | `purchaseOrderId = PO-<ordernr>-<radnr>` |

`country` is always `SE` for this adapter.

**Customers**: `kundnr` to `customerId`, `namn` to `name`, `kundtyp` to `type`, `mobil` to `phone`, `sprak` to `language`.

**Warehouse**: each non-empty step cell becomes one event on line `<ordernr>-<radnr>`. Local time `YYYY-MM-DD HH:MM` becomes `YYYY-MM-DDTHH:MM:00+01:00`.

| Column | Event |
|---|---|
| `reserverad` | `stock_reserved` |
| `plock_start` | `pick_started` |
| `plockad` | `picked` |
| `packad` | `packed` |

**Purchasing**

| Source | Event |
|---|---|
| `bestalld` | `po_placed` |
| each `bekraftelser[]` entry | `supplier_confirmed`, `confirmedDate = leveransdatum`, time `mottagen` |
| `inleverans` (if set) | `goods_received` |

**Carrier**

| `kod` | Result |
|---|---|
| `BKD` | Shipment (`shipmentId = sandningsid`, `carrier = transportor`, `plannedDeparture = planerad_avgang`, `dispatchCutoff` = promised date at 07:00) and event `shipment_booked` |
| `DSP` | `dispatched` |
| `DLV` | `delivered` |
| `FLD` | `delivery_failed`, `reason = orsak` |

For every source event, `occurredAt = knownAt` = the source time.

---

## Adapter: validation

| Code | Condition |
|---|---|
| `unknown_order` | Warehouse row, purchase order or carrier event refers to an order that does not exist |
| `unknown_line` | Warehouse row or purchase order refers to a line not on the order |
| `source_mismatch` | Warehouse row for a supplier line, or purchase order for a stock line |
| `invalid_time` | A date or time cannot be parsed |
| `unknown_code` | `kundtyp`, `kalla`, `leveransfonster` or carrier `kod` not in the mapping |
| `missing_field` | A required field is absent or empty |

`knownAt` of a quarantined record is its own source time, or the start of the data if it has none. The data quality KPI counts read and quarantined records known at the clock time.

---

## Mail reader: processing

Runs each time the clock moves (see [Orders](orders.md#demo-clock)):

```mermaid
flowchart TB
    A["Clock moved to t"] --> B["Mails with receivedAt <= t<br/>and no extraction"]
    B --> C["AI extraction"]
    C --> D["Checks against<br/>known facts"]
    D --> E["Store extraction<br/>and checks"]
    E --> F["Person reviews<br/>in the web app"]
    F -- approve or correct --> G["Store review;<br/>confirmation joins the timeline"]
    F -- reject --> H["Store review;<br/>nothing joins"]

    classDef ai fill:#ede9fe,stroke:#7c3aed,color:#111
    classDef human fill:#dcfce7,stroke:#16a34a,color:#111
    class C ai
    class F human
```

An approved or corrected review is read by [Orders](orders.md#timeline) as a `supplier_confirmed` event with `source = supplier_mail`, `occurredAt = receivedAt` and `knownAt = reviewedAt`. The layer cannot rely on the date before a person has approved it.

---

## Mail reader: AI extraction

| Item | Value |
|---|---|
| Input | Mail subject and body only. No customer data |
| Instruction | Extract the purchase order number, the confirmed delivery date, the confirmed quantity and the exact sentence the date comes from. Return null for anything not stated. Set `dateIsExplicit` to false for vague phrases |
| Reference date | The mail's `receivedAt`, so that "fredag 20/11" resolves to a full date |
| Output | Structured output matching the schema below |
| Temperature | 0 |
| Timeout | 20 seconds, one retry |

**Output schema**

| Field | Type | Meaning |
|---|---|---|
| `purchaseOrderId` | string or null | PO number in the mail |
| `deliveryDate` | Date or null | Confirmed delivery date |
| `quantity` | number or null | Confirmed quantity |
| `dateIsExplicit` | boolean | False for "early next week" and similar |
| `evidence` | string or null | The exact sentence the date was read from |

**Modes**, set by an environment variable:

| Mode | Behaviour | Used for |
|---|---|---|
| `live` | Calls the LLM | Demo |
| `recorded` | Returns the stored answer per mail id from `seed/se/supplier-mail/recorded.json` | Tests, and the demo if the LLM is down |

**Expected extractions**

| Mail | `purchaseOrderId` | `deliveryDate` | `quantity` | `dateIsExplicit` |
|---|---|---|---|---|
| mail-001 | PO-1008-1 | 2026-11-18 | 1 | true |
| mail-002 | PO-1006-1 | 2026-11-20 | 400 | true |
| mail-003 | PO-1007-1 | null | 4 | false |

---

## Mail reader: checks

Every check runs and is shown, even after one fails.

| Check | Passes when |
|---|---|
| `ai_output_valid` | `aiStatus` is `ok` |
| `po_known` | `purchaseOrderId` belongs to a supplier line |
| `sender_matches` | The mail's `from` equals the mail address of that line's supplier |
| `date_present` | `deliveryDate` is not null |
| `date_explicit` | `dateIsExplicit` is true |
| `date_plausible` | `deliveryDate` is not before the PO date and at most 60 days after `receivedAt` |
| `quantity_matches` | `quantity` is null or equals the line quantity |
| `evidence_in_mail` | `evidence` appears word for word in the body |

**Review status**, shown in the web app:

| Status | When |
|---|---|
| `ready_to_approve` | No review yet, every check passes |
| `needs_manual_entry` | No review yet, a check fails |
| `approved`, `corrected`, `rejected` | From the review |

The status comes from these checks, not from the model's own confidence, so a person can always see why a mail needs attention.

---

## Mail reader: review

| Action | Allowed when | Validation | Stores |
|---|---|---|---|
| Approve | `ready_to_approve` | `reviewedBy` present | Review with the extracted fields |
| Correct | `ready_to_approve` or `needs_manual_entry` | `reviewedBy` present; PO known; date valid and not before the PO date | Review with the entered fields |
| Reject | `ready_to_approve` or `needs_manual_entry` | `reviewedBy` present | Review, status `rejected` |

`reviewedAt` is the clock time. Approve is not offered for `needs_manual_entry`: the person must enter the fields. Any action on a reviewed mail returns `conflict`.

---

## Functions

| Function | Result |
|---|---|
| `loadSeed()` | Loads all source data; returns counts per source |
| `extractNewMails(now)` | Runs extraction and checks for newly visible mails |
| `listMails(now)` | Visible mails with status |
| `getMail(mailId)` | Mail, extraction, checks, review, resolved order and line |
| `reviewMail(mailId, action, fields, now)` | Stored review |
| `dataQuality(now)` | Per source: records read, accepted, quarantined |
| `listQuarantine(now)` | Quarantined records |

---

## Tests

- Each row of every mapping table, with one source record per case.
- Each validation code, including the two seeded invalid records.
- Warehouse local time converts to `+01:00`.
- Loading twice gives the same rows and ids.
- In `recorded` mode: mail-001 and mail-002 reach `ready_to_approve`; mail-003 reaches `needs_manual_entry` with `date_present` and `date_explicit` failed.
- Each check fails on its own with a crafted extraction.
- LLM down gives `needs_manual_entry`, and the rest of the app keeps working.
- No customer name, phone or address appears in any request to the LLM.
