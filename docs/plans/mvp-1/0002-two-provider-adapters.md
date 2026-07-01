---
title: "MVP 1 Slice 2 - Two Provider Adapters Implementation Plan"
tags:
  - type/project
  - status/evergreen
  - topic/backend
  - topic/ai
  - topic/open-source
  - ai/ready
source: derived from docs/plans/0002-slice-2-providers-http.md and MVP product spec
created: 2026-07-01
updated: 2026-07-01
---

# MVP 1 Slice 2 - Two Provider Adapters Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two real MVP provider adapters, Firecrawl and Exa, behind the Slice 1 adapter
interface.

**Architecture:** Each provider is an isolated `BaseAdapter` subclass registered in
`ADAPTER_REGISTRY`. The engine, router, executor, CLI, and MCP server do not change except for
using the expanded registry.

**Tech Stack:** Builds on MVP 1 Slice 1. Uses `httpx` for provider HTTP calls, `respx` for mocked
HTTP tests, and optional live tests gated behind `FIRECRAWL_API_KEY` and `EXA_API_KEY`.

**Derived From:** [[plans/0002-slice-2-providers-http|Slice 2 - More Providers + HTTP REST serve]],
trimmed to only Firecrawl and Exa. HTTP REST `serve` and Serper are explicitly deferred.

---

## File Structure

```text
src/trawl/providers/
  firecrawl.py
  exa.py
  __init__.py
tests/
  providers/
    test_firecrawl.py
    test_exa.py
  test_adapter_contract.py
```

## Task 1: Adapter Contract Meta-Test

**Files:**
- Create: `tests/test_adapter_contract.py`

- [ ] **Step 1: Write the registry contract test**

`tests/test_adapter_contract.py`:
```python
from trawl.providers import ADAPTER_REGISTRY
from trawl.providers.base import SCRAPE, SEARCH


def test_registry_contains_mvp_providers_after_slice_2():
    assert "firecrawl" in ADAPTER_REGISTRY
    assert "exa" in ADAPTER_REGISTRY


def test_registered_adapters_define_name_and_capabilities():
    for name, adapter_cls in ADAPTER_REGISTRY.items():
        assert adapter_cls.name == name
        assert adapter_cls.capabilities
        assert adapter_cls.capabilities <= {SEARCH, SCRAPE}
```

- [ ] **Step 2: Run test to verify it fails before adapters exist**

Run: `pytest tests/test_adapter_contract.py -v`

Expected: FAIL because `firecrawl` and `exa` are not registered yet.

## Task 2: Firecrawl Adapter

**Files:**
- Create: `src/trawl/providers/firecrawl.py`
- Modify: `src/trawl/providers/__init__.py`
- Test: `tests/providers/test_firecrawl.py`

- [ ] **Step 1: Write Firecrawl adapter tests**

`tests/providers/test_firecrawl.py`:
```python
import httpx
import pytest
import respx

from trawl.errors import ProviderError
from trawl.providers.firecrawl import FirecrawlAdapter


@respx.mock
def test_firecrawl_search_normalizes_results():
    respx.post("https://api.firecrawl.dev/v1/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "data": [
                    {"title": "A", "url": "https://a.com", "description": "Alpha"},
                    {"title": "B", "url": "https://b.com", "description": "Beta"},
                ]
            },
        )
    )

    response = FirecrawlAdapter("key").search("agent search", max_results=2)

    assert response.provider == "firecrawl"
    assert response.results[0].title == "A"
    assert response.results[0].snippet == "Alpha"
    assert response.metadata.provider == "firecrawl"


@respx.mock
def test_firecrawl_scrape_normalizes_document():
    respx.post("https://api.firecrawl.dev/v1/scrape").mock(
        return_value=httpx.Response(
            200,
            json={"data": {"metadata": {"title": "Post"}, "markdown": "# Post"}},
        )
    )

    document = FirecrawlAdapter("key").scrape("https://example.com/post")

    assert document.provider == "firecrawl"
    assert document.title == "Post"
    assert document.content == "# Post"
    assert document.content_format == "markdown"


@respx.mock
def test_firecrawl_http_error_raises_provider_error():
    respx.post("https://api.firecrawl.dev/v1/search").mock(return_value=httpx.Response(401, text="bad key"))

    with pytest.raises(ProviderError) as err:
        FirecrawlAdapter("key").search("q")

    assert err.value.provider == "firecrawl"
    assert err.value.status_code == 401
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/providers/test_firecrawl.py -v`

