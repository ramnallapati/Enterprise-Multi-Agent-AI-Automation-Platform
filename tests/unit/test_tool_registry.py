
import pytest

from src.tools.builtin.calculator import SafeCalculatorTool
from src.tools.exceptions import (
    ToolAlreadyRegisteredError,
    ToolNotFoundError,
)
from src.tools.registry import ToolRegistry


def test_register_tool():
    registry = ToolRegistry()

    registry.register(SafeCalculatorTool())

    assert registry.exists("calculator")
    assert registry.count() == 1


def test_duplicate_registration():
    registry = ToolRegistry()

    registry.register(SafeCalculatorTool())

    with pytest.raises(ToolAlreadyRegisteredError):
        registry.register(SafeCalculatorTool())


def test_get_registered_tool():
    registry = ToolRegistry()
    tool = SafeCalculatorTool()

    registry.register(tool)

    assert registry.get("calculator") is tool


def test_unknown_tool():
    registry = ToolRegistry()

    with pytest.raises(ToolNotFoundError):
        registry.get("missing_tool")


def test_list_tool_schemas():
    registry = ToolRegistry()
    registry.register(SafeCalculatorTool())

    schemas = registry.list_schemas()

    assert len(schemas) == 1
    assert schemas[0]["function"]["name"] == "calculator"


def test_unregister_tool():
    registry = ToolRegistry()
    registry.register(SafeCalculatorTool())

    registry.unregister("calculator")

    assert not registry.exists("calculator")
    assert registry.count() == 0
