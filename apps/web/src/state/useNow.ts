import { useSyncExternalStore } from 'react'
import { refreshStatus, statusSnapshot, subscribeStatus } from './status.ts'

export type NowState = {
  readonly now: string | null
  readonly version: number
  readonly refresh: () => void
}

export function useNow(): NowState {
  const snapshot = useSyncExternalStore(subscribeStatus, statusSnapshot)
  return { now: snapshot.now, version: snapshot.version, refresh: refreshStatus }
}
