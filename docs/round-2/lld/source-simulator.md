# Source Simulator

Plays the Swedish source systems and the supplier mailbox. It sits outside the system boundary: the layer reads it exactly as it would read the real systems. Each source answers in its own format and shows only what that system would show at the requested time.

## Index

- [Responsibilities](#responsibilities)
- [API](#api)
- [Serving rules](#serving-rules)
- [Source formats](#source-formats)
- [Dataset](#dataset)
- [Scenario orders](#scenario-orders)
- [Supplier mails](#supplier-mails)
- [Invalid records](#invalid-records)
- [Background orders](#background-orders)
- [Expected results](#expected-results)
- [Tests](#tests)

---

## Responsibilities

- Generate the demo dataset from a fixed seed at start-up. Same seed, same dataset.
- Serve each source in its own format, limited to what was known at the requested time.
- Publish the expected results of every scenario for the tests.

It holds no state that changes during the demo, so it needs no reset.

---

## API

| Method | Path | Query | Format | Result |
|---|---|---|---|---|
| GET | `/se/order-system/orders` | `asOf` | JSON | Orders created at or before `asOf` |
| GET | `/se/order-system/customers` | `asOf` | JSON | Customers of those orders |
| GET | `/se/warehouse/picking.csv` | `asOf` | CSV | Picking export as it looked at `asOf` |
| GET | `/se/purchasing/purchase-orders` | `asOf` | JSON | Purchase orders as they looked at `asOf` |
| GET | `/se/carrier/events` | `since`, `until` | NDJSON | Carrier events in `(since, until]` |
| GET | `/se/supplier-mail` | `since`, `until` | JSON | Mail ids and receive times in `(since, until]` |
| GET | `/se/supplier-mail/{mailId}` | | text | Raw mail |
| GET | `/se/expected-results` | | JSON | [Expected results](#expected-results), for tests only |

---

## Serving rules

Three styles, because real systems expose data differently:

| Source | Style | What `asOf` or the interval changes |
|---|---|---|
| Order system | Full snapshot | Only orders with `skapad` at or before `asOf` |
| Warehouse | Snapshot with blank future | Rows of visible orders; any step time after `asOf` is served blank |
| Purchasing | Snapshot with history | Purchase orders with `bestalld` at or before `asOf`; only confirmations with `mottagen` at or before `asOf`; `inleverans` served as null if after `asOf` |
| Carrier | Change feed | Events with `tid` in `(since, until]` |
| Supplier mailbox | Change feed | Mails with receive time in `(since, until]` |

Every invalid record has a "visible from" time and is served from then on, like any other record.

---

## Source formats

**Order system, `orders`** (JSON array)

```json
{
  "ordernr": "1001",
  "kundnr": "K-1001",
  "kundtyp": "FORETAG",
  "butik": "SE-101",
  "skapad": "2026-11-13T10:15:00+01:00",
  "leveransdatum": "2026-11-18",
  "leveransfonster": "08-12",
  "leveransadress": "Exempelvägen 14, Uppsala",
  "rader": [
    { "radnr": 1, "artikelnr": "10001", "benamning": "Cement 25 kg", "antal": 50, "enhet": "säck", "kalla": "BUTIK", "plats": "SE-101" }
  ]
}
```

| Field | Values |
|---|---|
| `kundtyp` | `FORETAG`, `PRIVAT` |
| `leveransfonster` | `08-12`, `12-16` |
| `kalla` | `BUTIK`, `CENTRALLAGER`, `LEVERANTOR` |
| `plats` | Store id, `CL-01`, or supplier id |

**Order system, `customers`** (JSON array): `kundnr`, `namn`, `kundtyp`, `mobil`, `sprak`.

**Warehouse, `picking.csv`**

```
ordernr;radnr;lager;reserverad;plock_start;plockad;packad
1001;1;SE-101;2026-11-13 10:20;2026-11-16 06:50;2026-11-16 07:10;2026-11-16 07:25
1001;2;CL-01;2026-11-13 14:00;;;
```

Semicolon separated, header row, local time without offset, empty cell means the step is not done. One row per store or warehouse line.

**Purchasing, `purchase-orders`** (JSON array)

```json
{
  "inkopsordernr": "PO-1001-3",
  "leverantor": "LEV-201",
  "ordernr": "1001",
  "radnr": 3,
  "bestalld": "2026-11-13T10:30:00+01:00",
  "bekraftelser": [
    { "mottagen": "2026-11-16T07:45:00+01:00", "leveransdatum": "2026-11-19" }
  ],
  "inleverans": null
}
```

One purchase order per supplier line.

**Carrier, `events`** (NDJSON, one object per line)

```
{"sandningsid":"SHP-1001","ordernr":"1001","transportor":"Nordfrakt","kod":"BKD","tid":"2026-11-13T10:40:00+01:00","planerad_avgang":"2026-11-18T06:30:00+01:00"}
{"sandningsid":"SHP-1001","ordernr":"1001","transportor":"Nordfrakt","kod":"DSP","tid":"2026-11-18T06:40:00+01:00"}
```

| `kod` | Meaning | Extra field |
|---|---|---|
| `BKD` | Booked | `planerad_avgang` |
| `DSP` | Dispatched | |
| `DLV` | Delivered | |
| `FLD` | Failed | `orsak` |

**Supplier mailbox**: list entries `{ mailId, receivedAt }`; raw mail as plain text:

```
From: anna@takform.example
To: inkop@company-a.example
Date: 2026-11-16T09:10:00+01:00
Subject: Ang. er beställning PO-1006-1

<body>
```

---

## Dataset

| Item | Content |
|---|---|
| Seed | `20261116` |
| Stores | SE-101 to SE-104, see [market settings](shared.md#market-settings) |
| Central warehouse | `CL-01` |
| Suppliers | LEV-201 to LEV-203, see [market settings](shared.md#market-settings) |
| Carriers | Nordfrakt, Väglast |
| Orders | 8 scenario orders (1001 to 1008) and 40 background orders (1101 to 1140) |

**Products**

| SKU | Name | Unit | Source | Quantity range |
|---|---|---|---|---|
| 10001 | Cement 25 kg | säck | Store | 10–60 |
| 10002 | Armeringsjärn 12 mm 6 m | st | Warehouse | 10–40 |
| 10003 | Betongblandare 140 L | st | Supplier LEV-201 | 1 |
| 10004 | Gipsskiva 13 mm 120x250 | st | Store | 10–60 |
| 10005 | Regel 45x95 3,6 m | st | Store | 20–80 |
| 10006 | Mineralull 95 mm | paket | Warehouse | 4–20 |
| 10007 | OSB-skiva 12 mm | st | Warehouse | 10–40 |
| 10008 | Takpanna betong | st | Supplier LEV-202 | 200–600 |
| 10009 | Fönster 12x12 | st | Supplier LEV-203 | 1–6 |
| 10010 | Träskruv 5x80 500 st | ask | Store | 1–6 |
| 10011 | Kakelfix 15 kg | säck | Store | 2–10 |
| 10012 | Trall tryckimpregnerad 28x120 | st | Warehouse | 20–80 |
| 10013 | Ytterdörr 10x21 | st | Supplier LEV-203 | 1–2 |
| 10014 | Byggplast 0,2 mm | rulle | Store | 1–4 |

**Customer phones** are assigned in order of first appearance from 070-174 06 05 upwards. Customer language is `sv`.

**Ids**: purchase order `PO-<ordernr>-<radnr>`; shipment `SHP-<ordernr>`.

---

## Scenario orders

All times local, +01:00. Days: Wed 11 to Sun 15 are the week before the demo; Mon 16 to Sun 22 is the demo week.

### 1001: supplier late (Round 1 worked example)

| Item | Value |
|---|---|
| Store, customer | SE-101; K-1001 Berglund Mark & Betong AB, FORETAG |
| Created, promised, window | Fri 13 10:15; Wed 18; 08-12 |
| Address | Exempelvägen 14, Uppsala |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 1 | 10001 Cement | 50 | BUTIK SE-101 | Fri 13 10:20 | Mon 16 06:50 | Mon 16 07:10 | Mon 16 07:25 |
| 2 | 10002 Armeringsjärn | 20 | CENTRALLAGER CL-01 | Fri 13 14:00 | Tue 17 13:00 | Tue 17 13:40 | Tue 17 14:00 |

| Line | Product | Qty | Supplier | Ordered | Confirmations | Goods received |
|---|---|---|---|---|---|---|
| 3 | 10003 Betongblandare | 1 | LEV-201 | Fri 13 10:30 | received Mon 16 07:45, date Thu 19 | Thu 19 10:00 |

Shipment SHP-1001, Nordfrakt: booked Fri 13 10:40; dispatched Wed 18 06:40; delivered Wed 18 09:15.

### 1002: stock not reserved

| Item | Value |
|---|---|
| Store, customer | SE-102; K-1002 Karin Holm, PRIVAT |
| Created, promised, window | Fri 13 16:00; Wed 18; 12-16 |
| Address | Provgatan 3, Västerås |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 1 | 10006 Mineralull | 12 | CENTRALLAGER CL-01 | Tue 17 10:05 | Tue 17 14:00 | Tue 17 14:45 | Tue 17 15:00 |
| 2 | 10010 Träskruv | 2 | BUTIK SE-102 | Fri 13 16:05 | Tue 17 16:00 | Tue 17 16:20 | Tue 17 16:30 |

Shipment SHP-1002, Väglast: booked Fri 13 16:10; dispatched Wed 18 06:45; delivered Wed 18 13:20.

### 1003: picking not started

| Item | Value |
|---|---|
| Store, customer | SE-103; K-1003 Dahl Snickeri AB, FORETAG |
| Created, promised, window | Thu 12 11:00; Tue 17; 08-12 |
| Address | Testallén 22, Örebro |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 1 | 10004 Gipsskiva | 40 | BUTIK SE-103 | Thu 12 11:05 | Mon 16 20:10 | Mon 16 21:00 | Mon 16 21:15 |
| 2 | 10005 Regel | 60 | BUTIK SE-103 | Thu 12 11:05 | Mon 16 20:10 | Mon 16 21:10 | Mon 16 21:20 |

Shipment SHP-1003, Nordfrakt: booked Thu 12 11:10; dispatched Tue 17 06:50; delivered Tue 17 08:40.

### 1004: not dispatched

| Item | Value |
|---|---|
| Store, customer | SE-104; K-1004 Strand Entreprenad AB, FORETAG |
| Created, promised, window | Thu 12 09:00; Tue 17; 08-12 |
| Address | Fiktivgatan 8, Norrköping |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 1 | 10007 OSB-skiva | 24 | CENTRALLAGER CL-01 | Fri 13 09:00 | Mon 16 15:00 | Mon 16 15:50 | Mon 16 16:10 |

Shipment SHP-1004, Väglast: booked Thu 12 09:10; dispatched Tue 17 09:30; delivered Tue 17 12:40.

### 1005: delivery failed

| Item | Value |
|---|---|
| Store, customer | SE-101; K-1005 Per Lund, PRIVAT |
| Created, promised, window | Wed 11 14:00; Mon 16; 08-12 |
| Address | Påhittade gränd 5, Uppsala |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 1 | 10012 Trall | 30 | CENTRALLAGER CL-01 | Thu 12 09:00 | Sun 15 14:00 | Sun 15 14:50 | Sun 15 15:10 |

Shipment SHP-1005, Nordfrakt: booked Wed 11 14:10; dispatched Mon 16 06:35; failed Mon 16 11:20, `orsak` "Ingen mottagare på plats".

### 1006: supplier late, from email

| Item | Value |
|---|---|
| Store, customer | SE-102; K-1006 Ek Fastighetsservice AB, FORETAG |
| Created, promised, window | Fri 13 08:00; Thu 19; 08-12 |
| Address | Exempelvägen 31, Västerås |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 2 | 10005 Regel | 30 | BUTIK SE-102 | Fri 13 08:05 | Wed 18 15:00 | Wed 18 15:40 | Wed 18 15:55 |

| Line | Product | Qty | Supplier | Ordered | Confirmations | Goods received |
|---|---|---|---|---|---|---|
| 1 | 10008 Takpanna | 400 | LEV-202 | Fri 13 08:20 | none in purchasing | Fri 20 10:00 |

Shipment SHP-1006, Väglast: booked Fri 13 08:30; dispatched Thu 19 06:40; delivered Thu 19 10:00. Mail `mail-002`.

### 1007: review needed

| Item | Value |
|---|---|
| Store, customer | SE-103; K-1007 Sara Nyström, PRIVAT |
| Created, promised, window | Sat 14 12:00; Fri 20; 12-16 |
| Address | Provgatan 17, Örebro |

| Line | Product | Qty | Supplier | Ordered | Confirmations | Goods received |
|---|---|---|---|---|---|---|
| 1 | 10009 Fönster | 4 | LEV-203 | Sat 14 12:15 | none in purchasing | Thu 19 15:00 |

Shipment SHP-1007, Nordfrakt: booked Sat 14 12:20; dispatched Fri 20 06:45; delivered Fri 20 13:30. Mail `mail-003`.

### 1008: on time, from email

| Item | Value |
|---|---|
| Store, customer | SE-104; K-1008 Falk Bygg AB, FORETAG |
| Created, promised, window | Thu 12 13:00; Thu 19; 12-16 |
| Address | Testallén 4, Norrköping |

| Line | Product | Qty | Source | Reserved | Pick start | Picked | Packed |
|---|---|---|---|---|---|---|---|
| 2 | 10001 Cement | 20 | BUTIK SE-104 | Thu 12 13:05 | Wed 18 14:00 | Wed 18 14:30 | Wed 18 14:45 |

| Line | Product | Qty | Supplier | Ordered | Confirmations | Goods received |
|---|---|---|---|---|---|---|
| 1 | 10003 Betongblandare | 1 | LEV-201 | Thu 12 13:20 | none in purchasing | Wed 18 11:00 |

Shipment SHP-1008, Väglast: booked Thu 12 13:30; dispatched Thu 19 06:45; delivered Thu 19 13:10. Mail `mail-001`.

---

## Supplier mails

**mail-001**: structured, Swedish, on time (order 1008)

```
From: order@mixtek.example
To: inkop@company-a.example
Date: 2026-11-16T08:30:00+01:00
Subject: Orderbekräftelse PO-1008-1

Hej,

Vi bekräftar er beställning PO-1008-1.

Artikel: 10003 Betongblandare 140 L
Antal: 1 st
Leveransdatum: 2026-11-18

Med vänliga hälsningar
Mixtek Maskin AB, Orderavdelningen
```

**mail-002**: prose, Swedish, late (order 1006)

```
From: anna@takform.example
To: inkop@company-a.example
Date: 2026-11-16T09:10:00+01:00
Subject: Ang. er beställning PO-1006-1

Hej!

Tack för beställningen (er ref PO-1006-1). Tyvärr är vi försenade från fabrik,
så de 400 takpannorna kommer fram till er butik fredag 20/11 på förmiddagen.

Vi beklagar förseningen.

Hälsningar
Anna på Takform
```

**mail-003**: English, no date (order 1007)

```
From: sales@nordicwindow.example
To: inkop@company-a.example
Date: 2026-11-16T10:30:00+01:00
Subject: Your order PO-1007-1

Hello,

Regarding your order PO-1007-1 (4 windows 12x12): production is running
behind. We expect to ship early next week and will confirm the exact date
as soon as we can.

Best regards,
Nordic Window Supply
```

---

## Invalid records

Two deliberately invalid records show the adapter setting bad data aside. Both are visible from Mon 16 09:00.

| Source | Record | Expected quarantine reason |
|---|---|---|
| Warehouse | Row `9999;1;CL-01;2026-11-16 09:00;;;` | `unknown_order` |
| Carrier | Event for `SHP-1101` with `kod` `RTN`, `tid` Mon 16 09:00 | `unknown_code` |

---

## Background orders

40 orders, 1101 to 1140, generated from the seed so they never trigger a rule.

| Item | Rule |
|---|---|
| Customers | Pool of 24 customers, K-2001 to K-2024; 14 FORETAG, 10 PRIVAT; names combined from fixed fictional first names, last names and company suffixes |
| Store | Uniform over the four stores |
| Promised date | Uniform over Mon 16 to Fri 20 |
| Window | Uniform over 08-12 and 12-16 |
| Created | 3 to 5 days before the promised date, at one of 08:15, 09:40, 11:05, 13:30, 15:20 |
| Address | Fictional street from a fixed list, number 1 to 60, store city |
| Lines | 1 to 4 distinct products; quantity uniform in the product's range |

**Times per line** (`P` = promised date, `C` = created time):

| Source | Step | Time |
|---|---|---|
| Store | Reserved | `C` + 5 minutes |
| Warehouse | Reserved | Day after `C`, 09:00 |
| Store, warehouse | Pick start | `P` − 1 day, at one of 15:00, 15:30, 16:00, 16:30, 17:00 |
| Store, warehouse | Picked, packed | Pick start + 40 minutes, + 55 minutes |
| Supplier | Ordered | `C` + 20 minutes |
| Supplier | Confirmation | Received day after `C`, 10:00; date `P` − 1 or `P` − 2 days |
| Supplier | Goods received | Confirmed date, 11:00 |

**Shipment**: booked `C` + 10 minutes; dispatched `P` at one of 06:35, 06:40, 06:45, 06:50, 06:55; delivered `P` at window start + 30 to 210 minutes, rounded to 5 minutes; carrier alternates by order number.

These times respect every rule: reserved at least 24 hours before departure, picking started before 18:30 the day before, dispatched before 07:00, supplier date before the promised date.

---

## Expected results

Served by `/se/expected-results` and used as the oracle by the scenario tests.

| Order | Kind | Rule | Target | Raised | Cleared |
|---|---|---|---|---|---|
| 1001 | flag | SUPPLIER_LATE | 1001-3 | Mon 16 07:45 | never |
| 1002 | flag | STOCK_NOT_RESERVED | 1002-1 | Tue 17 06:30 | Tue 17 10:05 |
| 1003 | flag | PICK_NOT_STARTED | 1003-1 | Mon 16 18:30 | Mon 16 20:10 |
| 1003 | flag | PICK_NOT_STARTED | 1003-2 | Mon 16 18:30 | Mon 16 20:10 |
| 1004 | flag | NOT_DISPATCHED | SHP-1004 | Tue 17 07:00 | Tue 17 09:30 |
| 1005 | flag | DELIVERY_FAILED | SHP-1005 | Mon 16 11:20 | never |
| 1006 | flag after review | SUPPLIER_LATE | 1006-1 | at approval of mail-002 | never |
| 1007 | review needed | | mail-003 | | |
| 1008 | no flag after review | | mail-001 | | |
| 1101–1140 | no flag | | | | |

Quarantine expected: the two [invalid records](#invalid-records).

---

## Tests

- Two generations with the same seed give byte-identical responses for every endpoint.
- Every order line has exactly one record in the warehouse (store and warehouse lines) or in purchasing (supplier lines).
- Every order has one `BKD` event.
- `asOf` before an order's creation hides the order, its picking rows and its purchase orders.
- A step time after `asOf` is served blank; a confirmation received after `asOf` is not served.
- The carrier feed for `(a, b]` and `(b, c]` together equals the feed for `(a, c]`.
- Background orders satisfy every rule threshold in [Background orders](#background-orders).
