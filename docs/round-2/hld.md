# Round 2: High-Level Design

High-level design of the Round 2 MVP: what the system is made of, how the parts work together, and why. It is language and framework neutral. Scope and scenarios come from `plan.md`; the solution comes from `../solution.md`. Detailed design of each component is in [the low-level design](lld/index.md).

## Index

- [Purpose](#purpose)
- [Goals and non-goals](#goals-and-non-goals)
- [System context](#system-context)
- [Architecture](#architecture)
- [Components](#components)
- [Key flows](#key-flows)
- [Data](#data)
- [Integration with source systems](#integration-with-source-systems)
- [AI design](#ai-design)
- [Quality attributes](#quality-attributes)
- [Design decisions](#design-decisions)
- [Risks](#risks)
- [Assumptions](#assumptions)
- [Open questions](#open-questions)

---

## Purpose

Late or incomplete deliveries are found too late, usually when the truck arrives, because order, stock, purchasing and transport data sit in separate systems. The MVP is a **fulfilment control layer** on top of those systems that:

1. **Joins** every order into one timeline across systems.
2. **Checks** each line against the date promised to the customer.
3. **Acts** by giving the store a task and the customer an early update.

---

## Goals and non-goals

**Goals**

- Catch problem orders before the delivery day, with a clear reason for every alert.
- Give the store one place to see and handle problem orders.
- Inform the customer once the store has decided on a new plan.
- Show AI reading supplier emails, with a person approving every result.
- Run the whole demo week reproducibly on simulated data.

**Non-goals**

- Writing back into the existing systems.
- Replacing any existing system.
- Denmark and Norway, live driver tracking, AI delay prediction.
- Real SMS sending and user accounts.

---

## System context

Who and what the system talks to.

```mermaid
flowchart TB
    COORD(["Store delivery coordinator"])
    STAFF(["Customer-facing staff"])
    MGMT(["Management"])

    SYS["<b>Fulfilment control layer</b><br/>joins, checks, acts"]

    SRC[("Swedish source systems<br/>order, warehouse,<br/>purchasing, carrier")]
    MAIL[("Supplier mailbox")]
    LLM["LLM provider<br/>EU region"]
    SMS["SMS gateway"]
    CUST(["Customer"])

    COORD -- "handles tasks,<br/>reviews supplier mails" --> SYS
    STAFF -- "looks up orders" --> SYS
    MGMT -- "views KPIs" --> SYS

    SRC -- "order data, read only" --> SYS
    MAIL -- "supplier emails" --> SYS
    SYS -- "mail text" --> LLM
    SYS -- "delay updates" --> SMS
    SMS --> CUST

    classDef person fill:#e8f0fe,stroke:#1a56db,color:#111
    classDef system fill:#1a56db,stroke:#1a56db,color:#fff
    classDef external fill:#f3f4f6,stroke:#6b7280,color:#111
    class COORD,STAFF,MGMT,CUST person
    class SYS system
    class SRC,MAIL,LLM,SMS external
```

In the MVP, the source systems, the mailbox and the SMS gateway are **simulated**. The LLM provider is real.

---

## Architecture

The system follows the three steps of the solution, left to right. Everything after the adapter is shared by all countries; only the adapter is country specific.

```mermaid
flowchart LR
    subgraph SOURCES["Source systems (simulated)"]
        direction TB
        S1[Order system]
        S2[Warehouse]
        S3[Purchasing]
        S4[Carrier]
        S5[Supplier mailbox]
    end

    subgraph JOIN["1. Join"]
        direction TB
        ADP["Country adapter<br/>(Sweden)"]
        MAILX["Supplier mail reader<br/>(AI + human review)"]
        TL["Order timeline"]
    end

    subgraph CHECK["2. Check"]
        RE["Risk engine<br/>(rules)"]
    end

    subgraph ACT["3. Act"]
        direction TB
        TASK["Task service"]
        NOTIFY["Notification service"]
    end

    subgraph VIEW["Screens"]
        direction TB
        WEB["Web app"]
        KPI["KPI view"]
    end

    S1 & S2 & S3 & S4 --> ADP
    S5 --> MAILX
    ADP --> TL
    MAILX --> TL
    TL --> RE
    RE --> TASK
    TASK --> NOTIFY
    TL & RE & TASK --> WEB
    TL & RE & TASK --> KPI

    classDef src fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef join fill:#e0f2fe,stroke:#0284c7,color:#111
    classDef check fill:#fef3c7,stroke:#d97706,color:#111
    classDef act fill:#dcfce7,stroke:#16a34a,color:#111
    classDef view fill:#ede9fe,stroke:#7c3aed,color:#111
    class S1,S2,S3,S4,S5 src
    class ADP,MAILX,TL join
    class RE check
    class TASK,NOTIFY act
    class WEB,KPI view
```

A **simulated clock** (not drawn) sets "now" for every component, so the demo week can be replayed on demand.

**How the parts communicate**

- **Events** carry changes forward along the flow: new facts, raised or cleared flags, confirmed plans. No step calls the next one directly.
- **Requests** serve the screens, which read the current state from each component.

---

## Components

| Component | Step | Responsibility | Owns |
|---|---|---|---|
| Country adapter (Sweden) | Join | Reads each source in its own format and translates it into the shared order model; sets aside records it cannot map | Read positions, rejected records |
| Supplier mail reader | Join | Reads supplier emails with AI, checks the result against known orders, and sends it to a person for approval | Mails, extractions, reviews |
| Order timeline | Join | Keeps one timeline per order across all systems; answers "what is the state of this order now" | Orders, lines, shipments, customers, timeline events |
| Risk engine | Check | Applies the risk rules; the only component that decides an order is at risk | Flags and their history |
| Task service | Act | Turns flags into tasks for the store; records the plan the coordinator chooses | Tasks and plans |
| Notification service | Act | Sends the customer an update built from facts once a plan is confirmed | Messages |
| KPI view | Screens | Measures on-time delivery and how early problems were caught | Nothing; reads only |
| Web app | Screens | Task list, order lookup, mail review, customer outbox, demo controls | Nothing; reads and sends commands |
| Simulated clock | Demo | Holds the current demo time | Current time |
| Source simulator | Demo | Plays the Swedish systems and mailbox from the seed data | Seed data |

**Risk rules** (from Round 1)

| Rule | Raised when |
|---|---|
| Supplier late | The supplier's confirmed date is on or after the promised date |
| Stock not reserved | A stock line is not reserved one day before departure |
| Picking not started | Picking has not started a set number of hours before departure |
| Not dispatched | The shipment has not left by the cut-off time |
| Delivery failed | The carrier reports a failed delivery |

---

## Key flows

### Flow 1: a problem is caught and handled

Order 1001, the Round 1 worked example: promised Wednesday, the supplier confirms one item for Thursday.

```mermaid
sequenceDiagram
    autonumber
    participant SRC as Source systems
    participant JOIN as Adapter + Timeline
    participant RE as Risk engine
    participant TASK as Task service
    actor C as Coordinator
    participant N as Notification
    actor CU as Customer

    SRC->>JOIN: Monday: supplier confirms line 3 for Thursday
    JOIN->>RE: order 1001 changed
    RE->>TASK: flag: supplier late, line 3
    TASK->>C: new task with reason and suggested fix
    C->>TASK: confirm plan: lines 1-2 Wednesday, line 3 Thursday
    TASK->>N: plan confirmed
    N->>CU: SMS in Swedish with the new plan
```

Two days to act instead of none.

### Flow 2: a supplier email with human review

```mermaid
flowchart LR
    A["Supplier email<br/>arrives"] --> B["AI extracts<br/>PO, date, quantity"]
    B --> C{"Checks pass?<br/>PO known, sender matches,<br/>date explicit, quantity matches"}
    C -- yes --> D["Prefilled:<br/>person approves"]
    C -- no --> E["Person enters<br/>or corrects fields"]
    D --> F["Confirmation added<br/>to order timeline"]
    E --> F
    F --> G["Risk engine<br/>checks the order"]

    classDef ai fill:#ede9fe,stroke:#7c3aed,color:#111
    classDef human fill:#dcfce7,stroke:#16a34a,color:#111
    classDef rule fill:#fef3c7,stroke:#d97706,color:#111
    class B ai
    class D,E human
    class G rule
```

Nothing the AI reads reaches the risk engine until a person has approved it. If the AI is unavailable, every email goes to manual entry, as staff work today.

### Flow 3: moving the demo clock

```mermaid
flowchart LR
    A["Presenter moves<br/>clock forward"] --> B["Adapter and mail reader<br/>read what became known"]
    B --> C["Timeline<br/>updates orders"]
    C --> D["Risk engine checks<br/>changes and deadlines"]
    D --> E["Tasks updated,<br/>screens refresh"]
```

---

## Data

The shared order model, used by every component after the adapter.

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_LINE : contains
    ORDER ||--|| SHIPMENT : "delivered by"
    ORDER ||--o{ TIMELINE_EVENT : has
    ORDER_LINE ||--o{ TIMELINE_EVENT : has
    ORDER ||--o{ RISK_FLAG : "flagged by"
    ORDER ||--o| TASK : "handled in"
    TASK ||--o{ RISK_FLAG : groups
    TASK ||--o| CUSTOMER_MESSAGE : triggers
```

| Entity | Meaning |
|---|---|
| Order, order line | What was promised to whom; each line comes from a store, the central warehouse or a supplier |
| Shipment | The delivery: planned departure and cut-off |
| Timeline event | One fact from one system at one time: reserved, picked, supplier confirmed, dispatched, failed |
| Risk flag | One rule result, with reason and suggested fix |
| Task | The store's work item for one order |
| Customer message | The update sent once a plan is confirmed |

**Principles**

- **Source systems stay the truth.** The timeline only adds facts; line status is computed from them, never stored.
- **Each component owns its data.** Others read through its interface or learn through its events.
- **Every fact records when it became known.** Rules only use what was known at the time, which makes the simulated clock possible.

---

## Integration with source systems

| Source | How it is read | Why it matters |
|---|---|---|
| Order system | Full snapshot | Defines the promise |
| Warehouse | Snapshot export; the adapter detects which steps changed | Shows whether stock lines will be ready |
| Purchasing | Snapshot with a list of supplier confirmations | Shows whether supplier items will arrive in time |
| Carrier | Change feed of events | Shows the last step and its outcome |
| Supplier mailbox | New messages | Confirmations that staff type by hand today |

Each source uses its own field names, codes and time format. This is deliberate: it shows why each country needs its own adapter, and that the rest of the system does not change when a new country is added.

---

## AI design

| Principle | How the design applies it |
|---|---|
| AI assists, rules decide | Only the risk engine raises flags |
| A person validates AI output | Every extraction is approved or corrected before use |
| Visible reasons | Review status comes from explicit checks, not from the model's own confidence |
| No invented facts | Customer messages use only timeline facts and the confirmed plan; no AI text |
| Works without AI | If the AI is down, staff enter dates by hand |
| Privacy | Only the supplier email text is sent to the model, in an EU region |

---

## Quality attributes

| Attribute | How it is met |
|---|---|
| Reproducible | Fixed seed data and a simulated clock; the same steps always give the same result |
| Reliable | Duplicate events are ignored; a failing record is set aside, not allowed to stop the rest |
| Data quality visible | Rejected records are counted; this feeds the Round 1 go / no-go criterion on data accuracy |
| Testable | Rules are pure functions; the seed scenarios double as expected test results |
| Extensible | A new country needs a new adapter and settings, not a new core |
| Secure | No secrets in the repository; all demo data is fictional |

---

## Design decisions

| Decision | Reason |
|---|---|
| Components follow Join, Check, Act | Matches the Round 1 solution; each part can be explained and tested on its own |
| Events between steps, requests for screens | Steps react to changes without depending on each other |
| One component decides risk | Every alert has one source and one clear reason |
| Simulated clock and source simulator | The brief gives no systems or data; the worked example spans several days |
| Customer told only after a confirmed plan | The customer gets a decision, not an alarm |
| Supplier late when the date is on or after the promise | The truck leaves on the morning of the promised date, so an item arriving that day is already late. Round 1 said "later than"; this is the stricter version |

---

## Risks

| Risk | Response |
|---|---|
| Too many components for the time available | Components can run as modules of one application while keeping the same boundaries |
| AI extraction is unreliable | Checks and human review catch errors; manual entry is always possible |
| Demo depends on an external AI service | Manual entry path works without it; the review can be shown with a recorded result |
| Simulated data looks too clean | Each source has its own format, and some records are deliberately invalid to show the adapter setting them aside |

---

## Assumptions

Not stated in either brief.

| Assumption | Reason |
|---|---|
| Settings for departure, cut-off, lead times and windows as in `plan.md` | Illustrative values for the rules |
| One shipment per order | Supplier items are delivered to the store first |
| A fact becomes known at the time it is recorded in the source | A real rollout would measure the delay per source |

---

## Open questions

- Language and framework
- How events are carried and where data is stored
- LLM provider and model, within an EU region
- Separate processes or one application with module boundaries
