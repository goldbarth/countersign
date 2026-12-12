import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { defineComponent } from 'vue'
import { useDictation } from '../app/composables/useDictation'
import type { DictationDetails } from '../app/utils/api'
import { FakeApi } from './fake-api'
import { dictation, suggestion } from './fixtures'

enableAutoUnmount(afterEach)
beforeEach(() => vi.useFakeTimers())
afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

async function open(...dictations: DictationDetails[]) {
  const api = new FakeApi(dictations)
  let state!: ReturnType<typeof useDictation>
  const app = mount(
    defineComponent({
      setup() {
        state = useDictation()
        return () => null
      },
    }),
  )
  await flushPromises()
  return { api, app, ...state }
}

it('does not go back to an older answer for the same dictation', async () => {
  const { api, select, selected } = await open(dictation('a', { status: 'running' }))
  const old = Promise.withResolvers<Response>()
  api.intercept = ({ path }) => (path === '/dictations/a' ? old.promise : undefined)
  const first = select('a')

  api.intercept = () => undefined
  api.update('a', { status: 'ready', suggestions: [suggestion('s1')] })
  await select('a')
  expect(selected.value?.status).toBe('ready')

  old.resolve(Response.json(dictation('a', { status: 'running' })))
  await first
  expect(selected.value?.suggestions?.map(({ id }) => id)).toEqual(['s1'])
})

it('stops asking for the status when the component unmounts', async () => {
  const { api, app } = await open()
  expect(api.requests).toHaveLength(1)
  await vi.advanceTimersByTimeAsync(2000)
  expect(api.requests).toHaveLength(2)

  app.unmount()
  await vi.advanceTimersByTimeAsync(4000)
  expect(api.requests).toHaveLength(2)
})
