---
title: "Slice 2 — More Providers + HTTP REST `serve` Implementation Plan"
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

# Slice 2 — More Providers + HTTP REST `serve` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the three remaining launch providers (Exa, Firecrawl, Serper) and an OpenAI-style local **HTTP REST** surface (`trawl serve --transport http`), all as thin additions over the existing Slice 1 engine — with no changes to the executor, router, or models.

**Architecture:** Each provider is an isolated `BaseAdapter` subclass registered in `ADAPTER_REGISTRY`; adding one touches nothing else (the Slice 1 proof). The HTTP surface is a FastAPI app built by `create_app(engine)` — a thin shell over the same `Engine`, exactly like the CLI and MCP server. Structured `TrawlError`s map to HTTP status codes via exception handlers. Serper is **search-only**, exercising the executor's capability filtering.

**Tech Stack:** Builds on Slice 1 (Python 3.11+, httpx, pydantic v2, typer, mcp, pytest, respx). Adds **FastAPI** + **uvicorn** for the HTTP surface; tests use `fastapi.testclient.TestClient`.

**Prerequisite:** [[plans/0001-slice-1-core-cli-mcp|Slice 1]] is implemented and its test suite is green. This plan assumes `src/trawl/...` and `tests/...` from Slice 1 exist.

**Scope note:** See [[04-v1-scope|docs/04-v1-scope.md]] and [[decisions/0004-surface|ADR-0004]]/[[decisions/0007-engine-form-factor|ADR-0007]]. Out of scope: cloud control plane, sync/login, quota tracker, `QualityStrategy`/benchmark, dashboard, billing (later slices).

---

## File Structure

```
src/trawl/adapters/
  exa.py            # NEW — ExaAdapter (search + scrape)
  firecrawl.py      # NEW — FirecrawlAdapter (search + scrape)
  serper.py         # NEW — SerperAdapter (search only)
  __init__.py       # MODIFY — register the three new adapters
src/trawl/
  http_server.py    # NEW — create_app(engine) FastAPI app + run_http()
  cli.py            # MODIFY — serve gains --transport http|mcp + --host/--port
pyproject.toml      # MODIFY — add fastapi + uvicorn deps
tests/
  test_exa_adapter.py        # NEW
  test_firecrawl_adapter.py  # NEW
  test_serper_adapter.py     # NEW
  test_adapter_contract.py   # NEW — meta-test over ADAPTER_REGISTRY
  test_http_server.py        # NEW
  test_cli_serve.py          # NEW
  test_http_end_to_end.py    # NEW
README.md                    # MODIFY — document HTTP serve + config sample
```

---

### Task 1: Exa adapter (search + scrape) + register + contract meta-test

**Files:**
- Create: `src/trawl/adapters/exa.py`
- Modify: `src/trawl/adapters/__init__.py`
- Test: `tests/test_exa_adapter.py`, `tests/test_adapter_contract.py`

- [ ] **Step 1: Write the failing tests**

`tests/test_exa_adapter.py`:
```python
import httpx
import pytest
import respx

from trawl.adapters import ADAPTER_REGISTRY
from trawl.adapters.exa import ExaAdapter
from trawl.errors import ProviderError


def test_registered():
    assert ADAPTER_REGISTRY["exa"] is ExaAdapter


@respx.mock
def test_search_normalizes():
    respx.post("https://api.exa.ai/search").mock(
        return_value=httpx.Response(200, json={
            "results": [
                {"title": "T", "url": "https://e.com", "text": "body text", "score": 0.7},
            ]
        })
    )
    resp = ExaAdapter("key").search("q", max_results=2)
    assert resp.provider == "exa"
    assert resp.results[0].url == "https://e.com"
    assert resp.results[0].raw_content == "body text"
    assert resp.results[0].score == 0.7


@respx.mock
def test_scrape_normalizes():
    respx.post("https://api.exa.ai/contents").mock(
        return_value=httpx.Response(200, json={
            "results": [{"url": "https://e.com", "title": "T", "text": "# Body"}]
        })
    )
    doc = ExaAdapter("key").scrape("https://e.com")
    assert doc.provider == "exa"
    assert doc.markdown == "# Body"
    assert doc.title == "T"


@respx.mock
def test_http_error_raises():
    respx.post("https://api.exa.ai/search").mock(return_value=httpx.Response(401, text="nope"))
    with pytest.raises(ProviderError) as ei:
        ExaAdapter("key").search("q")
    assert ei.value.status_code == 401
```

