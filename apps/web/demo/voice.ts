import { execFileSync } from 'node:child_process'
import { writeFileSync } from 'node:fs'

// Narration in the Google Translate voice the team chose. One request per caption line (each is under 200 characters).
const VOICE_URL = 'https://translate.google.com/translate_tts'
const ATTEMPTS = 4

export type Voice = {
  readonly path: string
  readonly milliseconds: number
}

export async function speak(text: string, path: string): Promise<Voice> {
  const url = `${VOICE_URL}?ie=UTF-8&client=tw-ob&tl=en&q=${encodeURIComponent(text)}`
  let lastError = ''
  for (let attempt = 1; attempt <= ATTEMPTS; attempt += 1) {
    try {
      const response = await fetch(url, { headers: { 'User-Agent': 'Mozilla/5.0 (lookout demo recorder)' } })
      if (response.ok) {
        writeFileSync(path, Buffer.from(await response.arrayBuffer()))
        return { path, milliseconds: duration(path) }
      }
      lastError = `HTTP ${response.status}`
    } catch (error) {
      lastError = error instanceof Error ? error.message : String(error)
    }
    await new Promise((resolve) => setTimeout(resolve, attempt * 1000))
  }
  throw new Error(`No narration for "${text}": ${lastError}`)
}

export function duration(path: string): number {
  const seconds = execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
  return Math.round(Number(seconds.toString().trim()) * 1000)
}

// Lays every line's audio at its caption's start, on one track as long as the video.
export function mixNarration(lines: readonly { readonly path: string; readonly at: number }[], seconds: number, output: string): void {
  const inputs = lines.flatMap((line) => ['-i', line.path])
  const delayed = lines.map((line, index) => `[${index + 1}:a]adelay=${Math.max(0, Math.round(line.at))}:all=1[v${index}]`)
  const labels = ['[0:a]', ...lines.map((_, index) => `[v${index}]`)].join('')
  execFileSync('ffmpeg', [
    '-y', '-loglevel', 'error',
    '-f', 'lavfi', '-t', seconds.toFixed(2), '-i', 'anullsrc=r=48000:cl=stereo',
    ...inputs,
    '-filter_complex', `${delayed.join(';')};${labels}amix=inputs=${lines.length + 1}:duration=first:normalize=0[out]`,
    '-map', '[out]', '-c:a', 'aac', '-b:a', '160k', output,
  ])
}
