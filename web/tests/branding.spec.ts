import { expect, test } from '@nuxt/test-utils/playwright'

test('serves the Countersign icons for browser tabs and home-screen shortcuts', async ({
  page,
  goto,
}) => {
  await goto('/neu', { waitUntil: 'hydration' })

  for (const [selector, path, type] of [
    ['link[rel="icon"][type="image/svg+xml"]', '/icons/favicon.svg', /image\/svg\+xml/],
    [
      'link[rel="icon"][type="image/x-icon"]',
      '/icons/favicon.ico',
      /image\/(x-icon|vnd.microsoft.icon)/,
    ],
    ['link[rel="apple-touch-icon"]', '/icons/apple-touch-icon.png', /image\/png/],
  ] as const) {
    await expect(page.locator(selector)).toHaveAttribute('href', path)
    const response = await page.request.get(new URL(path, page.url()).href)
    await expect(response).toBeOK()
    expect(response.headers()['content-type']).toMatch(type)
  }

  const manifestLink = page.locator('link[rel="manifest"]')
  await expect(manifestLink).toHaveAttribute('href', '/manifest.webmanifest')
  const manifestUrl = new URL('/manifest.webmanifest', page.url())
  const manifest = await page.request.get(manifestUrl.href)
  await expect(manifest).toBeOK()
  const { icons } = await manifest.json()
  expect(icons).toEqual([
    { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
  ])
  for (const { src } of icons) {
    const response = await page.request.get(new URL(src, manifestUrl).href)
    await expect(response).toBeOK()
    expect(response.headers()['content-type']).toMatch(/image\/png/)
  }
})
