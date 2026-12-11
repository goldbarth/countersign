// @vitest-environment node
import { globSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test, vi } from 'vitest'

const root = new URL('../', import.meta.url)
const oldToken = /(?<![\w-])--(?:desk|paper|ink|pen)(?![\w-])/g

test('The app does not use old color variables', () => {
  const files = globSync('app/**/*.{vue,css,scss,ts,js}', {
    cwd: fileURLToPath(root),
  })
  expect(files.length).toBeGreaterThan(0)

  const matches = files.flatMap((file) => {
    const source = readFileSync(new URL(file, root), 'utf8')
    return [...source.matchAll(oldToken)].map(([token]) => `${file}: ${token}`)
  })

  expect(matches).toEqual([])
})

test('Nuxt uses Light by default <html>', async () => {
  vi.stubGlobal('defineNuxtConfig', (config: unknown) => config)
  try {
    const { default: config } = await import('../nuxt.config')
    expect(config.app?.head?.htmlAttrs).toHaveProperty('data-theme', 'light')
  } finally {
    vi.unstubAllGlobals()
  }
})
