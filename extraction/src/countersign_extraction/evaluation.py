"""Compares extractors with the gold standard and writes a report.

Run with `make eval`, or `make eval MODELS="model-a model-b"` to include models in Ollama.
`make eval-rescore` checks and judges the saved answers again, without running anything.
"""

import argparse
import json
import statistics
import time
from datetime import datetime
from functools import cache
from pathlib import Path

from pydantic import Field

from countersign_extraction.fact_check import check_all
from countersign_extraction.models import (
    Draft,
    Entry,
    ExtractionError,
    Extractor,
    Model,
    Suggestion,
)
from countersign_extraction.ollama import OllamaExtractor, create_client
from countersign_extraction.rules import RuleExtractor

TYPES = {
    "Condition": "Diagnosen",
    "MedicationStatement": "Medikation",
    "Observation": "Befunde",
}
# The link is relative to evals/results/, where the report is written by default.
DATA_NOTE = (
    "Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. "
    "Keine medizinische Fachprüfung.\n"
    "Details: [Prüfung des Goldstandards](../../../docs/goldstandard-pruefung.md)"
)
CONFIDENCE_BINS = (
    ("unter 0,50", 0.0, 0.5),
    ("0,50 bis 0,70", 0.5, 0.7),
    ("0,70 bis 0,90", 0.7, 0.9),
    ("ab 0,90", 0.9, 1.01),
)


class GoldEntry(Model):
    entry: Entry
    aliases: tuple[str, ...] = ()
    """Other names that count as correct."""
    evidence: str


class GoldCase(Model):
    id: str
    tags: tuple[str, ...] = Field(min_length=1)
    text: str
    entries: tuple[GoldEntry, ...]


class Judged(Model):
    suggestion: Suggestion
    found: bool
    """Type and name match a gold entry."""
    correct: bool
    """All other fields match as well."""


class CaseResult(Model):
    case_id: str
    judged: tuple[Judged, ...] = ()
    error: str | None = None
    seconds: float = 0


class Score(Model):
    """A ratio without data is None: "nothing to find" must not look like "found nothing"."""

    true_positives: int
    predicted: int
    expected: int

    @property
    def precision(self) -> float | None:
        return self.true_positives / self.predicted if self.predicted else None

    @property
    def recall(self) -> float | None:
        return self.true_positives / self.expected if self.expected else None

    @property
    def f1(self) -> float | None:
        total = self.predicted + self.expected
        return 2 * self.true_positives / total if total else None


def load_gold(directory: Path) -> list[GoldCase]:
    return [
        GoldCase.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted(directory.glob("*.json"))
    ]


def _normalise(value: str | None) -> str | None:
    return None if value is None else " ".join(value.split()).casefold()


def _same_name(entry: Entry, gold: GoldEntry) -> bool:
    names = {_normalise(name) for name in (gold.entry.name, *gold.aliases)}
    return entry.resource_type == gold.entry.resource_type and _normalise(entry.name) in names


def _same_fields(entry: Entry, gold: GoldEntry) -> bool:
    def fields(item: Entry) -> dict[str, str | None]:
        return {key: _normalise(value) for key, value in item.model_dump(exclude={"name"}).items()}

    return _same_name(entry, gold) and fields(entry) == fields(gold.entry)


def judge(case: GoldCase, suggestions: list[Suggestion]) -> tuple[Judged, ...]:
    """Match each suggestion with at most one gold entry.

    Chooses the assignment with the most correct suggestions, then the most found ones. Taking
    the first match instead would make the score depend on the order when names overlap.
    """

    @cache
    def best(index: int, used: frozenset[int]) -> tuple[int, int, tuple[int | None, ...]]:
        """Number of correct and found suggestions from `index` on, and their gold entries."""
        if index == len(suggestions):
            return 0, 0, ()
        entry = suggestions[index].entry
        options: list[tuple[int, int, tuple[int | None, ...]]] = []
        for number, gold in enumerate(case.entries):
            if number not in used and _same_name(entry, gold):
                correct, found, rest = best(index + 1, used | {number})
                options.append((correct + _same_fields(entry, gold), found + 1, (number, *rest)))
        correct, found, rest = best(index + 1, used)
        options.append((correct, found, (None, *rest)))
        return max(options, key=lambda option: option[:2])

    return tuple(
        Judged(
            suggestion=suggestion,
            found=number is not None,
            correct=number is not None and _same_fields(suggestion.entry, case.entries[number]),
        )
        for suggestion, number in zip(suggestions, best(0, frozenset())[2], strict=True)
    )


def run_case(extractor: Extractor, case: GoldCase) -> CaseResult:
    started = time.perf_counter()
    try:
        drafts = extractor.extract(case.text)
    except ExtractionError as error:
        return CaseResult(case_id=case.id, error=str(error), seconds=time.perf_counter() - started)
    seconds = time.perf_counter() - started
    return CaseResult(
        case_id=case.id, judged=judge(case, check_all(case.text, drafts)), seconds=seconds
    )


