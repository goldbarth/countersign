import { enableAutoUnmount, flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { DictationDetails } from '../app/utils/api'
import { FakeApi } from './fake-api'
import { dictation, suggestion } from './fixtures'
import { mountPages } from './page-test-utils'

enableAutoUnmount(afterEach)
beforeEach(() => vi.useFakeTimers())
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function open(...dictations: DictationDetails[]) {
  const api = new FakeApi(dictations)
  const app = mountPages()
  await flushPromises()
  return { api, app }
}

type App = Awaited<ReturnType<typeof open>>['app']

const text = (app: App) => app.get('.dictation-text').element.textContent

async function select(app: App, id: string) {
  if (!app.find('nav[aria-label="Diktate"]').exists()) await app.goTo('/')
  await app.get(`nav a[href="/diktate/${id}"]`).trigger('click')
  await flushPromises()
}

async function poll() {
  await vi.advanceTimersByTimeAsync(2000)
  await flushPromises()
}

function rowText(app: App, id: string) {
  const link = app.get(`nav a[href="/diktate/${id}"]`)
  return link.element.closest('li')?.textContent
}

it('lists all dictations with their status and marks reviewed ones', async () => {
  const { app } = await open(
    dictation('a', { status: 'waiting' }),
    dictation('b', { status: 'running' }),
    dictation('c', { status: 'failed' }),
    dictation('d', { status: 'ready' }),
    dictation('e', { status: 'ready', reviewed_at: '2026-11-30T10:00:00Z' }),
  )

  expect(app.findAll('nav li')).toHaveLength(5)
  expect(rowText(app, 'a')).toContain('wartet')
  expect(rowText(app, 'b')).toContain('läuft')
  expect(rowText(app, 'c')).toContain('fehlgeschlagen')
  expect(rowText(app, 'd')).toContain('bereit')
  expect(rowText(app, 'e')).toContain('gegengezeichnet')
})

it.each([
  ['waiting', 'Das Diktat wartet auf die Extraktion.'],
  ['running', 'Die Extraktion läuft.'],
  ['failed', 'Die Extraktion ist fehlgeschlagen.'],
] as const)('shows the text but no suggestions while the status is %s', async (status, notice) => {
  const { app } = await open(
    dictation('a', { status, text: 'Zeile 1\n\n  Zeile 2\n', suggestions: null }),
  )
  await select(app, 'a')

  expect(text(app)).toBe('Zeile 1\n\n  Zeile 2\n')
  expect(app.get('.suggestions').text()).toContain(notice)
  expect(app.find('.suggestion').exists()).toBe(false)
})

it('shows why an extraction failed', async () => {
  const { app } = await open(
    dictation('a', { status: 'failed', error: 'Invalid answer.', suggestions: null }),
  )
  await select(app, 'a')

  expect(app.get('.suggestions').text()).toContain('Invalid answer.')
})

it('updates the status by itself and shows all suggestions at once', async () => {
  const { api, app } = await open(
    dictation('other'),
    dictation('a', { status: 'running', text: 'Ausgewählt', suggestions: null }),
  )
  await select(app, 'a')

  api.update('a', { status: 'ready', suggestions: [suggestion('s1'), suggestion('s2')] })
  await poll()

  expect(text(app)).toBe('Ausgewählt')
  expect(app.findAll('.suggestion')).toHaveLength(2)

  await app.goTo('/')
  expect(rowText(app, 'a')).toContain('bereit')
})

it('explains why sending is disabled and only sends with Ctrl+Enter when allowed', async () => {
  const { api, app } = await open()

  await app.goTo('/neu')
  const textarea = app.get('textarea')
  const checkbox = app.get<HTMLInputElement>('input[type=checkbox]')
  const button = app.get<HTMLButtonElement>('button[type=submit]')
  const status = app.get('form [role=status]')
  const shortcut = { key: 'Enter', ctrlKey: true }

  expect(button.element.disabled).toBe(true)
  expect(status.text()).toBe('Erst Text eingeben und bestätigen.')
  await textarea.trigger('keydown', shortcut)
  expect(api.sent('/dictations')).toEqual([])

  await checkbox.setValue(true)
  await textarea.setValue('   ')
  expect(button.element.disabled).toBe(true)
  expect(status.text()).toBe('Erst Text eingeben.')
  await checkbox.trigger('keydown', shortcut)
  expect(api.sent('/dictations')).toEqual([])

  await checkbox.setValue(false)
  await textarea.setValue('Kein Fieber.')
  expect(button.element.disabled).toBe(true)
  expect(status.text()).toBe('Erst bestätigen.')
  await textarea.trigger('keydown', shortcut)
  expect(api.sent('/dictations')).toEqual([])

  await checkbox.setValue(true)
  expect(button.element.disabled).toBe(false)
  expect(status.text()).toBe('Bereit zum Senden.')
  await checkbox.trigger('keydown', shortcut)
  await flushPromises()

  expect(api.sent('/dictations').map((request) => request.body)).toEqual([{ text: 'Kein Fieber.' }])
  expect(app.currentPath()).toBe('/')
  expect(rowText(app, 'new')).toContain('wartet')

  await app.get('header a[href="/neu"]').trigger('click')
  expect(app.get('textarea').element.value).toBe('')
  expect(app.get<HTMLInputElement>('input[type=checkbox]').element.checked).toBe(false)
})

it('keeps the text if a new dictation cannot be sent', async () => {
  const { api, app } = await open(dictation('a'))
  api.intercept = ({ method }) =>
    method === 'POST' ? Promise.reject(new Error('connection refused')) : undefined

  await app.goTo('/neu')
  await app.get('textarea').setValue('Kein Fieber.')
  await app.get('input[type=checkbox]').setValue(true)
  await app.get('form').trigger('submit')
  await flushPromises()
  expect(app.get('form [role=alert]').text()).toContain('Die API ist nicht erreichbar.')

  await select(app, 'a')
  await app.goTo('/neu')
  expect(app.get('textarea').element.value).toBe('Kein Fieber.')
})

it('sends a new dictation only once and does not leave a dictation opened meanwhile', async () => {
  const { api, app } = await open(dictation('a', { text: 'Inzwischen geöffnet' }))
  const sending = Promise.withResolvers<Response>()
  api.intercept = ({ method }) => (method === 'POST' ? sending.promise : undefined)

  await app.goTo('/neu')
  await app.get('textarea').setValue('Kein Fieber.')
  await app.get('input[type=checkbox]').setValue(true)
  await app.get('form').trigger('submit')
  await app.get('form').trigger('submit')
  expect(api.sent('/dictations')).toHaveLength(1)

  await select(app, 'a')
  sending.resolve(Response.json(dictation('new', { status: 'waiting' }), { status: 202 }))
  await flushPromises()
  expect(text(app)).toBe('Inzwischen geöffnet')
})

it('never shows a late answer for another dictation', async () => {
  const { api, app } = await open(
    dictation('slow', { text: 'Langsam' }),
    dictation('fast', { text: 'Schnell' }),
  )
  const slow = Promise.withResolvers<Response>()
  api.intercept = ({ path }) => (path === '/dictations/slow' ? slow.promise : undefined)

  await select(app, 'slow')
  expect(app.find('.dictation-text').exists()).toBe(false)
  await select(app, 'fast')
  slow.resolve(Response.json(dictation('slow', { text: 'Langsam' })))
  await flushPromises()

  expect(text(app)).toBe('Schnell')
})

it('says that the API is not reachable and recovers by itself', async () => {
  const { api, app } = await open(dictation('a', { text: 'Bleibt lesbar' }))
  await select(app, 'a')

  api.intercept = () => Promise.resolve(new Response(null, { status: 502 }))
  await poll()
  expect(app.get('[role=alert]').text()).toContain('Die API ist nicht erreichbar.')
  expect(text(app)).toBe('Bleibt lesbar')

  api.intercept = () => undefined
  await poll()
  expect(app.find('[role=alert]').exists()).toBe(false)
})

it('tries again if a dictation could not be loaded', async () => {
  const { api, app } = await open(dictation('a', { text: 'Im zweiten Versuch' }))
  api.intercept = ({ path }) =>
    path === '/dictations/a' ? Promise.resolve(new Response(null, { status: 500 })) : undefined
  await select(app, 'a')
  expect(app.get('[role=alert]').text()).toContain('Die API meldet einen Fehler (500).')

  api.intercept = () => undefined
  await poll()
  expect(text(app)).toBe('Im zweiten Versuch')
  expect(app.find('[role=alert]').exists()).toBe(false)
})
