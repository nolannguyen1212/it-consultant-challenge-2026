import { useState } from 'react'
import { lookout, unwrap } from '../api/client.ts'
import type { Email, ReviewAction, ReviewRequest } from '../api/types.ts'

export function ReviewForm({ email, onReviewed }: { readonly email: Email; readonly onReviewed: () => void }) {
  const ready = email.status === 'ready_to_approve'
  const [editing, setEditing] = useState(!ready)
  const [reviewedBy, setReviewedBy] = useState('Purchasing coordinator')
  const [purchaseOrderId, setPurchaseOrderId] = useState(email.extraction.purchaseOrderId ?? '')
  const [deliveryDate, setDeliveryDate] = useState(email.extraction.deliveryDate ?? '')
  const [quantity, setQuantity] = useState(email.extraction.quantity === null ? '' : String(email.extraction.quantity))
  const [error, setError] = useState<string | null>(null)

  const send = async (action: ReviewAction) => {
    const body: ReviewRequest =
      action === 'correct'
        ? {
            reviewedBy,
            purchaseOrderId: purchaseOrderId || null,
            deliveryDate: deliveryDate || null,
            quantity: quantity === '' ? null : Number(quantity),
          }
        : { reviewedBy }
    try {
      await unwrap(
        lookout.POST('/api/emails/{email_id}/{action}', {
          params: { path: { email_id: email.emailId, action } },
          body,
        }),
      )
      setError(null)
      onReviewed()
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : String(reason))
    }
  }

  return (
    <div className="review" data-testid="review-form">
      <label>
        Reviewed by
        <input value={reviewedBy} onChange={(event) => setReviewedBy(event.target.value)} />
      </label>
      {editing ? (
        <>
          <p className="muted">Enter what the supplier confirmed. Only these values reach the risk rules.</p>
          <div className="row">
            <label>
              Purchase order
              <input value={purchaseOrderId} onChange={(event) => setPurchaseOrderId(event.target.value)} />
            </label>
            <label>
              Delivery date
              <input type="date" value={deliveryDate} onChange={(event) => setDeliveryDate(event.target.value)} />
            </label>
            <label>
              Quantity
              <input inputMode="numeric" value={quantity} onChange={(event) => setQuantity(event.target.value)} />
            </label>
          </div>
          <div className="actions">
            <button type="button" className="primary" data-testid="save-approve" onClick={() => void send('correct')}>
              Save and approve
            </button>
            <button type="button" onClick={() => void send('reject')}>
              Reject
            </button>
          </div>
        </>
      ) : (
        <div className="actions">
          <button type="button" className="primary" data-testid="approve" onClick={() => void send('approve')}>
            Approve
          </button>
          <button type="button" onClick={() => setEditing(true)}>
            Edit
          </button>
          <button type="button" onClick={() => void send('reject')}>
            Reject
          </button>
        </div>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
