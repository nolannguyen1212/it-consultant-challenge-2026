# Solution: Fulfilment Control Layer

The team's chosen solution for the IT Consultant Challenge 2026. It is shared across all rounds: each round's deliverables live in `round-N/` and build on this document.

Round 1 deliverables: the deck `../round-1/submission/IT Consultant Challenge - Round 1 - Old Men.pptx` and its script `../round-1/submission/script.md`. Every choice is reasoned from the Round 1 brief (`../round-1/brief/round-1.md`). The brief gives no figures, so every number in this document and in the deck is an assumption: each one is listed under [Assumptions](#assumptions) with its reason and how it would be tested. The brief allows this: "You may make reasonable assumptions where information is not provided. Clearly state and justify your assumptions."

## Index

- [Answer on one page](#answer-on-one-page)
- [Chosen opportunity](#chosen-opportunity)
- [Why this comes first](#why-this-comes-first)
- [Who experiences it](#who-experiences-it)
- [Assumptions](#assumptions)
- [Proposed solution](#proposed-solution)
- [Inputs: data sources](#inputs-data-sources)
- [Processing flow](#processing-flow)
- [Outputs](#outputs)
- [Data freshness](#data-freshness)
- [Why this architecture](#why-this-architecture)
- [Worked example: one order](#worked-example-one-order)
- [Where AI creates value](#where-ai-creates-value)
- [MVP scope](#mvp-scope)
- [Rollout across markets](#rollout-across-markets)
- [Business impact](#business-impact)
- [Risks and responses](#risks-and-responses)
- [Anticipated questions](#anticipated-questions)
- [Open questions](#open-questions)
- [Deck map](#deck-map)

---

## Answer on one page

| Question from the brief | Answer |
|---|---|
| Which business problem did you prioritise? | Delivery and fulfilment: late or incomplete deliveries are discovered too late, usually when the truck arrives. |
| Who experiences it? | Construction customers, store and distribution staff, and management. |
| Why is it important? | It is where all four challenges meet, and the only one the customer feels directly. Company A operates in a highly competitive market. |
| What solution do you propose? | A read-only control layer on top of each country's existing systems that joins every order into one timeline, flags orders at risk, and gives staff a task and the customer an early update. |
| What is the scope of your MVP? | Sweden, 20 pilot stores, read-only. Four MVP stories and two stretch stories. |
| Where and how could AI create value? | Only where fixed rules fall short: reading supplier messages, mapping each country's data, and later predicting delays and suggesting fixes. Rules still decide every alert. |

---

## Chosen opportunity

**Reliable order and delivery fulfilment across markets.**

The brief says that problems with orders and deliveries "can affect efficiency and reliability". Reliability is what lets Company A "compete and serve its customers effectively" in a highly competitive market.

---

## Why this comes first

The four challenges form one chain. Fragmented systems mean no one sees the whole order, which leads to manual chasing and to each store handling problems in its own way. The chain ends in a broken delivery promise, which is the only link the customer feels.

Each challenge was scored 1 to 3 by the team on four criteria (business impact, effect on customers, results within about 3 months, help to the other challenges). The scores are the team's judgement, not data.

| Challenge | Score (of 12) | Assessment |
|---|---|---|
| Fragmented systems | 8 | Root cause, but replacing systems in three countries conflicts with "time to market is critical". Better reduced gradually by a shared layer. |
| Manual processes | 8 | High internal cost (the brief's example is Denmark), but the brief does not say which processes are manual, so an MVP would rest on a guess. |
| Inconsistent operations | 6 | Mainly a process-change task; hard to show measurable impact quickly. |
| **Delivery and fulfilment** | **12** | **Concrete domain, directly customer-facing, linked to "store and distribution operations", and it can work on top of existing systems. The brief's example is Sweden.** |

**One solution, a benefit for each market's own priority:**

| Market | Possible top priority (brief's example) | What the layer gives it |
|---|---|---|
| Sweden | Delivery and fulfilment | Fewer late and incomplete deliveries; customers warned early |
| Denmark | Manual processes | No more searching several systems to answer "where is my order?" |
| Norway | Store operations | Every store handles problem orders the same way, from one task list |

---

## Who experiences it

| Group | How they are affected |
|---|---|
| Construction customers (B2B) | Work runs on schedules; one missing part can stop work on site. This is what makes professional customers switch to a competitor. |
| Individual consumers (B2C) | Bulky deliveries arrive late or in parts, with little warning. |
| Store and distribution staff | Every "where is my order?" call means searching several systems. Problems are found when it is too late to fix them. |
| Management | No shared view of delivery performance across stores and countries, so what works in one market cannot be repeated in the others. |

---

## Assumptions

The brief does not describe the fulfilment problem in detail or give any figures. The assumptions below fill that gap. The Discover phase of the MVP replaces each one with measured values before any target is fixed.

### Figures used in the deck

| Assumption | Why it is reasonable | How we test it |
|---|---|---|
| About 10% of deliveries are late, incomplete or failed | Typical for bulky orders fulfilled from several sources | 12 months of delivery history |
| About 60% of those problems start before the truck leaves | A delivery leaves on time only if every part is ready; split data hides these upstream steps | Causes of last quarter's problem deliveries |
| Half of those can be fixed when flagged a day ahead | A day is enough to move stock or split a delivery, not to replace a late supplier item | Outcome of every flagged order in the pilot |
| One problem delivery costs about EUR 100 | A second trip, extra handling and customer goodwill | Redelivery and credit costs from finance |
| One "where is my order?" contact per 4 deliveries, 5 minutes each | Orders arrive in several parts, so customers ask | Contacts logged in the pilot stores |
| 20 pilot stores make about 40,000 deliveries a year | About 8 deliveries per store per working day | Order history of the pilot stores |
| Company A has about 300 stores | The brief says "hundreds" across three countries | Confirm with Company A |
| Every system can at least export its data (API, database or file export) | Standard for retail order and finance systems; if only file exports exist, the adapter reads in batches | Technical check of each system |

### Customers and orders

| Assumption | Why it is reasonable |
|---|---|
| Construction businesses are the largest revenue group and the most sensitive to delivery reliability. | They are named first in the brief. Construction work runs on schedules, so a late delivery stops work on site. |
| A large share of orders is delivered to job sites or homes rather than collected in store. | Building materials are heavy and bulky. |
| One order is often fulfilled from several sources (store stock, a central warehouse, a supplier), so it arrives in several parts. | The brief names "store and distribution operations" separately, which implies more than one fulfilment source. |
| Deliveries are planned for a day or a time window, usually at least one day ahead. | Bulky deliveries need truck capacity and route planning. |

### Current way of working

| Assumption | Why it is reasonable |
|---|---|
| Order, stock, purchasing and transport data sit in different systems that do not share data. | Follows from "fragmented systems" and from each country building its own systems. |
| To answer "where is my order?", staff check several systems or call colleagues and carriers. | This is how fragmented systems turn into "manual processes" that "require significant employee effort". |
| Delays are usually discovered late: when the customer calls, or when a delivery fails. | Without a shared view of the order, nobody sees a problem building up across systems. |
| Customers receive little or no proactive information about their delivery. | Same root cause: no single source of order status. |

### Market differences

| Assumption | Why it is reasonable |
|---|---|
| Sweden has the most long-distance deliveries and the heaviest use of external carriers, which makes fulfilment its biggest pain. | Consistent with the brief's example that fulfilment "may have greater business impact" in Sweden. |
| Denmark has the same visibility gap, but its pain shows up mainly as manual effort for staff. | Consistent with the brief's example for Denmark. |
| In Norway, each store handles delayed and failed orders in its own way. | Consistent with the brief's example for Norway and with "inconsistent operations". |

### Technology

| Assumption | Why it is reasonable |
|---|---|
| Carriers report milestone events (dispatched, delivered, failed), but there is no live driver position. | Milestone status is standard for carriers. Live tracking is not needed for this solution. |
| At least 12 months of order and delivery history exists. | Retailers keep transaction history for accounting. Enough to measure the baseline and, later, to train a delay-risk model. |

---

## Proposed solution

**A fulfilment control layer that sits on top of each country's existing systems.**

It does three things no single existing system can do today:
- **Join:** one timeline per order, across all systems.
- **Check:** each part against the date promised to the customer.
- **Act:** a task for the store and an early warning to the customer.

```mermaid
flowchart LR
    subgraph Country["Each country: existing systems, unchanged"]
        ERP[Order system]
        INV[Stock and warehouse]
        PUR[Purchasing and suppliers]
        TRA[Transport and carriers]
    end
    ERP --> AD[Country adapter]
    INV --> AD
    PUR --> AD
    TRA --> AD
    AD --> CM[Shared order model]
    CM --> RE[Risk check]
    RE --> EQ[Task list for each store]
    RE --> CN[Early updates to customers]
    CM --> SL[Order lookup for staff]
    CM --> KP[KPI view for management]
```

- **One strategic solution:** the order model, risk rules and screens are the same in every market.
- **Not one identical implementation:** each country has its own adapter; cut-off times, delivery windows, language and channels are settings, not new code.

---

## Inputs: data sources

The layer only **reads** from these systems in the MVP.

| Source system | Data | Why it is needed |
|---|---|---|
| Order system (ERP or webshop) | Order number, customer, customer type, ordering store, delivery address, promised date or window, order lines | Defines what was promised to whom |
| Stock and warehouse | Stock per product and location, reservation, picking and packing status with timestamps | Shows whether each line can be ready in time |
| Purchasing and suppliers | Purchase orders, supplier-confirmed delivery date, shipping notice | Shows whether supplier items will arrive in time |
| Transport and carriers | Shipment number, planned date and window, milestone events (dispatched, delivered, failed, reason) | Shows the last step and its outcome |
| Customer records | Contact details, preferred channel and language | Needed to inform the customer |

---

## Processing flow

**Extract (adapter, per country):** reads changes from each source by API, database change capture or scheduled file export, depending on what the system supports.

**Map (adapter, per country):** translates local fields and codes into the shared order model: one order, several lines, each line linked to its fulfilment source and to a shipment.

**Join (shared core):** builds one order timeline from all sources.

**Check (shared core):** compares every line with the promised delivery. Example rules:
- A supplier-confirmed date is later than the promised date
- Stock for a line is not reserved one day before dispatch
- Picking has not started a set number of hours before departure
- The shipment is not dispatched by the cut-off time
- The carrier reports a failed delivery

**Act (shared core):** creates a task for the responsible store with the reason and a suggested fix, and updates the customer once the store confirms the new plan.

**What the layer writes:** only its own data (tasks, owners, status, messages sent). It does not write into the countries' systems in the MVP. Staff take the actual action, such as moving stock or rebooking a delivery, in the existing systems as today.

---

## Outputs

| Output | Who uses it | Content |
|---|---|---|
| Task list for each store | Store delivery coordinators | At-risk orders, reason, suggested fix, owner, status |
| Order lookup | Customer-facing staff | Full timeline of one order across all systems, on one screen |
| Early updates to customers | Business and consumer customers | Delay warning with the new plan |
| KPI view | Store, country and group management | On-time and complete delivery rate, task reasons, comparison between stores and countries |

---

## Data freshness

Real time is not required. The required freshness follows from how much time staff need to act.

| Use case | Freshness | Reason |
|---|---|---|
| Risk check on stock, supplier and picking | 15 minutes | Deliveries are planned at least a day ahead; a problem found within 15 minutes still leaves hours to fix it. |
| Delivery-day events (dispatched, failed) | 5 to 15 minutes | Lets the store inform the customer and rebook on the same day. |
| Order lookup | 15 minutes | Acceptable for "where is my order?". |
| KPI view | Daily | Used for trends, not operations. |

**Engineering choice:** polling or change capture every 5 to 15 minutes where the source allows it, and hourly or daily file imports for older systems.

---

## Why this architecture

| Alternative | Why it is weaker here |
|---|---|
| Replace all systems | Takes years; conflicts with "time to market is critical". |
| Connect systems to each other | Connections multiply; still no single view of an order. |
| Data warehouse and reports | Shows problems after they happen; nobody is told to act. |
| Full order management system | Changes systems and processes in all countries at once. Too large for a first step. |
| **Read-only control layer (proposed)** | **Fast to deliver, low risk because it changes no existing system, actionable for staff and customers, reusable in every market through adapters. It can grow into write-back later.** |

The core value is the **join**: no existing system knows that an order will be late because a supplier item in another system is confirmed one day after the promise.

---

## Worked example: one order

Order 1001 from a construction customer is promised for **Wednesday**. Today is **Monday**. The quantities are illustrative.

| Line | Product | Source system | Status | Check |
|---|---|---|---|---|
| A | 50 bags of cement | Store stock | Picked | On track |
| B | 20 steel bars | Central warehouse | Not yet picked | Watch: pick by Tue 14:00 |
| C | Concrete mixer | Supplier | Confirmed for Thursday | At risk: 1 day late |

- **Without the layer:** on Wednesday morning the truck arrives without the mixer. The crew waits, the customer calls the store, and staff search four systems to find out why.
- **With the layer, on Monday:** the store's delivery coordinator gets a task: "Line C is one day late". A simple rule suggests A and B on Wednesday, C on Thursday; once confirmed, the customer gets the new plan by text in Swedish. Two days to act, nobody waits on site, no failed delivery.

---

## Where AI creates value

**Principle: AI assists, rules decide.**
- Every alert comes from a clear rule, so staff always see why.
- AI only reads and suggests; dates it is unsure about go to a person.
- If AI is down, staff enter dates by hand as today.
- Customer messages use only facts from the order timeline, so AI never invents a delivery date.
- Models run in the EU under GDPR.

| AI use | What it does | Why fixed rules are not enough | When |
|---|---|---|---|
| Read supplier messages | Pulls confirmed dates and quantities from supplier emails and PDFs that staff now type by hand | Every supplier writes differently | MVP stretch (Sweden pilot, if on track) |
| Data-mapping assistant | Speeds up connecting each new country's systems to the shared order model | Every country names its data differently; this is the slowest part of each rollout | Phase 2 |
| Delay-risk prediction | Spots suppliers, products and periods that run late even when status looks fine | Rules only see problems that are already visible | Phase 3 |
| Smarter fix suggestions | Weighs nearby stock, distance and customer priority | Too many combinations to write as fixed rules | Phase 3 |
| Customer replies | Answers "where is my order?" in Danish, Norwegian and Swedish | Questions vary too much for fixed answers | Phase 3 |

**Is AI required by the brief?** No. The brief asks where AI *could* create value. Showing where it is and is not useful is a stronger answer than adding it everywhere. The MVP works without AI.

---

## MVP scope

**Prove one thing first: problem orders are caught early.** Sweden, 20 pilot stores, read-only: the layer reads existing systems and never writes back.

| Key story | Priority | Team estimate (sprints) |
|---|---|---|
| Connect Swedish order, stock, purchasing and transport data | MVP | 2 |
| Join every order into one timeline across systems | MVP | 2 |
| Flag order lines at risk against the promised date | MVP | 2 |
| Give store staff a task list and order lookup | MVP | 2 |
| Send delay updates to customers by SMS | Stretch | 1 |
| Read supplier emails and PDF confirmations with AI | Stretch | 2 |

- **MVP** stories must work for the go / no-go decision. **Stretch** stories are added only if the MVP is on track.
- Estimates are the team's own, in two-week sprints. They are not a schedule and say nothing about which stories run in parallel.
- Not in the pilot: writing back into existing systems, replacing any system, Denmark and Norway, live driver tracking, AI delay prediction.

**Go / no-go to scale**
- 60% of problem deliveries caught a day early
- Store staff use the task list every day
- Order data is 98% accurate

The 60% threshold matches the assumption that about 60% of problems start before dispatch: those are the ones the layer can see. The 98% data-match threshold is a quality bar set by the team, so staff can trust the timeline.

---

## Rollout across markets

| Phase | Market | Focus |
|---|---|---|
| 1 | Sweden pilot | Prove the impact where fulfilment hurts most. Store staff co-design the screens. |
| 2 | Denmark and Norway | New adapters, built faster with the AI mapping assistant. Denmark: less manual chasing. Norway: one way for every store to handle problem orders. |
| 3 | All markets | AI delay prediction, smarter fix suggestions, write-back into existing systems. |

**Why Sweden first, not the home market Denmark?** Fulfilment hurts most in Sweden, so the effect is clearest to measure, and early mistakes stay away from the largest market.

**Same in every country:** order model, risk rules, staff screens and KPIs.
**Set per country:** adapter to local systems, cut-off times, delivery windows, language and channels.

**Impact on employees:** the layer adds no data entry and replaces searching across systems. Store staff co-design the screens in the pilot, every store gets a super-user, and rollout goes store by store.

**Who acts on the alerts?** Each store's delivery coordinator handles alerts the same working day; a small central team owns the rules, settings and KPIs for all countries. Rollout goes store by store, not all at once.

---

## Business impact

All inputs come from the [assumptions](#figures-used-in-the-deck) table. The structure of the calculation matters more than the numbers.

**Sweden pilot (20 stores), per year**

| Step | Value |
|---|---|
| Deliveries | 40,000 |
| Problem deliveries (10%) | 4,000 |
| Start before dispatch (60%) | 2,400 |
| Fixable when flagged a day ahead (half) | **1,200 fewer problem deliveries (30%)** |
| Saving at EUR 100 each | **about EUR 120k** |
| Status contacts (1 per 4 deliveries) | 10,000 |
| Reduced by 50% through early updates, 5 minutes each | **about 400 staff hours freed** |

**Group scale (~300 stores, 3 countries):** pilot × 15 (300 ÷ 20) gives **about EUR 1.8M a year** in avoided problem deliveries. Staff hours are not converted to money, because no labour cost is assumed. Not counted either: sales kept from professional customers who no longer switch to a competitor.

**Investment:** not estimated. It depends on Company A's systems and is sized in the Discover phase, once those systems are mapped.

**KPIs**

| KPI | Baseline | Pilot target | Link to assumptions |
|---|---|---|---|
| On-time and complete delivery rate | 90% | 93% | 10% problem rate, reduced by 30% to 7% |
| Problem deliveries caught a day early | Almost none | 60% | Share of problems that start before dispatch |
| "Where is my order?" contacts a year | 10,000 | 5,000 | Proactive updates answer the question before it is asked |

---

## Risks and responses

| Risk | How we handle it |
|---|---|
| Poor or inconsistent data | Data checks in every adapter; the pilot validates the order model first. |
| Old systems without APIs | Hourly or daily file exports instead; still far better than today. |
| Staff do not adopt it | No extra data entry; it replaces searching. Short training and a super-user per store. |
| Too many alerts | Start with a few rules; tune thresholds weekly with the pilot stores. |

---

## Anticipated questions

**"Where do your numbers come from?"**
The brief gives no figures and allows reasonable assumptions. Every figure is listed with its reason and its test, and the Discover phase replaces them with measured values before any target is fixed.

**"Denmark is the home market and its top issue is manual processes. Why not start there?"**
The brief does not say which processes are manual, so a Denmark-first solution would rest on a guess. Our layer removes a manual process we can name precisely: staff chasing order status across systems. Denmark gets the same layer in Phase 2.

**"What does this do for Norway?"**
The task list gives every store the same list of at-risk orders and the same next steps, which addresses "inconsistent operations" directly.

**"Why not fix the root cause, fragmented systems?"**
Replacing systems in three countries takes years. The shared order model creates one common view across countries now, a first low-risk step towards consolidation.

**"Is this one solution, or three projects?"**
One solution: the same order model, risk rules and screens everywhere. Only the adapters and local settings differ, which is what "one strategic solution does not necessarily mean one identical implementation" allows.

**"Is this not just a dashboard?"**
A dashboard shows data. This layer joins data from different systems, detects a broken promise before it happens, assigns it to a person and informs the customer.

**"Why not real time?"**
Deliveries are planned at least a day ahead, so 5 to 15 minutes of delay in the data does not change what staff can do.

**"Without driver tracking, how can you predict delays?"**
Most problems are assumed to start before the truck leaves: missing stock, late suppliers, picking not done. The layer watches those steps.

**"Delivery estimates do not need AI. Where is the AI?"**
Agreed: the MVP uses rules. AI is used only where rules fall short: reading supplier messages, mapping each country's data, and later predicting delays from history.

**"How much does it cost?"**
Not estimated yet, deliberately. Cost depends on Company A's systems, which the brief does not describe. The Discover phase maps them and sizes the investment; the pilot's go / no-go decision then comes before any larger spend.

---

## Open questions

If the organisers answer any of these, replace the matching assumption with the fact:
- Which order and delivery problems actually occur, and in which market
- Which systems each country uses, and whether their data can be accessed
- Whether transport data includes milestone events or only final status
- Number of stores and deliveries per country
- Baseline delivery performance and cost of a failed delivery
- Budget and timeline expectations

---

## Deck map

The deck shows the claims; the explanation of every figure is in the speaker notes (`../round-1/submission/script.md`) and in this document.

| Slide | Title | Brief question it answers | Section here |
|---|---|---|---|
| 1 | Keeping the delivery promise across three markets | — | — |
| 2 | Fix the delivery promise first, on top of today's systems | All six, in one page | [Answer on one page](#answer-on-one-page) |
| 3 | All four challenges end in one place: the delivery | Which problem? Who experiences it? | [Why this comes first](#why-this-comes-first), [Who experiences it](#who-experiences-it) |
| 4 | Fulfilment scores highest on impact and on speed to results | Why is it important? | [Why this comes first](#why-this-comes-first) |
| 5 | A control layer that joins, checks and acts | What solution do you propose? | [Proposed solution](#proposed-solution), [Why this architecture](#why-this-architecture) |
| 6 | Order 1001: found on Monday, not on Wednesday | What solution do you propose? | [Worked example](#worked-example-one-order) |
| 7 | AI only where fixed rules fall short | Where and how could AI create value? | [Where AI creates value](#where-ai-creates-value) |
| 8 | Prove one thing first: problem orders are caught early | What is the scope of your MVP? | [MVP scope](#mvp-scope) |
| 9 | One core, adapted to each country | Scale, local differences, impact on employees | [Rollout](#rollout-across-markets), [Risks](#risks-and-responses) |
| 10 | Small pilot to prove it, large value at scale | Measurable business impact | [Business impact](#business-impact) |
