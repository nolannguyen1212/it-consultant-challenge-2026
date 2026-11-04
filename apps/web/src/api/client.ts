export type ClockPreset = {
  readonly name: string
  readonly at: string
}

export type Clock = {
  readonly now: string
  readonly start: string
  readonly end: string
  readonly presets: readonly ClockPreset[]
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!response.ok) {
    throw new ApiError(response.status, await response.text())
  }
  return (await response.json()) as T
}

export const api = {
  clock: (): Promise<Clock> => request<Clock>('/api/clock'),
  moveClock: (preset: string): Promise<Clock> =>
    request<Clock>('/api/clock', { method: 'POST', body: JSON.stringify({ preset }) }),
  reset: (): Promise<Clock> => request<Clock>('/api/reset', { method: 'POST' }),
}
