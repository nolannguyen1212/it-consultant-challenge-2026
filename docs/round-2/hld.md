# Round 2: High-Level Design

High-level design of the Round 2 MVP: what the system is made of, how the parts work together, and why. Scope and scenarios come from `plan.md`; the solution comes from `../solution.md`. Detailed design of each module is in [the low-level design](lld/index.md).

The MVP runs locally for a demo. It is kept as simple as the problem allows: **one Python backend with four modules, one React frontend, one database file**. All data and text are in English.

## Index

- [Purpose](#purpose)
- [Goals and non-goals](#goals-and-non-goals)
- [System context](#system-context)
- [Architecture](#architecture)
- [Modules](#modules)
- [How a request is answered](#how-a-request-is-answered)
- [Key flows](#key-flows)
- [Data](#data)
- [AI design](#ai-design)
- [Technology](#technology)
- [Design decisions](#design-decisions)
- [Risks](#risks)
- [Assumptions](#assumptions)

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
- Run the whole demo week reproducibly on simulated data, with one command.

**Non-goals**

- Writing back into the existing systems.
- Replacing any existing system.
- Denmark and Norway, live driver tracking, AI delay prediction.
- Real SMS sending, user accounts, scaling, separate services.

---

## System context

Who and what the system talks to.

```mermaid
flowchart TB
    COORD(["Store delivery coordinator"])
    STAFF(["Customer-facing staff"])
    MGMT(["Management"])

    SYS["<b>Fulfilment control layer</b><br/>joins, checks, acts"]

    SRC[("Source systems<br/>order, warehouse,<br/>purchasing, carrier")]
    MAIL[("Supplier mailbox")]
    LLM["LLM provider"]
    SMS["SMS gateway"]
    CUST(["Customer"])

    COORD -- "handles tasks,<br/>reviews supplier mails" --> SYS
    STAFF -- "looks up orders" --> SYS
    MGMT -- "views KPIs" --> SYS

    SRC -- "order data, read only" --> SYS
    MAIL -- "supplier emails" --> SYS
    SYS -- "email text" --> LLM
    SYS -- "delay updates" --> SMS
    SMS --> CUST

    classDef person fill:#e8f0fe,stroke:#1a56db,color:#111
    classDef system fill:#1a56db,stroke:#1a56db,color:#fff
    classDef external fill:#f3f4f6,stroke:#6b7280,color:#111
    class COORD,STAFF,MGMT,CUST person
    class SYS system
    class SRC,MAIL,LLM,SMS external
```

In the MVP, the source systems and the mailbox are **seed files**, and the SMS gateway is an **outbox table** shown on screen. The LLM provider is real.

---

## Architecture

One backend and one frontend. The modules follow the three steps of the solution; only the adapter inside Ingest is country specific.

```mermaid
flowchart LR
    subgraph SOURCES["Seed files (simulated systems)"]
        direction TB
        S1[order-system.json]
        S2[warehouse.json]
        S3[purchasing.json]
        S4[carrier.json]
        S5[supplier emails]
    end

    subgraph APP["Backend (Python)"]
        direction LR
        ING["<b>1. Ingest</b><br/>adapter<br/>email reader (AI)"]
        ORD["<b>2. Orders</b><br/>timeline, status,<br/>demo clock"]
        RSK["<b>3. Risk</b><br/>5 rules"]
        ACT["<b>4. Actions</b><br/>tasks, plans,<br/>customer outbox"]
        API["<b>API</b><br/>JSON routes, KPIs"]
        DB[("SQLite")]
    end

    WEB["<b>Web app</b><br/>React + TypeScript"]

    LLM["LLM provider"]

    S1 & S2 & S3 & S4 --> ING
    S5 --> ING
    ING <--> LLM
    ING --> ORD
    ORD --> RSK
    RSK --> ACT
    ORD & RSK & ACT --> API
    API <--> WEB
    ING & ORD & ACT --- DB

    classDef src fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef join fill:#e0f2fe,stroke:#0284c7,color:#111
    classDef check fill:#fef3c7,stroke:#d97706,color:#111
    classDef act fill:#dcfce7,stroke:#16a34a,color:#111
    classDef view fill:#ede9fe,stroke:#7c3aed,color:#111
    class S1,S2,S3,S4,S5,LLM src
    class ING,ORD join
    class RSK check
    class ACT act
    class API,WEB view
```

Backend modules are Python files that call each other as plain functions. There are no events, queues or network calls between them; the only network call inside the system is the web app calling the API.

---

## Modules

| Module | Step | Responsibility | Writes |
|---|---|---|---|
| 1. Ingest | Join | Adapter: reads the four system files, checks every record, joins them into one list of timeline events, sets aside records it cannot use. Email reader: sends supplier emails to the LLM, runs checks, keeps the review queue | Shared order database: orders, lines, shipments, events, quarantine, emails; extractions, reviews |
| 2. Orders | Join | One timeline per order; derives line, shipment and order status for any time; holds the demo clock | Clock time |
| 3. Risk | Check | Five rules as pure functions. The only place that decides an order is at risk | Nothing |
| 4. Actions | Act | Tasks derived from flags; plans chosen by the coordinator; customer message built from a template when a plan is confirmed | Plans, messages |
| API and web app | Screens | JSON routes; task list, task detail, order lookup, email review, outbox, KPIs, clock bar | Nothing; calls the modules |

**Risk rules** (from Round 1)

| Rule | Raised when |
|---|---|
| Supplier late | The supplier's confirmed date is on or after the promised date |
| Stock not reserved | A stock line is not reserved one day before departure |
| Picking not started | Picking has not started a set number of hours before departure |
| Not dispatched | The shipment has not left by the cut-off time |
| Delivery failed | The carrier reports a failed delivery |

---

## How a request is answered

The core idea: **every fact records when it became known** (`at`). `make seed` runs the adapter once and writes the shared order database. Any screen is then answered by reading the facts known at the clock time and computing from them.

```mermaid
flowchart LR
    A["Screen asks<br/>at clock time t"] --> B["Orders: facts with<br/>at <= t"]
    B --> C["Risk: run rules<br/>on those facts"]
    C --> D["Actions: tasks from flags<br/>+ stored plans"]
    D --> E["Screen"]
```

- Moving the clock only changes `t`. Nothing has to be replayed or synchronised.
- Flags and tasks are computed, not stored, so they can never drift from the data.
- The only stored user actions are email reviews, plans and messages. Reset deletes them and sets the clock to Monday morning.
- The one step that runs when the clock moves: supplier emails that arrived are sent to the LLM once, and the result is stored.

---

## Key flows

### Flow 1: a problem is caught and handled

Order 1001, the Round 1 worked example: promised Wednesday, the supplier confirms one item for Thursday.

```mermaid
sequenceDiagram
    autonumber
    actor P as Presenter
    participant APP as Application
    actor C as Coordinator
    actor CU as Customer

    P->>APP: Move clock to Monday 08:00
    APP->>APP: Supplier confirmation (Mon 07:45) is now known
    APP->>APP: Rule Supplier late fires on line 3
    APP->>C: Task with reason and suggested split
    C->>APP: Confirm plan: lines 1-2 Wednesday, line 3 Thursday
    APP->>CU: SMS with the new plan (outbox)
```

Two days to act instead of none.

### Flow 2: a supplier email with human review

```mermaid
flowchart LR
    A["Supplier email<br/>becomes visible"] --> B["AI extracts<br/>PO, date, quantity"]
    B --> C{"Checks pass?<br/>PO known, sender matches,<br/>date explicit, quantity matches"}
    C -- yes --> D["Prefilled:<br/>person approves"]
    C -- no --> E["Person enters<br/>or corrects fields"]
    D --> F["Confirmation added<br/>to order timeline"]
    E --> F
    F --> G["Rules see it<br/>on the next read"]

    classDef ai fill:#ede9fe,stroke:#7c3aed,color:#111
    classDef human fill:#dcfce7,stroke:#16a34a,color:#111
    classDef rule fill:#fef3c7,stroke:#d97706,color:#111
    class B ai
    class D,E human
    class G rule
```

Nothing the AI reads reaches the rules until a person has approved it. If the AI is unavailable, every email goes to manual entry, as staff work today.

---

## Data

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_LINE : contains
    ORDER ||--|| SHIPMENT : "delivered by"
    ORDER ||--o{ TIMELINE_EVENT : has
    ORDER ||--o{ PLAN : "handled by"
    PLAN ||--o| MESSAGE : triggers
    EMAIL ||--o| EXTRACTION : "read into"
    EMAIL ||--o| REVIEW : "approved in"
```

| Entity | Meaning |
|---|---|
| Order, order line | What was promised to whom; each line comes from a store, the central warehouse or a supplier |
| Shipment | The delivery: planned departure and cut-off |
| Timeline event | One fact from one system, with the time `at` it became known |
| Plan | The coordinator's decision for an order's task |
| Message | The customer update created from a plan |
| Email, extraction, review | A supplier email, what AI read from it, and the person's decision |
| Quarantine | Source records the adapter could not map |

Flags and tasks are not tables; they are computed (see [How a request is answered](#how-a-request-is-answered)).

**Principles**

- **Source systems stay the truth.** The timeline only holds facts; status is computed from them.
- **Only the adapter reads source files.** Everything after it uses the shared model.

---

## AI design

| Principle | How the design applies it |
|---|---|
| AI assists, rules decide | Only the Risk module raises flags |
| A person validates AI output | Every extraction is approved or corrected before use |
| Visible reasons | Review status comes from explicit checks, not from the model's own confidence |
| No invented facts | Customer messages use only timeline facts and the confirmed plan; no AI text |
| Works without AI | If the AI is down, staff enter dates by hand; a recorded mode returns stored answers |
| Privacy | Only the supplier email text is sent to the model; no customer data |

---

## Technology

| Need | Choice | Reason |
|---|---|---|
| Backend | Python with FastAPI | Quick to write and read; rules and adapter are plain functions |
| Frontend | React with TypeScript (Vite) | Standard, typed, fast to build screens |
| Storage | SQLite through the standard library, one file | No server to install; easy to reset |
| Tests | pytest | The seed scenarios double as expected results |
| LLM | Gemini through the OpenAI SDK (OpenAI-compatible endpoint), structured output from a schema | One standard SDK; model and endpoint are settings |
| Repository | Monorepo: `apps/api`, `apps/web`, `migrations/` with `seed/`, one `Makefile` | One command per task: `make install`, `make seed`, `make dev`, `make check` |

---

## Design decisions

| Decision | Reason |
|---|---|
| One application with four modules, not services | Local demo with small data; the module boundaries still show the Join, Check, Act design and the country adapter |
| Compute flags and tasks on read instead of passing events | Fewer moving parts; any clock position gives the same result; nothing can get out of sync |
| One time `at` on every fact | Rules use only what was known at the time, which makes the demo clock possible |
| Load the seed once with `make seed` | The adapter still checks every record and quarantines bad ones; there is no need to poll files |
| The four systems share one simple record shape | The data flow is easy to follow and to explain; a real country adapter would translate each system's own format into the same shape |
| One module decides risk | Every alert has one source and one clear reason |
| Customer told only after a confirmed plan | The customer gets a decision, not an alarm |
| Supplier late when the date is on or after the promise | The truck leaves on the morning of the promised date, so an item arriving that day is already late. Round 1 said "later than"; this is the stricter version |

In a real rollout, the adapter would read the systems on a schedule and the modules could be split into services. That is not needed to prove the idea.

---

## Risks

| Risk | Response |
|---|---|
| Demo depends on an external AI service | Recorded mode returns stored extractions; manual entry always works |
| AI extraction is unreliable | Checks and human review catch errors |
| Simulated data looks too clean | Each source has its own format, and two records are deliberately invalid to show the adapter setting them aside |

---

## Assumptions

Not stated in either brief.

| Assumption | Reason |
|---|---|
| Settings for departure, cut-off, lead times and windows as in `plan.md` | Illustrative values for the rules |
| One shipment per order | Supplier items are delivered to the store first |
| A fact becomes known at the time it is recorded in the source | A real rollout would measure the delay per source |
