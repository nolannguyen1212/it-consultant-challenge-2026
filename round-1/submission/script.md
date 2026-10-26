# Presentation Script: Round 1

Speaker notes for `IT Consultant Challenge - Round 1 - Old Men.pptx` (also stored as notes inside the deck). Every figure mentioned is explained in `../../solution/solution.md`, section Assumptions.

## Slide 1: Cover

We are Team Old Men. Our answer in one sentence: Company A should first fix the delivery promise, with a control layer on top of the systems each country already has. The next nine slides show why, how, and what it is worth.

## Slide 2: The answer on one page

Here is our whole answer on one page, following the six questions in the brief. We prioritise delivery and fulfilment. It hurts construction customers, store staff and management. It matters because it is where all four challenges meet and the only one the customer feels. Our solution is a control layer on top of existing systems. The MVP is a read-only pilot in twenty Swedish stores. And AI is used only where fixed rules fall short. The rest of the deck backs up each line.

## Slide 3: The real problem and who pays for it

The brief lists four challenges. We looked at how they connect. Each country built its own systems, so order, stock, supplier and transport data sit apart. No one sees the whole order, so staff chase status by phone and in several systems, and each store handles late orders its own way. The chain ends in a broken delivery promise. We estimate about one delivery in ten goes wrong today, which is typical for bulky orders that come from a store, a warehouse and a supplier at once. Three groups pay: construction crews stop work when a part is missing, staff search several systems for every status call, and management cannot compare performance across countries.

## Slide 4: Where to focus first

We scored each challenge from one to three on four criteria: business impact, effect on customers, results within about three months, and help to the other challenges. Fragmented systems is the root cause, but replacing systems takes years. Manual processes is a big cost, but the brief does not say which processes, so an MVP would rest on a guess. Fulfilment scores twelve out of twelve: it works on top of existing systems and touches all four challenges. And one solution still serves each market's own priority, which is what the brief asks for.

## Slide 5: Proposed solution

The solution is a control layer. Each country keeps its systems. A country adapter reads them and translates the data into one shared format. The shared core is the same everywhere: it joins one timeline per order, checks each part against the promised date, and acts by giving the store a task and the customer an early warning. One strategic solution, but not one identical implementation: only the adapter and local settings differ. We rejected bigger options because they take years or only report problems after the fact.

## Slide 6: How it works: one order

Here is one order, promised for Wednesday. It is Monday. The cement is picked, the steel bars are not, and the supplier has confirmed the concrete mixer for Thursday. Each line sits in a different system, so today nobody sees the conflict until the truck arrives without the mixer. With the layer, the coordinator gets a task on Monday, a simple rule suggests splitting the delivery, and the customer re-plans the crew. Two days to act instead of none.

## Slide 7: Where AI creates value

We use AI only where fixed rules fall short. In the pilot, if we are on track, AI reads supplier emails and PDFs that staff type by hand today. In phase two, an assistant speeds up mapping each new country's data, the slowest part of every rollout. In phase three come delay prediction, smarter fix suggestions and multilingual replies. The principle: rules decide, AI assists. Every alert has a clear reason, a person checks anything AI is unsure about, and AI never invents a delivery date.

## Slide 8: MVP scope

The MVP proves one thing: problem orders are caught early. Sweden, twenty pilot stores, read-only, so no existing system is touched. Four stories are must-haves, two are stretch. Estimates are our own, in two-week sprints. We move to Denmark and Norway only if at least sixty percent of problem deliveries are flagged a day ahead, which is the share we expect to start before dispatch, if staff use the task list every day, and if the data matches the source systems in at least ninety-eight percent of checked orders. If a criterion is missed, we tune and extend the pilot by one or two sprints. Investment is sized in the first sprints, once Company A's systems are mapped.

## Slide 9: Rollout across markets

Rollout follows one core. Sweden first, because fulfilment hurts most there and the effect is clearest to measure, while early mistakes stay away from Denmark, the largest market. Then Denmark and Norway, and finally AI prediction and write-back everywhere. The order model, risk rules and screens are the same in every country. What differs is the adapter to local systems and local settings such as cut-off times, delivery windows, language and channels. That is exactly the brief's point: one strategic solution, not one identical implementation. For staff, the layer adds no data entry, store staff co-design the screens, and we roll out store by store with a super-user in each store.

## Slide 10: Measurable business impact

What is it worth? The pilot stores make about forty thousand deliveries a year, roughly eight per store per working day. One in ten goes wrong: four thousand. About sixty percent of those start before the truck leaves, because a delivery can only leave when every part is ready. If half of those can be fixed when flagged a day ahead, that is twelve hundred fewer problem deliveries. At about one hundred euros each, for a second trip, handling and goodwill, that is around one hundred and twenty thousand euros a year. Halving status calls frees about four hundred staff hours. The brief says hundreds of stores. At about three hundred, the same logic gives around one point eight million euros a year. Every figure is an assumption we test in the first sprints and replace with measured data.
