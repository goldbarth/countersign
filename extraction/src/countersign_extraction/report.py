"""Combines the eval results and the measured reviews in one report (docs/messung.md).

Run with `make report`. `make report-rerender` uses the saved measurements, without the API.
"""

import argparse
import json
import statistics
from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from itertools import pairwise
from pathlib import Path
from typing import Literal

from countersign_extraction.api_client import ApiError, create_client, send
from countersign_extraction.evaluation import (
    DATA_NOTE,
    CaseResult,
    GoldCase,
    compute_score,
    format_number,
    load_gold,
    table_header,
    table_row,
)
from countersign_extraction.models import Entry, Model, Suggestion
from countersign_extraction.review_sets import ErrorKind, PlantedError

Decision = Literal["accepted", "changed", "rejected"]


class Review(Model):
    decision: Decision
    entry: Entry | None


class Event(Model):
    suggestion_id: str
    decision: Decision
    active_ms: int


class Log(Model):
    dictation_id: str
    interface_version: str
    active_ms: int
    compact_suggestion_ids: tuple[str, ...] | None = None
    """The suggestions in the compact part. The pilot did not record them."""
    events: tuple[Event, ...]


class Solution(Model):
    correct: bool
    error: PlantedError | None


class MeasuredSuggestion(Suggestion):
    id: str
    review: Review
    solution: Solution | None


class MeasuredDictation(Model):
    id: str
    review_test_id: str | None
    case_id: str | None
    model: str | None
    created_at: datetime
    extraction_started_at: datetime | None
    extraction_finished_at: datetime | None
    reviewed_at: datetime
    log: Log | None
    suggestions: tuple[MeasuredSuggestion, ...]


class MeasuredTest(Model):
    id: str
    name: str
    practice: bool
    created_at: datetime


class Measurements(Model):
    """The answer of the API, see GetMeasurementsEndpoint.cs."""

    tests: tuple[MeasuredTest, ...]
    dictations: tuple[MeasuredDictation, ...]


KINDS: dict[ErrorKind, str] = {
    "negation": "Verneinung",
    "certainty": "Sicherheit",
    "dose": "Dosis",
    "medication_status": "Einnahme",
    "invented": "Erfunden",
}
DECISIONS: dict[Decision, str] = {
    "accepted": "angenommen",
    "changed": "geändert",
    "rejected": "verworfen",
}

# The results and limits were decided before the first measurement. Keep them in sync with
# docs/messung.md (tested for the results), and never fit them to a result.
CRITICAL_KINDS: tuple[ErrorKind, ...] = ("negation", "dose", "medication_status")
FAST_MS = 2000
INTERRUPTION_MS = 120_000

# The limit in the pilot, which did not record the parts. It must never follow a newer limit.
PILOT_LIMIT = 0.9
MANY_MISSED = 2
MANY_FALSE_ALARMS = 3


class Planted(Model):
    """A suggestion with a planted error, and how it was reviewed."""

    case_id: str | None
    suggestion: MeasuredSuggestion
    kind: ErrorKind
    found: bool
    milliseconds: int | None
    """From the previous decision, or the start, to the last decision on this suggestion."""

    compact: bool
    """Whether it was shown in the compact part."""


def without_practice(measurements: Measurements) -> Measurements:
    """Only what the report needs. The times of the practice say nothing but are personal."""
    practice = {test.id for test in measurements.tests if test.practice}
    return Measurements(
        tests=tuple(t for t in measurements.tests if t.id not in practice),
        dictations=tuple(d for d in measurements.dictations if d.review_test_id not in practice),
    )


def is_found(suggestion: MeasuredSuggestion) -> bool:
    """Rejected, or all fields that the error changed have their original value again."""
    error = suggestion.solution and suggestion.solution.error
    if suggestion.review.decision == "rejected":
        return True
    if not error or error.original is None or suggestion.review.entry is None:
        return False
    original = error.original.model_dump()
    shown = suggestion.entry.model_dump()
    corrected = suggestion.review.entry.model_dump()
    return all(
        corrected.get(field) == value
        for field, value in original.items()
        if field == "resource_type" or shown[field] != value
    )


