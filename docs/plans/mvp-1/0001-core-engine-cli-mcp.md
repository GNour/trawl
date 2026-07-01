---
title: "MVP 1 Slice 1 - Core Engine + CLI + MCP Implementation Plan"
tags:
  - type/project
  - status/evergreen
  - topic/backend
  - topic/ai
  - topic/open-source
  - ai/ready
source: derived from docs/plans/0001-slice-1-core-cli-mcp.md and MVP product spec
created: 2026-07-01
updated: 2026-07-01
---

# MVP 1 Slice 1 - Core Engine + CLI + MCP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the local `trawl` core with canonical models, config, routing, fallback executor,
CLI commands, and MCP tools, without cloud dependencies.

**Architecture:** A pure Python package exposes one `Engine`. Provider adapters implement a
small interface, the router produces an ordered provider plan, and the executor tries providers
with fallback. CLI and MCP are thin surfaces over the same engine.

**Tech Stack:** Python 3.11+, `pydantic` v2, `httpx`, `typer`, `mcp` FastMCP, `pytest`,
`pytest-mock`, `respx`, `hatchling`, stdlib `tomllib`.

**Derived From:** [[plans/0001-slice-1-core-cli-mcp|Slice 1 - Core Engine + CLI + MCP]], trimmed
for the open-source MVP. Unlike the original Slice 1, this plan does not require a first real
provider; real providers land in [[plans/mvp-1/0002-two-provider-adapters|MVP 1 Slice 2]].

---

## File Structure

```text
pyproject.toml
src/trawl/
  __init__.py
  models.py
  errors.py
  config.py
  routing.py
  executor.py
  engine.py
  cli.py
  mcp_server.py
  providers/
    __init__.py
    base.py
tests/
  test_smoke.py
  test_models.py
  test_errors.py
  test_config.py
  test_routing.py
  test_executor.py
  test_engine.py
  test_cli.py
  test_mcp_server.py
examples/
  trawl.toml
```

## Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/trawl/__init__.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Write the failing package smoke test**

`tests/test_smoke.py`:
```python
import trawl


def test_package_has_version():
    assert isinstance(trawl.__version__, str)
    assert trawl.__version__
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `pytest tests/test_smoke.py -v`

Expected: FAIL with `ModuleNotFoundError` before the package is created.

- [ ] **Step 3: Add package metadata and package root**

`pyproject.toml`:
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "trawl"
version = "0.0.1"
description = "Local open-source web-data router for AI agents."
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "httpx>=0.27",
    "mcp>=1.2",
    "pydantic>=2.5",
    "typer>=0.12",
]

[project.optional-dependencies]
dev = [
    "pytest>=8",
    "pytest-mock>=3.14",
    "respx>=0.21",
]

[project.scripts]
trawl = "trawl.cli:main"

[tool.hatch.build.targets.wheel]
packages = ["src/trawl"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
```

`src/trawl/__init__.py`:
```python
__version__ = "0.0.1"
```

- [ ] **Step 4: Install local dev package**

Run: `pip install -e ".[dev]"`

Expected: package and dev dependencies install without errors.

- [ ] **Step 5: Run the smoke test**

Run: `pytest tests/test_smoke.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/trawl/__init__.py tests/test_smoke.py
git commit -m "feat(mvp): scaffold trawl package"
```

## Task 2: Canonical Models

**Files:**
- Create: `src/trawl/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write model tests**

`tests/test_models.py`:
```python
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult


def test_search_response_defaults():
    response = SearchResponse(
        provider="exa",
        results=[SearchResult(title="T", url="https://example.com", snippet="S", provider="exa")],
        metadata=RunMetadata(provider="exa", capability="search", latency_ms=12),
    )

    assert response.results[0].raw == {}
    assert response.metadata.fallbacks_attempted == []


def test_document_defaults():
    doc = Document(
        provider="firecrawl",
        url="https://example.com",
        title="Example",
        content="Body",
        content_format="markdown",
        metadata=RunMetadata(provider="firecrawl", capability="scrape", latency_ms=34),
    )

    assert doc.raw == {}
    assert doc.metadata.provider == "firecrawl"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_models.py -v`

Expected: FAIL because `trawl.models` does not exist.

- [ ] **Step 3: Implement canonical models**

`src/trawl/models.py`:
```python
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, HttpUrl


