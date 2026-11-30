import type { Entry, Suggestion } from './api'

// From the model comparison: above it, only 1 of 9 wrong suggestions is left (modellauswahl.md).
const SURE = 0.9

/** Unsupported or unsure. These suggestions are shown first and in detail. */
export function needsAttention({ fact_check, confidence }: Suggestion): boolean {
  return fact_check.status === 'unsupported' || confidence < SURE
}

/** Depends only on the suggestions, so the order stays the same during the review. */
export function sortByAttention(suggestions: Suggestion[]): Suggestion[] {
  const supported = (suggestion: Suggestion) => Number(suggestion.fact_check.status === 'supported')
  return [...suggestions].sort((a, b) => supported(a) - supported(b) || a.confidence - b.confidence)
}

/** Rounds down, so that 89.99 % does not look like the 90 % of a sure suggestion. */
export function formatConfidence(confidence: number): string {
  // The small number makes up for 0.29 * 100 = 28.999999999999996.
  return `${Math.floor(confidence * 100 + 1e-9)} %`
}

export const TYPE_LABELS = {
  Condition: 'Diagnose',
  MedicationStatement: 'Medikation',
  Observation: 'Befund',
}

export const VERIFICATION_LABELS = {
  confirmed: 'gesichert',
  provisional: 'Verdacht',
  refuted: 'ausgeschlossen',
}

export const CLINICAL_LABELS = { active: 'aktiv', resolved: 'abgeklungen' }

export const MEDICATION_LABELS = {
  active: 'aktuell',
  intended: 'geplant',
  stopped: 'abgesetzt',
  'not-taken': 'nicht eingenommen',
}

export const PRESENCE_LABELS = { present: 'vorhanden', absent: 'nicht vorhanden' }

function join(...values: (string | null)[]): string {
  return values.filter(Boolean).join(' ') || 'nicht angegeben'
}

/** All fields except the name. Missing values are named, so that the reviewer notices them. */
export function describeEntry(entry: Entry): [label: string, value: string][] {
  switch (entry.resource_type) {
    case 'Condition': {
      const verification = VERIFICATION_LABELS[entry.verification_status]
      if (entry.verification_status === 'refuted' && entry.clinical_status === null) {
        return [['Sicherheit', verification]]
      }
      return [
        ['Sicherheit', verification],
        ['Verlauf', join(entry.clinical_status && CLINICAL_LABELS[entry.clinical_status])],
      ]
    }
    case 'MedicationStatement':
      return [
        ['Einnahme', MEDICATION_LABELS[entry.status]],
        ['Dosis', join(entry.dose, entry.dose_unit)],
        ['Häufigkeit', join(entry.frequency)],
        ['Dauer', join(entry.duration)],
      ]
    case 'Observation':
      return [
        ['Vorkommen', PRESENCE_LABELS[entry.presence]],
        ['Wert', join(entry.value, entry.unit)],
      ]
  }
}

const PROBLEMS: Record<string, string> = {
  evidence_not_found: 'Die Textstelle steht nicht im Diktat.',
  dose_not_in_evidence: 'Die Dosis steht nicht in der Textstelle.',
  dose_unit_not_in_evidence: 'Die Einheit der Dosis steht nicht in der Textstelle.',
  dose_and_unit_not_together: 'Dosis und Einheit stehen in der Textstelle nicht zusammen.',
  frequency_not_in_evidence: 'Die Häufigkeit steht nicht in der Textstelle.',
  duration_not_in_evidence: 'Die Dauer steht nicht in der Textstelle.',
  value_not_in_evidence: 'Der Wert steht nicht in der Textstelle.',
  unit_not_in_evidence: 'Die Einheit steht nicht in der Textstelle.',
  value_and_unit_not_together: 'Wert und Einheit stehen in der Textstelle nicht zusammen.',
}

/** The codes come from fact_check.py. An unknown code is shown as it is. */
export function describeProblem(problem: string): string {
  return PROBLEMS[problem] ?? problem
}
