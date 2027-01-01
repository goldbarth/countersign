import { expect, test } from '@nuxt/test-utils/playwright'
import { dictation } from './fixtures'

test.use({ timezoneId: 'Europe/Berlin' })

test('shows only the index form at /', async ({ page, goto }) => {
  await goto('/', { waitUntil: 'hydration' })

  await expect(page.getByRole('textbox', { name: 'Neues Diktat' })).toHaveCount(0)
  await expect(page.getByRole('navigation', { name: 'Diktate' })).toHaveCount(1)
})

test('shows only the new dictation form at /neu', async ({ page, goto }) => {
  await goto('/neu', { waitUntil: 'hydration' })

  await expect(page.getByRole('textbox', { name: 'Neues Diktat' })).toBeVisible()
  await expect(page.getByRole('navigation', { name: 'Diktate' })).toHaveCount(0)
})

test('shows the dictation review at /diktate/1', async ({ page, goto }) => {
  const example = dictation('1')

  await page.route('**/api/dictations', (route) => route.fulfill({ json: [example] }))
  await page.route('**/api/dictations/1', (route) => route.fulfill({ json: example }))

  await goto('/diktate/1', { waitUntil: 'hydration' })

  await expect(page.getByText(example.text, { exact: true })).toBeVisible()
})

test('only sends a confirmed, non-empty dictation with Ctrl+Enter and returns to /', async ({
  page,
  goto,
}) => {
  const example = dictation('1', { text: 'Kein Fieber.', status: 'waiting' })
  const sent: unknown[] = []
  await page.route('**/api/dictations', (route) => {
    if (route.request().method() === 'POST') {
      sent.push(route.request().postDataJSON())
      return route.fulfill({ status: 202, json: example })
    }
    return route.fulfill({ json: [example] })
  })

  await goto('/neu', { waitUntil: 'hydration' })

  const textarea = page.getByRole('textbox', { name: 'Neues Diktat' })
  const checkbox = page.getByRole('checkbox')
  const button = page.getByRole('button', { name: /Diktat senden/ })
  const status = page.locator('form').getByRole('status')

  await expect(button).toBeDisabled()
  await expect(status).toHaveText('Erst Text eingeben und bestätigen.')
  await textarea.press('Control+Enter')
  expect(sent).toEqual([])

  await checkbox.check()
  await textarea.fill('   ')
  await expect(button).toBeDisabled()
  await expect(status).toHaveText('Erst Text eingeben.')
  await checkbox.press('Control+Enter')
  expect(sent).toEqual([])

  await checkbox.uncheck()
  await textarea.fill(example.text)
  await expect(button).toBeDisabled()
  await expect(status).toHaveText('Erst bestätigen.')
  await textarea.press('Control+Enter')
  expect(sent).toEqual([])

  await checkbox.check()
  await expect(button).toBeEnabled()
  await expect(status).toHaveText('Bereit zum Senden.')
  await checkbox.press('Control+Enter')

  await expect(page).toHaveURL(new URL('/', page.url()).href)
  expect(sent).toEqual([{ text: example.text }])
})

/* routing: index -> dictation -> browser-back -> index */
test('shows only the index form at / after browser-back', async ({ page, goto }) => {
  const example = dictation('1')

  await page.route('**/api/dictations', (route) => route.fulfill({ json: [example] }))
  await page.route('**/api/dictations/1', (route) => route.fulfill({ json: example }))

  await goto('/', { waitUntil: 'hydration' })

  const list = page.getByRole('navigation', { name: 'Diktate' })
  await list.getByRole('link', { name: 'Prüfen' }).click()
  await expect(page).toHaveURL(/\/diktate\/1$/)

  await page.goBack()
  await expect(list).toBeVisible()
})

test('groups the dictations at / and links to them', async ({ page, goto }) => {
  const at = (minute: number) => `2026-11-30T08:0${minute}:00Z`
  const dictations = [
    dictation('1', { status: 'waiting', created_at: at(1) }),
    dictation('2', { status: 'running', created_at: at(2) }),
    dictation('3', { status: 'failed', created_at: at(3) }),
    dictation('4', { status: 'ready', created_at: at(4) }),
    dictation('5', { created_at: at(5), reviewed_at: '2026-11-30T10:00:00Z' }),
    dictation('6', { created_at: at(6), is_test: true }),
  ]
  await page.route('**/api/dictations', (route) => route.fulfill({ json: dictations }))

  await goto('/', { waitUntil: 'hydration' })

  await expect(page.getByRole('link', { name: 'Neues Diktat' })).toHaveAttribute('href', '/neu')

  // group, time, status, link text, link target
  const rows = [
    ['Zu prüfen', '09:04', 'bereit', 'Prüfen', '/diktate/4'],
    ['Zu prüfen', '09:06', 'bereit', 'Prüfen', '/diktate/6'],
    ['In Arbeit', '09:01', 'wartet', 'Lesen', '/diktate/1'],
    ['In Arbeit', '09:02', 'läuft', 'Lesen', '/diktate/2'],
    ['In Arbeit', '09:03', 'fehlgeschlagen', 'Ansehen', '/diktate/3'],
    ['Gegengezeichnet', '09:05', 'gegengezeichnet', 'Ansehen', '/diktate/5'],
  ]

  for (const [group, time, status, link, href] of rows) {
    const section = page.getByRole('region', { name: group })
    const count = rows.filter(([other]) => other === group).length
    await expect(section.getByRole('heading')).toContainText(`${count}`)

    const row = section.getByRole('listitem').filter({ hasText: time })
    await expect(row).toContainText(status)
    await expect(row.getByRole('link', { name: link })).toHaveAttribute('href', href)
  }

  await expect(page.getByRole('listitem').filter({ hasText: '09:06' })).toContainText('Testdiktat')
})