`tests/test_adapter_contract.py`:
```python
from trawl.adapters import ADAPTER_REGISTRY
from trawl.adapters.base import SCRAPE, SEARCH


def test_every_registered_adapter_meets_contract():
    assert ADAPTER_REGISTRY, "registry must not be empty"
    for name, cls in ADAPTER_REGISTRY.items():
        assert cls.name == name, f"{cls} name mismatch"
        assert cls.capabilities, f"{name} declares no capabilities"
        assert cls.capabilities <= {SEARCH, SCRAPE}, f"{name} has unknown capability"
        assert isinstance(cls.categories, tuple), f"{name} categories must be a tuple"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_exa_adapter.py tests/test_adapter_contract.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.adapters.exa'`.

- [ ] **Step 3: Write the Exa adapter**

`src/trawl/adapters/exa.py`:
```python
from __future__ import annotations

import time

import httpx

from ..errors import ProviderError
from ..models import Document, SearchResponse, SearchResult
from .base import SCRAPE, SEARCH, BaseAdapter


class ExaAdapter(BaseAdapter):
    name = "exa"
    capabilities = frozenset({SEARCH, SCRAPE})
    categories = ("web", "research")

    SEARCH_URL = "https://api.exa.ai/search"
    CONTENTS_URL = "https://api.exa.ai/contents"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key}

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        t0 = time.perf_counter()
        try:
            resp = self._client.post(
                self.SEARCH_URL,
                headers=self._headers(),
                json={"query": query, "numResults": max_results, "contents": {"text": True}},
            )
        except httpx.RequestError as e:
            raise ProviderError(self.name, f"request failed: {e}") from e
        if resp.status_code != 200:
            raise ProviderError(self.name, resp.text[:200], status_code=resp.status_code)
        data = resp.json()
        latency = int((time.perf_counter() - t0) * 1000)
        results = []
        for item in data.get("results", []):
            text = item.get("text") or ""
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item["url"],
                    provider=self.name,
                    snippet=text[:280],
                    score=item.get("score"),
                    raw_content=item.get("text"),
                )
            )
        return SearchResponse(query=query, provider=self.name, latency_ms=latency, results=results)

    def scrape(self, url: str) -> Document:
        t0 = time.perf_counter()
        try:
            resp = self._client.post(
                self.CONTENTS_URL,
                headers=self._headers(),
                json={"urls": [url], "text": True},
            )
        except httpx.RequestError as e:
            raise ProviderError(self.name, f"request failed: {e}") from e
        if resp.status_code != 200:
            raise ProviderError(self.name, resp.text[:200], status_code=resp.status_code)
        results = resp.json().get("results", [])
        if not results:
            raise ProviderError(self.name, "no content extracted")
        latency = int((time.perf_counter() - t0) * 1000)
        first = results[0]
        return Document(
            url=first.get("url", url),
            provider=self.name,
            latency_ms=latency,
            title=first.get("title"),
            markdown=first.get("text", ""),
        )
```

`src/trawl/adapters/__init__.py` (replace contents):
```python
from .base import SCRAPE, SEARCH, BaseAdapter
from .exa import ExaAdapter
from .tavily import TavilyAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    TavilyAdapter.name: TavilyAdapter,
    ExaAdapter.name: ExaAdapter,
}

__all__ = ["ADAPTER_REGISTRY", "BaseAdapter", "TavilyAdapter", "ExaAdapter", "SEARCH", "SCRAPE"]
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_exa_adapter.py tests/test_adapter_contract.py -v`
Expected: PASS (5 passed: 4 exa + 1 contract).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/adapters/exa.py src/trawl/adapters/__init__.py tests/test_exa_adapter.py tests/test_adapter_contract.py
git commit -m "feat: add Exa adapter (search+scrape) and adapter contract test"
```

---

### Task 2: Firecrawl adapter (search + scrape) + register

**Files:**
- Create: `src/trawl/adapters/firecrawl.py`
- Modify: `src/trawl/adapters/__init__.py`
- Test: `tests/test_firecrawl_adapter.py`

- [ ] **Step 1: Write the failing test**

`tests/test_firecrawl_adapter.py`:
```python
import httpx
import pytest
import respx

