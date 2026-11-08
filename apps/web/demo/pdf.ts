import { readFile } from 'node:fs/promises'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { chromium } from '@playwright/test'

type Deliverable = {
  readonly title: string
  readonly source: string
  readonly output: string
  readonly maximumPages?: number
  readonly footer: 'document' | 'page-number'
}

const OUTPUT_DIR = resolve(process.env['DEMO_OUTPUT_DIR'] ?? '../../docs/round-2/out')
const SOURCE_DIR = resolve(process.env['DEMO_SOURCE_DIR'] ?? '../../docs/round-2/sources')
const DELIVERABLES: readonly Deliverable[] = [
  {
    title: 'User Journey',
    source: 'user-journey.html',
    output: 'user-journey.pdf',
    maximumPages: 2,
    footer: 'page-number',
  },
  { title: 'AI Journal', source: 'ai-journal.html', output: 'ai-journal.pdf', footer: 'page-number' },
  {
    title: 'System Context Diagram',
    source: 'system-context.html',
    output: 'system-context-diagram.pdf',
    maximumPages: 2,
    footer: 'page-number',
  },
]

function pageNumber(): string {
  return (
    '<div style="width:100%;text-align:center;font-family:\'Times New Roman\',\'Liberation Serif\',serif;font-size:11pt">' +
    '<span class="pageNumber"></span></div>'
  )
}

function footer(title: string): string {
  const style =
    "width:100%;margin:0 11mm;display:flex;justify-content:space-between;font-family:'IBM Plex Sans',Arial;" +
    'font-size:7px;color:#64748b;border-top:0.25mm solid #cbd5e1;padding-top:1.5mm'
  return (
    `<div style="${style}"><span>Lookout &middot; ${title}</span><span>Team Old Men &middot; Round 2</span>` +
    '<span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>'
  )
}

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
      await page.pdf({
        path,
        preferCSSPageSize: true,
        printBackground: true,
        displayHeaderFooter: true,
        headerTemplate: '<span></span>',
        footerTemplate: deliverable.footer === 'document' ? footer(deliverable.title) : pageNumber(),
      })
      const pages = pageCount(await readFile(path))
      if (deliverable.maximumPages !== undefined && pages > deliverable.maximumPages) {
        throw new Error(`${deliverable.output} has ${pages} pages; the limit is ${deliverable.maximumPages}.`)
      }
      console.log(`${deliverable.output}: ${pages} pages`)
    }
  } finally {
    await browser.close()
  }
}

await main()
