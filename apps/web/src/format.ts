import type { EventSource, Ratio, RuleId, TaskStatus, TimelineEvent } from './api/types.ts'

const MARKET_TIME_ZONE = 'Europe/Stockholm'

const momentFormat = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: MARKET_TIME_ZONE,
})

const dayFormat = new Intl.DateTimeFormat('en-GB', {
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})

export function formatMoment(iso: string): string {
  return momentFormat.format(new Date(iso)).replace(',', '')
}

export function formatDay(isoDate: string): string {
  return dayFormat.format(new Date(`${isoDate}T12:00:00Z`)).replace(',', '')
}

export function formatWindow(code: string): string {
  const [start, end] = code.split('-')
  return start === undefined || end === undefined ? code : `${start}:00–${end}:00`
}

export function formatRatio(ratio: Ratio): string {
  return ratio.value === null ? 'No data' : `${Math.round(ratio.value * 100)}%`
}

export function formatCounts(ratio: Ratio): string {
  return `${ratio.numerator} of ${ratio.denominator}`
}

export const SOURCE_LABELS: Readonly<Record<EventSource, string>> = {
  order_system: 'Order system',
  warehouse: 'Warehouse',
  purchasing: 'Purchasing',
  carrier: 'Carrier',
  supplier_email: 'Supplier email',
}

export const TASK_STATUS_LABELS: Readonly<Record<TaskStatus, string>> = {
  open: 'Open',
  plan_confirmed: 'Plan confirmed',
  resolved: 'Resolved',
}

export const RULE_CLASS: Readonly<Record<RuleId, string>> = {
  SUPPLIER_LATE: 'rule-supplier',
  STOCK_NOT_RESERVED: 'rule-stock',
  PICK_NOT_STARTED: 'rule-pick',
  NOT_DISPATCHED: 'rule-dispatch',
  DELIVERY_FAILED: 'rule-failed',
}

const EVENT_LABELS: Readonly<Record<TimelineEvent['type'], string>> = {
  order_created: 'Order created',
  stock_reserved: 'Stock reserved',
  pick_started: 'Picking started',
  picked: 'Picked',
  packed: 'Packed',
  po_placed: 'Purchase order placed',
  goods_received: 'Goods received from supplier',
  supplier_confirmed: 'Supplier confirmed delivery',
  shipment_booked: 'Shipment booked',
  dispatched: 'Dispatched',
  delivered: 'Delivered',
  delivery_failed: 'Delivery failed',
}

export function describeEvent(event: TimelineEvent): string {
  const label = EVENT_LABELS[event.type]
  if (event.confirmedDate) {
    return `${label} for ${formatDay(event.confirmedDate)}`
  }
  return event.reason ? `${label}: ${event.reason}` : label
}

export function humanize(code: string): string {
  const words = code.replaceAll('_', ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}
