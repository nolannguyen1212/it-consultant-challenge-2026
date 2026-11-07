import { Link, useParams } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import type { TaskDetail } from '../api/types.ts'
import { FlagList } from '../components/FlagList.tsx'
import { LinesTable, MessageList, OrderFacts } from '../components/OrderParts.tsx'
import { PlanForm } from '../components/PlanForm.tsx'
import { TaskStatusBadge } from '../components/badges.tsx'
import { Show } from '../components/state.tsx'
import { Timeline } from '../components/Timeline.tsx'
import { formatDay, formatMoment, formatWindow } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'

function PlanSummary({ task }: { readonly task: TaskDetail }) {
  return (
    <div data-testid="plans">
      {task.plans.map((plan) => (
        <div key={plan.planId} className="plan">
          <h2>Plan confirmed</h2>
          <p>
            {plan.content.type === 'split_delivery' && plan.content.newDate && plan.content.newWindow
              ? `Lines ${plan.content.deliverNow?.join(', ')} keep the promised date; lines ${plan.content.deferred?.join(', ')} on ${formatDay(plan.content.newDate)} ${formatWindow(plan.content.newWindow)}.`
              : plan.content.newDate && plan.content.newWindow
                ? `New delivery ${formatDay(plan.content.newDate)} ${formatWindow(plan.content.newWindow)}.`
                : plan.content.note}
          </p>
          <p className="muted">
            By {plan.confirmedBy}, {formatMoment(plan.confirmedAt)}
          </p>
          <div className="checklist" data-testid="checklist">
            <strong>To do in the existing systems:</strong> {plan.checklist}
          </div>
        </div>
      ))}
    </div>
  )
}

export function TaskPage() {
  const { orderId = '' } = useParams()
  const loaded = useLoad(
    () => unwrap(lookout.GET('/api/tasks/{order_id}', { params: { path: { order_id: orderId } } })),
    orderId,
  )
  return (
    <section>
      <p>
        <Link to="/tasks">Back to tasks</Link>
      </p>
      <Show loaded={loaded}>
        {(task) => (
          <>
            <h1>
              {task.taskId} <TaskStatusBadge status={task.status} />
              <Link className="title-link" to={`/orders/${task.orderId}`}>
                Open order {task.orderId}
              </Link>
            </h1>
            <div className="columns">
              <div>
                <h2>Why this order needs attention</h2>
                <FlagList flags={task.order.flags} />
                {task.plans.length > 0 && <PlanSummary task={task} />}
                {task.status === 'open' && task.offeredPlans.length > 0 && <PlanForm task={task} onConfirmed={loaded.reload} />}
                <h2>Customer updates</h2>
                <MessageList messages={task.messages} />
              </div>
              <div>
                <OrderFacts order={task.order} />
                <h2>Lines</h2>
                <LinesTable lines={task.order.lines} />
                <h2>One timeline from every system</h2>
                <Timeline events={task.order.events} />
              </div>
            </div>
          </>
        )}
      </Show>
    </section>
  )
}
