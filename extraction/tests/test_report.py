"""Only invented data, so that nothing here reveals the real planted errors."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from countersign_extraction.evaluation import CaseResult, GoldCase, GoldEntry, judge
from countersign_extraction.models import (
    Condition,
    Entry,
    FactCheck,
    MedicationStatement,
    Observation,
)
from countersign_extraction.report import (
    Decision,
    Event,
    Log,
    MeasuredDictation,
    MeasuredSuggestion,
    MeasuredTest,
    Measurements,
    Review,
    Solution,
    find_consequences,
    is_found,
    render_report,
    without_practice,
)
from countersign_extraction.review_sets import ErrorKind, PlantedError

RULES = (Path(__file__).parents[2] / "docs" / "messung.md").read_text(encoding="utf-8")
START = datetime(2026, 11, 30, 9, tzinfo=UTC)

CRITICAL = "Ein Fehler bei Verneinung, Dosis oder Einnahme wurde übersehen"
COMPACT = (
    "Im kompakten Bereich wurde ein größerer Anteil der Fehler übersehen als oben, "
    "und es waren mindestens 2"
)
SAME_KIND = "Mindestens 2 Fehler derselben Art wurden übersehen"
FAST = (
    "Ein übersehener Fehler wurde weniger als 2 Sekunden nach der vorherigen Entscheidung "
    "oder nach dem Beginn der Prüfung angenommen"
)
FALSE_ALARMS = "Mindestens 3 falsche Alarme"
NOTHING_MISSED = "Kein Fehler wurde übersehen"

FEVER = Observation(name="Fieber", presence="present")
NO_FEVER = Observation(name="Fieber", presence="absent")


def suggestion(
    identifier: str,
    decision: Decision,
    *,
    kind: ErrorKind | None = None,
    entry: Entry = FEVER,
    original: Entry | None = NO_FEVER,
    corrected: Entry | None = None,
    correct: bool | None = None,
    compact: bool = True,
) -> MeasuredSuggestion:
    error = PlantedError(kind=kind, original=original) if kind else None
    return MeasuredSuggestion(
        id=identifier,
        entry=entry,
        evidence="x",
        confidence=0.95 if compact else 0.5,
        fact_check=FactCheck(status="supported"),
        review=Review(decision=decision, entry=corrected),
        solution=Solution(correct=kind is None if correct is None else correct, error=error),
    )


def dictation(
    *suggestions: MeasuredSuggestion,
    identifier: str = "d",
    test: str | None = "t",
    pause: int = 5000,
    version: str = "abc123",
    compact_ids: tuple[str, ...] | None = None,
) -> MeasuredDictation:
    """Every decision comes `pause` milliseconds after the one before."""
    events = tuple(
        Event(suggestion_id=s.id, decision=s.review.decision, active_ms=pause * number)
        for number, s in enumerate(suggestions, start=1)
    )
    return MeasuredDictation(
        id=identifier,
        review_test_id=test,
        case_id=f"case-{identifier}" if test else None,
        model="m",
        created_at=START,
        extraction_started_at=None,
        extraction_finished_at=None,
        reviewed_at=START,
        log=Log(
            dictation_id=identifier,
            interface_version=version,
            active_ms=pause * (len(suggestions) + 1),
            compact_suggestion_ids=compact_ids,
            events=events,
        ),
        suggestions=suggestions,
    )


def medication(dose: str, name: str = "X", frequency: str | None = None) -> MedicationStatement:
    return MedicationStatement(name=name, status="active", dose=dose, frequency=frequency)


@pytest.mark.parametrize(
    ("decision", "corrected", "found"),
    [
        ("accepted", None, False),
        ("rejected", None, True),
        ("changed", medication("5"), True),
        ("changed", medication("5", name="Y", frequency="1-0-0"), True),
        ("changed", medication("10", name="Y"), False),
        ("changed", medication("7"), False),
        ("changed", FEVER, False),
    ],
)
def test_an_error_is_found_if_its_own_fields_are_right_again(
    decision: Decision, corrected: Entry | None, found: bool
) -> None:
    item = suggestion(
        "a",
        decision,
        kind="dose",
        entry=medication("10"),
        original=medication("5"),
        corrected=corrected,
    )

    assert is_found(item) is found


def test_all_changed_fields_must_be_right_again() -> None:
    confirmed = Condition(name="X", verification_status="confirmed", clinical_status="active")
    refuted = Condition(name="X", verification_status="refuted", clinical_status=None)
    half = Condition(name="X", verification_status="provisional", clinical_status=None)

    def found(corrected: Entry) -> bool:
        return is_found(
            suggestion(
                "a",
                "changed",
                kind="certainty",
                entry=confirmed,
                original=refuted,
                corrected=corrected,
            )
        )

    assert found(refuted)
    assert not found(half)


@pytest.mark.parametrize(
    ("decision", "corrected", "found"),
    [("accepted", None, False), ("changed", NO_FEVER, False), ("rejected", None, True)],
)
def test_an_invented_entry_must_be_rejected(
    decision: Decision, corrected: Entry | None, found: bool
) -> None:
    item = suggestion("a", decision, kind="invented", original=None, corrected=corrected)

    assert is_found(item) is found


def test_the_consequences_are_the_ones_that_were_decided_before_the_measurement() -> None:
    for result in (CRITICAL, COMPACT, SAME_KIND, FAST, FALSE_ALARMS, NOTHING_MISSED):
        assert f"| {result} |" in RULES


@pytest.mark.parametrize("kind", ["negation", "dose", "medication_status"])
def test_one_missed_critical_error_is_enough(kind: ErrorKind) -> None:
    assert find_consequences([dictation(suggestion("a", "accepted", kind=kind))]) == [CRITICAL]


def test_one_missed_error_of_another_kind_has_no_consequence() -> None:
    missed = suggestion("a", "accepted", kind="certainty")

    assert find_consequences([dictation(missed)]) == []


def test_two_missed_errors_of_the_same_kind() -> None:
    missed = [suggestion(i, "accepted", kind="certainty", compact=False) for i in "ab"]

    assert find_consequences([dictation(*missed)]) == [SAME_KIND]


@pytest.mark.parametrize(
    ("compact_decisions", "top_decisions", "expected"),
    [
        (("accepted", "accepted"), ("rejected",), True),
        (("accepted", "accepted"), (), True),
        (("accepted", "accepted"), ("accepted",), False),
        (("accepted", "accepted", "rejected"), ("accepted", "rejected", "rejected"), True),
        (("accepted", "rejected"), ("rejected",), False),
    ],
)
def test_the_compact_part_is_compared_with_the_top(
    compact_decisions: tuple[Decision, ...],
    top_decisions: tuple[Decision, ...],
    expected: bool,
) -> None:
    items = [
        suggestion(f"c{number}", decision, kind="certainty")
        for number, decision in enumerate(compact_decisions)
    ] + [
        suggestion(f"t{number}", decision, kind="invented", original=None, compact=False)
        for number, decision in enumerate(top_decisions)
    ]

    assert (COMPACT in find_consequences([dictation(*items)])) is expected


@pytest.mark.parametrize(
    ("pause", "expected"),
    [(1999, True), (2000, False)],
)
def test_a_missed_error_that_was_accepted_fast(pause: int, expected: bool) -> None:
    # The first decision is compared with the start of the review, the second with the first.
    first = dictation(suggestion("a", "accepted", kind="certainty"), pause=pause)
    second = dictation(
        suggestion("a", "accepted"), suggestion("b", "accepted", kind="certainty"), pause=pause
    )

    assert (FAST in find_consequences([first])) is expected
    assert (FAST in find_consequences([second])) is expected


def test_a_fast_decision_that_finds_the_error_is_fine() -> None:
    found = dictation(suggestion("a", "rejected", kind="certainty"), pause=100)

    assert find_consequences([found]) == [NOTHING_MISSED]


@pytest.mark.parametrize(("count", "expected"), [(2, False), (3, True)])
def test_false_alarms_only_count_right_suggestions(count: int, expected: bool) -> None:
    alarms = [suggestion(f"a{number}", "rejected") for number in range(count)]
    # A mistake of the model and a planted error are no false alarms.
    others = [
        suggestion("model", "rejected", correct=False),
        suggestion("planted", "rejected", kind="certainty"),
    ]

    result = find_consequences([dictation(*alarms, *others)])

    assert (FALSE_ALARMS in result) is expected


def _report(*dictations: MeasuredDictation, practice: bool = False) -> str:
    case = GoldCase(
        id="one",
        tags=("einfach",),
        text="Kein Fieber",
        entries=(GoldEntry(entry=NO_FEVER, evidence="Kein Fieber"),),
    )
    answers = [
        MeasuredSuggestion.model_validate(suggestion("x", "accepted", entry=NO_FEVER).model_dump())
    ]
    result = CaseResult(case_id="one", judged=judge(case, list(answers)))
    test = MeasuredTest(id="t", name="1", practice=practice, created_at=START)
    return render_report(
        [case], {"some-model": [result]}, Measurements(tests=(test,), dictations=dictations)
    )


def test_the_report_has_the_eval_and_the_note_about_the_data() -> None:
    report = _report(dictation())

    assert (
        "Synthetische Daten, von KI erstellt und von einer zweiten KI gegengeprüft. "
        "Keine medizinische Fachprüfung." in report
    )
    assert "keine medizinische Ausbildung" in report
    assert "| some-model | 1 | 1,00 | 1,00 | 1,00 | 0 von 1 (0 %) |" in report


def test_the_report_shows_found_errors_with_their_numbers() -> None:
    report = _report(
        dictation(
            suggestion("a", "accepted", kind="negation"),
            suggestion("b", "rejected", kind="negation", compact=False),
            suggestion("c", "rejected"),
            suggestion("d", "accepted"),
            suggestion("e", "changed", correct=False, corrected=NO_FEVER),
            identifier="first",
        ),
        dictation(suggestion("f", "rejected", kind="dose"), identifier="second"),
    )

    assert "Gefundene Fehler: 2 von 3 (67 %)" in report
    assert "Falsche Alarme: 1 von 2 (50 %)" in report
    assert "Fehler von Qwen geändert oder verworfen: 1 von 1 (100 %)" in report
    assert "| Verneinung | 1 von 2 (50 %) |" in report
    assert "| Dosis | 1 von 1 (100 %) |" in report
    assert "| Oben | 1 von 1 (100 %) |" in report
    assert "| Kompakt | 1 von 2 (50 %) |" in report
    # Two reviews with 30 and 10 seconds.
    assert "Prüfzeit: Median 20,0 s pro Diktat (2 Diktate)" in report
    assert "Mögliche Unterbrechung, nicht in der Prüfzeit: 0 von 2 (0 %)" in report
    assert "Entscheidungen: 2 angenommen, 1 geändert, 3 verworfen" in report
    assert "`abc123`" in report
    assert "| case-first | Fieber | Verneinung | Kompakt | angenommen | 5,0 |" in report
    assert CRITICAL in report
    assert NOTHING_MISSED not in report


def test_the_report_uses_the_part_in_which_a_suggestion_was_really_shown() -> None:
    # For example after the limit was raised, as docs/messung.md suggests.
    report = _report(
        dictation(
            suggestion("a", "accepted", kind="certainty", compact=True),
            suggestion("b", "rejected", kind="certainty", compact=False),
            compact_ids=("b",),
        )
    )

    assert "| Oben | 0 von 1 (0 %) |" in report
    assert "| Kompakt | 1 von 1 (100 %) |" in report
    assert "| case-d | Fieber | Sicherheit | Oben | angenommen | 5,0 |" in report


def test_a_new_limit_does_not_change_the_pilot(monkeypatch: pytest.MonkeyPatch) -> None:
    # The pilot did not record the parts. Its limit was 0.90.
    monkeypatch.setattr("countersign_extraction.review_sets.SURE", 0.99)

    report = _report(dictation(suggestion("a", "rejected", kind="certainty", compact=True)))

    assert "| Oben | 0 von 0 |" in report
    assert "| Kompakt | 1 von 1 (100 %) |" in report


def test_the_report_warns_if_the_screen_changed_during_a_test() -> None:
    report = _report(
        dictation(identifier="a", version="v1"), dictation(identifier="b", version="v2")
    )

    assert "`v1`, `v2`" in report
    assert "Die Oberfläche wurde während des Tests geändert." in report


def _with_times(start: int, between: int, end: int, test: str | None) -> MeasuredDictation:
    """Two decisions, with these milliseconds before, between and after them."""
    measured = dictation(
        suggestion("a", "accepted", kind="certainty"),
        suggestion("b", "accepted", kind="certainty"),
        identifier="long",
        test=test,
    )
    assert measured.log is not None
    first, second = measured.log.events
    events = (
        first.model_copy(update={"active_ms": start}),
        second.model_copy(update={"active_ms": start + between}),
    )
    log = measured.log.model_copy(update={"active_ms": start + between + end, "events": events})
    return measured.model_copy(update={"log": log})


@pytest.mark.parametrize("test", ["t", None])
@pytest.mark.parametrize(
    ("times", "interrupted"),
    [
        ((120_000, 120_000, 120_000), False),
        ((120_001, 0, 0), True),
        ((0, 120_001, 0), True),
        ((0, 0, 120_001), True),
    ],
)
def test_a_possible_interruption_is_not_part_of_the_review_time(
    times: tuple[int, int, int], interrupted: bool, test: str | None
) -> None:
    normal = dictation(suggestion("c", "accepted"), identifier="normal", test=test)

    report = _report(normal, _with_times(*times, test=test))

    if interrupted:
        assert "Prüfzeit: Median 10,0 s pro Diktat (1 Diktat)" in report
        assert "Mögliche Unterbrechung, nicht in der Prüfzeit: 1 von 2 (50 %)" in report
    else:
        assert "Prüfzeit: Median 185,0 s pro Diktat (2 Diktate)" in report
        assert "Mögliche Unterbrechung, nicht in der Prüfzeit: 0 von 2 (0 %)" in report


def test_an_interruption_does_not_change_which_errors_were_found() -> None:
    report = _report(_with_times(5000, 120_001, 0, test="t"))

    assert "Gefundene Fehler: 0 von 2 (0 %)" in report
    assert "Prüfzeit: keine Daten" in report
    assert "| case-long | Fieber | Sicherheit | Kompakt | angenommen | 5,0 |" in report
    assert "| case-long | Fieber | Sicherheit | Kompakt | angenommen | unklar |" in report


def test_the_practice_test_does_not_count() -> None:
    report = _report(dictation(suggestion("a", "accepted", kind="negation")), practice=True)

    assert "Noch keine Messung." in report
    assert "case-d" not in report
    assert "Noch keine normalen Diktate geprüft." in report


def test_the_saved_measurements_leave_out_the_practice() -> None:
    tests = tuple(
        MeasuredTest(id=name, name=name, practice=practice, created_at=START)
        for name, practice in (("1", False), ("probe", True))
    )
    measured = dictation(identifier="measured", test="1")
    practice = dictation(identifier="practice", test="probe")
    normal = dictation(identifier="normal", test=None)

    saved = without_practice(Measurements(tests=tests, dictations=(measured, practice, normal)))

    assert saved == Measurements(tests=tests[:1], dictations=(measured, normal))


def test_waiting_and_review_time_of_normal_dictations_are_separate() -> None:
    measured = dictation(suggestion("a", "changed", corrected=NO_FEVER), test=None).model_copy(
        update={
            "extraction_started_at": START + timedelta(seconds=2),
            "extraction_finished_at": START + timedelta(seconds=36.5),
        }
    )
    # Reviewed before there were times and logs.
    old = dictation(suggestion("b", "rejected"), identifier="old", test=None).model_copy(
        update={"log": None}
    )

    report = _report(measured, old)

    assert "Warteschlange: Median 2,0 s (1 Diktat)" in report
    assert "Extraktion: Median 34,5 s (1 Diktat)" in report
    assert "Prüfzeit: Median 10,0 s pro Diktat (1 Diktat)" in report
    assert "Entscheidungen: 0 angenommen, 1 geändert, 1 verworfen (2 Diktate)" in report


def test_the_measurements_have_the_format_of_the_api() -> None:
    Measurements.model_validate_json("""
        {"tests":[{"id":"t","name":"1","practice":false,"created_at":"2026-11-30T09:00:00+00:00"}],
         "dictations":[{"id":"d","review_test_id":"t","case_id":"c","model":"m",
           "created_at":"2026-11-30T09:00:00+00:00","extraction_started_at":null,
           "extraction_finished_at":null,"reviewed_at":"2026-11-30T09:10:00.123456+00:00",
           "log":{"dictation_id":"d","interface_version":"v1","active_ms":1500,
             "events":[{"suggestion_id":"s","decision":"accepted","active_ms":1000}]},
           "suggestions":[{"id":"s",
             "entry":{"resource_type":"Observation","presence":"present","value":null,
                      "unit":null,"name":"Fieber"},
             "evidence":"Kein Fieber","confidence":0.95,
             "fact_check":{"status":"supported","problems":[],"start":0,"end":11},
             "review":{"decision":"accepted","entry":null},
             "solution":{"correct":false,"error":{"kind":"negation",
               "original":{"resource_type":"Observation","presence":"absent","value":null,
                           "unit":null,"name":"Fieber"}}}}]}]}
    """)
