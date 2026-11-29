"""Rule-based baseline: word lists, status words before or after a term, and patterns."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Literal

from countersign_extraction import lexicon
from countersign_extraction.models import (
    Condition,
    Draft,
    Entry,
    MedicationStatement,
    Observation,
)

Kind = Literal["condition", "medication", "symptom", "measurement", "examination"]

TERMS: dict[Kind, dict[str, tuple[str, ...]]] = {
    "condition": lexicon.CONDITIONS,
    "medication": lexicon.MEDICATIONS,
    "symptom": lexicon.SYMPTOMS,
    "measurement": lexicon.MEASUREMENTS,
    "examination": lexicon.EXAMINATIONS,
}

# Estimates, not measurements. The report shows how well they fit.
EXACT, ABBREVIATION, TYPO = 0.9, 0.7, 0.5
# Short words differ too little from each other to guess.
TYPO_MIN_LENGTH = 8
TYPO_MIN_SIMILARITY = 0.88

ABBREVIATION_DOTS = re.compile(
    r"\b(?:[VvZz]\.\s?[an]\.|z\.\s?B\.|u\.\s?a\.|o\.\s?g\.|(?:li|re|bds|Pat|tgl|ca|Dr|Tbl|bzw)\.)"
)
SENTENCE_END = re.compile(r"[.!?;](?=\s|$)|\n")
CLAUSE_END = re.compile(r",?\s+(?:aber|jedoch|sondern|allerdings)\s")

NEGATION = r"\b(?i:kein(?:e|en|er|em|es)?|ohne|verneint|Ausschluss)\b"
SUSPICION = r"\b(?i:V\.\s?a\.|Verdacht auf|DD\b|möglicherweise|am ehesten|fraglich\w*)"
HISTORY = r"\b(?i:Z\.\s?n\.|Zustand nach)"
BEFORE = re.compile(f"(?P<refuted>{NEGATION})|(?P<provisional>{SUSPICION})|(?P<past>{HISTORY})")
EXCLUDED_AFTER = re.compile(r"[^,]*?\b(?:ausgeschlossen|verneint)\b")

START = re.compile(
    r"\b(?i:beginnen|Beginn|verordne\w*|verschreibe\w*|empfehle\w*|empfohlen|ansetzen|starten)\b"
)
STOPPED_AFTER = re.compile(r"[^,]*?\b(?:abgesetzt|absetzen|pausiert|pausieren|gestoppt)\b")
NOT_TAKEN_AFTER = re.compile(r"[^,]*?\bnicht (?:mehr )?(?:ein)?genommen\b")

NUMBER = r"\d+(?:[.,]\d+)*(?!\d|[.,/-]\d)"
DOSE_UNIT = (
    r"(?:mg|µg|g|ml|IE|Hübe|Hub|Tropfen|Tabletten|Tablette|Tbl\.|Milligramm|Mikrogramm)(?!\w)"
)
DOSE = re.compile(
    rf"\s*(?:[a-zäöü]+\s+){{0,3}}(?P<dose>{NUMBER})"
    rf"(?!\s*(?:x|mal|Tag|Woche|Monat|Jahr))(?:\s*(?P<unit>{DOSE_UNIT}))?"
)
NEW_DOSE = re.compile(rf"\bauf\s+(?P<dose>{NUMBER})(?:\s*(?P<unit>{DOSE_UNIT}))?")
FREQUENCY = re.compile(
    r"\b(?:\d(?:-\d){2,3}(?![\d-])"
    r"|(?:(?:ein|zwei|drei|vier)mal|\d\s?(?:x|mal))\s+(?:täglich|tgl\.|am Tag|pro Tag)"
    r"|bei Bedarf|zur Nacht|morgens und abends|morgens|abends|täglich)"
)
DURATION = re.compile(r"\bfür\s+(?P<duration>(?:\d+|eine|zwei|drei)\s+(?:Tag|Woche|Monat)\w*)")

VALUE = re.compile(
    r"[^\d.,;]{0,20}?(?P<value>\d+(?:[.,/]\d+)*)"
    r"(?:\s*(?P<unit>°C|Grad|mmHg|%|/min|mg/dl|mg/l|g/dl|mmol/l|mU/l|/µl|kg/m²|kg|cm)(?!\w))?"
)
RESULT = re.compile(
    r"(?:\s+\w+){0,2}?\s+(?P<value>frei|unauffällig|weich|rein|gerötet|positiv|negativ|reizlos)\b"
)


@dataclass(frozen=True)
class Term:
    kind: Kind
    name: str
    start: int
    end: int
    confidence: float


def _build_index() -> dict[str, tuple[Kind, str]]:
    return {
        spelling: (kind, name)
        for kind, terms in TERMS.items()
        for name, others in terms.items()
        for spelling in (name, *others)
    }


def _is_abbreviation(spelling: str) -> bool:
    return len(spelling) <= 5 and any(char.isupper() for char in spelling[1:])


SPELLINGS = _build_index()
IGNORING_CASE = {spelling.casefold(): found for spelling, found in SPELLINGS.items()}
TYPO_CANDIDATES = [
    spelling for spelling in SPELLINGS if len(spelling) >= TYPO_MIN_LENGTH and spelling.isalpha()
]
# Longest first, so that "Diabetes mellitus Typ 2" wins over "Diabetes".
KNOWN = re.compile(
    r"(?<!\w)(?:"
    + "|".join(
        re.escape(spelling) if _is_abbreviation(spelling) else f"(?i:{re.escape(spelling)})"
        for spelling in sorted(SPELLINGS, key=len, reverse=True)
    )
    + r")(?!\w)"
)


def _correct_typo(word: str) -> str | None:
    def similarity(candidate: str) -> float:
        return SequenceMatcher(None, word.casefold(), candidate.casefold()).ratio()

    best = max(TYPO_CANDIDATES, key=similarity)
    return best if similarity(best) >= TYPO_MIN_SIMILARITY else None


def _find_terms(text: str) -> list[Term]:
    terms = []
    for match in KNOWN.finditer(text):
        kind, name = IGNORING_CASE[match[0].casefold()]
        confidence = ABBREVIATION if _is_abbreviation(match[0]) else EXACT
        terms.append(Term(kind, name, match.start(), match.end(), confidence))
    known = list(terms)
    for word in re.finditer(rf"\b[^\W\d_]{{{TYPO_MIN_LENGTH},}}\b", text):
        if any(term.start < word.end() and word.start() < term.end for term in known):
            continue
        spelling = _correct_typo(word[0])
        if spelling is not None:
            kind, name = SPELLINGS[spelling]
            terms.append(Term(kind, name, word.start(), word.end(), TYPO))
    return sorted(terms, key=lambda term: term.start)


def _clauses(text: str) -> Iterator[tuple[int, int]]:
    masked = ABBREVIATION_DOTS.sub(lambda match: match[0].replace(".", "_"), text)
    breaks = [
        match.span() for pattern in (SENTENCE_END, CLAUSE_END) for match in pattern.finditer(masked)
    ]
    start = 0
    for break_start, break_end in sorted(breaks):
        yield start, break_start
        start = break_end
    yield start, len(text)


def _status_before(text: str, start: int, term: Term) -> tuple[str | None, int]:
    """The closest status word before the term. Only negations reach across a comma."""
    triggers = list(BEFORE.finditer(text, start, term.start))
    if not triggers:
        return None, term.start
    closest = triggers[-1]
    if closest.lastgroup != "refuted" and "," in text[closest.end() : term.start]:
        return None, term.start
    return closest.lastgroup, closest.start()


def _condition_or_symptom(text: str, start: int, end: int, term: Term) -> tuple[Entry, int, int]:
    status, evidence_start = _status_before(text, start, term)
    evidence_end = term.end
    excluded = EXCLUDED_AFTER.match(text, term.end, end)
    if excluded:
        status, evidence_start, evidence_end = "refuted", term.start, excluded.end()
    if term.kind == "symptom":
        if status != "refuted":
            return Observation(name=term.name, presence="present"), term.start, term.end
        return Observation(name=term.name, presence="absent"), evidence_start, evidence_end
    if status == "refuted":
        entry = Condition(name=term.name, verification_status="refuted", clinical_status=None)
    else:
        entry = Condition(
            name=term.name,
            verification_status="provisional" if status == "provisional" else "confirmed",
            clinical_status="resolved" if status == "past" else "active",
        )
    return entry, evidence_start, evidence_end


def _medication(
    text: str, start: int, end: int, term: Term, next_start: int
) -> tuple[Entry, int, int]:
    end = min(end, next_start)
    dose = NEW_DOSE.search(text, term.end, end) or DOSE.match(text, term.end, end)
    frequency = FREQUENCY.search(text, term.end, end)
    duration = DURATION.search(text, term.end, end)
    stopped = STOPPED_AFTER.match(text, term.end, end)
    not_taken = NOT_TAKEN_AFTER.match(text, term.end, end)
    begins = START.search(text, start, term.start)
    negated, negation_start = _status_before(text, start, term)

    evidence_start = term.start
    status: Literal["active", "intended", "stopped", "not-taken"] = "active"
    if stopped:
        status = "stopped"
    elif not_taken:
        status = "not-taken"
    elif negated == "refuted":
        status, evidence_start = "not-taken", negation_start
    elif begins:
        status, evidence_start = "intended", begins.start()

    parts = (dose, frequency, duration, stopped, not_taken)
    entry = MedicationStatement(
        name=term.name,
        status=status,
        dose=dose["dose"] if dose else None,
        dose_unit=dose["unit"] if dose else None,
        frequency=frequency[0] if frequency else None,
        duration=duration["duration"] if duration else None,
    )
    return entry, evidence_start, max([term.end, *(part.end() for part in parts if part)])


def _result(text: str, end: int, term: Term) -> tuple[Entry, int, int] | None:
    pattern = VALUE if term.kind == "measurement" else RESULT
    match = pattern.match(text, term.end, end)
    if match is None:
        return None
    entry = Observation(
        name=term.name,
        presence="present",
        value=match["value"],
        unit=match.groupdict().get("unit"),
    )
    return entry, term.start, match.end()


class RuleExtractor:
    name = "rules"

    def extract(self, text: str) -> list[Draft]:
        drafts: list[Draft] = []
        terms = _find_terms(text)
        for start, end in _clauses(text):
            inside = [term for term in terms if start <= term.start and term.end <= end]
            for index, term in enumerate(inside):
                found: tuple[Entry, int, int] | None
                if term.kind == "medication":
                    next_start = inside[index + 1].start if index + 1 < len(inside) else end
                    found = _medication(text, start, end, term, next_start)
                elif term.kind in ("condition", "symptom"):
                    found = _condition_or_symptom(text, start, end, term)
                else:
                    found = _result(text, end, term)
                if found is None or any(draft.entry == found[0] for draft in drafts):
                    continue
                entry, first, last = found
                drafts.append(
                    Draft(entry=entry, evidence=text[first:last], confidence=term.confidence)
                )
        return drafts
