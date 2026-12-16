import { expect, test } from '@nuxt/test-utils/playwright'

test('the example and confirmation boxes follow the theme colors', async ({ page, goto }) => {
  await goto('/neu', { waitUntil: 'hydration' })
  await page.locator('html').evaluate((html) => html.setAttribute('data-theme', 'dark'))

  const example = page.getByRole('figure').filter({ hasText: 'So kann ein Diktat aussehen' })
  const checkbox = page.getByRole('checkbox', { name: /Der Text ist erfunden/ })
  const confirmation = checkbox.locator('..')

  for (const box of [example, confirmation]) {
    await expect(box).toHaveCSS('background-color', 'rgb(20, 23, 24)')
    await expect(box).toHaveCSS('border-top-color', 'rgb(70, 81, 78)')
  }
  await expect(confirmation).toHaveCSS('color', 'rgb(245, 245, 245)')
  await expect(checkbox).toHaveCSS('accent-color', 'rgb(113, 226, 202)')
})
