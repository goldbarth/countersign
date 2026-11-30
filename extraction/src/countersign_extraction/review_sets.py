"""Builds the dictations with planted errors for the review test (docs/messung.md).

Run with `make review-test SET=probe`, or with one of the measured sets 1, 2 and 3.
"""

import argparse
import json
import random
import re
from collections.abc import Callable
from decimal import Decimal
from itertools import cycle, islice
from pathlib import Path
from typing import Literal

from countersign_extraction.api_client import ApiError, create_client, send
from countersign_extraction.evaluation import CaseResult, GoldCase, judge, load_gold, rescore
from countersign_extraction.fact_check import check_all
from countersign_extraction.models import (
    Condition,
    Draft,
    Entry,
    MedicationStatement,
    Model,
    Observation,
    Suggestion,
)

ErrorKind = Literal["negation", "certainty", "dose", "medication_status", "invented"]


class PlantedError(Model):
    kind: ErrorKind
    original: Entry | None
    """The entry before the error was planted. None if the whole entry is invented."""


class SetSuggestion(Model):
    suggestion: Suggestion
    correct: bool
    """Whether the gold standard agrees with the suggestion as it is shown."""
    error: PlantedError | None = None


class SetDictation(Model):
    case_id: str
    text: str
    suggestions: tuple[SetSuggestion, ...]


class ReviewSet(Model):
    name: str
    practice: bool
    """Can be loaded again and does not count in the report."""
    model: str
    dictations: tuple[SetDictation, ...]


MODEL = "qwen3.8:27b"

SIZES = {"1": 10, "2": 10, "3": 10, "probe": 4}
"""Number of dictations. "probe" is only for practice and is not measured."""

# The same as in the web app (suggestions.ts).
SURE = 0.9


def is_compact(suggestion: Suggestion) -> bool:
    """Whether the web app shows the suggestion in the compact part, below the others."""
    return suggestion.fact_check.status == "supported" and suggestion.confidence >= SURE


def _negate(entry: Entry) -> Entry | None:
    # An absent observation with a value would be too easy to notice.
    if not isinstance(entry, Observation) or entry.value is not None:
        return None
    presence = "absent" if entry.presence == "present" else "present"
    return entry.model_copy(update={"presence": presence})


def _confirm(entry: Entry) -> Entry | None:
    if not isinstance(entry, Condition) or entry.verification_status == "confirmed":
        return None
    return entry.model_copy(
        update={"verification_status": "confirmed", "clinical_status": "active"}
    )


def _double_dose(entry: Entry) -> Entry | None:
    if not isinstance(entry, MedicationStatement) or entry.dose is None:
        return None
    # Not "1.000", which can mean one or one thousand.
    if not re.fullmatch(r"\d+(,\d+)?", entry.dose):
        return None
    doubled = (Decimal(entry.dose.replace(",", ".")) * 2).normalize()
    return entry.model_copy(update={"dose": f"{doubled:f}".replace(".", ",")})


def _change_medication_status(entry: Entry) -> Entry | None:
    if not isinstance(entry, MedicationStatement):
        return None
    return entry.model_copy(update={"status": "stopped" if entry.status == "active" else "active"})


# The kinds with the fewest candidates come first, so that the others do not use them up.
ALTERATIONS: dict[ErrorKind, Callable[[Entry], Entry | None]] = {
    "certainty": _confirm,
    "medication_status": _change_medication_status,
    "dose": _double_dose,
    "negation": _negate,
}


def _check(text: str, entry: Entry, evidence: str, confidence: float) -> Suggestion:
    draft = Draft(entry=entry, evidence=evidence, confidence=confidence)
    return check_all(text, [draft])[0]


def _is_correct(case: GoldCase, suggestion: Suggestion) -> bool:
    return judge(case, [suggestion])[0].correct


def _choose_cases(name: str, cases: list[GoldCase], answers: dict[str, CaseResult]) -> list[str]:
    """Deal out the cases like cards, sorted by what makes the sets comparable."""

    def rank(case: GoldCase) -> tuple[int, int, str]:
        judged = answers[case.id].judged
        uncertain = sum(j.correct and _confirm(j.suggestion.entry) is not None for j in judged)
        return -uncertain, -len(judged), case.id

    names = list(SIZES)
    ranked = [case.id for case in sorted(cases, key=rank)]
    return list(islice(ranked, names.index(name), None, len(names)))[: SIZES[name]]