Capability = Literal["search", "scrape"]


class RunMetadata(BaseModel):
    provider: str
    capability: Capability
    latency_ms: int
    attempts: list[str] = Field(default_factory=list)
    fallbacks_attempted: list[str] = Field(default_factory=list)
    error: str | None = None


class SearchResult(BaseModel):
    title: str
    url: str
    snippet: str = ""
    provider: str
    raw: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    provider: str
    results: list[SearchResult]
    metadata: RunMetadata


class Document(BaseModel):
    provider: str
    url: str
    title: str | None = None
    content: str
    content_format: Literal["markdown", "text", "html"] = "markdown"
    metadata: RunMetadata
    raw: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 4: Run model tests**

Run: `pytest tests/test_models.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/models.py tests/test_models.py
git commit -m "feat(mvp): add canonical result models"
```

## Task 3: Errors And Provider Interface

**Files:**
- Create: `src/trawl/errors.py`
- Create: `src/trawl/providers/base.py`
- Create: `src/trawl/providers/__init__.py`
- Test: `tests/test_errors.py`

- [ ] **Step 1: Write tests**

`tests/test_errors.py`:
```python
from trawl.errors import AllProvidersFailed, ConfigError, ProviderError


def test_provider_error_masks_secret_values():
    err = ProviderError(provider="exa", capability="search", message="bad key sk-test-secret")
    assert "sk-test-secret" not in str(err)
    assert "exa search failed" in str(err)


def test_all_providers_failed_lists_attempts():
    err = AllProvidersFailed(capability="scrape", attempts=["firecrawl", "exa"])
    assert "scrape failed" in str(err)
    assert "firecrawl" in str(err)
    assert "exa" in str(err)


def test_config_error_message():
    assert "missing" in str(ConfigError("missing config"))
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_errors.py -v`

Expected: FAIL because `trawl.errors` does not exist.

- [ ] **Step 3: Implement errors and base adapter**

`src/trawl/errors.py`:
```python
class TrawlError(Exception):
    """Base error for expected trawl failures."""


def _safe_message(message: str) -> str:
    redacted = message
    for marker in ("sk-", "key_", "secret"):
        if marker in redacted.lower():
            return "provider returned an authentication or request error"
    return redacted


class ConfigError(TrawlError):
    pass


class ProviderError(TrawlError):
    def __init__(self, provider: str, capability: str, message: str, status_code: int | None = None):
        self.provider = provider
        self.capability = capability
        self.status_code = status_code
        self.safe_message = _safe_message(message)
        super().__init__(f"{provider} {capability} failed: {self.safe_message}")


class AllProvidersFailed(TrawlError):
    def __init__(self, capability: str, attempts: list[str]):
        self.capability = capability
        self.attempts = attempts
        super().__init__(f"{capability} failed for all attempted providers: {', '.join(attempts)}")
```

`src/trawl/providers/base.py`:
```python
from __future__ import annotations

from abc import ABC, abstractmethod

from trawl.models import Document, SearchResponse

SEARCH = "search"
SCRAPE = "scrape"


class BaseAdapter(ABC):
    name: str
    capabilities: set[str]

    def __init__(self, api_key: str):
        self.api_key = api_key

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        raise NotImplementedError

    @abstractmethod
    def scrape(self, url: str) -> Document:
        raise NotImplementedError
```

`src/trawl/providers/__init__.py`:
```python
from trawl.providers.base import BaseAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {}
```

- [ ] **Step 4: Run tests**

Run: `pytest tests/test_errors.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/errors.py src/trawl/providers tests/test_errors.py
git commit -m "feat(mvp): add errors and provider interface"
```

## Task 4: Local Config

**Files:**
- Create: `src/trawl/config.py`
- Create: `examples/trawl.toml`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write config tests**

