import json
import math
import os
import re
from itertools import accumulate
from typing import Any

import httpx2
from pydantic import BaseModel, ValidationError

from countersign_extraction.models import (
    Condition,
    Draft,
    Entry,
    ExtractionError,
    MedicationStatement,
    Model,
    ModelUnavailableError,
    Observation,
)

URL = "http://localhost:11434"
# Long enough to load an 18 GB model and answer with the slowest candidate.
TIMEOUT_SECONDS = 600
# Short, because other programs need the VRAM too. Loading the model again took 17 seconds.
KEEP_ALIVE = "5m"
OPTIONS = {
    "temperature": 0,
    "seed": 1,
    "num_ctx": 8192,
    "num_predict": 4096,
    # With drafting (the default of qwen3.8), Ollama 0.40.7 returns only the first logprob.
    "draft_num_predict": 0,
}

# Short form of docs/annotationsregeln.md. The examples must not come from the gold standard.
_RULES = """\
Du überträgst ein deutsches medizinisches Diktat in strukturierte Einträge.
Erfasse nur, was im Diktat steht. Ergänze, berechne und vermute nichts.
Ein Mensch prüft danach jeden Eintrag.

Für jeden Eintrag:
- evidence: zusammenhängende Textstelle, Zeichen für Zeichen kopiert, auch mit Tippfehlern. \
So kurz wie möglich, aber mit dem Namen, allen Werten und den Wörtern, die den Status \
bestimmen, zum Beispiel "kein" oder "V. a.".
- name: ausgeschrieben und in korrigierter Schreibweise. Löse Abkürzungen nach dem \
Zusammenhang auf. Übliche Kurzformen von Laborwerten, Messwerten und Untersuchungen \
dürfen stehen bleiben, zum Beispiel "CRP" oder "EKG".
- Werte, Einheiten, Häufigkeit und Dauer genau wie im Diktat. Fehlt eine Angabe oder ist \
sie unklar oder widersprüchlich, dann null, auch wenn ein Wert üblich wäre.
- Dieselbe Angabe nur einmal erfassen.

Nicht erfassen: Eingriffe und Operationen, Allergien und Unverträglichkeiten, Erkrankungen \
von Angehörigen, geplante Untersuchungen ohne Ergebnis.

Condition: Krankheiten und Verletzungen, keine Symptome.
- gesichert, bekannt oder ohne Einschränkung genannt: confirmed, active
- Verdacht, V. a., DD, möglicherweise, am ehesten: provisional, active
- Z. n., Zustand nach, ausgeheilt: confirmed, resolved
- ausgeschlossen, kein Anhalt für, kein Hinweis auf: refuted, clinical_status null
Der Diabetestyp gehört zum Namen, wenn er genannt ist.

MedicationStatement:
- status: active = wird eingenommen, auch nach einer Dosisänderung. intended = wird neu \
verordnet, begonnen oder empfohlen. stopped = abgesetzt oder pausiert. not-taken = wird trotz \
Verordnung nicht eingenommen oder ausdrücklich verneint.
- dose und dose_unit: Dosis einer Einnahme, bei einer Änderung die neue Dosis. Ist dose \
null, ist auch dose_unit null.
- frequency: zum Beispiel "1-0-1", "zweimal täglich" oder "bei Bedarf".
- duration: nur die Zeitangabe ohne "für", zum Beispiel "7 Tage".

Observation:
- Symptome und Zeichen: presence present, bei Verneinung absent. value und unit sind null.
- Messwerte und Laborwerte: presence present, dazu value und unit. Ein Blutdruck ist ein \
einziger Eintrag mit einem Wert wie "130/80".
- Untersuchungen mit Ergebnis in Worten: name ist das Organ oder die Untersuchung, value das \
Ergebnis. "Lunge frei" wird zu name "Lunge" und value "frei".
- Wird in einer Untersuchung eine Krankheit gefunden oder ausgeschlossen, nur die Condition \
erfassen.

Gibt es nichts zu erfassen, ist suggestions leer.

Antworte als JSON. Jeder Eintrag hat genau die Felder aus dem Beispiel. Alle Werte sind Text \
in Anführungszeichen, auch Zahlen, oder null."""


class _Item(Model):
    # Evidence comes first, so that the model finds the passage before it fills in the fields.
    evidence: str
    entry: Entry


class _Answer(Model):
    suggestions: list[_Item]


# Without an example, the models expect other field names and numbers without quotes. The
# schema then forces them into null, and the value is lost.
_EXAMPLE_TEXT = "Bekannte Psoriasis, kein Juckreiz. Cetirizin 10 mg abends. Körpergröße 164 cm."
_EXAMPLE = _Answer(
    suggestions=[
        _Item(
            evidence="Bekannte Psoriasis",
            entry=Condition(
                name="Psoriasis", verification_status="confirmed", clinical_status="active"
            ),
        ),
        _Item(
            evidence="kein Juckreiz",
            entry=Observation(name="Juckreiz", presence="absent"),
        ),
        _Item(
            evidence="Cetirizin 10 mg abends",
            entry=MedicationStatement(
                name="Cetirizin", status="active", dose="10", dose_unit="mg", frequency="abends"
            ),
        ),
        _Item(
            evidence="Körpergröße 164 cm",
            entry=Observation(name="Körpergröße", presence="present", value="164", unit="cm"),
        ),
    ]
)
PROMPT = f"{_RULES}\n\nBeispiel-Diktat:\n{_EXAMPLE_TEXT}\n\nAntwort:\n" + json.dumps(
    _EXAMPLE.model_dump(), ensure_ascii=False
)


