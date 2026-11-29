import re
from pathlib import Path

import pytest

from countersign_extraction.evaluation import (
    CaseResult,
    GoldCase,
    GoldEntry,
    Judged,
    Score,
    judge,
    render_report,
    rescore,
    run_case,
    separation,
)
from countersign_extraction.fact_check import check_all
from countersign_extraction.models import (
    Condition,
    Draft,
    Entry,
    ExtractionError,
    FactCheck,
    MedicationStatement,
    Observation,
    Suggestion,
)

TEXT = "Kein Fieber. Ramipril 5 mg."
NO_FEVER = Observation(name="Fieber", presence="absent")
FEVER = Observation(name="Fieber", presence="present")
RAMIPRIL = MedicationStatement(name="Ramipril", status="active", dose="5", dose_unit="mg")
CASE = GoldCase(
    id="case",
    tags=("verneinung",),
    text=TEXT,
    entries=(
        GoldEntry(entry=NO_FEVER, aliases=("erhöhte Temperatur",), evidence="Kein Fieber"),
        GoldEntry(entry=RAMIPRIL, evidence="Ramipril 5 mg"),
    ),
)


def suggest(
    *entries: Entry, confidence: float = 0.9, evidence: str = "Kein Fieber"
) -> list[Suggestion]:
    drafts = [Draft(entry=e, evidence=evidence, confidence=confidence) for e in entries]
    return check_all(TEXT, drafts)


def verdicts(*entries: Entry) -> list[tuple[bool, bool]]:
    return [(j.found, j.correct) for j in judge(CASE, suggest(*entries))]


class FakeExtractor:
    name = "fake"

    def __init__(self, result: list[Draft] | ExtractionError) -> None:
        self.result = result

    def extract(self, text: str) -> list[Draft]:
        if isinstance(self.result, ExtractionError):
            raise self.result
        return self.result


def test_exact_entry_is_correct() -> None:
    assert verdicts(NO_FEVER, RAMIPRIL) == [(True, True), (True, True)]


def test_wrong_field_is_found_but_not_correct() -> None:
    assert verdicts(FEVER) == [(True, False)]


def test_unknown_name_is_neither() -> None:
    assert verdicts(Observation(name="Husten", presence="absent")) == [(False, False)]


def test_same_name_with_another_type_does_not_match() -> None:
    condition = Condition(name="Fieber", verification_status="refuted", clinical_status=None)

    assert verdicts(condition) == [(False, False)]


def test_aliases_case_and_spacing_do_not_matter_for_names() -> None:
    entry = Observation(name="Erhöhte  temperatur", presence="absent")

    assert verdicts(entry) == [(True, True)]


def test_each_gold_entry_matches_only_once() -> None:
    assert verdicts(NO_FEVER, NO_FEVER) == [(True, True), (False, False)]


def test_correct_suggestion_wins_over_an_earlier_wrong_one() -> None:
    assert verdicts(FEVER, NO_FEVER) == [(False, False), (True, True)]


@pytest.mark.parametrize("gold_order", [(0, 1), (1, 0)])
@pytest.mark.parametrize("names", [("A", "B"), ("B", "A")])
def test_order_does_not_matter_when_names_overlap(
    names: tuple[str, str], gold_order: tuple[int, int]
) -> None:
    gold = (
        GoldEntry(entry=Observation(name="B", presence="present"), aliases=("A",), evidence="x"),
        GoldEntry(entry=Observation(name="A", presence="present"), evidence="x"),
    )
    case = CASE.model_copy(update={"entries": tuple(gold[index] for index in gold_order)})

    result = judge(case, suggest(*(Observation(name=n, presence="present") for n in names)))

    assert [j.correct for j in result] == [True, True]


@pytest.mark.parametrize("gold_order", [(0, 1), (1, 0)])
def test_a_correct_match_leaves_room_for_one_that_only_has_the_right_name(
    gold_order: tuple[int, int],
) -> None:
    gold = (
        GoldEntry(entry=Observation(name="B", presence="present"), aliases=("A",), evidence="x"),
        GoldEntry(entry=Observation(name="A", presence="present"), evidence="x"),
    )
    case = CASE.model_copy(update={"entries": tuple(gold[index] for index in gold_order)})
    entries = (
        Observation(name="A", presence="present"),
        Observation(name="B", presence="absent"),
    )

    result = judge(case, suggest(*entries))

    assert [(j.found, j.correct) for j in result] == [(True, True), (True, False)]


def test_rescore_checks_and_judges_saved_answers_again() -> None:
    [suggestion] = suggest(NO_FEVER, evidence="invented")
    outdated = Judged(
        suggestion=suggestion.model_copy(update={"fact_check": FactCheck(status="supported")}),
        found=False,
        correct=False,
    )

    result = rescore(CASE, CaseResult(case_id="case", judged=(outdated,), seconds=3))

    assert result.judged[0].correct
    assert result.judged[0].suggestion.fact_check.status == "unsupported"
    assert result.seconds == 3


