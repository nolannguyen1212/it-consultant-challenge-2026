import type { Page } from '@playwright/test'
import type { Director } from './director.ts'

const CARD_MILLISECONDS = 4000

type EmailStatus = { readonly emailId: string; readonly status: string; readonly aiStatus: string }
const EXPECTED_EMAILS: Readonly<Record<string, string>> = {
  'email-001': 'ready_to_approve',
  'email-002': 'needs_manual_entry',
}

async function expectEmailsReadByAi(page: Page): Promise<void> {
  const emails: EmailStatus[] = await (await page.request.get('/api/emails')).json()
  for (const [emailId, expected] of Object.entries(EXPECTED_EMAILS)) {
    const email = emails.find((candidate) => candidate.emailId === emailId)
    if (email === undefined || email.aiStatus !== 'ok' || email.status !== expected) {
      throw new Error(
        `Claude did not read ${emailId} as the captions describe (status ${email?.status ?? 'missing'}, ` +
          `AI ${email?.aiStatus ?? 'missing'}). Check LLM_API_KEY and LLM_MODEL in .env, then run make video again.`,
      )
    }
  }
}

async function expectTask(page: Page, orderId: string): Promise<void> {
  for (let attempt = 0; attempt < 20; attempt += 1) {
    if ((await page.request.get(`/api/tasks/${orderId}`)).ok()) {
      return
    }
    await page.waitForTimeout(250)
  }
  throw new Error(`No task for order ${orderId}: the date entered for its email did not reach the rules`)
}

async function ratioOn(page: Page, testId: string): Promise<[string, string]> {
  const match = /(\d+) of (\d+)/.exec(await page.getByTestId(testId).innerText())
  return [match?.[1] ?? '0', match?.[2] ?? '0']
}

async function caughtEarlyCaption(page: Page): Promise<string> {
  const [caught, problems] = await ratioOn(page, 'kpi-caught-early')
  return `${caught} of ${problems} problems were caught a day early. The target is 60%.`
}

async function informedCaption(page: Page): Promise<string> {
  const [told, affected] = await ratioOn(page, 'kpi-informed')
  return `${told} of ${affected} affected customers were told. Each confirmed plan sends a text, so this grows as staff work the tasks.`
}

async function problem(director: Director): Promise<void> {
  await director.card(
    'Lookout',
    ['Catching problem deliveries before the truck leaves'],
    CARD_MILLISECONDS,
    'Lookout. Catching problem deliveries before the truck leaves.',
  )
  await director.chapter('The problem')
  await director.say('Order, stock, purchasing and transport data sit in separate systems.')
  await director.say('So late deliveries are found when the truck arrives.')
  await director.say('Lookout joins those systems, checks every order and acts early.')
  await director.say('It is built for the delivery coordinator in each store.')
  await director.say('The goal: flag 60% of problem deliveries a day before the truck leaves.')
}

async function howItWorks(director: Director, page: Page): Promise<void> {
  await director.navigate('Architecture')
  await director.chapter('How it works')
  await director.highlight(page.locator('.arch-column.outside'))
  await director.say('A simulator plays the source systems of three countries.')
  await director.say("We have no access to Company A's systems, so it stands in for them.")
  await director.highlight(page.locator('.arch-column.product'))
  await director.say('An adapter per country feeds one shared core: join, check with five rules, act.')
  await director.clearHighlight()
}

async function dataComingIn(director: Director, page: Page): Promise<void> {
  await director.navigate('Overview')
  await director.chapter('Data coming in')
  await director.say('Monday, 6 am in Sweden.')
  await page.getByLabel('Live speed').selectOption('5')
  await director.click(page.getByTestId('play'))
  await director.say('Data arrives as the week runs.', 3000)
  await director.click(page.getByTestId('pause'))
  await director.advance('Monday morning', 'Mon 16 Nov 08:00')
}

async function order1001(director: Director, page: Page): Promise<void> {
  await director.chapter('Order 1001')
  await director.say('This is the worked example from our proposal.')
  await director.highlight(page.getByTestId('alert-1001'))
  await director.say('The supplier confirms the mixer for Wednesday, after the truck leaves.')
  await director.click(page.getByTestId('alert-1001').getByRole('link'))
  await director.highlight(page.getByTestId('flag-SUPPLIER_LATE'))
  await director.say('The coordinator sees why, with a suggested fix.')
  await director.highlight(page.getByTestId('timeline'))
  await director.pause(2500)
  await director.highlight(page.getByTestId('plan-form'))
  await director.say('The split is already filled in.')
  await director.click(page.getByTestId('confirm-plan'))
  await director.highlight(page.getByTestId('checklist'))
  await director.say('Lookout only reads. It tells staff what to change in their systems.')
  await director.highlight(page.getByTestId('message'))
  await director.say('The customer gets a text. Two days to act instead of none.')
  await director.say('Texts were a stretch goal in our proposal. They are in, because the customer feels the delay.')
  await director.clearHighlight()
}

