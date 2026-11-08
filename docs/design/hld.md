# High-Level Design

High-level design of the Lookout MVP: what the system is made of, how the parts work together, and why. The solution it implements is `../solution.md`; the demo scenario is in `lld/scenario.md`. Detailed design is in [the low-level design](lld/index.md).

The MVP runs locally for a demo and is kept as simple as the problem allows:

- **API** (`apps/api`): the product. A Python backend with four modules and one database file. It holds no demo logic and no demo state.
- **Simulator** (`apps/simulator`): a separate server that plays the source systems of Sweden, Denmark and Norway and pushes their data into the API, step by step. It exists only for the demo.
- **Web app** (`apps/web`): React screens for store staff and management.

All data and text are in English.

## Index

- [Purpose](#purpose)
- [Goals and non-goals](#goals-and-non-goals)
- [System context](#system-context)
- [Architecture](#architecture)
- [Modules](#modules)
- [Markets](#markets)
- [Time](#time)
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
- Show that the same layer serves Sweden, Denmark and Norway, with country differences as settings.
- Run the demo week reproducibly on simulated data, with one command.

**Non-goals**

- Writing back into the existing systems.
- Replacing any existing system.
- Live driver tracking, AI delay prediction.
- Real SMS sending, user accounts, scaling.
- Moving back in time during the demo.

---

## System context

Who and what the system talks to.

![System context: users, source systems, supplier mailbox, LLM provider and SMS gateway around the fulfilment control layer](../diagrams/system-context.svg)

In the MVP, the source systems and the mailbox are played by the **simulator**, and the SMS gateway is an **outbox table** shown on screen. The LLM provider is real.

---

## Architecture

![Containers: the simulator feeds the API modules ingest, orders, risk and actions, which the web app reads through the routes](../diagrams/containers.svg)

- The simulator sits **outside** the system boundary. It talks to the API exactly as a real country connector would: over HTTP, one endpoint per source system. Replacing it with real connectors does not change the API.
- Inside the API, modules are Python packages that call each other as plain functions. There are no events or queues between them.

---

## Modules

| Module | Step | Responsibility | Writes |
|---|---|---|---|
| 1. Ingest | Join | Receives records per country and source system, checks each one, stores the valid ones, sets aside the rest. Reads supplier emails with AI and keeps the review queue | Orders, lines, shipments, events, quarantine, emails, extractions, reviews, data freshness |
| 2. Orders | Join | One timeline per order; derives line, shipment and order status at a given time | Nothing |
| 3. Risk | Check | Five rules as pure functions, using the settings of the order's country. The only place that decides an order is at risk | Nothing |
| 4. Actions | Act | Tasks derived from flags; plans chosen by the coordinator; customer message built from a template | Plans, messages |
| Routes | Screens | JSON API for the web app; KPIs | Nothing |

**Risk rules** (from the solution)

| Rule | Raised when |
|---|---|
| Supplier late | The supplier's confirmed date is on or after the promised date |
| Stock not reserved | A stock line is not reserved a set number of hours before departure |
| Picking not started | Picking has not started a set number of hours before departure |
| Not dispatched | The shipment has not left by the cut-off time |
| Delivery failed | The carrier reports a failed delivery |

---

## Markets

One strategic solution, not one identical implementation: the order model, rules and screens are the same everywhere; each country has its own adapter configuration and settings.

| Market | Priority | What the demo shows | Data |
|---|---|---|---|
| Sweden | Delivery and fulfilment | The full pilot: all five rules, supplier emails, customer updates | 4 stores, 7 scenario orders, 10 normal orders |
| Denmark | Manual processes | Order lookup answers "where is my order?" from one timeline; one failed delivery handled from the task list | 2 stores, 2 scenario orders, 6 normal orders |
| Norway | Store operations | A stock problem handled the same way as in Sweden, from the same task list, under Norway's own setting: stock is reserved 36 hours before departure, not 24 | 2 stores, 1 scenario order, 6 normal orders |

Settings per market (dispatch cut-off, lead times, delivery windows) are listed in the [low-level design](lld/index.md#market-settings).

---

## Time

Rules need to know "now": a deadline can pass without any new data arriving. The API never keeps a demo clock. Instead it reads "now" from a clock it is configured with:

| Clock | "Now" is | Used for |
|---|---|---|
| System | The server's time | A real rollout |
| Source | The latest time the sources have reported they are synced to (data freshness) | The demo |

With the source clock, the simulator pushes every record up to a time *t*, then reports "synced to *t*". The API evaluates everything at *t*. The demo clock lives in the simulator and only moves forward, either by presets or by itself in **live mode**, which sends the prepared week bit by bit at a chosen speed. Starting over means `make reset`, which empties the database and replays from the beginning.

---

## How a request is answered

Every fact records when it became known (`at`). A screen is answered by reading the facts known at "now" and computing from them.

![Read path: a screen asks, orders filter facts by now, risk runs the rules, actions add tasks and plans](../diagrams/read-path.svg)

- Flags and tasks are computed, not stored, so they can never drift from the data.
- Stored user actions are email reviews, plans and messages; they are stamped with "now".
- When a supplier email is received, the AI reads it once and the result is stored.

---

## Key flows

### Flow 1: a problem is caught and handled

Order 1001, the worked example in the solution: promised Wednesday, the supplier confirms one item for Wednesday itself, so it reaches the store after the truck has left and can go on Thursday.

![Order 1001: the supplier confirms too late, the rule fires, the coordinator confirms a split and the customer gets an SMS](../diagrams/order-1001-sequence.svg)

Two days to act instead of none.

### Flow 2: a supplier email with human review

![Supplier email review: AI extracts, checks decide whether a person approves or enters the fields, then the confirmation joins the timeline](../diagrams/email-review-flow.svg)

Nothing the AI reads reaches the rules until a person has approved it. If the AI is unavailable, every email goes to manual entry, as staff work today.

### Flow 3: the simulator moves forward

![Sync: the simulator posts each system's records up to t, then posts synced to t](../diagrams/sync-sequence.svg)

---

## Data

![Data model: customer, order, order line, shipment, timeline event, plan, message, email, extraction and review](../diagrams/data-model.svg)

| Entity | Meaning |
|---|---|
| Order, order line | What was promised to whom, in which country; each line comes from a store, the central warehouse or a supplier |
| Shipment | The delivery: planned departure and cut-off |
| Timeline event | One fact from one system, with the time `at` it became known |
| Plan | The coordinator's decision for an order's task |
| Message | The customer update created from a plan |
| Email, extraction, review | A supplier email, what AI read from it, and the person's decision |
| Quarantine | Source records the adapter could not accept |
| Data freshness | The latest time the sources reported they are synced to |

**Principles**

- **Source systems stay the truth.** The timeline only holds facts; status is computed from them.
- **Only the ingest module reads source records.** Everything after it uses the shared model.
- **Ingest is idempotent.** The same record sent twice is stored once.

---

## AI design

| Principle | How the design applies it |
|---|---|
| AI assists, rules decide | Only the Risk module raises flags |
| A person validates AI output | Every extraction is approved or corrected before use |
| Visible reasons | Review status comes from explicit checks, not from the model's own confidence |
| No invented facts | Customer messages use only timeline facts and the confirmed plan; no AI text |
| Works without AI | Without a key or when the model does not answer, the email goes to manual entry, as staff work today |
| Privacy | Only the supplier email text is sent to the model; no customer data |

---

## Technology

| Need | Choice | Reason |
|---|---|---|
| API | Python with FastAPI, typed schemas | Quick to write and read; rules and adapter are plain functions |
| Simulator | Python with FastAPI and an HTTP client | Same language as the API; small control API for the demo bar |
| Web app | React with TypeScript (Vite) | Standard, typed, fast to build screens |
| Storage | SQLite, one file, SQL migrations | No server to install; easy to reset |
| Tests | pytest | The seed scenarios double as expected results |
| LLM | Claude (Anthropic) through the OpenAI SDK (Anthropic's OpenAI-compatible endpoint), structured output from a schema | One standard SDK; model and endpoint are settings |
| Repository | Monorepo: `apps/api`, `apps/simulator`, `apps/web`, `migrations/` (schema only), one `Makefile` | One command per task: `make up`, `make reset`, `make check`, `make video` |
| Runtime | Docker Compose: one image per app, plus a recorder image (Playwright and ffmpeg) for the demo video | Nothing to install on the machine but Docker; lint, type check and tests also run in Docker |

---

## Design decisions

| Decision | Reason |
|---|---|
| The simulator is a separate server that pushes data over HTTP | The API stays the product: no demo code or state. It also shows how real connectors would feed the layer |
| "Now" comes from a configured clock; the demo uses data freshness | Rules need time to pass without new data; the API stays free of a demo clock |
| Time only moves forward | Matches how real data arrives; starting over is a reset and replay |
| Denmark and Norway are connected with small data sets | The solution has to scale across markets; the demo shows country differences as settings, while the pilot depth stays in Sweden |
| One ingest contract for every country | Keeps the data flow easy to follow; a real country adapter would translate each system's own format into this contract |
| One application with four modules, not services | Small data; the module boundaries still show Join, Check, Act |
| Compute flags and tasks on read | Fewer moving parts; nothing can get out of sync |
| One module decides risk | Every alert has one source and one clear reason |
| Customer told only after a confirmed plan | The customer gets a decision, not an alarm |
| Supplier late when the date is on or after the promise | The truck leaves on the morning of the promised date, so an item arriving that day is already late. The solution said "later than"; this is the stricter version. For the same reason the suggested fix plans the line for the first weekday after the supplier date, not the supplier date itself |

---

## Risks

| Risk | Response |
|---|---|
| Demo depends on an external AI service | Manual entry always works; API tests use a fake extractor |
| AI extraction is unreliable | Checks and human review catch errors |
| Simulated data looks too clean | Two records are deliberately invalid to show the adapter setting them aside |
| Three processes to run | `make up` starts all of them in Docker; `make reset` starts the demo over |

---

## Assumptions

Not stated in either brief.

| Assumption | Reason |
|---|---|
| Settings per market as in the low-level design | Illustrative values for the rules |
| One shipment per order | Supplier items are delivered to the store first |
| A fact becomes known at the time it is recorded in the source | A real rollout would measure the delay per source |
| Denmark and Norway use the same ingest contract as Sweden | Their real formats are unknown; the brief does not describe them |
