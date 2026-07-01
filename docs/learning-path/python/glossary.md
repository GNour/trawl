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
| type hint           | An annotation (e.g. `title: str`) describing expected shape; read by tools like Pylance but not enforced by plain Python at runtime on its own. |
| `pydantic`          | Third-party library that adds runtime validation on top of type hints via `BaseModel`. |
| `BaseModel`          | pydantic's base class; subclassing it turns type-annotated attributes into validated, enforced fields. |
| `ValidationError`   | The error `pydantic` raises when a value doesn't match a model field's declared type. |
| `Literal[...]`      | A `typing` construct restricting a field to one of a fixed set of exact values (e.g. `Literal["search", "scrape"]`). |
| mutable default argument | A classic Python bug: a mutable default (`[]`, `{}`) is created once at definition time and shared across every instance/call that doesn't override it. Avoided in pydantic with `Field(default_factory=list)`. |
| collection error    | A pytest failure that happens while *loading* a test file (e.g. a bad import), before any test function actually runs — distinct from a normal test failure inside a running test. |
| forward reference   | A type hint that refers to a class not yet fully defined (itself, or something later in the file); `from __future__ import annotations` makes this work without manually quoting the type. |
| exception hierarchy | A tree of custom exception classes (e.g. `TrawlError` -> `ProviderError`) so callers can catch broadly (`except TrawlError`) or specifically (`except ProviderError`). |
| `abc.ABC`           | Stdlib base class marking a class as abstract — meant to be subclassed, not instantiated directly. |
| `@abstractmethod`   | Decorator marking a method that every concrete subclass of an `ABC` must override; Python raises `TypeError` at instantiation if one is missing. |
| interface (informal)| In Python, usually an `ABC` with abstract methods describing a contract — `BaseAdapter` is trawl's provider interface. |
| class attribute     | A variable defined directly on a class body (e.g. `name: str` set as `name = "firecrawl"`), shared by all instances unless an instance overrides it. Contrast with an instance attribute (`self.api_key = ...`), which belongs to one object only. |
| set                 | A built-in collection of unique, unordered values; used for `capabilities = {"search", "scrape"}` since membership (`in`), not order or duplicates, is what matters. |
| fixture             | A pytest mechanism for injecting prepared state (a temp dir, a patched env var) into a test by naming it as a parameter; set up before the test, cleaned up after. |
| `tmp_path`          | Built-in pytest fixture providing a fresh, auto-deleted temporary directory per test. |
| `monkeypatch`       | Built-in pytest fixture for safely patching env vars/attributes for one test, auto-restored afterward. |
| `pytest.raises`     | Context manager asserting that code inside it raises a given exception type; fails the test if it doesn't. |
| `tomllib`           | Stdlib TOML parser (Python 3.11+, no extra dependency). `loads` parses a string; `load` reads from an open file. |
| `model_validate`    | pydantic v2 method to build and validate a model instance from a plain dict, as opposed to passing keyword arguments directly. |
| 12-factor config    | The pattern of keeping config (which env var holds a key) in the repo, and the actual secret value only in the environment, never committed. |
| `dict.get(k, default)` | Dict lookup that returns `default` instead of raising `KeyError` when `k` is missing. |
| list comprehension  | `[expr for x in iterable if cond]` — builds a new list inline; used throughout `routing.py`. |
| duck typing          | Python's "if it has the right method, it works" behavior — no `isinstance` check needed, unlike statically-typed languages. Test doubles rely on this. |
| test double          | A stand-in object (fake, stub, mock) used in tests instead of the real dependency; `FailingAdapter`/`GoodAdapter` are hand-written test doubles. |
| import graph         | The dependency structure formed by which modules import which others; a good one has no cycles and puts shared, dependency-free code (`models.py`, `errors.py`) at the bottom. |
| lazy import          | An `import` written inside a function body instead of at the top of the file, so the cost (and any heavy dependencies) is only paid if that function actually runs. Used for `mcp_server` in `cli.py`. |
| circular import      | Module A imports module B, which (directly or indirectly) imports module A — usually a sign shared logic belongs somewhere both can import from without looping back. |
| `typer`              | Third-party library that turns type-hinted Python functions into CLI commands/arguments/options automatically. |
| `CliRunner`          | typer/click's test helper for invoking a CLI command in-process (no real subprocess) and inspecting exit code/output. |
| `FastMCP`            | The `mcp` package's class for building an MCP server; `@mcp.tool()` registers a plain function as a tool callable by an MCP client. |
| stdio                | Standard input/output — the channel `trawl mcp` uses to talk to an MCP client, instead of a network port. |
| `httpx`              | Third-party HTTP client library; `httpx.post(url, json=..., timeout=...)` sends a request and returns a `Response` with `.status_code`/`.json()`/`.text`. |
| `respx`              | Test library that intercepts `httpx` requests inside a `@respx.mock`-decorated test and returns a fake response, so tests never hit the real network. |
| integration test      | A test that exercises a real external dependency (a live API, a real database) rather than a mock — slower and less deterministic than a unit test, but proves the mocked assumption is actually correct. |
| contract test         | A test that iterates every implementation of an interface (e.g. every entry in `ADAPTER_REGISTRY`) and checks a shared rule, instead of testing one implementation by name. |
| `set1 <= set2`        | Subset comparison for Python sets — true if every element of `set1` is also in `set2`. |
| `pytest.mark.skipif`  | Decorator that skips a test (reported as `SKIPPED`, not failed) when a given condition is true, with a human-readable `reason`. |
| `dict.setdefault(k, default)` | Returns the existing value for `k` if present; otherwise inserts and returns `default`. Chaining it builds nested grouping structures in one line. |
| tuple sort key        | Sorting by `key=lambda x: (a, b, c)` compares `a` first, `b` only to break ties on `a`, and so on; negate a numeric field to sort it descending while others stay ascending. |
| fail fast             | A design choice to raise an error immediately at the first sign of misconfiguration, rather than continuing with degraded/partial behavior. Trade-off: safer against silent misconfiguration, costlier for a workflow that didn't need the misconfigured part. |
| design trade-off       | A behavior that's working exactly as specified, with a real, known cost — distinct from a bug (behavior that violates what the code was supposed to do). Bugs get fixed directly; trade-offs get documented and left for a product decision. |
| graceful degradation   | Continuing with reduced functionality (e.g. skipping one misconfigured provider) instead of failing the whole operation — done *visibly* here (a warning per skip), not silently. |

Add terms as soon as they appear in the project.

---
[[learning-path/python/README|Python learning path]]
