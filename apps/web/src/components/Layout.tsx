import { NavLink, Outlet, useLocation } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import type { Country, Email } from '../api/types.ts'
import { formatMoment } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { useMarket } from '../state/useMarket.ts'
import { useNow } from '../state/useNow.ts'
import { DemoBar } from './DemoBar.tsx'

const LINKS: readonly { readonly to: string; readonly label: string }[] = [
  { to: '/', label: 'Overview' },
  { to: '/tasks', label: 'Tasks' },
  { to: '/orders', label: 'Orders' },
  { to: '/emails', label: 'Supplier emails' },
  { to: '/outbox', label: 'Outbox' },
  { to: '/kpis', label: 'KPIs' },
  { to: '/data-quality', label: 'Data quality' },
  { to: '/architecture', label: 'Architecture' },
]

// Emails a person still has to approve or complete. Until then they change nothing, so the menu keeps asking.
const WAITING: ReadonlySet<Email['status']> = new Set(['ready_to_approve', 'needs_manual_entry'])

export function Layout() {
  const { now } = useNow()
  const { markets, country, setCountry } = useMarket()
  // Counted again on every page change, so an email a person just reviewed leaves the count.
  const { key: visit } = useLocation()
  const emails = useLoad(() => unwrap(lookout.GET('/api/emails')), `emails-waiting-${visit}`)
  const waiting = emails.data?.filter((email) => WAITING.has(email.status)).length ?? 0
  return (
    <div className="shell">
      <header className="top-bar">
        <span className="brand">Lookout</span>
        <select
          aria-label="Country"
          data-testid="country-select"
          value={country}
          onChange={(event) => {
            const selected = markets.find((market) => market.country === event.target.value)
            if (selected !== undefined) {
              setCountry(selected.country satisfies Country)
            }
          }}
        >
          {markets.map((market) => (
            <option key={market.country} value={market.country}>
              {market.name}
            </option>
          ))}
        </select>
        <nav className="nav">
          {LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === '/'}>
              {link.label}
              {link.to === '/emails' && waiting > 0 && (
                <span className="nav-count" data-testid="emails-waiting" title="Supplier emails waiting for a person">
                  {waiting}
                </span>
              )}
            </NavLink>
          ))}
        </nav>
        <span className="now" data-testid="now">
          {now ? `Now: ${formatMoment(now)}` : 'No data yet'}
        </span>
      </header>
      <main className="page">
        <Outlet />
      </main>
      <DemoBar />
    </div>
  )
}
