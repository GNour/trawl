---
title: "MVP 1.1 Plan 0001 - Crawl Capability Foundation"
tags:
  - type/project
  - status/proposed
  - topic/backend
  - topic/providers
  - ai/ready
source: derived from decisions/0020-crawl4ai-adapter and grill-me planning session (2026-07-02)
created: 2026-07-02
updated: 2026-07-02
---

# MVP 1.1 Plan 0001 - Crawl Capability Foundation

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `crawl` as a first-class, capability-gated engine capability — models, adapter
contract, routing, executor, CLI, MCP, and a `bench` safety guard — with **no adapter
implementing it yet**. [[plans/mvp-1.1/0002-crawl4ai-adapter|Plan 0002]] adds the first (and only)
implementation.

**Why this order:** `Crawl4AIAdapter` needs `crawl` to exist as a real capability before it can
declare it. Landing the plumbing first, provider-agnostic and independently testable, keeps Plan
0002 focused on the adapter itself.

**Architecture:** Mirrors how `search`/`scrape` already flow through
`BaseAdapter → PriorityRouter → Executor → Engine → CLI/MCP`. `crawl` reuses every one of those
layers unchanged in shape — this plan adds the third branch, not a parallel system. See
[[decisions/0020-crawl4ai-adapter|ADR-0020]] for why this exists and what it deliberately excludes
(bench scoring, other providers, async job queues).

**Tech Stack:** No new dependencies. Pure additions to the existing `pydantic` models, `typer` CLI,
and `mcp` server already in `pyproject.toml`.

---

## File Structure

```text
src/trawl/
  models.py          # + CrawlResult, Capability gains "crawl"
  providers/base.py   # search/scrape/crawl become capability-gated, non-abstract
  config.py           # RoutingConfig gains crawl: list[str]
  engine.py            # + Engine.crawl()
  executor.py           # + Executor.crawl()
  cli.py                 # + `trawl crawl` command
  mcp_server.py            # + `crawl` MCP tool
  bench.py                  # explicit guard: crawl workload items fail clearly, not silently
tests/
  test_adapter_contract.py  # capabilities bound now includes CRAWL
  test_models.py             # CrawlResult round-trips (new, small)
  test_bench.py               # crawl workload item raises the explicit guard (new, small)
```

## Task 1: Models — `Capability` gains `crawl`, add `CrawlResult`

**Files:**
- Modify: `src/trawl/models.py`
- Test: `tests/test_models.py` (new)

- [ ] **Step 1: Write the model test**

`tests/test_models.py`:
```python
from trawl.models import CrawlResult, Document, RunMetadata


def test_crawl_result_holds_many_documents():
    metadata = RunMetadata(provider="crawl4ai", capability="crawl", latency_ms=10)
    doc = Document(
        provider="crawl4ai",
        url="https://example.com/page-1",
        content="# Page 1",
        metadata=RunMetadata(provider="crawl4ai", capability="crawl", latency_ms=5),
    )
    result = CrawlResult(
        provider="crawl4ai",
        seed_url="https://example.com",
        documents=[doc],
        metadata=metadata,
    )
    assert result.documents[0].url == "https://example.com/page-1"
    assert result.metadata.capability == "crawl"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_models.py -v`

Expected: FAIL — `CrawlResult` doesn't exist yet, and `capability="crawl"` isn't a valid `Capability`
literal.

- [ ] **Step 3: Update `Capability` and add `CrawlResult`**

`src/trawl/models.py`, change the literal and add the model:
```python
Capability = Literal["search", "scrape", "crawl"]

# ... RunMetadata, SearchResult, SearchResponse, Document unchanged ...

class CrawlResult(BaseModel):
    provider: str
    seed_url: str
    documents: list[Document]
    metadata: RunMetadata
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_models.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/models.py tests/test_models.py
git commit -m "feat(mvp-1.1): add crawl capability and CrawlResult model"
```

## Task 2: `BaseAdapter` — capability-gated, non-abstract methods

**Files:**
- Modify: `src/trawl/providers/base.py`

