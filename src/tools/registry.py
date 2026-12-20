
from src.tools.base import BaseTool
from src.tools.exceptions import (
    ToolAlreadyRegisteredError,
    ToolNotFoundError,
)


class ToolRegistry:
    """Central registry for platform tools."""

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if tool.tool_id in self._tools:
            raise ToolAlreadyRegisteredError(
                f"Tool '{tool.tool_id}' is already registered."
            )

        self._tools[tool.tool_id] = tool

    def get(self, tool_id: str) -> BaseTool:
        tool = self._tools.get(tool_id)

        if tool is None:
            raise ToolNotFoundError(
                f"Tool '{tool_id}' was not found."
            )

        return tool

    def exists(self, tool_id: str) -> bool:
        return tool_id in self._tools

    def list_tools(self) -> list[BaseTool]:
        return list(self._tools.values())

    def list_schemas(self) -> list[dict]:
        return [
            tool.to_openai_schema()
            for tool in self._tools.values()
        ]

    def unregister(self, tool_id: str) -> None:
        if tool_id not in self._tools:
            raise ToolNotFoundError(
                f"Tool '{tool_id}' was not found."
            )

        del self._tools[tool_id]

    def count(self) -> int:
        return len(self._tools)