def rescore(case: GoldCase, result: CaseResult) -> CaseResult:
    """Check and judge a saved answer again. Only valid while the dictation is unchanged."""
    if result.error is not None:
        return result
    drafts = [
        Draft(
            entry=item.suggestion.entry,
            evidence=item.suggestion.evidence,
            confidence=item.suggestion.confidence,
        )
        for item in result.judged
    ]
    return result.model_copy(update={"judged": judge(case, check_all(case.text, drafts))})


def separation(judged: list[Judged]) -> float | None:
    """How often a wrong suggestion is less certain than a correct one (AUROC, ties half).

    1 is perfect, 0.5 is chance. None if there are only correct or only wrong suggestions.
    """
    right = [j.suggestion.confidence for j in judged if j.correct]
    wrong = [j.suggestion.confidence for j in judged if not j.correct]
    if not right or not wrong:
        return None
    wins = sum((r > w) + 0.5 * (r == w) for r in right for w in wrong)
    return wins / (len(right) * len(wrong))


def compute_score(
    cases: list[GoldCase],
    results: list[CaseResult],
    resource_type: str | None = None,
    *,
    strict: bool = True,
) -> Score:
    ids = {case.id for case in cases}
    judged = [
        j
        for result in results
        if result.case_id in ids
        for j in result.judged
        if resource_type in (None, j.suggestion.entry.resource_type)
    ]
    return Score(
        true_positives=sum(j.correct if strict else j.found for j in judged),
        predicted=len(judged),
        expected=sum(
            resource_type in (None, gold.entry.resource_type)
            for case in cases
            for gold in case.entries
        ),
    )


def format_number(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}".replace(".", ",")


def table_row(*cells: object) -> str:
    return "| " + " | ".join(str(cell) for cell in cells) + " |"


def table_header(*cells: str) -> list[str]:
    return [table_row(*cells), "|" + "---|" * len(cells)]


def _quality(cases: list[GoldCase], results: dict[str, list[CaseResult]]) -> list[str]:
    lines = [
        "## Qualität",
        "",
        "Precision, Recall und F1 zählen nur Vorschläge, bei denen alle Felder stimmen.",
        'Bei "F1 Name" müssen nur Typ und Name stimmen.',
        "Fehlgeschlagene Diktate zählen als komplett übersehen.",
        "",
        *table_header(
            "Typ", "Extraktor", "Vorschläge", "Erwartet", "Precision", "Recall", "F1", "F1 Name"
        ),
    ]
    for resource_type, label in [(None, "Gesamt"), *TYPES.items()]:
        for name, items in results.items():
            score = compute_score(cases, items, resource_type)
            by_name = compute_score(cases, items, resource_type, strict=False)
            lines.append(
                table_row(
                    label,
                    name,
                    score.predicted,
                    score.expected,
                    *map(format_number, (score.precision, score.recall, score.f1, by_name.f1)),
                )
            )
    return lines


def _difficulty(cases: list[GoldCase], results: dict[str, list[CaseResult]]) -> list[str]:
    lines = [
        "## F1 nach Schwierigkeit",
        "",
        "Gezählt werden alle Einträge der Diktate mit diesem Merkmal, nicht nur die schwierigen.",
        "",
        *table_header("Merkmal", "Diktate", *results),
    ]
    for tag in sorted({tag for case in cases for tag in case.tags}):
        tagged = [case for case in cases if tag in case.tags]
        scores = [format_number(compute_score(tagged, items).f1) for items in results.values()]
        lines.append(table_row(tag, len(tagged), *scores))
    return lines


def _fact_check(judged: dict[str, list[Judged]]) -> list[str]:
    lines = [
        "## Faktencheck",
        "",
        "Die letzten beiden Spalten zeigen, wie viele Vorschläge jeweils falsch sind.",
        "",
        *table_header("Extraktor", "Nicht belegt", "Falsch, nicht belegt", "Falsch, belegt"),
    ]
    for name, items in judged.items():
        groups: dict[str, list[Judged]] = {"unsupported": [], "supported": []}
        for item in items:
            groups[item.suggestion.fact_check.status].append(item)
        count = len(groups["unsupported"])
        share = f" ({count / len(items):.0%})".replace("%", " %") if items else ""
        wrong = [
            f"{sum(not j.correct for j in group)} von {len(group)}" for group in groups.values()
        ]
        lines.append(table_row(name, f"{count} von {len(items)}{share}", *wrong))
    return lines


