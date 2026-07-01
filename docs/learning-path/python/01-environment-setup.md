---
title: "Environment Setup"
tags:
  - type/doc
  - status/evergreen
  - topic/python
  - topic/tooling
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Environment Setup

This note tracks the tools and commands used to prepare a local Python development environment for
`trawl`.

## Tools We Actually Use

| Tool | Why It Matters |
|---|---|
| Python 3.13 | Runtime for the `trawl` package (plan requires 3.11+). |
| [`uv`](https://docs.astral.sh/uv/) | One fast tool that replaces `venv` + `pip` + resolver. Already installed on this machine. |
| `pytest` | Runs tests. |
| `hatchling` | Builds the package from `pyproject.toml`. |
| `ruff` | Lints and formats Python (replaces separate linter + formatter tools). |
| `typer` | Builds the CLI. |
| `pydantic` | Defines validated data models. |
| `httpx` | Calls provider APIs later. |
| `mcp` | Exposes `trawl` to AI agents over MCP. |

We use `uv` instead of the stdlib `venv`/`pip` combo the base plan assumes. Same end result (an
isolated `.venv/` with the project installed editable) — `uv` just does dependency resolution and
installation faster and in fewer commands.

## Commands

```powershell
uv venv --python 3.13
uv pip install -e ".[dev]"
.venv\Scripts\python -m pytest -v
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format .
```

- `uv venv` creates `.venv/` using the given interpreter.
- `uv pip install -e ".[dev]"` installs `trawl` **editable** (code changes apply without
  reinstalling) plus the `dev` extras group (`pytest`, `pytest-mock`, `respx`, `ruff`) declared in
  `pyproject.toml`.
- There is no separate "activate" step needed for running commands — calling
  `.venv\Scripts\python.exe` directly targets the venv's interpreter. `Activate.ps1` is only for
  making a terminal session default to the venv for the rest of the session.

## VS Code Setup

Installed via `code --install-extension`:

- `ms-python.python` (core Python support, pulls in `debugpy`)
- `ms-python.vscode-pylance` (type checking / IntelliSense)
- `charliermarsh.ruff` (lint + format on save)

Configured in this repo's `.vscode/`:

- `settings.json` — points VS Code at `.venv/Scripts/python.exe`, enables `pytest` as the test
  runner, sets `ruff` as the default Python formatter with format-on-save.
- `extensions.json` — recommends the three extensions above to anyone who opens the workspace.
- `launch.json` — debug configurations for running the current file and for debugging tests
  through VS Code's Test Explorer.

If VS Code doesn't pick up the interpreter automatically, use
`Ctrl+Shift+P` → **Python: Select Interpreter** → choose `.venv\Scripts\python.exe`.

## Concepts To Learn

- What a Python interpreter is.
- What a virtual environment is, and why dependencies should be isolated per project.
- What editable installs do, and why `pyproject.toml`'s `readme` field must point at a real file
  before `hatchling` will build anything.
- How a linter (catches bugs/style issues) differs from a formatter (rewrites code style) — `ruff`
  does both.
- How tests fit into the development loop, and how VS Code's Test Explorer surfaces `pytest`.

## Notes

First real run hit one error: `uv pip install -e ".[dev]"` failed with
`OSError: Readme file does not exist: README.md` because `pyproject.toml` declares
`readme = "README.md"` but only `docs/README.md` existed. Fixed by adding a placeholder root
`README.md` (full quickstart content comes later, in
[MVP 1 Slice 4](../../plans/mvp-1/0004-open-source-launch-readiness.md)).

---
[[learning-path/python/README|Python learning path]]
