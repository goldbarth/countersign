import pytest

from countersign_extraction.fact_check import check_all, check_facts
from countersign_extraction.models import (
    Condition,
    Draft,
    Entry,
    MedicationStatement,
    Observation,
)


def draft(entry: Entry, evidence: str) -> Draft:
    return Draft(entry=entry, evidence=evidence, confidence=0.9)


def medication(
    dose: str | None = None,
    unit: str | None = None,
    frequency: str | None = None,
    duration: str | None = None,
) -> MedicationStatement:
    return MedicationStatement(
        name="Ramipril",
        status="active",
        dose=dose,
        dose_unit=unit,
        frequency=frequency,
        duration=duration,
    )


def test_supported_suggestion_has_the_position_of_its_evidence() -> None:
    text = "Größe normal. Ramipril 5 mg 1-0-0 für 7 Tage."
    evidence = "Ramipril 5 mg 1-0-0 für 7 Tage"

    result = check_facts(text, draft(medication("5", "mg", "1-0-0", "7 Tage"), evidence))

    assert result.status == "supported"
    assert result.problems == ()
    assert result.start is not None
    assert text[result.start : result.end] == evidence


@pytest.mark.parametrize(
    "evidence",
    ["", "   ", "Ramipril 10 mg", "ramipril 5 mg", "Ramipril  5 mg"],
    ids=["empty", "blank", "invented", "other case", "other spacing"],
)
def test_evidence_must_be_in_the_dictation_exactly(evidence: str) -> None:
    result = check_facts("Ramipril 5 mg.", draft(medication(), evidence))

    assert result.status == "unsupported"
    assert result.problems == ("evidence_not_found",)
    assert result.start is None
    assert result.end is None


@pytest.mark.parametrize(
    ("entry", "evidence", "problem"),
    [
        (medication("10", "mg"), "Ramipril 5 mg", "dose_not_in_evidence"),
        (medication("5", "mg"), "Ramipril 2,5 mg", "dose_not_in_evidence"),
        (medication("5", "mg"), "Ramipril 50 mg", "dose_not_in_evidence"),
        (medication("2", "mg"), "Ramipril 2,5 mg", "dose_not_in_evidence"),
        (medication("1"), "Ramipril 1-0-1", "dose_not_in_evidence"),
        (medication("1000", "mg"), "Ramipril 1.000 mg", "dose_not_in_evidence"),
        (medication("5", "mg"), "Ramipril 5 µg", "dose_unit_not_in_evidence"),
        (medication("5", "g"), "Ramipril 5 mg", "dose_unit_not_in_evidence"),
        (medication(None, "mg"), "Ramipril 5", "dose_unit_not_in_evidence"),
        (medication(frequency="1-0-1"), "Ramipril 1-0-0", "frequency_not_in_evidence"),
        (medication(frequency="1-0-1"), "Ramipril 1-0-1-0", "frequency_not_in_evidence"),
        (medication(duration="7 Tage"), "Ramipril für 17 Tage", "duration_not_in_evidence"),
        (medication(dose=""), "Ramipril 5 mg", "dose_not_in_evidence"),
    ],
)
def test_medication_values_must_be_in_the_evidence(
    entry: MedicationStatement, evidence: str, problem: str
) -> None:
    result = check_facts(evidence, draft(entry, evidence))

    assert result.status == "unsupported"
    assert result.problems == (problem,)
    assert result.start == 0


def test_dose_and_unit_must_belong_together() -> None:
    evidence = "Ramipril 5 Tabletten zu 10 mg"

    result = check_facts(evidence, draft(medication("5", "mg"), evidence))

    assert result.problems == ("dose_and_unit_not_together",)


@pytest.mark.parametrize(
    ("value", "unit", "evidence"),
    [
        ("38,5", "°C", "Temperatur 38,5°C"),
        ("130/80", "mmHg", "RR 130/80 mmHg"),
        ("7,2", "%", "HbA1c 7,2 %"),
        ("88", "/min", "Puls 88/min"),
        ("unauffällig", None, "EKG unauffällig"),
    ],
)
def test_observation_values_are_found_in_usual_spellings(
    value: str, unit: str | None, evidence: str
) -> None:
    entry = Observation(name="Wert", presence="present", value=value, unit=unit)

    assert check_facts(evidence, draft(entry, evidence)).status == "supported"


def test_part_of_a_blood_pressure_is_not_supported() -> None:
    entry = Observation(name="Blutdruck", presence="present", value="130", unit=None)

    result = check_facts("RR 130/80", draft(entry, "RR 130/80"))

    assert result.problems == ("value_not_in_evidence",)


@pytest.mark.parametrize(
    ("value", "unit", "evidence", "problem"),
    [
        ("90", "mg", "Glukose 90 mg/dl", "unit_not_in_evidence"),
        ("90", "mg", "Glukose 90 mg / dl", "unit_not_in_evidence"),
        ("27", "kg", "BMI 27 kg/m²", "unit_not_in_evidence"),
        ("5", "mmol/l", "Base Excess -5 mmol/l", "value_not_in_evidence"),
        ("5", "mmol/l", "Base Excess \N{MINUS SIGN}5 mmol/l", "value_not_in_evidence"),
        ("5", "mmol/l", "-5 mmol/l", "value_not_in_evidence"),
        ("5", "mg/l", "CRP <5 mg/l", "value_not_in_evidence"),
        ("5", "mg/l", "CRP < 5 mg/l", "value_not_in_evidence"),
    ],
)
def test_parts_of_a_value_or_unit_are_not_supported(
    value: str, unit: str, evidence: str, problem: str
) -> None:
    entry = Observation(name="Wert", presence="present", value=value, unit=unit)

    assert check_facts(evidence, draft(entry, evidence)).problems == (problem,)


@pytest.mark.parametrize(
    ("value", "unit", "evidence"),
    [
        ("90", "mg/dl", "Glukose 90 mg/dl"),
        ("-5", "mmol/l", "Base Excess -5 mmol/l"),
        ("<5", "mg/l", "CRP <5 mg/l"),
        ("< 5", "mg/l", "CRP < 5 mg/l"),
        ("5", "mg", "Ramipril-5 mg"),
        ("5", "mg", "Enalapril/HCT 5 mg/12,5 mg"),
    ],
)
def test_complete_values_with_signs_and_slashes_are_supported(
    value: str, unit: str, evidence: str
) -> None:
    entry = Observation(name="Wert", presence="present", value=value, unit=unit)

    assert check_facts(evidence, draft(entry, evidence)).status == "supported"


def test_a_signed_value_is_not_found_in_a_range() -> None:
    entry = Observation(name="Wert", presence="present", value="-10", unit="mg")

    result = check_facts("Wert 5-10 mg", draft(entry, "Wert 5-10 mg"))

    assert result.problems == ("value_not_in_evidence",)


def test_values_elsewhere_in_the_dictation_do_not_count() -> None:
    result = check_facts("Ramipril. Bisoprolol 5 mg.", draft(medication("5", "mg"), "Ramipril"))

    assert result.problems == ("dose_not_in_evidence", "dose_unit_not_in_evidence")


def test_unsupported_suggestions_are_kept_in_order() -> None:
    condition = Condition(name="Asthma", verification_status="confirmed", clinical_status="active")
    drafts = [draft(condition, "COPD"), draft(condition, "Asthma")]

    suggestions = check_all("Bekanntes Asthma.", drafts)

    assert [s.evidence for s in suggestions] == ["COPD", "Asthma"]
    assert [s.fact_check.status for s in suggestions] == ["unsupported", "supported"]