from trawl.adapters import ADAPTER_REGISTRY
from trawl.adapters.firecrawl import FirecrawlAdapter
from trawl.errors import ProviderError


def test_registered():
    assert ADAPTER_REGISTRY["firecrawl"] is FirecrawlAdapter


@respx.mock
def test_search_normalizes():
    respx.post("https://api.firecrawl.dev/v1/search").mock(
        return_value=httpx.Response(200, json={
            "success": True,
            "data": [
                {"title": "T", "url": "https://e.com", "description": "desc", "markdown": "# md"},
            ],
        })
    )
    resp = FirecrawlAdapter("key").search("q", max_results=3)
    assert resp.provider == "firecrawl"
    assert resp.results[0].snippet == "desc"
    assert resp.results[0].raw_content == "# md"


@respx.mock
def test_scrape_normalizes():
    respx.post("https://api.firecrawl.dev/v1/scrape").mock(
        return_value=httpx.Response(200, json={
            "success": True,
            "data": {"markdown": "# Heading", "metadata": {"title": "T"}},
        })
    )
    doc = FirecrawlAdapter("key").scrape("https://e.com")
    assert doc.markdown == "# Heading"
    assert doc.title == "T"


@respx.mock
def test_unsuccessful_response_raises():
    respx.post("https://api.firecrawl.dev/v1/scrape").mock(
        return_value=httpx.Response(200, json={"success": False, "error": "blocked"})
    )
    with pytest.raises(ProviderError) as ei:
        FirecrawlAdapter("key").scrape("https://e.com")
    assert "blocked" in str(ei.value)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_firecrawl_adapter.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.adapters.firecrawl'`.

- [ ] **Step 3: Write the Firecrawl adapter**

`src/trawl/adapters/firecrawl.py`:
```python
from __future__ import annotations

import time

import httpx

from ..errors import ProviderError
from ..models import Document, SearchResponse, SearchResult
from .base import SCRAPE, SEARCH, BaseAdapter


class FirecrawlAdapter(BaseAdapter):
    name = "firecrawl"
    capabilities = frozenset({SEARCH, SCRAPE})
    categories = ("web",)

    SEARCH_URL = "https://api.firecrawl.dev/v1/search"
    SCRAPE_URL = "https://api.firecrawl.dev/v1/scrape"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    def _post(self, url: str, payload: dict) -> dict:
        try:
            resp = self._client.post(url, headers=self._headers(), json=payload)
        except httpx.RequestError as e:
            raise ProviderError(self.name, f"request failed: {e}") from e
        if resp.status_code != 200:
            raise ProviderError(self.name, resp.text[:200], status_code=resp.status_code)
        data = resp.json()
        if not data.get("success", False):
            raise ProviderError(self.name, data.get("error", "request unsuccessful"))
        return data

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        t0 = time.perf_counter()
        data = self._post(self.SEARCH_URL, {"query": query, "limit": max_results})
        latency = int((time.perf_counter() - t0) * 1000)
        results = [
            SearchResult(
                title=item.get("title", ""),
                url=item["url"],
                provider=self.name,
                snippet=item.get("description", ""),
                raw_content=item.get("markdown"),
            )
            for item in data.get("data", [])
        ]
        return SearchResponse(query=query, provider=self.name, latency_ms=latency, results=results)

    def scrape(self, url: str) -> Document:
        t0 = time.perf_counter()
        data = self._post(self.SCRAPE_URL, {"url": url, "formats": ["markdown"]})
        latency = int((time.perf_counter() - t0) * 1000)
        doc = data.get("data", {})
        return Document(
            url=url,
            provider=self.name,
            latency_ms=latency,
            title=(doc.get("metadata") or {}).get("title"),
            markdown=doc.get("markdown", ""),
        )
```

