import { useEffect, useState } from 'react'
import { api, type Clock } from './api/client.ts'

function formatMoment(iso: string): string {
  return new Date(iso).toLocaleString('en-GB', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Stockholm',
  })
}

export default function App() {
  const [clock, setClock] = useState<Clock | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.clock().then(setClock, (reason: unknown) => setError(String(reason)))
  }, [])

  const run = (action: Promise<Clock>): void => {
    action.then(setClock, (reason: unknown) => setError(String(reason)))
  }

  return (
    <main className="page">
      <header className="clock-bar">
        <h1>Lookout</h1>
        {clock && <span className="now">{formatMoment(clock.now)}</span>}
        {clock?.presets.map((preset) => (
          <button key={preset.name} type="button" onClick={() => run(api.moveClock(preset.name))}>
            {preset.name}
          </button>
        ))}
        <button type="button" onClick={() => run(api.reset())}>
          Reset
        </button>
      </header>
      {error && <p className="error">{error}</p>}
    </main>
  )
}
