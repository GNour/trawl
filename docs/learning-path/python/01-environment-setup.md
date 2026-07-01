---
title: "Environment Setup"
tags:
  - type/doc
  - status/todo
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

## Tools We Expect To Use

| Tool | Why It Matters |
|---|---|
| Python 3.11+ | Runtime for the `trawl` package. |
| `venv` | Creates an isolated project environment. |
| `pip` | Installs Python packages. |
| `pytest` | Runs tests. |
| `hatchling` | Builds the package from `pyproject.toml`. |
| `typer` | Builds the CLI. |
| `pydantic` | Defines validated data models. |
| `httpx` | Calls provider APIs later. |
| `mcp` | Exposes `trawl` to AI agents over MCP. |

## Commands

These commands will be filled in and explained during the setup session.

```powershell
py --version
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
pytest
```

## Concepts To Learn

- What a Python interpreter is.
- What a virtual environment is.
- Why dependencies should be isolated per project.
- Why `python -m pip` is usually clearer than running `pip` directly.
- What editable installs do.
- How tests fit into the development loop.

## Notes

Add notes here during the first setup session.

---
[[learning-path/python/README|Python learning path]]
