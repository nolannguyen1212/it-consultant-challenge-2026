import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { chromium } from '@playwright/test'
import { Director, type Cue } from './director.ts'
import { installOverlay } from './overlay.ts'
import { tellStory } from './story.ts'
import { durationSeconds, mixNarration } from './voice.ts'

const BASE_URL = process.env['DEMO_BASE_URL'] ?? 'http://localhost:5173'
const OUTPUT_DIR = resolve(process.env['DEMO_OUTPUT_DIR'] ?? '../../docs/round-2/deliverables')
const VIEWPORT = { width: 1440, height: 900 }
const MAX_SECONDS = 7 * 60
const DEMO_START = '2026-11-16T06:00:00+01:00'
const FADE_SECONDS = 0.5
const NAME = 'MVP'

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

async function record(): Promise<void> {
  mkdirSync(OUTPUT_DIR, { recursive: true })
  const workDir = mkdtempSync(join(tmpdir(), 'lookout-video-'))
  const browser = await chromium.launch()
  const context = await browser.newContext({
    baseURL: BASE_URL,
    locale: 'en-US',
    viewport: VIEWPORT,
    recordVideo: { dir: workDir, size: VIEWPORT },
  })
  await context.addInitScript(installOverlay)
  const page = await context.newPage()
  const director = new Director(page, Date.now(), workDir)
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
  const recording = await video.path()
  const mp4 = join(OUTPUT_DIR, `${NAME}.mp4`)
  const picture = join(workDir, 'picture.mp4')
  const length = durationSeconds(recording) - offset / 1000
  const fades = `fade=t=in:d=${FADE_SECONDS},fade=t=out:st=${(length - FADE_SECONDS).toFixed(2)}:d=${FADE_SECONDS}`
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-ss', (offset / 1000).toFixed(2), '-i', recording, '-vf', fades,
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', picture,
  ])
  const narration = join(workDir, 'narration.m4a')
  const spoken = director.cues.map((cue) => ({ path: cue.audio, at: cue.start - offset }))
  mixNarration(spoken, durationSeconds(picture), narration)
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error', '-i', picture, '-i', narration,
    '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', mp4,
  ])
  writeFileSync(join(OUTPUT_DIR, `${NAME}.srt`), subtitles(director.cues, offset))
  writeFileSync(join(OUTPUT_DIR, `${NAME} transcript.md`), transcript(director, offset))
  const seconds = durationSeconds(mp4)
  console.log(`Video written to ${mp4} (${seconds.toFixed(0)} seconds, ${director.cues.length} captions)`)
  if (seconds > MAX_SECONDS) {
    throw new Error(`The video is ${seconds.toFixed(0)} seconds, longer than the 7 minutes the brief allows`)
  }
}

await record()
