"""Tests for the external API HTTP client."""

import httpx
import pytest

from src.integrations.exceptions import (
    IntegrationAuthenticationError,
    IntegrationConnectionError,
    IntegrationRequestError,
)
from src.integrations.http_client import ExternalAPIClient


class FakeResponse:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self.content = b"response"
        self._data = data or {"status": "ok"}
        self.text = "response text"

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "HTTP error",
                request=httpx.Request("GET", "https://example.com"),
                response=httpx.Response(self.status_code),
            )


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

    def request(self, **kwargs):
        FakeHTTPClient.last_request = kwargs

        if FakeHTTPClient.exception:
            raise FakeHTTPClient.exception

        return FakeHTTPClient.response


@pytest.fixture(autouse=True)
def reset_fake():
    FakeHTTPClient.response = FakeResponse()
    FakeHTTPClient.exception = None
    FakeHTTPClient.last_request = None


def test_external_api_get(monkeypatch):
    monkeypatch.setattr(
        "src.integrations.http_client.httpx.Client",
        FakeHTTPClient,
    )

    client = ExternalAPIClient(
        base_url="https://example.com/api",
        api_key="test-key",
    )

    result = client.get("/users")

    assert result["status"] == "ok"
    assert FakeHTTPClient.last_request["url"] == (
        "https://example.com/api/users"
    )
    assert FakeHTTPClient.last_request["headers"]["Authorization"] == (
        "Bearer test-key"
    )


def test_external_api_post(monkeypatch):
    monkeypatch.setattr(
        "src.integrations.http_client.httpx.Client",
        FakeHTTPClient,
    )

    client = ExternalAPIClient("https://example.com")

    result = client.post(
        "/records",
        {"name": "Example"},
    )

    assert result["status"] == "ok"
    assert FakeHTTPClient.last_request["json"] == {
        "name": "Example"
    }


def test_absolute_url_is_rejected():
    client = ExternalAPIClient("https://example.com")

    with pytest.raises(ValueError):
        client.get("https://malicious.example/path")


def test_unsupported_http_method(monkeypatch):
    monkeypatch.setattr(
        "src.integrations.http_client.httpx.Client",
        FakeHTTPClient,
    )

    client = ExternalAPIClient("https://example.com")

    with pytest.raises(ValueError):
        client.request("DELETE", "/records")


def test_authentication_error(monkeypatch):
    FakeHTTPClient.response = FakeResponse(status_code=401)

    monkeypatch.setattr(
        "src.integrations.http_client.httpx.Client",
        FakeHTTPClient,
    )

    client = ExternalAPIClient("https://example.com")

    with pytest.raises(IntegrationAuthenticationError):
        client.get("/users")


def test_http_error(monkeypatch):
    FakeHTTPClient.response = FakeResponse(status_code=500)

    monkeypatch.setattr(
        "src.integrations.http_client.httpx.Client",
        FakeHTTPClient,
    )

    client = ExternalAPIClient("https://example.com")

    with pytest.raises(IntegrationRequestError):
        client.get("/users")


def test_connection_error(monkeypatch):
    FakeHTTPClient.exception = httpx.ConnectError(
        "Connection failed",
        request=httpx.Request("GET", "https://example.com"),
    )

    monkeypatch.setattr(
        "src.integrations.http_client.httpx.Client",
        FakeHTTPClient,
    )

    client = ExternalAPIClient("https://example.com")

    with pytest.raises(IntegrationConnectionError):
        client.get("/users")