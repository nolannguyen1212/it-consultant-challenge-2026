import type { Page } from '@playwright/test'
import type { Director } from './director.ts'

async function opening(director: Director): Promise<void> {
  director.startScene('Opening')
  await director.card('Lookout: catching problem deliveries before the truck leaves', [
    'Round 2 MVP of the fulfilment control layer proposed in Round 1',
    'Company A: building materials across Sweden, Denmark and Norway',
  ])
  await director.card('The problem', [
    'Order, stock, purchasing and transport data sit in separate systems in every country.',
    'Late or incomplete deliveries are found when the truck arrives, too late to act.',
    'Round 1 promise: find the problem with order 1001 on Monday, not on Wednesday.',
  ])
}

async function architecture(director: Director, page: Page): Promise<void> {
  director.startScene('Architecture')
  await director.navigate('Architecture')
  await director.say('Lookout is a read-only control layer on top of the systems each country already has.')
  await director.highlight(page.locator('.arch-column.outside'), 'Simulator')
  await director.say(
    'For the demo, a separate simulator plays the order, warehouse, purchasing and carrier systems of three countries.',
  )
  await director.highlight(page.locator('.arch-column.product'), 'The product')
  await director.say('The API joins every record into one timeline, checks it with five rules, and acts.')
  await director.say('Real connectors would replace the simulator without changing a line of the API.')
  await director.highlight(page.locator('.principles'), 'Principles')
  await director.say('AI assists, rules decide. One solution, with settings per country.')
  await director.clearHighlight()
}

async function liveData(director: Director, page: Page): Promise<void> {
  director.startScene('Data flowing in')
  await director.navigate('Overview')
  await director.say('Monday 06:00 in Sweden. Everything known so far has arrived, and no order is at risk yet.')
  await director.highlight(page.getByTestId('demo-bar'), 'Demo controls')
  await director.say('Live mode sends the prepared week bit by bit, as the source systems would.')
  await page.getByLabel('Live speed').selectOption('5')
  await director.click(page.getByTestId('play'))
  await director.say('The clock moves forward and each record is checked by the Swedish adapter as it arrives.', 1500)
  await director.click(page.getByTestId('pause'))
  await director.advance('Monday morning', 'Mon 16 Nov 08:00')
}

async function order1001(director: Director, page: Page): Promise<void> {
  director.startScene('Order 1001')
  await director.highlight(page.getByTestId('alert-1001'), 'New alert')
  await director.say('07:45: the supplier confirms the concrete mixer of order 1001 for Thursday.')
  await director.say('The customer was promised Wednesday. Lookout flags it on Monday morning.')
  await director.click(page.getByTestId('alert-1001').getByRole('link'))
  await director.highlight(page.getByTestId('flag-SUPPLIER_LATE'), 'Reason and suggested fix')
  await director.say('The coordinator sees why, from which system, and a suggested fix.')
  await director.highlight(page.getByTestId('timeline'), 'One timeline, four systems')
  await director.say('One timeline joins order system, warehouse, purchasing and carrier data.')
  await director.highlight(page.getByTestId('plan-form'), 'Prefilled plan')
  await director.say('The split is prefilled: cement and rebar on Wednesday, the mixer on Thursday.')
  await director.click(page.getByTestId('confirm-plan'))
  await director.highlight(page.getByTestId('checklist'), 'Read-only layer')
  await director.say('Lookout never writes into existing systems: it tells the coordinator what to change there.')
  await director.highlight(page.getByTestId('message'), 'Customer update')
  await director.say('The customer gets the new plan by SMS, built only from order facts, never from AI text.')
  await director.say('Two days to act instead of none. Nobody waits on site on Wednesday.')
  await director.clearHighlight()
}

async function dataQuality(director: Director, page: Page): Promise<void> {
  director.startScene('Data quality')
  await director.advance('Monday noon', 'Mon 16 Nov 12:00')
  await director.navigate('Data quality')
  await director.highlight(page.getByTestId('quarantine'), 'Set aside, not trusted')
  await director.say('Two records could not be trusted: an unknown order and an unknown carrier code.')
  await director.say('The adapter sets them aside instead of letting them trigger wrong alerts.')
  await director.clearHighlight()
}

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
        `Gemini did not read ${emailId} as the captions describe (status ${email?.status ?? 'missing'}, ` +
          `AI ${email?.aiStatus ?? 'missing'}). Check GEMINI_API_KEY and LLM_MODEL in .env, then run make video again.`,
      )
    }
  }
}