def _schema(model: type[BaseModel]) -> dict[str, Any]:
    """JSON schema in which every field is required.

    Optional fields have defaults in our own format. The model could skip them, and a missing
    dose would look the same as one it never considered.
    """

    def require_all(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("properties"), dict):
                node["required"] = list(node["properties"])
            for child in node.values():
                require_all(child)
        elif isinstance(node, list):
            for child in node:
                require_all(child)

    schema = model.model_json_schema()
    require_all(schema)
    return schema


SCHEMA = _schema(_Answer)


class _Logprobs:
    """Finds the least certain token in a passage of the answer.

    Positions are counted in bytes, because one umlaut can be split across two tokens.
    """

    def __init__(self, content: str, tokens: Any) -> None:
        try:
            parts = [bytes(token["bytes"]) for token in tokens]
            self._logprobs = [float(token["logprob"]) for token in tokens]
        except (KeyError, TypeError, ValueError) as error:
            raise ExtractionError("the answer has no usable logprobs") from error
        # Ollama may trim the content, so the tokens can start earlier and end later.
        offset = b"".join(parts).find(content.encode())
        if offset == -1 or not parts:
            raise ExtractionError("the logprobs do not fit the content of the answer")
        self._content = content
        ends = [end - offset for end in accumulate(len(part) for part in parts)]
        self._spans = list(zip([-offset, *ends], ends, strict=False))

    def lowest(self, passages: list[tuple[int, int]]) -> float:
        """Lowest logprob of all tokens that overlap one of the passages."""
        in_bytes = [
            (len(self._content[:start].encode()), len(self._content[:end].encode()))
            for start, end in passages
        ]
        return min(
            logprob
            for (token_start, token_end), logprob in zip(self._spans, self._logprobs, strict=True)
            if any(token_start < end and token_end > start for start, end in in_bytes)
        )


_FIELD = re.compile(r'"(?P<key>\w+)"\s*:\s*(?P<value>"(?:[^"\\]|\\.)*"|null)')


def _value_positions(content: str) -> list[list[tuple[int, int]]]:
    """For each suggestion, the positions of the values in its entry.

    Keys and punctuation are left out: the schema forces them, but their logprobs are from
    before the schema was applied. The evidence is left out, because where it starts and ends
    does not make an entry right or wrong. The opening quote and null are included, because
    they decide whether there is a value at all.
    """
    decoder = json.JSONDecoder()
    result = []
    opening = re.compile(r'\{\s*"suggestions"\s*:\s*\[\s*').search(content)
    position = opening.end() if opening else len(content)
    while content[position : position + 1] == "{":
        _, end = decoder.raw_decode(content, position)
        values = []
        for field in _FIELD.finditer(content, position, end):
            if field["key"] != "evidence":
                value_start, value_end = field.span("value")
                closing_quote = field["value"].endswith('"')
                values.append((value_start, value_end - closing_quote))
        result.append(values)
        separator = re.compile(r"\s*,?\s*").match(content, end)
        position = separator.end() if separator else end
    return result


class OllamaExtractor:
    def __init__(self, model: str, client: httpx2.Client) -> None:
        self.name = model
        self._client = client

    def load(self) -> None:
        """Load the model into memory. Without messages, Ollama generates nothing."""
        self._chat({"messages": []})

    def extract(self, text: str) -> list[Draft]:
        body = self._chat(
            {
                "messages": [
                    {"role": "system", "content": PROMPT},
                    {"role": "user", "content": text},
                ],
                "format": SCHEMA,
                "think": False,
                "logprobs": True,
            }
        )
        if body.get("done_reason") != "stop":
            raise ExtractionError(f"the answer is incomplete: {body.get('done_reason')}")
        try:
            content = body["message"]["content"]
            items = _Answer.model_validate_json(content).suggestions
        except (KeyError, TypeError, ValidationError) as error:
            raise ExtractionError(f"the answer is invalid: {error}") from error
        if not items:
            return []

        logprobs = _Logprobs(content, body.get("logprobs"))
        positions = _value_positions(content)
        if len(positions) != len(items):
            raise ExtractionError("the answer is invalid: cannot locate every suggestion")
        return [
            Draft(
                entry=item.entry,
                evidence=item.evidence,
                # One wrong field makes the whole suggestion wrong, so the weakest token counts.
                confidence=min(1.0, math.exp(logprobs.lowest(values))),
            )
            for item, values in zip(items, positions, strict=True)
        ]

    def _chat(self, request: dict[str, Any]) -> dict[str, Any]:
        # The options are always the same: with another num_ctx, Ollama loads the model again.
        common = {
            "model": self.name,
            "options": OPTIONS,
            "keep_alive": KEEP_ALIVE,
            "stream": False,
        }
        try:
            response = self._client.post("/api/chat", json=common | request)
        except httpx2.ConnectError as error:
            raise ModelUnavailableError(f"Ollama is not reachable: {error}") from error
        except httpx2.HTTPError as error:
            raise ExtractionError(f"Ollama is not reachable: {error}") from error
        if response.status_code != 200:
            raise ExtractionError(f"Ollama answered {response.status_code}: {response.text[:500]}")
        try:
            body = response.json()
        except ValueError as error:
            raise ExtractionError("the response of Ollama is invalid JSON") from error
        if not isinstance(body, dict):
            raise ExtractionError("the response of Ollama is invalid: no object")
        return body


def create_client() -> httpx2.Client:
    """Client for the local Ollama.

    In the agent's sandbox, Ollama can only be reached through HTTP_PROXY, although NO_PROXY
    lists localhost. `trust_env=False` makes the client ignore NO_PROXY.
    """
    return httpx2.Client(
        base_url=URL,
        proxy=os.environ.get("HTTP_PROXY") or None,
        trust_env=False,
        timeout=TIMEOUT_SECONDS,
    )
