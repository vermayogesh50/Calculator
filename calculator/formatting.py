"""Number formatting helpers for calculator displays."""


def format_number(value: float | None, decimal_places: int = 8) -> str:
    """Format a number with grouping and trimmed, configurable precision."""
    if value is None:
        return "—"
    if not 0 <= decimal_places <= 15:
        raise ValueError("decimal_places must be between 0 and 15")
    rounded = round(value, decimal_places)
    if rounded == 0:
        rounded = 0.0
    formatted = f"{rounded:,.{decimal_places}f}"
    if decimal_places:
        formatted = formatted.rstrip("0").rstrip(".")
    return formatted