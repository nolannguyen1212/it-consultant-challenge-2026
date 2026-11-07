import { useState } from 'react'
import { Link } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import { RiskBadge, StatusBadge } from '../components/badges.tsx'
import { Empty, Show } from '../components/state.tsx'
import { formatDay, formatWindow } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { useMarket } from '../state/useMarket.ts'

export function OrdersPage() {
  const { country } = useMarket()
  const [query, setQuery] = useState('')
  const loaded = useLoad(
    () => unwrap(lookout.GET('/api/orders', { params: { query: { country, q: query || null } } })),
    `${country}|${query}`,
  )
  return (
    <section>
      <h1>Order lookup</h1>
      <p className="muted">Answer "where is my order?" from one timeline instead of four systems.</p>
      <input
        className="search"
        type="search"
        placeholder="Order number or customer name"
        aria-label="Search orders"
        data-testid="order-search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <Show loaded={loaded}>
        {(orders) =>
          orders.length === 0 ? (
            <Empty>No order matches.</Empty>
          ) : (
            <table data-testid="orders">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Customer</th>
                  <th>Store</th>
                  <th>Promised</th>
                  <th>Status</th>
                  <th>Risk</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((order) => (
                  <tr key={order.orderId} data-testid={`order-${order.orderId}`}>
                    <td>
                      <Link to={`/orders/${order.orderId}`}>{order.orderId}</Link>
                    </td>
                    <td>{order.customerName}</td>
                    <td>{order.storeId}</td>
                    <td>
                      {formatDay(order.promisedDate)} {formatWindow(order.deliveryWindow)}
                    </td>
                    <td>
                      <StatusBadge status={order.status} />
                    </td>
                    <td>
                      <RiskBadge atRisk={order.atRisk} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        }
      </Show>
    </section>
  )
}
