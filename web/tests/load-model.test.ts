import { enableAutoUnmount, flushPromises } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import { mountPages } from './page-test-utils'

enableAutoUnmount(afterEach)
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

it('asks the API to load the model when the app opens', () => {
  const fetch = vi.fn().mockResolvedValue(new Response(null, { status: 204 }))
  vi.stubGlobal('fetch', fetch)

  mountPages()

  // The app also loads the dictations, but the model only once.
  const loads = fetch.mock.calls.filter(([url]) => url === '/api/model/load')
  expect(loads).toEqual([['/api/model/load', { method: 'POST' }]])
})

it.each([
  ['the API is not running', () => Promise.reject(new Error('connection refused'))],
  ['the model cannot be loaded', () => Promise.resolve(new Response(null, { status: 503 }))],
])('stays usable and logs a warning when %s', async (_case, respond) => {
  vi.stubGlobal('fetch', vi.fn(respond))
  const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})

  const app = mountPages()
  await flushPromises()

  expect(app.get('h1 img').attributes('alt')).toBe('Countersign')
  expect(warn).toHaveBeenCalledOnce()
})
