---
title: "Python Learning Path"
tags:
  - type/learning-path
  - status/in-progress
  - topic/python
  - topic/backend
  - topic/open-source
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Python Learning Path

This directory tracks the Python concepts, tools, syntax, and project habits learned while
building the open-source `trawl` MVP.

The goal is not to learn Python in isolation. The goal is to learn Python by building the real
project step by step:

1. Write a small test.
2. Understand why the test exists.
3. Write the smallest useful code.
4. Run the code.
5. Record what was learned.
6. Repeat.

## How To Use This Learning Path

For every implementation session, update the learning path with:

- what we built,
- what Python concept was introduced,
- the syntax used,
- why the concept matters in `trawl`,
- commands that were run,
- mistakes or confusing parts,
- revision prompts for later.

This should become your personal project-backed Python notebook.

## Learning Map

| Area      | File                                          | Purpose                 |                                                                 |
| --------- | --------------------------------------------- | ----------------------- | --------------------------------------------------------------- |
| Progress  | [[learning-path/python/00-progress]]          | 00-progress.md          | Session log and learning checkpoints.                           |
| Setup     | [[learning-path/python/01-environment-setup]] | 01-environment-setup.md | Python, virtual environment, package tools, and local commands. |
| Lessons   | [[learning-path/python/lessons/README]]       | lessons/README.md       | Numbered concept notes written as we encounter them.            |
| Glossary  | [[learning-path/python/glossary]]             | glossary.md             | Short definitions for Python and tooling terms.                 |
| Exercises | [[learning-path/python/exercises/README]]     | exercises/README.md     | Small practice tasks tied to the project.                       |
| Questions | [[learning-path/python/questions]]            | questions.md            | Open questions, confusing points, and topics to revisit.        |

## Project Learning Order

This learning path follows the MVP 1 implementation order:

1. Project scaffold and package layout.
2. Tests with `pytest`.
3. Python modules and imports.
4. Data models with `pydantic`.
5. Custom errors and exception handling.
6. Config loading from TOML and environment variables.
7. Provider interfaces and classes.
8. Routing and fallback logic.
9. CLI commands with `typer`.
10. MCP server basics.
11. HTTP provider adapters with `httpx`.
12. Mocked tests with `pytest-mock` and `respx`.
13. Benchmark workload loading and report generation.

## Session Template

Use this template in [[learning-path/python/00-progress|00-progress.md]] after each mentoring session:

````markdown
## YYYY-MM-DD - Session Title

### Built

- ...

### Learned

- ...

### Syntax Introduced

```python
# code example
```

### Commands Run

```powershell
# command example
```

### Still Confusing

- ...

### Revision Prompts

- ...
````

## Source Plans

- [[plans/mvp-1/README|MVP 1 plan index]]
- [[plans/mvp-1/0001-core-engine-cli-mcp|MVP 1 Slice 1 - Core Engine + CLI + MCP]]
- [[report/open-source-mvp-product-spec|Open-source MVP product spec]]

---
[[docs/README|Docs index]]
