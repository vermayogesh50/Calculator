"""Pure helpers for calculator memory and calculation history."""

from typing import Literal


MemoryOperation = Literal["MC", "MR", "M+", "M−"]
HistoryEntry = dict[str, str | float]


def add_history(
    history: list[HistoryEntry], expression: str, result: float, limit: int = 50
) -> list[HistoryEntry]:
    """Return history with the latest calculation first and bounded in size."""
    if limit < 1:
        return []
    entry: HistoryEntry = {"expression": expression, "result": result}
    if history and history[0] == entry:
        return history[:limit]
    return [entry, *history][:limit]


def apply_memory_operation(
    memory: float, current_value: float, operation: MemoryOperation
) -> float:
    """Apply a memory key and return the updated or recalled memory value."""
    if operation == "MC":
        return 0.0
    if operation == "MR":
        return memory
    if operation == "M+":
        return memory + current_value
    if operation == "M−":
        return memory - current_value
    raise ValueError(f"Unsupported memory operation: {operation}")