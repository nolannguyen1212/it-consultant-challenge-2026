export type DemoOverlay = {
  readonly caption: (text: string) => void
  readonly card: (title: string, lines: readonly string[]) => void
  readonly clearCard: () => void
  readonly highlight: (target: Element) => void
  readonly clearHighlight: () => void
  readonly dropdown: (select: HTMLSelectElement) => void
  readonly closeDropdown: () => void
  readonly glide: (path: Glide) => Promise<void>
  readonly chapter: (text: string) => void
}

export type Point = { readonly x: number; readonly y: number }

export type Glide = { readonly from: Point; readonly control: Point; readonly to: Point; readonly milliseconds: number }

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
    #demo-dropdown { position: fixed; z-index: 2147483040; background: #ffffff; border: 1px solid #9ca3af;
      border-radius: 6px; box-shadow: 0 8px 24px rgba(15, 23, 42, 0.22); padding: 4px 0; overflow: hidden;
      font: 400 15px/1.4 Roboto, 'Helvetica Neue', Arial, sans-serif; color: #111827; transform-origin: top;
      animation: demo-open 0.18s ease-out; }
    #demo-dropdown [role='option'] { padding: 6px 14px; cursor: default; }
    #demo-dropdown [role='option'][aria-selected='true'] { font-weight: 500; }
    #demo-dropdown [role='option']:hover, #demo-dropdown [role='option'].active { background: #2563eb; color: #ffffff; }
    #demo-chapter { position: fixed; top: 76px; right: 44px; z-index: 2147482950; padding: 8px 16px;
      background: #1d4ed8; color: #ffffff; border-radius: 6px; pointer-events: none;
      font: 500 20px/1.3 Roboto, 'Helvetica Neue', Arial, sans-serif; animation: demo-chapter 4s ease forwards; }
    @keyframes demo-chapter { 0% { opacity: 0; transform: translateY(-6px); } 8% { opacity: 1; transform: none; }
      88% { opacity: 1; } 100% { opacity: 0; } }
    @keyframes demo-open { from { opacity: 0; transform: scaleY(0.85); } to { opacity: 1; transform: scaleY(1); } }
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
    dropdown: (select) => {
      const list = element('demo-dropdown')
      const box = select.getBoundingClientRect()
      list.style.left = `${box.left}px`
      list.style.top = `${box.bottom + 4}px`
      list.style.minWidth = `${Math.max(box.width, 150)}px`
      list.setAttribute('role', 'listbox')
      list.replaceChildren(
        ...Array.from(select.options).map((option) => {
          const item = document.createElement('div')
          item.setAttribute('role', 'option')
          item.setAttribute('aria-selected', String(option.selected))
          item.textContent = option.text
          return item
        }),
      )
    },
    closeDropdown: () => document.getElementById('demo-dropdown')?.remove(),
    // The pointer is drawn every display frame along a curve with ease-in-out timing, so its path is smooth in the
    // recording. Options of the drawn drop-down light up as the pointer passes over them.
    glide: ({ from, control, to, milliseconds }) =>
      new Promise((resolve) => {
        const cursor = element('demo-cursor')
        const started = performance.now()
        const step = (now: number) => {
          const linear = Math.min(1, (now - started) / milliseconds)
          const t = linear < 0.5 ? 4 * linear ** 3 : 1 - (-2 * linear + 2) ** 3 / 2
          const x = (1 - t) ** 2 * from.x + 2 * (1 - t) * t * control.x + t ** 2 * to.x
          const y = (1 - t) ** 2 * from.y + 2 * (1 - t) * t * control.y + t ** 2 * to.y
          cursor.style.left = `${x}px`
          cursor.style.top = `${y}px`
          document.querySelectorAll('#demo-dropdown [role="option"]').forEach((option) => {
            const box = option.getBoundingClientRect()
            option.classList.toggle('active', x >= box.left && x <= box.right && y >= box.top && y <= box.bottom)
          })
          if (linear < 1) {
            window.requestAnimationFrame(step)
          } else {
            resolve()
          }
        }
        window.requestAnimationFrame(step)
      }),
    chapter: (text) => {
      document.getElementById('demo-chapter')?.remove()
      element('demo-chapter').textContent = text
    },
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', install)
  } else {
    install()
  }
}
