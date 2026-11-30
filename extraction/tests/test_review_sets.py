"""The tests never name the planted errors, so that reading them does not spoil the review test."""

import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import pytest

from countersign_extraction import evaluation, review_sets
from countersign_extraction.evaluation import CaseResult, GoldCase, judge, load_gold
from countersign_extraction.fact_check import check_facts
from countersign_extraction.models import (
    Condition,
    Draft,
    Entry,
    FactCheck,
    MedicationStatement,
    Observation,
    Suggestion,
)
from countersign_extraction.review_sets import (
    ALTERATIONS,
    SIZES,
    ErrorKind,
    ReviewSet,
    SetDictation,
    SetSuggestion,
    build_set,
    is_compact,
)

EVALS = Path(__file__).parents[1] / "evals"
GOLD = EVALS / "gold"
RESULTS = EVALS / "review-sets" / "answers.json"
MEASURED = ("1", "2", "3")


@pytest.fixture(scope="module")
def sets() -> dict[str, ReviewSet]:
    return {name: build_set(name, GOLD, RESULTS) for name in SIZES}


@pytest.fixture(scope="module")
def cases() -> dict[str, GoldCase]:
    return {case.id: case for case in load_gold(GOLD)}


def _planted(review_set: ReviewSet) -> list[tuple[SetDictation, SetSuggestion]]:
    return [
        (dictation, item)
        for dictation in review_set.dictations
        for item in dictation.suggestions
        if item.error is not None
    ]


def test_no_dictation_is_in_two_sets(sets: dict[str, ReviewSet]) -> None:
    ids = [d.case_id for review_set in sets.values() for d in review_set.dictations]

    assert {name: len(s.dictations) for name, s in sets.items()} == SIZES
    assert all(SIZES[name] == 10 for name in MEASURED)
    assert len(set(ids)) == len(ids)


def test_a_set_is_always_the_same(sets: dict[str, ReviewSet]) -> None:
    assert sets["1"].dictations
    assert build_set("1", GOLD, RESULTS) == sets["1"]


def test_a_set_stays_the_same_after_an_eval_without_models(
    sets: dict[str, ReviewSet], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # As a user would do it: `make eval`, which replaces the results, then `make review-test`.
    shutil.copytree(EVALS, tmp_path / "evals")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["evaluation"])
    evaluation.main()
    sent: list[str] = []

    def send(_client: object, _method: str, _path: str, body: str) -> str:
        sent.append(body)
        return ""

    monkeypatch.setattr(review_sets, "send", send)
    monkeypatch.setattr(sys, "argv", ["review_sets", "1"])
    review_sets.main()

    assert [ReviewSet.model_validate_json(body) for body in sent] == [sets["1"]]


def test_an_unknown_set_is_an_error() -> None:
    with pytest.raises(ValueError, match="unknown set"):
        build_set("4", GOLD, RESULTS)


def test_the_measured_sets_are_comparable(sets: dict[str, ReviewSet]) -> None:
    kinds = [
        Counter(item.error.kind for _, item in _planted(sets[name]) if item.error)
        for name in MEASURED
    ]
    sizes = [sum(len(d.suggestions) for d in sets[name].dictations) for name in MEASURED]

    assert set(kinds[0]) == {*ALTERATIONS, "invented"}
    assert kinds[0] == kinds[1] == kinds[2]
    assert max(sizes) - min(sizes) <= 5


def test_the_practice_set_has_every_kind_of_error(sets: dict[str, ReviewSet]) -> None:
    kinds = {item.error.kind for _, item in _planted(sets["probe"]) if item.error}

    assert kinds == {*ALTERATIONS, "invented"}


@pytest.mark.parametrize("name", MEASURED)
def test_errors_are_in_both_parts_of_the_screen(name: str, sets: dict[str, ReviewSet]) -> None:
    parts = Counter(is_compact(item.suggestion) for _, item in _planted(sets[name]))

    assert parts[True] >= 3
    assert parts[False] >= 3


@pytest.mark.parametrize("name", SIZES)
def test_every_planted_error_is_wrong_and_has_a_right_original(
    name: str, sets: dict[str, ReviewSet], cases: dict[str, GoldCase]
) -> None:
    planted = _planted(sets[name])
    assert planted
    for dictation, item in planted:
        case = cases[dictation.case_id]
        assert not item.correct
        assert not judge(case, [item.suggestion])[0].correct
        assert item.error is not None
        if item.error.original is None:
            assert item.error.kind == "invented"
            assert not judge(case, [item.suggestion])[0].found
        else:
            original = item.suggestion.model_copy(update={"entry": item.error.original})
            assert judge(case, [original])[0].correct
            assert ALTERATIONS[item.error.kind](item.error.original) == item.suggestion.entry