`src/trawl/adapters/__init__.py` (replace contents):
```python
from .base import SCRAPE, SEARCH, BaseAdapter
from .exa import ExaAdapter
from .firecrawl import FirecrawlAdapter
from .tavily import TavilyAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    TavilyAdapter.name: TavilyAdapter,
    ExaAdapter.name: ExaAdapter,
    FirecrawlAdapter.name: FirecrawlAdapter,
}

__all__ = [
    "ADAPTER_REGISTRY", "BaseAdapter",
    "TavilyAdapter", "ExaAdapter", "FirecrawlAdapter",
    "SEARCH", "SCRAPE",
]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_firecrawl_adapter.py tests/test_adapter_contract.py -v`
Expected: PASS (4 firecrawl + 1 contract).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/adapters/firecrawl.py src/trawl/adapters/__init__.py tests/test_firecrawl_adapter.py
git commit -m "feat: add Firecrawl adapter (search+scrape)"
```

---

### Task 3: Serper adapter (search-only) + capability-filtering test

**Files:**
- Create: `src/trawl/adapters/serper.py`
- Modify: `src/trawl/adapters/__init__.py`
- Test: `tests/test_serper_adapter.py`

- [ ] **Step 1: Write the failing test**

`tests/test_serper_adapter.py`:
```python
import httpx
import pytest
import respx

from trawl.adapters import ADAPTER_REGISTRY
from trawl.adapters.base import SCRAPE, SEARCH
from trawl.adapters.serper import SerperAdapter
from trawl.errors import NoProvidersConfiguredError
from trawl.executor import Executor
from trawl.routing.strategy import PriorityStrategy


def test_registered_and_search_only():
    assert ADAPTER_REGISTRY["serper"] is SerperAdapter
    assert SerperAdapter.capabilities == frozenset({SEARCH})
    assert SCRAPE not in SerperAdapter.capabilities


@respx.mock
def test_search_normalizes():
    respx.post("https://google.serper.dev/search").mock(
        return_value=httpx.Response(200, json={
            "organic": [
                {"title": "T", "link": "https://e.com", "snippet": "snip", "position": 1},
            ]
        })
    )
    resp = SerperAdapter("key").search("q", max_results=5)
    assert resp.provider == "serper"
    assert resp.results[0].url == "https://e.com"
    assert resp.results[0].snippet == "snip"


def test_executor_skips_serper_for_scrape():
    # Serper has no scrape capability → executor finds no capable provider.
    ex = Executor({"serper": SerperAdapter("key")}, PriorityStrategy(["serper"]))
    with pytest.raises(NoProvidersConfiguredError):
        ex.run_scrape("https://e.com")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_serper_adapter.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.adapters.serper'`.

- [ ] **Step 3: Write the Serper adapter**

`src/trawl/adapters/serper.py`:
```python
from __future__ import annotations

import time

import httpx

from ..errors import ProviderError
from ..models import SearchResponse, SearchResult
from .base import SEARCH, BaseAdapter


class SerperAdapter(BaseAdapter):
    name = "serper"
    capabilities = frozenset({SEARCH})  # SERP only — no scrape
    categories = ("web", "news")

    SEARCH_URL = "https://google.serper.dev/search"

    def _headers(self) -> dict[str, str]:
        return {"X-API-KEY": self.api_key}

    def search(self, query: str, *, max_results: int = 5) -> SearchResponse:
        t0 = time.perf_counter()
        try:
            resp = self._client.post(
                self.SEARCH_URL,
                headers=self._headers(),
                json={"q": query, "num": max_results},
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
                url=item["link"],
                provider=self.name,
                snippet=item.get("snippet", ""),
            )
            for item in data.get("organic", [])
        ]
        return SearchResponse(query=query, provider=self.name, latency_ms=latency, results=results)
```

`src/trawl/adapters/__init__.py` (replace contents):
```python
from .base import SCRAPE, SEARCH, BaseAdapter
from .exa import ExaAdapter
from .firecrawl import FirecrawlAdapter
from .serper import SerperAdapter
from .tavily import TavilyAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    TavilyAdapter.name: TavilyAdapter,
    ExaAdapter.name: ExaAdapter,
    FirecrawlAdapter.name: FirecrawlAdapter,
    SerperAdapter.name: SerperAdapter,
}

__all__ = [
    "ADAPTER_REGISTRY", "BaseAdapter",
    "TavilyAdapter", "ExaAdapter", "FirecrawlAdapter", "SerperAdapter",
    "SEARCH", "SCRAPE",
]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_serper_adapter.py tests/test_adapter_contract.py -v`
Expected: PASS (3 serper + 1 contract).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/adapters/serper.py src/trawl/adapters/__init__.py tests/test_serper_adapter.py
git commit -m "feat: add Serper (search-only) adapter; verify capability filtering"
```

---

### Task 4: HTTP server skeleton (`create_app`, /healthz, /v1/status)

**Files:**
- Modify: `pyproject.toml` (add fastapi + uvicorn)
- Create: `src/trawl/http_server.py`
- Test: `tests/test_http_server.py`

- [ ] **Step 1: Add dependencies**

In `pyproject.toml`, replace the `dependencies = [...]` list with:
```toml
dependencies = [
    "httpx>=0.27",
    "pydantic>=2.5",
    "typer>=0.12",
    "mcp>=1.2",
    "fastapi>=0.110",
    "uvicorn>=0.29",
]
```

Then run: `pip install -e ".[dev]"`
Expected: installs fastapi + uvicorn with no errors.

- [ ] **Step 2: Write the failing test**

`tests/test_http_server.py`:
```python
from fastapi.testclient import TestClient

