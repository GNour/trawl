---
title: "Lesson 0004 - Data Models With pydantic"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/backend
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0004 - Data Models With pydantic

## What Is The Concept?

`pydantic.BaseModel` turns a plain class into one that **validates its own data at construction
time**. Give a subclass type-annotated attributes (`title: str`) and pydantic enforces them:
construct it with the wrong type and it raises `ValidationError` immediately, instead of letting
bad data flow silently into the rest of the program.

This is different from a plain `typing` hint. `typing` (stdlib) is annotation-only — tools like
Pylance read it, but nothing stops you at runtime from passing the wrong type into a plain class.
pydantic is the part that actually checks.

## Why Do We Need It In `trawl`?

Every provider (Firecrawl, Exa, ...) returns JSON shaped differently. `trawl.models` defines the
**canonical shape** — `SearchResult`, `SearchResponse`, `Document`, `RunMetadata` — that every
adapter normalizes its provider-specific response into. Callers of `trawl` (CLI, MCP, your own
code) only ever deal with one consistent, validated shape, regardless of which provider answered.

## What Syntax Did We Use?

```python
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


Capability = Literal["search", "scrape"]


class RunMetadata(BaseModel):
    provider: str
    capability: Capability
    latency_ms: int
    attempts: list[str] = Field(default_factory=list)
    fallbacks_attempted: list[str] = Field(default_factory=list)
    error: str | None = None
```

- `Literal["search", "scrape"]` restricts a field to being *exactly* one of those two strings —
  an inline alternative to defining a full `Enum` class for a two-value set.
- `Any` (used for `raw: dict[str, Any]`) means "opt out of type checking here" — used because a
  provider's raw JSON response shape isn't something `trawl` wants to commit to.
- `Field(default_factory=list)` instead of a plain `= []` default. A plain mutable default
  (`[]` or `{}`) is created **once**, when the class is defined, and shared across every instance
  that doesn't override it — mutate it on one instance and it leaks into every other instance that
  never set that field. `default_factory` calls a fresh `list()`/`dict()` per instance instead.
- `from __future__ import annotations` — a stdlib mechanism that stores type hints as plain
  strings instead of evaluating them immediately, which is what lets forward references (a class
  referencing itself, or something defined later in the file) work without manually quoting the
  type. Worth being honest: nothing in this file actually needs it — `trawl` targets Python 3.11+,
  where `list[str]` and `str | None` already work natively, and no model here is self-referencing.
  It's a defensive habit, not a requirement, in this specific file.

## What Mistake Should We Avoid?

- Importing something you don't use. The original reference plan imports `HttpUrl` from pydantic
  but every URL field is typed `str`, not `HttpUrl` — an unused import. With `ruff` wired into this
  project (see [Lesson 0001](0001-python-project-scaffold.md)), that gets caught immediately as an
  `F401` lint error. Left it out.
- Reaching for `Field(default=[])` instead of `Field(default_factory=list)` "because it looks
  simpler." It works right up until two instances share and mutate that list, which is a bug that
  only shows up later, far from where it was introduced.

## How Can I Practice It?

- In a scratch script, construct `RunMetadata(provider="x", capability="search", latency_ms=1)`
  twice, `.attempts.append("test")` on the first one only, and print both objects' `.attempts` —
  confirm they're independent lists.
- Now temporarily change `attempts: list[str] = Field(default_factory=list)` to
  `attempts: list[str] = []` and repeat the experiment above — watch the second instance's
  `.attempts` pick up the mutation from the first. Then revert it.
- Try constructing `SearchResult(title=123, url="x", provider="y")` (an `int` where `str` is
  expected) and read the `ValidationError` pydantic raises.

## Design Note: One File, Not One File Per Model

We kept all four models in a single `src/trawl/models.py` rather than a `models/` package with one
file per class. Reasoning: the models are tightly coupled (`SearchResponse` embeds `SearchResult`
and `RunMetadata`; `Document` embeds `RunMetadata`), so splitting them would mean each file
importing from the others — more boilerplate and a real risk of circular imports as this grows.
Four small classes also fit on one screen. The rest of the plan already splits by *responsibility*
(`models.py`, `config.py`, `errors.py`, `routing.py`, `executor.py`, `bench.py`), not by individual
class — that's the principle to keep following, not one-class-per-file.

---
[[learning-path/python/lessons/README|Lessons]]
