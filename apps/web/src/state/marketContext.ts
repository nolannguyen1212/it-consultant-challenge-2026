import { createContext } from 'react'
import type { Country, Market } from '../api/types.ts'

export type MarketState = {
  readonly markets: readonly Market[]
  readonly country: Country
  readonly market: Market | undefined
  readonly setCountry: (country: Country) => void
}

export const MarketContext = createContext<MarketState | null>(null)
