import { expect, test } from '@nuxt/test-utils/playwright'
import { dictation, suggestion, supported } from './fixtures'

test('styles the change form inside the active suggestion at a narrow viewport', async ({
  page,
  goto,
}) => {
  await page.setViewportSize({ width: 320, height: 800 })
  const example = dictation('1', {
    suggestions: [suggestion('1', { fact_check: supported(12, 23) })],
  })
  await page.route('**/api/dictations', (route) => route.fulfill({ json: [example] }))
  await page.route('**/api/dictations/1', (route) => route.fulfill({ json: example }))

  await goto('/diktate/1', { waitUntil: 'hydration' })

  const card = page.getByRole('listitem', { name: /Fieber/ })
  const cardWidth = await card.evaluate((element) => element.getBoundingClientRect().width)
  await card.getByRole('button', { name: 'Ändern' }).click()
  await expect(card).toHaveAttribute('aria-current', 'true')

  const form = card.locator('form')
  const name = form.getByRole('textbox', { name: 'Name' })
  const type = form.getByRole('combobox', { name: 'Art' })
  await expect(name).toBeFocused()
  for (const control of [name, type]) {
    const label = control.locator('..')
    await expect(label).toHaveCSS('font-family', /IBM Plex Mono/)
    await expect(label).toHaveCSS('font-size', '12px')
    await expect(label).toHaveCSS('color', 'rgb(95, 103, 103)')
    await expect(control).toHaveCSS('font-family', /IBM Plex Sans/)
    await expect(control).toHaveCSS('font-size', '15px')
    await expect(control).toHaveCSS('background-color', 'rgb(244, 246, 245)')
    await expect(control).toHaveCSS('border-top', '1px solid rgb(169, 179, 176)')
    await expect(control).toHaveCSS('border-radius', '4px')
  }
  await expect(form.getByRole('button', { name: 'Änderung übernehmen' })).toHaveCSS(
    'background-color',
    'rgb(14, 60, 54)',
  )
  await expect(form.getByRole('button', { name: /Abbrechen/ })).toHaveCSS(
    'background-color',
    'rgba(0, 0, 0, 0)',
  )
  expect(await card.evaluate((element) => element.getBoundingClientRect().width)).toBe(cardWidth)
  expect(await card.evaluate((element) => element.scrollWidth)).toBeLessThanOrEqual(cardWidth)
})
