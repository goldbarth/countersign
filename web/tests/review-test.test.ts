import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import App from '../app/app.vue'
import { FakeApi } from './fake-api'
import { dictation } from './fixtures'

enableAutoUnmount(afterEach)
afterEach(() => vi.unstubAllGlobals())

it('marks the dictations of a review test in the list', async () => {
  new FakeApi([
    dictation('test', { is_test: true }),
    dictation('reviewed', { is_test: true, reviewed_at: '2026-11-30T10:00:00Z' }),
    dictation('normal'),
  ])
  const app = mount(App)
  await flushPromises()

  const items = app.findAll('nav li').map((item) => item.text())
  expect(items[0]).toMatch(/Testdiktat.*bereit/)
  expect(items[1]).toMatch(/Testdiktat.*geprüft/)
  expect(items[2]).not.toContain('Testdiktat')
})
