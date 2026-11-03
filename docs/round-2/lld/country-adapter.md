# Country Adapter (Sweden)

Reads the Swedish source systems and translates them into the [shared order model](shared.md#shared-order-model). It is the only component that knows Swedish field names, codes and time formats. A new country gets a new adapter; nothing after the adapter changes.

## Index

- [Interfaces](#interfaces)
- [Data owned](#data-owned)
- [Processing](#processing)
- [Change detection](#change-detection)
- [Mapping](#mapping)
- [Validation](#validation)
- [Output](#output)
- [Errors](#errors)
- [Tests](#tests)

---

## Interfaces

**Consumes**

| Event | Action |
|---|---|
| `ClockAdvanced(from, to)` | Read every source for the interval and emit the new facts |
| `ClockReset` | Delete all owned data |

**Produces**: `SourceFactsIngested`, one per `ClockAdvanced` that found anything new.

**Calls**: the [Source simulator](source-simulator.md#api) endpoints.

**API**

| Method | Path | Result |
|---|---|---|
| GET | `/adapter/se/status` | Per source: last read time, records read, records accepted, records quarantined |
| GET | `/adapter/se/quarantine` | Quarantined records with source, record key, reason and time |
| GET | `/internal/status` | `{ pendingEvents, processedEvents }` |

Example status:

```json
{
  "sources": [
    { "source": "warehouse", "lastReadAt": "2026-11-16T12:00:00+01:00", "read": 112, "accepted": 111, "quarantined": 1 }
  ]
}
```

---

## Data owned

**read_position**

| Field | Type | Key |
|---|---|---|
| `source` | `order`, `customer`, `warehouse`, `purchasing`, `carrier` | primary |
| `lastReadAt` | Timestamp | |
| `read`, `accepted`, `quarantined` | integer | |

**seen_order**: orders already emitted.

| Field | Type | Key |
|---|---|---|
| `orderId` | string | primary |

**seen_picking_step**: warehouse steps already emitted.

| Field | Type | Key |
|---|---|---|
| `orderId`, `lineNo`, `step` | string, integer, `reserverad` / `plock_start` / `plockad` / `packad` | primary (all three) |

**seen_purchase_fact**: purchasing facts already emitted.

| Field | Type | Key |
|---|---|---|
| `purchaseOrderId`, `fact`, `factTime` | string, `bestalld` / `bekraftelse` / `inleverans`, Timestamp | primary (all three) |

**quarantine**

| Field | Type |
|---|---|
| `source` | string |
| `recordKey` | string, for example `9999;1` |
| `reason` | code from [Validation](#validation) |
| `raw` | the record as received |
| `quarantinedAt` | Timestamp (Clock time) |

All tables are deleted on `ClockReset`.

---

## Processing

On every `ClockAdvanced(from, to)`:

```mermaid
flowchart TB
    A["ClockAdvanced(from, to)"] --> B["1. Read order system<br/>and customers as of to"]
    B --> C["2. Read warehouse<br/>and purchasing as of to"]
    C --> D["3. Read carrier events<br/>in (from, to]"]
    D --> E["4. Keep only facts<br/>not seen before"]
    E --> F["5. Map to shared model"]
    F --> G{"6. Valid?"}
    G -- no --> H[Quarantine]
    G -- yes --> I["7. Collect in batch"]
    I --> J{"Batch empty?"}
    J -- no --> K["8. Emit SourceFactsIngested,<br/>mark facts as seen"]
    J -- yes --> L[Done]
    K --> L
```

1. Orders are read first, so warehouse, purchasing and carrier records can be checked against them.
2. Validation uses the orders known in this batch and in `seen_order`.
3. Facts are marked as seen only after the event is published. If publishing fails, the same facts are found again on the next advance.
4. `read_position.lastReadAt` is set to `to` for every source that answered.

---

## Change detection

| Source | Style | A new fact is |
|---|---|---|
| Order system | Snapshot | An order id not in `seen_order` |
| Warehouse | Snapshot with blank future | A non-empty step cell whose `(orderId, lineNo, step)` is not in `seen_picking_step` |
| Purchasing | Snapshot with history | `bestalld`, a confirmation or `inleverans` whose `(purchaseOrderId, fact, factTime)` is not in `seen_purchase_fact` |
| Carrier | Change feed | Every event in the interval |

Orders are treated as immutable after creation in the MVP. A changed order in a later snapshot is ignored and logged.

---

## Mapping

**Order system**

| Source | Shared model |
|---|---|
| `ordernr` | `orderId` |
| `kundnr` | `customerId` |
| `kundtyp` `FORETAG` / `PRIVAT` | `customerType` `B2B` / `B2C` |
| `butik` | `storeId` |
| `skapad` | `createdAt`; event `order_created` with `occurredAt = knownAt = skapad` |
| `leveransdatum` | `promisedDate` |
| `leveransfonster` `08-12` / `12-16` | `deliveryWindow` `{08:00, 12:00}` / `{12:00, 16:00}` |
| `leveransadress` | `deliveryAddress` |
| `country` | `SE` (fixed for this adapter) |
| `rader[].radnr` | `lineNo`; `lineId = <ordernr>-<radnr>` |
| `rader[].artikelnr`, `benamning`, `antal`, `enhet` | `sku`, `description`, `quantity`, `unit` |
| `rader[].kalla` `BUTIK` | `source = store`, `storeId = plats` |
| `rader[].kalla` `CENTRALLAGER` | `source = warehouse`, `warehouseId = plats` |
| `rader[].kalla` `LEVERANTOR` | `source = supplier`, `supplierId = plats`, `purchaseOrderId = PO-<ordernr>-<radnr>` |

**Customers**: `kundnr` to `customerId`, `namn` to `name`, `kundtyp` to `type` (as above), `mobil` to `phone`, `sprak` to `language`.

**Warehouse**: each step cell becomes one event on line `<ordernr>-<radnr>`.

| Column | Event |
|---|---|
| `reserverad` | `stock_reserved` |
| `plock_start` | `pick_started` |
| `plockad` | `picked` |
| `packad` | `packed` |

Local time `YYYY-MM-DD HH:MM` becomes `YYYY-MM-DDTHH:MM:00+01:00` using the market time zone. `occurredAt = knownAt` = that time.

**Purchasing**

| Source | Event | Times |
|---|---|---|
| `bestalld` | `po_placed` | `occurredAt = knownAt = bestalld` |
| each `bekraftelser[]` entry | `supplier_confirmed`, `confirmedDate = leveransdatum` | `occurredAt = knownAt = mottagen` |
| `inleverans` | `goods_received` | `occurredAt = knownAt = inleverans` |

**Carrier**

| `kod` | Result | Times |
|---|---|---|
| `BKD` | `Shipment { shipmentId = sandningsid, carrier = transportor, plannedDeparture = planerad_avgang, dispatchCutoff = promised date + 07:00 }` and event `shipment_booked` | `tid` |
| `DSP` | `dispatched` | `tid` |
| `DLV` | `delivered` | `tid` |
| `FLD` | `delivery_failed`, `reason = orsak` | `tid` |

**Event ids**: `evt-` + hash of `(source, recordKey, type, occurredAt)`, where `recordKey` is `ordernr`, `ordernr;radnr`, `inkopsordernr` or `sandningsid`.

**Why `knownAt` is the source time**: it makes rule results independent of how the clock is advanced. The time the adapter actually read the fact is kept separately as `lastReadAt` for monitoring data freshness.

---

## Validation

A record that fails any check is quarantined; the others in the same read continue.

| Code | Condition |
|---|---|
| `unknown_order` | Warehouse row, purchase order or carrier event refers to an order that does not exist |
| `unknown_line` | Warehouse row or purchase order refers to a line number not on the order |
| `source_mismatch` | Warehouse row for a supplier line, or purchase order for a store or warehouse line |
| `invalid_time` | A date or time cannot be parsed |
| `unknown_code` | `kundtyp`, `kalla`, `leveransfonster` or carrier `kod` not in the mapping |
| `missing_field` | A required field is absent or empty |

Each quarantined record is logged once and counted in `read_position.quarantined`. The same record found again on a later read is not quarantined twice.

---

## Output

`SourceFactsIngested` payload:

| Field | Content |
|---|---|
| `batchId` | `se-` + `to` of the advance |
| `orders[]` | New orders with their lines |
| `customers[]` | Customers of new orders |
| `shipments[]` | New shipments from `BKD` events |
| `events[]` | New timeline events, sorted by `knownAt` |

`orderKey` in the envelope is null because the batch covers several orders; the timeline handles the batch as one unit.

---

## Errors

| Situation | Behaviour |
|---|---|
| One source does not answer | Skip it for this advance; its `lastReadAt` stays; the other sources continue; logged |
| Carrier feed missed for an interval | Next advance reads `(lastReadAt of carrier, to]` instead of `(from, to]`, so no event is lost |
| Record invalid | Quarantined, see [Validation](#validation) |
| Publishing fails | Nothing is marked as seen; the next advance finds the same facts |

---

## Tests

- Each row of every [mapping](#mapping) table, with one source record per case.
- Each [validation](#validation) code, including the two seeded invalid records.
- Warehouse local time converts to the right offset.
- A step cell that turns from blank to filled produces one event; reading the same snapshot again produces none.
- A second purchasing confirmation produces a second `supplier_confirmed` event.
- Advancing Monday 06:00 to 12:00 in one step and in six one-hour steps produces the same set of events with the same ids.
- A source that fails once is read for the full missed interval on the next advance.
