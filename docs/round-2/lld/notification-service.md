# Notification Service

Informs the customer once the store has confirmed a new plan. Messages are built from fixed templates filled with order facts and plan fields only: no free text and no AI.

## Index

- [Interfaces](#interfaces)
- [Data owned](#data-owned)
- [Processing](#processing)
- [Templates](#templates)
- [Formatting](#formatting)
- [API](#api)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes**

| Event | Action |
|---|---|
| `PlanConfirmed` | Build and send one message, unless the plan is `keep_promise` |
| `ClockReset` | Delete all owned data |

**Produces**: nothing.

**Calls**: Order timeline `GET /orders/{orderId}`; store directory from [market settings](shared.md#market-settings); simulated SMS gateway (in-process outbox).

---

## Data owned

**messages**

| Field | Type | Key |
|---|---|---|
| `messageId` | string | primary, `MSG-<planId>` |
| `orderId`, `customerId` | string | index on `orderId` |
| `planId` | string | unique |
| `channel` | `sms` | |
| `to` | string | Customer phone |
| `language` | string | |
| `body` | string | |
| `template` | string | Template id used |
| `status` | `queued`, `sent`, `failed` | |
| `createdAt`, `sentAt` | Timestamp | Clock time |

---

## Processing

```mermaid
flowchart LR
    A[PlanConfirmed] --> B{"keep_promise?"}
    B -- yes --> Z["No message"]
    B -- no --> C["Read order view<br/>and customer"]
    C --> D["Pick template by<br/>plan type and language"]
    D --> E["Fill placeholders"]
    E --> F{"Every placeholder<br/>filled?"}
    F -- no --> X["failed, logged"]
    F -- yes --> G["queued"]
    G --> H["Gateway: sent"]
```

- One message per plan: a second `PlanConfirmed` with the same `planId` is ignored.
- Language: the customer's `language` if a template exists for it; otherwise the market language.
- The simulated gateway accepts every message and sets `sent` at once.

---

## Templates

Swedish (`sv`), with English meaning.

| Id | Plan | Template |
|---|---|---|
| `split.sv` | `split_delivery` | Hej! Din order {orderId} från {storeName} levereras i två delar: {deliverNowItems} {promisedDate} kl {window}, och {deferredItems} {newDate} kl {newWindow}. Frågor? Ring {storePhone}. |
| `reschedule.sv` | `reschedule` | Hej! Din order {orderId} från {storeName} levereras {newDate} kl {newWindow} i stället för {promisedDate}. Frågor? Ring {storePhone}. |
| `rebook.sv` | `rebook` | Hej! Vi kunde inte leverera din order {orderId}. Ny leverans: {newDate} kl {newWindow}. Frågor? Ring {storePhone}. |

| Id | English meaning |
|---|---|
| `split.sv` | Your order arrives in two parts: {items} on {date}, and {items} on {date}. Questions? Call {storePhone}. |
| `reschedule.sv` | Your order arrives on {newDate} instead of {promisedDate}. |
| `rebook.sv` | We could not deliver your order. New delivery: {newDate} {newWindow}. |

English templates (`split.en`, `reschedule.en`, `rebook.en`) follow the same structure for customers with language `en`.

**Example**: Order 1001 after the split plan:

> Hej! Din order 1001 från Butik Uppsala levereras i två delar: Cement 25 kg, Armeringsjärn 12 mm 6 m onsdag 18/11 kl 08–12, och Betongblandare 140 L torsdag 19/11 kl 08–12. Frågor? Ring 070-174 06 90.

---

## Formatting

| Value | Swedish | English |
|---|---|---|
| Date | Weekday and day/month, `onsdag 18/11` | `Wednesday 18 Nov` |
| Window | `08–12` | `08:00–12:00` |
| Items | Line descriptions joined with ", "; more than three lines become "{n} artiklar" | "{n} items" |

Message length is at most 480 characters. If the filled template is longer, the item lists are shortened to the count form.

---

## API

| Method | Path | Result |
|---|---|---|
| GET | `/messages` | Query `orderId`; messages of one order |
| GET | `/outbox` | All messages, newest first |
| GET | `/internal/status` | `{ pendingEvents, processedEvents }` |

---

## Errors

| Situation | Behaviour |
|---|---|
| Timeline unavailable | Event not acknowledged; delivered again |
| Customer has no phone | Message stored as `failed` with reason; visible in the outbox |
| Placeholder cannot be filled | Message stored as `failed`; nothing sent |

---

## Tests

- Each plan type and language produces the expected text, with no `{` left in the body.
- `keep_promise` produces no message.
- The same `PlanConfirmed` twice produces one message.
- More than three lines switches to the count form; long messages stay within 480 characters.
- Order 1001 split plan produces exactly the example above.
- Every value in a message can be traced to the order view, the plan or the store directory.
