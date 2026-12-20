"""Central registry for integration providers."""

from typing import Any

from src.integrations.exceptions import IntegrationError
from src.integrations.models import IntegrationMetadata


class IntegrationRegistry:
    """Register and retrieve integration providers."""

    def __init__(self) -> None:
        self._providers: dict[str, Any] = {}
        self._metadata: dict[str, IntegrationMetadata] = {}

    def register(
        self,
        name: str,
        provider: Any,
        *,
        category: str,
        description: str,
        enabled: bool = True,
    ) -> None:
        if not name or not name.strip():
            raise ValueError("Integration name is required.")

        normalized_name = name.strip().lower()

        if normalized_name in self._providers:
            raise ValueError(
                f"Integration '{normalized_name}' is already registered."
            )

        self._providers[normalized_name] = provider
        self._metadata[normalized_name] = IntegrationMetadata(
            name=normalized_name,
            category=category,
            description=description,
            enabled=enabled,
        )

    def get(self, name: str) -> Any:
        normalized_name = name.lower()
        metadata = self._metadata.get(normalized_name)

        if metadata is None:
            raise IntegrationError(
                f"Integration '{normalized_name}' was not found."
            )

        if not metadata.enabled:
            raise IntegrationError(
                f"Integration '{normalized_name}' is disabled."
            )

        return self._providers[normalized_name]

    def list_integrations(self) -> list[dict]:
        return [
            {
                "name": metadata.name,
                "category": metadata.category,
                "description": metadata.description,
                "enabled": metadata.enabled,
            }
            for metadata in self._metadata.values()
        ]

    def exists(self, name: str) -> bool:
        metadata = self._metadata.get(name.lower())
        return metadata is not None and metadata.enabled