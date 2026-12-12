<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/countersign-wordmark-on-dark.svg">
  <img alt="Countersign" src="docs/assets/countersign-wordmark-on-light.svg" width="380">
</picture>

**AI suggests. You countersign.**

Turns German medical dictations into structured suggestions that a person checks against the text.

[![CI](https://img.shields.io/github/actions/workflow/status/goldbarth/countersign/ci.yml?branch=main&label=CI&style=flat-square&labelColor=2B3433)](https://github.com/goldbarth/countersign/actions/workflows/ci.yml)
![Status: active](https://img.shields.io/badge/status-active-176B5D?style=flat-square&labelColor=2B3433)
![Data: synthetic](https://img.shields.io/badge/data-synthetic-46514E?style=flat-square&labelColor=2B3433)
[![License: MIT](https://img.shields.io/badge/license-MIT-46514E?style=flat-square&labelColor=2B3433)](LICENSE)

![.NET 10](https://img.shields.io/badge/.NET-10-0E3C36?style=flat-square&logo=dotnet&logoColor=71E2CA&labelColor=2B3433)
![Python 3.13](https://img.shields.io/badge/Python-3.13-0E3C36?style=flat-square&logo=python&logoColor=71E2CA&labelColor=2B3433)
![Nuxt 4](https://img.shields.io/badge/Nuxt-4-0E3C36?style=flat-square&logo=nuxt&logoColor=71E2CA&labelColor=2B3433)
![PostgreSQL 18](https://img.shields.io/badge/PostgreSQL-18-0E3C36?style=flat-square&logo=postgresql&logoColor=71E2CA&labelColor=2B3433)
![Ollama](https://img.shields.io/badge/-Ollama-0E3C36?style=flat-square&logo=ollama&logoColor=71E2CA&labelColor=2B3433)

**English** · [Deutsch](README.de.md)

</div>

> **"Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. Keine medizinische Fachprüfung."**
> In English: synthetic data, created by AI and cross-checked by a second AI. Not reviewed by medical experts.
> Details: [review of the gold standard](docs/en/gold-standard-review.md)

Countersign is not meant for clinical use and must not be used with real patient data.
The app and the dictations are in German.
The main documents are available in English, and links to German pages are marked.

---

**How do you present AI suggestions so that people check carefully where it matters?**

Countersign suggests diagnoses, medication and findings.
Each suggestion needs a decision before the review can be saved.
The model runs locally with Ollama.

---

## Why this project

AI suggestions can be wrong, even when the model is confident and the evidence is in the text.
Countersign explores how an interface can direct attention to the places that need checking.
It is also the pilot for my agent harness.

---

## What it does

- **Every suggestion has evidence.**
  A deterministic fact check without AI tests whether the quoted passage is in the dictation.
  For values such as dose and unit, it also tests whether they are in that passage.
  Suggestions that fail are marked as "nicht belegt" (unsupported) instead of being silently dropped.
- **Uncertain suggestions come first.**
  Unsupported suggestions are at the top, followed by the others in order of rising confidence.
  Supported suggestions with a confidence of 0.90 or more are shown in a compact list below.
- **The original stays in view.**
  The evidence is highlighted in the dictation.
  Selecting a suggestion jumps to its passage, if it is in the dictation.
- **Nothing is approved by accident.**
  Nothing is preselected, there is no "accept all", and holding down a key decides nothing.
  The review can only be saved when every suggestion has a decision.
- **The review can be measured.**
  A test with planted errors shows which of them are noticed during the review.
  The consequences of each result were [decided before the measurement](docs/en/measurement.md).

There is **no evidence** that this interface is better than another one.
That would need a comparison.

---

## Results

### Extraction

The evaluation covers 40 dictations with 184 expected entries.
A suggestion only counts as correct if all its fields are correct.

| | Precision | Recall | F1 | Wrong suggestions | of these, confidence of 0.90 or more |
|---|---|---|---|---|---|
| Rules (baseline) | 0.83 | 0.66 | 0.74 | 24 of 145 | 21 |
| **Qwen (`qwen3.8:27b`)** | **0.95** | **0.93** | **0.94** | **9 of 181** | **1** |

- With Qwen, uncertain suggestions are wrong more often, so its confidence is useful for sorting.
  With the baseline, it is the other way round.
- 5 of Qwen's 181 suggestions are unsupported, and 2 of these are wrong.
- 7 of the 176 supported suggestions are wrong as well.
  **The fact check shows where a suggestion comes from. It does not show whether it is right.**
  "Kein Fieber" (no fever) also supports the wrong suggestion "fever: present".

Sources: [evaluation report](extraction/evals/results/report.md) (in German), [model choice](docs/en/model-choice.md)

### Review

In the pilot, I reviewed 10 dictations with planted errors.

| | Result |
|---|---|
| Errors found | 10 of 10 |
| in the detailed section at the top | 5 of 5 |
| in the compact section | 5 of 5 |
| False alarms | 1 of 38 correct suggestions |
| Review time, rough guide only | median of 65 seconds per dictation |

- **This does not prove that the interface is safe.**
  Even if all errors were equally hard to spot and independent of each other, I could still miss up to about 26% in the long run (one-sided 95% bound).
- Under the measurement rules, this result alone is no reason to change the interface.
- The false alarm points to a gap in the data format.
  An HbA1c value from three months ago has no field for its date, so it looks like a current value.
- According to the gold standard, the dictations also contained 2 of Qwen's own errors, and both were accepted.
  Both suggestions are compatible with the text and only differ from the gold standard in the name or in the value field.

Sources: [measurement report](extraction/evals/measurements/report.md) (in German), [analysis of the pilot](docs/en/pilot.md), [measurement rules](docs/en/measurement.md)

### Waiting time

Waiting time is measured separately from review time.
For this, 3 normal dictations were submitted within 14 seconds:

| | Median |
|---|---|
| Queue | 77.6 seconds |
| Extraction with Qwen | 39.7 seconds |
| Review time | 33.0 seconds |

Only one extraction runs at a time, so dictations submitted later wait longer.
During the extraction, the dictation can already be read, or another one can be reviewed.
Three dictations are too few for general conclusions.
In the evaluation with 40 dictations, Qwen took a median of 34 seconds per dictation, measured on an RTX 4080 Super with 16 GB.

---

## Architecture

```mermaid
flowchart LR
    Web["Review interface<br/>Nuxt, Vue 3"] -->|dictations, reviews| API["API and queue<br/>.NET 10, FastEndpoints"]
    API <--> DB[("PostgreSQL")]
    API -->|dictation text| Extraction["Extraction and fact check<br/>Python, FastAPI"]
    Extraction --> Ollama["Ollama<br/>qwen3.8:27b"]
    Tools["Test sets and report<br/>Python"] <--> API

    classDef work fill:#0e3c36,stroke:#397d6e,color:#f5f5f5
    class Web,API,DB,Extraction,Ollama,Tools work
```

1. The API saves the dictation and responds immediately.
   The queue is stored in PostgreSQL, and a service in the API works through it.
2. The Python service gets suggestions from Qwen and checks their evidence.
   All suggestions appear together when the fact check is finished.
3. The review decisions are saved together, and only once.
   A local log for the measurement is saved with them.
   The original suggestions are kept.
4. During a test, the interface only receives the suggestions, not the solutions.
   The solutions only appear in the measurement data when all test dictations have been reviewed.

The data format is modelled on FHIR (Condition, MedicationStatement, Observation).
Values stay exactly as dictated.

---

## Tech stack

| Concern | Technology |
|---|---|
| Review interface | Nuxt 4 · Vue 3 · TypeScript |
| API and queue | .NET 10 · FastEndpoints · EF Core |
| Extraction and fact check | Python 3.13 · FastAPI · Pydantic |
| Database | PostgreSQL 18 with Docker Compose |
| Model | `qwen3.8:27b` with Ollama, local |
| CI | GitHub Actions |

---

## Limitations

- **Data:** All texts are synthetic and have not been reviewed by medical experts.
  Real dictations may be harder.
- **Reviewer:** I was the only reviewer.
  I have no medical training, and I know the project.
  I did not know beforehand that errors had been planted.
  However, the project brief, the measurement rules and the instructions mentioned them, without revealing which suggestions were affected.
- **Scope:** 10 test dictations are not many, and there was no comparison with another interface.
  Because every error was found, the test does not show where the weak points are either.
- **Review time:** It is only a rough guide.
  If more than 2 minutes pass without a decision, the review time of that dictation is not counted, but shorter interruptions go unnoticed.
- **Missed entries:** Reviewers cannot add an entry that has no suggestion.
  In the evaluation, 12 of the 184 expected entries were missing from Qwen's suggestions or not completely correct.
- **Time reference:** Findings have no field for their date.
- **Usability:** In windows up to 960 pixels wide, the dictation is above the suggestions.
  Decisions that have not been saved are lost when the page is reloaded.
- **Operation:** Login, permissions, deployment, speech recognition and strict FHIR conformance are not part of the project.
  If the API starts without a database, saving new dictations fails.

---

## Status

The extraction, API, review interface and measurement work, and the pilot is complete.
The interface redesign is underway.
After that, I can measure it again with a different test set.

<details>
<summary>Frontend milestone issues</summary>

| Issue | Task | Status |
| --- | --- | --- |
| [#1](https://github.com/goldbarth/countersign/issues/1) | Add design tokens and fonts | ☑ Done |
| [#2](https://github.com/goldbarth/countersign/issues/2) | Page frame with notice bar and header | ☑ Done |
| [#3](https://github.com/goldbarth/countersign/issues/3) | Pages instead of a single view | ☑ Implemented |
| [#4](https://github.com/goldbarth/countersign/issues/4) | Page: All dictations | ☐ Open |
| [#5](https://github.com/goldbarth/countersign/issues/5) | Page: New dictation | ☐ Open |
| [#6](https://github.com/goldbarth/countersign/issues/6) | Review: base layout and case header | ☐ Open |
| [#7](https://github.com/goldbarth/countersign/issues/7) | Review: dictation sheet with highlighter | ☐ Open |
| [#8](https://github.com/goldbarth/countersign/issues/8) | Review: suggestion card | ☐ Open |
| [#9](https://github.com/goldbarth/countersign/issues/9) | Review: decision as a three-way choice | ☐ Open |
| [#10](https://github.com/goldbarth/countersign/issues/10) | Review: marker for open suggestions | ☐ Open |
| [#11](https://github.com/goldbarth/countersign/issues/11) | Review: sticky bar for countersigning | ☐ Open |
| [#12](https://github.com/goldbarth/countersign/issues/12) | Review: AI origin line | ☐ Open |
| [#13](https://github.com/goldbarth/countersign/issues/13) | Review: waiting, running, failed | ☐ Open |
| [#14](https://github.com/goldbarth/countersign/issues/14) | Review: countersigned | ☐ Open |
| [#15](https://github.com/goldbarth/countersign/issues/15) | Dictation list: text preview and suggestion counts | ☐ Open |
| [#16](https://github.com/goldbarth/countersign/issues/16) | Store a timestamp per decision | ☐ Open |

[View the GitHub milestone](https://github.com/goldbarth/countersign/milestone/1)

</details>

---

## Running it

You need [mise](https://mise.jdx.dev), Docker with Compose, `make` and [Ollama](https://ollama.com).
Mise installs the pinned versions of the other tools.
The project was tested on Linux with an RTX 4080 Super with 16 GB and 32 GB of RAM.

```bash
mise trust && mise install
make setup
ollama pull qwen3.8:27b
make dev
```

Ollama must be running.
You can then open the app at http://127.0.0.1:3000.

| Command | Purpose |
|---|---|
| `make check` | run all checks; needs the database (`docker compose up -d --wait`) |
| `make eval MODELS="qwen3.8:27b"` | evaluate the baseline and Qwen again; overwrites the saved evaluation results |
| `make review-test SET=probe` | load the practice set while `make dev` is running; use `1`, `2` or `3` for the measured sets |
| `make report` | save the measurement data and write the report while `make dev` is running |
| `make report-rerender` | write the report again from the saved data, without the API |

Each of the measured sets 1 to 3 can only be loaded once per database, because its errors are known afterwards.
`make report` overwrites the saved measurement data with the data from your own database.

---

## Testing

| Layer | Scope |
|---|---|
| API · xUnit | Endpoints, queue, restarts and reviews with a real PostgreSQL database |
| Extraction · pytest | Rules, model adapter, fact check, evaluation, test sets and report |
| Web · Vitest | Review flow, keyboard, evidence, time measurement and polling with a simulated API |
| Web · Playwright | Dictation list, form and review URLs, plus browser Back navigation |
| Harness · unittest | Deliberate violations that the hooks must stop |

```bash
# Everything, with PostgreSQL and Chromium
make check

# Build, lint, format and tests that need neither a database nor a model
make check-fast

# Browser routing tests only
make check-web-routing
```

Start PostgreSQL with `docker compose up -d --wait` before running `make check`.
For the browser routing tests, install Chromium once after `make setup` with `(cd web && npx playwright install chromium)`.

---

## How it was built

The first version was built with Claude Code, phase by phase, following the [project brief](docs/projektauftrag.md) (in German).
I set the goals, released protected files, tested in the browser and committed the changes.

I am implementing the current interface redesign myself. [Frontend milestone](https://github.com/goldbarth/countersign/milestone/1)

The project is also the pilot for this harness:

- **Test protection:** Once committed, protected files such as existing tests, the gold standard and the `Makefile` are locked for the agent.
  Only I can release them, for one hour.
- **Stop gate:** When the agent finishes its work, `make check-fast` runs.
  The agent is blocked as long as any check fails.
- **Sandbox:** Write and network access are restricted for the agent's shell commands.
- **Red before green:** New behaviour starts with a test that fails for the expected reason.
  Some test cases already passed beforehand, for example when nothing is supposed to happen.
  For important parts, deliberately added bugs show whether the tests catch them.
- **Second AI:** At the end of each phase, Codex reviews the changes.
  There were 15 findings in phases 0 to 3: 12 were fixed, and 3 were rejected with a reason.

The harness rules are tested too, with deliberate violations that must be stopped.
The findings and decisions are in [review/reports](review/reports) (in German), and the rules for agents are in [AGENTS.md](AGENTS.md).

---

## License

[MIT](LICENSE) © Felix Wahl
