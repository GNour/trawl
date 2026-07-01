---
title: "Slice 1 — Core Engine + CLI + MCP (local-only) Implementation Plan"
tags:
  - type/project
  - status/todo
  - topic/backend
  - topic/ai
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# Slice 1 — Core Engine + CLI + MCP (local-only) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a working `trawl search` / `trawl scrape` CLI **and** an MCP server, powered by one core engine that routes across providers (one real adapter, Tavily) with policy-based fallback — entirely local, no cloud.

**Architecture:** A pure Python core library. Provider **adapters** (one real: Tavily) implement a tiny interface and normalize responses into canonical models. A **router** (`PriorityStrategy`) produces an ordered provider plan; an **executor** runs it with fallback and emits usage events. The **engine** wires config → adapters → router → executor. Thin surfaces — **CLI** (Typer) and **MCP server** (FastMCP, stdio) — call the same engine. Config is a local TOML file; API keys come from env vars. This proves the load-bearing principle: *thin surfaces over one engine, providers as isolated adapters.*

**Tech Stack:** Python 3.11+, `httpx` (HTTP), `pydantic` v2 (models/config), `typer` (CLI), `mcp` (FastMCP server), `pytest` + `respx` (tests), `hatchling` (build). Local config via stdlib `tomllib`.

**Scope note:** This is **Slice 1** of the trawl v1 (see [[04-v1-scope|docs/04-v1-scope.md]], [[03-architecture|docs/03-architecture.md]]). Out of scope here: the cloud control plane, sync/login, quota tracker, `QualityStrategy`/benchmark, dashboard, additional adapters. Designed so those bolt on without rework (registry for adapters, strategy interface for routing, `emit` hook for usage events).

---

## File Structure

```
pyproject.toml                       # package, deps, scripts, pytest config
src/trawl/
  __init__.py                        # version
  models.py                          # SearchResult, SearchResponse, Document
  errors.py                          # TrawlError hierarchy
  config.py                          # Config models + load_config + resolve_api_key
  routing/
    __init__.py
    strategy.py                      # RoutingStrategy (ABC) + PriorityStrategy
  adapters/
    __init__.py                      # ADAPTER_REGISTRY
    base.py                          # BaseAdapter + SEARCH/SCRAPE constants
    tavily.py                        # TavilyAdapter (search + scrape)
  executor.py                        # Executor + UsageEvent
  engine.py                          # Engine (from_config, search, scrape, provider_status)
  cli.py                             # Typer app: search/scrape/status/serve
  mcp_server.py                      # FastMCP tools: web_search/scrape_url + run_stdio
tests/
  test_models.py
  test_errors.py
  test_base_adapter.py
  test_tavily_adapter.py
  test_strategy.py
  test_executor.py
  test_config.py
  test_engine.py
  test_cli.py
  test_mcp_server.py
  test_end_to_end.py
```

