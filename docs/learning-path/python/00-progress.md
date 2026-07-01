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

Implement MVP 1 (Slices 1-4) end to end, understanding every concept introduced along the way.
From this point on, implementation sessions are guided and documented rather than typed live —
review the code and the linked lessons afterward; the "Revision Prompts" in each session are the
self-check.

## Checkpoints

| Checkpoint | Status | Notes |
|---|---|---|
| Understand what a Python package is | Done | See [[learning-path/python/lessons/0001-python-project-scaffold\|Lesson 0001]]. |
| Understand `pyproject.toml` | Done | Build backend, dependencies, dev extras, `[tool.*]` config. |
| Create and activate a virtual environment | Done | Used `uv venv` instead of stdlib `venv`. |
| Run first `pytest` test | Done | `tests/test_smoke.py` passed after editable install. |
| Understand `src/` layout | Done | Package lives at `src/trawl/`, installed rather than imported directly. |
| Understand imports | Done | Used `from trawl.models import A, B, C` (submodule, multiple names); dedicated deep-dive still pending as [[learning-path/python/lessons/README\|Lesson 0003]]. |
| Understand `__init__.py` | Done | Holds `__version__`; makes the directory a real package. |
| Understand `pydantic` models | Done | See [[learning-path/python/lessons/0004-data-models-with-pydantic\|Lesson 0004]]. |
| Understand custom exceptions | Done | See [[learning-path/python/lessons/0005-exceptions-and-custom-errors\|Lesson 0005]]. |
| Understand `abc.ABC` / interfaces | Done | See [[learning-path/python/lessons/0007-classes-and-provider-interfaces\|Lesson 0007]]. |
| Understand pytest fixtures | Done | `tmp_path`, `monkeypatch`, `pytest.raises`; see [[learning-path/python/lessons/0002-tests-with-pytest\|Lesson 0002]]. |
| Understand config loading (`tomllib`) | Done | See [[learning-path/python/lessons/0006-config-loading\|Lesson 0006]]. |
| Understand routing/fallback logic | Done | See [[learning-path/python/lessons/0008-routing-and-fallback-logic\|Lesson 0008]]. |
| Understand the `trawl` import graph | Done | See [[learning-path/python/lessons/0003-modules-packages-and-imports\|Lesson 0003]]. |
| Understand CLI commands (`typer`) | Done | See [[learning-path/python/lessons/0009-cli-commands-with-typer\|Lesson 0009]]. |
| Understand MCP server basics | Done | See [[learning-path/python/lessons/0010-mcp-server-basics\|Lesson 0010]]. |
| MVP 1 Slice 1 complete | Done | Core engine + CLI + MCP, no cloud dependencies. |
| MVP 1 Slice 2 complete | Done | Firecrawl + Exa adapters, mocked and live tests. |
| MVP 1 Slice 3 complete | Done | Local benchmark + `trawl bench` CLI. |
| MVP 1 Slice 4 complete | Done | README, CONTRIBUTING, LICENSE, CI, launch verification. |
| **MVP 1 complete** | **Done** | All 4 slices shipped, tested, documented. |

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

## 2026-07-01 - Canonical Models (MVP 1 Slice 1 Task 2)

### Built

- `tests/test_models.py` (test-first): asserts `SearchResponse`/`Document` construct correctly and
  that mutable-default fields (`raw`, `fallbacks_attempted`) come back empty per-instance.
- `src/trawl/models.py`: `RunMetadata`, `SearchResult`, `SearchResponse`, `Document` as `pydantic`
  models.

### Learned

- Ran the red step first: importing `trawl.models` before the file existed produced a pytest
  **collection error** (`ModuleNotFoundError`), not a normal test failure — the difference being
  that a collection error happens before pytest can even load the test function, versus a failure
  happening once the test body actually runs and an `assert` doesn't hold.
