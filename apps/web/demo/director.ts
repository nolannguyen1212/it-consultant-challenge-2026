import type { Locator, Page } from '@playwright/test'

export type Cue = {
  readonly scene: string
  readonly text: string
  readonly start: number
  readonly end: number
}

const MILLISECONDS_PER_WORD = 330
const MINIMUM_READING_MILLISECONDS = 2800
const EXTRA_READING_MILLISECONDS = 1400
const CURSOR_TRAVEL_MILLISECONDS = 700
const SETTLE_MILLISECONDS = 1600

export function readingTime(text: string): number {
  const words = text.split(/\s+/).filter(Boolean).length
  return Math.max(MINIMUM_READING_MILLISECONDS, words * MILLISECONDS_PER_WORD + EXTRA_READING_MILLISECONDS)
}

export class Director {
  readonly page: Page
  readonly startedAt: number
  readonly cues: Cue[] = []
  scene = ''
  firstFrameAt: number | null = null
  private open: { readonly scene: string; readonly text: string; readonly start: number } | null = null

  constructor(page: Page, startedAt: number) {
    this.page = page
    this.startedAt = startedAt
  }

  elapsed(): number {
    return Date.now() - this.startedAt
  }

  startScene(name: string): void {
    this.scene = name
  }

  async say(text: string, extraMilliseconds = 0): Promise<void> {
    this.closeCue()
    await this.page.evaluate((caption) => window.demo.caption(caption), text)
    this.open = { scene: this.scene, text, start: this.elapsed() }
    await this.page.waitForTimeout(readingTime(text) + extraMilliseconds)
  }

  async silence(): Promise<void> {
    this.closeCue()
    await this.page.evaluate(() => window.demo.caption(''))
  }

  async card(title: string, lines: readonly string[]): Promise<void> {
    await this.silence()
    await this.page.evaluate(([heading, items]) => window.demo.card(heading, items), [title, lines] as const)
    this.firstFrameAt ??= this.elapsed()
    const text = [title, ...lines].join(' ')
    this.open = { scene: this.scene, text, start: this.elapsed() }
    await this.page.waitForTimeout(readingTime(text))
    this.closeCue()
    await this.page.evaluate(() => window.demo.clearCard())
  }

  async highlight(target: Locator, label = ''): Promise<void> {
    await this.centre(target)
    const handle = await target.elementHandle()
    if (handle === null) {
      throw new Error(`Cannot highlight an element that is not on the page: ${target.toString()}`)
    }
    await this.page.evaluate(([element, tag]) => window.demo.highlight(element, tag), [handle, label] as const)
    await handle.dispose()
  }

  async clearHighlight(): Promise<void> {
    await this.page.evaluate(() => window.demo.clearHighlight())
  }

  async click(target: Locator): Promise<void> {
    await this.clearHighlight()
    await this.centre(target)
    const box = await target.boundingBox()
    if (box === null) {
      throw new Error(`Cannot click an element that is not visible: ${target.toString()}`)
    }
    await this.page.evaluate(([x, y]) => window.demo.pointTo(x, y), [box.x + box.width / 2, box.y + box.height / 2] as const)
    await this.page.waitForTimeout(CURSOR_TRAVEL_MILLISECONDS)
    await this.page.evaluate(() => window.demo.ripple())
    await target.click()
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  async navigate(label: string): Promise<void> {
    await this.click(this.page.getByRole('navigation').getByRole('link', { name: label, exact: true }))
  }

  async advance(preset: string, expectedPosition: string): Promise<void> {
    const button = this.page.getByTestId(`preset-${preset}`)
    if ((await button.count()) === 0) {
      return
    }
    await this.click(button)
    await this.page.getByTestId('simulator-position').getByText(expectedPosition).waitFor({ timeout: 90_000 })
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  async selectCountry(name: string): Promise<void> {
    await this.clearHighlight()
    const select = this.page.getByTestId('country-select')
    const box = await select.boundingBox()
    if (box !== null) {
      await this.page.evaluate(([x, y]) => window.demo.pointTo(x, y), [box.x + box.width / 2, box.y + box.height / 2] as const)
      await this.page.waitForTimeout(CURSOR_TRAVEL_MILLISECONDS)
      await this.page.evaluate(() => window.demo.ripple())
    }
    await select.selectOption({ label: name })
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  private async centre(target: Locator): Promise<void> {
    await target.evaluate((element) => element.scrollIntoView({ block: 'center', behavior: 'instant' }))
    await this.page.waitForTimeout(300)
  }

  finish(): void {
    this.closeCue()
  }

  private closeCue(): void {
    if (this.open !== null) {
      this.cues.push({ scene: this.open.scene, text: this.open.text, start: this.open.start, end: this.elapsed() })
      this.open = null
    }
  }
}
