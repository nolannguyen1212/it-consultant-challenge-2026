# MVP video transcript

On-screen English captions, in order. Times are from the start of the video.


## Opening

- 00:00 Lookout: catching problem deliveries before the truck leaves Round 2 MVP of the fulfilment control layer proposed in Round 1 Company A: building materials across Sweden, Denmark and Norway
- 00:11 The problem Order, stock, purchasing and transport data sit in separate systems in every country. Late or incomplete deliveries are found when the truck arrives, too late to act. Round 1 promise: find the problem with order 1001 on Monday, not on Wednesday.

## Architecture

- 00:29 Lookout is a read-only control layer on top of the systems each country already has.
- 00:36 For the demo, a separate simulator plays the order, warehouse, purchasing and carrier systems of three countries.
- 00:43 The API joins every record into one timeline, checks it with five rules, and acts.
- 00:49 Real connectors would replace the simulator without changing a line of the API.
- 00:55 AI assists, rules decide. One solution, with settings per country.

## Data flowing in

- 01:03 Monday 06:00 in Sweden. Everything known so far has arrived, and no order is at risk yet.
- 01:10 Live mode sends the prepared week bit by bit, as the source systems would.
- 01:19 The clock moves forward and each record is checked by the Swedish adapter as it arrives.

## Order 1001

- 01:34 07:45: the supplier confirms the concrete mixer of order 1001 for Thursday.
- 01:40 The customer was promised Wednesday. Lookout flags it on Monday morning.
- 01:48 The coordinator sees why, from which system, and a suggested fix.
- 01:53 One timeline joins order system, warehouse, purchasing and carrier data.
- 01:58 The split is prefilled: cement and rebar on Wednesday, the mixer on Thursday.
- 02:07 Lookout never writes into existing systems: it tells the coordinator what to change there.
- 02:13 The customer gets the new plan by SMS, built only from order facts, never from AI text.
- 02:20 Two days to act instead of none. Nobody waits on site on Wednesday.

## Data quality

- 02:43 Two records could not be trusted: an unknown order and an unknown carrier code.
- 02:49 The adapter sets them aside instead of letting them trigger wrong alerts.

## Supplier emails

- 02:57 Two supplier emails arrived. Gemini read each one as it came in.
- 03:06 AI found the purchase order, the new date Friday 20 November, 400 tiles, and the exact sentence.
- 03:13 Eight explicit checks, not the model's confidence, decide whether it is ready to approve.
- 03:22 A person approves. Only now does the date reach the rules.
- 03:30 Order 1006 was promised Thursday, so a new alert appears at once.
- 03:41 This supplier only says "early next week". The date checks fail, so no alert is raised from a guess.
- 03:49 The coordinator calls the supplier and enters the confirmed date by hand.

## Other rules

- 04:08 By Tuesday morning the other rules have fired: stock not reserved, picking not started, not dispatched, delivery failed.
- 04:16 Problems that were fixed in time are resolved by the data itself.

## Three markets

- 04:31 Norway runs the same rules with its own settings: stock must be reserved 36 hours before departure.
- 04:38 With the Swedish 24 hours this order would still look fine. Same code, different setting.
- 04:49 In Denmark the main pain is manual work. A customer calls: where is my order?
- 04:59 Staff answer from one timeline instead of searching four systems.
- 05:07 A failed Danish delivery lands in the same task list, handled the same way in every store.

## Results

- 05:24 Management sees the Round 1 measures: problems caught a day early, on time and complete, data quality.
- 05:31 This simulated week catches 3 of 6 problems a day early, below the 60% target: the pilot measures exactly this.
- 05:40 Stores can now be compared on the same measures, across all three countries.

## Changes since Round 1

- 05:45 What changed since Round 1, and why AI reading of supplier emails moved from stretch into the MVP: it is where AI adds value, with a person approving. Denmark and Norway are connected with small data sets, to show one solution with settings per country. A simulator stands in for the source systems: the brief provides no systems or data. Customer SMS is a simulated outbox in English; supplier late now also covers a date equal to the promise.

## Closing

- 06:13 Join. Check. Act. One timeline per order across every system. Every alert from a clear rule, with a reason and a suggested fix. A task for the store and an early update for the customer.
