"""HTTP client for external REST API integrations."""

from typing import Any
from urllib.parse import urlparse

import httpx

from src.integrations.exceptions import (
    IntegrationAuthenticationError,
    IntegrationConnectionError,
    IntegrationRequestError,
)


class ExternalAPIClient:
    """Reusable HTTP client for configured external APIs."""

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        parsed = urlparse(base_url)

        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.username
            or parsed.password
        ):
            raise ValueError("A valid HTTP(S) base URL is required.")

        if timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(
        self,
        additional_headers: dict[str, str] | None = None,
    ) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        if additional_headers:
            headers.update(additional_headers)

        return headers

    def _build_url(self, path: str) -> str:
        if not path or path.startswith("//"):
            raise ValueError("A relative API path is required.")

        parsed = urlparse(path)

        if parsed.scheme or parsed.netloc:
            raise ValueError("Absolute URLs are not allowed.")

        return f"{self.base_url}/{path.lstrip('/')}"

    @staticmethod
    def _parse_response(response: httpx.Response) -> Any:
        if not response.content:
            return None

        try:
            return response.json()
        except ValueError:
            return response.text

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json: dict | list | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        method = method.upper()

        if method not in {"GET", "POST"}:
            raise ValueError("Only GET and POST are supported.")

        url = self._build_url(path)

        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=False,
            ) as client:
                response = client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json,
                    headers=self._headers(headers),
                )

            if response.status_code in {401, 403}:
                raise IntegrationAuthenticationError(
                    "External API authentication failed."
                )

            response.raise_for_status()
            return self._parse_response(response)

        except httpx.TimeoutException as exc:
            raise IntegrationConnectionError(
                "External API request timed out."
            ) from exc

        except httpx.ConnectError as exc:
            raise IntegrationConnectionError(
                "Unable to connect to external API."
            ) from exc

        except httpx.HTTPStatusError as exc:
            raise IntegrationRequestError(
                f"External API returned HTTP {exc.response.status_code}."
            ) from exc

    def get(
        self,
        path: str,
        params: dict | None = None,
    ) -> Any:
        return self.request("GET", path, params=params)

    def post(
        self,
        path: str,
        payload: dict | list,
    ) -> Any:
        return self.request("POST", path, json=payload)