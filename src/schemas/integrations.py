"""Request and response schemas for enterprise integrations."""

from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ExternalAPIRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method: str = Field(pattern="^(GET|POST)$")
    path: str = Field(min_length=1, max_length=2000)
    payload: dict[str, Any] | list[Any] | None = None
    params: dict[str, Any] | None = None


class EmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recipients: list[str] = Field(min_length=1, max_length=50)
    cc: list[str] = Field(default_factory=list, max_length=50)
    subject: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1, max_length=100000)


class DatabaseQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=10000)
    parameters: dict[str, Any] = Field(default_factory=dict)


class IntegrationResponse(BaseModel):
    integration: str
    success: bool
    data: Any = None
    message: str
    timestamp: str


class IntegrationStatusResponse(BaseModel):
    integrations: list[dict[str, Any]]
    health: dict[str, Any]