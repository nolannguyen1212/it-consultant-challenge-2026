# Ingest

The only way data enters the API. Two parts:

- **Adapter**: receives records per country and source system, checks every record, stores the valid ones in the shared order database and sets aside the rest. Ingest is idempotent: the same record sent twice is stored once.
- **Supplier email reader**: reads each received supplier email with AI, checks the result, and lets a person approve it. AI output never reaches the rules without approval.

In the demo the [simulator](simulator.md) calls these endpoints; in a real rollout each country's connectors would.

## Index

- [Ingest endpoints](#ingest-endpoints)
- [Record shapes](#record-shapes)
- [Adapter](#adapter)
- [Data](#data)
- [Email reader: processing](#email-reader-processing)
- [Email reader: AI extraction](#email-reader-ai-extraction)
- [Email reader: checks](#email-reader-checks)
- [Email reader: review](#email-reader-review)
- [Tests](#tests)

---

## Ingest endpoints

Field names in ingest bodies are snake_case, as the source systems export them; the screen API uses camelCase.

| Method | Path | Body | Result |
|---|---|---|---|
| POST | `/ingest/{country}/order-system` | `{ "records": [order, ...] }` | Ingest result |
| POST | `/ingest/{country}/warehouse` | `{ "records": [event, ...] }` | Ingest result |
| POST | `/ingest/{country}/purchasing` | `{ "records": [event, ...] }` | Ingest result |
| POST | `/ingest/{country}/carrier` | `{ "records": [event, ...] }` | Ingest result |
| POST | `/ingest/supplier-emails` | `{ "emails": [{ email_id, sender, subject, received_at, body }] }` | Ingest result |
| POST | `/ingest/sync` | `{ "synced_to": timestamp }` | `{ now }`; see [Clock](index.md#clock) |

`country` is `SE`, `DK` or `NO`; another value returns `404`.

**Ingest result**

```json
{ "accepted": 12, "duplicates": 0, "quarantined": [ { "record_key": "9999-1", "reason": "unknown_order" } ] }
```

---

## Record shapes

One simple shape for every country and system: **one order record, then events that point to it**. A real country adapter would translate each system's own format into this shape.

**Order system**: one record per order.

```json
{
  "order_id": "1001",
  "store_id": "SE-101",
  "customer": { "customer_id": "C-1001", "name": "Berglund Groundworks Ltd", "type": "business", "phone": "070-174 06 05" },
  "created_at": "2026-11-13T10:15:00+01:00",
  "promised_date": "2026-11-18",
  "delivery_window": "08-12",
  "address": "14 Example Road, Uppsala",
  "lines": [
    { "line_no": 1, "sku": "10001", "description": "Cement 25 kg", "quantity": 50, "unit": "bag", "fulfilled_from": "store" },
    { "line_no": 3, "sku": "10003", "description": "Concrete mixer 140 L", "quantity": 1, "unit": "pcs", "fulfilled_from": "supplier", "supplier_id": "SUP-201" }
  ]
}
```

`fulfilled_from` is `store`, `warehouse` or `supplier`. `delivery_window` is `08-12` or `12-16`.

**Warehouse, purchasing, carrier**: one record per event.

```json
{ "order_id": "1001", "line_no": 1, "event": "stock_reserved", "at": "2026-11-13T10:20:00+01:00" }
```

| System | Events | Points to | Extra fields |
|---|---|---|---|
| Warehouse | `stock_reserved`, `pick_started`, `picked`, `packed` | A store or warehouse line | |
| Purchasing | `po_placed`, `supplier_confirmed`, `goods_received` | A supplier line | `confirmed_date` on `supplier_confirmed` |
| Carrier | `shipment_booked`, `dispatched`, `delivered`, `delivery_failed` | The order | `carrier`, `planned_departure` on `shipment_booked`; `reason` on `delivery_failed` |

---

## Adapter

One adapter per country, built from that country's [market settings](index.md#market-settings).

```mermaid
flowchart LR
    R["POST /ingest/{country}/{system}"] --> A["Adapter for the country<br/>check each record"]
    A -- valid, new --> T["Shared order database"]
    A -- already stored --> D["Duplicate, ignored"]
    A -- invalid --> Q["Quarantine"]
```

1. **Order system**: creates the order, its lines, the customer and an `order_created` event. A supplier line gets purchase order `PO-<orderId>-<lineNo>`.
2. **Warehouse, purchasing, carrier**: each record becomes one timeline event on its line or shipment. `shipment_booked` also creates shipment `SHP-<orderId>` with its planned departure; the dispatch cut-off is the promised date at the country's cut-off time.
3. A record whose event id is already stored counts as a duplicate and changes nothing.

| Reason | Condition |
|---|---|
| `unknown_order` | The record points to an order that does not exist |
| `unknown_line` | The record points to a line that is not on the order |
| `unknown_store` | The order's store does not belong to the country in the path |
| `wrong_line_type` | A warehouse event for a supplier line, or a purchasing event for a stock line |
| `unknown_event` | The event name is not one the system can send |
| `invalid_value` | A time, date, window or type cannot be read |
| `missing_field` | A required field is absent or empty |

Every record, accepted or not, is counted with its time, so the data quality KPI only counts records visible at "now".

---

## Data

Tables from `migrations/001_source_data.sql` and `migrations/002_user_actions.sql`:

| Table | Content |
|---|---|
| `orders`, `order_lines`, `customers`, `shipments` | [Shared order model](index.md#shared-order-model) |
| `events` | Timeline events from all systems |
| `quarantine` | Records set aside: country, system, record key, reason, raw record, time |
| `source_records` | One row per received record, accepted or not, for data quality |
| `supplier_emails` | Id, sender, subject, received time, body |
| `extractions` | Email id, AI status (`ok`, `unavailable`, `invalid_output`), extracted fields, check results |
| `reviews` | Email id, decision (`approved`, `corrected`, `rejected`), final PO, date and quantity, reviewer, review time |
| `data_freshness` | The latest `synced_to` |

---

## Email reader: processing

Runs when an email is received on `POST /ingest/supplier-emails`:

```mermaid
flowchart TB
    A["Email received"] --> B["Store email<br/>(ignored if already stored)"]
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

An approved or corrected review joins the timeline as a `supplier_confirmed` event with `source = supplier_email` and `at` = the review time. The layer cannot rely on the date before a person has approved it.

---

## Email reader: AI extraction

| Item | Value |
|---|---|
| Input | Email subject, body and received time only. No customer data |
| Instruction | Extract the purchase order number, the confirmed delivery date, the confirmed quantity and the exact sentence the date comes from. Return null for anything not stated. Set `dateIsExplicit` to false for vague phrases |
| Output | Structured output matching the schema below; every field is required and may be null |
| Timeout | 20 seconds per attempt; a busy model or a network error is retried up to 3 times with growing waits |

**Output schema**

| Field | Type | Meaning |
|---|---|---|
| `purchaseOrderId` | string or null | PO number in the email |
| `deliveryDate` | date or null | Confirmed delivery date |
| `quantity` | number or null | Confirmed quantity |
| `dateIsExplicit` | boolean | False for "early next week" and similar |
| `evidence` | string or null | The exact sentence the date was read from |

**AI status**

| Situation | AI status | Result for the email |
|---|---|---|
| Answer matches the schema and every date is ISO | `ok` | Checks decide `ready_to_approve` or `needs_manual_entry` |
| The date is not explicit and the model put the vague phrase (such as "early next week") in the date field | `ok`, with no date | `needs_manual_entry` |
| No API key, network failure, timeout or an HTTP error from the provider | `unavailable` | `needs_manual_entry` |
| Answer cut off, blocked by a content filter, not valid JSON, or a date the model calls explicit that is not ISO | `invalid_output` | `needs_manual_entry` |

The extractor receives an OpenAI SDK client, so tests pass a client whose transport is a local fake and never call the network.

**Configuration**: `LLM_API_KEY`, `LLM_MODEL` (default `claude-haiku-5-5`) and `LLM_BASE_URL` (default Anthropic's OpenAI-compatible endpoint). Every failed call is logged with the email id and the error type. Without a key, or when the model does not answer, the AI status is `unavailable`: the email goes to manual entry, as staff work today. There is no recorded or offline mode in the API; tests replace the extractor with a fake.

**Expected extractions for the scenario emails**

| Email | `purchaseOrderId` | `deliveryDate` | `quantity` | `dateIsExplicit` |
|---|---|---|---|---|
| email-001 | PO-1006-1 | 2026-11-20 | 400 | true |
| email-002 | PO-1007-1 | null | 4 | false |

---

## Email reader: checks

Every check runs and is shown, even after one fails.

| Check | Passes when |
|---|---|
| `ai_output_valid` | AI status is `ok` |
| `po_known` | The PO belongs to a supplier line |
| `sender_matches` | The sender equals the email address of that line's supplier |
| `date_present` | A delivery date was found |
| `date_explicit` | The date is explicit |
| `date_plausible` | The date is not before the PO date and at most 60 days after the email |
| `quantity_matches` | No quantity, or it equals the line quantity |
| `evidence_in_mail` | The evidence sentence appears in the body |

| Status | When |
|---|---|
| `ready_to_approve` | Not reviewed, every check passes |
| `needs_manual_entry` | Not reviewed, a check fails |
| `approved`, `corrected`, `rejected` | From the review |

The status comes from these checks, not from the model's own confidence, so a person can always see why an email needs attention.

---

## Email reader: review

| Action | Allowed when | Validation | Stores |
|---|---|---|---|
| Approve | `ready_to_approve` | Reviewer name present | The extracted fields |
| Correct | `ready_to_approve` or `needs_manual_entry` | Reviewer name present; PO known; date present and not before the PO date | The entered fields |
| Reject | `ready_to_approve` or `needs_manual_entry` | Reviewer name present | Decision only |

The review time is the clock time. Approve is not offered for `needs_manual_entry`: the person must enter the fields. Any action on a reviewed email returns `conflict`.

---

## Tests

- Each quarantine reason, with one crafted record per case.
- Sending the same batch twice stores it once and reports duplicates.
- An order record for a store of another country is quarantined as `unknown_store`.
- `POST /ingest/sync` with an earlier time returns `409`.
- Each email check, one case per problem: missing, vague, too early or too late date, wrong quantity, sender who is not the line's supplier, unknown PO, evidence not in the email (line breaks and spaces are ignored).
- Review rules: approve only when every check passes; correct refuses an unknown PO, a missing date and a date before the order; a reviewed email cannot be reviewed again; a reviewer name is required.
- The LLM extractor with a fake transport: a valid answer, a vague answer, a server error, a network failure, a cut-off answer, an answer outside the schema, a non-ISO date, and a vague phrase in the date of a vague answer; only the email text is sent, with a JSON schema response format.
- No API key: every email goes to manual entry and the rest of the API keeps working.
