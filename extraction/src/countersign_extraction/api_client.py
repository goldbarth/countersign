"""Access to the .NET API for the commands of the review test."""

import httpx2

URL = "http://127.0.0.1:5080"


class ApiError(Exception):
    """The message can be shown as it is."""


def create_client() -> httpx2.Client:
    # The API runs on this computer, so a proxy would only get in the way.
    return httpx2.Client(base_url=URL, trust_env=False, timeout=30)


def send(client: httpx2.Client, method: str, path: str, body: str | None = None) -> str:
    headers = {"Content-Type": "application/json"} if body is not None else {}
    try:
        response = client.request(method, path, content=body, headers=headers)
    except httpx2.HTTPError as error:
        raise ApiError(f"The API does not answer ({error}). Is `make dev` running?") from error
    if not response.is_success:
        raise ApiError(f"The API answered {response.status_code}. {_read_reason(response)}".strip())
    return response.text


def _read_reason(response: httpx2.Response) -> str:
    """FastEndpoints groups the reasons by field. Other errors have no readable reason."""
    try:
        return " ".join(reason for group in response.json()["errors"].values() for reason in group)
    except (ValueError, KeyError, TypeError, AttributeError):
        return ""
