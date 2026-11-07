import { useState, type FormEvent } from 'react'
import { lookout, unwrap } from '../api/client.ts'
import type { PlanRequest, PlanType, TaskDetail } from '../api/types.ts'
import { formatDay, formatWindow, humanize } from '../format.ts'

type WindowCode = NonNullable<PlanRequest['newWindow']>
const WINDOWS: readonly WindowCode[] = ['08-12', '12-16']
const PLAN_LABELS: Readonly<Record<PlanType, string>> = {
  split_delivery: 'Split the delivery',
  reschedule: 'Move the whole delivery',
  rebook: 'Book a new delivery',
  keep_promise: 'Keep the promised date',
}

function windowOf(code: string): WindowCode {
  return WINDOWS.find((window) => window === code) ?? '08-12'
}

export function PlanForm({ task, onConfirmed }: { readonly task: TaskDetail; readonly onConfirmed: () => void }) {
  const prefill = task.prefill
  const [type, setType] = useState<PlanType>(prefill?.type ?? task.offeredPlans[0] ?? 'reschedule')
  const [deferred, setDeferred] = useState<readonly string[]>(prefill?.deferred ?? [])
  const [newDate, setNewDate] = useState(prefill?.newDate ?? task.promisedDate)
  const [newWindow, setNewWindow] = useState<WindowCode>(windowOf(prefill?.newWindow ?? task.deliveryWindow))
  const [note, setNote] = useState('')
  const [confirmedBy, setConfirmedBy] = useState(`Coordinator ${task.storeId}`)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const lineIds = task.order.lines.map((line) => line.lineId)
  const body = (): PlanRequest => {
    if (type === 'keep_promise') {
      return { type, confirmedBy, note }
    }
    if (type === 'split_delivery') {
      const deliverNow = lineIds.filter((lineId) => !deferred.includes(lineId))
      return { type, confirmedBy, newDate, newWindow, deliverNow, deferred: [...deferred] }
    }
    return { type, confirmedBy, newDate, newWindow }
  }

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    try {
      await unwrap(lookout.POST('/api/tasks/{order_id}/plan', { params: { path: { order_id: task.orderId } }, body: body() }))
      setError(null)
      onConfirmed()
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : String(reason))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="plan-form" data-testid="plan-form" onSubmit={(event) => void submit(event)}>
      <h2>Decide the new plan</h2>
      <div className="plan-types">
        {task.offeredPlans.map((offered) => (
          <label key={offered} className={offered === type ? 'choice selected' : 'choice'}>
            <input type="radio" name="plan" value={offered} checked={offered === type} onChange={() => setType(offered)} />
            {PLAN_LABELS[offered]}
          </label>
        ))}
      </div>
      {type === 'split_delivery' && (
        <fieldset>
          <legend>Which lines come later?</legend>
          {task.order.lines.map((line) => (
            <label key={line.lineId} className="line-choice">
              <input
                type="checkbox"
                checked={deferred.includes(line.lineId)}
                onChange={(event) =>
                  setDeferred(
                    event.target.checked ? [...deferred, line.lineId] : deferred.filter((lineId) => lineId !== line.lineId),
                  )
                }
              />
              Line {line.lineNo}: {line.description}
              <span className="muted"> ({humanize(line.status)})</span>
            </label>
          ))}
          <p className="muted">
            The other lines keep {formatDay(task.promisedDate)} {formatWindow(task.deliveryWindow)}.
          </p>
        </fieldset>
      )}
      {type !== 'keep_promise' && (
        <div className="row">
          <label>
            {type === 'split_delivery' ? 'Later lines on' : 'New date'}
            <input type="date" value={newDate} onChange={(event) => setNewDate(event.target.value)} />
          </label>
          <label>
            Window
            <select value={newWindow} onChange={(event) => setNewWindow(windowOf(event.target.value))}>
              {WINDOWS.map((window) => (
                <option key={window} value={window}>
                  {formatWindow(window)}
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {type === 'keep_promise' && (
        <label>
          What was done to keep the date
          <textarea value={note} onChange={(event) => setNote(event.target.value)} />
        </label>
      )}
      <label>
        Confirmed by
        <input value={confirmedBy} onChange={(event) => setConfirmedBy(event.target.value)} />
      </label>
      {error && <p className="error">{error}</p>}
      <button type="submit" className="primary" disabled={saving} data-testid="confirm-plan">
        Confirm plan
      </button>
    </form>
  )
}
