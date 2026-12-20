"""HTTP client for the enterprise AI backend."""

from typing import Any

import httpx


class APIClientError(Exception):
    """Raised when the backend request fails."""


class APIClient:
    """Communicate with the FastAPI backend."""

    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        return headers

    def request(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict | None = None,
        payload: dict | None = None,
    ) -> Any:
        method = method.upper()

        if method not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
            raise ValueError("Unsupported HTTP method.")

        if not endpoint.startswith("/") or endpoint.startswith("//"):
            raise ValueError("Endpoint must be a relative API path.")

        url = f"{self.base_url}{endpoint}"

        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=False,
            ) as client:
                response = client.request(
                    method,
                    url,
                    headers=self._headers(),
                    params=params,
                    json=payload,
                )

            if response.status_code == 401:
                raise APIClientError(
                    "Authentication failed. Check your API access token."
                )

            if response.status_code == 403:
                raise APIClientError(
                    "You do not have permission to perform this action."
                )

            if response.status_code >= 400:
                try:
                    detail = response.json().get(
                        "detail",
                        response.text,
                    )
                except ValueError:
                    detail = response.text

                raise APIClientError(
                    f"Backend returned HTTP {response.status_code}: "
                    f"{detail}"
                )

            if not response.content:
                return None

            return response.json()

        except httpx.TimeoutException as exc:
            raise APIClientError(
                "Backend request timed out."
            ) from exc

        except httpx.ConnectError as exc:
            raise APIClientError(
                "Unable to connect to the FastAPI backend."
            ) from exc

        except ValueError as exc:
            raise APIClientError(
                "Backend returned an invalid response."
            ) from exc

    def get(self, endpoint: str, params: dict | None = None):
        return self.request(
            "GET",
            endpoint,
            params=params,
        )

    def post(self, endpoint: str, payload: dict):
        return self.request(
            "POST",
            endpoint,
            payload=payload,
        )

    def health(self):
        return self.get("/health")

    def execute_agent(
        self,
        agent_name: str,
        task: str,
    ):
        if not agent_name.strip():
            raise ValueError("Agent name is required.")

        return self.post(
            f"/agents/{agent_name}/execute",
            {"task": task},
        )

    def submit_workflow(
        self,
        task: str,
        max_parallel_steps: int = 3,
    ):
        return self.post(
            "/background-jobs/workflows",
            {
                "task": task,
                "max_parallel_steps": max_parallel_steps,
            },
        )

    def submit_knowledge(
        self,
        title: str,
        content: str,
        source: str = "frontend_upload",
    ):
        return self.post(
            "/background-jobs/knowledge",
            {
                "title": title,
                "content": content,
                "source": source,
            },
        )

    def get_job(self, job_id: str):
        return self.get(f"/background-jobs/{job_id}")

    def cancel_job(self, job_id: str):
        return self.post(
            f"/background-jobs/{job_id}/cancel",
            {},
        )

    def list_integrations(self):
        return self.get("/integrations/")

    def call_external_api(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
    ):
        return self.post(
            "/integrations/external-api",
            {
                "method": method,
                "path": path,
                "payload": payload,
            },
        )