- [ ] **Step 1: Replace mandatory-abstract methods with capability-gated defaults**

`src/trawl/providers/base.py`:
```python
from __future__ import annotations

from trawl.models import CrawlResult, Document, SearchResponse

SEARCH = "search"
SCRAPE = "scrape"
CRAWL = "crawl"


class BaseAdapter:
    name: str
    capabilities: set[str]

    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        self.api_key = api_key
        if base_url:
            self.base_url = base_url

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        raise NotImplementedError(f"{self.name} does not support search")

    def scrape(self, url: str) -> Document:
        raise NotImplementedError(f"{self.name} does not support scrape")

    def crawl(self, url: str, max_pages: int = 10) -> CrawlResult:
        raise NotImplementedError(f"{self.name} does not support crawl")
```

> [!note] Why drop `ABC`/`@abstractmethod`
> With `crawl` optional-per-adapter from day one, keeping `search`/`scrape` mandatory-abstract
> while `crawl` is opt-in would be an inconsistent contract (see
> [[decisions/0020-crawl4ai-adapter|ADR-0020]], decision point 4). `PriorityRouter.plan()`
> (`src/trawl/routing.py:12`) already filters adapters by declared `capabilities` before any
> method is called, so these default bodies are a safety net for forced/out-of-band calls
> (`provider=` override), not a routing behavior change. `FirecrawlAdapter`/`ExaAdapter` keep
> their existing `search`/`scrape` bodies untouched — they still override both, they just aren't
> forced to by an ABC anymore.

- [ ] **Step 2: Run the full existing test suite to confirm no regression**

Run: `pytest -v`

Expected: PASS — `FirecrawlAdapter`/`ExaAdapter` still implement `search`/`scrape` themselves, so
their behavior is unchanged. `Crawl4AIAdapter` doesn't exist yet (Plan 0002), so nothing exercises
the new default `crawl` body yet.

- [ ] **Step 3: Commit**

```bash
git add src/trawl/providers/base.py
git commit -m "feat(mvp-1.1): make search/scrape/crawl capability-gated on BaseAdapter"
```

## Task 3: Routing config — `RoutingConfig.crawl`

**Files:**
- Modify: `src/trawl/config.py`

- [ ] **Step 1: Add the field**

`src/trawl/config.py`:
```python
class RoutingConfig(BaseModel):
    search: list[str] = Field(default_factory=list)
    scrape: list[str] = Field(default_factory=list)
    crawl: list[str] = Field(default_factory=list)
```

- [ ] **Step 2: Run existing config tests**

Run: `pytest tests/ -k config -v`

Expected: PASS — new field defaults to `[]`, existing `trawl.toml` files without a
`[routing]` `crawl` key are still valid.

- [ ] **Step 3: Commit**

```bash
git add src/trawl/config.py
git commit -m "feat(mvp-1.1): add crawl to RoutingConfig"
```

## Task 4: `Executor.crawl()` and `Engine.crawl()`

**Files:**
- Modify: `src/trawl/executor.py`
- Modify: `src/trawl/engine.py`
- Test: `tests/test_executor.py` or equivalent existing executor test file (extend in place)

- [ ] **Step 1: Write the executor/engine test**

Extend the existing executor test file with:
```python
from trawl.errors import AllProvidersFailed, ProviderError
from trawl.executor import Executor
from trawl.models import CrawlResult, Document, RunMetadata


class _StubCrawlAdapter:
    capabilities = {"crawl"}

    def crawl(self, url: str, max_pages: int = 10) -> CrawlResult:
        doc = Document(
            provider="stub",
            url=url,
            content="body",
            metadata=RunMetadata(provider="stub", capability="crawl", latency_ms=1),
        )
        return CrawlResult(
            provider="stub",
            seed_url=url,
            documents=[doc],
            metadata=RunMetadata(provider="stub", capability="crawl", latency_ms=1),
        )


def test_executor_crawl_returns_result_with_attempts():
    executor = Executor({"stub": _StubCrawlAdapter()})
    result = executor.crawl(["stub"], "https://example.com", max_pages=5)
    assert result.metadata.attempts == ["stub"]


def test_executor_crawl_raises_when_all_providers_fail():
    class _FailingAdapter:
        capabilities = {"crawl"}

        def crawl(self, url: str, max_pages: int = 10):
            raise ProviderError("stub", "crawl", "boom")

    executor = Executor({"stub": _FailingAdapter()})
    with pytest.raises(AllProvidersFailed):
        executor.crawl(["stub"], "https://example.com", max_pages=5)
```

