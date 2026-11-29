"""Deterministic check: is the evidence in the dictation, and are the values in the evidence?

It proves where a suggestion comes from, not that it is right. "Kein Fieber" also supports
the wrong suggestion "Fieber: present".
"""

import re

from countersign_extraction.models import (
    Draft,
    Entry,
    FactCheck,
    MedicationStatement,
    Observation,
    Suggestion,
)

# A number is incomplete without its sign or comparison, as in "-5" or "< 5". A hyphen after a
# letter is not a sign, as in "Ramipril-5 mg".
_NO_SIGN_BEFORE = (
    r"(?<![\W\d_][-\u2212\u2013])(?<!^[-\u2212\u2013])"
    r"(?<![<>\u2264\u2265\u00b1])(?<![<>\u2264\u2265\u00b1]\s)"
)


def _pattern(value: str) -> str:
    """Match the value only as a whole.

    Not "5" in "50", "2,5", "1-0-5", "5/80", "-5" or "<5", and not "mg" in "mg/dl".
    """
    before = after = ""
    if value[:1].isdigit():
        before = r"(?<!\d)(?<!\d[.,/\u2013-])" + _NO_SIGN_BEFORE
    elif value[:1].isalpha():
        # Digits may come directly before a unit, as in "5mg".
        before = r"(?<![^\W\d_])"
    elif value[:1] in "-\u2212\u2013":
        # In "5-10", the hyphen is not a sign.
        before = r"(?<!\w)"
    if value[-1:].isdigit():
        after = r"(?!\d|[.,/\u2013-]\d)"
    elif value[-1:].isalpha():
        # "mg/dl" is another unit, "5 mg/12,5 mg" are two doses.
        after = r"(?!\w|\s?/\s?[^\W\d_])"
    return before + re.escape(value) + after


def _contains(evidence: str, value: str) -> bool:
    return bool(value.strip()) and re.search(_pattern(value), evidence) is not None


def _check_quantity(
    evidence: str, value: str | None, unit: str | None, names: tuple[str, str]
) -> list[str]:
    problems = [
        f"{name}_not_in_evidence"
        for name, part in zip(names, (value, unit), strict=True)
        if part is not None and not _contains(evidence, part)
    ]
    if problems or value is None or unit is None:
        return problems
    if re.search(_pattern(value) + r"\s*" + _pattern(unit), evidence) is None:
        return [f"{names[0]}_and_unit_not_together"]
    return []


def _check_values(entry: Entry, evidence: str) -> list[str]:
    if isinstance(entry, MedicationStatement):
        problems = _check_quantity(evidence, entry.dose, entry.dose_unit, ("dose", "dose_unit"))
        for name, part in (("frequency", entry.frequency), ("duration", entry.duration)):
            if part is not None and not _contains(evidence, part):
                problems.append(f"{name}_not_in_evidence")
        return problems
    if isinstance(entry, Observation):
        return _check_quantity(evidence, entry.value, entry.unit, ("value", "unit"))
    return []


def check_facts(text: str, draft: Draft) -> FactCheck:
    start = text.find(draft.evidence) if draft.evidence.strip() else -1
    if start == -1:
        return FactCheck(status="unsupported", problems=("evidence_not_found",))
    problems = tuple(_check_values(draft.entry, draft.evidence))
    return FactCheck(
        status="unsupported" if problems else "supported",
        problems=problems,
        start=start,
        end=start + len(draft.evidence),
    )


def check_all(text: str, drafts: list[Draft]) -> list[Suggestion]:
    """Check every draft. Unsupported ones are marked, never dropped."""
    return [
        Suggestion(
            entry=draft.entry,
            evidence=draft.evidence,
            confidence=draft.confidence,
            fact_check=check_facts(text, draft),
        )
        for draft in drafts
    ]
