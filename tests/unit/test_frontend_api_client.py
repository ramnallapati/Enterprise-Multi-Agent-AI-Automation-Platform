"""Unit tests for the frontend API client."""

import httpx
import pytest

from frontend.api_client import APIClient, APIClientError


class FakeResponse:
    def __init__(
        self,
        status_code=200,
        data=None,
        text="",
    ):
        self.status_code = status_code
        self._data = data or {"status": "ok"}
        self.text = text
        self.content = b"response"

    def json(self):
        return self._data


class FakeHTTPClient:
    response = FakeResponse()
    exception = None
    last_request = None

    def __init__(self, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def request(self, *args, **kwargs):
        FakeHTTPClient.last_request = {
            "args": args,
            "kwargs": kwargs,
        }

        if FakeHTTPClient.exception:
            raise FakeHTTPClient.exception

        return FakeHTTPClient.response


@pytest.fixture(autouse=True)
def reset_fake():
    FakeHTTPClient.response = FakeResponse()
    FakeHTTPClient.exception = None
    FakeHTTPClient.last_request = None


def test_api_client_get(monkeypatch):
    monkeypatch.setattr(
        "frontend.api_client.httpx.Client",
        FakeHTTPClient,
    )

    client = APIClient(
        base_url="http://127.0.0.1:8000/api/v1",
        token="test-token",
    )

    result = client.get("/integrations/")

    assert result["status"] == "ok"

    headers = FakeHTTPClient.last_request["kwargs"]["headers"]

    assert headers["Authorization"] == "Bearer test-token"


def test_api_client_post(monkeypatch):
    monkeypatch.setattr(
        "frontend.api_client.httpx.Client",
        FakeHTTPClient,
    )

    client = APIClient(
        base_url="http://127.0.0.1:8000/api/v1"
    )

    client.post(
        "/background-jobs/workflows",
        {"task": "Test"},
    )

    assert (
        FakeHTTPClient.last_request["kwargs"]["json"]["task"]
        == "Test"
    )


def test_api_client_rejects_unauthorized(monkeypatch):
    FakeHTTPClient.response = FakeResponse(
        status_code=401,
        data={"detail": "Unauthorized"},
    )

    monkeypatch.setattr(
        "frontend.api_client.httpx.Client",
        FakeHTTPClient,
    )

    client = APIClient("http://127.0.0.1:8000/api/v1")

    with pytest.raises(APIClientError, match="Authentication failed"):
        client.get("/integrations/")


def test_api_client_rejects_forbidden(monkeypatch):
    FakeHTTPClient.response = FakeResponse(
        status_code=403,
        data={"detail": "Forbidden"},
    )

    monkeypatch.setattr(
        "frontend.api_client.httpx.Client",
        FakeHTTPClient,
    )

    client = APIClient("http://127.0.0.1:8000/api/v1")

    with pytest.raises(APIClientError, match="permission"):
        client.get("/integrations/")


def test_api_client_connection_error(monkeypatch):
    FakeHTTPClient.exception = httpx.ConnectError(
        "Connection failed",
        request=httpx.Request(
            "GET",
            "http://127.0.0.1:8000/api/v1/integrations/",
        ),
    )

    monkeypatch.setattr(
        "frontend.api_client.httpx.Client",
        FakeHTTPClient,
    )

    client = APIClient("http://127.0.0.1:8000/api/v1")

    with pytest.raises(APIClientError, match="Unable to connect"):
        client.get("/integrations/")


def test_api_client_rejects_invalid_endpoint():
    client = APIClient("http://127.0.0.1:8000/api/v1")

    with pytest.raises(ValueError):
        client.get("https://malicious.example")