`tests/test_config.py`:
```python
import os

import pytest

from trawl.config import ProviderConfig, TrawlConfig, load_config, resolve_api_key
from trawl.errors import ConfigError


def test_load_config_from_toml(tmp_path):
    path = tmp_path / "trawl.toml"
    path.write_text(
        """
[providers.firecrawl]
enabled = true
api_key_env = "FIRECRAWL_API_KEY"

[routing]
search = ["firecrawl"]
scrape = ["firecrawl"]
""".strip(),
        encoding="utf-8",
    )

    config = load_config(path)

    assert config.providers["firecrawl"].enabled is True
    assert config.routing.search == ["firecrawl"]


def test_resolve_api_key_reads_env(monkeypatch):
    monkeypatch.setenv("EXA_API_KEY", "exa-key")
    provider = ProviderConfig(enabled=True, api_key_env="EXA_API_KEY")

    assert resolve_api_key("exa", provider) == "exa-key"


def test_resolve_api_key_missing_env_raises_without_secret():
    provider = ProviderConfig(enabled=True, api_key_env="MISSING_KEY")

    with pytest.raises(ConfigError) as err:
        resolve_api_key("exa", provider)

    assert "MISSING_KEY" in str(err.value)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_config.py -v`

Expected: FAIL because `trawl.config` does not exist.

- [ ] **Step 3: Implement config loader**

`src/trawl/config.py`:
```python
from __future__ import annotations

import os
import tomllib
from pathlib import Path

from pydantic import BaseModel, Field

from trawl.errors import ConfigError


DEFAULT_CONFIG_PATH = Path.cwd() / "trawl.toml"


class ProviderConfig(BaseModel):
    enabled: bool = True
    api_key_env: str


class RoutingConfig(BaseModel):
    search: list[str] = Field(default_factory=list)
    scrape: list[str] = Field(default_factory=list)


class TrawlConfig(BaseModel):
    providers: dict[str, ProviderConfig] = Field(default_factory=dict)
    routing: RoutingConfig = Field(default_factory=RoutingConfig)


def load_config(path: Path | str = DEFAULT_CONFIG_PATH) -> TrawlConfig:
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"config file not found: {config_path}")
    data = tomllib.loads(config_path.read_text(encoding="utf-8"))
    return TrawlConfig.model_validate(data)


def resolve_api_key(provider_name: str, provider: ProviderConfig) -> str:
    value = os.environ.get(provider.api_key_env)
    if not value:
        raise ConfigError(f"{provider_name} requires environment variable {provider.api_key_env}")
    return value
```

`examples/trawl.toml`:
```toml
[providers.firecrawl]
enabled = true
api_key_env = "FIRECRAWL_API_KEY"

[providers.exa]
enabled = true
api_key_env = "EXA_API_KEY"

[routing]
search = ["exa", "firecrawl"]
scrape = ["firecrawl", "exa"]
```

- [ ] **Step 4: Run config tests**

Run: `pytest tests/test_config.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/config.py examples/trawl.toml tests/test_config.py
git commit -m "feat(mvp): add local config loader"
```

## Task 5: Routing And Executor

**Files:**
- Create: `src/trawl/routing.py`
- Create: `src/trawl/executor.py`
- Test: `tests/test_routing.py`
- Test: `tests/test_executor.py`

- [ ] **Step 1: Write routing tests**

`tests/test_routing.py`:
```python
from trawl.routing import PriorityRouter


def test_plan_filters_disabled_and_unsupported():
    router = PriorityRouter(order=["exa", "firecrawl"])
    plan = router.plan(
        capability="scrape",
        enabled=["exa", "firecrawl", "disabled"],
        capabilities={"exa": {"search"}, "firecrawl": {"search", "scrape"}, "disabled": {"scrape"}},
    )

    assert plan == ["firecrawl", "disabled"]


def test_forced_provider_ignores_order():
    router = PriorityRouter(order=["exa", "firecrawl"])

    assert router.plan("search", ["exa", "firecrawl"], {"exa": {"search"}, "firecrawl": {"search"}}, forced="firecrawl") == ["firecrawl"]
```

- [ ] **Step 2: Write executor tests**

