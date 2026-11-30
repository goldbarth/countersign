import { afterEach, expect, it, vi } from 'vitest'
import { createDictation, getDictation, listDictations, saveReview } from '../app/utils/api'
import { dictation, medication } from './fixtures'

afterEach(() => vi.unstubAllGlobals())

function stubFetch(respond: () => Promise<Response>) {
  const fetch = vi.fn((_url: string, _options?: RequestInit) => respond())
  vi.stubGlobal('fetch', fetch)
  return fetch
}

it('reads the list and a single dictation', async () => {
  const fetch = stubFetch(() => Promise.resolve(Response.json([])))
  expect(await listDictations()).toEqual([])
  expect(fetch.mock.lastCall?.[0]).toBe('/api/dictations')

  const details = dictation('d1')
  const fetchOne = stubFetch(() => Promise.resolve(Response.json(details)))
  expect(await getDictation('d1')).toEqual(details)
  expect(fetchOne.mock.lastCall?.[0]).toBe('/api/dictations/d1')
})

it('sends the text of a new dictation unchanged', async () => {
  const fetch = stubFetch(() => Promise.resolve(Response.json(dictation('d1'), { status: 202 })))

  expect((await createDictation('  Kein Fieber.\n'))?.id).toBe('d1')

  const [url, options] = fetch.mock.lastCall!
  expect(url).toBe('/api/dictations')
  expect(options?.method).toBe('POST')
  expect(new Headers(options?.headers).get('Content-Type')).toBe('application/json')
  expect(JSON.parse(String(options?.body))).toEqual({ text: '  Kein Fieber.\n' })
})

it('sends all decisions together, with an entry only for changes', async () => {
  const fetch = stubFetch(() => Promise.resolve(new Response(null, { status: 204 })))

  await saveReview('d1', {
    s1: { decision: 'accepted', entry: null },
    s2: { decision: 'changed', entry: medication },
  })

  const [url, options] = fetch.mock.lastCall!
  expect(url).toBe('/api/dictations/d1/review')
  expect(options?.method).toBe('POST')
  expect(JSON.parse(String(options?.body))).toEqual({
    decisions: [
      { suggestion_id: 's1', decision: 'accepted', entry: null },
      { suggestion_id: 's2', decision: 'changed', entry: medication },
    ],
  })
})

it('passes on the reason if the API rejects a request', async () => {
  stubFetch(() =>
    Promise.resolve(
      Response.json({ errors: { general_errors: ['First.', 'Second.'] } }, { status: 409 }),
    ),
  )

  await expect(saveReview('d1', {})).rejects.toMatchObject({
    status: 409,
    message: 'Die API hat die Anfrage abgelehnt (409): First. Second.',
  })
})

it.each([
  ['there is no connection', () => Promise.reject(new TypeError('Failed to fetch'))],
  ['the proxy has no connection', () => Promise.resolve(new Response('', { status: 502 }))],
])('says that the API is not reachable if %s', async (_case, respond) => {
  stubFetch(respond)

  await expect(listDictations()).rejects.toThrow('Die API ist nicht erreichbar.')
})

it('reports an error without a reason', async () => {
  stubFetch(() => Promise.resolve(new Response('<h1>Error</h1>', { status: 500 })))

  await expect(listDictations()).rejects.toMatchObject({
    status: 500,
    message: 'Die API meldet einen Fehler (500).',
  })
})

it('reports a successful answer that cannot be read', async () => {
  stubFetch(() => Promise.resolve(new Response('<h1>Nuxt</h1>')))

  await expect(listDictations()).rejects.toThrow('Die Antwort der API ist nicht lesbar.')
})
