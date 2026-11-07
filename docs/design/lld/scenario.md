# Scenario

The demo week the [simulator](simulator.md) plays. It is code inside the simulator (`apps/simulator`), not data in the repository: scenario orders are written out by hand, normal orders are generated from a fixed seed, so every run sends the same records. The API database starts empty; everything below reaches it only through the [ingest endpoints](ingest.md#ingest-endpoints).

`make export-scenario` writes every record the simulator would send to `data/scenario/` for inspection. Those files are not committed.

## Index

- [Demo story](#demo-story)
- [Sweden](#sweden)
- [Denmark](#denmark)
- [Norway](#norway)
- [Supplier emails](#supplier-emails)
- [Invalid records](#invalid-records)
- [Normal orders](#normal-orders)
- [Expected results](#expected-results)

---

## Demo story

All times local (+01:00). Mon 16 to Fri 20 November is the demo week; orders are created in the days before.

| Time | What happens | Order |
|---|---|---|
| Mon 06:00 | Everything known before the demo has been sent; no problems yet | |
| Mon 07:45 | SE: supplier confirms the concrete mixer for Wednesday, the delivery day itself; it reaches the store at 10:00, after the 06:30 truck | 1001 |
| Mon 09:00 | SE: two invalid records arrive and are set aside | |
| Mon 09:10 and 10:30 | SE: two supplier emails arrive; AI reads them | 1006, 1007 |
| Mon 11:20 | SE: carrier reports a failed delivery | 1005 |
| Mon 18:30 | SE: picking has not started 12 hours before departure | 1003 |
| Tue 06:30 | SE: stock not reserved 24 hours before departure | 1002 |
| Tue 07:00 | SE: shipment not dispatched by the 07:00 cut-off | 1004 |
| Tue 10:40 | DK: carrier reports a failed delivery | 2002 |
| Tue 18:30 | NO: stock not reserved 36 hours before departure | 3001 |
| Fri 18:00 | All deliveries done; final KPIs | |

Order 2001 (DK) raises no alert; it is the order a customer asks about, answered from one timeline.

---

## Sweden

The full pilot: one order per rule, plus two for supplier emails.

| Order | Store | Customer | Promised | Lines | What happens |
|---|---|---|---|---|---|
| 1001 | SE-101 | Berglund Groundworks Ltd | Wed 18, 08-12 | Cement (store), rebar (warehouse), concrete mixer (supplier SUP-201) | Supplier confirms the mixer for Wed 18 on Mon 07:45; it reaches the store Wed 10:00, after the truck. **Supplier late**; the split sends it Thu 19 |
| 1002 | SE-102 | Karin Holm | Wed 18, 12-16 | Mineral wool (warehouse), wood screws (store) | Mineral wool reserved only on Tue 10:05. **Stock not reserved** from Tue 06:30 to 10:05 |
| 1003 | SE-103 | Dahl Carpentry Ltd | Tue 17, 08-12 | Plasterboard, timber studs (store) | Picking starts Mon 20:10. **Picking not started** from Mon 18:30 to 20:10 |
| 1004 | SE-104 | Strand Contractors Ltd | Tue 17, 08-12 | OSB board (warehouse) | Dispatched Tue 09:30. **Not dispatched** from Tue 07:00 to 09:30 |
| 1005 | SE-101 | Per Lund | Mon 16, 08-12 | Decking boards (warehouse) | Delivery fails Mon 11:20: nobody on site. **Delivery failed** |
| 1006 | SE-102 | Oak Property Services Ltd | Thu 19, 08-12 | Roof tiles (supplier SUP-202), timber studs (store) | No confirmation in purchasing; email-001 says Fri 20. **Supplier late** once a person approves |
| 1007 | SE-103 | Sara Nystrom | Fri 20, 12-16 | Windows (supplier SUP-203) | No confirmation in purchasing; email-002 says the windows ship early next week but gives no date, so it goes to **manual entry** and waits in the menu. The windows reach the store Tue 24, so Friday's truck leaves without them: **Not dispatched** Fri 07:00. If a person asks the supplier and enters Tue 24 on Monday, **Supplier late** is raised then instead, four days ahead |

---

## Denmark

Priority: manual processes. The demo shows staff answering a customer from one timeline instead of several systems, and a failed delivery handled from the same task list as in Sweden. Departure is 06:00 and the cut-off 06:30.

| Order | Store | Customer | Promised | Lines | What happens |
|---|---|---|---|---|---|
| 2001 | DK-201 | Hansen Builders ApS | Wed 18, 12-16 | Plasterboard (store), windows (supplier SUP-203) | Supplier confirms Tue 17, goods arrive Tue 11:00, delivered Wed 13:10. No flag; used for order lookup |
| 2002 | DK-202 | Mette Lund | Tue 17, 08-12 | Decking boards (warehouse) | Dispatched Tue 05:55; delivery fails Tue 10:40: site gate locked. **Delivery failed** |

---

## Norway

Priority: store operations. The demo shows a Norwegian store handling a stock problem exactly as a Swedish store does. Norway reserves stock 36 hours before departure (longer distances to the stores).

| Order | Store | Customer | Promised | Lines | What happens |
|---|---|---|---|---|---|
| 3001 | NO-301 | Berg Construction AS | Thu 19, 08-12 | OSB board (warehouse), cement (store) | OSB board reserved Tue 22:00. **Stock not reserved** from Tue 18:30 to 22:00 |

With the Swedish setting (24 hours), the deadline would be Wed 06:30 and no flag would be raised: the same rule, a different setting.

---

## Supplier emails

Sent to the API's supplier mailbox endpoint at their received time.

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

Two deliberately invalid Swedish records show the adapter setting bad data aside. Both carry the time Mon 16 09:00.

| System | Record | Reason |
|---|---|---|
| Warehouse | `stock_reserved` for order `9999`, which does not exist | `unknown_order` |
| Carrier | Event `returned_to_sender` for order 1101 | `unknown_event` |

---

## Normal orders

Orders that never trigger a rule, so problems appear among normal work.

| Country | Orders | Stores |
|---|---|---|
| SE | 1101 to 1110 | SE-101 to SE-104 |
| DK | 2101 to 2106 | DK-201, DK-202 |
| NO | 3101 to 3106 | NO-301, NO-302 |

Store, promised date (Mon 16 to Fri 20), window, 1 to 3 products and customer are picked from fixed lists with seed `20261116`. Times respect the settings of the order's country: stock reserved at least two days early, picking started the afternoon before, dispatched between departure and cut-off, supplier dates before the promise.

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
| 1007 | NOT_DISPATCHED (SUPPLIER_LATE first if a date is entered for email-002) | SHP-1007 | Fri 20 07:00 | never |
| 2001 | none | | | |
| 2002 | DELIVERY_FAILED | SHP-2002 | Tue 17 10:40 | never |
| 3001 | STOCK_NOT_RESERVED | 3001-1 | Tue 17 18:30 | Tue 17 22:00 |
| Normal orders | none | | | |

These results are checked by the simulator's end-to-end test, which plays the whole week into a test instance of the API.
