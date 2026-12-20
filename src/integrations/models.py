"""Shared integration data models."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class IntegrationMetadata:
    """Describes a registered integration."""

    name: str
    category: str
    description: str
    enabled: bool = True


@dataclass
class IntegrationResult:
    """Standard result returned by integrations."""

    integration: str
    success: bool
    data: Any = None
    message: str = ""
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def to_dict(self) -> dict:
        return {
            "integration": self.integration,
            "success": self.success,
            "data": self.data,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
        }