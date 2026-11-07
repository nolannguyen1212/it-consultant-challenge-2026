import type { Message, OrderDetail, OrderLine } from '../api/types.ts'
import { formatDay, formatMoment, formatWindow, humanize } from '../format.ts'
import { StatusBadge } from './badges.tsx'
import { Empty } from './state.tsx'

type OrderFactsInput = Pick<OrderDetail, 'customer' | 'storeId' | 'promisedDate' | 'deliveryWindow' | 'address' | 'shipment' | 'status'>

export function OrderFacts({ order }: { readonly order: OrderFactsInput }) {
  return (
    <dl className="facts">
      <dt>Customer</dt>
      <dd>
        {order.customer.name} ({humanize(order.customer.type)})
      </dd>
      <dt>Store</dt>
      <dd>{order.storeId}</dd>
      <dt>Promised</dt>
      <dd>
        {formatDay(order.promisedDate)} {formatWindow(order.deliveryWindow)}
      </dd>
      <dt>Address</dt>
      <dd>{order.address}</dd>
      <dt>Shipment</dt>
      <dd>
        {order.shipment
          ? `${order.shipment.shipmentId} with ${order.shipment.carrier}, departs ${formatMoment(order.shipment.plannedDeparture)}, cut-off ${formatMoment(order.shipment.dispatchCutoff)}`
          : 'Not booked yet'}
      </dd>
      <dt>Status</dt>
      <dd>
        <StatusBadge status={order.status} />
      </dd>
    </dl>
  )
}

export function LinesTable({ lines }: { readonly lines: readonly OrderLine[] }) {
  return (
    <table data-testid="lines">
      <thead>
        <tr>
          <th>Line</th>
          <th>Product</th>
          <th>Quantity</th>
          <th>Fulfilled from</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {lines.map((line) => (
          <tr key={line.lineId}>
            <td>{line.lineNo}</td>
            <td>{line.description}</td>
            <td>
              {line.quantity} {line.unit}
            </td>
            <td>
              {humanize(line.source)}
              {line.supplierId && <span className="muted"> ({line.supplierId})</span>}
            </td>
            <td>
              <StatusBadge status={line.status} />
              {line.supplierDate && <span className="muted"> confirmed for {formatDay(line.supplierDate)}</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function MessageList({ messages }: { readonly messages: readonly Message[] }) {
  if (messages.length === 0) {
    return <Empty>The customer has not been contacted.</Empty>
  }
  return (
    <ul className="messages">
      {messages.map((message) => (
        <li key={message.messageId} className="sms" data-testid="message">
          <span className="muted">
            SMS to {message.recipient}, {formatMoment(message.createdAt)}, {humanize(message.status)}
          </span>
          <p>{message.body}</p>
        </li>
      ))}
    </ul>
  )
}
