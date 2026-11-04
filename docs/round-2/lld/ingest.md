# Ingest

Brings outside data into the shared model. Two parts:

- **Adapter**: reads the four system files, checks every record, and joins them into one list of timeline events. A record it cannot use is set aside, not allowed to stop the rest. In a real rollout each country gets its own adapter for its own systems; nothing after the adapter changes.
- **Supplier email reader**: reads supplier emails with AI, checks the result, and lets a person approve it. AI output never reaches the rules without approval.

## Index

- [Data](#data)
- [Adapter](#adapter)
- [Email reader: processing](#email-reader-processing)
- [Email reader: AI extraction](#email-reader-ai-extraction)
- [Email reader: checks](#email-reader-checks)
- [Email reader: review](#email-reader-review)
- [Tests](#tests)

---

## Data

`make seed` runs the adapter once and writes the source data into the shared order database (tables from `migrations/001_source_data.sql`). It does not change during the demo:

| Item | Content |
|---|---|
| Orders, lines, customers, shipments | [Shared order model](index.md#shared-order-model) |
| Timeline events | From all four systems, sorted by `at` |
| Quarantine | Records set aside: system, record key, reason, raw record, `at` |
| Emails | Id, sender, subject, received time, body |

User actions are stored in the same database (`migrations/002_user_actions.sql`) and deleted on reset:

| Table | Content |
|---|---|
| `extractions` | Email id, AI status (`ok`, `unavailable`, `invalid_output`), extracted fields, check results |
| `reviews` | Email id, decision (`approved`, `corrected`, `rejected`), final PO, date and quantity, reviewer, review time |

---

## Adapter

```mermaid
flowchart LR
    O[order-system.json] --> A
    W[warehouse.json] --> A
    P[purchasing.json] --> A
    C[carrier.json] --> A
    A["Adapter<br/>check each record"] -- valid --> T["Timeline events"]
    A -- invalid --> Q["Quarantine"]
```

1. Read the order system: create orders, lines, customers and one `order_created` event per order. A supplier line gets purchase order `PO-<orderId>-<lineNo>`.
2. Read warehouse, purchasing and carrier: each record becomes one timeline event on its line or shipment. `shipment_booked` also creates the shipment `SHP-<orderId>` with its planned departure; the dispatch cut-off is the promised date at 07:00.
3. Check every record. If a check fails, the record goes to quarantine and loading continues.

| Reason | Condition |
|---|---|
| `unknown_order` | The record points to an order that does not exist |
| `unknown_line` | The record points to a line that is not on the order |
| `wrong_line_type` | A warehouse event for a supplier line, or a purchasing event for a stock line |
| `unknown_event` | The event name is not one the system can send |
| `invalid_value` | A time, date, window or type cannot be read |
| `missing_field` | A required field is absent or empty |

Every record, accepted or not, is counted with its `at`, so the data quality KPI only counts records visible at the clock time.

---

## Email reader: processing

Runs each time the clock moves (see [Orders](orders.md#demo-clock)):

```mermaid
flowchart TB
    A["Clock moved to t"] --> B["Emails received by t<br/>and not yet read"]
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
| Timeout | 20 seconds, one retry |

**Output schema**

| Field | Type | Meaning |
|---|---|---|
| `purchaseOrderId` | string or null | PO number in the email |
| `deliveryDate` | date or null | Confirmed delivery date |
| `quantity` | number or null | Confirmed quantity |
| `dateIsExplicit` | boolean | False for "early next week" and similar |
| `evidence` | string or null | The exact sentence the date was read from |

**Modes**, set by the environment variable `EMAIL_READER_MODE`:

| Mode | Behaviour | Used for |
|---|---|---|
| `live` | Calls Gemini through the OpenAI SDK; `GEMINI_API_KEY`, `LLM_MODEL` and `LLM_BASE_URL` configure it | Demo |
| `recorded` (default) | Returns the stored answer from `migrations/seed/recorded-extractions.json` | Tests, and the demo if the LLM is down |

**Expected extractions**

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

- The two invalid records are quarantined with the expected reasons; everything else loads.
- Order 1001 has events from all four systems.
- In `recorded` mode: email-001 reaches `ready_to_approve`; email-002 reaches `needs_manual_entry` with `date_present`, `date_explicit` and `date_plausible` failed.
- LLM down gives `needs_manual_entry`, and the rest of the app keeps working.
- No customer name, phone or address is sent to the LLM.
