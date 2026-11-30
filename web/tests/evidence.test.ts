import { expect, it } from 'vitest'
import { splitByEvidence } from '../app/utils/evidence'
import { suggestion, supported, unsupported } from './fixtures'

/** Positions in code points, as Python counts them. */
function evidence(id: string, text: string, part: string) {
  const start = [...text.slice(0, text.indexOf(part))].length
  return suggestion(id, {
    evidence: part,
    fact_check: supported(start, start + [...part].length),
  })
}

function split(text: string, ...suggestions: ReturnType<typeof suggestion>[]) {
  return splitByEvidence(text, suggestions).map((segment) => [
    segment.text,
    segment.suggestions.map((s) => s.id).join(),
  ])
}

it('marks the evidence and keeps the rest of the text with its line breaks', () => {
  const text = 'Anamnese:\n\n  kein Fieber.\n'

  expect(split(text, evidence('a', text, 'kein Fieber'))).toEqual([
    ['Anamnese:\n\n  ', ''],
    ['kein Fieber', 'a'],
    ['.\n', ''],
  ])
})

it('converts the positions if there are emojis before and in the evidence', () => {
  const text = '🙂🩺 Müde, Übelkeit 🤢 seit gestern'

  expect(split(text, evidence('a', text, 'Übelkeit 🤢'))).toEqual([
    ['🙂🩺 Müde, ', ''],
    ['Übelkeit 🤢', 'a'],
    [' seit gestern', ''],
  ])
})

it('counts a combined umlaut as two code points, like Python', () => {
  const text = 'Übelkeit, kein Fieber'
  const fever = suggestion('a', { fact_check: supported(11, 22) })

  expect(split(text, fever)).toEqual([
    ['Übelkeit, ', ''],
    ['kein Fieber', 'a'],
  ])
})

it('splits overlapping evidence and keeps identical evidence together', () => {
  const text = 'Ramipril 5 mg und ASS'

  expect(
    split(
      text,
      evidence('a', text, 'Ramipril 5 mg'),
      evidence('b', text, '5 mg und ASS'),
      evidence('c', text, '5 mg und ASS'),
    ),
  ).toEqual([
    ['Ramipril ', 'a'],
    ['5 mg', 'a,b,c'],
    [' und ASS', 'b,c'],
  ])
})

it('marks nothing without a position or with one outside the text', () => {
  const text = 'Kein Fieber'
  const missing = suggestion('a', { fact_check: unsupported('evidence_not_found') })
  const outside = suggestion('b', { fact_check: supported(5, 99) })

  expect(split(text, missing, outside)).toEqual([[text, '']])
})