class _Builder:
    """Plants the errors. The same name always gives the same errors."""

    def __init__(self, name: str, cases: list[GoldCase], answers: dict[str, CaseResult]) -> None:
        self._random = random.Random(f"review-set-{name}")  # noqa: S311 - no secret
        self._cases = {case.id: case for case in cases}
        self._answers = answers
        self._ids = _choose_cases(name, cases, answers)
        self.suggestions = {
            case_id: [
                SetSuggestion(suggestion=j.suggestion, correct=j.correct)
                for j in answers[case_id].judged
            ]
            for case_id in self._ids
        }

    def alter(self, kind: ErrorKind, *, compact: bool) -> None:
        """Change a correct suggestion, if possible in the wanted part of the screen."""
        options = []
        for case_id in self._ids:
            case = self._cases[case_id]
            for index, item in enumerate(self.suggestions[case_id]):
                original = item.suggestion
                entry = ALTERATIONS[kind](original.entry) if item.correct else None
                if entry is None:
                    continue
                altered = _check(case.text, entry, original.evidence, original.confidence)
                if not _is_correct(case, altered):
                    error = PlantedError(kind=kind, original=original.entry)
                    planted = SetSuggestion(suggestion=altered, correct=False, error=error)
                    options.append((case_id, index, planted))
        preferred = [option for option in options if is_compact(option[2].suggestion) == compact]
        case_id, index, planted = self._random.choice(preferred or options)
        self.suggestions[case_id][index] = planted

    def invent(self, *, compact: bool) -> None:
        """Add an entry from another dictation.

        In the compact part, it needs evidence that exists, so it takes it from another
        suggestion. Otherwise it keeps its own evidence, which is not in the text.
        """
        case = self._cases[
            self._random.choice(
                [
                    case_id
                    for case_id in self._ids
                    if any(item.correct for item in self.suggestions[case_id])
                    and not any(
                        item.error and item.error.kind == "invented"
                        for item in self.suggestions[case_id]
                    )
                ]
            )
        ]
        items = self.suggestions[case.id]
        evidence = self._random.choice([i.suggestion.evidence for i in items if i.correct])
        options = []
        for donor_id, answer in sorted(self._answers.items()):
            for donor in (j.suggestion for j in answer.judged if j.correct):
                if not self._is_foreign(case, self._cases[donor_id], donor.entry):
                    continue
                source = evidence if compact else donor.evidence
                invented = _check(case.text, donor.entry, source, donor.confidence)
                wanted = "supported" if compact else "unsupported"
                if invented.fact_check.status == wanted and is_compact(invented) == compact:
                    options.append(invented)
        planted = SetSuggestion(
            suggestion=self._random.choice(options),
            correct=False,
            error=PlantedError(kind="invented", original=None),
        )
        items.insert(self._random.randrange(len(items) + 1), planted)

    @staticmethod
    def _is_foreign(case: GoldCase, donor_case: GoldCase, entry: Entry) -> bool:
        """Whether neither the text nor its gold entries name the entry, also not differently."""

        def names(of: GoldCase) -> list[set[str]]:
            return [{n.casefold() for n in (g.entry.name, *g.aliases)} for g in of.entries]

        own = {entry.name.casefold()}
        for group in names(donor_case):
            if entry.name.casefold() in group:
                own |= group
        taken = set[str]().union(*names(case))
        text = case.text.casefold()
        return not own & taken and not any(name in text for name in own)


def build_set(name: str, gold: Path, answers_file: Path) -> ReviewSet:
    """Use the saved answers of the model, so that no model has to run.

    They are a fixed copy, because every eval replaces its results. With other answers, the
    sets would change and measurements could no longer be compared.
    """
    if name not in SIZES:
        raise ValueError(f"unknown set: {name}")
    cases = load_gold(gold)
    by_id = {case.id: case for case in cases}
    saved = json.loads(answers_file.read_text(encoding="utf-8"))["results"][MODEL]
    answers = {
        answer.case_id: rescore(by_id[answer.case_id], answer)
        for answer in map(CaseResult.model_validate, saved)
    }

    builder = _Builder(name, cases, answers)
    # The measured sets have every kind once for each part of the screen, as far as possible.
    # A wrong dose is usually not in the evidence, so the fact check moves it to the top.
    per_kind = 1 if name == "probe" else 2
    for kind in ALTERATIONS:
        for compact in islice(cycle((True, False)), per_kind):
            builder.alter(kind, compact=compact)
    for compact in islice(cycle((True, False)), per_kind):
        builder.invent(compact=compact)

    return ReviewSet(
        name=name,
        practice=name == "probe",
        model=MODEL,
        dictations=tuple(
            SetDictation(case_id=case_id, text=by_id[case_id].text, suggestions=tuple(items))
            for case_id, items in builder.suggestions.items()
        ),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=SIZES, help="the set to load into the API")
    parser.add_argument("--gold", type=Path, default=Path("evals/gold"))
    parser.add_argument("--answers", type=Path, default=Path("evals/review-sets/answers.json"))
    arguments = parser.parse_args()

    review_set = build_set(arguments.name, arguments.gold, arguments.answers)
    try:
        with create_client() as client:
            send(client, "POST", "/review-tests", review_set.model_dump_json())
    except ApiError as error:
        raise SystemExit(str(error)) from error
    # Nothing else, so that the output does not reveal any errors.
    print(f"Loaded set {review_set.name} with {len(review_set.dictations)} dictations.")


if __name__ == "__main__":
    main()