**One-time environment setup** (do once before Task 1's install step):

```bash
python -m venv .venv
# Windows:        .venv\Scripts\activate
# macOS/Linux:    source .venv/bin/activate
```

---

### Task 1: Project scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/trawl/__init__.py`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Write the failing test**

`tests/test_smoke.py`:
```python
import trawl


def test_package_has_version():
    assert isinstance(trawl.__version__, str)
    assert trawl.__version__
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_smoke.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl'` (package not created/installed yet).

- [ ] **Step 3: Create the package and build config**

`pyproject.toml`:
```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "trawl"
version = "0.0.1"
description = "One net across every web-data provider — routed to the best one."
requires-python = ">=3.11"
dependencies = [
    "httpx>=0.27",
    "pydantic>=2.5",
    "typer>=0.12",
    "mcp>=1.2",
]

[project.optional-dependencies]
dev = ["pytest>=8", "respx>=0.21"]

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

- [ ] **Step 4: Install dev dependencies**

Run: `pip install -e ".[dev]"`
Expected: installs trawl + httpx, pydantic, typer, mcp, pytest, respx with no errors.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_smoke.py -v`
Expected: PASS (1 passed).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/trawl/__init__.py tests/test_smoke.py
git commit -m "chore: scaffold trawl python package"
```

---

### Task 2: Canonical models

**Files:**
- Create: `src/trawl/models.py`
- Test: `tests/test_models.py`

- [ ] **Step 1: Write the failing test**

`tests/test_models.py`:
```python
from trawl.models import SearchResult, SearchResponse, Document


def test_search_result_defaults():
    r = SearchResult(title="T", url="https://e.com", provider="tavily")
    assert r.snippet == ""
    assert r.score is None
    assert r.raw_content is None


def test_search_response_holds_results():
    resp = SearchResponse(
        query="q",
        provider="tavily",
        latency_ms=12,
        results=[SearchResult(title="T", url="https://e.com", provider="tavily")],
    )
    assert resp.results[0].url == "https://e.com"
    assert resp.latency_ms == 12


def test_document_roundtrips_json():
    d = Document(url="https://e.com", markdown="# hi", provider="tavily", latency_ms=5)
    data = d.model_dump()
    assert data["markdown"] == "# hi"
    assert data["title"] is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.models'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/models.py`:
```python
from __future__ import annotations

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    title: str
    url: str
    provider: str
    snippet: str = ""
    score: float | None = None
    raw_content: str | None = None


class SearchResponse(BaseModel):
    query: str
    provider: str
    latency_ms: int
    results: list[SearchResult] = Field(default_factory=list)


class Document(BaseModel):
    url: str
    provider: str
    latency_ms: int
    title: str | None = None
    markdown: str
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_models.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/models.py tests/test_models.py
git commit -m "feat: add canonical SearchResult/SearchResponse/Document models"
```

---

### Task 3: Error hierarchy

**Files:**
- Create: `src/trawl/errors.py`
- Test: `tests/test_errors.py`

- [ ] **Step 1: Write the failing test**

`tests/test_errors.py`:
```python
import pytest

from trawl.errors import (
    TrawlError,
    ConfigError,
    ProviderError,
    AllProvidersFailedError,
    NoProvidersConfiguredError,
)


def test_provider_error_formats_message():
    e = ProviderError("tavily", "bad key", status_code=401)
    assert e.provider == "tavily"
    assert e.status_code == 401
    assert "tavily" in str(e)
    assert "401" in str(e)


def test_all_providers_failed_collects_attempts():
    a1 = ProviderError("tavily", "down")
    e = AllProvidersFailedError("search", [a1])
    assert e.capability == "search"
    assert e.attempts == [a1]
    assert "down" in str(e)


def test_no_providers_configured_is_trawl_error():
    e = NoProvidersConfiguredError("search")
    assert isinstance(e, TrawlError)
    assert e.capability == "search"


def test_config_error_is_trawl_error():
    assert issubclass(ConfigError, TrawlError)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_errors.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.errors'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/errors.py`:
```python
from __future__ import annotations


class TrawlError(Exception):
    """Base class for all trawl errors."""


class ConfigError(TrawlError):
    """Configuration is missing, unreadable, or invalid."""


class NoProvidersConfiguredError(TrawlError):
    def __init__(self, capability: str) -> None:
        self.capability = capability
        super().__init__(f"No enabled providers support capability '{capability}'")


class ProviderError(TrawlError):
    def __init__(self, provider: str, reason: str, status_code: int | None = None) -> None:
        self.provider = provider
        self.reason = reason
        self.status_code = status_code
        suffix = f" (HTTP {status_code})" if status_code is not None else ""
        super().__init__(f"[{provider}] {reason}{suffix}")


class AllProvidersFailedError(TrawlError):
    def __init__(self, capability: str, attempts: list[ProviderError]) -> None:
        self.capability = capability
        self.attempts = attempts
        detail = "; ".join(str(a) for a in attempts) or "no providers attempted"
        super().__init__(f"All providers failed for '{capability}': {detail}")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_errors.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/errors.py tests/test_errors.py
git commit -m "feat: add TrawlError hierarchy with structured provider errors"
```

---

### Task 4: Adapter base class

**Files:**
- Create: `src/trawl/adapters/__init__.py`
- Create: `src/trawl/adapters/base.py`
- Test: `tests/test_base_adapter.py`

- [ ] **Step 1: Write the failing test**

`tests/test_base_adapter.py`:
```python
import pytest

from trawl.adapters.base import BaseAdapter, SEARCH, SCRAPE
from trawl.models import SearchResponse, SearchResult


class SearchOnly(BaseAdapter):
    name = "searchonly"
    capabilities = frozenset({SEARCH})

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider=self.name, latency_ms=0,
            results=[SearchResult(title="t", url="u", provider=self.name)],
        )


def test_capabilities_declared():
    a = SearchOnly(api_key="k")
    assert SEARCH in a.capabilities
    assert SCRAPE not in a.capabilities


def test_unsupported_capability_raises_not_implemented():
    a = SearchOnly(api_key="k")
    with pytest.raises(NotImplementedError):
        a.scrape("https://e.com")


def test_search_works():
    a = SearchOnly(api_key="k")
    assert a.search("q").results[0].url == "u"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_base_adapter.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.adapters'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/adapters/__init__.py`:
```python
# Adapter package. ADAPTER_REGISTRY is populated in Task 5.
```

`src/trawl/adapters/base.py`:
```python
from __future__ import annotations

from abc import ABC

import httpx

from ..models import Document, SearchResponse

SEARCH = "search"
SCRAPE = "scrape"


class BaseAdapter(ABC):
    """One module per provider implements this. The only place provider quirks live."""

    name: str = ""
    capabilities: frozenset[str] = frozenset()
    categories: tuple[str, ...] = ()

    def __init__(self, api_key: str, *, timeout: float = 20.0, client: httpx.Client | None = None) -> None:
        self.api_key = api_key
        self.timeout = timeout
        self._client = client or httpx.Client(timeout=timeout)

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        raise NotImplementedError(f"{self.name or type(self).__name__} does not support search")

    def scrape(self, url: str) -> Document:
        raise NotImplementedError(f"{self.name or type(self).__name__} does not support scrape")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_base_adapter.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/adapters/__init__.py src/trawl/adapters/base.py tests/test_base_adapter.py
git commit -m "feat: add BaseAdapter interface with capability declarations"
```

---

### Task 5: Tavily adapter — search

**Files:**
- Create: `src/trawl/adapters/tavily.py`
- Modify: `src/trawl/adapters/__init__.py`
- Test: `tests/test_tavily_adapter.py`

- [ ] **Step 1: Write the failing test**

`tests/test_tavily_adapter.py`:
```python
import httpx
import pytest
import respx

from trawl.adapters import ADAPTER_REGISTRY
from trawl.adapters.tavily import TavilyAdapter
from trawl.errors import ProviderError


def test_registered():
    assert ADAPTER_REGISTRY["tavily"] is TavilyAdapter


@respx.mock
def test_search_normalizes_results():
    route = respx.post("https://api.tavily.com/search").mock(
        return_value=httpx.Response(200, json={
            "query": "q",
            "results": [
                {"title": "T", "url": "https://e.com", "content": "snip", "score": 0.9},
            ],
        })
    )
    a = TavilyAdapter("key")
    resp = a.search("q", max_results=3)
    assert route.called
    assert resp.provider == "tavily"
    assert resp.results[0].url == "https://e.com"
    assert resp.results[0].snippet == "snip"
    assert resp.results[0].score == 0.9


@respx.mock
def test_search_http_error_raises_provider_error():
    respx.post("https://api.tavily.com/search").mock(
        return_value=httpx.Response(401, text="bad key")
    )
    a = TavilyAdapter("key")
    with pytest.raises(ProviderError) as ei:
        a.search("q")
    assert ei.value.status_code == 401
    assert ei.value.provider == "tavily"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_tavily_adapter.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.adapters.tavily'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/adapters/tavily.py`:
```python
from __future__ import annotations

import time

import httpx

from ..errors import ProviderError
from ..models import Document, SearchResponse, SearchResult
from .base import SCRAPE, SEARCH, BaseAdapter


class TavilyAdapter(BaseAdapter):
    name = "tavily"
    capabilities = frozenset({SEARCH, SCRAPE})
    categories = ("web", "news")

    SEARCH_URL = "https://api.tavily.com/search"
    EXTRACT_URL = "https://api.tavily.com/extract"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        t0 = time.perf_counter()
        try:
            resp = self._client.post(
                self.SEARCH_URL,
                headers=self._headers(),
                json={"query": query, "max_results": max_results, "search_depth": "basic"},
            )
        except httpx.RequestError as e:
            raise ProviderError(self.name, f"request failed: {e}") from e
        if resp.status_code != 200:
            raise ProviderError(self.name, resp.text[:200], status_code=resp.status_code)
        data = resp.json()
        latency = int((time.perf_counter() - t0) * 1000)
        results = [
            SearchResult(
                title=item.get("title", ""),
                url=item["url"],
                provider=self.name,
                snippet=item.get("content", ""),
                score=item.get("score"),
                raw_content=item.get("raw_content"),
            )
            for item in data.get("results", [])
        ]
        return SearchResponse(query=query, provider=self.name, latency_ms=latency, results=results)
```

`src/trawl/adapters/__init__.py` (replace the placeholder contents):
```python
from .base import SCRAPE, SEARCH, BaseAdapter
from .tavily import TavilyAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    TavilyAdapter.name: TavilyAdapter,
}

__all__ = ["ADAPTER_REGISTRY", "BaseAdapter", "TavilyAdapter", "SEARCH", "SCRAPE"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_tavily_adapter.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/adapters/tavily.py src/trawl/adapters/__init__.py tests/test_tavily_adapter.py
git commit -m "feat: add Tavily adapter search + provider registry"
```

---

### Task 6: Tavily adapter — scrape

**Files:**
- Modify: `src/trawl/adapters/tavily.py`
- Test: `tests/test_tavily_adapter.py` (append)

- [ ] **Step 1: Write the failing test (append to the existing file)**

Append to `tests/test_tavily_adapter.py`:
```python
@respx.mock
def test_scrape_normalizes_document():
    respx.post("https://api.tavily.com/extract").mock(
        return_value=httpx.Response(200, json={
            "results": [{"url": "https://e.com", "raw_content": "# Heading\ntext"}],
            "failed_results": [],
        })
    )
    a = TavilyAdapter("key")
    doc = a.scrape("https://e.com")
    assert doc.provider == "tavily"
    assert doc.url == "https://e.com"
    assert doc.markdown.startswith("# Heading")


@respx.mock
def test_scrape_empty_results_raises_provider_error():
    respx.post("https://api.tavily.com/extract").mock(
        return_value=httpx.Response(200, json={
            "results": [],
            "failed_results": [{"url": "https://e.com", "error": "blocked"}],
        })
    )
    a = TavilyAdapter("key")
    with pytest.raises(ProviderError) as ei:
        a.scrape("https://e.com")
    assert "blocked" in str(ei.value)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_tavily_adapter.py -k scrape -v`
Expected: FAIL — `AttributeError`/`NotImplementedError` (TavilyAdapter inherits the base `scrape` which raises NotImplementedError).

- [ ] **Step 3: Write the implementation (add the `scrape` method to `TavilyAdapter`)**

Add to `src/trawl/adapters/tavily.py` inside the `TavilyAdapter` class (after `search`):
```python
    def scrape(self, url: str) -> Document:
        t0 = time.perf_counter()
        try:
            resp = self._client.post(
                self.EXTRACT_URL,
                headers=self._headers(),
                json={"urls": [url]},
            )
        except httpx.RequestError as e:
            raise ProviderError(self.name, f"request failed: {e}") from e
        if resp.status_code != 200:
            raise ProviderError(self.name, resp.text[:200], status_code=resp.status_code)
        data = resp.json()
        results = data.get("results", [])
        if not results:
            failed = data.get("failed_results", [])
            reason = failed[0].get("error", "no content extracted") if failed else "no content extracted"
            raise ProviderError(self.name, reason)
        latency = int((time.perf_counter() - t0) * 1000)
        first = results[0]
        return Document(
            url=first.get("url", url),
            provider=self.name,
            latency_ms=latency,
            title=None,
            markdown=first.get("raw_content", ""),
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_tavily_adapter.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/adapters/tavily.py tests/test_tavily_adapter.py
git commit -m "feat: add Tavily adapter scrape via extract endpoint"
```

---

### Task 7: Routing strategy

**Files:**
- Create: `src/trawl/routing/__init__.py`
- Create: `src/trawl/routing/strategy.py`
- Test: `tests/test_strategy.py`

- [ ] **Step 1: Write the failing test**

`tests/test_strategy.py`:
```python
from trawl.routing.strategy import PriorityStrategy, RoutingStrategy


def test_priority_strategy_is_routing_strategy():
    assert isinstance(PriorityStrategy(["a"]), RoutingStrategy)


def test_orders_by_configured_priority_and_filters_unavailable():
    s = PriorityStrategy(["exa", "tavily", "firecrawl"])
    plan = s.plan("search", ["firecrawl", "tavily"])
    assert plan == ["tavily", "firecrawl"]


def test_excludes_providers_not_in_order():
    s = PriorityStrategy(["tavily"])
    plan = s.plan("search", ["tavily", "exa"])
    assert plan == ["tavily"]


def test_empty_when_none_available():
    s = PriorityStrategy(["tavily"])
    assert s.plan("search", []) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_strategy.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.routing'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/routing/__init__.py`:
```python
from .strategy import PriorityStrategy, RoutingStrategy

__all__ = ["PriorityStrategy", "RoutingStrategy"]
```

`src/trawl/routing/strategy.py`:
```python
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence


class RoutingStrategy(ABC):
    """Given a capability and the providers that support it, return an ordered plan."""

    @abstractmethod
    def plan(self, capability: str, available: Sequence[str]) -> list[str]:
        ...


class PriorityStrategy(RoutingStrategy):
    """Try providers in a fixed, user-configured order. The v1 default."""

    def __init__(self, order: Sequence[str]) -> None:
        self.order = list(order)

    def plan(self, capability: str, available: Sequence[str]) -> list[str]:
        available_set = set(available)
        return [name for name in self.order if name in available_set]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_strategy.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/routing/ tests/test_strategy.py
git commit -m "feat: add RoutingStrategy interface and PriorityStrategy"
```

---

### Task 8: Executor with fallback + usage events

**Files:**
- Create: `src/trawl/executor.py`
- Test: `tests/test_executor.py`

- [ ] **Step 1: Write the failing test**

`tests/test_executor.py`:
```python
import pytest

from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.errors import (
    AllProvidersFailedError,
    NoProvidersConfiguredError,
    ProviderError,
)
from trawl.executor import Executor, UsageEvent
from trawl.models import SearchResponse, SearchResult
from trawl.routing.strategy import PriorityStrategy


class _Ok(BaseAdapter):
    name = "ok"
    capabilities = frozenset({SEARCH})

    def __init__(self):  # no HTTP client needed for fakes
        pass

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider=self.name, latency_ms=1,
            results=[SearchResult(title="t", url="u", provider=self.name)],
        )


class _Boom(BaseAdapter):
    name = "boom"
    capabilities = frozenset({SEARCH})

    def __init__(self):
        pass

    def search(self, query, *, max_results=5):
        raise ProviderError(self.name, "down")


def test_returns_first_success():
    ex = Executor({"ok": _Ok()}, PriorityStrategy(["ok"]))
    assert ex.run_search("q").provider == "ok"


def test_falls_back_on_provider_error():
    ex = Executor({"boom": _Boom(), "ok": _Ok()}, PriorityStrategy(["boom", "ok"]))
    assert ex.run_search("q").provider == "ok"


def test_all_fail_raises_with_attempts():
    ex = Executor({"boom": _Boom()}, PriorityStrategy(["boom"]))
    with pytest.raises(AllProvidersFailedError) as ei:
        ex.run_search("q")
    assert len(ei.value.attempts) == 1
    assert ei.value.capability == "search"


def test_no_capable_provider_raises():
    ex = Executor({}, PriorityStrategy([]))
    with pytest.raises(NoProvidersConfiguredError):
        ex.run_search("q")


def test_emits_events_for_each_attempt():
    events: list[UsageEvent] = []
    ex = Executor(
        {"boom": _Boom(), "ok": _Ok()},
        PriorityStrategy(["boom", "ok"]),
        emit=events.append,
    )
    ex.run_search("q")
    assert [(e.provider, e.success) for e in events] == [("boom", False), ("ok", True)]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_executor.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.executor'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/executor.py`:
```python
from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TypeVar

from .adapters.base import SCRAPE, SEARCH, BaseAdapter
from .errors import AllProvidersFailedError, NoProvidersConfiguredError, ProviderError
from .models import Document, SearchResponse
from .routing.strategy import RoutingStrategy

T = TypeVar("T")


@dataclass
class UsageEvent:
    provider: str
    capability: str
    success: bool
    latency_ms: int
    error: str | None = None


class Executor:
    def __init__(
        self,
        adapters: Mapping[str, BaseAdapter],
        strategy: RoutingStrategy,
        emit: Callable[[UsageEvent], None] | None = None,
    ) -> None:
        self.adapters = dict(adapters)
        self.strategy = strategy
        self.emit = emit

    def _emit(self, event: UsageEvent) -> None:
        if self.emit is not None:
            self.emit(event)

    def _capable(self, capability: str) -> list[str]:
        return [name for name, a in self.adapters.items() if capability in a.capabilities]

    def run_search(self, query: str, max_results: int = 5) -> SearchResponse:
        return self._run(SEARCH, lambda a: a.search(query, max_results=max_results))

    def run_scrape(self, url: str) -> Document:
        return self._run(SCRAPE, lambda a: a.scrape(url))

    def _run(self, capability: str, call: Callable[[BaseAdapter], T]) -> T:
        plan = self.strategy.plan(capability, self._capable(capability))
        if not plan:
            raise NoProvidersConfiguredError(capability)
        attempts: list[ProviderError] = []
        for name in plan:
            adapter = self.adapters[name]
            t0 = time.perf_counter()
            try:
                result = call(adapter)
            except ProviderError as e:
                latency = int((time.perf_counter() - t0) * 1000)
                self._emit(UsageEvent(name, capability, False, latency, str(e)))
                attempts.append(e)
                continue
            latency = int((time.perf_counter() - t0) * 1000)
            self._emit(UsageEvent(name, capability, True, latency, None))
            return result
        raise AllProvidersFailedError(capability, attempts)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_executor.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/executor.py tests/test_executor.py
git commit -m "feat: add Executor with provider fallback and usage events"
```

---

### Task 9: Local config loader

**Files:**
- Create: `src/trawl/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: Write the failing test**

`tests/test_config.py`:
```python
import pytest

from trawl.config import (
    Config,
    ProviderConfig,
    load_config,
    resolve_api_key,
)
from trawl.errors import ConfigError

CONFIG_TOML = """
[providers.tavily]
enabled = true
api_key_env = "TAVILY_API_KEY"

[routing]
order = ["tavily"]
"""


def test_load_config_parses(tmp_path):
    p = tmp_path / "config.toml"
    p.write_text(CONFIG_TOML, encoding="utf-8")
    cfg = load_config(p)
    assert isinstance(cfg, Config)
    assert cfg.providers["tavily"].api_key_env == "TAVILY_API_KEY"
    assert cfg.providers["tavily"].enabled is True
    assert cfg.routing.order == ["tavily"]


def test_load_config_missing_file_raises(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.toml")


def test_load_config_invalid_toml_raises(tmp_path):
    p = tmp_path / "config.toml"
    p.write_text("this is = = not toml", encoding="utf-8")
    with pytest.raises(ConfigError):
        load_config(p)


def test_resolve_api_key_reads_env(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "secret")
    assert resolve_api_key(ProviderConfig(api_key_env="TAVILY_API_KEY")) == "secret"


def test_resolve_api_key_missing_raises(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ConfigError):
        resolve_api_key(ProviderConfig(api_key_env="TAVILY_API_KEY"))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.config'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/config.py`:
```python
from __future__ import annotations

import os
import tomllib
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from .errors import ConfigError


class ProviderConfig(BaseModel):
    api_key_env: str
    enabled: bool = True


class RoutingConfig(BaseModel):
    order: list[str] = Field(default_factory=list)


class Config(BaseModel):
    providers: dict[str, ProviderConfig] = Field(default_factory=dict)
    routing: RoutingConfig = Field(default_factory=RoutingConfig)


def default_config_path() -> Path:
    override = os.environ.get("TRAWL_CONFIG")
    if override:
        return Path(override)
    return Path.home() / ".trawl" / "config.toml"


def load_config(path: Path | None = None) -> Config:
    path = path or default_config_path()
    if not path.exists():
        raise ConfigError(f"No config found at {path}. Create it or run `trawl login` (later slice).")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"Invalid TOML in {path}: {e}") from e
    try:
        return Config.model_validate(data)
    except ValidationError as e:
        raise ConfigError(f"Invalid config structure in {path}: {e}") from e


def resolve_api_key(provider: ProviderConfig) -> str:
    key = os.environ.get(provider.api_key_env, "")
    if not key:
        raise ConfigError(f"Environment variable {provider.api_key_env} is not set")
    return key
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_config.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/config.py tests/test_config.py
git commit -m "feat: add local TOML config loader and env-var key resolution"
```

---

### Task 10: Engine wiring

**Files:**
- Create: `src/trawl/engine.py`
- Test: `tests/test_engine.py`

- [ ] **Step 1: Write the failing test**

`tests/test_engine.py`:
```python
import pytest

from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.errors import ConfigError
from trawl.models import SearchResponse, SearchResult


class FakeAdapter(BaseAdapter):
    name = "fake"
    capabilities = frozenset({SEARCH})

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider="fake", latency_ms=1,
            results=[SearchResult(title="t", url="u", provider="fake")],
        )


def _write_config(tmp_path, body):
    p = tmp_path / "config.toml"
    p.write_text(body, encoding="utf-8")
    return p


def test_from_config_wires_and_searches(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", FakeAdapter)
    monkeypatch.setenv("FAKE_KEY", "k")
    p = _write_config(
        tmp_path,
        '[providers.fake]\nenabled = true\napi_key_env = "FAKE_KEY"\n[routing]\norder = ["fake"]\n',
    )
    eng = Engine.from_config(p, emit=None)
    resp = eng.search("hello")
    assert resp.provider == "fake"


def test_from_config_missing_env_key_raises(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", FakeAdapter)
    monkeypatch.delenv("FAKE_KEY", raising=False)
    p = _write_config(
        tmp_path,
        '[providers.fake]\nenabled = true\napi_key_env = "FAKE_KEY"\n',
    )
    with pytest.raises(ConfigError):
        Engine.from_config(p, emit=None)


def test_provider_status_reports_active(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", FakeAdapter)
    monkeypatch.setenv("FAKE_KEY", "k")
    p = _write_config(
        tmp_path,
        '[providers.fake]\nenabled = true\napi_key_env = "FAKE_KEY"\n[routing]\norder = ["fake"]\n',
    )
    eng = Engine.from_config(p, emit=None)
    status = eng.provider_status()
    assert status == [
        {"provider": "fake", "enabled": True, "active": True, "capabilities": ["search"]}
    ]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_engine.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.engine'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/engine.py`:
```python
from __future__ import annotations

import sys
from pathlib import Path

from .adapters import ADAPTER_REGISTRY
from .adapters.base import BaseAdapter
from .config import Config, load_config, resolve_api_key
from .errors import ConfigError
from .executor import Executor, UsageEvent
from .models import Document, SearchResponse
from .routing.strategy import PriorityStrategy


def _default_emit(event: UsageEvent) -> None:
    # Slice 1: log usage events to stderr. Cloud reporting lands in a later slice.
    status = "ok" if event.success else "fail"
    suffix = f" err={event.error}" if event.error else ""
    print(f"[usage] {event.provider} {event.capability} {status} {event.latency_ms}ms{suffix}", file=sys.stderr)


class Engine:
    def __init__(self, adapters: dict[str, BaseAdapter], executor: Executor, config: Config) -> None:
        self.adapters = adapters
        self.executor = executor
        self.config = config

    @classmethod
    def from_config(cls, path: Path | None = None, *, emit=_default_emit) -> "Engine":
        config = load_config(path)
        adapters: dict[str, BaseAdapter] = {}
        for name, provider_cfg in config.providers.items():
            if not provider_cfg.enabled:
                continue
            if name not in ADAPTER_REGISTRY:
                raise ConfigError(f"Unknown provider '{name}' (no adapter registered)")
            api_key = resolve_api_key(provider_cfg)
            adapters[name] = ADAPTER_REGISTRY[name](api_key)
        order = config.routing.order or list(adapters.keys())
        executor = Executor(adapters, PriorityStrategy(order), emit=emit)
        return cls(adapters, executor, config)

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        return self.executor.run_search(query, max_results=max_results)

    def scrape(self, url: str) -> Document:
        return self.executor.run_scrape(url)

    def provider_status(self) -> list[dict]:
        out: list[dict] = []
        for name, provider_cfg in self.config.providers.items():
            active = name in self.adapters
            out.append(
                {
                    "provider": name,
                    "enabled": provider_cfg.enabled,
                    "active": active,
                    "capabilities": sorted(self.adapters[name].capabilities) if active else [],
                }
            )
        return out
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_engine.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/engine.py tests/test_engine.py
git commit -m "feat: add Engine wiring config to adapters, router, and executor"
```

---

### Task 11: CLI (Typer)

**Files:**
- Create: `src/trawl/cli.py`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write the failing test**

`tests/test_cli.py`:
```python
from typer.testing import CliRunner

import trawl.cli as cli_mod
from trawl.cli import app
from trawl.errors import ConfigError
from trawl.models import Document, SearchResponse, SearchResult

runner = CliRunner()


class FakeEngine:
    def search(self, query, max_results=5):
        return SearchResponse(
            query=query, provider="fake", latency_ms=2,
            results=[SearchResult(title="T", url="https://x", snippet="s", provider="fake")],
        )

    def scrape(self, url):
        return Document(url=url, title="T", markdown="# hi", provider="fake", latency_ms=2)

    def provider_status(self):
        return [{"provider": "fake", "enabled": True, "active": True, "capabilities": ["search", "scrape"]}]


def test_search_json(monkeypatch):
    monkeypatch.setattr(cli_mod, "_load_engine", lambda: FakeEngine())
    res = runner.invoke(app, ["search", "hello", "--json"])
    assert res.exit_code == 0
    assert '"provider": "fake"' in res.stdout


def test_scrape_outputs_markdown(monkeypatch):
    monkeypatch.setattr(cli_mod, "_load_engine", lambda: FakeEngine())
    res = runner.invoke(app, ["scrape", "https://x"])
    assert res.exit_code == 0
    assert "# hi" in res.stdout


def test_status_lists_providers(monkeypatch):
    monkeypatch.setattr(cli_mod, "_load_engine", lambda: FakeEngine())
    res = runner.invoke(app, ["status"])
    assert res.exit_code == 0
    assert "fake" in res.stdout


def test_search_error_exits_nonzero(monkeypatch):
    def boom():
        raise ConfigError("no config")

    monkeypatch.setattr(cli_mod, "_load_engine", boom)
    res = runner.invoke(app, ["search", "hello"])
    assert res.exit_code == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.cli'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/cli.py`:
```python
from __future__ import annotations

import typer

from .engine import Engine
from .errors import TrawlError

app = typer.Typer(add_completion=False, help="trawl — one net across every web-data provider.")


def _load_engine() -> Engine:
    return Engine.from_config()


@app.command()
def search(
    query: str,
    max_results: int = typer.Option(5, "--max-results", "-n"),
    json: bool = typer.Option(False, "--json", help="Emit normalized JSON."),
) -> None:
    """Search the web across configured providers."""
    try:
        engine = _load_engine()
        resp = engine.search(query, max_results=max_results)
    except TrawlError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1)
    if json:
        typer.echo(resp.model_dump_json(indent=2))
        return
    typer.secho(f"{len(resp.results)} results via {resp.provider} ({resp.latency_ms}ms)", fg="cyan")
    for i, r in enumerate(resp.results, 1):
        typer.echo(f"{i}. {r.title}\n   {r.url}\n   {r.snippet[:140]}")


@app.command()
def scrape(
    url: str,
    json: bool = typer.Option(False, "--json", help="Emit normalized JSON."),
) -> None:
    """Fetch clean content for a URL via the best configured provider."""
    try:
        engine = _load_engine()
        doc = engine.scrape(url)
    except TrawlError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1)
    if json:
        typer.echo(doc.model_dump_json(indent=2))
        return
    typer.secho(f"scraped {doc.url} via {doc.provider} ({doc.latency_ms}ms)", fg="cyan")
    typer.echo(doc.markdown)


@app.command()
def status() -> None:
    """Show configured providers and whether each is active."""
    try:
        engine = _load_engine()
    except TrawlError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1)
    for s in engine.provider_status():
        if not s["enabled"]:
            flag = "disabled"
        elif s["active"]:
            flag = "on"
        else:
            flag = "no-key"
        typer.echo(f"{s['provider']:<12} {flag:<10} {','.join(s['capabilities'])}")


@app.command()
def serve(
    mcp: bool = typer.Option(True, "--mcp/--no-mcp", help="Run the MCP server over stdio."),
) -> None:
    """Run trawl as a local server. Slice 1 supports the MCP stdio server."""
    from .mcp_server import run_stdio

    run_stdio()


def main() -> None:
    app()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/cli.py tests/test_cli.py
git commit -m "feat: add Typer CLI (search/scrape/status/serve)"
```

---

### Task 12: MCP server

**Files:**
- Create: `src/trawl/mcp_server.py`
- Test: `tests/test_mcp_server.py`

- [ ] **Step 1: Write the failing test**

`tests/test_mcp_server.py`:
```python
from trawl.mcp_server import do_scrape_url, do_web_search
from trawl.models import Document, SearchResponse, SearchResult


class FakeEngine:
    def search(self, query, max_results=5):
        return SearchResponse(
            query=query, provider="fake", latency_ms=1,
            results=[SearchResult(title="T", url="u", provider="fake")],
        )

    def scrape(self, url):
        return Document(url=url, markdown="md", provider="fake", latency_ms=1)


def test_do_web_search_returns_dict():
    out = do_web_search(FakeEngine(), "q", 3)
    assert out["provider"] == "fake"
    assert out["results"][0]["url"] == "u"


def test_do_scrape_url_returns_dict():
    out = do_scrape_url(FakeEngine(), "u")
    assert out["markdown"] == "md"
    assert out["provider"] == "fake"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_mcp_server.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.mcp_server'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/mcp_server.py`:
```python
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from .engine import Engine

_engine: Engine | None = None


def _get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = Engine.from_config()
    return _engine


def do_web_search(engine: Engine, query: str, max_results: int = 5) -> dict:
    return engine.search(query, max_results=max_results).model_dump()


def do_scrape_url(engine: Engine, url: str) -> dict:
    return engine.scrape(url).model_dump()


mcp = FastMCP("trawl")


@mcp.tool()
def web_search(query: str, max_results: int = 5) -> dict:
    """Search the web across configured providers; returns normalized results."""
    return do_web_search(_get_engine(), query, max_results)


@mcp.tool()
def scrape_url(url: str) -> dict:
    """Fetch clean content for a URL via the best configured provider."""
    return do_scrape_url(_get_engine(), url)


def run_stdio() -> None:
    mcp.run()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_mcp_server.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/mcp_server.py tests/test_mcp_server.py
git commit -m "feat: add MCP server exposing web_search and scrape_url tools"
```

---

### Task 13: End-to-end integration + quickstart README

**Files:**
- Create: `tests/test_end_to_end.py`
- Create: `README.md`

- [ ] **Step 1: Write the failing test**

`tests/test_end_to_end.py`:
```python
import httpx
import respx

from trawl.engine import Engine


@respx.mock
def test_end_to_end_search_through_tavily(tmp_path, monkeypatch):
    respx.post("https://api.tavily.com/search").mock(
        return_value=httpx.Response(200, json={
            "query": "q",
            "results": [{"title": "T", "url": "https://e.com", "content": "c", "score": 0.5}],
        })
    )
    monkeypatch.setenv("TAVILY_API_KEY", "k")
    p = tmp_path / "config.toml"
    p.write_text(
        '[providers.tavily]\nenabled = true\napi_key_env = "TAVILY_API_KEY"\n'
        '[routing]\norder = ["tavily"]\n',
        encoding="utf-8",
    )
    eng = Engine.from_config(p, emit=None)
    resp = eng.search("q")
    assert resp.provider == "tavily"
    assert resp.results[0].url == "https://e.com"


@respx.mock
def test_end_to_end_scrape_through_tavily(tmp_path, monkeypatch):
    respx.post("https://api.tavily.com/extract").mock(
        return_value=httpx.Response(200, json={
            "results": [{"url": "https://e.com", "raw_content": "# Title"}],
            "failed_results": [],
        })
    )
    monkeypatch.setenv("TAVILY_API_KEY", "k")
    p = tmp_path / "config.toml"
    p.write_text(
        '[providers.tavily]\nenabled = true\napi_key_env = "TAVILY_API_KEY"\n'
        '[routing]\norder = ["tavily"]\n',
        encoding="utf-8",
    )
    eng = Engine.from_config(p, emit=None)
    doc = eng.scrape("https://e.com")
    assert doc.provider == "tavily"
    assert doc.markdown == "# Title"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_end_to_end.py -v`
Expected: PASS already? No — it exercises real wiring; it should PASS since all units exist. If anything is mis-wired it FAILS here. Run it; if it fails, fix the wiring bug it surfaces before continuing.

- [ ] **Step 3: Write the quickstart README**

`README.md`:
```markdown
# trawl

> One net across every web-data provider — routed to the best one.

trawl is the open-source web-data layer for AI agents: one CLI / SDK / **MCP server** that
connects multiple search + scrape providers and routes each call to the best available one,
with automatic fallback. See [docs/](docs/README.md) for the full design.

## Install (dev)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

## Configure

Create `~/.trawl/config.toml` (or point `TRAWL_CONFIG` at a file):

```toml
[providers.tavily]
enabled = true
api_key_env = "TAVILY_API_KEY"

[routing]
order = ["tavily"]
```

Then set your key: `export TAVILY_API_KEY=tvly-...`

## Use

```bash
trawl search "best vector database 2026" --max-results 5
trawl scrape https://example.com
trawl status
```

## MCP server

Run `trawl serve` to expose `web_search` and `scrape_url` as MCP tools over stdio. Point any
MCP client (Claude Desktop, Cursor, etc.) at the command `trawl serve`.

## Test

```bash
pytest -v
```
```

- [ ] **Step 4: Run the full test suite**

Run: `pytest -v`
Expected: PASS — all tests green across every module.

- [ ] **Step 5: Commit**

```bash
git add tests/test_end_to_end.py README.md
git commit -m "test: add end-to-end integration; docs: add quickstart README"
```

---

## Definition of done (Slice 1)

- `pytest -v` is fully green.
- `trawl search "..."`, `trawl scrape <url>`, and `trawl status` work against a real Tavily key.
- `trawl serve` starts an MCP stdio server exposing `web_search` and `scrape_url`.
- Adding a second provider is purely additive: write `adapters/<name>.py` + register it — no
  changes to the executor, router, engine, or surfaces. This is the proof of the architecture.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** core engine ✓ (Tasks 2–10), adapter interface + 1 launch provider ✓
  (Tasks 4–6), `PriorityStrategy` ✓ (Task 7), executor w/ fallback ✓ (Task 8), local config ✓
  (Task 9), CLI ✓ (Task 11), `serve` HTTP+MCP → **MCP shipped this slice; HTTP REST is deferred
  to the next slice** (noted intentionally; MCP is the priority agent surface per
  [[decisions/0007-engine-form-factor|ADR-0007]]). Usage-event hook present (`emit`) as the
  metering seam ✓. Quota tracker, `QualityStrategy`, cloud, sync, dashboard correctly **out of
  scope** for Slice 1.
- **Placeholder scan:** none — every code/test step is complete.
- **Type consistency:** `SearchResult/SearchResponse/Document` fields, `BaseAdapter.search/scrape`
  signatures, `PriorityStrategy.plan`, `Executor.run_search/run_scrape`, `UsageEvent`,
  `Config/ProviderConfig/RoutingConfig`, `Engine.from_config/search/scrape/provider_status`, and
  `ADAPTER_REGISTRY` names are consistent across all tasks.

---
[[plans/README|Plans index]] · [[04-v1-scope|v1 Scope]] · [[03-architecture|Architecture]]