async function badData(director: Director, page: Page): Promise<void> {
  await director.advance('Monday noon', 'Mon 16 Nov 12:00')
  await director.navigate('Data quality')
  await director.chapter('Data quality')
  await director.highlight(page.getByTestId('quarantine'))
  await director.say('Records that cannot be trusted are set aside, so they raise no false alerts.')
  await director.clearHighlight()
}

async function supplierEmails(director: Director, page: Page): Promise<void> {
  await expectEmailsReadByAi(page)
  await director.navigate('Supplier emails')
  await director.chapter('Supplier emails and AI')
  await director.click(page.getByTestId('email-list').getByRole('link', { name: /PO-1006-1/ }))
  const roofTiles = page.getByTestId('email-email-001')
  await director.say('Claude reads each supplier email.')
  await director.say('This was a stretch goal in our proposal. We built it to show AI with a person in control.')
  await director.highlight(roofTiles.getByTestId('evidence'))
  await director.pause(2500)
  await director.highlight(roofTiles.getByTestId('checks'))
  await director.say('Every answer is checked against the order.')
  await director.click(roofTiles.getByTestId('approve'))
  await director.say('A person approves before the date counts.')
  await director.navigate('Tasks')
  await director.highlight(page.getByTestId('task-1006'))
  await director.say('Order 1006 is now flagged.')
  await director.highlight(page.getByTestId('emails-waiting'))
  await director.say('One email still waits for a person.')
  await director.navigate('Supplier emails')
  await director.click(page.getByTestId('email-list').getByRole('link', { name: /PO-1007-1/ }))
  const windows = page.getByTestId('email-email-002')
  await director.highlight(windows.getByTestId('checks'))
  await director.say('"Early next week" is not a date, so the AI does not guess one.')
  await director.say('The coordinator asks the supplier and enters Tuesday the 24th.')
  await director.pickDate(windows.getByLabel('Delivery date'), '2026-11-24')
  await director.click(windows.getByTestId('save-approve'))
  await expectTask(page, '1007')
  await director.navigate('Tasks')
  await director.highlight(page.getByTestId('task-1007'))
  await director.say('Order 1007 is flagged on Monday, four days before its Friday delivery.')
  await director.clearHighlight()
}

async function moreRules(director: Director, page: Page): Promise<void> {
  await director.advance('Monday evening', 'Mon 16 Nov 18:30')
  await director.advance('Tuesday morning', 'Tue 17 Nov 07:00')
  await director.navigate('Tasks')
  await director.chapter('The other rules')
  await director.highlight(page.getByTestId('tasks'))
  await director.say('By Tuesday, the other rules have fired, each with its reason.')
  await director.clearHighlight()
}

async function threeCountries(director: Director, page: Page): Promise<void> {
  await director.advance('Tuesday evening', 'Tue 17 Nov 19:00')
  await director.selectCountry('Norway')
  await director.navigate('Overview')
  await director.chapter('Three countries')
  await director.say('Our proposal piloted Sweden only. Denmark and Norway show one core with local settings.')
  await director.highlight(page.getByTestId('alert-3001'))
  await director.say('Norway uses its own setting: 36 hours instead of 24.')
  await director.selectCountry('Denmark')
  await director.navigate('Orders')
  await director.say('In Denmark, staff find an order in seconds, without searching systems.')
  await director.type(page.getByTestId('order-search'), 'Hansen')
  await director.click(page.getByTestId('order-2001').getByRole('link'))
  await director.highlight(page.getByTestId('timeline'))
  await director.pause(2500)
  await director.navigate('Tasks')
  await director.highlight(page.getByTestId('task-2002'))
  await director.say('Every store, in every country, works from the same task list.')
  await director.clearHighlight()
}

async function results(director: Director, page: Page): Promise<void> {
  await director.selectCountry('Sweden')
  await director.advance('End of week', 'Fri 20 Nov 18:00')
  await director.navigate('KPIs')
  await director.chapter('Results')
  await director.highlight(page.getByTestId('kpi-caught-early'))
  await director.say(await caughtEarlyCaption(page))
  await director.highlight(page.getByTestId('not-caught-early'))
  await director.say('This table shows why the rest could not be seen a day ahead.')
  await director.highlight(page.getByTestId('kpi-informed'))
  await director.say(await informedCaption(page))
  await director.highlight(page.getByTestId('store-comparison'))
  await director.say('Management can now compare stores side by side.')
  await director.clearHighlight()
}

async function thanks(director: Director): Promise<void> {
  await director.card('Thanks for watching', [], CARD_MILLISECONDS, 'Thanks for watching.')
}

export async function tellStory(director: Director, page: Page): Promise<void> {
  await problem(director)
  await howItWorks(director, page)
  await dataComingIn(director, page)
  await order1001(director, page)
  await badData(director, page)
  await supplierEmails(director, page)
  await moreRules(director, page)
  await threeCountries(director, page)
  await results(director, page)
  await thanks(director)
}
