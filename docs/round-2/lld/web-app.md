# Web App and API Gateway

The screens for store staff, management and the presenter, and the single entry point that routes to the components. The gateway adds no business logic; it routes, combines reads for one screen, and waits for settling after commands.

## Index

- [Gateway](#gateway)
- [Screens](#screens)
- [Navigation](#navigation)
- [Behaviour](#behaviour)
- [Errors](#errors)
- [Tests](#tests)

---

## Gateway

**Routes**

| Prefix | Component |
|---|---|
| `/api/clock` | Clock |
| `/api/orders`, `/api/customers` | Order timeline |
| `/api/flags`, `/api/rules` | Risk engine |
| `/api/tasks` | Task service |
| `/api/messages`, `/api/outbox` | Notification service |
| `/api/supplier-mails` | Supplier mail reader |
| `/api/kpis` | KPI view |
| `/api/adapter` | Country adapter |

**Combined reads**

| Path | Combines | Used by |
|---|---|---|
| `GET /api/screens/task-list?storeId=` | Tasks of the store, with order summary and active flag count | Task list |
| `GET /api/screens/task/{taskId}` | Task, order view, flags of the order, messages of the order | Task detail |
| `GET /api/screens/order/{orderId}` | Order view, flags, task, messages | Order lookup |

The gateway adds `atRisk: true` to an order when it has an active flag. This keeps the timeline independent of the risk engine.

**Commands**: every `POST` is forwarded, then the gateway waits for [settling](shared.md#settling) before replying. The reply carries the component's result and the Clock time.

---

## Screens

### Task list

User: delivery coordinator.

| Element | Content |
|---|---|
| Store selector | SE-101 to SE-104 |
| Filter | Open (default), plan confirmed, resolved |
| Row | Order id, customer, promised date and window, rule, reason, time detected, status, owner |
| Sort | Status open first, then earliest promised date |
| Action | Open task |

### Task detail

User: delivery coordinator.

| Element | Content |
|---|---|
| Header | Order, customer, promised date, window, task status |
| Flags | Rule, reason, suggested fix, detected and cleared times |
| Timeline | Order events in time order, grouped by line, with source system shown |
| Plan form | Plan types offered for the active flags; prefilled split for SUPPLIER_LATE; fields per [plans](task-service.md#plans) |
| Actions | Assign to me, confirm plan, resolve |
| After confirm | Source-system checklist; customer message as sent |

### Order lookup

User: customer-facing staff.

| Element | Content |
|---|---|
| Search | Order id or customer name |
| Result | Order status, at-risk badge, one row per line with status and source |
| Timeline | Every event across all systems, with source system and time known |
| Customer updates | Messages sent |

### Supplier mail review

User: delivery coordinator.

| Element | Content |
|---|---|
| List | Mail, supplier, received time, status |
| Detail | Mail text with the evidence sentence highlighted; extracted fields; each check with pass or fail |
| `ready_to_approve` | Fields prefilled read-only; actions approve, edit (switches to correct), reject |
| `needs_manual_entry` | Fields editable, failed checks shown; actions save and approve, reject |
| Reviewer | Name field, remembered in the browser for the session |

### Customer outbox

User: presenter. List of messages with time, order, phone, text, status.

### KPI view

User: management. KPIs per [definitions](kpi-view.md#definitions), store filter, go / no-go panel.

### Demo controls

User: presenter. Always visible as a bar at the top.

| Element | Content |
|---|---|
| Clock | Current demo time, weekday shown |
| Presets | Buttons from [Clock presets](clock.md#state) |
| Step | +1 hour |
| Reset | With a confirmation inside the page, not a browser dialog |
| Busy | Buttons disabled while settling |
| Data quality | Count of quarantined records, linking to the adapter quarantine list |

---

## Navigation

```mermaid
flowchart LR
    BAR["Demo controls<br/>(always visible)"]
    TL["Task list"] --> TD["Task detail"]
    TD --> OL["Order lookup"]
    SR["Supplier mail review"] --> OL
    OL --> TD
    KPI["KPI view"]
    OB["Customer outbox"]

    classDef presenter fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef staff fill:#dcfce7,stroke:#16a34a,color:#111
    classDef mgmt fill:#ede9fe,stroke:#7c3aed,color:#111
    class BAR,OB presenter
    class TL,TD,OL,SR staff
    class KPI mgmt
```

Top menu: Tasks, Orders, Supplier mails, KPIs, Outbox.

---

## Behaviour

- After every command or clock change, the current screen reloads from the gateway. There is no background polling, so what is shown always matches the settled state.
- Times are shown in the market's local time with weekday (`Mon 16 Nov 07:45`).
- Text is in English for the demo audience; customer messages are shown in Swedish with the English meaning beside them.
- Rule ids are shown with a readable name and a consistent colour per rule.
- Status is never shown by colour alone; every badge has a word.
- Layout works at laptop width for the demo recording; no mobile layout in the MVP.

---

## Errors

| Situation | Shown |
|---|---|
| `invalid_request` | The failed check next to the field |
| `conflict` | A message that the item changed, then the screen reloads |
| `unavailable` | A banner with the component name; the last loaded data stays visible and marked as stale |
| `not_found` | "Not found" with a link back to the list |

---

## Tests

- Each combined read returns the expected shape for Order 1001 at Monday 08:00.
- `atRisk` is true exactly for orders with an active flag.
- A command reply arrives only after settling; the reloaded screen shows its effect.
- Demo walk-through: reset, Monday 08:00, open TASK-1001-1, confirm split, see checklist and message; review mail-002, see TASK-1006-1 appear; review mail-003 by manual entry.
- Every screen renders with an empty data set without errors.
