
from src.tools.builtin.calculator import SafeCalculatorTool
from src.tools.builtin.datetime_tool import DateTimeTool
from src.tools.builtin.text_analysis import TextAnalysisTool


def register_builtin_tools(registry):
    """Register the platform's built-in tools."""

    registry.register(SafeCalculatorTool())
    registry.register(DateTimeTool())
    registry.register(TextAnalysisTool())


__all__ = [
    "SafeCalculatorTool",
    "DateTimeTool",
    "TextAnalysisTool",
    "register_builtin_tools",
]