def test_rescore_keeps_failed_cases() -> None:
    failed = CaseResult(case_id="case", error="no answer", seconds=1)

    assert rescore(CASE, failed) == failed


def test_median_of_an_even_number_of_cases_is_the_mean_of_the_middle_two() -> None:
    other = CASE.model_copy(update={"id": "other"})
    results = [CaseResult(case_id="case", seconds=1), CaseResult(case_id="other", seconds=2)]

    report = render_report([CASE, other], {"rules": results})

    assert "| rules | 1,50 | 2,00 | 0 |" in report


def test_score() -> None:
    score = Score(true_positives=3, predicted=4, expected=6)

    assert score.precision == pytest.approx(0.75)
    assert score.recall == pytest.approx(0.5)
    assert score.f1 == pytest.approx(0.6)


def test_score_without_data_is_undefined_and_not_zero() -> None:
    score = Score(true_positives=0, predicted=0, expected=0)

    assert (score.precision, score.recall, score.f1) == (None, None, None)


def test_score_is_zero_if_nothing_was_found() -> None:
    assert Score(true_positives=0, predicted=0, expected=2).f1 == 0


def test_failed_extraction_is_recorded() -> None:
    result = run_case(FakeExtractor(ExtractionError("no answer")), CASE)

    assert result.error == "no answer"
    assert result.judged == ()


def test_run_checks_facts_and_judges() -> None:
    draft = Draft(entry=NO_FEVER, evidence="not in the text", confidence=0.4)

    result = run_case(FakeExtractor([draft]), CASE)

    assert result.error is None
    assert result.judged[0].correct
    assert result.judged[0].suggestion.fact_check.status == "unsupported"


def judged(confidence: float, correct: bool) -> Judged:
    suggestion = Suggestion(
        entry=NO_FEVER,
        evidence="Kein Fieber",
        confidence=confidence,
        fact_check=FactCheck(status="supported"),
    )
    return Judged(suggestion=suggestion, found=correct, correct=correct)


@pytest.mark.parametrize(
    ("items", "expected"),
    [
        ([judged(0.9, True), judged(0.2, False)], 1.0),
        ([judged(0.2, True), judged(0.9, False)], 0.0),
        ([judged(0.5, True), judged(0.5, False)], 0.5),
        ([judged(0.9, True)], None),
        ([], None),
    ],
)
def test_separation_says_how_often_wrong_suggestions_are_less_certain(
    items: list[Judged], expected: float | None
) -> None:
    assert separation(items) == expected


def test_report_compares_extractors_and_counts_failed_cases_as_missed() -> None:
    good = CaseResult(case_id="case", judged=judge(CASE, suggest(NO_FEVER, RAMIPRIL)), seconds=2)
    failed = CaseResult(case_id="case", error="no answer", seconds=1)

    report = render_report([CASE], {"rules": [good], "some-model": [failed]})

    assert "| Gesamt | rules | 2 | 2 | 1,00 | 1,00 | 1,00 | 1,00 |" in report
    assert "| Gesamt | some-model | 0 | 2 | - | 0,00 | 0,00 | 0,00 |" in report
    assert "| Diagnosen | rules | 0 | 0 | - | - | - | - |" in report
    assert "| verneinung | 1 | 1,00 | 0,00 |" in report
    assert "`case` (some-model): no answer" in report


def test_report_shows_unsupported_share_and_calibration() -> None:
    items = judge(CASE, suggest(NO_FEVER, confidence=0.95)) + judge(
        CASE, suggest(FEVER, confidence=0.3, evidence="invented")
    )

    report = render_report([CASE], {"rules": [CaseResult(case_id="case", judged=items)]})

    assert "| rules | 1 von 2 (50 %) | 1 von 1 | 0 von 1 |" in report
    assert "| rules | unter 0,50 | 1 | 0,30 | 0,00 |" in report
    assert "| rules | ab 0,90 | 1 | 0,95 | 1,00 |" in report
    assert "| rules | 1,00 |" in report


def test_report_says_how_the_data_was_checked_and_links_the_details() -> None:
    report = render_report([CASE], {"rules": [CaseResult(case_id="case")]})

    assert (
        "Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. "
        "Keine medizinische Fachprüfung."
    ) in report
    link = re.search(r"\]\((\S+goldstandard-pruefung\.md)\)", report)
    assert link is not None
    results = Path(__file__).parents[1] / "evals" / "results"
    assert (results / link[1]).resolve().is_file()


def test_report_must_cover_every_case() -> None:
    with pytest.raises(ValueError, match="case"):
        render_report([CASE], {"rules": []})
