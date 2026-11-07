import { Link, useParams } from 'react-router'
import { lookout, unwrap } from '../api/client.ts'
import type { Email } from '../api/types.ts'
import { EmailBody } from '../components/EmailBody.tsx'
import { ReviewForm } from '../components/ReviewForm.tsx'
import { StatusBadge } from '../components/badges.tsx'
import { Empty, Show } from '../components/state.tsx'
import { formatDay, formatMoment, humanize } from '../format.ts'
import { useLoad } from '../hooks/useLoad.ts'

const CHECK_LABELS: Readonly<Record<string, string>> = {
  ai_output_valid: 'AI answered in the expected format',
  po_known: 'Purchase order exists',
  sender_matches: "Sender is the line's supplier",
  date_present: 'A delivery date was found',
  date_explicit: 'The date is explicit',
  date_plausible: 'The date is plausible',
  quantity_matches: 'Quantity matches the order',
  evidence_in_email: 'The quoted sentence is in the email',
}

function EmailDetail({ email, onReviewed }: { readonly email: Email; readonly onReviewed: () => void }) {
  const fields = email.extraction
  return (
    <article className="email" data-testid={`email-${email.emailId}`}>
      <h2>
        {email.subject} <StatusBadge status={email.status} />
      </h2>
      <p className="muted">
        From {email.sender}, received {formatMoment(email.receivedAt)}
      </p>
      <EmailBody body={email.body} evidence={fields.evidence} />
      <h3>What AI read</h3>
      {email.aiStatus === 'ok' ? (
        <dl className="facts">
          <dt>Purchase order</dt>
          <dd>{fields.purchaseOrderId ?? 'Not found'}</dd>
          <dt>Delivery date</dt>
          <dd>{fields.deliveryDate ? formatDay(fields.deliveryDate) : 'Not stated'}</dd>
          <dt>Quantity</dt>
          <dd>{fields.quantity ?? 'Not stated'}</dd>
          <dt>Date is explicit</dt>
          <dd>{fields.dateIsExplicit ? 'Yes' : 'No'}</dd>
        </dl>
      ) : (
        <p className="muted">AI {humanize(email.aiStatus)}: enter the fields by hand.</p>
      )}
      <h3>Checks against known orders</h3>
      <ul className="checks" data-testid="checks">
        {email.checks.map((check) => (
          <li key={check.check} className={check.passed ? 'pass' : 'fail'} data-testid={`check-${check.check}`}>
            <span className="check-result">{check.passed ? 'Passed' : 'Failed'}</span>
            {CHECK_LABELS[check.check] ?? humanize(check.check)}
          </li>
        ))}
      </ul>
      {email.review ? (
        <div className="plan" data-testid="review-result">
          <strong>{humanize(email.review.decision)}</strong> by {email.review.reviewedBy},{' '}
          {formatMoment(email.review.reviewedAt)}
          {email.review.deliveryDate && <>, delivery date {formatDay(email.review.deliveryDate)}</>}
          {email.orderId && (
            <p>
              <Link to={`/orders/${email.orderId}`}>Open order {email.orderId}</Link>
            </p>
          )}
        </div>
      ) : (
        <ReviewForm key={email.emailId} email={email} onReviewed={onReviewed} />
      )}
    </article>
  )
}

export function EmailsPage() {
  const { emailId } = useParams()
  const loaded = useLoad(() => unwrap(lookout.GET('/api/emails')), 'emails')
  return (
    <section>
      <h1>Supplier emails</h1>
      <p className="muted">AI reads each email; a person approves before any date reaches the risk rules.</p>
      <Show loaded={loaded}>
        {(emails) => {
          const selected = emails.find((email) => email.emailId === emailId) ?? emails[0]
          return emails.length === 0 || selected === undefined ? (
            <Empty>No supplier emails yet.</Empty>
          ) : (
            <div className="columns narrow-first">
              <ul className="email-list" data-testid="email-list">
                {emails.map((email) => (
                  <li key={email.emailId} className={email.emailId === selected.emailId ? 'selected' : ''}>
                    <Link to={`/emails/${email.emailId}`}>
                      <strong>{email.subject}</strong>
                      <span className="muted">
                        {email.sender}, {formatMoment(email.receivedAt)}
                      </span>
                      <StatusBadge status={email.status} />
                    </Link>
                  </li>
                ))}
              </ul>
              <EmailDetail email={selected} onReviewed={loaded.reload} />
            </div>
          )
        }}
      </Show>
    </section>
  )
}