- [ ] **Step 2: Run to verify it fails**

Run: `pytest tests/test_executor.py -v` (or wherever the executor tests live)

Expected: FAIL — `Executor.crawl` doesn't exist yet.

- [ ] **Step 3: Implement `Executor.crawl()`**

`src/trawl/executor.py`, add alongside `search`/`scrape`:
```python
def crawl(self, plan: list[str], url: str, max_pages: int = 10):
    attempts: list[str] = []
    for provider_name in plan:
        attempts.append(provider_name)
        try:
            result = self.adapters[provider_name].crawl(url, max_pages=max_pages)
            result.metadata.attempts = attempts
            result.metadata.fallbacks_attempted = attempts[:-1]
            return result
        except ProviderError:
            continue
    raise AllProvidersFailed("crawl", attempts)
```

- [ ] **Step 4: Implement `Engine.crawl()`**

`src/trawl/engine.py`, add alongside `search`/`scrape`:
```python
def crawl(self, url: str, max_pages: int = 10, provider: str | None = None):
    router = PriorityRouter(self.config.routing.crawl)
    plan = router.plan(
        "crawl", list(self.adapters), self.provider_capabilities(), forced=provider
    )
    return Executor(self.adapters).crawl(plan, url, max_pages=max_pages)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `pytest tests/test_executor.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/executor.py src/trawl/engine.py tests/test_executor.py
git commit -m "feat(mvp-1.1): add Executor.crawl and Engine.crawl"
```

## Task 5: CLI — `trawl crawl`

**Files:**
- Modify: `src/trawl/cli.py`

- [ ] **Step 1: Add the command**

`src/trawl/cli.py`, alongside the existing `scrape` command:
```python
@app.command()
def crawl(url: str, max_pages: int = 10, provider: str | None = None):
    result = _engine().crawl(url, max_pages=max_pages, provider=provider)
    typer.echo(result.model_dump_json(indent=2))
```

- [ ] **Step 2: Manual smoke check**

Run: `trawl crawl --help`

Expected: shows `url`, `--max-pages` (default 10), `--provider` options, matching `trawl scrape
--help`'s shape.

- [ ] **Step 3: Commit**

```bash
git add src/trawl/cli.py
git commit -m "feat(mvp-1.1): add trawl crawl CLI command"
```

## Task 6: MCP — `crawl` tool

**Files:**
- Modify: `src/trawl/mcp_server.py`

- [ ] **Step 1: Add the tool**

`src/trawl/mcp_server.py`, alongside the existing `scrape` tool:
```python
@mcp.tool()
def crawl(url: str, max_pages: int = 10) -> dict:
    return _engine().crawl(url, max_pages=max_pages).model_dump()
```

- [ ] **Step 2: Commit**

```bash
git add src/trawl/mcp_server.py
git commit -m "feat(mvp-1.1): add crawl MCP tool"
```

## Task 7: `bench.py` — explicit guard for `crawl` workload items

**Files:**
- Modify: `src/trawl/bench.py`
- Test: `tests/test_bench.py` (extend or create)

**Why:** `run_benchmark`'s current shape (`src/trawl/bench.py:62`) is `if capability == "search":
... else: adapter.scrape(...)`. Without a change, a `crawl`-capability workload item would
silently fall into the `else` branch and incorrectly call `.scrape()`. This task makes that fail
loudly instead, per [[decisions/0020-crawl4ai-adapter|ADR-0020]]'s decision to defer real crawl
benchmarking rather than build it now.

- [ ] **Step 1: Write the guard test**

`tests/test_bench.py`:
```python
from trawl.bench import Workload, WorkloadItem, run_benchmark


