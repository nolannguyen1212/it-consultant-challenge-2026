# Round 2: Plan

Build plan for the Round 2 MVP. Requirements come from `in/brief.md`; the solution comes from `../solution.md`. Choices made by the team for this round are listed under [Decisions](#decisions) and [Assumptions](#assumptions).

## Index

- [Goal](#goal)
- [Scope](#scope)
- [Deliverables](#deliverables)
- [Data model](#data-model)
- [Scenario](#scenario)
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
| Engineering quality | Rules, adapter and ingest have automated tests; an end-to-end test plays the whole scenario into the API; the demo is reproducible |
| Reasonable architecture | Country adapters and shared core, as in the Round 1 diagram; the simulator sits outside the product and feeds it like real connectors |
| Appropriate AI usage | AI reads supplier emails; every extraction is approved by a person before it is used |
| Clear technical reasoning | Every technical choice traces back to a Round 1 problem or decision |

---

## Scope

**In:** Sweden as the full pilot (4 stores); Denmark and Norway connected with small data sets (2 stores each) to show the layer scales across markets; read-only towards source systems.

| Feature | Round 1 status | Round 2 |
|---|---|---|
| Adapter for order, warehouse, purchasing and carrier data | MVP (Sweden) | In, for Sweden, Denmark and Norway (change from Round 1, see [Decisions](#decisions)) |
| One timeline per order | MVP | In |
| Five risk rules, with settings per country | MVP | In |
| Store task list and order lookup | MVP | In |
| Overview by store and country | Output in Round 1 | In |
| Customer delay update (SMS) | Stretch | In, as a simulated outbox (change from Round 1, see [Decisions](#decisions)) |
| AI reading of supplier emails | Stretch | **In, with human review** (change from Round 1) |
| KPI view | Output in Round 1 | In, minimal |
| Simulator for the source systems (moves forward through the demo week) | Not in Round 1 | In, demo tool only, outside the product |

**Out:** write-back into source systems, live driver tracking, AI delay prediction, real SMS sending, user accounts, moving back in time.

---

## Deliverables

| Deliverable | Content | Limit |
|---|---|---|
| `mvp.mp4` | Demo following [Demo video](#demo-video); in `out/` | Per brief |
| `user-journey.pdf` | Delivery coordinator journey for Order 1001, end to end, then the supporting journeys: supplier email read by AI, order lookup across countries, KPIs for management. Screens are stills from the video | Per brief |
| `system-context-diagram.pdf` | Inside: adapter, order model, risk check, task list, order lookup, outbox, email extraction. Outside: the four source systems per country, supplier mailbox, SMS gateway, LLM provider, users. The simulator is labelled as standing in for the source systems | Per brief |
| `ai-journal.pdf` | The organiser template's fields, sections and questions answered in `sources/ai-journal.html`, saved as PDF with `make pdf` | Per template |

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

## Scenario

The demo week is played by the simulator; it is code, not committed data. Everything is fictional and in English: names, companies and addresses are invented, Swedish phone numbers use the range Sweden reserves for fiction, Danish and Norwegian numbers are deliberately invalid. Details are in `../design/lld/scenario.md`.

Every source system sends the same simple shape: one order record, then events that point to it. Every record carries the time it became known; the API shows only what was known at "now".

**Scenarios** (each listed with its expected rule result):

| Order | Country | Rule | What happens |
|---|---|---|---|
| 1001 | SE | Supplier late | Promised Wednesday; the supplier confirms the concrete mixer for Wednesday itself, after the truck leaves, so it goes on Thursday (the Round 1 worked example) |
| 1002 | SE | Stock not reserved | Warehouse line still unreserved one day before departure |
| 1003 | SE | Picking not started | Picking has not started 12 hours before departure |
| 1004 | SE | Not dispatched | Shipment not dispatched by the 07:00 cut-off |
| 1005 | SE | Delivery failed | Carrier reports a failed delivery: nobody on site to receive |
| 1006 | SE | Supplier late, from email | A supplier email gives a date after the promise; the rule fires once a person approves the extraction |
| 1007 | SE | Review needed | A supplier email reports a delay without a clear date; it waits for a person, who asks the supplier and enters the date, and only then is the order flagged. The AI never guesses the date |
| 2001 | DK | none | A customer asks where the order is; staff answer from one timeline (Denmark: less manual searching) |
| 2002 | DK | Delivery failed | Handled from the same task list as in Sweden |
| 3001 | NO | Stock not reserved | Norway's 36-hour setting raises an alert the Swedish setting would not (Norway: one way for every store) |

Normal orders in every country (10 in Sweden, 6 each in Denmark and Norway) are on track, so the task list shows problems among normal work.

---

## Demo video

Recorded by a script (`apps/web/demo/`, `make video`) against the running app, in the style of a short screen recording: short English captions at the bottom, a thin outline on the element being discussed, and a cursor that moves like a hand: along a slight curve, speeding up and slowing down, with a short rest before each click. A native drop-down list does not show in a browser recording, so the script draws the country list while it picks a country. Where the screen speaks for itself, there is no caption. The script writes `mvp.mp4`, `mvp.srt` and `mvp-transcript.md` (with chapter times) into `out/`.

Every caption is read in the Google Translate voice; the team agreed it is enough, so there is no human voice-over. The wait on each line is the longer of reading time and spoken time. Each chapter shows its name in a badge at the top right, and the video fades in and out. Voice clips and the audio mix are kept in a temporary folder, so only the video, subtitles and transcript reach `out/`.

1. Intro: product name and one line.
2. The problem: data in separate systems, late deliveries found at the truck; who it is for (the store delivery coordinator) and the goal (60% of problem deliveries flagged a day ahead).
3. How it works: the simulator plays three countries' systems and stands in for Company A's systems; an adapter per country feeds one shared core that joins, checks and acts.
4. Data coming in: live mode sends the week.
5. Order 1001, the worked example from the proposal: alert on Monday, reason and fix, timeline from four systems, prefilled split, read-only checklist, customer SMS, and why SMS moved from stretch to in.
6. Data quality: untrusted records set aside, so they raise no false alerts.
7. Supplier emails and AI: Claude reads (moved from stretch to in), every answer checked, a person approves and order 1006 is flagged; the vague email waits in the menu until the coordinator enters the date the supplier gives, and order 1007 is flagged on Monday.
8. The other rules: by Tuesday every rule has fired.
9. Three countries: why Denmark and Norway are added to the Sweden-only pilot, Norway's 36-hour setting, Denmark's order lookup instead of searching systems, and one task list for every store.
10. Results: problems caught a day early against the 60% target, why the rest were missed, affected customers told, management compares stores.
11. A "Thanks for watching" card.

---

## Work order

1. Data model and ingest endpoints
2. Adapter per country
3. Risk rules with tests
4. Simulator and scenario, with an end-to-end test
5. Supplier email extraction and review
6. Web app: overview, task list, order lookup, email review, outbox, KPIs, demo bar
7. System context diagram and user journey
8. Demo video
9. AI Journal export and submission checklist

---

## Decisions

| Decision | Reason |
|---|---|
| Changes from Round 1 are told in the video where they appear | The brief asks the video to explain changes since Round 1 and why; captions on the screen keep the demo flowing without text slides |
| AI email reading moved from stretch to in scope | The Round 2 criteria include "effective AI use with human validation"; this is the AI use Round 1 placed first |
| Customer SMS moved from stretch to in scope, as a simulated outbox | The customer is the one who feels the delay; an early text is the customer side of acting early |
| Every AI extraction is approved by a person | Round 1 principle "AI assists, rules decide"; no date from AI reaches a rule unreviewed |
| Simulated data instead of real systems | The brief provides no data or systems; the MVP may run locally |
| All four sources share one simple record shape | Keeps the data flow easy to follow; the adapter still checks every record and joins four systems into one timeline |
| A separate simulator pushes the source data into the API | The API stays the product with no demo code or state; the simulator stands where real connectors would |
| "Now" comes from data freshness in the demo; time only moves forward | The worked example spans several days; rules need time to pass without new data; real data never moves back |
| Denmark and Norway connected, with the pilot depth in Sweden | Round 1 asks for a solution that scales across markets; showing country differences as settings answers that, while the main pain point stays in Sweden |
| One Python API with four modules, a simulator and one React frontend | The MVP runs locally on small data; fewer moving parts make it quick to build and reliable to demo, while the modules still follow Join, Check, Act |
| Everything in English | One language for the judges, the data and the code |

---

## Assumptions

Settings used by the scenario and the rules. They are illustrative, not facts from either brief.

| Assumption | Value | Reason |
|---|---|---|
| Planned departure from the store | SE and NO 06:30, DK 06:00 on the promised date | Leaves time to reach the 08:00 to 12:00 morning window; shows that departure is a setting |
| Dispatch cut-off | 30 minutes after departure | Slack after planned departure |
| Stock reserved by | SE and DK 24 hours, NO 36 hours before departure | Matches "stock for a line is not reserved one day before dispatch" in the solution; Norway's longer distances need more lead time |
| Picking started by | 12 hours before departure | Leaves an evening shift to pick; the solution says "a set number of hours" |
| Supplier items | Delivered to the ordering store | Keeps one shipment per order in the MVP |
| Delivery windows | 08:00–12:00 and 12:00–16:00 in every market | Common half-day windows for bulky deliveries |
| Denmark and Norway systems | Same ingest contract as Sweden | Their real formats are unknown |
