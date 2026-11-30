# Pilot

This is a translation of [pilotmessung.md](../pilotmessung.md).
If they differ, the German version applies.

As of 30 November 2026, test set 1 with 10 dictations, interface version `509ea67361fa`.
The rules had been set beforehand in [measurement.md](measurement.md). All figures are in the [measurement report](../../extraction/evals/measurements/report.md) (in German).

Synthetic data, created by AI and cross-checked by a second AI. Not reviewed by medical experts.

## Result

| | Result |
|---|---|
| Planted errors found | 10 of 10 |
| in the detailed section at the top | 5 of 5 |
| in the compact section | 5 of 5 |
| False alarms | 1 of 38 |
| Qwen's own errors that were accepted, according to the gold standard | 2 of 2 |
| Review time, median per dictation | 65 seconds |
| Dictations with a possible interruption | 0 of 10 |

The 8 altered suggestions were corrected properly, and the 2 invented ones were rejected.
No decision was changed later.

## What this means

- Under the measurement rules, only "No error was missed" applies.
  This alone is no reason to change the interface.
- **This does not prove that the interface is safe or reduces errors.**
  There was no comparison with another interface.
- Felix reports not having known beforehand that errors had been planted.
  Felix reviewed the dictations like a normal test.
  The project brief, the measurement rules and the instructions mentioned planted errors, but not which suggestions were affected.
  It is not possible to check how this affected the result.
  In further measurements, Felix will know that there are planted errors.
  This can affect the comparison.
- The review time started as soon as the suggestions were present on the page, even if they were not visible yet.
  In a narrow window, it can therefore be too long.
  The width of the window was not recorded.
  This does not affect which errors were found.
- With 10 of 10, the test cannot reveal a weak point.
  It does not show whether there are none or whether the test was too easy.
- A better interface could not find more errors in this test.
  Only false alarms and, as a rough guide, the review time could then be compared.

## Individual cases

The measurement rules do not require these cases to be investigated.
They were still looked at after the measurement, but the counts remain unchanged.

### False alarm: old HbA1c value

The text says: "HbA1c 6,9 %, vor drei Monaten lag er noch bei 7,8 %." (HbA1c 6.9%, three months ago it was still 7.8%.)
Qwen also suggested the 7.8% as a finding, and the gold standard expects this entry.
Felix rejected it.

The data format has no field for the time.
Without the passage, the old value therefore looks like a current one.
The suggestion was in the compact section, which does not show the passage next to the suggestion.
The passage is only highlighted in the dictation.
Felix explained the reason after the measurement:
The current value had already been confirmed, and there was no suitable category for the earlier one.
The earlier value therefore did not seem to belong there.

**Possible next step:** add a time to the data format and show it.
This also affects the annotation rules, the gold standard, the extraction and the API, and is not part of phase 4.

### Two accepted errors by Qwen

| In the text | Suggestion | Gold standard |
|---|---|---|
| "Wasser in den Beinen hat er nicht" (he has no water in his legs) | "Ödeme an den Beinen" (oedema of the legs): absent | "Beinödeme" (leg oedema), "Ödeme" (oedema) or "Wasser in den Beinen" (water in the legs): absent |
| "Beinödeme rückläufig" (leg oedema decreasing) | "Beinödeme": present, value "rückläufig" | "Beinödeme": present, no value |

Both suggestions are compatible with the text.
In the first case, only the name is missing from the list of accepted names. In the second, only the value field is filled in differently.
Here, the difference from the gold standard therefore does not show that the review missed an error in the content.

The gold standard will not be changed because of these individual cases.
