import pytest

from countersign_extraction.fact_check import check_all
from countersign_extraction.models import Condition, Draft, MedicationStatement, Observation
from countersign_extraction.rules import RuleExtractor


def extract(text: str) -> list[Draft]:
    return RuleExtractor().extract(text)


def only(text: str) -> Draft:
    drafts = extract(text)
    assert len(drafts) == 1, drafts
    return drafts[0]


@pytest.mark.parametrize(
    ("text", "verification", "clinical"),
    [
        ("Bekanntes Asthma bronchiale.", "confirmed", "active"),
        ("V. a. Asthma bronchiale.", "provisional", "active"),
        ("Verdacht auf Asthma bronchiale.", "provisional", "active"),
        ("Z. n. Pneumonie.", "confirmed", "resolved"),
        ("Kein Anhalt für eine Pneumonie.", "refuted", None),
        ("Eine Pneumonie wurde ausgeschlossen.", "refuted", None),
    ],
)
def test_condition_status(text: str, verification: str, clinical: str | None) -> None:
    entry = only(text).entry

    assert isinstance(entry, Condition)
    assert (entry.verification_status, entry.clinical_status) == (verification, clinical)


def test_negation_ends_with_the_clause() -> None:
    entries = [draft.entry for draft in extract("Kein Fieber, aber Husten. Übelkeit.")]

    assert entries == [
        Observation(name="Fieber", presence="absent"),
        Observation(name="Husten", presence="present"),
        Observation(name="Übelkeit", presence="present"),
    ]


def test_negation_covers_a_list() -> None:
    entries = [draft.entry for draft in extract("Kein Fieber, Husten oder Schwindel.")]

    assert [e.presence for e in entries if isinstance(e, Observation)] == ["absent"] * 3


def test_medication_with_all_fields() -> None:
    entry = only("Wir beginnen mit Amoxicillin 1000 mg 1-0-1 für 7 Tage.").entry

    assert entry == MedicationStatement(
        name="Amoxicillin",
        status="intended",
        dose="1000",
        dose_unit="mg",
        frequency="1-0-1",
        duration="7 Tage",
    )


@pytest.mark.parametrize(
    ("text", "status"),
    [
        ("Ramipril 5 mg 1-0-0.", "active"),
        ("Ramipril wurde abgesetzt.", "stopped"),
        ("Ramipril wird nicht eingenommen.", "not-taken"),
    ],
)
def test_medication_status(text: str, status: str) -> None:
    entry = only(text).entry

    assert isinstance(entry, MedicationStatement)
    assert entry.status == status


def test_each_medication_gets_its_own_dose() -> None:
    entries = [draft.entry for draft in extract("Ramipril 5 mg 1-0-0, Bisoprolol 2,5 mg 1-0-1.")]

    assert [
        (e.name, e.dose, e.frequency) for e in entries if isinstance(e, MedicationStatement)
    ] == [("Ramipril", "5", "1-0-0"), ("Bisoprolol", "2,5", "1-0-1")]


def test_missing_unit_is_not_filled_in() -> None:
    entry = only("Ramipril 5 1-0-0.").entry

    assert isinstance(entry, MedicationStatement)
    assert (entry.dose, entry.dose_unit, entry.frequency) == ("5", None, "1-0-0")


@pytest.mark.parametrize(
    ("text", "name", "value", "unit"),
    [
        ("RR 130/80 mmHg.", "Blutdruck", "130/80", "mmHg"),
        ("Temperatur 38,5 °C.", "Temperatur", "38,5", "°C"),
        ("Der HbA1c liegt bei 7,2 %.", "HbA1c", "7,2", "%"),
        ("Puls 88/min.", "Puls", "88", "/min"),
        ("Lunge frei.", "Lunge", "frei", None),
    ],
)
def test_observations_with_value(text: str, name: str, value: str, unit: str | None) -> None:
    assert only(text).entry == Observation(name=name, presence="present", value=value, unit=unit)


def test_decimal_points_and_abbreviations_do_not_end_a_sentence() -> None:
    entry = only("V. a. akute Pneumonie li. basal.").entry

    assert isinstance(entry, Condition)
    assert entry.verification_status == "provisional"


def test_typo_is_recognised_with_lower_confidence() -> None:
    exact, typo = only("Pneumonie."), only("Pneumonnie.")

    assert typo.entry == exact.entry
    assert typo.evidence == "Pneumonnie"
    assert typo.confidence < exact.confidence


def test_short_words_are_not_guessed() -> None:
    assert extract("Der Huster war laut.") == []


def test_words_inside_other_words_do_not_match() -> None:
    assert extract("Die Asthmaschulung und die Fieberkurve wurden besprochen.") == []


def test_longest_term_wins() -> None:
    entry = only("Diabetes mellitus Typ 2.").entry

    assert isinstance(entry, Condition)
    assert entry.name == "Diabetes mellitus Typ 2"


def test_repeated_entry_is_returned_once() -> None:
    assert len(extract("Husten seit gestern. Der Husten ist trocken.")) == 1


def test_everything_the_rules_return_passes_the_fact_check() -> None:
    text = (
        "V. a. Pneumonie rechts, kein Fieber. RR 130/80 mmHg, Puls 88/min, Lunge frei. "
        "Ramipril 5 mg 1-0-0, Ibuprofen 400 mg bei Bedarf für 5 Tage."
    )

    suggestions = check_all(text, extract(text))

    assert len(suggestions) == 7
    assert {s.fact_check.status for s in suggestions} == {"supported"}


def test_empty_text_has_no_entries() -> None:
    assert extract("") == []
