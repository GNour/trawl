---
title: "Lesson 0001 - Python Project Scaffold"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/tooling
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0001 - Python Project Scaffold

## What Is The Concept?

A Python **package** is just a directory that Python can import code from. The minimum needed is
one file, `__init__.py`, inside that directory. Everything else around it — `pyproject.toml`,
a virtual environment, a `tests/` folder — exists to make that package installable, isolated, and
testable.

`trawl` uses the **src layout**: the real package lives at `src/trawl/`, not at the repo root.
This is a deliberate, common convention — it stops your tests from accidentally importing the
package straight from the working directory (which can hide real packaging bugs) and forces you to
install the package first, the same way a real user would.

## Why Do We Need It In `trawl`?

Every later task (models, config, routing, CLI, MCP) is a new file inside `src/trawl/`. None of it
works without:

- `pyproject.toml` telling Python's tooling what the package is called, what it depends on, and
  how to build it.
- A **virtual environment** (`.venv/`) so `trawl`'s dependencies (pydantic, httpx, typer, mcp...)
  don't collide with anything else installed on the machine.
- An **editable install** (`pip install -e .`) so code changes in `src/trawl/` are picked up
  immediately without reinstalling.

## What Syntax / Commands Did We Use?

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "trawl"
version = "0.0.1"
dependencies = ["httpx>=0.27", "mcp>=1.2", "pydantic>=2.5", "typer>=0.12"]

[project.optional-dependencies]
dev = ["pytest>=8", "pytest-mock>=3.14", "respx>=0.21", "ruff>=0.8"]

[tool.hatch.build.targets.wheel]
packages = ["src/trawl"]
```

```python
# src/trawl/__init__.py
__version__ = "0.0.1"
```

```python
# tests/test_smoke.py
import trawl


def test_package_has_version():
    assert isinstance(trawl.__version__, str)
    assert trawl.__version__
```

Environment setup, using `uv` instead of the stdlib `venv`/`pip` (see [[learning-path/python/01-environment-setup|Environment Setup]] for why):

```powershell
uv venv --python 3.13
uv pip install -e ".[dev]"
.venv\Scripts\python -m pytest tests/test_smoke.py -v
```

## What Mistake Should We Avoid?

- `pyproject.toml` declares `readme = "README.md"`. `hatchling` (the build backend) refuses to
  build the package if that file doesn't exist — even for an editable/dev install. We hit this
  directly: the first `uv pip install -e ".[dev]"` failed with `OSError: Readme file does not
  exist`. A one-line placeholder `README.md` at the repo root fixed it.
- Don't skip the virtual environment "just for a quick test." Without it, `pip install` would
  affect the system-wide (or Windows Store) Python installation shared by other tools.

## How Can I Practice It?

- Delete `.venv/`, recreate it, and reinstall from scratch without looking at this note.
- Break `pyproject.toml` on purpose (typo a dependency name) and read the resulting error.
- Explain out loud why `tests/test_smoke.py` fails with `ModuleNotFoundError` if you run it
  *before* `pip install -e .`, even though `src/trawl/__init__.py` already exists on disk.

## Note On This Session

This particular scaffold (this lesson) was set up with guidance rather than typed test-first,
because it's tooling/config rather than project logic — there's nothing to "get wrong" in a
`pyproject.toml` boilerplate block that teaches you Python. Starting with
[MVP 1 Slice 1 Task 2 - Canonical Models](../../../plans/mvp-1/0001-core-engine-cli-mcp.md), the
red → green TDD loop is yours to run: write the failing test, watch it fail, write the smallest
implementation, watch it pass.

---
[[learning-path/python/lessons/README|Lessons]]
