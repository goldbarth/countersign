import { expect, test } from '@nuxt/test-utils/playwright'
import { dictation } from './fixtures'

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

/* routing: index -> dictation -> browser-back -> index */
test('shows only the index form at / after browser-back', async ({ page, goto }) => {
  const example = dictation('1')

  await page.route('**/api/dictations', (route) => route.fulfill({ json: [example] }))
  await page.route('**/api/dictations/1', (route) => route.fulfill({ json: example }))

  await goto('/', { waitUntil: 'hydration' })

  const list = page.getByRole('navigation', { name: 'Diktate' })
  await list.getByRole('button').click()
  await expect(page).toHaveURL(/\/diktate\/1$/)

  await page.goBack()
  await expect(list).toBeVisible()
})