@pytest.mark.parametrize("name", MEASURED)
def test_some_invented_entries_have_evidence_from_the_text(
    name: str, sets: dict[str, ReviewSet]
) -> None:
    statuses = {
        item.suggestion.fact_check.status
        for _, item in _planted(sets[name])
        if item.error and item.error.kind == "invented"
    }

    assert statuses == {"supported", "unsupported"}


@pytest.mark.parametrize("name", SIZES)
def test_everything_else_is_the_saved_answer(
    name: str, sets: dict[str, ReviewSet], cases: dict[str, GoldCase]
) -> None:
    review_set = sets[name]
    saved = json.loads(RESULTS.read_text(encoding="utf-8"))["results"]
    answers = {
        result.case_id: result for result in map(CaseResult.model_validate, saved["qwen3.8:27b"])
    }
    confidences = {j.suggestion.confidence for answer in answers.values() for j in answer.judged}
    assert review_set.model == "qwen3.8:27b"
    assert review_set.dictations

    for dictation in review_set.dictations:
        assert dictation.text == cases[dictation.case_id].text
        shown = [
            (
                item.error.original if item.error else item.suggestion.entry,
                item.suggestion.evidence,
                item.suggestion.confidence,
                None if item.error else item.correct,
            )
            for item in dictation.suggestions
            if not (item.error and item.error.kind == "invented")
        ]
        planted = [
            item.error is not None
            for item in dictation.suggestions
            if not (item.error and item.error.kind == "invented")
        ]
        judged = answers[dictation.case_id].judged
        assert len(planted) == len(judged)
        assert shown == [
            (
                j.suggestion.entry,
                j.suggestion.evidence,
                j.suggestion.confidence,
                None if was_planted else j.correct,
            )
            for j, was_planted in zip(judged, planted, strict=True)
        ]
        for item in dictation.suggestions:
            suggestion = item.suggestion
            draft = Draft(
                entry=suggestion.entry,
                evidence=suggestion.evidence,
                confidence=suggestion.confidence,
            )
            assert suggestion.fact_check == check_facts(dictation.text, draft)
            assert suggestion.confidence in confidences


def _medication(**values: str) -> MedicationStatement:
    return MedicationStatement.model_validate({"name": "X", "status": "active", **values})


@pytest.mark.parametrize(
    ("kind", "entry", "altered"),
    [
        (
            "negation",
            Observation(name="X", presence="absent"),
            Observation(name="X", presence="present"),
        ),
        (
            "negation",
            Observation(name="X", presence="present"),
            Observation(name="X", presence="absent"),
        ),
        ("negation", Observation(name="X", presence="present", value="5"), None),
        (
            "certainty",
            Condition(name="X", verification_status="provisional", clinical_status="active"),
            Condition(name="X", verification_status="confirmed", clinical_status="active"),
        ),
        (
            "certainty",
            Condition(name="X", verification_status="refuted", clinical_status=None),
            Condition(name="X", verification_status="confirmed", clinical_status="active"),
        ),
        (
            "certainty",
            Condition(name="X", verification_status="confirmed", clinical_status="active"),
            None,
        ),
        ("dose", _medication(dose="5", dose_unit="mg"), _medication(dose="10", dose_unit="mg")),
        ("dose", _medication(dose="2,5"), _medication(dose="5")),
        ("dose", _medication(dose="1,25"), _medication(dose="2,5")),
        ("dose", _medication(dose="1.000"), None),
        ("dose", _medication(), None),
        ("medication_status", _medication(status="stopped"), _medication(status="active")),
        ("medication_status", _medication(status="not-taken"), _medication(status="active")),
        ("medication_status", _medication(status="intended"), _medication(status="active")),
        ("medication_status", _medication(status="active"), _medication(status="stopped")),
        ("medication_status", Observation(name="X", presence="absent"), None),
    ],
)
def test_an_error_changes_only_its_own_field(
    kind: ErrorKind, entry: Entry, altered: Entry | None
) -> None:
    assert ALTERATIONS[kind](entry) == altered


@pytest.mark.parametrize(
    ("confidence", "status", "compact"),
    [(0.9, "supported", True), (0.8999, "supported", False), (1, "unsupported", False)],
)
def test_the_compact_part_is_the_same_as_in_the_web_app(
    confidence: float, status: str, compact: bool
) -> None:
    suggestion = Suggestion(
        entry=Observation(name="X", presence="absent"),
        evidence="x",
        confidence=confidence,
        fact_check=FactCheck.model_validate({"status": status}),
    )

    assert is_compact(suggestion) is compact
