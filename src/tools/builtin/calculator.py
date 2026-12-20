
import ast
import math
import operator

from src.tools.base import BaseTool
from src.tools.exceptions import ToolInputValidationError
from src.tools.schemas import (
    CalculatorInput,
    ToolCategory,
)


class SafeCalculatorTool(BaseTool):
    tool_id = "calculator"
    name = "Safe Calculator"
    description = (
        "Calculate arithmetic expressions using numbers, "
        "parentheses, addition, subtraction, multiplication, "
        "division, modulo, floor division and exponentiation."
    )
    category = ToolCategory.COMPUTATION
    input_schema = CalculatorInput
    timeout_seconds = 3.0

    OPERATORS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    UNARY_OPERATORS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def _evaluate(self, node):
        if isinstance(node, ast.Expression):
            return self._evaluate(node.body)

        if isinstance(node, ast.Constant):
            if (
                isinstance(node.value, bool)
                or not isinstance(node.value, (int, float))
            ):
                raise ToolInputValidationError(
                    "Only numeric values are supported."
                )

            return self._validate_result(node.value)

        if isinstance(node, ast.BinOp):
            operation = self.OPERATORS.get(type(node.op))

            if operation is None:
                raise ToolInputValidationError(
                    "Unsupported arithmetic operator."
                )

            left = self._evaluate(node.left)
            right = self._evaluate(node.right)

            if isinstance(node.op, ast.Pow) and abs(right) > 10:
                raise ToolInputValidationError(
                    "Exponent magnitude cannot exceed 10."
                )

            if isinstance(node.op, ast.Pow) and abs(left) > 1000000:
                raise ToolInputValidationError(
                    "Base magnitude is too large."
                )

            if (
                isinstance(node.op, (ast.Mult, ast.Pow))
                and abs(left) > 10**12
            ):
                raise ToolInputValidationError(
                    "Operand magnitude is too large."
                )

            try:
                result = operation(left, right)
            except (ArithmeticError, OverflowError) as exc:
                raise ToolInputValidationError(
                    "Invalid arithmetic operation."
                ) from exc

            return self._validate_result(result)

        if isinstance(node, ast.UnaryOp):
            operation = self.UNARY_OPERATORS.get(type(node.op))

            if operation is None:
                raise ToolInputValidationError(
                    "Unsupported unary operator."
                )

            return self._validate_result(
                operation(self._evaluate(node.operand))
            )

        raise ToolInputValidationError(
            "Unsupported expression component."
        )

    @staticmethod
    def _validate_result(value):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or abs(value) > 10**100
        ):
            raise ToolInputValidationError(
                "Calculation result is outside allowed limits."
            )

        return value

    async def execute(self, arguments):
        validated = self.validate_arguments(arguments)
        expression = validated["expression"]

        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ToolInputValidationError(
                "Invalid arithmetic expression."
            ) from exc

        if sum(1 for _ in ast.walk(tree)) > 100:
            raise ToolInputValidationError(
                "Expression is too complex."
            )

        result = self._evaluate(tree)

        return {
            "expression": expression,
            "result": result,
        }
