# Model choice for phase 1

This is a translation of [modellauswahl.md](../modellauswahl.md).
If they differ, the German version applies.

As of 29 November 2026, Ollama 0.40.7, RTX 4080 Super (16 GB), 32 GB RAM.

## Decision

**The project uses `qwen3.8:27b`** with `think: false` and `draft_num_predict: 0`.

- The rule set before the evaluation was: if Qwen and Gemma 26B are about equally good, the faster Gemma 26B wins.
  They are not about equally good: Qwen makes fewer wrong suggestions (9 instead of 20) and misses fewer entries (12 instead of 20).
- Only 1 of Qwen's 9 wrong suggestions has a confidence of 0.90 or more, compared with 4 of 20 for Gemma 26B.
  Such errors are probably the easiest to miss during the review.
  This has not been measured yet and will be possible in phase 4 at the earliest.
- Qwen takes a median of 34 s per dictation, Gemma 26B takes 3 s.
  This is acceptable, because in phase 2 the extraction runs in the background.
- If the waiting time is too long in everyday use, Gemma 26B is the alternative.

## Evaluation with 40 dictations

Synthetic data, created by AI and cross-checked by a second AI (`gpt-6.2-sol`). Not reviewed by medical experts.
Details: [review of the gold standard](gold-standard-review.md), full report: [report.md](../../extraction/evals/results/report.md) (in German)

The figures apply to 184 expected entries.
A suggestion is only correct if all its fields are correct.

| | Baseline | `qwen3.8:27b` | `gemma4:26b-a4b-it-qat` | `gemma4:12b-it-qat` |
|---|---|---|---|---|
| Precision | 0.83 | 0.95 | 0.89 | 0.86 |
| Recall | 0.66 | 0.93 | 0.89 | 0.91 |
| F1 | 0.74 | 0.94 | 0.89 | 0.89 |
| Wrong suggestions | 24 of 145 | 9 of 181 | 20 of 184 | 27 of 195 |
| of these, confidence of 0.90 or more | 21 | 1 | 4 | 12 |
| Missed entries (of 184) | 63 | 12 | 20 | 16 |
| Unsupported | 0 | 5 | 4 | 15 |
| Discrimination of the confidence | 0.37 | 0.92 | 0.89 | 0.82 |
| Median per dictation | 0 s | 34 s | 3 s | 4 s |
| Failed dictations | 0 | 0 | 0 | 0 |

- Qwen's F1 lead over Gemma 26B is 0.05 (95% interval 0.01 to 0.09).
  The interval comes from a one-off bootstrap over the dictations with 5000 samples and is not in the report.
  With 40 dictations, it is wide, and it does not account for errors in the gold standard.
- With the LLMs, suggestions with a low confidence are wrong more often.
  With the baseline, it is the other way round, so its confidence is not useful for sorting.
- After the Codex review, the fact check, the matching and the median were corrected, and the saved answers were scored again.
  Only the medians changed, by at most 0.3 s.
- Supported suggestions can also be wrong: 7 for Qwen, 17 for Gemma 26B and 15 for Gemma 12B.
- The gold standard, prompt and baseline come from the same AI (`claude-opus-5-5`).
  The baseline was not adapted to the results.
  Before the run, the prompt was improved using separate dictations that are not in the evaluation set.
  Two clearer rules from the [review of the gold standard](gold-standard-review.md) were also added.

### Speculative decoding

- Qwen uses it by default (`draft_num_predict 4`).
  Ollama 0.40.7 then returns only a single logprob, and without logprobs there is no confidence.
- It is therefore switched off for all models.
  Measured with a short separate dictation, Qwen then reaches 8 tokens/s, Gemma 26B 82 and Gemma 12B 71.
- The logprobs apparently apply before the restriction by the JSON schema.
  The confidence therefore only uses the values and leaves out the enforced field names.

## First measurement before the evaluation

A single synthetic dictation was measured with a JSON schema, temperature 0 and a context of 8192 tokens.
This shows whether a model runs and how fast it is, but says little about its quality.
The test dictation must therefore not be in the evaluation set.
The times exclude thinking mode and loading the model.
Speculative decoding was not explicitly switched off.

| Model | Share on the GPU | Tokens/s | Time | Content |
|---|---|---|---|---|
| `qwen3.8:27b` | 63% | 20 | 40 s | no errors noticed |
| `gemma4:26b-a4b-it-qat` | 97% | 80 | 10 s | duration of amoxicillin is missing |
| `gemma4:12b-it-qat` | 100% | 73 | 8 s | known hypertension classified as "historical" |
| `granite4.2:8b-q8_0` | 100% | 67 | 10 s | hypertension and appendectomy are missing, blood pressure entered as respiratory rate |

- Without thinking mode, all four models returned valid JSON, and every piece of evidence was in the text word for word.
  This means that even the wrong entries had correct evidence, and the fact check alone does not detect such errors.
- With thinking mode, Gemma 26B and Granite reached the limit of 6000 tokens without producing any JSON.
  Qwen and Gemma 12B took longer without improving the content.
- Ollama also returns logprobs together with a JSON schema.
  For Qwen, this only works without speculative decoding, see above.

## German according to EuroEval

Leaderboard of 27 November 2026. For the rank score, lower is better. For NER (GermEval), higher is better.
The compressed Ollama variants were not tested, and medical texts are not included.

| Model | Rank score | NER |
|---|---|---|
| Qwen3.8-27B | 1.76 | 76.8 |
| Gemma 4 12B | 2.05 | 72.9 |
| Gemma 4 26B-A4B | 2.13 | 74.4 |

Some of the uncertainty ranges of the rank scores overlap.
Granite 4.2, Bonsai 2.5, Inkling 2 Mini and Kolibri 1.1 are not listed.

## To check again later

- **Kolibri 1.1** (Aleph Alpha, 23 November 2026): specialised in German and English.
  It will only run once <https://github.com/ggml-org/llama.cpp/pull/32891> has been merged and Ollama has then adopted the change.
  Q3 is 36 GB and would need a lot of RAM in addition to the GPU.
- **Ternary-Bonsai-2.5-27B** (24 November 2026): Ollama 0.40.7 cannot read the `Q2_0` file (`unsupported tensor "output.weight" size overflows`).
- **Inkling 2 Mini** (20 November 2026): Ollama 0.40.7 is too old.
  According to the developer, the quality can be lower in languages other than English.

## Sources

- <https://euroeval.com/leaderboards/Monolingual/german/>
- <https://ollama.com/library/qwen3.8>
- <https://ollama.com/library/gemma4>
- <https://ollama.com/library/granite4.2>
- <https://huggingface.co/Aleph-Alpha/Kolibri-1.1-GGUF>
- <https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF>
- <https://thinkingmachines.ai/model-card/inkling-2-mini/>
