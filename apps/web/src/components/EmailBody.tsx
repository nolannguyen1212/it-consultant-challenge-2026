function escapeForPattern(word: string): string {
  return word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function locate(body: string, evidence: string | null | undefined): { start: number; end: number } | null {
  const words = (evidence ?? '').split(/\s+/).filter(Boolean)
  if (words.length === 0) {
    return null
  }
  const match = new RegExp(words.map(escapeForPattern).join('\\s+')).exec(body)
  return match === null ? null : { start: match.index, end: match.index + match[0].length }
}

export function EmailBody({ body, evidence }: { readonly body: string; readonly evidence: string | null | undefined }) {
  const found = locate(body, evidence)
  if (found === null) {
    return <pre className="email-body">{body}</pre>
  }
  return (
    <pre className="email-body">
      {body.slice(0, found.start)}
      <mark data-testid="evidence">{body.slice(found.start, found.end)}</mark>
      {body.slice(found.end)}
    </pre>
  )
}
