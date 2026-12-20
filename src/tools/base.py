
from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel

from src.tools.schemas import ToolCategory


class BaseTool(ABC):
    """Abstract interface for all platform tools."""

    tool_id: str
    name: str
    description: str
    category: ToolCategory
    input_schema: type[BaseModel]
    timeout_seconds: float = 10.0

    @abstractmethod
    async def execute(
        self,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute the tool with validated arguments."""

    def to_openai_schema(self) -> dict:
        """Convert tool definition into OpenAI function schema."""

        return {
            "type": "function",
            "function": {
                "name": self.tool_id,
                "description": self.description,
                "parameters": self.input_schema.model_json_schema(),
            },
        }

    def validate_arguments(self, arguments: dict) -> dict:
        """Validate arguments using the declared Pydantic model."""

        validated = self.input_schema.model_validate(arguments)
        return validated.model_dump()
