import { enableAutoUnmount, flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { DictationDetails, ReviewLog } from '../app/utils/api'
import { button, FakeApi } from './fake-api'
import { dictation, suggestion } from './fixtures'
import { mountPages } from './page-test-utils'

enableAutoUnmount(afterEach)

/** Like in a browser, but the test decides whether the observed elements are on the screen. */
class FakeObserver {
  static all = new Set<FakeObserver>()
  static onScreen = true
  readonly targets = new Set<Element>()
  readonly callback: (entries: { target: Element; isIntersecting: boolean }[]) => void

  constructor(callback: FakeObserver['callback']) {
    this.callback = callback
    FakeObserver.all.add(this)
  }

  observe(target: Element) {
    this.targets.add(target)
    this.report()
  }

  disconnect() {
    this.targets.clear()
    FakeObserver.all.delete(this)
  }

  report() {
    const isIntersecting = FakeObserver.onScreen
    this.callback([...this.targets].map((target) => ({ target, isIntersecting })))
  }
}

async function scroll(onScreen: boolean) {
  FakeObserver.onScreen = onScreen
  for (const observer of [...FakeObserver.all]) observer.report()
  await flushPromises()
}

beforeEach(() => {
  vi.useFakeTimers()
  vi.stubGlobal('IntersectionObserver', FakeObserver)
  FakeObserver.all.clear()
  FakeObserver.onScreen = true
  Element.prototype.scrollIntoView = vi.fn()
  setVisibility('visible')
})
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

function setVisibility(state: DocumentVisibilityState) {
  Object.defineProperty(document, 'visibilityState', { configurable: true, value: state })
  document.dispatchEvent(new Event('visibilitychange'))
}

async function open(...dictations: DictationDetails[]) {
  const api = new FakeApi(dictations)
  const app = mountPages()
  await flushPromises()
  await select(app, 0)
  return { api, app }
}

type App = Awaited<ReturnType<typeof open>>['app']

async function select(app: App, index: number) {
  if (!app.find('nav[aria-label="Diktate"]').exists()) await app.goTo('/')
  await app.findAll('nav li button')[index]!.trigger('click')
  await flushPromises()
}

async function pass(milliseconds: number) {
  await vi.advanceTimersByTimeAsync(milliseconds)
  await flushPromises()
}

async function decide(app: App, index: number, decision: string) {
  await button(app.findAll('.suggestion')[index]!, decision).trigger('click')
  await flushPromises()
}

async function save(app: App) {
  await button(app, 'Prüfung speichern').trigger('click')
  await flushPromises()
}

const logs = (api: FakeApi) =>
  api.sent('/dictations/d/review').map((request) => (request.body as { log?: ReviewLog }).log)

const one = () => dictation('d', { suggestions: [suggestion('a')] })

it('starts the review time when the suggestions appear, not with the dictation', async () => {
  const { api, app } = await open(dictation('d', { status: 'running', suggestions: null }))
  await pass(5000)
  api.update('d', { status: 'ready', suggestions: [suggestion('a')] })
  // The next update is after 6000 ms.
  await pass(1000)
  expect(app.findAll('.suggestion')).toHaveLength(1)

  await pass(3000)
  await decide(app, 0, 'Annehmen')
  await pass(500)
  await save(app)

  expect(logs(api)).toEqual([
    {
      interface_version: 'test-version',
      active_ms: 3500,
      compact_suggestion_ids: ['a'],
      events: [{ suggestion_id: 'a', decision: 'accepted', active_ms: 3000 }],
    },
  ])
})

it.each([
  ['another dictation is open', (app: App) => select(app, 1), (app: App) => select(app, 0)],
  ['a new dictation is entered', (app: App) => app.goTo('/neu'), (app: App) => select(app, 0)],
  [
    'the window is not visible',
    async () => setVisibility('hidden'),
    async () => setVisibility('visible'),
  ],
])('pauses the review time while %s', async (_case, leave, comeBack) => {
  const { api, app } = await open(one(), dictation('other'))
  await pass(1000)

  await leave(app)
  await pass(10_000)
  await comeBack(app)
  await flushPromises()

  await pass(2000)
  await decide(app, 0, 'Annehmen')
  await save(app)

  expect(logs(api)[0]?.active_ms).toBe(3000)
})

it('does not start while the window is not visible', async () => {
  setVisibility('hidden')
  const { api, app } = await open(one())
  await pass(4000)
  setVisibility('visible')
  await pass(1000)

  await decide(app, 0, 'Annehmen')
  await save(app)

  expect(logs(api)[0]?.active_ms).toBe(1000)
})

it('records every decision in order, also the ones that are changed later', async () => {
  const { api, app } = await open(
    dictation('d', { suggestions: [suggestion('a'), suggestion('b')] }),
  )
  await pass(100)
  await decide(app, 0, 'Annehmen')
  await pass(100)
  await decide(app, 1, 'Ändern')
  await app.get('.suggestions [name=value]').setValue('38,5')
  await pass(100)
  await app.get('.suggestions form').trigger('submit')
  await pass(100)
  await decide(app, 0, 'Verwerfen')
  await save(app)

  expect(logs(api)[0]?.events).toEqual([
    { suggestion_id: 'a', decision: 'accepted', active_ms: 100 },
    { suggestion_id: 'b', decision: 'changed', active_ms: 300 },
    { suggestion_id: 'a', decision: 'rejected', active_ms: 400 },
  ])
})

it('goes on measuring if the review could not be saved', async () => {
  const { api, app } = await open(one())
  api.intercept = ({ path }) =>
    path.endsWith('/review') ? Promise.resolve(new Response(null, { status: 502 })) : undefined
  await pass(1000)
  await decide(app, 0, 'Annehmen')
  await save(app)

  api.intercept = () => undefined
  await pass(500)
  await decide(app, 0, 'Verwerfen')
  await save(app)

  expect(logs(api).map((log) => log?.active_ms)).toEqual([1000, 1500])
  expect(logs(api)[1]?.events.map((event) => event.decision)).toEqual(['accepted', 'rejected'])
})

it('also measures a review without suggestions', async () => {
  const { api, app } = await open(dictation('d'))
  await pass(700)
  await save(app)

  expect(logs(api)).toEqual([
    {
      interface_version: 'test-version',
      active_ms: 700,
      compact_suggestion_ids: [],
      events: [],
    },
  ])
})

it.each([
  ['suggestion', [suggestion('a')], '.suggestion'],
  ['notice that there are none', [], '.list .notice'],
])('does not start before the first %s is on the screen', async (_case, suggestions, selector) => {
  // In a small window, the dictation fills the screen and the suggestions are below it.
  FakeObserver.onScreen = false
  const { api, app } = await open(dictation('d', { suggestions }))
  const observed = [...FakeObserver.all].flatMap((observer) => [...observer.targets])
  expect(observed).toEqual([app.get(selector).element])
  await pass(4000)

  await scroll(true)
  await pass(1000)
  // Looking at the dictation again is part of the review.
  await scroll(false)
  await pass(500)
  if (suggestions.length > 0) await decide(app, 0, 'Annehmen')
  await save(app)

  expect(logs(api)[0]?.active_ms).toBe(1500)
})

it('records which suggestions were shown compactly', async () => {
  const { api, app } = await open(
    dictation('d', {
      suggestions: [
        suggestion('sure', { confidence: 0.95 }),
        suggestion('unsure', { confidence: 0.5 }),
        suggestion('also-sure', { confidence: 0.99 }),
      ],
    }),
  )
  expect(app.findAll('.suggestion.compact')).toHaveLength(2)
  for (const index of [0, 1, 2]) await decide(app, index, 'Annehmen')
  await save(app)

  expect(logs(api)[0]?.compact_suggestion_ids).toEqual(['sure', 'also-sure'])
})
