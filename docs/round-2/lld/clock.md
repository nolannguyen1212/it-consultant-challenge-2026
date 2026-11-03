# Clock

Holds the demo time. Every component reads "now" from here, so the demo week can be replayed on demand and every run gives the same result. In a real rollout it is replaced by system time.

## State

| Field | Type | Value |
|---|---|---|
| `dataStart` | Timestamp | `2026-11-09T00:00:00+01:00`, before the first seed record |
| `start` | Timestamp | `2026-11-16T06:00:00+01:00`, Monday morning of the demo week |
| `end` | Timestamp | `2026-11-22T23:59:00+01:00`, end of the demo week |
| `now` | Timestamp | Current demo time; `start` after a reset |
| `busy` | boolean | True while an advance or reset is settling |

**Presets** shown as buttons in the demo controls:

| Preset | Time | What becomes visible |
|---|---|---|
| Start | Monday 06:00 | Orders as before the demo |
| Monday morning | Monday 08:00 | 1001 supplier late |
| Monday noon | Monday 12:00 | 1005 delivery failed; supplier mails 1006, 1007, 1008 |
| Monday evening | Monday 18:30 | 1003 picking not started |
| Tuesday morning | Tuesday 07:00 | 1002 stock not reserved, 1004 not dispatched |
| Wednesday noon | Wednesday 12:00 | 1001 lines 1 and 2 delivered |
| End of week | Friday 18:00 | All deliveries done; final KPIs |

## API

| Method | Path | Body | Result |
|---|---|---|---|
| GET | `/clock` | | `{ now, start, end, busy, presets[] }` |
| POST | `/clock/advance` | `{ to }` or `{ minutes }` or `{ preset }` | `{ from, to }` after settling |
| POST | `/clock/reset` | | `{ now }` after settling |
| GET | `/internal/status` | | `{ pendingEvents, processedEvents }` |

Example:

```json
POST /clock/advance
{ "preset": "Monday morning" }

200
{ "from": "2026-11-16T06:00:00+01:00", "to": "2026-11-16T08:00:00+01:00" }
```

## Processing

**Advance**

```mermaid
flowchart TB
    A[Request] --> B{busy?}
    B -- yes --> X1["409 conflict"]
    B -- no --> C{"to after now<br/>and not after end?"}
    C -- no --> X2["400 invalid_request"]
    C -- yes --> D["busy = true<br/>from = now, now = to"]
    D --> E["Emit ClockAdvanced(from, to)"]
    E --> F[Wait for settling]
    F -- settled --> G["busy = false<br/>200 { from, to }"]
    F -- timeout --> H["busy = false<br/>503 unavailable"]
```

- `{ minutes }` resolves to `now + minutes`; `{ preset }` resolves to the preset time.
- A preset earlier than or equal to `now` is refused with `invalid_request`; the caller resets first.
- After a timeout `now` stays at `to`. Components keep processing; the next advance or a reset brings them back in step.

**Reset**

1. Refuse with `conflict` if `busy`.
2. Set `busy`, set `now = start`.
3. Emit `ClockReset { start }` and wait for settling.
4. Emit `ClockAdvanced { from: dataStart, to: start }` and wait for settling.
5. Clear `busy` and reply.

## Rules

- Time only moves forward between resets.
- Only one advance or reset runs at a time.
- The Clock never changes `now` for any reason other than these two commands.

## Errors

| Situation | Response |
|---|---|
| Advance or reset while busy | `409 conflict` |
| `to` not after `now`, after `end`, or unknown preset | `400 invalid_request` |
| Settling exceeds 30 seconds | `503 unavailable`; logged with the components still pending |

## Tests

- Advance moves `now` and emits exactly one `ClockAdvanced` with the right `from` and `to`.
- Advance to the past, to `now`, beyond `end`, or to an unknown preset is refused and emits nothing.
- A second advance during settling is refused.
- Reset emits `ClockReset`, then `ClockAdvanced(dataStart, start)`, in that order.
- The reply comes only after every component reports `pendingEvents = 0`.