from trawl.http_server import create_app
from trawl.models import Document, SearchResponse, SearchResult


class FakeEngine:
    def search(self, query, max_results=5):
        return SearchResponse(
            query=query, provider="fake", latency_ms=3,
            results=[SearchResult(title="T", url="https://x", snippet="s", provider="fake")],
        )

    def scrape(self, url):
        return Document(url=url, title="T", markdown="# hi", provider="fake", latency_ms=3)

    def provider_status(self):
        return [{"provider": "fake", "enabled": True, "active": True, "capabilities": ["search"]}]


def _client():
    return TestClient(create_app(FakeEngine()))


def test_healthz():
    r = _client().get("/healthz")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_status():
    r = _client().get("/v1/status")
    assert r.status_code == 200
    assert r.json()[0]["provider"] == "fake"
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_http_server.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.http_server'`.

- [ ] **Step 4: Write the HTTP server skeleton**

`src/trawl/http_server.py`:
```python
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .engine import Engine
from .errors import (
    AllProvidersFailedError,
    ConfigError,
    NoProvidersConfiguredError,
    TrawlError,
)


class SearchRequest(BaseModel):
    query: str
    max_results: int = 5


class ScrapeRequest(BaseModel):
    url: str


def create_app(engine: Engine) -> FastAPI:
    app = FastAPI(title="trawl", version="0.0.1")

    @app.exception_handler(NoProvidersConfiguredError)
    async def _no_providers(request, exc: NoProvidersConfiguredError):
        return JSONResponse(status_code=400, content={"error": str(exc), "capability": exc.capability})

    @app.exception_handler(AllProvidersFailedError)
    async def _all_failed(request, exc: AllProvidersFailedError):
        return JSONResponse(
            status_code=502,
            content={
                "error": str(exc),
                "capability": exc.capability,
                "attempts": [str(a) for a in exc.attempts],
            },
        )

    @app.exception_handler(ConfigError)
    async def _config(request, exc: ConfigError):
        return JSONResponse(status_code=400, content={"error": str(exc)})

    @app.exception_handler(TrawlError)
    async def _trawl(request, exc: TrawlError):
        return JSONResponse(status_code=500, content={"error": str(exc)})

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/v1/status")
    def status():
        return engine.provider_status()

    return app


def run_http(host: str = "127.0.0.1", port: int = 8731) -> None:
    import uvicorn

    uvicorn.run(create_app(Engine.from_config()), host=host, port=port)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_http_server.py -v`
Expected: PASS (2 passed).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/trawl/http_server.py tests/test_http_server.py
git commit -m "feat: add FastAPI HTTP server skeleton (healthz, status)"
```

---

### Task 5: HTTP search/scrape endpoints + error mapping

**Files:**
- Modify: `src/trawl/http_server.py` (add routes)
- Test: `tests/test_http_server.py` (append)

- [ ] **Step 1: Write the failing tests (append)**

Append to `tests/test_http_server.py`:
```python
import pytest

from trawl.errors import AllProvidersFailedError, ProviderError


class FailingEngine:
    def search(self, query, max_results=5):
        raise AllProvidersFailedError("search", [ProviderError("tavily", "down")])

    def scrape(self, url):
        raise AllProvidersFailedError("scrape", [ProviderError("exa", "boom")])

    def provider_status(self):
        return []


