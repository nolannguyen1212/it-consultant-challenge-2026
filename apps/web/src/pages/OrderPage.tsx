import { Link, useParams } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import { FlagList } from '../components/FlagList.tsx'
import { LinesTable, MessageList, OrderFacts } from '../components/OrderParts.tsx'
import { TaskStatusBadge } from '../components/badges.tsx'
import { Show } from '../components/state.tsx'
import { Timeline } from '../components/Timeline.tsx'
import { useLoad } from '../hooks/useLoad.ts'

export function OrderPage() {
  const { orderId = '' } = useParams()
  const loaded = useLoad(
    () => unwrap(lookout.GET('/api/orders/{order_id}', { params: { path: { order_id: orderId } } })),
    orderId,
  )
  return (
    <section>
      <p>
        <Link to="/orders">Back to order lookup</Link>
      </p>
      <Show loaded={loaded}>
        {(order) => (
          <>
            <h1>
              Order {order.orderId}
              {order.taskStatus && (
                <Link className="title-link" to={`/tasks/${order.orderId}`}>
                  Task <TaskStatusBadge status={order.taskStatus} />
                </Link>
              )}
            </h1>
            <div className="columns">
              <div>
                <OrderFacts order={order} />
                <h2>Lines</h2>
                <LinesTable lines={order.lines} />
                <h2>Alerts</h2>
                <FlagList flags={order.flags} />
                <h2>Customer updates</h2>
                <MessageList messages={order.messages} />
              </div>
              <div>
                <h2>One timeline from every system</h2>
                <Timeline events={order.events} />
              </div>
            </div>
          </>
        )}
      </Show>
    </section>
  )
}
