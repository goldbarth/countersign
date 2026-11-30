import { expect, it } from 'vitest'
import {
  describeEntry,
  describeProblem,
  formatConfidence,
  needsAttention,
  sortByAttention,
} from '../app/utils/suggestions'
import { condition, medication, observation, suggestion, unsupported } from './fixtures'

it('sorts unsupported suggestions first, then by rising confidence', () => {
  const suggestions = [
    suggestion('sure', { confidence: 0.99 }),
    suggestion('unsupported-sure', { confidence: 0.98, fact_check: unsupported('x') }),
    suggestion('unsure', { confidence: 0.4 }),
    suggestion('equal-1', { confidence: 0.7 }),
    suggestion('equal-2', { confidence: 0.7 }),
    suggestion('unsupported-unsure', { confidence: 0.5, fact_check: unsupported('x') }),
  ]
  const before = [...suggestions]

  expect(sortByAttention(suggestions).map((s) => s.id)).toEqual([
    'unsupported-unsure',
    'unsupported-sure',
    'unsure',
    'equal-1',
    'equal-2',
    'sure',
  ])
  expect(suggestions).toEqual(before)
})

it('needs attention below a confidence of 0.90 or without support', () => {
  expect(needsAttention(suggestion('a', { confidence: 0.9 }))).toBe(false)
  expect(needsAttention(suggestion('a', { confidence: 0.8999 }))).toBe(true)
  expect(needsAttention(suggestion('a', { confidence: 1, fact_check: unsupported('x') }))).toBe(
    true,
  )
})

it.each([
  [0.8999, '89 %'],
  [0.29, '29 %'],
  [0.9, '90 %'],
  [1, '100 %'],
])('never rounds the confidence %d up', (confidence, text) => {
  expect(formatConfidence(confidence)).toBe(text)
})

it('describes all fields in German', () => {
  expect(describeEntry(condition)).toEqual([
    ['Sicherheit', 'Verdacht'],
    ['Verlauf', 'aktiv'],
  ])
  expect(describeEntry(medication)).toEqual([
    ['Einnahme', 'aktuell'],
    ['Dosis', '5 mg'],
    ['Häufigkeit', '1-0-0'],
    ['Dauer', 'nicht angegeben'],
  ])
  expect(describeEntry(observation)).toEqual([
    ['Vorkommen', 'nicht vorhanden'],
    ['Wert', 'nicht angegeben'],
  ])
})

it('shows no course for a refuted condition', () => {
  expect(
    describeEntry({ ...condition, verification_status: 'refuted', clinical_status: null }),
  ).toEqual([['Sicherheit', 'ausgeschlossen']])
})

it('explains the problems and does not hide unknown ones', () => {
  expect(describeProblem('evidence_not_found')).toBe('Die Textstelle steht nicht im Diktat.')
  expect(describeProblem('dose_and_unit_not_together')).toBe(
    'Dosis und Einheit stehen in der Textstelle nicht zusammen.',
  )
  expect(describeProblem('something_new')).toBe('something_new')
})
