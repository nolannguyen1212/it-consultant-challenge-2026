import { useCallback, useEffect, useRef, useState } from 'react'
import { useNow } from '../state/useNow.ts'

export type Loaded<T> = {
  readonly data: T | undefined
  readonly error: string | null
  readonly reload: () => void
}

export function useLoad<T>(load: () => Promise<T>, key: string): Loaded<T> {
  const { version } = useNow()
  const latestLoad = useRef(load)
  const [data, setData] = useState<T | undefined>(undefined)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    latestLoad.current = load
  })

  useEffect(() => {
    const request = new AbortController()
    latestLoad.current().then(
      (result) => {
        if (!request.signal.aborted) {
          setData(result)
          setError(null)
        }
      },
      (reason: unknown) => {
        if (!request.signal.aborted) {
          setError(reason instanceof Error ? reason.message : String(reason))
        }
      },
    )
    return () => request.abort()
  }, [version, attempt, key])

  const reload = useCallback(() => setAttempt((value) => value + 1), [])
  return { data, error, reload }
}