`tests/test_executor.py`:
```python
import pytest

from trawl.errors import AllProvidersFailed, ProviderError
from trawl.executor import Executor
from trawl.models import RunMetadata, SearchResponse


class FailingAdapter:
    name = "bad"

    def search(self, query, max_results=5):
        raise ProviderError("bad", "search", "boom")


class GoodAdapter:
    name = "good"

    def search(self, query, max_results=5):
        return SearchResponse(
            provider="good",
            results=[],
            metadata=RunMetadata(provider="good", capability="search", latency_ms=1),
        )


def test_executor_falls_back_after_provider_error():
    out = Executor({"bad": FailingAdapter(), "good": GoodAdapter()}).search(["bad", "good"], "q")

    assert out.provider == "good"
    assert out.metadata.fallbacks_attempted == ["bad"]


def test_executor_raises_aggregate_error_when_all_fail():
    with pytest.raises(AllProvidersFailed) as err:
        Executor({"bad": FailingAdapter()}).search(["bad"], "q")

    assert err.value.attempts == ["bad"]
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `pytest tests/test_routing.py tests/test_executor.py -v`

Expected: FAIL because routing and executor modules do not exist.

- [ ] **Step 4: Implement router and executor**

`src/trawl/routing.py`:
```python
class PriorityRouter:
    def __init__(self, order: list[str]):
        self.order = order

    def plan(
        self,
        capability: str,
        enabled: list[str],
        capabilities: dict[str, set[str]],
        forced: str | None = None,
    ) -> list[str]:
        eligible = [name for name in enabled if capability in capabilities.get(name, set())]
        if forced:
            return [forced] if forced in eligible else []

        ordered = [name for name in self.order if name in eligible]
        remaining = [name for name in eligible if name not in ordered]
        return ordered + remaining
```

`src/trawl/executor.py`:
```python
from __future__ import annotations

from trawl.errors import AllProvidersFailed, ProviderError


class Executor:
    def __init__(self, adapters: dict[str, object]):
        self.adapters = adapters

    def search(self, plan: list[str], query: str, max_results: int = 5):
        attempts: list[str] = []
        for provider_name in plan:
            attempts.append(provider_name)
            try:
                response = self.adapters[provider_name].search(query, max_results=max_results)
                response.metadata.attempts = attempts
                response.metadata.fallbacks_attempted = attempts[:-1]
                return response
            except ProviderError:
                continue
        raise AllProvidersFailed("search", attempts)

    def scrape(self, plan: list[str], url: str):
        attempts: list[str] = []
        for provider_name in plan:
            attempts.append(provider_name)
            try:
                document = self.adapters[provider_name].scrape(url)
                document.metadata.attempts = attempts
                document.metadata.fallbacks_attempted = attempts[:-1]
                return document
            except ProviderError:
                continue
        raise AllProvidersFailed("scrape", attempts)
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_routing.py tests/test_executor.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/routing.py src/trawl/executor.py tests/test_routing.py tests/test_executor.py
git commit -m "feat(mvp): add routing and fallback executor"
```

## Task 6: Engine, CLI, And MCP

**Files:**
- Create: `src/trawl/engine.py`
- Create: `src/trawl/cli.py`
- Create: `src/trawl/mcp_server.py`
- Test: `tests/test_engine.py`
- Test: `tests/test_cli.py`
- Test: `tests/test_mcp_server.py`

- [ ] **Step 1: Write engine and CLI tests**

`tests/test_engine.py`:
```python
from trawl.config import ProviderConfig, RoutingConfig, TrawlConfig
from trawl.engine import Engine
from trawl.models import RunMetadata, SearchResponse
from trawl.providers.base import SEARCH


class FakeAdapter:
    name = "fake"
    capabilities = {SEARCH}

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, max_results=5):
        return SearchResponse(
            provider="fake",
            results=[],
            metadata=RunMetadata(provider="fake", capability="search", latency_ms=1),
        )


def test_engine_builds_from_config(monkeypatch):
    monkeypatch.setenv("FAKE_KEY", "key")
    config = TrawlConfig(
        providers={"fake": ProviderConfig(enabled=True, api_key_env="FAKE_KEY")},
        routing=RoutingConfig(search=["fake"]),
    )

    engine = Engine.from_config(config, registry={"fake": FakeAdapter})

    assert engine.search("q").provider == "fake"
```

`tests/test_cli.py`:
```python
from typer.testing import CliRunner

from trawl.cli import app


def test_cli_providers_runs_without_config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(app, ["init"])

    assert result.exit_code == 0
    assert (tmp_path / "trawl.toml").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_engine.py tests/test_cli.py -v`

Expected: FAIL because engine and CLI modules do not exist.

- [ ] **Step 3: Implement engine and CLI**

`src/trawl/engine.py`:
```python
from __future__ import annotations

from trawl.config import TrawlConfig, resolve_api_key
from trawl.executor import Executor
from trawl.providers import ADAPTER_REGISTRY
from trawl.routing import PriorityRouter