def test_search_ok():
    r = _client().post("/v1/search", json={"query": "hello", "max_results": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["provider"] == "fake"
    assert body["results"][0]["url"] == "https://x"


def test_scrape_ok():
    r = _client().post("/v1/scrape", json={"url": "https://x"})
    assert r.status_code == 200
    assert r.json()["markdown"] == "# hi"


def test_search_all_failed_maps_to_502():
    client = TestClient(create_app(FailingEngine()))
    r = client.post("/v1/search", json={"query": "hello"})
    assert r.status_code == 502
    assert r.json()["capability"] == "search"
    assert "tavily" in r.json()["attempts"][0]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_http_server.py -k "ok or 502" -v`
Expected: FAIL — 404 Not Found (routes `/v1/search` and `/v1/scrape` don't exist yet).

- [ ] **Step 3: Add the routes**

In `src/trawl/http_server.py`, inside `create_app`, add these routes right before `return app`:
```python
    @app.post("/v1/search")
    def search(req: SearchRequest):
        return engine.search(req.query, max_results=req.max_results).model_dump()

    @app.post("/v1/scrape")
    def scrape(req: ScrapeRequest):
        return engine.scrape(req.url).model_dump()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_http_server.py -v`
Expected: PASS (5 passed — healthz, status, search_ok, scrape_ok, 502).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/http_server.py tests/test_http_server.py
git commit -m "feat: add /v1/search and /v1/scrape endpoints with error mapping"
```

---

### Task 6: Wire `trawl serve --transport http|mcp`

**Files:**
- Modify: `src/trawl/cli.py` (replace the Slice 1 `serve` command)
- Test: `tests/test_cli_serve.py`

- [ ] **Step 1: Write the failing test**

`tests/test_cli_serve.py`:
```python
from typer.testing import CliRunner

import trawl.cli as cli_mod
import trawl.http_server as http_mod
import trawl.mcp_server as mcp_mod
from trawl.cli import app

runner = CliRunner()


def test_serve_mcp_default(monkeypatch):
    calls = []
    monkeypatch.setattr(mcp_mod, "run_stdio", lambda: calls.append("mcp"))
    res = runner.invoke(app, ["serve"])
    assert res.exit_code == 0
    assert calls == ["mcp"]


def test_serve_http(monkeypatch):
    calls = []
    monkeypatch.setattr(http_mod, "run_http", lambda host, port: calls.append((host, port)))
    res = runner.invoke(app, ["serve", "--transport", "http", "--host", "0.0.0.0", "--port", "9000"])
    assert res.exit_code == 0
    assert calls == [("0.0.0.0", 9000)]


def test_serve_unknown_transport():
    res = runner.invoke(app, ["serve", "--transport", "carrier-pigeon"])
    assert res.exit_code == 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli_serve.py -v`
Expected: FAIL — the Slice 1 `serve` has no `--transport`; `--transport` is rejected or `run_http` isn't called.

- [ ] **Step 3: Replace the `serve` command in `src/trawl/cli.py`**

Replace the entire existing `serve` function (from Slice 1) with:
```python
@app.command()
def serve(
    transport: str = typer.Option("mcp", "--transport", "-t", help="Transport: mcp | http"),
    host: str = typer.Option("127.0.0.1", "--host", help="HTTP bind host (http transport)."),
    port: int = typer.Option(8731, "--port", help="HTTP bind port (http transport)."),
) -> None:
    """Run trawl as a local server: an MCP stdio server or an HTTP REST endpoint."""
    if transport == "mcp":
        from .mcp_server import run_stdio

        run_stdio()
    elif transport == "http":
        from .http_server import run_http

        run_http(host=host, port=port)
    else:
        typer.echo(f"error: unknown transport '{transport}' (use mcp | http)", err=True)
        raise typer.Exit(2)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli_serve.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/cli.py tests/test_cli_serve.py
git commit -m "feat: serve supports --transport http|mcp with host/port"
```

---

### Task 7: HTTP end-to-end (config → engine → HTTP) + README/config update

**Files:**
- Create: `tests/test_http_end_to_end.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing test**

`tests/test_http_end_to_end.py`:
```python
from fastapi.testclient import TestClient

from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.http_server import create_app
from trawl.models import SearchResponse, SearchResult


class FakeAdapter(BaseAdapter):
    name = "fake"
    capabilities = frozenset({SEARCH})

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider="fake", latency_ms=1,
            results=[SearchResult(title="t", url="https://u", provider="fake")],
        )


def test_config_to_engine_to_http(tmp_path, monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", FakeAdapter)
    monkeypatch.setenv("FAKE_KEY", "k")
    p = tmp_path / "config.toml"
    p.write_text(
        '[providers.fake]\nenabled = true\napi_key_env = "FAKE_KEY"\n[routing]\norder = ["fake"]\n',
        encoding="utf-8",
    )
    engine = Engine.from_config(p, emit=None)
    client = TestClient(create_app(engine))
    r = client.post("/v1/search", json={"query": "hello"})
    assert r.status_code == 200
    assert r.json()["provider"] == "fake"
    assert r.json()["results"][0]["url"] == "https://u"
```

- [ ] **Step 2: Run test to verify it passes**

Run: `pytest tests/test_http_end_to_end.py -v`
Expected: PASS — exercises the full wiring (config → registry → engine → executor → FastAPI). If it fails, fix the wiring bug it surfaces.

- [ ] **Step 3: Update the README (providers + HTTP serve)**

In `README.md`, replace the `## Configure` TOML block with the full 4-provider sample:
```toml
[providers.tavily]
enabled = true
api_key_env = "TAVILY_API_KEY"

[providers.exa]
enabled = true
api_key_env = "EXA_API_KEY"

[providers.firecrawl]
enabled = true
api_key_env = "FIRECRAWL_API_KEY"

[providers.serper]
enabled = true
api_key_env = "SERPER_API_KEY"

[routing]
# Try in this order; the executor falls back on failure and skips providers
# that don't support the requested capability (e.g. serper has no scrape).
order = ["exa", "tavily", "firecrawl", "serper"]
```

And replace the `## MCP server` section with:
```markdown
## Run a server

trawl serves the same engine over two transports:

```bash
trawl serve                      # MCP server over stdio (default)
trawl serve --transport http     # OpenAI-style local HTTP API on 127.0.0.1:8731
```

HTTP endpoints: `GET /healthz`, `GET /v1/status`, `POST /v1/search` (`{"query","max_results"}`),
`POST /v1/scrape` (`{"url"}`). Point any MCP client (Claude Desktop, Cursor) at `trawl serve`.
```

- [ ] **Step 4: Run the full suite**

Run: `pytest -v`
Expected: PASS — all Slice 1 + Slice 2 tests green.

- [ ] **Step 5: Commit**

```bash
git add tests/test_http_end_to_end.py README.md
git commit -m "test: HTTP end-to-end; docs: document 4 providers and http serve"
```

---

## Definition of done (Slice 2)

- `pytest -v` fully green (Slice 1 + Slice 2).
- Four providers registered: **tavily, exa, firecrawl, serper**; the adapter contract test passes for all.
- `trawl serve --transport http` exposes `/healthz`, `/v1/status`, `/v1/search`, `/v1/scrape`; `trawl serve` still runs MCP.
- Serper (search-only) is correctly skipped for scrape — capability filtering proven.
- **No changes** were needed to `executor.py`, `routing/strategy.py`, `models.py`, or `engine.py` to add three providers and a whole new surface — the architecture proof from Slice 1 holds.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** remaining launch providers (Exa, Firecrawl, Serper) ✓ (Tasks 1–3); `serve` HTTP REST endpoint — the piece deferred in Slice 1 — ✓ (Tasks 4–6); capability filtering for a search-only provider ✓ (Task 3); adapter contract enforcement for the open-core community-adapter story ✓ (Task 1). Out of scope (cloud/sync/quota/benchmark/dashboard) untouched.
- **Placeholder scan:** none — every code/test step is complete.
- **Type consistency:** all adapters subclass `BaseAdapter` and return the Slice 1 `SearchResponse`/`Document`; `create_app(engine)`/`run_http(host, port)`, `SearchRequest`/`ScrapeRequest`, and the `serve --transport` signature are consistent across tasks; error classes (`NoProvidersConfiguredError`, `AllProvidersFailedError`, `ConfigError`, `TrawlError`) match Slice 1.
- **External API note:** provider request/response shapes (Exa `contents`, Firecrawl `success`/`data`, Serper `organic`) reflect current public APIs; all tests mock them via `respx`, so a real-world field drift is caught by the adapter's normalization, not by unmocked calls. Verify against live docs when wiring real keys.

---
[[plans/README|Plans index]] · [[plans/0001-slice-1-core-cli-mcp|Slice 1]] · [[03-architecture|Architecture]]