def _calibration(judged: dict[str, list[Judged]]) -> list[str]:
    lines = [
        "## Kalibrierung",
        "",
        "Gut kalibriert heißt: Die mittlere Konfidenz entspricht etwa dem Anteil der richtigen "
        "Vorschläge.",
        "",
        *table_header(
            "Extraktor", "Konfidenz", "Vorschläge", "Mittlere Konfidenz", "Anteil richtig"
        ),
    ]
    for name, items in judged.items():
        for label, low, high in CONFIDENCE_BINS:
            group = [j for j in items if low <= j.suggestion.confidence < high]
            size = len(group)
            mean = sum(j.suggestion.confidence for j in group) / size if size else None
            right = sum(j.correct for j in group) / size if size else None
            lines.append(table_row(name, label, size, format_number(mean), format_number(right)))
    lines += [
        "",
        "Die Trennschärfe ist der Anteil der Paare aus einem falschen und einem richtigen "
        "Vorschlag, bei denen der falsche die niedrigere Konfidenz hat.",
        "1,00 ist perfekt, 0,50 ist Zufall.",
        "",
        *table_header("Extraktor", "Trennschärfe"),
    ]
    lines += [table_row(name, format_number(separation(items))) for name, items in judged.items()]
    return lines


def _runs(results: dict[str, list[CaseResult]]) -> list[str]:
    lines = [
        "## Laufzeit und Fehler",
        "",
        "Das erste Diktat eines Modells kann das Laden des Modells enthalten.",
        "",
        *table_header("Extraktor", "Median (s)", "Maximum (s)", "Fehlgeschlagen"),
    ]
    errors = []
    for name, items in results.items():
        seconds = [item.seconds for item in items]
        failed = [item for item in items if item.error is not None]
        median = format_number(statistics.median(seconds))
        lines.append(table_row(name, median, format_number(max(seconds)), len(failed)))
        errors += [f"- `{item.case_id}` ({name}): {item.error}" for item in failed]
    return [*lines, "", *errors] if errors else lines


def render_report(cases: list[GoldCase], results: dict[str, list[CaseResult]]) -> str:
    expected = sorted(case.id for case in cases)
    for name, items in results.items():
        if sorted(item.case_id for item in items) != expected:
            raise ValueError(f"{name} does not have exactly one result for every gold case")
    judged = {name: [j for item in items for j in item.judged] for name, items in results.items()}
    sections = [
        _quality(cases, results),
        _difficulty(cases, results),
        _fact_check(judged),
        _calibration(judged),
        _runs(results),
    ]
    return "\n\n".join([DATA_NOTE, *("\n".join(section) for section in sections)]) + "\n"


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _save(
    directory: Path,
    cases: list[GoldCase],
    results: dict[str, list[CaseResult]],
    created: str,
    rescored: str | None = None,
) -> None:
    title = f"# Eval-Bericht\n\nErstellt: {created}, {len(cases)} Diktate.\n"
    if rescored:
        title += f"Gespeicherte Antworten neu bewertet: {rescored}\n"
    title += "\n"
    raw = {
        name: [item.model_dump(mode="json") for item in items] for name, items in results.items()
    }
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "report.md").write_text(title + render_report(cases, results), encoding="utf-8")
    (directory / "results.json").write_text(
        json.dumps(
            {"created": created, "rescored": rescored, "results": raw}, ensure_ascii=False, indent=1
        )
        + "\n",
        encoding="utf-8",
    )


def _rescore_all(directory: Path, cases: list[GoldCase]) -> None:
    saved = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    by_id = {case.id: case for case in cases}
    results = {
        name: [rescore(by_id[item.case_id], item) for item in map(CaseResult.model_validate, items)]
        for name, items in saved["results"].items()
    }
    _save(directory, cases, results, saved["created"], rescored=_now())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*", help="models in Ollama to compare with the rules")
    parser.add_argument("--gold", type=Path, default=Path("evals/gold"))
    parser.add_argument("--out", type=Path, default=Path("evals/results"))
    parser.add_argument(
        "--rescore", action="store_true", help="judge the saved answers again, run nothing"
    )
    arguments = parser.parse_args()

    cases = load_gold(arguments.gold)
    if not cases:
        parser.error(f"no gold cases in {arguments.gold}")
    if arguments.rescore:
        _rescore_all(arguments.out, cases)
        return
    results: dict[str, list[CaseResult]] = {}
    with create_client() as client:
        extractors: list[Extractor] = [RuleExtractor()]
        extractors += [OllamaExtractor(model, client) for model in arguments.models]
        for extractor in extractors:
            results[extractor.name] = []
            for number, case in enumerate(cases, start=1):
                result = run_case(extractor, case)
                results[extractor.name].append(result)
                outcome = result.error or f"{len(result.judged)} suggestions"
                print(
                    f"{extractor.name} {number}/{len(cases)} {case.id}: "
                    f"{outcome} ({result.seconds:.1f} s)",
                    flush=True,
                )
            # Saved after each extractor, because a run with several models can take long.
            _save(arguments.out, cases, results, created=_now())
    print(f"Report: {arguments.out / 'report.md'}")


if __name__ == "__main__":
    main()
