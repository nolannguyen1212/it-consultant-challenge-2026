import { useContext } from 'react'
import { MarketContext, type MarketState } from './marketContext.ts'

export function useMarket(): MarketState {
  const state = useContext(MarketContext)
  if (state === null) {
    throw new Error('useMarket must be used inside MarketProvider')
  }
  return state
}
