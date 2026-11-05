# Seed Data

The simulated source systems. Each system is one JSON file. They sit outside the system boundary: the app reads them as it would read exports from the real systems. A generator script writes the files from a fixed seed, so every run gives the same data, and the files are committed.

## Index

- [Files](#files)
- [Record shapes](#record-shapes)
- [Demo story](#demo-story)
- [Scenario orders](#scenario-orders)
- [Supplier emails](#supplier-emails)
- [Invalid records](#invalid-records)
- [Background orders](#background-orders)
- [Expected results](#expected-results)
- [Tests](#tests)

---

## Files

| System | File | Content |
|---|---|---|
| Order system | `migrations/seed/order-system.json` | Orders with customer and lines |
| Warehouse | `migrations/seed/warehouse.json` | Picking events per line |
| Purchasing | `migrations/seed/purchasing.json` | Purchase order events per supplier line |
| Carrier | `migrations/seed/carrier.json` | Shipment events per order |
| Supplier mailbox | `migrations/seed/supplier-emails/<emailId>.txt` | Plain text emails |
| Recorded AI answers | `migrations/seed/recorded-extractions.json` | Used when the AI is off or for tests |
| Expected results | `migrations/seed/expected-results.json` | Used by the tests only |

The files hold the **whole demo week**. Every record has a time `at`; the demo clock decides what is visible.

---

## Record shapes

The four systems use one simple shape, so the data flow stays easy to follow: **one order record, then events that point to it**.

**Order system**: one record per order.

```json
{
  "order_id": "1001",
  "store_id": "SE-101",
  "customer": { "customer_id": "C-1001", "name": "Berglund Groundworks Ltd", "type": "business", "phone": "070-174 06 05" },
  "created_at": "2026-11-13T10:15:00+01:00",
  "promised_date": "2026-11-18",
  "delivery_window": "08-12",
  "address": "14 Example Road, Uppsala",
  "lines": [
    { "line_no": 1, "sku": "10001", "description": "Cement 25 kg", "quantity": 50, "unit": "bag", "fulfilled_from": "store" },
    { "line_no": 3, "sku": "10003", "description": "Concrete mixer 140 L", "quantity": 1, "unit": "pcs", "fulfilled_from": "supplier", "supplier_id": "SUP-201" }
  ]
}
```

`fulfilled_from` is `store`, `warehouse` or `supplier`. `delivery_window` is `08-12` or `12-16`.

**Warehouse, purchasing, carrier**: one record per event.

```json
{ "order_id": "1001", "line_no": 1, "event": "stock_reserved", "at": "2026-11-13T10:20:00+01:00" }
```

| System | Events | Points to | Extra fields |
|---|---|---|---|
| Warehouse | `stock_reserved`, `pick_started`, `picked`, `packed` | A store or warehouse line | |
| Purchasing | `po_placed`, `supplier_confirmed`, `goods_received` | A supplier line | `confirmed_date` on `supplier_confirmed` |
| Carrier | `shipment_booked`, `dispatched`, `delivered`, `delivery_failed` | The order | `carrier`, `planned_departure` on `shipment_booked`; `reason` on `delivery_failed` |

---

## Demo story

All times local (+01:00). Mon 16 to Fri 20 November is the demo week; orders are created in the days before.

| Clock | What appears | Order |
|---|---|---|
| Mon 06:00 | Normal orders, no problems | |
| Mon 07:45 | Supplier confirms the concrete mixer for Thursday; delivery promised Wednesday | 1001 |
| Mon 09:10 and 10:30 | Two supplier emails arrive; AI reads them | 1006, 1007 |
| Mon 11:20 | Carrier reports a failed delivery: nobody on site | 1005 |
| Mon 18:30 | Picking has not started 12 hours before departure | 1003 |
| Tue 06:30 | Stock not reserved 24 hours before departure | 1002 |
| Tue 07:00 | Shipment not dispatched by the 07:00 cut-off | 1004 |
| Fri 18:00 | All deliveries done; final KPIs | |

---

## Scenario orders

One order per rule, plus two for the supplier emails.

| Order | Store | Customer | Promised | Lines | What happens |
|---|---|---|---|---|---|
| 1001 | SE-101 | Berglund Groundworks Ltd | Wed 18, 08-12 | Cement (store), rebar (warehouse), concrete mixer (supplier SUP-201) | Supplier confirms the mixer for Thu 19 on Mon 07:45. **Supplier late** |
| 1002 | SE-102 | Karin Holm | Wed 18, 12-16 | Mineral wool (warehouse), wood screws (store) | Mineral wool reserved only on Tue 10:05. **Stock not reserved** from Tue 06:30 to 10:05 |
| 1003 | SE-103 | Dahl Carpentry Ltd | Tue 17, 08-12 | Plasterboard, timber studs (store) | Picking starts Mon 20:10. **Picking not started** from Mon 18:30 to 20:10 |
| 1004 | SE-104 | Strand Contractors Ltd | Tue 17, 08-12 | OSB board (warehouse) | Dispatched Tue 09:30. **Not dispatched** from Tue 07:00 to 09:30 |
| 1005 | SE-101 | Per Lund | Mon 16, 08-12 | Decking boards (warehouse) | Delivery fails Mon 11:20. **Delivery failed** |
| 1006 | SE-102 | Oak Property Services Ltd | Thu 19, 08-12 | Roof tiles (supplier SUP-202), timber studs (store) | No confirmation in purchasing; email-001 says Fri 20. **Supplier late** once a person approves |
| 1007 | SE-103 | Sara Nystrom | Fri 20, 12-16 | Windows (supplier SUP-203) | No confirmation in purchasing; email-002 gives no date. Goes to **manual entry**; no flag |

Exact times for every event are in the generator (`migrations/seed/generate_seed.py`, run with `make generate-seed`) and the committed files. `make seed` applies the migrations and loads these files into the shared order database through the adapter.

---

## Supplier emails

**email-001** (order 1006, late)

```
From: anna@roofform.example
Date: 2026-11-16T09:10:00+01:00
Subject: Your order PO-1006-1

Thank you for your order (your reference PO-1006-1). Unfortunately we are delayed at the factory,
so the 400 roof tiles will reach your store on Friday 20 November in the morning.
```

**email-002** (order 1007, no clear date)

```
From: sales@nordicwindow.example
Date: 2026-11-16T10:30:00+01:00
Subject: Your order PO-1007-1

Regarding your order PO-1007-1 (4 windows 120x120): production is running
behind. We expect to ship early next week and will confirm the exact date
as soon as we can.
```

---

## Invalid records

Two deliberately invalid records show the adapter setting bad data aside. Both carry the time Mon 16 09:00.

| System | Record | Reason |
|---|---|---|
| Warehouse | `stock_reserved` for order `9999`, which does not exist | `unknown_order` |
| Carrier | Event `returned_to_sender` for order 1101 | `unknown_event` |

---

## Background orders

10 normal orders, 1101 to 1110, generated from seed `20261116` so that they never trigger a rule. Store, promised date (Mon 16 to Fri 20), window, 1 to 3 products and customer are picked at random from fixed lists. Their times always respect the rules: stock reserved at least a day early, picking started the afternoon before, dispatched before 07:00, supplier dates before the promise.

---

## Expected results

| Order | Rule | Target | Raised | Cleared |
|---|---|---|---|---|
| 1001 | SUPPLIER_LATE | 1001-3 | Mon 16 07:45 | never |
| 1002 | STOCK_NOT_RESERVED | 1002-1 | Tue 17 06:30 | Tue 17 10:05 |
| 1003 | PICK_NOT_STARTED | 1003-1 and 1003-2 | Mon 16 18:30 | Mon 16 20:10 |
| 1004 | NOT_DISPATCHED | SHP-1004 | Tue 17 07:00 | Tue 17 09:30 |
| 1005 | DELIVERY_FAILED | SHP-1005 | Mon 16 11:20 | never |
| 1006 | SUPPLIER_LATE | 1006-1 | when email-001 is approved | never |
| 1007 | none; email-002 needs manual entry | | | |
| 1101–1110 | none | | | |

---

## Tests

- The committed files equal the generator output.
- Every order line has events only in the system that serves it.
- Every order has one `shipment_booked` event.
- Background orders raise no flags.
