import type { TimelineEvent } from '../api/types.ts'
import { SOURCE_LABELS, describeEvent, formatMoment } from '../format.ts'
import { Empty } from './state.tsx'

export function Timeline({ events }: { readonly events: readonly TimelineEvent[] }) {
  if (events.length === 0) {
    return <Empty>Nothing known yet.</Empty>
  }
  return (
    <ol className="timeline" data-testid="timeline">
      {[...events].reverse().map((event) => (
        <li key={event.eventId} className={`timeline-item source-${event.source}`}>
          <span className="timeline-time">{formatMoment(event.at)}</span>
          <span className={`source source-${event.source}`}>{SOURCE_LABELS[event.source]}</span>
          <span className="timeline-text">
            {describeEvent(event)}
            {event.lineId && <span className="muted"> (line {event.lineId})</span>}
          </span>
        </li>
      ))}
    </ol>
  )
}
