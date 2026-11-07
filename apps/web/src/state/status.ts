import { lookout, unwrap } from '../api/client.ts'

const STATUS_POLL_MILLISECONDS = 2000

export type StatusSnapshot = {
  readonly now: string | null
  readonly version: number
}

let snapshot: StatusSnapshot = { now: null, version: 0 }
let timer: number | undefined
const listeners = new Set<() => void>()

function publish(next: StatusSnapshot): void {
  snapshot = next
  listeners.forEach((listener) => listener())
}

async function read(): Promise<void> {
  try {
    const status = await unwrap(lookout.GET('/api/status'))
    if (status.now !== snapshot.now) {
      publish({ now: status.now, version: snapshot.version + 1 })
    }
  } catch {
    return
  }
}

export function subscribeStatus(listener: () => void): () => void {
  listeners.add(listener)
  if (timer === undefined) {
    void read()
    timer = window.setInterval(() => void read(), STATUS_POLL_MILLISECONDS)
  }
  return () => {
    listeners.delete(listener)
    if (listeners.size === 0 && timer !== undefined) {
      window.clearInterval(timer)
      timer = undefined
    }
  }
}

export function statusSnapshot(): StatusSnapshot {
  return snapshot
}

export function refreshStatus(): void {
  publish({ now: snapshot.now, version: snapshot.version + 1 })
  void read()
}
