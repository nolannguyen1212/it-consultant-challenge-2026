import { Link } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import { CountCard, KpiCard } from '../components/KpiCard.tsx'
import { RuleBadge } from '../components/badges.tsx'
import { Empty, Show } from '../components/state.tsx'
import { formatDay, formatMoment, formatRatio } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { useMarket } from '../state/useMarket.ts'

export function OverviewPage() {
  const { country, market } = useMarket()
  const loaded = useLoad(
    () =>
      Promise.all([
        unwrap(lookout.GET('/api/overview', { params: { query: { country } } })),
        unwrap(lookout.GET('/api/kpis', { params: { query: { country } } })),
      ]),
    country,
  )
  return (
    <section>
      <h1>{market?.name ?? country}: today's delivery risks</h1>
      <Show loaded={loaded}>
        {([overview, kpis]) => (
          <>
            <div className="kpis">
              <CountCard
                label="Open tasks"
                value={overview.stores.reduce((total, store) => total + store.openTasks, 0)}
                testId="kpi-open-tasks"
              />
              <KpiCard label="Problems caught a day early" ratio={kpis.caughtDayEarly} testId="kpi-caught-early" />
              <KpiCard label="On time and complete" ratio={kpis.onTimeComplete} testId="kpi-on-time" />
              <KpiCard label="Data quality" ratio={kpis.dataQuality} testId="kpi-data-quality" />
            </div>
            <h2>Stores</h2>
            <table data-testid="stores">
              <thead>
                <tr>
                  <th>Store</th>
                  <th>Open tasks</th>
                  <th>Orders at risk</th>
                  <th>On time</th>
                  <th>Next deliveries at risk</th>
                </tr>
              </thead>
              <tbody>
                {overview.stores.map((row) => (
                  <tr key={row.store.storeId} data-testid={`store-${row.store.storeId}`}>
                    <td>
                      <Link to={`/tasks?store=${row.store.storeId}`}>{row.store.name}</Link>
                    </td>
                    <td className={row.openTasks > 0 ? 'attention' : ''}>{row.openTasks}</td>
                    <td>{row.atRiskOrders}</td>
                    <td>{formatRatio(row.onTimeComplete)}</td>
                    <td>
                      {row.nextAtRisk.length === 0
                        ? 'None'
                        : row.nextAtRisk.map((order) => (
                            <Link key={order.orderId} className="chip" to={`/orders/${order.orderId}`}>
                              {order.orderId} {formatDay(order.promisedDate)}
                            </Link>
                          ))}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <h2>Latest alerts</h2>
            {overview.latestAlerts.length === 0 ? (
              <Empty>No alerts so far.</Empty>
            ) : (
              <ul className="alerts" data-testid="alerts">
                {overview.latestAlerts.map((flag) => (
                  <li key={flag.flagId} data-testid={`alert-${flag.orderId}`}>
                    <span className="muted">{formatMoment(flag.detectedAt)}</span>
                    <Link to={`/tasks/${flag.orderId}`}>Order {flag.orderId}</Link>
                    <RuleBadge ruleId={flag.ruleId} name={flag.ruleName} />
                    <span>{flag.reason}</span>
                    {!flag.active && <span className="badge status-ok">Cleared</span>}
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </Show>
    </section>
  )
}
