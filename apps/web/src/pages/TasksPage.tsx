import { Link, useSearchParams } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import type { TaskStatus } from '../api/types.ts'
import { TaskStatusBadge } from '../components/badges.tsx'
import { Empty, Show } from '../components/state.tsx'
import { TASK_STATUS_LABELS, formatDay, formatMoment, formatWindow } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { useMarket } from '../state/useMarket.ts'

const STATUSES: readonly TaskStatus[] = ['open', 'plan_confirmed', 'resolved']

export function TasksPage() {
  const { country, market } = useMarket()
  const [search, setSearch] = useSearchParams()
  const storeId = search.get('store')
  const status = STATUSES.find((candidate) => candidate === search.get('status')) ?? null
  const loaded = useLoad(
    () => unwrap(lookout.GET('/api/tasks', { params: { query: { country, store_id: storeId, status } } })),
    `${country}|${storeId ?? ""}|${status ?? ""}`,
  )
  const update = (key: string, value: string) => {
    const next = new URLSearchParams(search)
    if (value) {
      next.set(key, value)
    } else {
      next.delete(key)
    }
    setSearch(next)
  }
  return (
    <section>
      <h1>Tasks</h1>
      <div className="filters">
        <label>
          Store
          <select value={storeId ?? ''} onChange={(event) => update('store', event.target.value)}>
            <option value="">All stores</option>
            {market?.stores.map((store) => (
              <option key={store.storeId} value={store.storeId}>
                {store.name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Status
          <select value={status ?? ''} onChange={(event) => update('status', event.target.value)}>
            <option value="">All</option>
            {STATUSES.map((value) => (
              <option key={value} value={value}>
                {TASK_STATUS_LABELS[value]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <Show loaded={loaded}>
        {(tasks) =>
          tasks.length === 0 ? (
            <Empty>No tasks. Every order is on track.</Empty>
          ) : (
            <table data-testid="tasks">
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Customer</th>
                  <th>Promised</th>
                  <th>Alert</th>
                  <th>Detected</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {tasks.map((task) => (
                  <tr key={task.taskId} data-testid={`task-${task.orderId}`}>
                    <td>
                      <Link to={`/tasks/${task.orderId}`}>{task.taskId}</Link>
                    </td>
                    <td>{task.customerName}</td>
                    <td>
                      {formatDay(task.promisedDate)} {formatWindow(task.deliveryWindow)}
                    </td>
                    <td>
                      <strong>{task.rules.join(', ')}</strong>
                      <div className="muted">{task.reason}</div>
                    </td>
                    <td>{formatMoment(task.detectedAt)}</td>
                    <td>
                      <TaskStatusBadge status={task.status} />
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
