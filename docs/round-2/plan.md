# Round 2: Plan

Build plan for the Round 2 MVP. Requirements come from `brief.md`; the solution comes from `../solution.md`. Choices made by the team for this round are listed under [Decisions](#decisions) and [Assumptions](#assumptions).

## Index

- [Goal](#goal)
- [Scope](#scope)
- [Deliverables](#deliverables)
- [Data model](#data-model)
- [Seed data](#seed-data)
- [Demo video](#demo-video)
- [Work order](#work-order)
- [Decisions](#decisions)
- [Assumptions](#assumptions)

---

## Goal

Show, in a running app, the claim made in Round 1: **problem orders are caught early**.

The MVP must run the three steps of the solution on data that comes from several separate systems:

- **Join:** one timeline per order from four source systems.
- **Check:** rules flag the order lines that will miss the promised date.
- **Act:** the store gets a task with a suggested fix; the customer gets an update once the store confirms the new plan.

How each assessment criterion is met:

| Criterion | How the MVP meets it |
|---|---|
| Engineering quality | Rules, adapter and seed have automated tests; the demo is reproducible from a fixed seed |
| Reasonable architecture | Country adapter and shared core, as in the Round 1 diagram |
| Appropriate AI usage | AI reads supplier emails; every extraction is approved by a person before it is used |
| Clear technical reasoning | Every technical choice traces back to a Round 1 problem or decision |

---

## Scope

**In:** Sweden only, 4 pilot stores in the demo data, read-only towards source systems.

| Feature | Round 1 status | Round 2 |
|---|---|---|
| Adapter for order, warehouse, purchasing and carrier data | MVP | In |
| One timeline per order | MVP | In |
| Five risk rules | MVP | In |
| Store task list and order lookup | MVP | In |
| Customer delay update (SMS) | Stretch | In, as a simulated outbox |
| AI reading of supplier emails | Stretch | **In, with human review** (change from Round 1, see [Decisions](#decisions)) |
| KPI view | Output in Round 1 | In, minimal |
| Simulated clock (move through the demo week) | Not in Round 1 | In, demo tool only |

**Out:** write-back into source systems, Denmark and Norway, live driver tracking, AI delay prediction, real SMS sending, user accounts.

---

## Deliverables

| Deliverable | Content | Limit |
|---|---|---|
| `MVP.mp4` | Demo following [Demo video](#demo-video) | Per brief |
| `User Journey.pdf` | Delivery coordinator journey for Order 1001, with a customer lane | Per brief |
| `System Context Diagram.pdf` | Inside: adapter, order model, risk check, task list, order lookup, outbox, email extraction. Outside: the four source systems, supplier mailbox, SMS gateway, LLM provider, users. Simulated systems are labelled | Per brief |
| `AI Journal.pdf` | Exported from `ai-journal.md`, filled in during the build | Per template |

---

## Data model

Every source maps into it; nothing above the adapter reads source files.

| Type | Purpose |
|---|---|
| `Order`, `OrderLine` | What was promised to whom; each line has one fulfilment source (store, warehouse or supplier) |
| `Shipment` | Planned departure and dispatch cut-off for a delivery |
| `Customer` | Name, type and phone |
| `TimelineEvent` | One fact from one source system at one time (reserved, picked, supplier confirmed, dispatched, failed, ...) |
| `RiskFlag` | Output of one rule for one order or line, with reason and suggested fix |
| `Task` | Work item for the store, grouping the flags of one order |
| `CustomerMessage` | Update sent to the customer, built only from timeline facts |
| `SupplierEmailExtraction` | What AI read from a supplier email, the checks it passed, and the review result |

**Line status is derived, not stored:** the status of a line at time *t* is computed from the timeline events up to *t*. This keeps the source systems the single truth and makes the simulated clock possible.

---

## Seed data

Generated with a fixed seed, so every run produces the same data. The data is entirely fictional: names, companies and addresses are invented, and phone numbers use the range Sweden reserves for fiction (070-174 06 05 to 070-174 06 99).

Everything is in English. Each source system is one file, and all four use the same simple shape: one order record, then events that point to it. Details are in `lld/seed-data.md`.

| Source | File | Content |
|---|---|---|
| Order system | `order-system.json` | Orders with customer and lines |
| Warehouse | `warehouse.json` | Reserved, pick started, picked, packed |
| Purchasing | `purchasing.json` | PO placed, supplier confirmed, goods received |
| Carrier | `carrier.json` | Booked, dispatched, delivered, failed |
| Supplier mailbox | `supplier-emails/*.txt` | Free text emails |

The data covers one demo week, Monday to Friday. Every record carries the time it became known; the simulated clock shows only what was known at the chosen time.

**Scenarios** (each listed with its expected rule result):

| Order | Rule | What happens |
|---|---|---|
| 1001 | Supplier late | Promised Wednesday; the supplier confirms the concrete mixer for Thursday (the Round 1 worked example) |
| 1002 | Stock not reserved | Warehouse line still unreserved one day before departure |
| 1003 | Picking not started | Picking has not started 12 hours before departure |
| 1004 | Not dispatched | Shipment not dispatched by the 07:00 cut-off |
| 1005 | Delivery failed | Carrier reports a failed delivery: nobody on site to receive |
| 1006 | Supplier late, from email | A supplier email gives a date after the promise; the rule fires once a person approves the extraction |
| 1007 | Review needed | A supplier email gives no clear date; it goes to a person, no alert is raised from it |

Ten more orders (1101 to 1110) are on track, so the task list shows problems among normal orders.

---

## Demo video

1. Problem: order data sits in four systems; late orders are found when the truck arrives.
2. Architecture: simulated sources, adapter, shared core.
3. Order 1001 is flagged on Monday; the coordinator opens its timeline in order lookup and splits the delivery.
4. The customer receives an update, built from timeline facts only.
5. Supplier emails: AI extraction, approval for 1006, manual entry for 1007.
6. KPI view across the demo week.
7. Changes since Round 1 and why.

---

## Work order

1. Data model and seed data
2. Adapter
3. Risk rules with tests
4. Backend API and React frontend: task list, order lookup, customer outbox, simulated clock
5. Supplier email extraction and review screen
6. KPI view
7. System context diagram and user journey
8. Demo video
9. AI Journal export and submission checklist

---

## Decisions

| Decision | Reason |
|---|---|
| AI email reading moved from stretch to in scope | The Round 2 criteria include "effective AI use with human validation"; this is the AI use Round 1 placed first |
| Every AI extraction is approved by a person | Round 1 principle "AI assists, rules decide"; no date from AI reaches a rule unreviewed |
| Simulated data instead of real systems | The brief provides no data or systems; the MVP may run locally |
| All four sources share one simple record shape | Keeps the data flow easy to follow; the adapter still checks every record and joins four systems into one timeline |
| Simulated clock | The worked example spans several days; the clock replays it on demand |
| One Python backend with four modules and one React frontend, not separate services | The MVP runs locally on small data; fewer moving parts make it quick to build and reliable to demo, while the modules still follow Join, Check, Act |
| Everything in English | One language for the judges, the data and the code |

---

## Assumptions

Settings used by the seed and the rules. They are illustrative, not facts from either brief.

| Assumption | Value | Reason |
|---|---|---|
| Planned departure from the store | 06:30 on the promised date | Leaves time to reach the 08:00 to 12:00 morning window |
| Dispatch cut-off | 07:00 | 30 minutes of slack after planned departure |
| Stock reserved by | 24 hours before departure | Matches "stock for a line is not reserved one day before dispatch" in the solution |
| Picking started by | 12 hours before departure | Leaves an evening shift to pick; the solution says "a set number of hours" |
| Supplier items | Delivered to the ordering store | Keeps one shipment per order in the MVP |
| Delivery windows | 08:00–12:00 and 12:00–16:00 | Common half-day windows for bulky deliveries |