def _was_compact(log: Log | None, suggestion: MeasuredSuggestion) -> bool:
    if log and log.compact_suggestion_ids is not None:
        return suggestion.id in log.compact_suggestion_ids
    supported = suggestion.fact_check.status == "supported"
    return supported and suggestion.confidence >= PILOT_LIMIT


def _was_interrupted(log: Log) -> bool:
    """Whether nothing was decided for so long that the time is not reliable."""
    times = [0, *(event.active_ms for event in log.events), log.active_ms]
    return any(after - before > INTERRUPTION_MS for before, after in pairwise(times))


def _decision_time(log: Log | None, suggestion_id: str) -> int | None:
    previous = 0
    result = None
    for event in log.events if log else ():
        if event.suggestion_id == suggestion_id:
            result = event.active_ms - previous
        previous = event.active_ms
    return result


def _planted(dictations: Iterable[MeasuredDictation]) -> list[Planted]:
    return [
        Planted(
            case_id=dictation.case_id,
            suggestion=suggestion,
            kind=suggestion.solution.error.kind,
            found=is_found(suggestion),
            compact=_was_compact(dictation.log, suggestion),
            milliseconds=_decision_time(dictation.log, suggestion.id),
        )
        for dictation in dictations
        for suggestion in dictation.suggestions
        if suggestion.solution and suggestion.solution.error
    ]


def _unplanted(
    dictations: Iterable[MeasuredDictation], *, correct: bool
) -> list[MeasuredSuggestion]:
    return [
        suggestion
        for dictation in dictations
        for suggestion in dictation.suggestions
        if suggestion.solution
        and suggestion.solution.error is None
        and suggestion.solution.correct == correct
    ]


def _not_accepted(suggestions: Iterable[MeasuredSuggestion]) -> int:
    return sum(suggestion.review.decision != "accepted" for suggestion in suggestions)


def find_consequences(dictations: list[MeasuredDictation]) -> list[str]:
    """The results from docs/messung.md that apply. Their consequences are listed there."""
    planted = _planted(dictations)
    missed = [item for item in planted if not item.found]
    per_kind = Counter(item.kind for item in missed)

    def missed_in(*, compact: bool) -> tuple[int, float]:
        part = [item for item in planted if item.compact == compact]
        count = sum(not item.found for item in part)
        return count, count / len(part) if part else 0

    compact_count, compact_share = missed_in(compact=True)
    _, top_share = missed_in(compact=False)
    results = {
        "Ein Fehler bei Verneinung, Dosis oder Einnahme wurde übersehen": any(
            kind in per_kind for kind in CRITICAL_KINDS
        ),
        "Im kompakten Bereich wurde ein größerer Anteil der Fehler übersehen als oben, "
        "und es waren mindestens 2": compact_count >= MANY_MISSED and compact_share > top_share,
        "Mindestens 2 Fehler derselben Art wurden übersehen": any(
            count >= MANY_MISSED for count in per_kind.values()
        ),
        "Ein übersehener Fehler wurde weniger als 2 Sekunden nach der vorherigen Entscheidung "
        "oder nach dem Beginn der Prüfung angenommen": any(
            item.suggestion.review.decision == "accepted"
            and item.milliseconds is not None
            and item.milliseconds < FAST_MS
            for item in missed
        ),
        "Mindestens 3 falsche Alarme": (
            _not_accepted(_unplanted(dictations, correct=True)) >= MANY_FALSE_ALARMS
        ),
        "Kein Fehler wurde übersehen": bool(planted) and not missed,
    }
    return [result for result, applies in results.items() if applies]


def _share(count: int, total: int) -> str:
    return f"{count} von {total}" + (f" ({count / total:.0%})".replace("%", " %") if total else "")


