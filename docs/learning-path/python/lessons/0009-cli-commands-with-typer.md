---
title: "Lesson 0009 - CLI Commands With typer"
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

# Lesson 0009 - CLI Commands With typer

## What Is The Concept?

`typer` turns plain Python functions into command-line commands, using type hints to define what
arguments/options each command takes — no manual `argparse` setup. `@app.command()` registers a
function as a CLI subcommand; its parameters become CLI arguments and options automatically.

## Why Do We Need It In `trawl`?

The CLI is one of three surfaces (CLI, MCP, and — from `trawl.cli` calling `trawl.engine` directly —
any Python code that imports `trawl`) sitting on top of the *same* `Engine`. `cli.py` itself
contains almost no logic: each command builds an `Engine`, calls one method on it, and prints the
result. All the actual behavior (routing, fallback, config) lives in `engine.py` and below, so it's
tested once there rather than being re-tested through CLI parsing every time.

## What Syntax Did We Use?

```python
app = typer.Typer(no_args_is_help=True)


@app.command()
def search(query: str, max_results: int = 5, provider: str | None = None):
    response = _engine().search(query, max_results=max_results, provider=provider)
    typer.echo(response.model_dump_json(indent=2))
```

- `query: str` (no default) becomes a **required positional argument**:
  `trawl search "some query"`.
- `max_results: int = 5` becomes an **optional flag** with a default: `--max-results 10`.
- `provider: str | None = None` becomes an optional flag that's `None` unless passed:
  `--provider exa`.
- `response.model_dump_json(indent=2)` — pydantic's method for serializing a model straight to a
  formatted JSON string, used here so CLI output is both human-readable and easy to pipe into
  another tool (`jq`, etc.).
- `typer.testing.CliRunner` (used in `tests/test_cli.py`) lets you invoke a typer command in a test
  exactly like a real terminal invocation (`runner.invoke(app, ["init"])`) and inspect
  `result.exit_code` / `result.output`, without spawning a real subprocess.

## What Mistake Should We Avoid?

- Putting real logic (routing, error handling, formatting decisions beyond "print JSON") directly
  inside a `@app.command()` function. It's tempting because it's quick, but it means that logic can
  only be tested by driving the CLI, and the MCP server (which needs the *same* behavior) would
  have to duplicate it. Keep commands thin; put behavior in `Engine`.
- Forgetting that a CLI test failure can come from the *environment*, not your code — the
  `DEFAULT_CONFIG_PATH` bug fixed in this same task (see
  [[learning-path/python/lessons/0006-config-loading|Lesson 0006]]) looked, at first glance, like a
  broken `init` command, but was actually a module-import-timing bug one layer down.

## How Can I Practice It?

- Run `trawl --help`, then `trawl search --help` — compare what `typer` generated automatically
  against the function signature in `cli.py`.
- Add a throwaway `@app.command()` with a `bool` parameter (e.g. `verbose: bool = False`) and run
  `--help` again to see how typer represents a boolean flag.

---
[[learning-path/python/lessons/README|Lessons]]
