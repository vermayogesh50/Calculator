"""Streamlit entry point for the session-based calculator."""

from __future__ import annotations

import html
import re
from pathlib import Path

import streamlit as st

from calculator.engine import CalculationError, evaluate_expression
from calculator.formatting import format_number
from calculator.memory import add_history, apply_memory_operation


def _initialize_state() -> None:
    """Set default calculator values for a new Streamlit session."""
    defaults: dict[str, object] = {
        "expression": "",
        "result": 0.0,
        "history": [],
        "memory": 0.0,
        "theme": "Light",
        "mode": "Standard",
        "angle_mode": "Degrees",
        "precision": 8,
        "error": "",
        "typed_expression": "",
        "just_calculated": False,
        "mobile_theme": "Light",
        "mobile_mode": "Standard",
        "mobile_angle_mode": "Degrees",
        "mobile_precision": 8,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _sync_mobile_preferences() -> None:
    """Keep mobile-only controls aligned with the sidebar state."""
    for preference in ("theme", "mode", "angle_mode", "precision"):
        st.session_state[f"mobile_{preference}"] = st.session_state[preference]


def _update_preference_from_mobile(preference: str) -> None:
    """Copy a changed mobile preference into the shared session state."""
    st.session_state[preference] = st.session_state[f"mobile_{preference}"]
    if preference == "angle_mode":
        st.session_state["error"] = ""
        _refresh_preview()


def _refresh_preview() -> None:
    """Update the live result from the current expression when it is valid."""
    expression = str(st.session_state["expression"])
    if not expression.strip():
        st.session_state["result"] = 0.0
        return
    try:
        st.session_state["result"] = evaluate_expression(
            expression, str(st.session_state["angle_mode"]).lower()
        )
    except CalculationError:
        st.session_state["result"] = None


def _normalize_expression(expression: str) -> str:
    """Translate familiar calculator symbols into parser syntax."""
    normalized = expression.replace("×", "*").replace("÷", "/").replace("−", "-")
    normalized = normalized.replace("π", "pi").replace("^", "**")
    return normalized


def _submit_typed_expression() -> None:
    """Calculate an expression submitted through the text input."""
    expression = _normalize_expression(str(st.session_state["typed_expression"]).strip())
    st.session_state["error"] = ""
    if not expression:
        st.session_state["error"] = "Enter an expression to calculate."
        return
    try:
        result = evaluate_expression(expression, str(st.session_state["angle_mode"]).lower())
    except CalculationError as error:
        st.session_state["error"] = str(error)
        st.session_state["result"] = None
        return
    st.session_state["expression"] = expression
    st.session_state["result"] = result
    st.session_state["history"] = add_history(
        st.session_state["history"], expression, result
    )
    st.session_state["just_calculated"] = True


def _clear_entry(expression: str) -> str:
    """Remove the current numeric, named, or parenthesized entry."""
    if not expression:
        return ""
    if expression.endswith(")"):
        depth = 0
        for index in range(len(expression) - 1, -1, -1):
            if expression[index] == ")":
                depth += 1
            elif expression[index] == "(":
                depth -= 1
                if depth == 0:
                    start = index
                    while start > 0 and expression[start - 1].isalpha():
                        start -= 1
                    return expression[:start]
    match = re.search(
        r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$|[A-Za-z_]+$", expression
    )
    if match:
        return expression[: match.start()]
    if expression.endswith("**"):
        return expression[:-2]
    return expression[:-1]


def _append_token(expression: str, token: str) -> str:
    """Append a token, inserting multiplication before adjacent values."""
    if token in {"pi", "e", "(", "sin(", "cos(", "tan(", "log(", "ln(", "sqrt("}:
        if expression.endswith(")") or re.search(r"(?:\d|pi|e)$", expression):
            expression += "*"
    elif token.isdigit() or token == ".":
        if expression.endswith(")") or re.search(r"(?:pi|e)$", expression):
            expression += "*"
    return expression + token


def _handle_key(key: str) -> None:
    """Apply one calculator key and refresh the live preview."""
    expression = str(st.session_state["expression"])
    st.session_state["error"] = ""
    result_operations = {
        "+", "−", "×", "÷", "xʸ", "x²", "%", "±", "n!", "√",
        "sin", "cos", "tan", "log", "ln",
    }
    if st.session_state["just_calculated"] and key in result_operations:
        result = st.session_state["result"]
        if result is not None:
            expression = format_number(result, int(st.session_state["precision"]))
            st.session_state["expression"] = expression
            st.session_state["just_calculated"] = False
    if key == "AC":
        st.session_state["expression"] = ""
        st.session_state["result"] = 0.0
        st.session_state["typed_expression"] = ""
        st.session_state["just_calculated"] = False
        return
    if key == "C":
        st.session_state["expression"] = _clear_entry(expression)
    elif key == "⌫":
        st.session_state["expression"] = (
            expression[:-2] if expression.endswith("**") else expression[:-1]
        )
    elif key == "=":
        if not expression.strip():
            st.session_state["error"] = "Enter an expression to calculate."
            return
        try:
            result = evaluate_expression(
                expression, str(st.session_state["angle_mode"]).lower()
            )
        except CalculationError as error:
            st.session_state["error"] = str(error)
            st.session_state["result"] = None
            return
        st.session_state["result"] = result
        st.session_state["history"] = add_history(
            st.session_state["history"], expression, result
        )
        st.session_state["just_calculated"] = True
        return
    elif key == "±":
        if expression:
            if expression.startswith("-(") and expression.endswith(")"):
                st.session_state["expression"] = expression[2:-1]
            else:
                st.session_state["expression"] = f"-({expression})"
    elif key == "%":
        if expression and expression[-1] not in "+-*/(":
            st.session_state["expression"] = expression + "/100"
    elif key == "x²":
        if expression:
            st.session_state["expression"] = f"({expression})**2"
    elif key == "xʸ":
        if expression:
            st.session_state["expression"] = expression + "**"
    elif key == "n!":
        if expression:
            st.session_state["expression"] = f"factorial({expression})"
    elif key in {"√", "sin", "cos", "tan", "log", "ln"}:
        function_name = {"√": "sqrt"}.get(key, key)
        if expression and expression[-1] not in "+-*/(":
            st.session_state["expression"] = f"{function_name}({expression})"
        else:
            st.session_state["expression"] = f"{expression}{function_name}("
    else:
        token_map = {
            "×": "*",
            "÷": "/",
            "−": "-",
            "π": "pi",
        }
        token = token_map.get(key, key)
        if token == ".":
            if st.session_state["just_calculated"]:
                st.session_state["expression"] = "0."
                st.session_state["just_calculated"] = False
                _refresh_preview()
                return
            current_number = re.split(r"[+\-*/()]", expression)[-1]
            if "." in current_number:
                return
            if not current_number or expression.endswith(("+", "-", "*", "/", "(")):
                token = "0."
        operators = {"+", "-", "*", "/", "**"}
        if token in operators and (
            not expression or expression.endswith(("+", "-", "*", "/", "("))
        ):
            if token == "-" and (not expression or expression.endswith("(")):
                st.session_state["expression"] = expression + token
            else:
                return
        elif st.session_state["just_calculated"] and (token.isdigit() or token in {".", "0."}):
            st.session_state["expression"] = "0." if token in {".", "0."} else token
        else:
            st.session_state["expression"] = _append_token(expression, token)

    st.session_state["just_calculated"] = False
    _refresh_preview()


def _memory_action(operation: str) -> None:
    """Apply a memory key using the current preview value."""
    current_result = st.session_state["result"]
    if current_result is None:
        current_result = 0.0
    st.session_state["memory"] = apply_memory_operation(
        float(st.session_state["memory"]), float(current_result), operation
    )
    if operation == "MR":
        recalled = float(st.session_state["memory"])
        st.session_state["expression"] = format_number(
            recalled, int(st.session_state["precision"])
        )
        st.session_state["result"] = recalled
        st.session_state["error"] = ""
        st.session_state["just_calculated"] = False


def _reuse_history(expression: str, result: float) -> None:
    """Restore a selected history calculation to the display."""
    st.session_state["expression"] = expression
    st.session_state["result"] = result
    st.session_state["error"] = ""
    st.session_state["just_calculated"] = False


def _clear_history() -> None:
    """Remove all saved calculations from the current session."""
    st.session_state["history"] = []


def _render_key(label: str) -> None:
    """Render a uniquely keyed calculator button."""
    key_map = {
        "AC": "clear_all",
        "C": "clear",
        "⌫": "backspace",
        "+": "add",
        "−": "subtract",
        "×": "multiply",
        "÷": "divide",
        "=": "equals",
        "%": "percent",
        "xʸ": "power",
        "x²": "square",
        "√": "scientific_root",
        "π": "constant_pi",
        "e": "constant_e",
    }
    scientific_keys = {"sin", "cos", "tan", "log", "ln", "n!"}
    key = key_map.get(
        label,
        f"scientific_{label}" if label in scientific_keys else label,
    )
    st.button(
        label,
        key=f"key_{key}",
        width="stretch",
        on_click=_handle_key,
        args=(label,),
    )


def _theme_styles(theme: str) -> str:
    """Load shared CSS and override its variables for the selected theme."""
    css_path = Path(__file__).parent / "styles" / "theme.css"
    css = css_path.read_text(encoding="utf-8")
    palettes = {
        "Light": {
            "page-bg": "#edf2ef",
            "card-bg": "#fbfdfc",
            "display-bg": "#eef4f1",
            "text": "#192923",
            "muted": "#74837b",
            "line": "#dce5e0",
            "key-bg": "#f3f7f5",
            "key-hover": "#e6efea",
            "accent": "#176b58",
            "accent-soft": "#dcefe8",
            "danger": "#b94d3b",
            "danger-soft": "#f8e9e5",
            "equal-start": "#ec784a",
            "equal-end": "#da5e3d",
            "shadow": "0 24px 70px rgba(32, 57, 46, 0.12), 0 3px 12px rgba(32, 57, 46, 0.05)",
        },
        "Dark": {
            "page-bg": "#101714",
            "card-bg": "#19221e",
            "display-bg": "#111915",
            "text": "#eef6f1",
            "muted": "#94a49a",
            "line": "#2d3a33",
            "key-bg": "#232f29",
            "key-hover": "#304239",
            "accent": "#4bd2a6",
            "accent-soft": "#213e34",
            "danger": "#ff9078",
            "danger-soft": "#442a27",
            "equal-start": "#f37b4c",
            "equal-end": "#dd593d",
            "shadow": "0 24px 70px rgba(0, 0, 0, 0.34), 0 3px 12px rgba(0, 0, 0, 0.16)",
        },
    }
    variables = ";".join(
        f"--{name}:{value}" for name, value in palettes[theme].items()
    )
    return f"<style>{css}\n.stApp{{{variables}}}</style>"


def main() -> None:
    """Render the calculator and session controls."""
    st.set_page_config(page_title="Calculator", page_icon="∑", layout="centered")
    _initialize_state()
    _sync_mobile_preferences()
    st.markdown(_theme_styles(str(st.session_state["theme"])), unsafe_allow_html=True)

    st.markdown('<div class="mobile-settings-title">Preferences</div>', unsafe_allow_html=True)
    st.radio(
        "Theme",
        ["Light", "Dark"],
        horizontal=True,
        key="mobile_theme",
        on_change=_update_preference_from_mobile,
        args=("theme",),
    )
    st.radio(
        "Mode",
        ["Standard", "Scientific"],
        horizontal=True,
        key="mobile_mode",
        on_change=_update_preference_from_mobile,
        args=("mode",),
    )
    if st.session_state["mode"] == "Scientific":
        st.radio(
            "Angle unit",
            ["Degrees", "Radians"],
            horizontal=True,
            key="mobile_angle_mode",
            on_change=_update_preference_from_mobile,
            args=("angle_mode",),
        )
    st.slider(
        "Decimal places",
        0,
        12,
        key="mobile_precision",
        on_change=_update_preference_from_mobile,
        args=("precision",),
    )

    with st.sidebar:
        st.markdown('<div class="sidebar-title">Preferences</div>', unsafe_allow_html=True)
        st.radio("Theme", ["Light", "Dark"], horizontal=True, key="theme")
        st.radio("Mode", ["Standard", "Scientific"], horizontal=True, key="mode")
        if st.session_state["mode"] == "Scientific":
            st.radio(
                "Angle unit",
                ["Degrees", "Radians"],
                horizontal=True,
                key="angle_mode",
                on_change=_refresh_preview,
            )
        st.slider("Decimal places", 0, 12, key="precision")

        st.markdown('<div class="sidebar-title">Calculation history</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sidebar-caption">Select an entry to restore it.</div>',
            unsafe_allow_html=True,
        )
        history = st.session_state["history"]
        if history:
            for index, item in enumerate(history):
                history_label = (
                    f"{item['expression']}  =  "
                    f"{format_number(float(item['result']), int(st.session_state['precision']))}"
                )
                st.button(
                    history_label,
                    key=f"history_{index}",
                    width="stretch",
                    on_click=_reuse_history,
                    args=(str(item["expression"]), float(item["result"])),
                )
            st.button("Clear history", key="clear_history", on_click=_clear_history)
        else:
            st.caption("No calculations yet.")

    with st.container(border=False, key="calculator_card"):
        st.markdown(
            '<div class="calculator-heading"><div class="calculator-brand">'
            '<div class="brand-mark">∑</div><div><div class="brand-title">Calculator</div>'
            f'<div class="brand-caption">{html.escape(str(st.session_state["mode"]).upper())} MODE</div>'
            '</div></div></div>',
            unsafe_allow_html=True,
        )
        expression = str(st.session_state["expression"])
        display_expression = expression.replace("**", "^").replace("*", "×").replace("/", "÷")
        display_expression = re.sub(r"\bpi\b", "π", display_expression)
        display_result = format_number(
            st.session_state["result"], int(st.session_state["precision"])
        )
        error = str(st.session_state["error"])
        error_markup = f'<div class="display-error">{html.escape(error)}</div>' if error else ""
        expression_markup = html.escape(display_expression) or "&nbsp;"
        st.markdown(
            '<div class="calculator-display">'
            f'<div class="display-expression">{expression_markup}</div>'
            f'<div class="display-result">{html.escape(display_result)}</div>{error_markup}</div>',
            unsafe_allow_html=True,
        )

        with st.form("expression_form", clear_on_submit=False, border=False):
            st.text_input(
                "Expression",
                key="typed_expression",
                placeholder="Type an expression, then press Enter",
                label_visibility="collapsed",
            )
            st.form_submit_button(
                "Calculate",
                key="submit_expression",
                width="stretch",
                on_click=_submit_typed_expression,
            )

        memory_columns = st.columns(4, gap="small")
        for index, label in enumerate(["MC", "MR", "M+", "M−"]):
            with memory_columns[index]:
                st.button(
                    label,
                    key=f"memory_{index}",
                    width="stretch",
                    on_click=_memory_action,
                    args=(label,),
                )

        if st.session_state["mode"] == "Scientific":
            rows = [
                ("sin", "cos", "tan", "log"),
                ("ln", "√", "x²", "xʸ"),
                ("π", "e", "(", ")"),
                ("n!", "%", "AC", "C"),
                ("⌫", "", "", ""),
                ("7", "8", "9", "÷"),
                ("4", "5", "6", "×"),
                ("1", "2", "3", "−"),
                ("±", "0", ".", "+"),
                ("", "", "", "="),
            ]
        else:
            rows = [
                ("AC", "C", "⌫", "%"),
                ("7", "8", "9", "÷"),
                ("4", "5", "6", "×"),
                ("1", "2", "3", "−"),
                ("±", "0", ".", "+"),
                ("", "", "", "="),
            ]

        for row in rows:
            columns = st.columns(4, gap="small")
            for column, label in zip(columns, row):
                if label:
                    with column:
                        _render_key(label)


if __name__ == "__main__":
    main()