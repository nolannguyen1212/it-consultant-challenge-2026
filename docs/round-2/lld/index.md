# Round 2: Low-Level Design

Low-level design of every component in `../hld.md`. Each document defines what the component owns, the events it consumes and produces, its API, its processing steps, its error handling and its tests, precisely enough to build it. All documents are language and framework neutral.

## Reading order

1. [Shared conventions](shared.md): time, identifiers, events, APIs, the shared order model and market settings. Every other document relies on it.
2. Demo support
   - [Clock](clock.md)
   - [Source simulator](source-simulator.md)
3. Join
   - [Country adapter (Sweden)](country-adapter.md)
   - [Supplier mail reader](supplier-mail-reader.md)
   - [Order timeline](order-timeline.md)
4. Check
   - [Risk engine](risk-engine.md)
5. Act
   - [Task service](task-service.md)
   - [Notification service](notification-service.md)
6. Screens
   - [KPI view](kpi-view.md)
   - [Web app and API gateway](web-app.md)

## Components at a glance

| Component | Key | Consumes | Produces | Owns |
|---|---|---|---|---|
| Clock | `clock` | | `ClockAdvanced`, `ClockReset` | Current demo time |
| Source simulator | `simulator` | | Source data on request | Seed dataset |
| Country adapter (Sweden) | `adapter-se` | `ClockAdvanced`, `ClockReset` | `SourceFactsIngested` | Read positions, last seen state, quarantine |
| Supplier mail reader | `mail-reader` | `ClockAdvanced`, `ClockReset` | `SupplierConfirmationApproved` | Mails, extractions, reviews |
| Order timeline | `timeline` | `SourceFactsIngested`, `SupplierConfirmationApproved`, `ClockReset` | `TimelineUpdated` | Orders, lines, shipments, customers, events |
| Risk engine | `risk` | `TimelineUpdated`, `ClockAdvanced`, `ClockReset` | `RiskFlagRaised`, `RiskFlagCleared` | Flags, deadlines |
| Task service | `tasks` | `RiskFlagRaised`, `RiskFlagCleared`, `ClockReset` | `PlanConfirmed` | Tasks, plans, history |
| Notification service | `notify` | `PlanConfirmed`, `ClockReset` | | Messages |
| KPI view | `kpi` | | | Nothing |
| Web app and API gateway | `web` | | Commands to other components | Nothing |

## Event flow

```mermaid
flowchart LR
    CLK[Clock]
    ADP[Country adapter]
    MR[Supplier mail reader]
    TL[Order timeline]
    RE[Risk engine]
    TS[Task service]
    NS[Notification service]

    CLK -- ClockAdvanced --> ADP
    CLK -- ClockAdvanced --> MR
    CLK -- ClockAdvanced --> RE
    ADP -- SourceFactsIngested --> TL
    MR -- SupplierConfirmationApproved --> TL
    TL -- TimelineUpdated --> RE
    RE -- "RiskFlagRaised<br/>RiskFlagCleared" --> TS
    TS -- PlanConfirmed --> NS

    classDef demo fill:#f3f4f6,stroke:#6b7280,color:#111
    classDef join fill:#e0f2fe,stroke:#0284c7,color:#111
    classDef check fill:#fef3c7,stroke:#d97706,color:#111
    classDef act fill:#dcfce7,stroke:#16a34a,color:#111
    class CLK demo
    class ADP,MR,TL join
    class RE check
    class TS,NS act
```

Events only flow forward. No component sends an event back to an earlier step, so there are no cycles.
