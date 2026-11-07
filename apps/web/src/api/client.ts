import createClient from 'openapi-fetch'
import type { paths as LookoutPaths } from './lookout.generated.ts'
import type { paths as SimulatorPaths } from './simulator.generated.ts'

export const lookout = createClient<LookoutPaths>({ baseUrl: '' })
export const simulator = createClient<SimulatorPaths>({ baseUrl: '' })

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

type Result<T> =
  | { readonly data: T; readonly error?: never; readonly response: Response }
  | { readonly data?: never; readonly error: unknown; readonly response: Response }

function errorMessage(error: unknown, status: number): string {
  if (typeof error === 'object' && error !== null && 'error' in error) {
    const detail = error.error
    if (typeof detail === 'object' && detail !== null && 'message' in detail && typeof detail.message === 'string') {
      return detail.message
    }
  }
  if (typeof error === 'object' && error !== null && 'detail' in error) {
    return 'The request was not valid'
  }
  return `Request failed with status ${status}`
}

export async function unwrap<T>(request: Promise<Result<T>>): Promise<T> {
  const result = await request
  if (result.data === undefined) {
    throw new ApiError(result.response.status, errorMessage(result.error, result.response.status))
  }
  return result.data
}