async function supplierEmails(director: Director, page: Page): Promise<void> {
  director.startScene('Supplier emails')
  await expectEmailsReadByAi(page)
  await director.navigate('Supplier emails')
  await director.say('Two supplier emails arrived. Gemini read each one as it came in.')
  await director.click(page.getByTestId('email-list').getByRole('link', { name: /PO-1006-1/ }))
  const roofTiles = page.getByTestId('email-email-001')
  await director.highlight(roofTiles.getByTestId('evidence'), 'Sentence the date comes from')
  await director.say('AI found the purchase order, the new date Friday 20 November, 400 tiles, and the exact sentence.')
  await director.highlight(roofTiles.getByTestId('checks'), 'Checked against known orders')
  await director.say('Eight explicit checks, not the model\'s confidence, decide whether it is ready to approve.')
  await director.click(roofTiles.getByTestId('approve'))
  await director.say('A person approves. Only now does the date reach the rules.')
  await director.navigate('Tasks')
  await director.highlight(page.getByTestId('task-1006'), 'Raised after approval')
  await director.say('Order 1006 was promised Thursday, so a new alert appears at once.')
  await director.navigate('Supplier emails')
  await director.click(page.getByTestId('email-list').getByRole('link', { name: /PO-1007-1/ }))
  const windows = page.getByTestId('email-email-002')
  await director.highlight(windows.getByTestId('checks'), 'No clear date')
  await director.say('This supplier only says "early next week". The date checks fail, so no alert is raised from a guess.')
  await director.say('The coordinator calls the supplier and enters the confirmed date by hand.')
  await windows.getByLabel('Delivery date').fill('2026-11-19')
  await director.click(windows.getByTestId('save-approve'))
  await director.clearHighlight()
}

async function otherRules(director: Director, page: Page): Promise<void> {
  director.startScene('Other rules')
  await director.advance('Monday evening', 'Mon 16 Nov 18:30')
  await director.advance('Tuesday morning', 'Tue 17 Nov 07:00')
  await director.navigate('Tasks')
  await director.highlight(page.getByTestId('tasks'), 'Five rules')
  await director.say('By Tuesday morning the other rules have fired: stock not reserved, picking not started, not dispatched, delivery failed.')
  await director.say('Problems that were fixed in time are resolved by the data itself.')
  await director.clearHighlight()
}

async function markets(director: Director, page: Page): Promise<void> {
  director.startScene('Three markets')
  await director.advance('Tuesday evening', 'Tue 17 Nov 19:00')
  await director.selectCountry('Norway')
  await director.navigate('Overview')
  await director.highlight(page.getByTestId('alert-3001'), 'Norwegian setting')
  await director.say('Norway runs the same rules with its own settings: stock must be reserved 36 hours before departure.')
  await director.say('With the Swedish 24 hours this order would still look fine. Same code, different setting.')
  await director.selectCountry('Denmark')
  await director.navigate('Orders')
  await director.say('In Denmark the main pain is manual work. A customer calls: where is my order?')
  await page.getByTestId('order-search').pressSequentially('Hansen', { delay: 120 })
  await director.click(page.getByTestId('order-2001').getByRole('link'))
  await director.highlight(page.getByTestId('timeline'), 'Answer from one screen')
  await director.say('Staff answer from one timeline instead of searching four systems.')
  await director.navigate('Tasks')
  await director.highlight(page.getByTestId('task-2002'), 'Same task list')
  await director.say('A failed Danish delivery lands in the same task list, handled the same way in every store.')
  await director.clearHighlight()
}

const TARGET_SHARE = 0.6

async function caughtEarlyCaption(page: Page): Promise<string> {
  const text = await page.getByTestId('kpi-caught-early').innerText()
  const match = /(\d+) of (\d+)/.exec(text)
  const caught = Number(match?.[1] ?? 0)
  const problems = Number(match?.[2] ?? 0)
  const verdict = problems > 0 && caught / problems >= TARGET_SHARE ? 'meeting' : 'below'
  return `This simulated week catches ${caught} of ${problems} problems a day early, ${verdict} the 60% target: the pilot measures exactly this.`
}

async function results(director: Director, page: Page): Promise<void> {
  director.startScene('Results')
  await director.selectCountry('Sweden')
  await director.advance('End of week', 'Fri 20 Nov 18:00')
  await director.navigate('KPIs')
  await director.highlight(page.getByTestId('kpi-caught-early'), 'Round 1 go / no-go measure')
  await director.say('Management sees the Round 1 measures: problems caught a day early, on time and complete, data quality.')
  await director.highlight(page.getByTestId('go-no-go'), 'Go / no-go')
  await director.say(await caughtEarlyCaption(page))
  await director.highlight(page.getByTestId('store-comparison'), 'Stores compared')
  await director.say('Stores can now be compared on the same measures, across all three countries.')
  await director.clearHighlight()
}

async function closing(director: Director): Promise<void> {
  director.startScene('Changes since Round 1')
  await director.card('What changed since Round 1, and why', [
    'AI reading of supplier emails moved from stretch into the MVP: it is where AI adds value, with a person approving.',
    'Denmark and Norway are connected with small data sets, to show one solution with settings per country.',
    'A simulator stands in for the source systems: the brief provides no systems or data.',
    'Customer SMS is a simulated outbox in English; supplier late now also covers a date equal to the promise.',
  ])
  director.startScene('Closing')
  await director.card('Join. Check. Act.', [
    'One timeline per order across every system.',
    'Every alert from a clear rule, with a reason and a suggested fix.',
    'A task for the store and an early update for the customer.',
  ])
}

export async function tellStory(director: Director, page: Page): Promise<void> {
  await opening(director)
  await architecture(director, page)
  await liveData(director, page)
  await order1001(director, page)
  await dataQuality(director, page)
  await supplierEmails(director, page)
  await otherRules(director, page)
  await markets(director, page)
  await results(director, page)
  await closing(director)
  director.finish()
}
