import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { chromium } from '@playwright/test'
import { Director, type Cue } from './director.ts'
import { installOverlay } from './overlay.ts'
import { tellStory } from './story.ts'
import { mixNarration } from './voice.ts'

const BASE_URL = process.env['DEMO_BASE_URL'] ?? 'http://localhost:5173'
const OUTPUT_DIR = resolve(process.env['DEMO_OUTPUT_DIR'] ?? '../../docs/round-2/deliverables')
const VIEWPORT = { width: 1440, height: 900 }
const MAX_SECONDS = 7 * 60
const DEMO_START = '2026-11-16T06:00:00+01:00'
// DEMO_CAPTIONS=off leaves captions out of the picture for an editor to add from the subtitles file.
const CAPTIONS = process.env['DEMO_CAPTIONS'] !== 'off'
// DEMO_NARRATION=on speaks every caption in the Google Translate voice and adds the track to the video.
const NARRATION = process.env['DEMO_NARRATION'] === 'on'
const NARRATION_DIR = resolve(process.env['DEMO_NARRATION_DIR'] ?? join(OUTPUT_DIR, 'narration'))
const FADE_SECONDS = 0.5
const NAME = process.env['DEMO_VIDEO_NAME'] ?? 'MVP'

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
    .filter((cue) => !cue.onCard)
    .map((cue, index) => `${index + 1}\n${timestamp(cue.start - offset)} --> ${timestamp(cue.end - offset)}\n${cue.text}\n`)
    .join('\n')
}

function transcript(director: Director, offset: number): string {
  const lines = [
    '# MVP video transcript',
    '',
    'The English captions and narration, in order. Times are from the start of the video.',
    '',
    '## Chapters',
    '',
    '00:00 Intro',
    ...director.chapters.map((chapter) => `${minutes(chapter.start - offset)} ${chapter.title}`),
  ]
  let chapter = ''
  for (const cue of director.cues) {
    const title = cue.chapter === '' ? 'Intro' : cue.chapter
    if (title !== chapter) {
      chapter = title
      lines.push('', `## ${chapter}`, '')
    }
    lines.push(`- ${minutes(cue.start - offset)} ${cue.text}`)
  }
  return `${lines.join('\n')}\n`
}

function minutes(milliseconds: number): string {
  return timestamp(milliseconds).slice(3, 8)
}

// Chapters and captions in seconds from the start of the video, for laying out an edit.
function cueSheet(director: Director, offset: number): string {
  const seconds = (milliseconds: number) => Math.max(0, milliseconds - offset) / 1000
  const sheet = {
    chapters: director.chapters.map((chapter) => ({ title: chapter.title, start: seconds(chapter.start) })),
    cues: director.cues.map((cue) => ({
      chapter: cue.chapter,
      text: cue.text,
      start: seconds(cue.start),
      end: seconds(cue.end),
      onCard: cue.onCard,
    })),
  }
  return `${JSON.stringify(sheet, null, 2)}\n`
}

function durationOf(path: string): number {
  return Number(
    execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).toString().trim(),
  )
}

async function record(): Promise<void> {
  mkdirSync(OUTPUT_DIR, { recursive: true })
  if (NARRATION) {
    mkdirSync(NARRATION_DIR, { recursive: true })
  }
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
  const director = new Director(page, Date.now(), { captions: CAPTIONS, narrationDir: NARRATION ? NARRATION_DIR : null })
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
  const mp4 = join(OUTPUT_DIR, `${NAME}.mp4`)
  const picture = NARRATION ? join(rawDir, 'picture.mp4') : mp4
  const length = durationOf(rawPath) - offset / 1000
  const fades = `fade=t=in:d=${FADE_SECONDS},fade=t=out:st=${(length - FADE_SECONDS).toFixed(2)}:d=${FADE_SECONDS}`
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-ss', (offset / 1000).toFixed(2), '-i', rawPath, '-vf', fades,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', picture,
  ])
  if (NARRATION) {
    const voice = join(OUTPUT_DIR, `${NAME} narration.m4a`)
    const spoken = director.cues.flatMap((cue) => (cue.audio === null ? [] : [{ path: cue.audio, at: cue.start - offset }]))
    mixNarration(spoken, durationOf(picture), voice)
    execFileSync('ffmpeg', [
      '-y', '-loglevel', 'error', '-i', picture, '-i', voice,
      '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', mp4,
    ])
  }
  writeFileSync(join(OUTPUT_DIR, `${NAME}.srt`), subtitles(director.cues, offset))
  writeFileSync(join(OUTPUT_DIR, `${NAME} transcript.md`), transcript(director, offset))
  writeFileSync(join(OUTPUT_DIR, `${NAME} cues.json`), cueSheet(director, offset))
  const seconds = durationOf(mp4)
  console.log(`Video written to ${mp4} (${seconds.toFixed(0)} seconds, ${director.cues.length} captions)`)
  if (seconds > MAX_SECONDS) {
    throw new Error(`The video is ${seconds.toFixed(0)} seconds, longer than the 7 minutes the brief allows`)
  }
}

await record()