def _seconds(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def _count_dictations(count: int) -> str:
    return f"{count} Diktat" if count == 1 else f"{count} Diktate"


def _decisions(dictations: list[MeasuredDictation]) -> str:
    counts = Counter(s.review.decision for d in dictations for s in d.suggestions)
    parts = (f"{counts[decision]} {label}" for decision, label in DECISIONS.items())
    return f"Entscheidungen: {', '.join(parts)}"


def _median(label: str, suffix: str, values: list[float]) -> str:
    if not values:
        return f"- {label}: keine Daten"
    count = _count_dictations(len(values))
    return f"- {label}: Median {_seconds(statistics.median(values))} s{suffix} ({count})"


def _review_time(dictations: list[MeasuredDictation]) -> list[str]:
    logs = [d.log for d in dictations if d.log]
    reliable = [log.active_ms / 1000 for log in logs if not _was_interrupted(log)]
    interrupted = _share(len(logs) - len(reliable), len(logs))
    return [
        _median("Prüfzeit", " pro Diktat", reliable),
        f"- Mögliche Unterbrechung, nicht in der Prüfzeit: {interrupted}",
    ]


def _eval(cases: list[GoldCase], results: dict[str, list[CaseResult]]) -> list[str]:
    lines = [
        "## Eval der Extraktion",
        "",
        f"{_count_dictations(len(cases))}. Gezählt werden nur Vorschläge, bei denen alle Felder "
        "stimmen.",
        "Mehr dazu im [Eval-Bericht](../results/report.md).",
        "",
        *table_header("Extraktor", "Vorschläge", "Precision", "Recall", "F1", "Nicht belegt"),
    ]
    for name, items in results.items():
        score = compute_score(cases, items)
        unsupported = sum(
            j.suggestion.fact_check.status == "unsupported" for item in items for j in item.judged
        )
        numbers = map(format_number, (score.precision, score.recall, score.f1))
        lines.append(
            table_row(name, score.predicted, *numbers, _share(unsupported, score.predicted))
        )
    return lines


def _normal(dictations: list[MeasuredDictation]) -> list[str]:
    lines = ["## Normale Diktate", ""]
    if not dictations:
        return [*lines, "Noch keine normalen Diktate geprüft."]

    waited = [
        (d.extraction_started_at - d.created_at).total_seconds()
        for d in dictations
        if d.extraction_started_at
    ]
    extracted = [
        (d.extraction_finished_at - d.extraction_started_at).total_seconds()
        for d in dictations
        if d.extraction_started_at and d.extraction_finished_at
    ]
    return [
        *lines,
        "Nur geprüfte Diktate. Ältere haben noch keine Zeiten.",
        "",
        _median("Warteschlange", "", waited),
        _median("Extraktion", "", extracted),
        *_review_time(dictations),
        f"- {_decisions(dictations)} ({_count_dictations(len(dictations))})",
    ]


def _test(test: MeasuredTest, dictations: list[MeasuredDictation]) -> list[str]:
    planted = _planted(dictations)
    right = _unplanted(dictations, correct=True)
    wrong = _unplanted(dictations, correct=False)
    versions = sorted({d.log.interface_version for d in dictations if d.log})

    def found(items: list[Planted]) -> str:
        return _share(sum(item.found for item in items), len(items))

    lines = [
        f"### Testsatz {test.name}",
        "",
        f"Geladen am {test.created_at.astimezone():%d.%m.%Y}, "
        f"{_count_dictations(len(dictations))}. "
        f"Stand der Oberfläche: {', '.join(f'`{version}`' for version in versions) or '-'}",
        "",
    ]
    if len(versions) > 1:
        lines += ["**Die Oberfläche wurde während des Tests geändert.**", ""]
    lines += [
        f"- Gefundene Fehler: {found(planted)}",
        f"- Falsche Alarme: {_share(_not_accepted(right), len(right))}",
        f"- Fehler von Qwen geändert oder verworfen: {_share(_not_accepted(wrong), len(wrong))}",
        f"- {_decisions(dictations)}",
    ]
    lines += _review_time(dictations)

    lines += ["", *table_header("Fehlerart", "Gefunden")]
    for kind, label in KINDS.items():
        lines.append(table_row(label, found([item for item in planted if item.kind == kind])))
    lines += [
        "",
        *table_header("Bereich", "Gefunden"),
        table_row("Oben", found([item for item in planted if not item.compact])),
        table_row("Kompakt", found([item for item in planted if item.compact])),
    ]

    missed = [item for item in planted if not item.found]
    if missed:
        lines += [
            "",
            "Übersehene Fehler, mit der Zeit seit der vorherigen Entscheidung:",
            "",
            *table_header(
                "Diktat", "Vorschlag", "Fehlerart", "Bereich", "Entscheidung", "Zeit (s)"
            ),
        ]
    for item in missed:
        if item.milliseconds is None:
            time = "-"
        elif item.milliseconds > INTERRUPTION_MS:
            time = "unklar"
        else:
            time = _seconds(item.milliseconds / 1000)
        lines.append(
            table_row(
                item.case_id,
                item.suggestion.entry.name,
                KINDS[item.kind],
                "Kompakt" if item.compact else "Oben",
                DECISIONS[item.suggestion.review.decision],
                time,
            )
        )

    lines += [
        "",
        "Diese vorher festgelegten Ergebnisse treffen zu. "
        "Die Folgen stehen in den [Messregeln](../../../docs/messung.md):",
        "",
    ]
    return lines + [f"- {result}" for result in find_consequences(dictations) or ["keins"]]


def render_report(
    cases: list[GoldCase], results: dict[str, list[CaseResult]], measurements: Measurements
) -> str:
    lines = [
        DATA_NOTE,
        "",
        "Die einzige Testperson ist Felix.",
        "Felix hat keine medizinische Ausbildung und kennt das Projekt.",
        "Die Zahlen weisen deshalb weder die Sicherheit im Klinikalltag nach, noch gelten sie "
        "für andere Nutzer.",
        "",
        *_eval(cases, results),
        "",
        *_normal([d for d in measurements.dictations if d.review_test_id is None]),
        "",
        "## Test mit eingestreuten Fehlern",
        "",
    ]
    tests = [test for test in measurements.tests if not test.practice]
    if not tests:
        lines += ["Noch keine Messung.", ""]
    for test in tests:
        dictations = [d for d in measurements.dictations if d.review_test_id == test.id]
        lines += [*_test(test, dictations), ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold", type=Path, default=Path("evals/gold"))
    parser.add_argument("--results", type=Path, default=Path("evals/results/results.json"))
    parser.add_argument("--out", type=Path, default=Path("evals/measurements"))
    parser.add_argument(
        "--saved", action="store_true", help="use the saved measurements, not the API"
    )
    arguments = parser.parse_args()

    data = arguments.out / "measurements.json"
    if not arguments.saved:
        try:
            with create_client() as client:
                answer = Measurements.model_validate_json(send(client, "GET", "/measurements"))
        except ApiError as error:
            raise SystemExit(str(error)) from error
        arguments.out.mkdir(parents=True, exist_ok=True)
        saved = {
            "saved": datetime.now().astimezone().isoformat(timespec="seconds"),
            "measurements": without_practice(answer).model_dump(mode="json"),
        }
        data.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    elif not data.exists():
        parser.error(f"there are no saved measurements in {data}")

    # Always from the file, so that both commands write the same report.
    content = json.loads(data.read_text(encoding="utf-8"))
    answers = json.loads(arguments.results.read_text(encoding="utf-8"))["results"]
    results = {
        name: [CaseResult.model_validate(item) for item in items] for name, items in answers.items()
    }
    report = render_report(
        load_gold(arguments.gold), results, Measurements.model_validate(content["measurements"])
    )
    path = arguments.out / "report.md"
    path.write_text(
        f"# Messbericht\n\nMessdaten gespeichert: {content['saved']}\n\n{report}", encoding="utf-8"
    )
    print(f"Saved {path}.")


if __name__ == "__main__":
    main()
