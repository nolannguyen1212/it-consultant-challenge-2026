import type { RuleId, TaskStatus } from '../api/types.ts'
import { RULE_CLASS, TASK_STATUS_LABELS, humanize } from '../format.ts'

export function RuleBadge({ ruleId, name }: { readonly ruleId: RuleId; readonly name: string }) {
  return <span className={`badge ${RULE_CLASS[ruleId]}`}>{name}</span>
}

export function TaskStatusBadge({ status }: { readonly status: TaskStatus }) {
  return <span className={`badge status-${status}`}>{TASK_STATUS_LABELS[status]}</span>
}

export function StatusBadge({ status }: { readonly status: string }) {
  return <span className={`badge status-${status}`}>{humanize(status)}</span>
}

export function RiskBadge({ atRisk }: { readonly atRisk: boolean }) {
  return atRisk ? <span className="badge status-open">At risk</span> : <span className="badge status-ok">On track</span>
}
