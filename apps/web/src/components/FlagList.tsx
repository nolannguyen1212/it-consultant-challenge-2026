import type { Flag } from '../api/types.ts'
import { formatMoment } from '../format.ts'
import { RuleBadge } from './badges.tsx'
import { Empty } from './state.tsx'

export function FlagList({ flags }: { readonly flags: readonly Flag[] }) {
  if (flags.length === 0) {
    return <Empty>No alerts for this order.</Empty>
  }
  return (
    <ul className="flags" data-testid="flags">
      {flags.map((flag) => (
        <li key={flag.flagId} className={flag.active ? 'flag active' : 'flag cleared'} data-testid={`flag-${flag.ruleId}`}>
          <div className="flag-head">
            <RuleBadge ruleId={flag.ruleId} name={flag.ruleName} />
            <span className="muted">
              Detected {formatMoment(flag.detectedAt)}
              {flag.clearedAt && `, cleared ${formatMoment(flag.clearedAt)}`}
            </span>
            <span className={flag.active ? 'badge status-open' : 'badge status-ok'}>{flag.active ? 'Active' : 'Cleared'}</span>
          </div>
          <p className="flag-reason">{flag.reason}</p>
          <p className="flag-fix">
            <strong>Suggested fix:</strong> {flag.suggestedFix}
          </p>
        </li>
      ))}
    </ul>
  )
}
