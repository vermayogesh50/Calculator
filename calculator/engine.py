"""Safe arithmetic and scientific expression evaluation."""

from __future__ import annotations

import ast
import math
import operator
from collections.abc import Callable


class CalculationError(ValueError):
    """Raised when an expression is invalid or cannot be calculated."""


_MAX_EXPRESSION_LENGTH = 512
_MAX_AST_NODES = 128
_MAX_MAGNITUDE = 1e308
_BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def evaluate_expression(expression: str, angle_mode: str = "radians") -> float:
    """Evaluate a whitelisted arithmetic expression without executing Python."""
    if not isinstance(expression, str) or not expression.strip():
        raise CalculationError("Enter an expression to calculate.")
    if len(expression) > _MAX_EXPRESSION_LENGTH:
        raise CalculationError("That expression is too long to calculate.")
    if angle_mode not in {"degrees", "radians"}:
        raise CalculationError("Choose degrees or radians for trigonometry.")

    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as error:
        raise CalculationError("Check the expression and try again.") from error

    if sum(1 for _ in ast.walk(tree)) > _MAX_AST_NODES:
        raise CalculationError("That expression has too many parts.")

    functions: dict[str, Callable[[float], float]] = {
        "sin": lambda value: math.sin(math.radians(value) if angle_mode == "degrees" else value),
        "cos": lambda value: math.cos(math.radians(value) if angle_mode == "degrees" else value),
        "tan": lambda value: math.tan(math.radians(value) if angle_mode == "degrees" else value),
        "log": math.log10,
        "ln": math.log,
        "sqrt": math.sqrt,
        "factorial": _factorial,
    }
    constants = {"pi": math.pi, "e": math.e}

    try:
        result = _evaluate_node(tree.body, functions, constants)
    except CalculationError:
        raise
    except (ArithmeticError, OverflowError, ValueError) as error:
        raise CalculationError(_friendly_math_error(error)) from error

    return _checked_number(result)


def _evaluate_node(
    node: ast.AST,
    functions: dict[str, Callable[[float], float]],
    constants: dict[str, float],
) -> float:
    """Recursively evaluate one permitted AST node."""
    if isinstance(node, ast.Constant) and type(node.value) in {int, float}:
        return _checked_number(node.value)
    if isinstance(node, ast.Name) and node.id in constants:
        return constants[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left = _evaluate_node(node.left, functions, constants)
        right = _evaluate_node(node.right, functions, constants)
        if isinstance(node.op, ast.Div) and right == 0:
            raise CalculationError("Division by zero is not allowed.")
        if isinstance(node.op, ast.Pow):
            _check_power_size(left, right)
        return _checked_number(_BINARY_OPERATORS[type(node.op)](left, right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        value = _evaluate_node(node.operand, functions, constants)
        return _checked_number(_UNARY_OPERATORS[type(node.op)](value))
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in functions
        and len(node.args) == 1
        and not node.keywords
    ):
        value = _evaluate_node(node.args[0], functions, constants)
        return _checked_number(functions[node.func.id](value))
    raise CalculationError("That operation is not supported.")


def _factorial(value: float) -> int:
    """Return the factorial of a supported non-negative integer."""
    if not value.is_integer() or value < 0:
        raise CalculationError("Factorial needs a non-negative whole number.")
    if value > 170:
        raise CalculationError("Factorial is limited to 170 to avoid overflow.")
    return math.factorial(int(value))


def _check_power_size(base: float, exponent: float) -> None:
    """Reject powers whose result would exceed the supported numeric range."""
    if abs(exponent) > 10_000:
        raise CalculationError("That power is too large to calculate.")
    if base < 0 and not exponent.is_integer():
        raise CalculationError("That power is outside the real-number domain.")
    if base == 0 and exponent < 0:
        raise CalculationError("Zero cannot be raised to a negative power.")
    if abs(base) > 1 and exponent > 0:
        if math.log10(abs(base)) * exponent > 308:
            raise CalculationError("That result is too large to display.")


def _checked_number(value: int | float) -> float:
    """Convert a numeric result to a finite float within calculator limits."""
    try:
        number = float(value)
    except OverflowError as error:
        raise CalculationError("That result is too large to display.") from error
    if not math.isfinite(number) or abs(number) > _MAX_MAGNITUDE:
        raise CalculationError("That result is too large to display.")
    return number


def _friendly_math_error(error: Exception) -> str:
    """Translate common math exceptions into concise calculator messages."""
    if isinstance(error, ZeroDivisionError):
        return "Division by zero is not allowed."
    if isinstance(error, OverflowError):
        return "That result is too large to display."
    if isinstance(error, ValueError):
        return "That value is outside the function's domain."
    return "That expression could not be calculated."