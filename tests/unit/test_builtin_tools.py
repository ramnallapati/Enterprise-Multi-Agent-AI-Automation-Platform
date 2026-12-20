
import pytest

from src.tools.builtin.calculator import SafeCalculatorTool
from src.tools.builtin.datetime_tool import DateTimeTool
from src.tools.builtin.text_analysis import TextAnalysisTool
from src.tools.exceptions import ToolInputValidationError


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("10 + 20", 30),
        ("10 * 5", 50),
        ("100 / 4", 25),
        ("2 ** 3", 8),
        ("(10 + 5) * 2", 30),
        ("10 % 3", 1),
        ("10 // 3", 3),
        ("-5 + 10", 5),
    ],
)
async def test_calculator(expression, expected):
    tool = SafeCalculatorTool()

    result = await tool.execute(
        {"expression": expression}
    )

    assert result["result"] == expected


@pytest.mark.asyncio
async def test_calculator_rejects_code_execution():
    tool = SafeCalculatorTool()

    with pytest.raises(ToolInputValidationError):
        await tool.execute(
            {"expression": "__import__('os').system('whoami')"}
        )


@pytest.mark.asyncio
async def test_calculator_rejects_division_by_zero():
    tool = SafeCalculatorTool()

    with pytest.raises(ToolInputValidationError):
        await tool.execute(
            {"expression": "10 / 0"}
        )


@pytest.mark.asyncio
async def test_calculator_rejects_oversized_expression():
    tool = SafeCalculatorTool()

    with pytest.raises(ToolInputValidationError):
        await tool.execute(
            {"expression": "2 ** 100"}
        )


@pytest.mark.asyncio
async def test_datetime_tool():
    tool = DateTimeTool()

    result = await tool.execute(
        {"timezone_name": "Asia/Kolkata"}
    )

    assert result["timezone"] == "Asia/Kolkata"
    assert result["date"]
    assert result["time"]


@pytest.mark.asyncio
async def test_datetime_rejects_unknown_timezone():
    tool = DateTimeTool()

    with pytest.raises(ToolInputValidationError):
        await tool.execute(
            {"timezone_name": "Invalid/Timezone"}
        )


@pytest.mark.asyncio
async def test_text_analysis():
    tool = TextAnalysisTool()

    result = await tool.execute(
        {
            "text": (
                "AI is useful. AI improves productivity."
            )
        }
    )

    assert result["word_count"] == 6
    assert result["sentence_count"] == 2
    assert result["unique_word_count"] == 5
    assert result["most_frequent_words"][0] == {
        "word": "ai",
        "count": 2,
    }
