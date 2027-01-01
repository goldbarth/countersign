import type {
  Condition,
  DictationDetails,
  MedicationStatement,
  Observation,
  Suggestion,
} from '../app/utils/api'

export const condition: Condition = {
  resource_type: 'Condition',
  name: 'Pneumonie',
  verification_status: 'provisional',
  clinical_status: 'active',
}

export const medication: MedicationStatement = {
  resource_type: 'MedicationStatement',
  name: 'Ramipril',
  status: 'active',
  dose: '5',
  dose_unit: 'mg',
  frequency: '1-0-0',
  duration: null,
}

export const observation: Observation = {
  resource_type: 'Observation',
  name: 'Fieber',
  presence: 'absent',
  value: null,
  unit: null,
}

/** A supported suggestion without a position, unless the test sets one. */
export function suggestion(id: string, changes: Partial<Suggestion> = {}): Suggestion {
  return {
    id,
    entry: observation,
    evidence: 'kein Fieber',
    confidence: 0.95,
    fact_check: { status: 'supported', problems: [], start: null, end: null },
    review: null,
    ...changes,
  }
}

export function supported(start: number, end: number): Suggestion['fact_check'] {
  return { status: 'supported', problems: [], start, end }
}

export function unsupported(...problems: string[]): Suggestion['fact_check'] {
  return { status: 'unsupported', problems, start: null, end: null }
}

export function dictation(id: string, changes: Partial<DictationDetails> = {}): DictationDetails {
  return {
    id,
    status: 'ready',
    created_at: '2026-11-30T09:00:00Z',
    reviewed_at: null,
    queue_position: null,
    is_test: false,
    text: 'Patient hat kein Fieber.',
    error: null,
    model: 'test-model',
    suggestions: [],
    ...changes,
  }
}
