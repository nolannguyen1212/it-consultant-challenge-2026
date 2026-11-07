import { lookout, unwrap } from '../api/client.ts'
import { KpiCard } from '../components/KpiCard.tsx'
import { Empty, Show } from '../components/state.tsx'
import { formatMoment, humanize } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { useMarket } from '../state/useMarket.ts'

export function DataQualityPage() {
  const { country, market } = useMarket()
  const loaded = useLoad(
    () =>
      Promise.all([
        unwrap(lookout.GET('/api/kpis', { params: { query: { country } } })),
        unwrap(lookout.GET('/api/quarantine', { params: { query: { country } } })),
      ]),
    country,
  )
  return (
    <section>
      <h1>Data quality for {market?.name ?? country}</h1>
      <p className="muted">
        Every record from the source systems is checked by the country adapter. Records it cannot trust are set aside
        here instead of reaching the rules.
      </p>
      <Show loaded={loaded}>
        {([kpis, quarantined]) => (
          <>
            <div className="kpis">
              <KpiCard label="Records accepted" ratio={kpis.dataQuality} testId="kpi-data-quality" />
            </div>
            <h2>Records set aside</h2>
            {quarantined.length === 0 ? (
              <Empty>No records set aside.</Empty>
            ) : (
              <table data-testid="quarantine">
                <thead>
                  <tr>
                    <th>Time</th>
                    <th>System</th>
                    <th>Record</th>
                    <th>Reason</th>
                    <th>As received</th>
                  </tr>
                </thead>
                <tbody>
                  {quarantined.map((record) => (
                    <tr key={`${record.source}-${record.recordKey}-${record.at}`}>
                      <td>{formatMoment(record.at)}</td>
                      <td>{humanize(record.source)}</td>
                      <td>{record.recordKey}</td>
                      <td>
                        <strong>{humanize(record.reason)}</strong>
                      </td>
                      <td>
                        <code>{record.raw}</code>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </>
        )}
      </Show>
    </section>
  )
}
