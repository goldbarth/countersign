import json
from collections.abc import Callable
from typing import Any

import httpx2
import pytest

from countersign_extraction.models import Condition, ExtractionError
from countersign_extraction.ollama import OllamaExtractor, create_client

ASTHMA: dict[str, Any] = {
    "evidence": "Asthma für Jahre",
    "entry": {
        "resource_type": "Condition",
        "name": "Asthma",
        "verification_status": "confirmed",
        "clinical_status": "active",
    },
}
COPD: dict[str, Any] = {
    "evidence": "V. a. COPD",
    "entry": {
        "resource_type": "Condition",
        "name": "COPD",
        "verification_status": "provisional",
        "clinical_status": "active",
    },
}


def tokens(content: str, unsure: dict[str, float] | None = None) -> list[dict[str, Any]]:
    """One token per byte, so umlauts are split. Passages in `unsure` get their own logprob."""
    raw = content.encode()
    logprobs = [0.0] * len(raw)
    for passage, logprob in (unsure or {}).items():
        start = raw.index(passage.encode())
        logprobs[start] = logprob
    return [
        {"token": chr(byte) if byte < 128 else "�", "bytes": [byte], "logprob": logprob}
        for byte, logprob in zip(raw, logprobs, strict=True)
    ]


def answer(suggestions: list[dict[str, Any]], unsure: dict[str, float] | None = None) -> Any:
    content = json.dumps({"suggestions": suggestions}, ensure_ascii=False)
    return {
        "message": {"role": "assistant", "content": content},
        "done": True,
        "done_reason": "stop",
        "logprobs": tokens(content, unsure),
    }


def extractor(handler: Callable[[httpx2.Request], httpx2.Response]) -> OllamaExtractor:
    client = httpx2.Client(
        transport=httpx2.MockTransport(handler), base_url="http://localhost:11434"
    )
    return OllamaExtractor("some-model", client)


def replying(body: Any, status: int = 200) -> OllamaExtractor:
    return extractor(lambda _: httpx2.Response(status, json=body))


def test_request_is_reproducible_and_constrained_by_a_schema() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=answer([]))

    assert extractor(handler).extract("Kein Befund.") == []

    body = json.loads(requests[0].content)
    assert requests[0].url.path == "/api/chat"
    assert body["model"] == "some-model"
    assert body["stream"] is False
    assert body["think"] is False
    assert body["logprobs"] is True
    assert body["options"]["temperature"] == 0
    assert body["options"]["num_ctx"] == 8192
    assert body["format"]["required"] == ["suggestions"]
    assert body["messages"][-1] == {"role": "user", "content": "Kein Befund."}


def test_schema_forces_the_model_to_decide_every_field() -> None:
    bodies: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return httpx2.Response(200, json=answer([]))

    extractor(handler).extract("Text")

    definitions = bodies[0]["format"]["$defs"]
    for name in ("Condition", "MedicationStatement", "Observation"):
        assert set(definitions[name]["required"]) == set(definitions[name]["properties"])


def test_confidence_is_the_least_certain_token_of_each_suggestion() -> None:
    drafts = replying(answer([ASTHMA, COPD], {"provisional": -0.6931471805599453})).extract("Text")

    assert [draft.evidence for draft in drafts] == ["Asthma für Jahre", "V. a. COPD"]
    assert isinstance(drafts[0].entry, Condition)
    assert drafts[0].confidence == pytest.approx(1)
    assert drafts[1].confidence == pytest.approx(0.5)


def test_drafting_is_off_because_ollama_then_returns_only_one_logprob() -> None:
    bodies: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return httpx2.Response(200, json=answer([]))

    extractor(handler).extract("Text")

    assert bodies[0]["options"].get("draft_num_predict") == 0


def test_prompt_shows_the_format_with_numbers_as_text() -> None:
    bodies: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        bodies.append(json.loads(request.content))
        return httpx2.Response(200, json=answer([]))

    extractor(handler).extract("Text")

    system = bodies[0]["messages"][0]["content"]
    assert '{"suggestions"' in system
    example, _ = json.JSONDecoder().raw_decode(system, system.index('{"suggestions"'))
    entries = [suggestion["entry"] for suggestion in example["suggestions"]]
    assert {entry["resource_type"] for entry in entries} == {
        "Condition",
        "MedicationStatement",
        "Observation",
    }
    assert any(str(entry.get("dose")).isdigit() for entry in entries)
    assert any(str(entry.get("value")).isdigit() for entry in entries)
    assert all(value is None or isinstance(value, str) for e in entries for value in e.values())
    dictation = system[: system.index('{"suggestions"')]
    assert all(suggestion["evidence"] in dictation for suggestion in example["suggestions"])


