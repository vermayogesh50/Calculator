"""Tests for the safe expression evaluator."""

import math

import pytest

from calculator.engine import CalculationError, evaluate_expression


def test_arithmetic_operations() -> None:
    """Evaluate the standard arithmetic operators."""
    assert evaluate_expression("8 + 4 - 3 * 2 / 3") == 10.0


def test_operator_precedence() -> None:
    """Apply multiplication before addition."""
    assert evaluate_expression("2 + 3 * 4") == 14.0


def test_parentheses_override_precedence() -> None:
    """Evaluate nested parentheses in the expected order."""
    assert evaluate_expression("(2 + 3) * (4 - 1)") == 15.0


def test_scientific_functions_and_constants() -> None:
    """Evaluate scientific functions and named constants."""
    assert evaluate_expression("sin(30) + cos(60)", "degrees") == pytest.approx(1.0)
    assert evaluate_expression("sqrt(81) + log(100) + ln(e)") == pytest.approx(12.0)
    assert evaluate_expression("pi") == pytest.approx(math.pi)


def test_factorial_and_power() -> None:
    """Evaluate factorial and exponentiation expressions."""
    assert evaluate_expression("factorial(5) + 2 ** 3") == 128.0


@pytest.mark.parametrize(
    "expression",
    ["1 / 0", "sqrt(-1)", "log(0)", "ln(-2)", "factorial(-1)"],
)
def test_math_errors_are_friendly(expression: str) -> None:
    """Reject division-by-zero and scientific domain errors."""
    with pytest.raises(CalculationError):
        evaluate_expression(expression)


@pytest.mark.parametrize("expression", ["", "2 +", "__import__('os')", "x + 1"])
def test_invalid_or_unsafe_input_is_rejected(expression: str) -> None:
    """Reject malformed syntax and names outside the evaluator whitelist."""
    with pytest.raises(CalculationError):
        evaluate_expression(expression)


def test_large_results_are_rejected() -> None:
    """Stop non-finite literals and oversized powers from escaping limits."""
    with pytest.raises(CalculationError):
        evaluate_expression("1e309")
    with pytest.raises(CalculationError):
        evaluate_expression("10 ** 400")
    with pytest.raises(CalculationError):
        evaluate_expression("(-1) ** 0.5")


def test_modulo_and_attribute_access_are_not_supported() -> None:
    """Reject AST operators and attribute access not exposed by the UI."""
    with pytest.raises(CalculationError):
        evaluate_expression("7 % 2")
    with pytest.raises(CalculationError):
        evaluate_expression("pi.real")