---
title: "Lesson 0006 - Config Loading"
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

# Lesson 0006 - Config Loading

## What Is The Concept?

`trawl.config` loads `trawl.toml` (which providers are enabled, which env var holds each one's
key, and the preferred routing order) into validated `pydantic` models, using `tomllib` — the
**standard library** TOML parser (built into Python 3.11+, no dependency needed).

## Why Do We Need It In `trawl`?

Provider API keys should never live in source code or in a committed config file. `trawl.toml`
only stores *which environment variable* holds the key (`api_key_env = "EXA_API_KEY"`); the actual
secret value is read from the environment at runtime by `resolve_api_key`. This is the standard
"12-factor app" pattern: config in the repo, secrets in the environment.

## What Syntax Did We Use?

```python
import tomllib

class ProviderConfig(BaseModel):
    enabled: bool = True
    api_key_env: str

class TrawlConfig(BaseModel):
    providers: dict[str, ProviderConfig] = Field(default_factory=dict)
    routing: RoutingConfig = Field(default_factory=RoutingConfig)

def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> TrawlConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"config file not found: {config_path}")
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    return TrawlConfig.model_validate(data)
```

- `dict[str, ProviderConfig]` — pydantic validates every *value* in the dict against
  `ProviderConfig`, keyed by provider name (`"firecrawl"`, `"exa"`, ...) straight from the TOML
  `[providers.firecrawl]` section headers. You get a dict of already-validated objects, not a dict
  of raw dicts you'd have to validate yourself.
- `TrawlConfig.model_validate(data)` — the pydantic v2 way to build (and validate) a model from a
  plain dict, as opposed to passing keyword arguments directly (`TrawlConfig(providers=..., ...)`).
  Needed here because `data` comes from `tomllib.loads`, already shaped as one big dict.
- `tomllib.loads` reads a TOML **string**; `tomllib.load` (no `s`) reads directly from an open
  binary file object. We read the text ourselves and use `loads`.

## What Mistake Should We Avoid?

The original plan (and our first draft of this file) had:

```python
DEFAULT_CONFIG_PATH = Path.cwd() / "trawl.toml"
```

This line runs **once**, the moment `trawl.config` is first imported — it captures whatever the
current working directory happens to be *at import time*, not at the time it's actually used.
Same category of mistake as a mutable default argument: a value computed once at definition time,
silently assumed to stay in sync with something that can change.

### This Actually Happened

This lesson originally guessed the bug was theoretical — "harmless for a short-lived CLI process."
That guess was wrong, and it broke real code one task later, in
[MVP 1 Slice 1 Task 6](0009-cli-commands-with-typer.md): `tests/test_cli.py` calls
`monkeypatch.chdir(tmp_path)` *inside* the test, expecting `trawl init` to write `trawl.toml` into
that temp directory. But `trawl.config` (and its `DEFAULT_CONFIG_PATH`) had already been imported
by pytest during test *collection*, before the test body — and therefore the `chdir` — ever ran.
The constant had already captured the real repo root. Running the test suite silently wrote a real
`trawl.toml` into the project root, outside the supposedly isolated `tmp_path`.

Fix: replace the module-level constant with a function evaluated at call time —

```python
def default_config_path() -> Path:
    return Path.cwd() / "trawl.toml"
```

— and update every place that referenced the old constant (`load_config`'s default parameter,
`cli.py`'s `_engine()` and `init()`) to call the function instead of reading a stale value. The
general rule this confirms: if a value depends on something that can change during the program's
life (current directory, current time, an env var), don't compute it once at import/definition
time — compute it at the moment you actually need it.

### It Happened Again, Differently

[MVP 1 Slice 3](0013-grouping-and-multi-key-sorting.md)'s `test_bench_command_writes_report` hit
the *same family* of bug from a different angle: the reference plan's test never gave the CLI a
config to find at all (no `monkeypatch.chdir`, no `trawl.toml` written), so `_engine()` raised
`ConfigError` and the command exited non-zero instead of writing a report. Different mistake,
same root cause — a test that implicitly depends on filesystem/working-directory state without
setting that state up explicitly. Fixed by adding `monkeypatch.chdir(tmp_path)` and writing an
(empty, since all fields have defaults) `trawl.toml` before invoking the CLI. Two occurrences is
enough to call this a pattern worth watching for specifically in this codebase: **any test that
exercises `_engine()`/`load_config()` needs to either isolate the working directory or pass an
explicit config path.**

## How Can I Practice It?

- Explain, precisely, *why* `monkeypatch.chdir` in the test ran too late to affect
  `DEFAULT_CONFIG_PATH` — what had to happen first, and in what order, for the bug to occur.
- Find every other module-level constant in `trawl` computed from something that could change
  (filesystem state, environment, time) and decide whether each one has the same risk.
- Write a `trawl.toml` with an unknown key in a `[providers.x]` block and see whether
  `TrawlConfig.model_validate` rejects it or silently ignores it (pydantic's default behavior is
  worth knowing before you rely on it either way).

---
[[learning-path/python/lessons/README|Lessons]]
