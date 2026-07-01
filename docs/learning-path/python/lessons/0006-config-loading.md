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

A subtle one, inherited as-is from the reference plan and worth knowing about even though it's
not wrong for a short-lived CLI process:

```python
DEFAULT_CONFIG_PATH = Path.cwd() / "trawl.toml"
```

This line runs **once**, the moment `trawl.config` is first imported — it captures whatever the
current working directory happens to be *at import time*, not at the time `load_config()` is
actually called. For a CLI invoked fresh each time (`trawl search ...`), the working directory
doesn't change mid-process, so this is harmless. But it's the same category of mistake as a mutable
default argument: a value computed once at definition time, silently assumed to stay in sync with
something that can change. If `trawl` ever became a long-running process that changed its own
working directory, `DEFAULT_CONFIG_PATH` would still point at the *original* directory.

## How Can I Practice It?

- In a scratch script, `import trawl.config`, print `trawl.config.DEFAULT_CONFIG_PATH`, then call
  `os.chdir(...)` to somewhere else and print it again — confirm it didn't change.
- Write a `trawl.toml` with an unknown key in a `[providers.x]` block and see whether
  `TrawlConfig.model_validate` rejects it or silently ignores it (pydantic's default behavior is
  worth knowing before you rely on it either way).

---
[[learning-path/python/lessons/README|Lessons]]