class _CrawlCapableAdapter:
    capabilities = {"crawl"}

    def crawl(self, url: str, max_pages: int = 10):
        raise AssertionError("bench must not call crawl() yet — capability is unsupported")

    def scrape(self, url: str):
        raise AssertionError("bench must not fall through to scrape() for a crawl item")


def test_crawl_workload_item_fails_explicitly_not_silently():
    workload = Workload(items=[WorkloadItem(id="c1", capability="crawl", input="https://example.com")])
    result = run_benchmark(workload, {"stub": _CrawlCapableAdapter()})
    run = result.runs[0]
    assert run.success is False
    assert "not yet supported" in (run.error or "")
```

- [ ] **Step 2: Run to verify it fails**

Run: `pytest tests/test_bench.py -v`

Expected: FAIL — today's `else` branch calls `.scrape()`, tripping the `AssertionError` instead of
producing a clean `success=False` run.

- [ ] **Step 3: Add the explicit branch**

`src/trawl/bench.py`, inside `run_benchmark`'s per-item loop, replace the `if/else` with an
`if/elif/else` that rejects `crawl` explicitly:
```python
try:
    if item.capability == "search":
        ...  # unchanged
    elif item.capability == "crawl":
        raise ProviderError(provider, "crawl", "crawl benchmarking not yet supported")
    else:
        ...  # unchanged scrape branch
except ProviderError as exc:
    runs.append(
        ProviderRun(
            item_id=item.id,
            provider=provider,
            capability=item.capability,
            success=False,
            error=str(exc),
        )
    )
```

- [ ] **Step 4: Run to verify it passes**

Run: `pytest tests/test_bench.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/bench.py tests/test_bench.py
git commit -m "fix(mvp-1.1): reject crawl workload items explicitly instead of falling through to scrape"
```

## Task 8: Adapter contract test — widen the capability bound

**Files:**
- Modify: `tests/test_adapter_contract.py`

- [ ] **Step 1: Update the bound and import**

`tests/test_adapter_contract.py`:
```python
from trawl.providers import ADAPTER_REGISTRY
from trawl.providers.base import CRAWL, SCRAPE, SEARCH


def test_registered_adapters_define_name_and_capabilities():
    for name, adapter_cls in ADAPTER_REGISTRY.items():
        assert adapter_cls.name == name
        assert adapter_cls.capabilities
        assert adapter_cls.capabilities <= {SEARCH, SCRAPE, CRAWL}
```

- [ ] **Step 2: Run full suite**

Run: `pytest -v`

Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add tests/test_adapter_contract.py
git commit -m "test(mvp-1.1): widen adapter contract capability bound to include crawl"
```

## Definition Of Done

- `Capability` includes `"crawl"`; `CrawlResult` exists and round-trips through
  `model_dump_json`.
- `BaseAdapter.search`/`scrape`/`crawl` are non-abstract, capability-gated, default to
  `NotImplementedError`.
- `RoutingConfig.crawl` exists, defaults to `[]`.
- `Engine.crawl()` / `Executor.crawl()` mirror `scrape()`'s fallback-through-priority-list
  behavior exactly.
- `trawl crawl <url> [--max-pages N] [--provider NAME]` is a working CLI command.
- MCP exposes a `crawl` tool with the same signature.
- A `crawl`-capability workload item in `trawl bench` produces a clean `success=False` run with a
  clear error message, never calls `.scrape()`.
- `pytest -v` passes with zero real provider adapters implementing `crawl` yet — this plan is
  pure plumbing, verified with stub adapters only.
- No new entries in `ADAPTER_REGISTRY` (that's [[plans/mvp-1.1/0002-crawl4ai-adapter|Plan 0002]]).

---
[[plans/mvp-1.1/README|MVP 1.1 index]] · [[decisions/0020-crawl4ai-adapter|ADR-0020]] · [[plans/mvp-1.1/0002-crawl4ai-adapter|Next: Crawl4AI Adapter]]
