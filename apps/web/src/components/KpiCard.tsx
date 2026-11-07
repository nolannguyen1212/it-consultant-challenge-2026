import type { Ratio } from '../api/types.ts'
import { formatCounts, formatRatio } from '../format.ts'

export function KpiCard({ label, ratio, testId }: { readonly label: string; readonly ratio: Ratio; readonly testId: string }) {
  return (
    <div className="kpi" data-testid={testId}>
      <span className="kpi-label">{label}</span>
      <span className="kpi-value">{formatRatio(ratio)}</span>
      <span className="muted">{formatCounts(ratio)}</span>
    </div>
  )
}

export function CountCard({ label, value, testId }: { readonly label: string; readonly value: number; readonly testId: string }) {
  return (
    <div className="kpi" data-testid={testId}>
      <span className="kpi-label">{label}</span>
      <span className="kpi-value">{value}</span>
    </div>
  )
}
