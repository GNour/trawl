---
title: "Python Learning Progress"
tags:
  - type/note
  - status/in-progress
  - topic/python
  - topic/backend
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Python Learning Progress

This file is the running log of what has been learned while building `trawl`.

Each entry should be short enough to revise later, but concrete enough to remind you what happened
without needing the chat transcript.

## Current Learning Goal

Set up the Python project scaffold for `trawl` and understand every file we create.

## Checkpoints

| Checkpoint | Status | Notes |
|---|---|---|
| Understand what a Python package is | Done | See [[learning-path/python/lessons/0001-python-project-scaffold\|Lesson 0001]]. |
| Understand `pyproject.toml` | Done | Build backend, dependencies, dev extras, `[tool.*]` config. |
| Create and activate a virtual environment | Done | Used `uv venv` instead of stdlib `venv`. |
| Run first `pytest` test | Done | `tests/test_smoke.py` passed after editable install. |
| Understand `src/` layout | Done | Package lives at `src/trawl/`, installed rather than imported directly. |
| Understand imports | In progress | Saw `import trawl` work only after editable install; deeper import mechanics come with Lesson 0003. |
| Understand `__init__.py` | Done | Holds `__version__`; makes the directory a real package. |

## Session Log

Add new sessions below this line.

---

## 2026-07-01 - Learning Path Scaffold

### Built

- Created the Python learning path under `docs/learning-path/python/`.
- Added places to track progress, setup, lessons, glossary terms, exercises, and questions.

### Learned

- Documentation can be structured like code: small files, clear ownership, and explicit indexes.
- The learning path will follow the actual MVP implementation order.

### Syntax Introduced

No Python syntax yet.

### Commands Run

No project setup commands yet.

### Still Confusing

- To be filled in during the first coding session.

### Revision Prompts

- What is the purpose of this learning path?
- Why should learning notes follow the project implementation order?

---

## 2026-07-01 - Project Scaffold + Dev Environment Setup

### Built

- Root `pyproject.toml` (build system, dependencies, dev extras, `ruff` config).
- `src/trawl/__init__.py` with `__version__`.
- `tests/test_smoke.py`, the first (passing) test.
- A `.venv` via `uv venv`, with the project installed editable (`uv pip install -e ".[dev]"`).
- `.vscode/settings.json`, `extensions.json`, `launch.json` for Python + Ruff + pytest in VS Code.
- Placeholder root `README.md` (required by `hatchling` before it will build anything).
- Extended `.gitignore` for `.pytest_cache/`, `.ruff_cache/`, `*.egg-info/`.

### Learned

- `hatchling` validates `pyproject.toml` fields (like `readme`) before it will build even an
  editable install — this is a real, common first-run error, not something specific to `trawl`.
- `uv` replaces three separate stdlib/pip steps (`venv` creation, `pip install`, dependency
  resolution) with one fast tool; see [[learning-path/python/01-environment-setup|Environment Setup]].
- VS Code needs to be told, per-project, which interpreter to use (`.venv/Scripts/python.exe`);
  otherwise it falls back to whatever Python is globally on PATH.
- Full details in [[learning-path/python/lessons/0001-python-project-scaffold|Lesson 0001]].

### Syntax Introduced

See [[learning-path/python/lessons/0001-python-project-scaffold|Lesson 0001]] for the actual
`pyproject.toml`, `__init__.py`, and test code.

### Commands Run

```powershell
uv venv --python 3.13
uv pip install -e ".[dev]"
.venv\Scripts\python -m pytest tests\test_smoke.py -v
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```

### Still Confusing

- Why `src/` layout specifically prevents accidental "works on my machine" import bugs — revisit
  once we deliberately try to break it.

### Revision Prompts

- Why does `pip install -e .` need to succeed before `import trawl` works, even though the file
  already exists on disk?
- What does `[tool.hatch.build.targets.wheel] packages = ["src/trawl"]` actually control?
- Why is a linter/formatter (`ruff`) part of "setting up the dev environment" rather than optional
  polish?

---
[[learning-path/python/README|Python learning path]]
