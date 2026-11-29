"""Checks the gold standard itself: a mistake there would look like a mistake of a model."""

from collections import Counter
from pathlib import Path

import pytest

from countersign_extraction.evaluation import GoldCase, judge, load_gold
from countersign_extraction.fact_check import check_all
from countersign_extraction.models import Condition, Draft, MedicationStatement, Observation
from countersign_extraction.ollama import PROMPT

GOLD = Path(__file__).parents[1] / "evals" / "gold"
REQUIRED_TAGS = {
    "verneinung",
    "verdacht",
    "dosierung",
    "abkuerzung",
    "tippfehler",
    "mehrdeutig",
}


@pytest.fixture(scope="module")
def cases() -> list[GoldCase]:
    return load_gold(GOLD)


def test_there_are_40_different_dictations(cases: list[GoldCase]) -> None:
    assert len(cases) == 40
    assert len({case.id for case in cases}) == 40
    assert len({case.text for case in cases}) == 40


def test_every_kind_of_difficulty_has_several_cases(cases: list[GoldCase]) -> None:
    counts = Counter(tag for case in cases for tag in case.tags)

    assert set(counts) >= REQUIRED_TAGS
    assert all(counts[tag] >= 5 for tag in REQUIRED_TAGS), counts


def test_gold_entries_pass_the_fact_check(cases: list[GoldCase]) -> None:
    problems = [
        (case.id, gold.evidence, suggestion.fact_check.problems)
        for case in cases
        for gold in case.entries
        for suggestion in check_all(
            case.text, [Draft(entry=gold.entry, evidence=gold.evidence, confidence=1)]
        )
        if suggestion.fact_check.status == "unsupported"
    ]

    assert problems == []


def test_gold_entries_are_judged_correct_against_themselves(cases: list[GoldCase]) -> None:
    for case in cases:
        drafts = [Draft(entry=g.entry, evidence=g.evidence, confidence=1) for g in case.entries]

        assert all(j.correct for j in judge(case, check_all(case.text, drafts))), case.id


def test_the_prompt_contains_no_gold_passages(cases: list[GoldCase]) -> None:
    leaked = {g.evidence for case in cases for g in case.entries if g.evidence in PROMPT}

    assert leaked == set()


def test_gold_entries_follow_the_annotation_rules(cases: list[GoldCase]) -> None:
    for case in cases:
        for gold in case.entries:
            entry = gold.entry
            if isinstance(entry, Condition):
                refuted = entry.verification_status == "refuted"
                assert refuted == (entry.clinical_status is None), (case.id, entry)
            if isinstance(entry, MedicationStatement) and entry.dose is None:
                assert entry.dose_unit is None, (case.id, entry)
            if isinstance(entry, Observation) and entry.presence == "absent":
                assert entry.value is None, (case.id, entry)
                assert entry.unit is None, (case.id, entry)