Expected: FAIL because `trawl.providers.firecrawl` does not exist.

- [ ] **Step 3: Implement Firecrawl adapter**

`src/trawl/providers/firecrawl.py`:
```python
from __future__ import annotations

import time

import httpx

from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult
from trawl.providers.base import SCRAPE, SEARCH, BaseAdapter


class FirecrawlAdapter(BaseAdapter):
    name = "firecrawl"
    capabilities = {SEARCH, SCRAPE}
    base_url = "https://api.firecrawl.dev/v1"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/search",
            headers=self._headers(),
            json={"query": query, "limit": max_results},
            timeout=30,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("firecrawl", "search", response.text, response.status_code)

        data = response.json().get("data", [])
        results = [
            SearchResult(
                title=item.get("title") or item.get("url", ""),
                url=item.get("url", ""),
                snippet=item.get("description") or item.get("snippet") or "",
                provider="firecrawl",
                raw=item,
            )
            for item in data
            if item.get("url")
        ]
        return SearchResponse(
            provider="firecrawl",
            results=results,
            metadata=RunMetadata(provider="firecrawl", capability="search", latency_ms=latency_ms),
        )

    def scrape(self, url: str) -> Document:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/scrape",
            headers=self._headers(),
            json={"url": url, "formats": ["markdown"]},
            timeout=60,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("firecrawl", "scrape", response.text, response.status_code)

        data = response.json().get("data", {})
        metadata = data.get("metadata", {})
        return Document(
            provider="firecrawl",
            url=url,
            title=metadata.get("title"),
            content=data.get("markdown") or data.get("content") or "",
            content_format="markdown",
            metadata=RunMetadata(provider="firecrawl", capability="scrape", latency_ms=latency_ms),
            raw=data,
        )
```

- [ ] **Step 4: Register Firecrawl**

Modify `src/trawl/providers/__init__.py`:
```python
from trawl.providers.base import BaseAdapter
from trawl.providers.firecrawl import FirecrawlAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "firecrawl": FirecrawlAdapter,
}
```

- [ ] **Step 5: Run Firecrawl tests**

Run: `pytest tests/providers/test_firecrawl.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/providers/firecrawl.py src/trawl/providers/__init__.py tests/providers/test_firecrawl.py
git commit -m "feat(mvp): add firecrawl adapter"
```

## Task 3: Exa Adapter

**Files:**
- Create: `src/trawl/providers/exa.py`
- Modify: `src/trawl/providers/__init__.py`
- Test: `tests/providers/test_exa.py`

- [ ] **Step 1: Write Exa adapter tests**

`tests/providers/test_exa.py`:
```python
import httpx
import pytest
import respx

from trawl.errors import ProviderError
from trawl.providers.exa import ExaAdapter


@respx.mock
def test_exa_search_normalizes_results():
    respx.post("https://api.exa.ai/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {"title": "Doc", "url": "https://docs.example.com", "text": "Docs body"},
                ]
            },
        )
    )

    response = ExaAdapter("key").search("structured output docs", max_results=3)

    assert response.provider == "exa"
    assert response.results[0].url == "https://docs.example.com"
    assert response.results[0].snippet == "Docs body"


@respx.mock
def test_exa_scrape_normalizes_document():
    respx.post("https://api.exa.ai/contents").mock(
        return_value=httpx.Response(
            200,
            json={"results": [{"url": "https://example.com", "title": "Example", "text": "Body"}]},
        )
    )

    document = ExaAdapter("key").scrape("https://example.com")

    assert document.provider == "exa"
    assert document.title == "Example"
    assert document.content == "Body"


@respx.mock
def test_exa_http_error_raises_provider_error():
    respx.post("https://api.exa.ai/search").mock(return_value=httpx.Response(401, text="bad key"))

    with pytest.raises(ProviderError) as err:
        ExaAdapter("key").search("q")

    assert err.value.provider == "exa"
    assert err.value.status_code == 401
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/providers/test_exa.py -v`

Expected: FAIL because `trawl.providers.exa` does not exist.

- [ ] **Step 3: Implement Exa adapter**

