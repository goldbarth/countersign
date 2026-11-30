import type { Suggestion } from './api'

export interface Segment {
  text: string
  /** The suggestions whose evidence covers this part. */
  suggestions: Suggestion[]
}

/** Cuts the text wherever evidence starts or ends. Together, the segments are the whole text. */
export function splitByEvidence(text: string, suggestions: Suggestion[]): Segment[] {
  // Index: position in code points, as in the API. Value: position in the JavaScript string.
  const positions = [0]
  let length = 0
  for (const character of text) positions.push((length += character.length))

  const ranges = suggestions.flatMap((suggestion) => {
    const start = positions[suggestion.fact_check.start ?? -1]
    const end = positions[suggestion.fact_check.end ?? -1]
    return start === undefined || end === undefined ? [] : [{ suggestion, start, end }]
  })

  const cuts = new Set([0, text.length, ...ranges.flatMap(({ start, end }) => [start, end])])
  const sorted = [...cuts].sort((a, b) => a - b)
  return sorted.slice(1).map((end, index) => {
    const start = sorted[index]!
    return {
      text: text.slice(start, end),
      suggestions: ranges
        .filter((range) => range.start <= start && end <= range.end)
        .map((range) => range.suggestion),
    }
  })
}