- Asked and answered, in detail, what `from __future__ import annotations`, `typing`, and
  `pydantic` are each for, and why `pydantic.BaseModel` (runtime validation) is different from a
  plain `typing` hint (static-analysis only, not enforced by Python itself). Full writeup:
  [[learning-path/python/lessons/0004-data-models-with-pydantic|Lesson 0004]].
- Deliberately chose to keep all four models in one `models.py` rather than a `models/` directory
  with one file per class — reasoning captured in Lesson 0004's design note.
- Dropped the reference plan's unused `HttpUrl` import since every URL field is typed `str`; `ruff`
  would have flagged it as `F401`.

### Syntax Introduced

See [[learning-path/python/lessons/0004-data-models-with-pydantic|Lesson 0004]] for the full
`models.py` and test code.

### Commands Run

```powershell
.venv\Scripts\python -m pytest tests\test_models.py -v
.venv\Scripts\python -m ruff check .
```

### Still Confusing

- None outstanding — both open questions from this session (the `__future__` import's actual
  necessity here, and the file-per-model question) were resolved during the session itself.

### Revision Prompts

- Why does a plain `typing` annotation *not* stop bad data at runtime, but a `pydantic.BaseModel`
  field does?
- Construct two `RunMetadata` instances and explain, without looking it up, why mutating one's
  `.attempts` list does *not* affect the other.
- When would splitting `models.py` into a `models/` package actually become worth it?

---

## 2026-07-01 - Errors + Provider Interface (MVP 1 Slice 1 Task 3)

### Built

- `tests/test_errors.py`, then `src/trawl/errors.py`: `TrawlError`, `ConfigError`,
  `ProviderError` (with secret redaction), `AllProvidersFailed`.
- `src/trawl/providers/base.py`: `BaseAdapter` (an `abc.ABC` with abstract `search`/`scrape`).
- `src/trawl/providers/__init__.py`: empty `ADAPTER_REGISTRY` dict, to be filled by concrete
  adapters in the next slice.

### Learned

- A custom exception hierarchy (`TrawlError` as base) lets callers catch broadly or specifically;
  see [[learning-path/python/lessons/0005-exceptions-and-custom-errors|Lesson 0005]].
- `abc.ABC` + `@abstractmethod` turns "every adapter must implement `search`/`scrape`" into an
  enforced contract instead of a convention — instantiating an incomplete subclass raises
  `TypeError` immediately; see
  [[learning-path/python/lessons/0007-classes-and-provider-interfaces|Lesson 0007]].
- Our own `ruff` line-length rule (100 chars) flagged the reference plan's `ProviderError.__init__`
  signature as too long — first real example of the linter catching something in code we wrote
  ourselves, not copied verbatim. Fixed by wrapping the parameter list across multiple lines.

### Syntax Introduced

See Lessons 0005 and 0007 linked above.

### Commands Run

```powershell
.venv\Scripts\python -m pytest tests\test_errors.py -v
.venv\Scripts\python -m ruff check .
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Why does `except TrawlError:` catch both a `ConfigError` and a `ProviderError`?
- What actually happens, mechanically, if you try to instantiate `BaseAdapter("key")` directly?
- Why is `capabilities` typed as a `set[str]` rather than a `list[str]`?

---

## 2026-07-01 - Local Config Loader (MVP 1 Slice 1 Task 4)

### Built

- `tests/test_config.py` (test-first, first real use of `tmp_path` and `monkeypatch` fixtures).
- `src/trawl/config.py`: `ProviderConfig`, `RoutingConfig`, `TrawlConfig` (pydantic), `load_config`
  (reads + validates `trawl.toml` via stdlib `tomllib`), `resolve_api_key` (reads the actual secret
  from an environment variable named in config, never from the file itself).
- `examples/trawl.toml` — a sample config with Firecrawl + Exa enabled.

### Learned

- pytest fixtures (`tmp_path`, `monkeypatch`) let tests touch "the real filesystem" / "the real
  environment" safely and reversibly, instead of hand-rolling setup/teardown. Full writeup:
  [[learning-path/python/lessons/0002-tests-with-pytest|Lesson 0002]].
- `trawl.toml` never stores a secret value directly — only the *name* of the environment variable
  holding it (`api_key_env = "EXA_API_KEY"`). This is the standard "config in repo, secrets in
  environment" pattern.
- Found (didn't need to fix, but worth knowing) a subtle gotcha inherited from the plan:
  `DEFAULT_CONFIG_PATH = Path.cwd() / "trawl.toml"` is computed once, at import time, not per call
  — same family of bug as a mutable default argument. Detailed in
  [[learning-path/python/lessons/0006-config-loading|Lesson 0006]].

### Syntax Introduced

See Lessons 0002 and 0006 linked above.

### Commands Run

```powershell
.venv\Scripts\python -m pytest tests\test_config.py -v
.venv\Scripts\python -m ruff check .
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Why does `resolve_api_key` never read a value directly out of `trawl.toml`?
- What would break, concretely, if `trawl` became a long-running process that changed its working
  directory after import?
