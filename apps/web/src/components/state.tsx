import type { ReactNode } from 'react'
import type { Loaded } from '../hooks/useLoad.ts'

export function Show<T>({ loaded, children }: { readonly loaded: Loaded<T>; readonly children: (data: T) => ReactNode }) {
  if (loaded.data !== undefined) {
    return (
      <>
        {loaded.error && <p className="error">Could not refresh: {loaded.error}</p>}
        {children(loaded.data)}
      </>
    )
  }
  if (loaded.error) {
    return <p className="error">Could not load: {loaded.error}</p>
  }
  return <p className="muted">Loading...</p>
}

export function Empty({ children }: { readonly children: ReactNode }) {
  return <p className="empty">{children}</p>
}
