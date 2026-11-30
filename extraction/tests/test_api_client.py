import httpx2
import pytest

from countersign_extraction.api_client import ApiError, send


def client(response: httpx2.Response | Exception) -> tuple[httpx2.Client, list[httpx2.Request]]:
    requests: list[httpx2.Request] = []

    def handle(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        if isinstance(response, Exception):
            raise response
        return response

    transport = httpx2.MockTransport(handle)
    return httpx2.Client(transport=transport, base_url="http://api"), requests


def test_sends_json_and_returns_the_answer() -> None:
    api, requests = client(httpx2.Response(201, text='{"id":"x"}'))

    assert send(api, "POST", "/review-tests", '{"name":"ä"}') == '{"id":"x"}'

    assert requests[0].method == "POST"
    assert requests[0].url.path == "/review-tests"
    assert requests[0].headers["Content-Type"] == "application/json"
    assert requests[0].content.decode() == '{"name":"ä"}'


def test_passes_on_the_reason_of_the_api() -> None:
    errors = {"errors": {"general_errors": ["The set was already loaded."]}}
    api, _ = client(httpx2.Response(409, json=errors))

    with pytest.raises(ApiError, match=r"409.*The set was already loaded\."):
        send(api, "POST", "/review-tests", "{}")


def test_reports_an_error_without_a_reason() -> None:
    api, _ = client(httpx2.Response(500, text="Internal Server Error"))

    with pytest.raises(ApiError, match="500"):
        send(api, "GET", "/measurements")


def test_says_that_the_api_must_be_started() -> None:
    api, _ = client(httpx2.ConnectError("connection refused"))

    with pytest.raises(ApiError, match="make dev"):
        send(api, "GET", "/measurements")
