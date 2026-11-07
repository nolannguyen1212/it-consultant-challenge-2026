import { NavLink, Outlet } from 'react-router'
import type { Country } from '../api/types.ts'
import { formatMoment } from '../format.ts'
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

export function Layout() {
  const { now } = useNow()
  const { markets, country, setCountry } = useMarket()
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
