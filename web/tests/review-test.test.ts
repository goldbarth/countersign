import { enableAutoUnmount, flushPromises } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import { FakeApi } from './fake-api'
import { dictation } from './fixtures'
import { mountPages } from './page-test-utils'

enableAutoUnmount(afterEach)
afterEach(() => vi.unstubAllGlobals())

it('marks the dictations of a review test in the list', async () => {
  new FakeApi([
    dictation('test', { is_test: true }),
    dictation('reviewed', { is_test: true, reviewed_at: '2026-11-30T10:00:00Z' }),
    dictation('normal'),
  ])
  const app = mountPages()
  await flushPromises()

  function rowText(id: string) {
    const link = app.get(`nav a[href="/diktate/${id}"]`)
    return link.element.closest('li')?.textContent ?? ''
  }

  expect(rowText('test')).toMatch(/Testdiktat.*bereit/)
  expect(rowText('reviewed')).toMatch(/Testdiktat.*gegengezeichnet/)
  expect(rowText('normal')).not.toContain('Testdiktat')
})
