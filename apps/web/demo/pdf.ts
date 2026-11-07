import { readFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { chromium } from '@playwright/test'

type Deliverable = {
  readonly source: string
  readonly output: string
  readonly maximumPages: number
}

const OUTPUT_DIR = resolve(process.env['DEMO_OUTPUT_DIR'] ?? '../../docs/round-2/deliverables')
const SOURCE_DIR = join(OUTPUT_DIR, 'sources')
const DELIVERABLES: readonly Deliverable[] = [
  { source: 'user-journey.html', output: 'User Journey.pdf', maximumPages: 2 },
  { source: 'system-context.html', output: 'System Context Diagram.pdf', maximumPages: 2 },
  { source: 'ai-journal.html', output: 'AI Journal.pdf', maximumPages: 2 },
]

function pageCount(pdf: Buffer): number {
  return pdf.toString('latin1').match(/\/Type\s*\/Page(?![a-z])/g)?.length ?? 0
}

async function main(): Promise<void> {
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    for (const deliverable of DELIVERABLES) {
      await page.goto(pathToFileURL(join(SOURCE_DIR, deliverable.source)).href, { waitUntil: 'networkidle' })
      const path = join(OUTPUT_DIR, deliverable.output)
      await page.pdf({ path, preferCSSPageSize: true, printBackground: true })
      const pages = pageCount(await readFile(path))
      if (pages > deliverable.maximumPages) {
        throw new Error(`${deliverable.output} has ${pages} pages; the limit is ${deliverable.maximumPages}.`)
      }
      console.log(`${deliverable.output}: ${pages} pages`)
    }
  } finally {
    await browser.close()
  }
}

await main()
