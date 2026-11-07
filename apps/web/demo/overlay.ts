export type DemoOverlay = {
  readonly caption: (text: string) => void
  readonly card: (title: string, lines: readonly string[]) => void
  readonly clearCard: () => void
  readonly highlight: (target: Element, label: string) => void
  readonly clearHighlight: () => void
  readonly pointTo: (x: number, y: number) => void
  readonly ripple: () => void
}

declare global {
  interface Window {
    demo: DemoOverlay
  }
}

export function installOverlay(): void {
  const css = `
    #demo-caption { position: fixed; left: 50%; bottom: 84px; transform: translateX(-50%); max-width: 1120px;
      padding: 14px 26px; border-radius: 12px; background: rgba(15, 23, 42, 0.94); color: #f8fafc;
      font: 600 24px/1.4 Inter, system-ui, sans-serif; text-align: center; z-index: 2147483000;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35); pointer-events: none; }
    #demo-caption:empty { display: none; }
    #demo-card { position: fixed; inset: 0; z-index: 2147483100; display: flex; flex-direction: column;
      justify-content: center; padding: 0 140px; background: #0f172a; color: #f8fafc;
      font-family: Inter, system-ui, sans-serif; }
    #demo-card h1 { font-size: 46px; margin: 0 0 28px; line-height: 1.2; }
    #demo-card ul { margin: 0; padding: 0; list-style: none; display: grid; gap: 16px; }
    #demo-card li { font-size: 26px; line-height: 1.4; padding-left: 22px; border-left: 4px solid #f59e0b; }
    #demo-highlight { position: fixed; z-index: 2147482900; border: 4px solid #f59e0b; border-radius: 10px;
      box-shadow: 0 0 0 9999px rgba(15, 23, 42, 0.32); pointer-events: none; }
    #demo-highlight span { position: absolute; right: -4px; top: -40px; padding: 4px 12px; border-radius: 8px;
      background: #f59e0b; color: #111827; font: 700 18px/1.4 Inter, system-ui, sans-serif; white-space: nowrap; }
    #demo-cursor { position: fixed; z-index: 2147483050; width: 22px; height: 22px; margin: -11px 0 0 -11px;
      border-radius: 50%; background: rgba(245, 158, 11, 0.55); border: 2px solid #f59e0b; pointer-events: none;
      transition: left 0.6s ease, top 0.6s ease; left: 50%; top: 50%; }
    #demo-cursor.click { animation: demo-ripple 0.45s ease-out; }
    @keyframes demo-ripple { from { box-shadow: 0 0 0 0 rgba(245, 158, 11, 0.7); }
      to { box-shadow: 0 0 0 26px rgba(245, 158, 11, 0); } }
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
    element('demo-cursor')
  }

  window.demo = {
    caption: (text) => {
      element('demo-caption').textContent = text
    },
    card: (title, lines) => {
      const card = element('demo-card')
      card.replaceChildren()
      const heading = document.createElement('h1')
      heading.textContent = title
      const list = document.createElement('ul')
      lines.forEach((line) => {
        const item = document.createElement('li')
        item.textContent = line
        list.appendChild(item)
      })
      card.append(heading, list)
    },
    clearCard: () => document.getElementById('demo-card')?.remove(),
    highlight: (target, label) => {
      const highlight = element('demo-highlight')
      const padding = 6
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
      highlight.replaceChildren()
      if (label) {
        const tag = document.createElement('span')
        tag.textContent = label
        highlight.appendChild(tag)
      }
    },
    clearHighlight: () => document.getElementById('demo-highlight')?.remove(),
    pointTo: (x, y) => {
      const cursor = element('demo-cursor')
      cursor.style.left = `${x}px`
      cursor.style.top = `${y}px`
    },
    ripple: () => {
      const cursor = element('demo-cursor')
      cursor.classList.remove('click')
      void cursor.offsetWidth
      cursor.classList.add('click')
    },
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', install)
  } else {
    install()
  }
}
