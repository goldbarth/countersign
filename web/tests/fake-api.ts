import type { VueWrapper } from '@vue/test-utils'
import { vi } from 'vitest'
import type { DictationDetails, DictationSummary } from '../app/utils/api'
import { needsAttention } from '../app/utils/suggestions'
import { dictation } from './fixtures'

interface Request {
  method: string
  path: string
  body?: unknown
}

/** Answers like the API. Tests change `dictations` to simulate the progress of the extraction. */
export class FakeApi {
  readonly requests: Request[] = []
  /** Answers instead of the API if it returns something. */
  intercept: (request: Request) => Promise<Response> | undefined = () => undefined

  /** Newest first, as in the API. */
  constructor(public dictations: DictationDetails[]) {
    vi.stubGlobal('fetch', (url: string, options?: RequestInit) => {
      const request: Request = {
        method: options?.method ?? 'GET',
        path: url.replace(/^\/api/, ''),
        ...(options?.body ? { body: JSON.parse(String(options.body)) as unknown } : {}),
      }
      this.requests.push(request)
      return this.intercept(request) ?? Promise.resolve(this.answer(request))
    })
  }

  update(id: string, changes: Partial<DictationDetails>) {
    this.dictations = this.dictations.map((d) => (d.id === id ? { ...d, ...changes } : d))
  }

  sent(path: string) {
    return this.requests.filter((request) => request.method === 'POST' && request.path === path)
  }

  private answer({ method, path, body }: Request): Response {
    if (path === '/model/load') return new Response(null, { status: 204 })
    if (path === '/dictations' && method === 'GET') {
      return Response.json(this.dictations.map(summary))
    }
    if (path === '/dictations') {
      const { text } = body as { text: string }
      const created = dictation('new', { text, status: 'waiting', suggestions: null })
      this.dictations = [created, ...this.dictations]
      return Response.json(summary(created), { status: 202 })
    }

    const [, , id, review] = path.split('/')
    const found = this.dictations.find((d) => d.id === id)
    if (!found) return new Response(null, { status: 404 })
    if (!review) return Response.json(found)
    if (found.reviewed_at) {
      const errors = { general_errors: ['The dictation is already reviewed.'] }
      return Response.json({ errors }, { status: 409 })
    }
    const { decisions } = body as {
      decisions: ({ suggestion_id: string } & NonNullable<
        NonNullable<DictationDetails['suggestions']>[number]['review']
      >)[]
    }
    this.update(found.id, {
      reviewed_at: '2026-11-30T10:00:00Z',
      suggestions: found.suggestions!.map((suggestion) => {
        const { decision, entry } = decisions.find((d) => d.suggestion_id === suggestion.id)!
        return { ...suggestion, review: { decision, entry } }
      }),
    })
    return new Response(null, { status: 204 })
  }
}

function summary(dictation: DictationDetails): DictationSummary {
  const { id, status, created_at, reviewed_at, queue_position, is_test, text, suggestions } =
    dictation
  const readySuggestions = status === 'ready' ? (suggestions ?? []) : null

  return {
    id,
    status,
    created_at,
    reviewed_at,
    queue_position,
    is_test,
    text_preview: Array.from(text).slice(0, 160).join(''),
    suggestion_count: readySuggestions?.length ?? null,
    close_review_count: readySuggestions?.filter(needsAttention).length ?? null,
  }
}

/** Finds a visible button by its text. */
export function button(wrapper: Pick<VueWrapper, 'findAll'>, text: string) {
  const found = wrapper.findAll('button').find((b) => b.text().startsWith(text))
  if (!found) throw new Error(`There is no button "${text}".`)
  return found
}