- What's the practical difference between `tomllib.loads` and `tomllib.load`?

---

## 2026-07-01 - Routing + Fallback Executor (MVP 1 Slice 1 Task 5)

### Built

- `tests/test_routing.py`, `src/trawl/routing.py`: `PriorityRouter.plan(...)` — filters providers
  by capability + enabled status, orders by preference, appends anything eligible-but-unordered.
- `tests/test_executor.py`, `src/trawl/executor.py`: `Executor.search`/`.scrape` — try each
  provider in the plan, catch `ProviderError` and fall back, raise `AllProvidersFailed` only after
  every attempt fails.

### Learned

- The fallback loop only catches the specific `ProviderError` type, on purpose — a real bug inside
  an adapter should crash loudly, not get silently treated as "provider unavailable."
  [[learning-path/python/lessons/0008-routing-and-fallback-logic|Lesson 0008]] has the full
  reasoning plus the `dict.get(key, default)` and list-comprehension syntax used in `plan()`.
- The test doubles (`FailingAdapter`, `GoodAdapter`) don't subclass `BaseAdapter` and don't need
  to — `Executor` just calls `.search()` on whatever's in the dict (duck typing). The `ABC` from
  Lesson 0007 only constrains things that actually inherit from it.
- pydantic models are mutable by default: the executor sets `response.metadata.attempts` *after*
  the adapter already returned the object.

### Syntax Introduced

See [[learning-path/python/lessons/0008-routing-and-fallback-logic|Lesson 0008]].

### Commands Run