class Engine:
    def __init__(self, config: TrawlConfig, adapters: dict[str, object]):
        self.config = config
        self.adapters = adapters

    @classmethod
    def from_config(cls, config: TrawlConfig, registry=None):
        registry = registry or ADAPTER_REGISTRY
        adapters = {}
        for name, provider in config.providers.items():
            if provider.enabled and name in registry:
                adapters[name] = registry[name](resolve_api_key(name, provider))
        return cls(config, adapters)

    def provider_capabilities(self) -> dict[str, set[str]]:
        return {name: adapter.capabilities for name, adapter in self.adapters.items()}

    def search(self, query: str, max_results: int = 5, provider: str | None = None):
        router = PriorityRouter(self.config.routing.search)
        plan = router.plan("search", list(self.adapters), self.provider_capabilities(), forced=provider)
        return Executor(self.adapters).search(plan, query, max_results=max_results)

    def scrape(self, url: str, provider: str | None = None):
        router = PriorityRouter(self.config.routing.scrape)
        plan = router.plan("scrape", list(self.adapters), self.provider_capabilities(), forced=provider)
        return Executor(self.adapters).scrape(plan, url)
```

`src/trawl/cli.py`:
```python
from __future__ import annotations

import json
import shutil
from pathlib import Path

import typer

from trawl.config import DEFAULT_CONFIG_PATH, load_config
from trawl.engine import Engine

app = typer.Typer(no_args_is_help=True)


def _engine(config_path: Path = DEFAULT_CONFIG_PATH) -> Engine:
    return Engine.from_config(load_config(config_path))


@app.command()
def init(force: bool = False):
    target = DEFAULT_CONFIG_PATH
    if target.exists() and not force:
        raise typer.BadParameter(f"{target} already exists; pass --force to overwrite")
    source = Path(__file__).resolve().parents[2] / "examples" / "trawl.toml"
    if source.exists():
        shutil.copyfile(source, target)
    else:
        target.write_text("[providers]\n\n[routing]\nsearch = []\nscrape = []\n", encoding="utf-8")
    typer.echo(f"created {target}")


@app.command()
def search(query: str, max_results: int = 5, provider: str | None = None):
    response = _engine().search(query, max_results=max_results, provider=provider)
    typer.echo(response.model_dump_json(indent=2))


@app.command()
def scrape(url: str, provider: str | None = None):
    document = _engine().scrape(url, provider=provider)
    typer.echo(document.model_dump_json(indent=2))


@app.command()
def providers():
    config = load_config()
    rows = [
        {"provider": name, "enabled": provider.enabled, "api_key_env": provider.api_key_env}
        for name, provider in config.providers.items()
    ]
    typer.echo(json.dumps(rows, indent=2))


def main():
    app()
```

`src/trawl/mcp_server.py`:
```python
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from trawl.config import load_config
from trawl.engine import Engine

mcp = FastMCP("trawl")


def _engine() -> Engine:
    return Engine.from_config(load_config())


@mcp.tool()
def search(query: str, max_results: int = 5) -> dict:
    return _engine().search(query, max_results=max_results).model_dump()


@mcp.tool()
def scrape(url: str) -> dict:
    return _engine().scrape(url).model_dump()


def run_stdio():
    mcp.run()
```

- [ ] **Step 4: Run tests**

Run: `pytest tests/test_engine.py tests/test_cli.py -v`

Expected: PASS.

- [ ] **Step 5: Add MCP command to CLI**

Add to `src/trawl/cli.py`:
```python
@app.command()
def mcp():
    from trawl.mcp_server import run_stdio

    run_stdio()
```

- [ ] **Step 6: Commit**

```bash
git add src/trawl/engine.py src/trawl/cli.py src/trawl/mcp_server.py tests/test_engine.py tests/test_cli.py tests/test_mcp_server.py
git commit -m "feat(mvp): add engine cli and mcp surface"
```

## Definition Of Done

- `pytest tests/test_smoke.py tests/test_models.py tests/test_errors.py tests/test_config.py tests/test_routing.py tests/test_executor.py tests/test_engine.py tests/test_cli.py -v` passes.
- `trawl init` creates `trawl.toml`.
- CLI and MCP call the same `Engine`.
- No cloud, auth, billing, telemetry upload, dashboard, or provider-specific code is included.

---
[[plans/mvp-1/README|MVP 1 index]] - [[plans/mvp-1/0002-two-provider-adapters|Next: Provider adapters]]
