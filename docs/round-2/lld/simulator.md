# Simulator

A separate server (`apps/simulator`) that plays the source systems of Sweden, Denmark and Norway and the supplier mailbox. It sits outside the system boundary and talks to the API only through the public [ingest endpoints](ingest.md#ingest-endpoints), exactly as a real country connector would. It exists only for the demo; removing it changes nothing in the API.

## Index

- [Responsibilities](#responsibilities)
- [Position](#position)
- [Presets](#presets)
- [Moving forward](#moving-forward)
- [Live mode](#live-mode)
- [Control API](#control-api)
- [Commands](#commands)
- [Errors](#errors)
- [Tests](#tests)

---

## Responsibilities

- Hold the [scenario](scenario.md): every record each source system will send, with its time.
- Hold the demo position: how far into the week the sources have reported.
- Move forward on request, or by itself in live mode: send the records that became known, then report the new position to the API.

It never reads the API's database and never calls anything but the ingest endpoints and the API status.

---

## Position

| Field | Value |
|---|---|
| `dataStart` | Mon 9 Nov 00:00, before the first record |
| `demoStart` | Mon 16 Nov 06:00 |
| `demoEnd` | Sun 22 Nov 23:59 |
| `position` | The last time sent; stored in `data/simulator.json` so a restart continues where it stopped |

The position only moves forward. Starting over is `make reset`, which deletes the API database and the simulator position.

---

## Presets

Buttons in the demo bar. A preset at or before the position is not offered.

| Preset | Time | What becomes visible |
|---|---|---|
| Demo start | Mon 06:00 | Orders as before the demo |
| Monday morning | Mon 08:00 | 1001 supplier late |
| Monday noon | Mon 12:00 | 1005 delivery failed; supplier emails for 1006 and 1007 |
| Monday evening | Mon 18:30 | 1003 picking not started |
| Tuesday morning | Tue 07:00 | 1002 stock not reserved, 1004 not dispatched |
| Tuesday noon | Tue 11:00 | 2002 delivery failed (DK) |
| Tuesday evening | Tue 19:00 | 3001 stock not reserved (NO) |
| Wednesday noon | Wed 12:00 | 1001 lines 1 and 2 delivered |
| End of week | Fri 18:00 | All deliveries done; final KPIs |

---

## Moving forward

To move from `position` to `target`:

```mermaid
flowchart TB
    A["target > position<br/>and target <= demoEnd?"] -- no --> X["refuse"]
    A -- yes --> B["Select records with<br/>position < at <= target"]
    B --> C["For each country:<br/>1. order system<br/>2. warehouse, purchasing, carrier"]
    C --> D["Supplier emails"]
    D --> E["POST /ingest/sync<br/>syncedTo = target"]
    E --> F["position = target"]
```

- Orders go first in each batch, so events in the same step find their order.
- Records are sent oldest first within each source.
- The position is saved only after the sync succeeds. Because ingest is idempotent, a failed step can be repeated safely.

---

## Live mode

The scenario is built once, in memory, when the simulator starts. Live mode does not create new data: it only sends the scenario bit by bit, as if the source systems were working in real time.

| Item | Value |
|---|---|
| Tick | Every second of real time |
| Speed | Simulated minutes per tick: 1, 5, 15 or 60 |
| Each tick | Move forward by `speed` minutes, exactly as [Moving forward](#moving-forward), never past the live end |
| Live end | Fri 20 Nov 18:00, the "End of week" preset; live mode pauses itself there |
| Presets while live | Allowed; live mode continues from the new position |
| API not reachable | Live mode pauses and keeps the error, so the demo bar can show it |

At speed 5 the demo week from Mon 06:00 to Fri 18:00 takes about 21 minutes of real time.

A lock makes sure a tick and a preset never send at the same time.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> paused
    paused --> playing: play(speed)
    playing --> paused: pause
    playing --> paused: live end reached
    playing --> paused: API not reachable
```

---

## Control API

Called by the web app's demo bar. Port 8100.

| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/simulator` | | `{ position, demoStart, demoEnd, liveEnd, mode, speed, lastError, presets[], lastStep[] }`; `mode` is `paused` or `playing`; each preset has `name`, `at`, `available` |
| POST | `/simulator/advance` | `{ preset }` or `{ minutes }` | The new state, after the API has accepted the step |
| POST | `/simulator/play` | `{ speed }` | The new state; starts or changes live mode |
| POST | `/simulator/pause` | | The new state |

---

## Commands

| Command | Does |
|---|---|
| `simulator serve` | Waits for the API, moves to `demoStart` if nothing was sent yet, then serves the control API |
| `simulator advance --preset "Monday morning"` | One step from the command line |
| `simulator export DIR` | Writes every record per country and source system as JSON, for inspection |

---

## Errors

| Situation | Behaviour |
|---|---|
| Target at or before the position, or after `demoEnd` | `400`; nothing sent |
| API not reachable | `503`; position unchanged; the step can be repeated |
| API quarantines a record | Normal: the result is logged and the step continues |

---

## Tests

- Selecting records for `(a, b]` and `(b, c]` together equals `(a, c]`.
- Orders come before events in every batch.
- The position never moves backwards and survives a restart.
- A live tick moves forward by the speed, stops at the live end and pauses there.
- Live mode pauses and keeps the error when the API is not reachable.
- Play with a speed that is not offered is refused.
- End to end: playing the whole week into a test instance of the API gives exactly the [expected results](scenario.md#expected-results).