```powershell
.venv\Scripts\python -m pytest tests\test_routing.py tests\test_executor.py -v
.venv\Scripts\python -m ruff check .
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Why does the fallback loop catch `ProviderError` specifically instead of `Exception`?
- Why do `FailingAdapter`/`GoodAdapter` work as adapters in tests without subclassing `BaseAdapter`?
- What does `capabilities.get(name, set())` protect against that `capabilities[name]` wouldn't?

---

## 2026-07-01 - Engine, CLI, MCP + A Real Bug (MVP 1 Slice 1 Task 6 - Slice 1 complete)

### Built

- `src/trawl/engine.py`: `Engine.from_config` wires config + adapter registry together;
  `.search`/`.scrape` build a routing plan and hand it to the `Executor`.
- `src/trawl/cli.py`: `typer` app with `init`, `search`, `scrape`, `providers`, `mcp` commands —
  all thin wrappers over `Engine`.
- `src/trawl/mcp_server.py`: `FastMCP` server exposing `search`/`scrape` as MCP tools.
- `tests/test_engine.py`, `tests/test_cli.py`, `tests/test_mcp_server.py` (the latter written
  fresh, verifying actual tool registration via `mcp.list_tools()` — the plan listed this file but
  never filled in its content).

### Learned

- Mapped the full Slice 1 import graph and *why* `models.py`/`errors.py` sit at the bottom
  importing nothing — see [[learning-path/python/lessons/0003-modules-packages-and-imports|Lesson 0003]].
- `typer` generates a full CLI (arguments, options, `--help`) from plain type-hinted function
  signatures; commands stay thin, all real behavior stays in `Engine`. See
  [[learning-path/python/lessons/0009-cli-commands-with-typer|Lesson 0009]].
- `FastMCP`'s `@mcp.tool()` registers a function as an MCP tool while leaving it directly callable
  as normal Python — verified by calling it directly outside of any MCP client. See
  [[learning-path/python/lessons/0010-mcp-server-basics|Lesson 0010]].
- **Hit the real bug predicted in Lesson 0006.** `test_cli.py`'s `monkeypatch.chdir(tmp_path)` ran
  *after* `trawl.config` had already been imported (during pytest collection), so the old
  `DEFAULT_CONFIG_PATH` module constant had already captured the real repo root. Running the test
  suite silently wrote an actual `trawl.toml` into the project root. Fixed by turning it into a
  `default_config_path()` function evaluated at call time everywhere it was used (`config.py` and
  `cli.py`). Lesson 0006 has been corrected to describe what actually happened instead of a
  hypothetical.

### Syntax Introduced

See Lessons 0003, 0009, 0010.

### Commands Run

```powershell
.venv\Scripts\python -m pytest -v
.venv\Scripts\python -m ruff check .
.venv\Scripts\trawl.exe --help
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Walk through, step by step, the exact sequence of events that let `trawl init` write to the real
  repo root during a test that expected isolation. What is the general lesson, beyond this one bug?
- Why does `mcp_server.py` return `.model_dump()` while `cli.py` prints `.model_dump_json()`, for
  what's otherwise the same `Engine` call?
- Why does `cli.py` import `trawl.mcp_server` *inside* the `mcp()` command instead of at the top of
  the file?

---

## 2026-07-01 - Firecrawl + Exa Adapters (MVP 1 Slice 2 complete)

### Built

- `tests/test_adapter_contract.py` — a contract test iterating `ADAPTER_REGISTRY`, written before
  either adapter existed (failed on `"firecrawl" in ADAPTER_REGISTRY` until Task 2 landed).
- `src/trawl/providers/firecrawl.py` + `src/trawl/providers/exa.py`: both implement `BaseAdapter`
  over `httpx`, normalizing provider JSON into `SearchResponse`/`Document`, raising `ProviderError`
  (with the real HTTP status code) on failure. Both registered in `ADAPTER_REGISTRY`.
- `tests/providers/test_firecrawl.py`, `tests/providers/test_exa.py` — mocked via `respx`, no real
  network calls.
- `tests/providers/test_live_providers.py` — real API calls, gated by `pytest.mark.skipif` on
  `FIRECRAWL_API_KEY`/`EXA_API_KEY`; confirmed both skip cleanly with no keys set.
- Verified end to end in a scratch directory: `trawl init` created config listing both real
  providers; `trawl providers` printed both, unauthenticated but present.

### Learned

- `respx` intercepts `httpx` calls inside a test so adapters can be tested without a real network
  call or a billed API key — full writeup:
  [[learning-path/python/lessons/0011-http-adapters-with-httpx-and-respx|Lesson 0011]].
- A contract test iterates `ADAPTER_REGISTRY.items()` instead of naming each adapter by hand, so it
  automatically covers any future provider. `pytest.mark.skipif` keeps live, credit-costing tests
  from ever blocking someone without provider accounts. See
  [[learning-path/python/lessons/0012-contract-tests-and-conditional-skipping|Lesson 0012]].
- Both adapters build results defensively (`item.get("title") or item.get("url", "")`, skipping
  items with no URL) since provider JSON shape isn't something `trawl` can fully guarantee.

### Syntax Introduced

