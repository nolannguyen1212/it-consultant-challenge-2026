import { useEffect, useState, type ReactNode } from 'react'
import { lookout, unwrap } from '../api/client.ts'
import type { Country, Market } from '../api/types.ts'
import { MarketContext } from './marketContext.ts'

const STORAGE_KEY = 'lookout.country'
const COUNTRIES: readonly Country[] = ['SE', 'DK', 'NO']

function storedCountry(): Country {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY)
    return COUNTRIES.find((country) => country === stored) ?? 'SE'
  } catch {
    return 'SE'
  }
}

export function MarketProvider({ children }: { readonly children: ReactNode }) {
  const [markets, setMarkets] = useState<readonly Market[]>([])
  const [country, setStoredCountry] = useState<Country>(storedCountry)

  useEffect(() => {
    unwrap(lookout.GET('/api/markets')).then(setMarkets, () => setMarkets([]))
  }, [])

  const setCountry = (next: Country) => {
    setStoredCountry(next)
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      return
    }
  }

  const market = markets.find((candidate) => candidate.country === country)
  return (
    <MarketContext.Provider value={{ markets, country, market, setCountry }}>{children}</MarketContext.Provider>
  )
}
