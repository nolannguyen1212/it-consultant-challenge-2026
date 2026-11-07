import { lookout, unwrap } from '../api/client.ts'
import type { NotCaughtEarly } from '../api/types.ts'
import { CountCard, KpiCard } from '../components/KpiCard.tsx'
import { Show } from '../components/state.tsx'
import { formatRatio, humanize } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { useMarket } from '../state/useMarket.ts'

// Why a problem could not be seen a day before the truck left. Every market checks picking 12 h before departure.
const WHY_NOT_EARLY: Record<NonNullable<NotCaughtEarly['ruleId']>, string> = {
  SUPPLIER_LATE: 'the supplier date came in less than a day before departure',
  STOCK_NOT_RESERVED: 'the stock check fired less than a day before departure',
  PICK_NOT_STARTED: 'picking is checked 12 h before departure',
  NOT_DISPATCHED: 'it happens on the delivery day',
  DELIVERY_FAILED: 'it happens on the delivery day',
}

export function KpisPage() {
  const { country, market } = useMarket()
  const loaded = useLoad(
    () =>
      Promise.all([
        unwrap(lookout.GET('/api/kpis', { params: { query: { country } } })),
        unwrap(lookout.GET('/api/overview', { params: { query: { country } } })),
      ]),
    country,
  )
  return (
    <section>
      <h1>KPIs for {market?.name ?? country}</h1>
      <Show loaded={loaded}>
        {([kpis, overview]) => (
          <>
            <div className="kpis">
              <KpiCard label="On time and complete" ratio={kpis.onTimeComplete} testId="kpi-on-time" />
              <KpiCard label="Problems caught a day early" ratio={kpis.caughtDayEarly} testId="kpi-caught-early" />
              <KpiCard label="Affected customers informed" ratio={kpis.customersInformed} testId="kpi-informed" />
              <KpiCard label="Data quality" ratio={kpis.dataQuality} testId="kpi-data-quality" />
            </div>
            <div className="columns">
              <div>
                <h2>Go / no-go to scale beyond the pilot</h2>
                <ul className="checks" data-testid="go-no-go">
                  {kpis.goNoGo.map((item) => (
                    <li key={item.criterion} className={item.status === 'met' ? 'pass' : item.status === 'not_met' ? 'fail' : ''}>
                      <span className="check-result">{humanize(item.status)}</span>
                      {item.criterion}, target {Math.round(item.threshold * 100)}%
                    </li>
                  ))}
                </ul>
                {kpis.notCaughtEarly.length > 0 && (
                  <>
                    <h2>Not caught a day early, and why</h2>
                    <table data-testid="not-caught-early">
                      <thead>
                        <tr>
                          <th>First alert</th>
                          <th>Orders</th>
                          <th>Why</th>
                        </tr>
                      </thead>
                      <tbody>
                        {kpis.notCaughtEarly.map((item) => (
                          <tr key={item.ruleId ?? 'none'}>
                            <td>{item.name}</td>
                            <td>{item.orders}</td>
                            <td>{item.ruleId === null ? 'no rule saw it' : WHY_NOT_EARLY[item.ruleId]}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </>
                )}
                <h2>Alerts by rule</h2>
                <table>
                  <thead>
                    <tr>
                      <th>Rule</th>
                      <th>Active</th>
                      <th>Cleared</th>
                    </tr>
                  </thead>
                  <tbody>
                    {kpis.flagsByRule.map((rule) => (
                      <tr key={rule.ruleId}>
                        <td>{rule.name}</td>
                        <td>{rule.active}</td>
                        <td>{rule.cleared}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div>
                <h2>Tasks</h2>
                <div className="kpis">
                  <CountCard label="Open" value={kpis.tasksByStatus.open} testId="tasks-open" />
                  <CountCard label="Plan confirmed" value={kpis.tasksByStatus.planConfirmed} testId="tasks-planned" />
                  <CountCard label="Resolved" value={kpis.tasksByStatus.resolved} testId="tasks-resolved" />
                </div>
                <h2>Stores compared</h2>
                <table data-testid="store-comparison">
                  <thead>
                    <tr>
                      <th>Store</th>
                      <th>On time and complete</th>
                      <th>Open tasks</th>
                      <th>Orders at risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {overview.stores.map((row) => (
                      <tr key={row.store.storeId}>
                        <td>{row.store.name}</td>
                        <td>{formatRatio(row.onTimeComplete)}</td>
                        <td>{row.openTasks}</td>
                        <td>{row.atRiskOrders}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </Show>
    </section>
  )
}