See Lessons 0011 and 0012.

### Commands Run

```powershell
.venv\Scripts\python -m pytest -v
.venv\Scripts\python -m ruff check .
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Why is a "unit test" that calls a real provider API actually an integration test wearing a unit
  test's clothes — and why does that distinction matter for CI?
- What would the contract test need to check differently if a future adapter supported a third
  capability beyond `search`/`scrape`?
- Trace what happens, step by step, when a provider's HTTP response is a 401 — from `httpx.post`
  through to what the CLI would eventually print.

---

## 2026-07-01 - Local Benchmark + `trawl bench` (MVP 1 Slice 3 complete)

### Built

- `src/trawl/bench.py`: `WorkloadItem`/`Workload` (loaded from JSON), `run_benchmark` (runs every
  enabled adapter against every workload item independently, recording success/latency/domain-hit/
  must-include-hit), `recommend_routes` (ranks providers per capability), `render_markdown` (writes
  the full report).
- `examples/workload.json`, `tests/test_bench.py`, `tests/test_cli_bench.py`, `bench` command in
  `cli.py`.
- Verified end to end: ran `trawl bench examples/workload.json --out report.md` against the real
  Firecrawl/Exa APIs with intentionally-fake keys — got real 401s back, safely reported (no key
  leaked), correct recommended route ordering.

### Learned

- `dict.setdefault(...).setdefault(...).append(...)` builds a nested `{capability: {provider:
  [runs]}}` grouping in one line per record — no manual "does this key exist yet" checks. Multi-key
  sort (`(-successes, latency, name)`) ranks by successes descending, then latency ascending, then
  name as a deterministic tiebreaker. Full writeup:
  [[learning-path/python/lessons/0013-grouping-and-multi-key-sorting|Lesson 0013]].
- **Hit a second occurrence of the config-discovery bug family.** The reference plan's own
  `test_bench_command_writes_report` never gave `_engine()` a config to find (no `chdir`, no
  `trawl.toml`), so it would fail with `ConfigError` on any real checkout. Fixed the same way as
  Lesson 0006's first occurrence: isolate the working directory and provide a config explicitly.
  Two occurrences was enough to write down as a standing rule in
  [[learning-path/python/lessons/0006-config-loading|Lesson 0006]]: any test touching
  `_engine()`/`load_config()` needs to isolate its working directory or pass an explicit path.

### Syntax Introduced

See [[learning-path/python/lessons/0013-grouping-and-multi-key-sorting|Lesson 0013]].

### Commands Run

```powershell
.venv\Scripts\python -m pytest -v
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format src\trawl\bench.py tests\test_bench.py
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Walk through `recommend_routes` by hand for three providers with tied success counts — which one
  wins, and why?
- State, as a general rule (not specific to this bug), what class of test setup this codebase keeps
  forgetting, based on two real occurrences now.
- Why does `run_benchmark` run every enabled adapter against every item directly, instead of going
  through `PriorityRouter`/`Executor` like `Engine.search`/`.scrape` do?

---

## 2026-07-01 - Launch Readiness + Final Verification (MVP 1 Slice 4 - MVP 1 complete)

### Built

- Real `README.md` (quickstart), `CONTRIBUTING.md`, MIT `LICENSE`, `.github/workflows/ci.yml`
  (pytest + ruff), `examples/benchmark-report.md`.
- Ran the plan's actual Definition-of-Done verification: full test suite, a genuinely clean `uv`
  venv install (`uv pip install --python .venv-check\Scripts\python.exe -e ".[dev]"`), `trawl
  init` and `trawl bench` from a scratch directory outside the repo.

### Learned

