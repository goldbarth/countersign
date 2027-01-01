import { enableAutoUnmount, flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { FakeApi } from './fake-api'
import { mountPages } from './page-test-utils'
import type { DictationDetails } from '../app/utils/api'
import { dictation, suggestion, unsupported } from './fixtures'

enableAutoUnmount(afterEach)
beforeEach(() => vi.useFakeTimers())
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

const suggestions = [
  suggestion('s1'),
  suggestion('s2', { fact_check: unsupported('Nicht im Text belegt.') }),
]

it.each([
  [{ status: 'ready', suggestions }, 'bereit zur Prüfung', '2 Vorschläge · 1 genau prüfen'],
  [{ status: 'running' }, 'Extraktion läuft', undefined],
  [{ status: 'waiting', queue_position: 3 }, 'wartet · Platz 3', undefined],
  [{ status: 'failed' }, 'fehlgeschlagen', 'neu senden für neuen Versuch'],
  [{ reviewed_at: '2026-11-30T10:00:00Z' }, 'gegengezeichnet', undefined],
] as const)('shows the status of %o', async (changes, label, note) => {
  new FakeApi([dictation('a', changes as Partial<DictationDetails>)])
  const app = mountPages()
  await flushPromises()

  const row = app.get('nav li a')
  expect(row.find('.status-dot').text()).toBe(label)
  expect(row.findAll('.note').map((line) => line.text())).toEqual(note ? [note] : [])
})

it('shows the page title and the introduction', async () => {
  new FakeApi([])
  const app = mountPages()
  await flushPromises()

  expect(app.get('main .page-title').text()).toBe('Diktate')
  expect(app.get('main .intro').text()).toBe(
    'Neueste zuerst. Ein Diktat lässt sich lesen, sobald es gesendet ist.',
  )
})

it('shows the newest dictation of a group first', async () => {
  new FakeApi([
    dictation('old', { created_at: '2026-11-30T09:00:00Z' }),
    dictation('new', { created_at: '2026-11-30T11:00:00Z' }),
  ])
  const app = mountPages()
  await flushPromises()

  const links = app.findAll('nav li a').map((link) => link.attributes('href'))
  expect(links).toEqual(['/diktate/new', '/diktate/old'])
})

it('hides groups without dictations', async () => {
  new FakeApi([dictation('a')])
  const app = mountPages()
  await flushPromises()

  const groups = app.findAll('nav section').map((group) => group.attributes('aria-labelledby'))
  expect(groups).toEqual(['ready-title'])
})

it('links the whole row and shows the test tag before the preview', async () => {
  new FakeApi([dictation('a', { is_test: true, text: 'Patient hat Husten.' })])
  const app = mountPages()
  await flushPromises()

  const row = app.get('nav li a')
  expect(row.find('.time').exists()).toBe(true)
  expect(row.find('.preview').text()).toBe('Testdiktat Patient hat Husten.')
  expect(row.find('.link-text').text()).toBe('Prüfen →')
})
