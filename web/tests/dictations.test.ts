import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import App from '../app/app.vue'
import type { DictationDetails } from '../app/utils/api'
import { button, FakeApi } from './fake-api'
import { dictation, suggestion } from './fixtures'

enableAutoUnmount(afterEach)
beforeEach(() => vi.useFakeTimers())
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function open(...dictations: DictationDetails[]) {
  const api = new FakeApi(dictations)
  const app = mount(App)
  await flushPromises()
  return { api, app }
}

type App = Awaited<ReturnType<typeof open>>['app']

const items = (app: App) => app.findAll('nav li button')
const text = (app: App) => app.get('.dictation-text').element.textContent

async function select(app: App, index: number) {
  await items(app)[index]!.trigger('click')
  await flushPromises()
}

async function poll() {
  await vi.advanceTimersByTimeAsync(2000)
  await flushPromises()
}

it('lists all dictations with their status and marks reviewed ones', async () => {
  const { app } = await open(
    dictation('a', { status: 'waiting' }),
    dictation('b', { status: 'running' }),
    dictation('c', { status: 'failed' }),
    dictation('d', { status: 'ready' }),
    dictation('e', { status: 'ready', reviewed_at: '2026-11-30T10:00:00Z' }),
  )

  const statuses = ['wartend', 'läuft', 'fehlgeschlagen', 'bereit', 'geprüft']
  expect(items(app)).toHaveLength(statuses.length)
  statuses.forEach((status, index) => expect(items(app)[index]!.text()).toContain(status))
})

it.each([
  ['waiting', 'Das Diktat wartet auf die Extraktion.'],
  ['running', 'Die Extraktion läuft.'],
  ['failed', 'Die Extraktion ist fehlgeschlagen.'],
] as const)('shows the text but no suggestions while the status is %s', async (status, notice) => {
  const { app } = await open(
    dictation('a', { status, text: 'Zeile 1\n\n  Zeile 2\n', suggestions: null }),
  )
  await select(app, 0)

  expect(text(app)).toBe('Zeile 1\n\n  Zeile 2\n')
  expect(app.get('.suggestions').text()).toContain(notice)
  expect(app.find('.suggestion').exists()).toBe(false)
})

it('shows why an extraction failed', async () => {
  const { app } = await open(
    dictation('a', { status: 'failed', error: 'Invalid answer.', suggestions: null }),
  )
  await select(app, 0)

  expect(app.get('.suggestions').text()).toContain('Invalid answer.')
})

it('updates the status by itself and shows all suggestions at once', async () => {
  const { api, app } = await open(
    dictation('other'),
    dictation('a', { status: 'running', text: 'Ausgewählt', suggestions: null }),
  )
  await select(app, 1)

  api.update('a', { status: 'ready', suggestions: [suggestion('s1'), suggestion('s2')] })
  await poll()

  expect(items(app)[1]!.text()).toContain('bereit')
  expect(items(app)[1]!.attributes('aria-current')).toBe('true')
  expect(text(app)).toBe('Ausgewählt')
  expect(app.findAll('.suggestion')).toHaveLength(2)
})

it('sends a new dictation and opens it', async () => {
  const { api, app } = await open()

  await app.get('textarea').setValue('Kein Fieber.')
  await app.get('form').trigger('submit')
  await flushPromises()

  expect(api.sent('/dictations').map((request) => request.body)).toEqual([{ text: 'Kein Fieber.' }])
  expect(items(app)[0]!.text()).toContain('wartend')
  expect(text(app)).toBe('Kein Fieber.')

  await button(app, 'Neues Diktat').trigger('click')
  expect(app.get('textarea').element.value).toBe('')
})

it('does not send an empty dictation', async () => {
  const { api, app } = await open()

  await app.get('textarea').setValue(' \n ')
  await app.get('form').trigger('submit')
  await flushPromises()

  expect(app.get('form [role=alert]').text()).toBe('Das Diktat ist leer.')
  expect(api.sent('/dictations')).toEqual([])
})

it('keeps the text if a new dictation cannot be sent', async () => {
  const { api, app } = await open(dictation('a'))
  api.intercept = ({ method }) =>
    method === 'POST' ? Promise.reject(new Error('connection refused')) : undefined

  await app.get('textarea').setValue('Kein Fieber.')
  await app.get('form').trigger('submit')
  await flushPromises()
  expect(app.get('form [role=alert]').text()).toContain('Die API ist nicht erreichbar.')

  await select(app, 0)
  await button(app, 'Neues Diktat').trigger('click')
  expect(app.get('textarea').element.value).toBe('Kein Fieber.')
})

it('sends a new dictation only once and does not leave a dictation opened meanwhile', async () => {
  const { api, app } = await open(dictation('a', { text: 'Inzwischen geöffnet' }))
  const sending = Promise.withResolvers<Response>()
  api.intercept = ({ method }) => (method === 'POST' ? sending.promise : undefined)

  await app.get('textarea').setValue('Kein Fieber.')
  await app.get('form').trigger('submit')
  await app.get('form').trigger('submit')
  expect(api.sent('/dictations')).toHaveLength(1)

  await select(app, 0)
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

  await select(app, 0)
  expect(app.find('.dictation-text').exists()).toBe(false)
  await select(app, 1)
  slow.resolve(Response.json(dictation('slow', { text: 'Langsam' })))
  await flushPromises()

  expect(text(app)).toBe('Schnell')
})

it('does not go back to an older answer for the same dictation', async () => {
  const { api, app } = await open(dictation('a', { status: 'running', suggestions: null }))
  const old = Promise.withResolvers<Response>()
  api.intercept = ({ path }) => (path === '/dictations/a' ? old.promise : undefined)
  await select(app, 0)

  api.intercept = () => undefined
  api.update('a', { status: 'ready', suggestions: [suggestion('s1')] })
  await select(app, 0)
  expect(app.findAll('.suggestion')).toHaveLength(1)

  old.resolve(Response.json(dictation('a', { status: 'running', suggestions: null })))
  await flushPromises()
  expect(app.findAll('.suggestion')).toHaveLength(1)
})

it('says that the API is not reachable and recovers by itself', async () => {
  const { api, app } = await open(dictation('a', { text: 'Bleibt lesbar' }))
  await select(app, 0)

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
  await select(app, 0)
  expect(app.get('[role=alert]').text()).toContain('Die API meldet einen Fehler (500).')

  api.intercept = () => undefined
  await poll()
  expect(text(app)).toBe('Im zweiten Versuch')
  expect(app.find('[role=alert]').exists()).toBe(false)
})

it('stops asking for the status when the app closes', async () => {
  const { api, app } = await open()
  await poll()
  const before = api.requests.length
  expect(before).toBeGreaterThan(2)

  app.unmount()
  await poll()

  expect(api.requests).toHaveLength(before)
})
