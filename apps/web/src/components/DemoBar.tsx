import { useCallback, useEffect, useState } from 'react'
import { simulator, unwrap } from '../api/client.ts'
import type { SimulatorState, Speed } from '../api/types.ts'
import { formatMoment } from '../format.ts'
import { useNow } from '../state/useNow.ts'

const SIMULATOR_POLL_MILLISECONDS = 2000
const NEXT_PRESETS = 3

export function DemoBar() {
  const { refresh } = useNow()
  const [state, setState] = useState<SimulatorState | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const read = useCallback(() => {
    unwrap(simulator.GET('/simulator')).then(setState, () => setState(null))
  }, [])

  useEffect(() => {
    read()
    const timer = window.setInterval(read, SIMULATOR_POLL_MILLISECONDS)
    return () => window.clearInterval(timer)
  }, [read])

  const run = async (action: () => Promise<SimulatorState>) => {
    setBusy(true)
    try {
      setState(await action())
      setError(null)
      refresh()
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : String(reason))
    } finally {
      setBusy(false)
    }
  }

  if (state === null) {
    return null
  }

  const presets = state.presets.filter((preset) => preset.available).slice(0, NEXT_PRESETS)
  const sent = state.lastStep.reduce((total, batch) => total + batch.accepted, 0)
  const quarantined = state.lastStep.reduce((total, batch) => total + batch.quarantined, 0)
  const playing = state.mode === 'playing'
  const advance = (body: { preset?: string; minutes?: number }) =>
    run(() => unwrap(simulator.POST('/simulator/advance', { body })))

  return (
    <aside className="demo-bar" data-testid="demo-bar">
      <span className="demo-label">Simulator</span>
      <span className="demo-position" data-testid="simulator-position">
        Sources synced to {formatMoment(state.position)}
      </span>
      {playing && <span className="badge status-live">Live</span>}
      <div className="demo-actions">
        {presets.map((preset) => (
          <button
            key={preset.name}
            type="button"
            disabled={busy}
            data-testid={`preset-${preset.name}`}
            onClick={() => void advance({ preset: preset.name })}
          >
            {preset.name}
          </button>
        ))}
        <button type="button" disabled={busy} onClick={() => void advance({ minutes: 60 })}>
          +1 hour
        </button>
        <select
          aria-label="Live speed"
          value={state.speed}
          onChange={(event) => {
            const speed = state.speeds.find((candidate) => String(candidate) === event.target.value)
            if (speed !== undefined && playing) {
              void run(() => unwrap(simulator.POST('/simulator/play', { body: { speed } })))
            } else if (speed !== undefined) {
              setState({ ...state, speed })
            }
          }}
        >
          {state.speeds.map((speed: Speed) => (
            <option key={speed} value={speed}>
              {speed} min per second
            </option>
          ))}
        </select>
        {playing ? (
          <button type="button" data-testid="pause" onClick={() => void run(() => unwrap(simulator.POST('/simulator/pause')))}>
            Pause
          </button>
        ) : (
          <button
            type="button"
            data-testid="play"
            disabled={busy}
            onClick={() => void run(() => unwrap(simulator.POST('/simulator/play', { body: { speed: state.speed } })))}
          >
            Play live
          </button>
        )}
      </div>
      {state.lastStep.length > 0 && (
        <span className="muted" data-testid="last-step">
          Last step: {sent} records accepted, {quarantined} set aside
        </span>
      )}
      {(error ?? state.lastError) && <span className="error">{error ?? state.lastError}</span>}
    </aside>
  )
}
