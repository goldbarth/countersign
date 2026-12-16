// Same format as in the API (snake_case). Values stay exactly as dictated.

export interface Condition {
  resource_type: 'Condition'
  name: string
  verification_status: 'confirmed' | 'provisional' | 'refuted'
  /** Null for refuted conditions. */
  clinical_status: 'active' | 'resolved' | null
}

export interface MedicationStatement {
  resource_type: 'MedicationStatement'
  name: string
  status: 'active' | 'intended' | 'stopped' | 'not-taken'
  dose: string | null
  dose_unit: string | null
  frequency: string | null
  duration: string | null
}

export interface Observation {
  resource_type: 'Observation'
  name: string
  presence: 'present' | 'absent'
  value: string | null
  unit: string | null
}

export type Entry = Condition | MedicationStatement | Observation

export interface Review {
  decision: 'accepted' | 'changed' | 'rejected'
  /** The corrected entry, only if the decision is "changed". */
  entry: Entry | null
}

/** How a review went, only for the measurement (docs/messung.md). */
export interface ReviewLog {
  /** The state of the web app, so that later measurements can be compared. */
  interface_version: string
  /** From the first visible suggestion until the review was sent, without pauses. */
  active_ms: number
  /** The suggestions that were shown in the compact part. */
  compact_suggestion_ids: string[]
  /** Every decision in order, also those that were changed later. */
  events: { suggestion_id: string; decision: Review['decision']; active_ms: number }[]
}

export interface Suggestion {
  id: string
  entry: Entry
  evidence: string
  confidence: number
  fact_check: {
    status: 'supported' | 'unsupported'
    problems: string[]
    /** In Unicode code points, not in UTF-16 units like JavaScript strings. */
    start: number | null
    end: number | null
  }
  review: Review | null
}

export interface DictationBase {
  id: string
  status: 'waiting' | 'running' | 'ready' | 'failed'
  created_at: string
  reviewed_at: string | null
  queue_position: number | null
  /** Whether it belongs to a test with planted errors (docs/messung.md). */
  is_test: boolean
}

export interface DictationSummary extends DictationBase {
  text_preview: string
  suggestion_count: number | null
  close_review_count: number | null
}

export interface DictationDetails extends DictationBase {
  text: string
  error: string | null
  model: string | null
  /** Null until the dictation is ready. Empty if nothing was found. */
  suggestions: Suggestion[] | null
}

/** The message is German and can be shown as it is. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message)
  }
}

// The proxy answers with these if it cannot reach the API.
const UNREACHABLE = [502, 503, 504]

// Without a limit, one hanging request would stop the status updates.
const TIMEOUT_MS = 10_000

async function request(path: string, body?: unknown): Promise<Response> {
  const options: RequestInit = { signal: AbortSignal.timeout(TIMEOUT_MS) }
  if (body !== undefined) {
    options.method = 'POST'
    options.headers = { 'Content-Type': 'application/json' }
    options.body = JSON.stringify(body)
  }

  let response: Response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new ApiError('Die API ist nicht erreichbar.')
  }
  if (response.ok) return response
  if (UNREACHABLE.includes(response.status)) {
    throw new ApiError('Die API ist nicht erreichbar.', response.status)
  }
  const reason = await readReason(response)
  throw new ApiError(
    reason
      ? `Die API hat die Anfrage abgelehnt (${response.status}): ${reason}`
      : `Die API meldet einen Fehler (${response.status}).`,
    response.status,
  )
}

/** FastEndpoints groups the reasons by field. Other errors have no readable reason. */
async function readReason(response: Response): Promise<string> {
  try {
    const { errors } = (await response.json()) as { errors: Record<string, string[]> }
    return Object.values(errors).flat().join(' ')
  } catch {
    return ''
  }
}

async function readJson<T>(response: Response): Promise<T> {
  try {
    return (await response.json()) as T
  } catch {
    throw new ApiError('Die Antwort der API ist nicht lesbar.', response.status)
  }
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

export async function listDictations(): Promise<DictationSummary[]> {
  return readJson(await request('/dictations'))
}

export async function getDictation(id: string): Promise<DictationDetails> {
  return readJson(await request(`/dictations/${id}`))
}

export async function createDictation(text: string): Promise<DictationSummary> {
  return readJson(await request('/dictations', { text }))
}

/** Stores all decisions and the log together. The keys are the suggestion IDs. */
export async function saveReview(
  id: string,
  reviews: Record<string, Review>,
  log?: ReviewLog,
): Promise<void> {
  const decisions = Object.entries(reviews).map(([suggestion_id, review]) => ({
    suggestion_id,
    ...review,
  }))
  await request(`/dictations/${id}/review`, { decisions, log })
}
