import { createHash } from 'node:crypto'
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import type { Locator, Page } from '@playwright/test'
import { duration, speak } from './voice.ts'

export type Cue = {
  readonly chapter: string
  readonly text: string
  readonly start: number
  readonly end: number
  // The spoken line for this caption, when the video is narrated.
  readonly audio: string | null
  // Spoken over a title card, which already shows the words, so it is left out of the subtitles.
  readonly onCard: boolean
}

export type DirectorOptions = {
  // Burn captions into the picture. Off when an editor adds them afterwards from the subtitles file.
  readonly captions: boolean
  // Where narration clips go, or null for a silent video.
  readonly narrationDir: string | null
}

export type Chapter = {
  readonly title: string
  readonly start: number
}

const MILLISECONDS_PER_WORD = 290
const MINIMUM_CAPTION_MILLISECONDS = 1900
const EXTRA_CAPTION_MILLISECONDS = 900
const MAXIMUM_CAPTION_CHARACTERS = 78
const SETTLE_MILLISECONDS = 1400
const SCROLL_MILLISECONDS = 900
// The pointer glides along a slight curve, speeding up and slowing down like a hand, then rests before a click.
const MOUSE_FRAME_MILLISECONDS = 16
const HOVER_MILLISECONDS = 420
// A short breath after each spoken line, so lines do not run into each other.
const NARRATION_GAP_MILLISECONDS = 350

export function readingTime(text: string): number {
  const words = text.split(/\s+/).filter(Boolean).length
  return Math.max(MINIMUM_CAPTION_MILLISECONDS, words * MILLISECONDS_PER_WORD + EXTRA_CAPTION_MILLISECONDS)
}

