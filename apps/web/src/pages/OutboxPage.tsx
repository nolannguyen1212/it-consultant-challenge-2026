import { Link } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import { Empty, Show } from '../components/state.tsx'
import { formatMoment, humanize } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'

export function OutboxPage() {
  const loaded = useLoad(() => unwrap(lookout.GET('/api/outbox')), 'outbox')
  return (
    <section>
      <h1>Customer outbox</h1>
      <p className="muted">Simulated SMS gateway. Every message is built from order facts and the confirmed plan only.</p>
      <Show loaded={loaded}>
        {(messages) =>
          messages.length === 0 ? (
            <Empty>No customer updates sent yet.</Empty>
          ) : (
            <table data-testid="outbox">
              <thead>
                <tr>
                  <th>Sent</th>
                  <th>Order</th>
                  <th>To</th>
                  <th>Message</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {messages.map((message) => (
                  <tr key={message.messageId} data-testid={`sms-${message.orderId}`}>
                    <td>{formatMoment(message.createdAt)}</td>
                    <td>
                      <Link to={`/orders/${message.orderId}`}>{message.orderId}</Link>
                    </td>
                    <td>{message.recipient}</td>
                    <td className="sms-text">{message.body}</td>
                    <td>{humanize(message.status)}</td>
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