`src/trawl/providers/exa.py`:
```python
from __future__ import annotations

import time

import httpx

from trawl.errors import ProviderError
from trawl.models import Document, RunMetadata, SearchResponse, SearchResult
from trawl.providers.base import SCRAPE, SEARCH, BaseAdapter


class ExaAdapter(BaseAdapter):
    name = "exa"
    capabilities = {SEARCH, SCRAPE}
    base_url = "https://api.exa.ai"

    def _headers(self) -> dict[str, str]:
        return {"x-api-key": self.api_key, "Content-Type": "application/json"}

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/search",
            headers=self._headers(),
            json={"query": query, "numResults": max_results},
            timeout=30,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("exa", "search", response.text, response.status_code)

        results = [
            SearchResult(
                title=item.get("title") or item.get("url", ""),
                url=item.get("url", ""),
                snippet=item.get("text") or item.get("summary") or "",
                provider="exa",
                raw=item,
            )
            for item in response.json().get("results", [])
            if item.get("url")
        ]
        return SearchResponse(
            provider="exa",
            results=results,
            metadata=RunMetadata(provider="exa", capability="search", latency_ms=latency_ms),
        )

    def scrape(self, url: str) -> Document:
        started = time.perf_counter()
        response = httpx.post(
            f"{self.base_url}/contents",
            headers=self._headers(),
            json={"urls": [url], "text": True},
            timeout=60,
        )
        latency_ms = int((time.perf_counter() - started) * 1000)
        if response.status_code >= 400:
            raise ProviderError("exa", "scrape", response.text, response.status_code)

        data = (response.json().get("results") or [{}])[0]
        return Document(
            provider="exa",
            url=data.get("url") or url,
            title=data.get("title"),
            content=data.get("text") or "",
            content_format="text",
            metadata=RunMetadata(provider="exa", capability="scrape", latency_ms=latency_ms),
            raw=data,
        )
```

- [ ] **Step 4: Register Exa**

Modify `src/trawl/providers/__init__.py`:
```python
from trawl.providers.base import BaseAdapter
from trawl.providers.exa import ExaAdapter
from trawl.providers.firecrawl import FirecrawlAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "firecrawl": FirecrawlAdapter,
    "exa": ExaAdapter,
}
```

- [ ] **Step 5: Run provider tests and contract test**

Run: `pytest tests/providers/test_firecrawl.py tests/providers/test_exa.py tests/test_adapter_contract.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/providers/exa.py src/trawl/providers/__init__.py tests/providers/test_exa.py tests/test_adapter_contract.py
git commit -m "feat(mvp): add exa adapter"
```

## Task 4: Optional Live Provider Tests

**Files:**
- Create: `tests/providers/test_live_providers.py`

- [ ] **Step 1: Add live tests gated by environment variables**

`tests/providers/test_live_providers.py`:
```python
import os

import pytest

from trawl.providers.exa import ExaAdapter
from trawl.providers.firecrawl import FirecrawlAdapter


@pytest.mark.skipif(not os.environ.get("FIRECRAWL_API_KEY"), reason="FIRECRAWL_API_KEY not set")
def test_live_firecrawl_search():
    response = FirecrawlAdapter(os.environ["FIRECRAWL_API_KEY"]).search("OpenAI structured outputs", max_results=1)
    assert response.provider == "firecrawl"


@pytest.mark.skipif(not os.environ.get("EXA_API_KEY"), reason="EXA_API_KEY not set")
def test_live_exa_search():
    response = ExaAdapter(os.environ["EXA_API_KEY"]).search("OpenAI structured outputs", max_results=1)
    assert response.provider == "exa"
```

- [ ] **Step 2: Run live test file without keys**

Run: `pytest tests/providers/test_live_providers.py -v`

Expected: SKIPPED when keys are not set.

- [ ] **Step 3: Commit**

```bash
git add tests/providers/test_live_providers.py
git commit -m "test(mvp): add optional live provider tests"
```

## Definition Of Done

- `pytest tests/providers tests/test_adapter_contract.py -v` passes without real provider keys.
- `pytest tests/providers/test_live_providers.py -v` skips cleanly without keys.
- `ADAPTER_REGISTRY` contains exactly the MVP providers unless another provider has been explicitly approved.
- No HTTP REST server, Serper adapter, cloud sync, or dashboard work is included.

---
[[plans/mvp-1/README|MVP 1 index]] - [[plans/mvp-1/0001-core-engine-cli-mcp|Previous: Core]] - [[plans/mvp-1/0003-local-workload-benchmark|Next: Benchmark]]