export function captionLines(text: string): string[] {
  const sentences = text.match(/[^.!?]+[.!?]+["')]*\s*|[^.!?]+$/g) ?? [text]
  return sentences.flatMap((sentence) => splitLong(sentence.trim())).filter(Boolean)
}

function splitLong(sentence: string): string[] {
  if (sentence.length <= MAXIMUM_CAPTION_CHARACTERS) {
    return [sentence]
  }
  const middle = sentence.length / 2
  const breaks = [...sentence.matchAll(/[,;:] | (?:but|so|and|which|because) /g)]
    .map((match) => (match.index ?? 0) + (match[0].startsWith(' ') ? 0 : 1))
    .filter((index) => index > 20 && index < sentence.length - 20)
  const split = breaks.sort((left, right) => Math.abs(left - middle) - Math.abs(right - middle))[0]
  if (split === undefined) {
    return [sentence]
  }
  return [...splitLong(sentence.slice(0, split).trim()), ...splitLong(sentence.slice(split).trim())]
}

export class Director {
  readonly page: Page
  readonly startedAt: number
  readonly options: DirectorOptions
  readonly cues: Cue[] = []
  readonly chapters: Chapter[] = []
  firstFrameAt: number | null = null
  private chapterTitle = ''
  private mouse = { x: 720, y: 450 }
  private moves = 0

  constructor(page: Page, startedAt: number, options: DirectorOptions) {
    this.page = page
    this.startedAt = startedAt
    this.options = options
  }

  elapsed(): number {
    return Date.now() - this.startedAt
  }

  chapter(title: string): void {
    this.chapterTitle = title
    this.chapters.push({ title, start: this.elapsed() })
  }

  async pause(milliseconds: number): Promise<void> {
    await this.page.waitForTimeout(milliseconds)
  }

  async say(text: string, extraMilliseconds = 0): Promise<void> {
    const lines = captionLines(text)
    for (const [index, line] of lines.entries()) {
      const voice = await this.voice(line)
      if (this.options.captions) {
        await this.page.evaluate((caption) => window.demo.caption(caption), line)
      }
      const start = this.elapsed()
      const spoken = voice === null ? 0 : voice.milliseconds + NARRATION_GAP_MILLISECONDS
      const pause = Math.max(readingTime(line), spoken) + (index === lines.length - 1 ? extraMilliseconds : 0)
      await this.page.waitForTimeout(pause)
      this.cues.push({ chapter: this.chapterTitle, text: line, start, end: this.elapsed(), audio: voice?.path ?? null, onCard: false })
    }
    if (this.options.captions) {
      await this.page.evaluate(() => window.demo.caption(''))
    }
  }

  // Fetched before the caption shows, so the wait matches the spoken length. Clips are kept by text between runs.
  private async voice(line: string): Promise<{ path: string; milliseconds: number } | null> {
    const directory = this.options.narrationDir
    if (directory === null) {
      return null
    }
    const path = join(directory, `${createHash('sha1').update(line).digest('hex').slice(0, 16)}.mp3`)
    return existsSync(path) ? { path, milliseconds: duration(path) } : speak(line, path)
  }

  async card(title: string, lines: readonly string[], milliseconds: number, spoken = ''): Promise<void> {
    const voice = spoken === '' ? null : await this.voice(spoken)
    await this.page.evaluate(([heading, items]) => window.demo.card(heading, items), [title, lines] as const)
    const start = this.elapsed()
    this.firstFrameAt ??= start
    await this.page.waitForTimeout(Math.max(milliseconds, voice === null ? 0 : voice.milliseconds + NARRATION_GAP_MILLISECONDS))
    if (spoken !== '') {
      this.cues.push({ chapter: this.chapterTitle, text: spoken, start, end: this.elapsed(), audio: voice?.path ?? null, onCard: true })
    }
    await this.page.evaluate(() => window.demo.clearCard())
  }

  async highlight(target: Locator): Promise<void> {
    await this.bringIntoView(target)
    const handle = await target.elementHandle()
    if (handle === null) {
      throw new Error(`Cannot highlight an element that is not on the page: ${target.toString()}`)
    }
    await this.page.evaluate((element) => window.demo.highlight(element), handle)
    await handle.dispose()
  }

  async clearHighlight(): Promise<void> {
    await this.page.evaluate(() => window.demo.clearHighlight())
  }

  async click(target: Locator): Promise<void> {
    await this.clearHighlight()
    await this.moveTo(target)
    await target.click()
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  async type(target: Locator, text: string): Promise<void> {
    await this.click(target)
    await target.pressSequentially(text, { delay: 140 })
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  // Typing into a date field depends on which part the click lands on, so the date is set whole after the click.
  async pickDate(target: Locator, isoDate: string): Promise<void> {
    await this.click(target)
    await target.fill(isoDate)
    if ((await target.inputValue()) !== isoDate) {
      throw new Error(`The date field did not take ${isoDate}`)
    }
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  // A menu item may carry a count after its label, such as the emails waiting for a person.
  async navigate(label: string): Promise<void> {
    const name = new RegExp(`^${label}(?: [0-9]+)?$`)
    await this.click(this.page.getByRole('navigation').getByRole('link', { name }))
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

  // A native drop-down list is drawn by the operating system and does not show in the recording, so the overlay draws
  // the same options under the field while the pointer picks one.
  async selectCountry(name: string): Promise<void> {
    const select = this.page.getByTestId('country-select')
    await this.clearHighlight()
    await this.moveTo(select)
    await this.page.mouse.down()
    await this.page.mouse.up()
    await select.evaluate((element) => window.demo.dropdown(element as HTMLSelectElement))
    await this.page.waitForTimeout(500)
    const option = this.page.locator('#demo-dropdown [role="option"]', { hasText: new RegExp(`^${name}$`) })
    await this.moveTo(option)
    await this.page.mouse.down()
    await this.page.mouse.up()
    await this.page.waitForTimeout(150)
    await this.page.evaluate(() => window.demo.closeDropdown())
    await select.selectOption({ label: name })
    await this.page.waitForTimeout(SETTLE_MILLISECONDS)
  }

  private async bringIntoView(target: Locator): Promise<void> {
    const inView = await target.evaluate((element) => {
      const box = element.getBoundingClientRect()
      return box.top >= 60 && box.bottom <= window.innerHeight - 170
    })
    if (!inView) {
      await target.evaluate((element) => element.scrollIntoView({ block: 'center', behavior: 'smooth' }))
      await this.page.waitForTimeout(SCROLL_MILLISECONDS)
    }
  }

  private async moveTo(target: Locator): Promise<void> {
    await this.bringIntoView(target)
    const box = await target.boundingBox()
    if (box === null) {
      throw new Error(`Cannot reach an element that is not visible: ${target.toString()}`)
    }
    this.moves += 1
    // Aim near the middle but not at its exact centre, as a hand would.
    const destination = {
      x: box.x + box.width * (0.5 + 0.18 * Math.sin(this.moves * 2.3)),
      y: box.y + box.height * (0.5 + 0.12 * Math.cos(this.moves * 1.7)),
    }
    await this.glide(destination)
    await this.page.waitForTimeout(HOVER_MILLISECONDS)
  }

  private async glide(destination: { x: number; y: number }): Promise<void> {
    const from = this.mouse
    const dx = destination.x - from.x
    const dy = destination.y - from.y
    const distance = Math.hypot(dx, dy)
    if (distance >= 2) {
      // A quadratic curve bowed to alternating sides, travelled with ease-in-out timing.
      const bend = Math.min(90, distance * 0.14) * (this.moves % 2 === 0 ? 1 : -1)
      const control = { x: from.x + dx / 2 - (dy / distance) * bend, y: from.y + dy / 2 + (dx / distance) * bend }
      const milliseconds = Math.min(1100, Math.max(420, 300 + distance * 0.6))
      const frames = Math.round(milliseconds / MOUSE_FRAME_MILLISECONDS)
      for (let frame = 1; frame <= frames; frame += 1) {
        const linear = frame / frames
        const t = linear < 0.5 ? 4 * linear ** 3 : 1 - (-2 * linear + 2) ** 3 / 2
        const x = (1 - t) ** 2 * from.x + 2 * (1 - t) * t * control.x + t ** 2 * destination.x
        const y = (1 - t) ** 2 * from.y + 2 * (1 - t) * t * control.y + t ** 2 * destination.y
        await this.page.mouse.move(x, y)
        await this.page.waitForTimeout(MOUSE_FRAME_MILLISECONDS)
      }
    }
    this.mouse = destination
  }
}
