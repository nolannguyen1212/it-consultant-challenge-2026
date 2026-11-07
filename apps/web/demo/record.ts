import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { chromium } from '@playwright/test'
import { Director, type Cue } from './director.ts'
import { installOverlay } from './overlay.ts'
import { tellStory } from './story.ts'

const BASE_URL = process.env['DEMO_BASE_URL'] ?? 'http://localhost:5173'
const OUTPUT_DIR = resolve(process.env['DEMO_OUTPUT_DIR'] ?? '../../docs/round-2/deliverables')
const VIEWPORT = { width: 1440, height: 900 }
const MAX_SECONDS = 7 * 60
const DEMO_START = '2026-11-16T06:00:00+01:00'

function timestamp(milliseconds: number): string {
  const clamped = Math.max(0, Math.round(milliseconds))
  const hours = Math.floor(clamped / 3_600_000)
  const minutes = Math.floor((clamped % 3_600_000) / 60_000)
  const seconds = Math.floor((clamped % 60_000) / 1000)
  const rest = clamped % 1000
  const pad = (value: number, size = 2) => String(value).padStart(size, '0')
  return `${pad(hours)}:${pad(minutes)}:${pad(seconds)},${pad(rest, 3)}`
}

function subtitles(cues: readonly Cue[], offset: number): string {
  return cues
    .map((cue, index) => `${index + 1}\n${timestamp(cue.start - offset)} --> ${timestamp(cue.end - offset)}\n${cue.text}\n`)
    .join('\n')
}

function transcript(director: Director, offset: number): string {
  const lines = [
    '# MVP video transcript',
    '',
    'English captions shown on screen, in order. Times are from the start of the video.',
    '',
    '## Chapters',
    '',
    '00:00 Intro',
    ...director.chapters.map((chapter) => `${minutes(chapter.start - offset)} ${chapter.title}`),
  ]
  let chapter = ''
  for (const cue of director.cues) {
    if (cue.chapter !== chapter) {
      chapter = cue.chapter
      lines.push('', `## ${chapter}`, '')
    }
    lines.push(`- ${minutes(cue.start - offset)} ${cue.text}`)
  }
  return `${lines.join('\n')}\n`
}

function minutes(milliseconds: number): string {
  return timestamp(milliseconds).slice(3, 8)
}

async function record(): Promise<void> {
  mkdirSync(OUTPUT_DIR, { recursive: true })
  const rawDir = mkdtempSync(join(tmpdir(), 'lookout-video-'))
  const browser = await chromium.launch()
  const context = await browser.newContext({
    baseURL: BASE_URL,
    locale: 'en-US',
    viewport: VIEWPORT,
    recordVideo: { dir: rawDir, size: VIEWPORT },
  })
  await context.addInitScript(installOverlay)
  const page = await context.newPage()
  const director = new Director(page, Date.now())
  await page.goto(BASE_URL)
  await page.getByTestId('stores').waitFor()
  const status: { now: string | null } = await (await page.request.get('/api/status')).json()
  if (status.now !== DEMO_START) {
    throw new Error(`The demo must start from Monday 06:00, but the sources are synced to ${status.now}. Run make video, which resets first.`)
  }
  await tellStory(director, page)
  const video = page.video()
  await context.close()
  await browser.close()
  if (video === null) {
    throw new Error('Playwright did not record a video')
  }
  const offset = director.firstFrameAt ?? 0
  const rawPath = await video.path()
  const mp4 = join(OUTPUT_DIR, 'MVP.mp4')
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-ss', (offset / 1000).toFixed(2), '-i', rawPath,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', mp4,
  ])
  writeFileSync(join(OUTPUT_DIR, 'MVP.srt'), subtitles(director.cues, offset))
  writeFileSync(join(OUTPUT_DIR, 'MVP transcript.md'), transcript(director, offset))
  const seconds = Number(
    execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4]).toString().trim(),
  )
  console.log(`Video written to ${mp4} (${seconds.toFixed(0)} seconds, ${director.cues.length} captions)`)
  if (seconds > MAX_SECONDS) {
    throw new Error(`The video is ${seconds.toFixed(0)} seconds, longer than the 7 minutes the brief allows`)
  }
}

await record()
