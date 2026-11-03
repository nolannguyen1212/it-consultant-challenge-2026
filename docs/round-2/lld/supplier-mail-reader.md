# Supplier Mail Reader

Reads supplier emails with AI so staff no longer type confirmed dates by hand, checks every result against facts the layer already has, and lets a person approve it before it is used. AI output never reaches the Risk engine without approval.

## Index

- [Interfaces](#interfaces)
- [Data owned](#data-owned)
- [Processing](#processing)
- [AI extraction](#ai-extraction)
- [Checks](#checks)
- [Review](#review)
- [API](#api)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes**

| Event | Action |
|---|---|
| `ClockAdvanced(from, to)` | Fetch mails received in `(from, to]` and process them |
| `ClockReset` | Delete all owned data |

**Produces**: `SupplierConfirmationApproved` when a person approves or corrects an extraction.

**Calls**: Source simulator mailbox; LLM provider; Order timeline `GET /lines?purchaseOrderId=` and `GET /orders/{orderId}`; supplier directory from [market settings](shared.md#market-settings).

---

## Data owned

**mails**

| Field | Type | Key |
|---|---|---|
| `mailId` | string | primary |
| `from`, `subject` | string | |
| `receivedAt` | Timestamp | |
| `body` | string | |

**extractions**

| Field | Type | Key |
|---|---|---|
| `mailId` | string | primary |
| `purchaseOrderId`, `deliveryDate`, `quantity`, `dateIsExplicit`, `evidence` | as in [AI extraction](#ai-extraction) | |
| `aiStatus` | `ok`, `unavailable`, `invalid_output` | |
| `checks` | list of `{ check, passed, detail }` | |
| `orderId`, `lineId` | string or null | Resolved from the purchase order |

**reviews**

| Field | Type | Key |
|---|---|---|
| `mailId` | string | primary |
| `status` | `ready_to_approve`, `needs_manual_entry`, `approved`, `corrected`, `rejected` | index |
| `finalPurchaseOrderId`, `finalDeliveryDate`, `finalQuantity` | | Set on approve or correct |
| `reviewedBy` | string or null | |
| `reviewedAt` | Timestamp or null | Clock time |
| `rejectReason` | string or null | |

---

## Processing

```mermaid
flowchart TB
    A["ClockAdvanced(from, to)"] --> B["Fetch mails<br/>received in (from, to]"]
    B --> C["Store mail"]
    C --> D["AI extraction"]
    D --> E["Checks against<br/>known facts"]
    E --> F{"All checks pass?"}
    F -- yes --> G["ready_to_approve<br/>fields prefilled"]
    F -- no --> H["needs_manual_entry<br/>failed checks shown"]
    G --> I["Person reviews"]
    H --> I
    I -- approve or correct --> J["Emit<br/>SupplierConfirmationApproved"]
    I -- reject --> K["rejected<br/>nothing emitted"]

    classDef ai fill:#ede9fe,stroke:#7c3aed,color:#111
    classDef human fill:#dcfce7,stroke:#16a34a,color:#111
    class D ai
    class I human
```

A mail already stored is not processed again.

---

## AI extraction

**Request**

| Item | Value |
|---|---|
| Input | The mail subject and body only. No customer data |
| Instruction | Extract the purchase order number, the confirmed delivery date, the confirmed quantity and the exact sentence the date comes from. Return null for anything not stated. Set `dateIsExplicit` to false for vague phrases |
| Reference date | The mail's `receivedAt`, so that "fredag 20/11" resolves to a full date |
| Output | Structured output matching the schema below; nothing else |
| Determinism | Lowest randomness setting the provider offers |
| Timeout | 20 seconds, one retry |
| Region | EU |

**Output schema**

| Field | Type | Meaning |
|---|---|---|
| `purchaseOrderId` | string or null | PO number in the mail |
| `deliveryDate` | Date or null | Confirmed delivery date |
| `quantity` | number or null | Confirmed quantity |
| `dateIsExplicit` | boolean | False for "early next week" and similar |
| `evidence` | string or null | The exact sentence the date was read from |

**Modes**

| Mode | Behaviour | Used for |
|---|---|---|
| `live` | Calls the provider | Demo |
| `recorded` | Returns a stored response per mail id | Tests, and the demo if the provider is down |

**Expected extractions for the seed**

| Mail | `purchaseOrderId` | `deliveryDate` | `quantity` | `dateIsExplicit` |
|---|---|---|---|---|
| mail-001 | PO-1008-1 | 2026-11-18 | 1 | true |
| mail-002 | PO-1006-1 | 2026-11-20 | 400 | true |
| mail-003 | PO-1007-1 | null | 4 | false |

---

## Checks

Run in this order; every check runs and is shown, even after one fails.

| Check | Passes when |
|---|---|
| `ai_output_valid` | `aiStatus` is `ok` and the output matches the schema |
| `po_known` | `purchaseOrderId` returns a supplier line from the timeline |
| `sender_matches` | The mail's `from` equals the mail address of the line's supplier in the supplier directory |
| `date_present` | `deliveryDate` is not null |
| `date_explicit` | `dateIsExplicit` is true |
| `date_plausible` | `deliveryDate` is on or after the PO date and at most 60 days after `receivedAt` |
| `quantity_matches` | `quantity` is null or equals the line quantity |
| `evidence_in_mail` | `evidence` appears word for word in the body |

Review status: `ready_to_approve` when every check passes; otherwise `needs_manual_entry`.

The status comes from these checks, not from the model's own confidence, so a person can always see why a mail needs attention.

---

## Review

```mermaid
stateDiagram-v2
    direction LR
    [*] --> ready_to_approve: all checks pass
    [*] --> needs_manual_entry: a check fails
    ready_to_approve --> approved: approve
    ready_to_approve --> corrected: correct
    needs_manual_entry --> corrected: correct
    ready_to_approve --> rejected: reject
    needs_manual_entry --> rejected: reject
```

| Command | Allowed from | Validation | Effect |
|---|---|---|---|
| Approve | `ready_to_approve` | `reviewedBy` present | Final fields = extracted fields; emit event |
| Correct | `ready_to_approve`, `needs_manual_entry` | `reviewedBy` present; PO known; date is a valid date not before the PO date | Final fields = entered fields; emit event |
| Reject | `ready_to_approve`, `needs_manual_entry` | `reviewedBy` and `reason` present | Nothing emitted |

`SupplierConfirmationApproved` payload: `mailId`, `orderId`, `lineId`, `purchaseOrderId`, `confirmedDate` (final date), `quantity` (final quantity), `receivedAt`, `reviewedBy`, `reviewedAt` (Clock now). Event id: `mail-reader-` + hash of `mailId`.

Approve is not offered for `needs_manual_entry`: the person must enter or confirm the fields explicitly.

---

## API

| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/supplier-mails` | | Mails with status, newest first; query `status` |
| GET | `/supplier-mails/{mailId}` | | Mail, extraction, checks, review, resolved order and line |
| POST | `/supplier-mails/{mailId}/approve` | `{ reviewedBy }` | Review |
| POST | `/supplier-mails/{mailId}/correct` | `{ purchaseOrderId, deliveryDate, quantity, reviewedBy }` | Review |
| POST | `/supplier-mails/{mailId}/reject` | `{ reviewedBy, reason }` | Review |
| GET | `/internal/status` | | `{ pendingEvents, processedEvents }` |

Example detail:

```json
{
  "mailId": "mail-002",
  "from": "anna@takform.example",
  "receivedAt": "2026-11-16T09:10:00+01:00",
  "extraction": { "purchaseOrderId": "PO-1006-1", "deliveryDate": "2026-11-20", "quantity": 400, "dateIsExplicit": true,
                  "evidence": "så de 400 takpannorna kommer fram till er butik fredag 20/11 på förmiddagen." },
  "checks": [ { "check": "po_known", "passed": true }, { "check": "sender_matches", "passed": true } ],
  "order": { "orderId": "1006", "lineId": "1006-1", "promisedDate": "2026-11-19" },
  "review": { "status": "ready_to_approve" }
}
```

---

## Errors

| Situation | Behaviour |
|---|---|
| Provider times out twice or is down | `aiStatus = unavailable`; `needs_manual_entry` with empty fields |
| Output does not match the schema | `aiStatus = invalid_output`; `needs_manual_entry` |
| Timeline unavailable during checks | Mail stays unprocessed and is retried on the next advance |
| Command in the wrong status | `409 conflict` |
| Correct with an unknown PO or invalid date | `400 invalid_request` |

---

## Tests

- In `recorded` mode, each seed mail reaches the expected status: mail-001 and mail-002 `ready_to_approve`, mail-003 `needs_manual_entry` with `date_present` and `date_explicit` failed.
- Each check fails on its own with a crafted extraction.
- Approve emits one event with `knownAt` set by the timeline to `reviewedAt`; approve twice is refused.
- Correct on `needs_manual_entry` emits the entered values.
- Reject emits nothing.
- Provider down gives `needs_manual_entry`, and the rest of the system keeps working.
- No customer name, phone or address appears in any request to the provider.
