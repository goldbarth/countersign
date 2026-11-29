import json
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from countersign_extraction.app import app, get_extractor
from countersign_extraction.models import (
    Condition,
    Draft,
    ExtractionError,
    ModelUnavailableError,
)
from countersign_extraction.ollama import OllamaExtractor

TEXT = "Größe unauffällig. Bekanntes Asthma."


class FakeExtractor:
    name = "fake-model"

    def __init__(self, result: list[Draft] | ExtractionError) -> None:
        self.result = result
        self.texts: list[str] = []

    def extract(self, text: str) -> list[Draft]:
        self.texts.append(text)
        if isinstance(self.result, ExtractionError):
            raise self.result
        return self.result

    def load(self) -> None:
        if isinstance(self.result, ExtractionError):
            raise self.result


def asthma(evidence: str) -> Draft:
    return Draft(
        entry=Condition(name="Asthma", verification_status="confirmed", clinical_status="active"),
        evidence=evidence,
        confidence=0.75,
    )


def client_for(extractor: Any) -> TestClient:
    app.dependency_overrides[get_extractor] = lambda: extractor
    return TestClient(app)


@pytest.fixture(autouse=True)
def reset_overrides() -> Iterator[None]:
    yield
    app.dependency_overrides.clear()


def test_extraction_returns_checked_suggestions_and_the_model() -> None:
    extractor = FakeExtractor([asthma("Bekanntes Asthma")])

    response = client_for(extractor).post("/extractions", json={"text": TEXT})

    assert response.status_code == 200
    assert extractor.texts == [TEXT]
    assert response.json() == {
        "model": "fake-model",
        "suggestions": [
            {
                "entry": {
                    "resource_type": "Condition",
                    "name": "Asthma",
                    "verification_status": "confirmed",
                    "clinical_status": "active",
                },
                "evidence": "Bekanntes Asthma",
                "confidence": 0.75,
                "fact_check": {"status": "supported", "problems": [], "start": 19, "end": 35},
            }
        ],
    }


def test_unsupported_suggestions_are_marked_and_not_dropped() -> None:
    response = client_for(FakeExtractor([asthma("COPD")])).post("/extractions", json={"text": TEXT})

    [suggestion] = response.json()["suggestions"]
    assert suggestion["fact_check"]["status"] == "unsupported"
    assert suggestion["fact_check"]["problems"] == ["evidence_not_found"]


def test_nothing_found_is_a_result_and_not_an_error() -> None:
    response = client_for(FakeExtractor([])).post("/extractions", json={"text": TEXT})

    assert response.status_code == 200
    assert response.json()["suggestions"] == []


@pytest.mark.parametrize("text", ["", "  \n"])
def test_empty_dictation_is_rejected_without_asking_the_model(text: str) -> None:
    extractor = FakeExtractor([])

    response = client_for(extractor).post("/extractions", json={"text": text})

    assert response.status_code == 422
    assert extractor.texts == []


# The API has to tell the two apart: it retries only if the model was never asked.
@pytest.mark.parametrize(
    ("error", "status"),
    [
        (ExtractionError("the answer is invalid"), 502),
        (ModelUnavailableError("Ollama is not reachable"), 503),
    ],
)
@pytest.mark.parametrize("path", ["/extractions", "/model/load"])
def test_errors_are_reported_with_their_reason(
    path: str, error: ExtractionError, status: int
) -> None:
    response = client_for(FakeExtractor(error)).post(path, json={"text": TEXT})

    assert response.status_code == status
    assert response.json() == {"detail": str(error)}


def test_second_extraction_is_turned_away_until_the_first_one_is_done() -> None:
    # After a restart, the API sends the dictation again while the old request still runs here.
    started, finish = Event(), Event()

    class SlowExtractor(FakeExtractor):
        def extract(self, text: str) -> list[Draft]:
            super().extract(text)
            started.set()
            assert finish.wait(5)
            raise ExtractionError("failed")

    slow = SlowExtractor([])
    client = client_for(slow)
    with ThreadPoolExecutor() as pool:
        first = pool.submit(client.post, "/extractions", json={"text": "Erstes"})
        assert started.wait(5)
        try:
            app.dependency_overrides[get_extractor] = lambda: FakeExtractor([])
            second = client.post("/extractions", json={"text": "Zweites"})
        finally:
            finish.set()

    assert second.status_code == 503
    assert second.json() == {"detail": "Another extraction is still running."}
    assert first.result().status_code == 502
    # A failed extraction must not block the next one.
    assert client.post("/extractions", json={"text": "Drittes"}).status_code == 200


def ollama(handler: Callable[[httpx2.Request], httpx2.Response]) -> OllamaExtractor:
    client = httpx2.Client(
        transport=httpx2.MockTransport(handler), base_url="http://localhost:11434"
    )
    return OllamaExtractor("some-model", client)


def test_loading_uses_the_same_options_as_the_extraction_and_keeps_the_model() -> None:
    bodies: list[Any] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/api/chat"
        body = json.loads(request.content)
        bodies.append(body)
        if not body["messages"]:
            return httpx2.Response(200, json={"done": True, "done_reason": "load"})
        answer = {"message": {"content": '{"suggestions": []}'}, "done_reason": "stop"}
        return httpx2.Response(200, json=answer)

    extractor = ollama(handler)
    response = client_for(extractor).post("/model/load")
    extractor.extract(TEXT)

    assert response.status_code == 204
    load, extraction = bodies
    assert load["messages"] == []
    # With another context size, Ollama would load the model a second time.
    assert load["options"] == extraction["options"]
    assert load["model"] == extraction["model"] == "some-model"
    assert load["keep_alive"] == extraction["keep_alive"] == "5m"


def test_only_a_failed_connection_means_the_model_is_unavailable() -> None:
    def refused(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("connection refused", request=request)

    def too_slow(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("timed out", request=request)

    with pytest.raises(ModelUnavailableError):
        ollama(refused).extract(TEXT)
    # Retrying a dictation that always times out would block all the others.
    with pytest.raises(ExtractionError) as error:
        ollama(too_slow).extract(TEXT)
    assert not isinstance(error.value, ModelUnavailableError)
