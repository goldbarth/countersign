import { vi } from 'vitest'

// Tests never use the network. A test that cares about a request stubs `fetch` itself.
vi.stubGlobal(
  'fetch',
  vi.fn(() => Promise.resolve(new Response(null, { status: 204 }))),
)
