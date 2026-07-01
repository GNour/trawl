---
title: "Lesson 0003 - Modules, Packages, And Imports"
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

# Lesson 0003 - Modules, Packages, And Imports

## What Is The Concept?

A **module** is one `.py` file (`errors.py`, `config.py`, ...). A **package** is a directory of
modules with an `__init__.py` (`trawl/`, `trawl/providers/`). `import` pulls names from one module
into another. By the end of Slice 1, `trawl` has a real, deliberate **import graph**:

```text
models.py     <- no trawl imports (the foundation)
errors.py     <- no trawl imports
providers/base.py  <- models
config.py     <- errors
routing.py    <- no trawl imports
executor.py   <- errors
engine.py     <- config, executor, providers, routing
cli.py        <- config, engine  (+ mcp_server, but only inside one function)
mcp_server.py <- config, engine
```

## Why Do We Need It In `trawl`?

The shape of this graph *is* the architecture. Nothing imports `cli.py` or `mcp_server.py` except
each other-ish — they're thin surfaces sitting on top of `engine.py`, which is the one place
config, routing, and execution meet. `models.py` and `errors.py` sit at the bottom, imported by
almost everything, importing nothing themselves — that's what makes them safe to share everywhere
without creating circular imports.

## What Syntax Did We Use?

```python
# top of cli.py — normal, eager imports
from trawl.config import default_config_path, load_config
from trawl.engine import Engine
```

```python
# inside cli.py's mcp() command — deliberately NOT at the top of the file
@app.command()
def mcp():
    from trawl.mcp_server import run_stdio

    run_stdio()
```

That second one is a **lazy import** — done inside a function body instead of at module load time.
Reason: `trawl.mcp_server` imports the `mcp` package (`FastMCP`), which pulls in `starlette`,
`uvicorn`, and friends. Someone running `trawl search "..."` never touches the MCP server, so there
is no reason to pay the cost of importing and initializing all of that on every single CLI
invocation — it only happens if `trawl mcp` is the actual command being run.

## What Mistake Should We Avoid?

- Reaching for a lazy import as a first instinct "just in case it's slow." It's a deliberate
  trade-off (faster startup for commands that don't need it, vs. import errors surfacing later
  than usual) — used here specifically because `mcp_server`'s dependencies are heavier and
  optional-in-practice for most CLI usage, not as a general habit.
- Creating a circular import by having a "bottom" module (`models.py`, `errors.py`) import
  something from a "top" module (`engine.py`, `cli.py`). If you ever feel the urge to do that,
  it's usually a sign the shared piece of logic belongs in the bottom module instead.

## How Can I Practice It?

- Draw the import graph above from memory, then check it against the actual `import` lines in each
  file.
- Try temporarily moving the `mcp_server` import in `cli.py`'s `mcp()` command to the top of the
  file, then run `trawl search` (something unrelated to MCP) and see whether it still works exactly
  the same, just slightly slower to start — confirming the lazy import was an optimization, not a
  correctness requirement. Revert afterward.

---
[[learning-path/python/lessons/README|Lessons]]
