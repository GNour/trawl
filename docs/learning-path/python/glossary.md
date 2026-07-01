---
title: "Python Glossary"
tags:
  - type/doc
  - status/in-progress
  - topic/python
  - topic/tooling
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Python Glossary

Short definitions for terms encountered while building `trawl`.

| Term                | Meaning                                                         |
| ------------------- | --------------------------------------------------------------- |
| package             | A directory of Python code that can be imported and reused.     |
| module              | A single Python file, usually ending in `.py`.                  |
| import              | A statement that loads code from another module or package.     |
| virtual environment | A local isolated Python environment for one project.            |
| dependency          | External code installed so the project can use it.              |
| test                | Code that checks whether project code behaves as expected.      |
| CLI                 | Command-line interface; a program used from the terminal.       |
| MCP                 | Model Context Protocol; a way to expose tools to AI agents.     |
| adapter             | Code that wraps an external provider behind a common interface. |
| interface           | A shared contract that different implementations follow.        |
| build backend       | The tool (`hatchling` for `trawl`) that turns `pyproject.toml` + source into an installable package. |
| editable install    | Installing a package so it's importable while still pointing at the live source directory (`pip install -e .`); code edits apply without reinstalling. |
| `uv`                | A fast all-in-one tool for virtual environments and dependency installation; replaces separate `venv` + `pip` commands. |
| linter              | A tool that flags likely bugs or style problems without changing your code (`ruff check`). |
| formatter           | A tool that rewrites code into a consistent style (`ruff format`). |
| `src/` layout       | Putting the real package under `src/<name>/` instead of the repo root, so tests import the *installed* package, not a local file by accident. |

Add terms as soon as they appear in the project.

---
[[learning-path/python/README|Python learning path]]
