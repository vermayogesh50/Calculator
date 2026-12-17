# Calculator

A responsive Streamlit calculator with standard and scientific modes, a safe expression parser, calculation history, and memory keys.

## Features

- Standard arithmetic, percentage, sign toggle, clear, backspace, and equals
- Scientific functions, constants, powers, factorial, and degree/radian selection
- AST-based expression evaluation with a strict operator and function whitelist; Python `eval()` is not used
- Live result preview and an expression input that submits with Enter
- Session-based calculation history and MC, MR, M+, and M− memory controls
- Light and dark themes, configurable decimal precision, and responsive layout
- Friendly inline errors for invalid syntax, division by zero, and mathematical domain errors

## Setup

Python 3.10 or newer is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows, activate the environment with `.venv\Scripts\activate`.

## Run

```bash
streamlit run app.py
```

## Tests

```bash
pytest
```

## Screenshots

_Screenshot placeholder: add a light-theme calculator screenshot here._

_Screenshot placeholder: add a dark scientific-mode screenshot here._