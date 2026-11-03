# Fulfilment Control Layer

## Problem

Company A is a leading Danish construction retailer with hundreds of stores across Denmark, Norway and Sweden, serving construction businesses and individual consumers. Each country built its own systems and manual processes, which led to four connected challenges: manual processes, inconsistent operations, delivery and fulfilment problems, and fragmented systems.

The four challenges end in one place: the delivery. Order, stock, purchasing and transport data sit in separate systems, so no one sees the whole order. Late or incomplete deliveries are discovered too late, usually when the truck arrives. Construction crews stop work when a part is missing, staff search several systems to answer "where is my order?", and management cannot compare delivery performance across stores and countries.

## Solution

A read-only control layer on top of each country's existing systems. It does three things no single system can do today:

- **Join:** one timeline per order, across all systems.
- **Check:** each order line against the date promised to the customer, using clear rules.
- **Act:** a task for the store with the reason and a suggested fix, and an early update to the customer.

```mermaid
flowchart LR
    subgraph Country["Each country: existing systems, unchanged"]
        ERP[Order system]
        INV[Stock and warehouse]
        PUR[Purchasing and suppliers]
        TRA[Transport and carriers]
    end
    ERP --> AD[Country adapter]
    INV --> AD
    PUR --> AD
    TRA --> AD
    AD --> CM[Shared order model]
    CM --> RE[Risk check]
    RE --> EQ[Task list for each store]
    RE --> CN[Early updates to customers]
    CM --> SL[Order lookup for staff]
    CM --> KP[KPI view for management]
```

- **One strategic solution:** the order model, risk rules and screens are the same in every market.
- **Not one identical implementation:** each country has its own adapter; cut-off times, delivery windows, language and channels are settings, not new code.
- **AI assists, rules decide:** every alert comes from a rule. AI is used only where rules fall short, such as reading supplier emails and PDFs, and anything it is unsure about goes to a person.

The MVP starts in Sweden, where fulfilment hurts most, as a read-only pilot that never writes back into existing systems. Denmark and Norway follow with their own adapters.