- The clean-venv check surfaced a real usability gap: `trawl init`'s default config enables both
  providers, and `Engine.from_config` fails immediately on the first missing key — even for
  `trawl bench` on an empty workload that calls no provider at all. This is the plan's specified
  fail-fast behavior, not a bug — a genuinely different category from the two config-path bugs in
  Lesson 0006. Decided *not* to change `engine.py` unilaterally (that's a real product trade-off:
  fail loud vs. degrade gracefully); documented the actual behavior in the README instead. Full
  reasoning: [[learning-path/python/lessons/0014-bugs-vs-design-tradeoffs|Lesson 0014]] — this is
  the most important lesson of the whole MVP 1 build, more about judgment than syntax.

### Syntax Introduced

None new — Slice 4 is packaging/docs/CI, not new Python surface area.

### Commands Run

```powershell
.venv\Scripts\python -m pytest -v
.venv\Scripts\python -m ruff check .
uv venv .venv-check --python 3.13
uv pip install --python .venv-check\Scripts\python.exe -e ".[dev]"
.venv-check\Scripts\trawl.exe --help
.venv-check\Scripts\trawl.exe init
.venv-check\Scripts\trawl.exe bench workload.json --out report.md
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Explain the difference between the config-path bugs (Lesson 0006) and the fail-fast provider
  key behavior (Lesson 0014) in your own words — why does one get fixed directly and the other get
  documented instead?
- If you were the maintainer, would you change `Engine.from_config` to skip providers with missing
  keys instead of raising? Write the trade-off both ways before answering.

## MVP 1 Retrospective

All 4 slices are complete: core engine + CLI + MCP (Slice 1), real provider adapters (Slice 2),
local benchmark (Slice 3), launch readiness (Slice 4). 30 tests pass, 2 skip cleanly without live
keys, `ruff check` is clean throughout. 14 lessons cover every new concept introduced along the
way, plus three real findings (two bugs fixed, one design trade-off flagged rather than fixed) that
came from actually running the verification steps rather than trusting the plan blindly — arguably
the most useful habit demonstrated across this whole build.

---

## 2026-07-01 - Resolving The Flagged Trade-Off: Graceful Provider Skipping

### Built

- `Engine.from_config` now catches `ConfigError` per provider (test-first:
  `test_engine_skips_provider_with_missing_key`) and records `{name: reason}` in `engine.skipped`
  instead of raising and aborting the whole engine.
- `cli.py`'s shared `_engine()` helper prints a `warning: skipping provider '...'` line to stderr
  per skipped provider — every command that builds an engine (`search`, `scrape`, `providers`,
  `bench`) inherits this for free.
- `trawl providers` now reports real status (`active`/`skipped`/`disabled`/`unregistered`) instead
  of just echoing declared config.
- Verified end to end: `trawl init` + `trawl bench` on an empty workload with *no* keys set at all
  now succeeds, printing two clear warnings instead of crashing.

### Learned

- Asked directly, "skip missing-key providers instead of failing fast" was the answer — but the
  follow-up question ("anything else?") mattered just as much as the fix itself: a silent skip
  would have traded one bad failure mode (a scary traceback) for a worse, quieter one (a provider
  silently never being used, with no indication why). Fixed by making the skip loud (stderr
  warning) rather than silent. This closes the loop on
  [[learning-path/python/lessons/0014-bugs-vs-design-tradeoffs|Lesson 0014]] — flagging a trade-off
  isn't the end of the job, it's step one toward a deliberate decision.
- Debugging the first version of the new CLI test surfaced a real `typer`/Click testing detail:
  `CliRunner` in this installed version has no `mix_stderr` option — `err=True` output lands in
  `result.output` directly, no separate stream to check.

### Commands Run

```powershell
.venv\Scripts\python -m pytest -v
.venv\Scripts\python -m ruff check .
```

### Still Confusing

- None outstanding.

### Revision Prompts

- Why does printing the warning inside the shared `_engine()` helper (rather than in each command)
  matter for keeping `search`/`scrape`/`providers`/`bench` consistent?
- What would have gone wrong if the skip had been implemented silently, with no warning at all?

---
[[learning-path/python/README|Python learning path]]
