export type DemoOverlay = {
  readonly caption: (text: string) => void
  readonly card: (title: string, lines: readonly string[]) => void
  readonly clearCard: () => void
  readonly highlight: (target: Element) => void
  readonly clearHighlight: () => void
}

declare global {
  interface Window {
    demo: DemoOverlay
  }
}

export function installOverlay(): void {
  const cursorSvg =
    "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='24' height='24' viewBox='0 0 24 24'>" +
    "<path d='M3 2l7 19 2.6-7.4L20 11z' fill='white' stroke='black' stroke-width='1.5' stroke-linejoin='round'/></svg>"
  const css = `
    #demo-caption { position: fixed; left: 0; right: 0; bottom: 74px; z-index: 2147483000; text-align: center;
      pointer-events: none; }
    #demo-caption div { max-width: 900px; margin: 0 auto; }
    #demo-caption span { display: inline; padding: 3px 10px; background: rgba(8, 8, 8, 0.78); color: #ffffff;
      font: 400 23px/1.6 Roboto, 'Helvetica Neue', Arial, sans-serif; border-radius: 4px;
      -webkit-box-decoration-break: clone; box-decoration-break: clone; }
    #demo-card { position: fixed; inset: 0; z-index: 2147483100; display: flex; flex-direction: column;
      justify-content: center; padding: 0 160px; background: #ffffff; color: #111827;
      font-family: Roboto, 'Helvetica Neue', Arial, sans-serif; }
    #demo-card h1 { font-size: 44px; font-weight: 700; margin: 0 0 24px; }
    #demo-card ul { margin: 0; padding: 0 0 0 24px; display: grid; gap: 12px; }
    #demo-card li { font-size: 24px; line-height: 1.45; color: #374151; }
    #demo-highlight { position: fixed; z-index: 2147482900; border: 3px solid #3b82f6; border-radius: 8px;
      box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.18); pointer-events: none; animation: demo-fade 0.4s ease; }
    @keyframes demo-fade { from { opacity: 0; } to { opacity: 1; } }
    #demo-cursor { position: fixed; z-index: 2147483050; width: 24px; height: 24px; margin: -2px 0 0 -3px;
      background: url("${cursorSvg}") no-repeat; pointer-events: none; left: 720px; top: 450px; }
    #demo-cursor::after { content: ''; position: absolute; left: -8px; top: -8px; width: 22px; height: 22px;
      border-radius: 50%; }
    #demo-cursor.click::after { animation: demo-press 0.4s ease-out; }
    @keyframes demo-press { from { box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.6); }
      to { box-shadow: 0 0 0 16px rgba(59, 130, 246, 0); } }
  `

  const element = (id: string): HTMLElement => {
    const existing = document.getElementById(id)
    if (existing !== null) {
      return existing
    }
    const created = document.createElement('div')
    created.id = id
    document.body.appendChild(created)
    return created
  }

  const install = () => {
    const style = document.createElement('style')
    style.textContent = css
    document.head.appendChild(style)
    element('demo-caption')
    const cursor = element('demo-cursor')
    window.addEventListener('mousemove', (event) => {
      cursor.style.left = `${event.clientX}px`
      cursor.style.top = `${event.clientY}px`
    })
    window.addEventListener('mousedown', () => {
      cursor.classList.remove('click')
      void cursor.offsetWidth
      cursor.classList.add('click')
    })
  }

  window.demo = {
    caption: (text) => {
      const caption = element('demo-caption')
      caption.replaceChildren()
      if (text) {
        const line = document.createElement('div')
        const span = document.createElement('span')
        span.textContent = text
        line.appendChild(span)
        caption.appendChild(line)
      }
    },
    card: (title, lines) => {
      const card = element('demo-card')
      card.replaceChildren()
      const heading = document.createElement('h1')
      heading.textContent = title
      card.appendChild(heading)
      if (lines.length > 0) {
        const list = document.createElement('ul')
        lines.forEach((line) => {
          const item = document.createElement('li')
          item.textContent = line
          list.appendChild(item)
        })
        card.appendChild(list)
      }
    },
    clearCard: () => document.getElementById('demo-card')?.remove(),
    highlight: (target) => {
      const highlight = element('demo-highlight')
      const padding = 5
      const follow = () => {
        if (!highlight.isConnected) {
          return
        }
        const box = target.getBoundingClientRect()
        highlight.style.left = `${box.left - padding}px`
        highlight.style.top = `${box.top - padding}px`
        highlight.style.width = `${box.width + padding * 2}px`
        highlight.style.height = `${box.height + padding * 2}px`
        window.requestAnimationFrame(follow)
      }
      follow()
    },
    clearHighlight: () => document.getElementById('demo-highlight')?.remove(),
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', install)
  } else {
    install()
  }
}