@pytest.mark.parametrize(
    "passage",
    ['"entry"', '"resource_type"', '"verification_status"', '", "clinical_status"', "}"],
    ids=["entry key", "type key", "status key", "closing quote", "bracket"],
)
def test_tokens_forced_by_the_schema_do_not_lower_the_confidence(passage: str) -> None:
    # Ollama reports the probability from before the schema was applied.
    drafts = replying(answer([COPD], {passage: -9.0})).extract("Text")

    assert drafts[0].confidence == pytest.approx(1)


@pytest.mark.parametrize("passage", ['"provisional"', '"Condition"', '"COPD"'])
def test_the_decision_to_fill_in_a_value_counts(passage: str) -> None:
    drafts = replying(answer([COPD], {passage: -0.6931471805599453})).extract("Text")

    assert drafts[0].confidence == pytest.approx(0.5)


def test_the_decision_to_leave_a_value_empty_counts() -> None:
    refuted = {
        "evidence": "keine COPD",
        "entry": {**COPD["entry"], "verification_status": "refuted", "clinical_status": None},
    }

    drafts = replying(answer([refuted], {"null": -0.6931471805599453})).extract("Text")

    assert drafts[0].confidence == pytest.approx(0.5)


def test_evidence_that_looks_like_json_is_still_ignored() -> None:
    quoted = {**ASTHMA, "evidence": 'sagt "name": "Grippe"'}

    drafts = replying(answer([quoted], {"Grippe": -3.0})).extract("Text")

    assert drafts[0].evidence == 'sagt "name": "Grippe"'
    assert drafts[0].confidence == pytest.approx(1)


def test_tokens_of_the_evidence_do_not_lower_the_confidence() -> None:
    drafts = replying(answer([ASTHMA], {"für Jahre": -3.0})).extract("Text")

    assert drafts[0].confidence == pytest.approx(1)


def test_tokens_around_the_content_are_ignored() -> None:
    body = answer([COPD], {"provisional": -0.6931471805599453})
    body["logprobs"] = [
        {"token": "\n", "bytes": [10], "logprob": -5.0},
        *body["logprobs"],
        {"token": "", "bytes": [], "logprob": -5.0},
    ]

    assert replying(body).extract("Text")[0].confidence == pytest.approx(0.5)


def test_missing_logprobs_are_an_error_and_not_a_made_up_confidence() -> None:
    body = answer([ASTHMA])
    del body["logprobs"]

    with pytest.raises(ExtractionError, match="logprobs"):
        replying(body).extract("Text")


def test_logprobs_that_do_not_fit_the_content_are_an_error() -> None:
    body = answer([ASTHMA])
    body["logprobs"] = tokens("something else")

    with pytest.raises(ExtractionError, match="logprobs"):
        replying(body).extract("Text")


def test_truncated_answer_is_an_error() -> None:
    body = answer([ASTHMA])
    body["done_reason"] = "length"

    with pytest.raises(ExtractionError, match="length"):
        replying(body).extract("Text")


@pytest.mark.parametrize(
    "content",
    ["", "no json", '{"suggestions": [{"evidence": "x"}]}', '{"other": []}'],
)
def test_invalid_answer_is_an_error(content: str) -> None:
    body = {"message": {"content": content}, "done_reason": "stop", "logprobs": tokens(content)}

    with pytest.raises(ExtractionError, match="invalid"):
        replying(body).extract("Text")


def test_error_from_ollama_is_reported_with_its_message() -> None:
    with pytest.raises(ExtractionError, match=r"404.*model not found"):
        replying({"error": "model not found"}, status=404).extract("Text")


def test_unreachable_ollama_is_an_extraction_error() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("connection refused", request=request)

    with pytest.raises(ExtractionError, match="connection refused"):
        extractor(handler).extract("Text")


def test_client_uses_the_proxy_even_if_no_proxy_lists_localhost(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created: dict[str, Any] = {}
    monkeypatch.setattr(httpx2, "Client", lambda **kwargs: created.update(kwargs))
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:3128")
    monkeypatch.setenv("NO_PROXY", "localhost")

    create_client()

    assert created["proxy"] == "http://127.0.0.1:3128"
    assert created["trust_env"] is False
    assert created["base_url"] == "http://localhost:11434"


def test_client_connects_directly_without_a_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    created: dict[str, Any] = {}
    monkeypatch.setattr(httpx2, "Client", lambda **kwargs: created.update(kwargs))
    monkeypatch.delenv("HTTP_PROXY", raising=False)

    create_client()

    assert created["proxy"] is None
