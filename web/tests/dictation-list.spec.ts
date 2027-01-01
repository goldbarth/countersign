import { expect, test } from '@nuxt/test-utils/playwright'
import type { DictationSummary } from '../app/utils/api'
import { dictation } from './fixtures'

function summary(id: string, changes: Partial<DictationSummary> = {}): DictationSummary {
  return {
    ...dictation(id),
    text_preview: 'Akute Schmerzen im Großzehengrundgelenk, passt zu einem Gichtanfall. '.repeat(2),
    suggestion_count: 12,
    close_review_count: 3,
    ...changes,
  }
}

test.beforeEach(async ({ page }) => {
  const dictations = [summary('1'), summary('2', { reviewed_at: '2026-11-30T10:00:00Z' })]
  await page.route('**/api/dictations', (route) => route.fulfill({ json: dictations }))
})

test('shows cards only for dictations to review', async ({ page, goto }) => {
  await goto('/', { waitUntil: 'hydration' })

  const card = page.locator('a[href="/diktate/1"]')
  await expect(card).toHaveCSS('border-top-width', '1px')
  await expect(card).toHaveCSS('padding-top', '16px')

  const row = page.locator('a[href="/diktate/2"]')
  await expect(row).toHaveCSS('border-top-width', '0px')
  await expect(row).toHaveCSS('border-bottom-width', '1px')
})

test('stacks the row on a narrow screen', async ({ page, goto }) => {
  await page.setViewportSize({ width: 375, height: 800 })
  await goto('/', { waitUntil: 'hydration' })

  const row = page.locator('a[href="/diktate/1"]')
  const top = async (name: string) => (await row.locator(name).boundingBox())!.y
  const bottom = async (name: string) => {
    const box = (await row.locator(name).boundingBox())!
    return box.y + box.height
  }

  expect(await top('.status')).toBeLessThan(await bottom('.time'))
  expect(await top('.preview')).toBeGreaterThanOrEqual(await bottom('.status'))
  expect(await top('.link-text')).toBeGreaterThanOrEqual(await bottom('.preview'))

  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBe(0)
})

test('keeps time and status apart on a very narrow screen', async ({ page, goto }) => {
  await page.setViewportSize({ width: 320, height: 800 })
  await goto('/', { waitUntil: 'hydration' })

  const row = page.locator('a[href="/diktate/1"]')
  const time = (await row.locator('.time').boundingBox())!
  const status = (await row.locator('.status-dot').boundingBox())!

  expect(status.x).toBeGreaterThanOrEqual(time.x + time.width + 8)
})
