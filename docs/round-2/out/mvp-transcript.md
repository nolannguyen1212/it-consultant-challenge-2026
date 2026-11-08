# MVP video transcript

The English captions and narration, in order. Times are from the start of the video.

## Chapters

00:00 Intro
00:04 The problem
00:37 How it works
01:00 Data coming in
01:23 Order 1001
02:23 Data quality
02:33 Supplier emails and AI
04:12 The other rules
04:33 Three countries
05:41 Results

## Intro

- 00:00 Lookout. Catching problem deliveries before the truck leaves.

## The problem

- 00:06 Order, stock, purchasing and transport data sit in separate systems.
- 00:12 So late deliveries are found when the truck arrives.
- 00:17 Lookout joins those systems, checks every order and acts early.
- 00:22 It is built for the delivery coordinator in each store.
- 00:27 The goal: flag 60% of problem deliveries a day before the truck leaves.

## How it works

- 00:37 A simulator plays the source systems of three countries.
- 00:43 We have no access to Company A's systems, so it stands in for them.
- 00:49 An adapter per country feeds one shared core:
- 00:53 join, check with five rules, act.

## Data coming in

- 01:01 Monday, 6 am in Sweden.
- 01:09 Data arrives as the week runs.

## Order 1001

- 01:23 This is the worked example from our proposal.
- 01:27 The supplier confirms the mixer for Wednesday, after the truck leaves.
- 01:36 The coordinator sees why, with a suggested fix.
- 01:44 The split is already filled in.
- 01:50 Lookout only reads.
- 01:52 It tells staff what to change in their systems.
- 01:56 The customer gets a text.
- 01:59 Two days to act instead of none.
- 02:02 Texts were a stretch goal in our proposal.
- 02:06 They are in, because the customer feels the delay.

## Data quality

- 02:23 Records that cannot be trusted are set aside, so they raise no false alerts.

## Supplier emails and AI

- 02:41 Claude reads each supplier email.
- 02:45 This was a stretch goal in our proposal.
- 02:50 We built it to show AI with a person in control.
- 02:58 Every answer is checked against the order.
- 03:06 A person approves before the date counts.
- 03:13 Order 1006 is now flagged.
- 03:18 One email still waits for a person.
- 03:29 "Early next week" is not a date, so the AI does not guess one.
- 03:34 The coordinator asks the supplier and enters Tuesday the 24th.
- 03:52 Order 1007 is flagged on Monday, four days before its Friday delivery.

## The other rules

- 04:13 By Tuesday, the other rules have fired, each with its reason.

## Three countries

- 04:34 Our proposal piloted Sweden only.
- 04:37 Denmark and Norway show one core with local settings.
- 04:42 Norway uses its own setting: 36 hours instead of 24.
- 04:59 In Denmark, staff find an order in seconds, without searching systems.
- 05:19 Every store, in every country, works from the same task list.

## Results

- 05:41 4 of 7 problems were caught a day early.
- 05:45 The target is 60%.
- 05:48 This table shows why the rest could not be seen a day ahead.
- 05:53 1 of 5 affected customers were told.
- 05:57 Each confirmed plan sends a text, so this grows as staff work the tasks.
- 06:03 Management can now compare stores side by side.
- 06:08 Thanks for watching.
