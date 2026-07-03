---
title: "MVP 1.1 Plan 0002 - Crawl4AI Adapter"
tags:
  - type/project
  - status/proposed
  - topic/backend
  - topic/providers
  - ai/ready
source: derived from superpowers/specs/2026-07-02-crawl4ai-adapter-design and decisions/0020-crawl4ai-adapter
created: 2026-07-02
updated: 2026-07-02
---

# MVP 1.1 Plan 0002 - Crawl4AI Adapter

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking. **Requires
> [[plans/mvp-1.1/0001-crawl-capability-foundation|Plan 0001]] merged first** — this plan uses
> `CRAWL`, `CrawlResult`, `Engine.crawl()`, and the non-abstract `BaseAdapter` it adds.

**Goal:** Add `Crawl4AIAdapter`, connecting trawl to a user-run
[Crawl4AI](https://github.com/unclecode/crawl4ai) server (local Docker or a remote/VPS) over
plain HTTP. Implements `scrape` (existing capability) and `crawl` (the capability
[[plans/mvp-1.1/0001-crawl-capability-foundation|Plan 0001]] just added). No `search` — Crawl4AI
has no query-search endpoint.

**Architecture:** Same shape as `FirecrawlAdapter`/`ExaAdapter` (`httpx`, `ProviderError` on
failure, normalized models), with two differences the config layer needs to support first:
no required API key, and a configurable `base_url` instead of a hardcoded vendor domain. See
[[superpowers/specs/2026-07-02-crawl4ai-adapter-design|the original design spec]] for the full
research and rationale behind those two changes; this plan executes them plus the crawl addition
[[decisions/0020-crawl4ai-adapter|ADR-0020]] layered on top.

**Tech Stack:** `httpx` only — no new dependency. The Crawl4AI Python package and Playwright are
never installed by trawl; the browser runs on the server the user points `base_url` at.

---

## File Structure

```text
src/trawl/
  config.py                  # ProviderConfig: base_url, mode, optional api_key_env
  engine.py                    # from_config passes base_url through
  providers/
    crawl4ai.py                 # new
    base.py                      # __init__ accepts base_url (Plan 0001 already added this)
    __init__.py                   # register crawl4ai
examples/
  trawl.toml                     # + [providers.crawl4ai], enabled = false
tests/
  providers/
    test_crawl4ai.py               # new
  providers/
    test_live_providers.py          # + optional live crawl4ai test
README.md                           # deployment modes section
CONTRIBUTING.md                      # base_url-configurable adapter shape note
```

## Task 1: Config plumbing — optional key, configurable `base_url`, `mode`

**Files:**
- Modify: `src/trawl/config.py`
- Modify: `src/trawl/engine.py`

- [ ] **Step 1: Write config tests**

Extend the existing config test file:
```python
from trawl.config import ProviderConfig, resolve_api_key


def test_provider_config_allows_missing_api_key_env():
    provider = ProviderConfig(enabled=True, base_url="http://localhost:11235")
    assert provider.api_key_env is None


def test_resolve_api_key_returns_none_when_not_configured():
    provider = ProviderConfig(enabled=True)
    assert resolve_api_key("crawl4ai", provider) is None
```

- [ ] **Step 2: Run to verify it fails**

Run: `pytest tests/ -k config -v`

Expected: FAIL — `api_key_env` is currently required, `resolve_api_key` raises rather than
returning `None`.

- [ ] **Step 3: Update `ProviderConfig` and `resolve_api_key`**

`src/trawl/config.py`:
```python
class ProviderConfig(BaseModel):
    enabled: bool = True
    api_key_env: str | None = None
    base_url: str | None = None
    mode: str = "crawl"


def resolve_api_key(provider_name: str, provider: ProviderConfig) -> str | None:
    if provider.api_key_env is None:
        return None
    value = os.environ.get(provider.api_key_env)
    if not value:
        raise ConfigError(f"{provider_name} requires environment variable {provider.api_key_env}")
    return value
```

> [!note] `mode` is generic on `ProviderConfig`, consumed only by Crawl4AI
> Only `Crawl4AIAdapter` reads `mode` (`"crawl"` vs `"md"`, Task 2). It lives on the shared model
> rather than a Crawl4AI-only config subclass to keep `ProviderConfig` flat, matching every other
> field. Firecrawl/Exa ignore it. See the design spec's "Alternatives considered" for why this
> wasn't a generic `options: dict` field instead.

- [ ] **Step 4: Wire `base_url` through adapter construction**

`src/trawl/engine.py`, in `Engine.from_config`:
```python
adapters[name] = registry[name](
    api_key=resolve_api_key(name, provider), base_url=provider.base_url
)
```

(`FirecrawlAdapter`/`ExaAdapter` already accept `base_url` as of
[[plans/mvp-1.1/0001-crawl-capability-foundation|Plan 0001]]'s `BaseAdapter.__init__` change; they
keep their hardcoded class-level default when it's `None`.)

- [ ] **Step 5: Run to verify it passes, then run full suite**

Run: `pytest -v`

Expected: PASS — Firecrawl/Exa tests unaffected since their `api_key_env` stays set in
`examples/trawl.toml` and they don't read `base_url` differently than before.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/config.py src/trawl/engine.py
git commit -m "feat(mvp-1.1): support optional api key and configurable base_url on ProviderConfig"
```

## Task 2: `Crawl4AIAdapter.scrape()`

**Files:**
- Create: `src/trawl/providers/crawl4ai.py`
- Test: `tests/providers/test_crawl4ai.py` (new)

- [ ] **Step 1: Write scrape tests (both modes, both auth states, both failure shapes)**

`tests/providers/test_crawl4ai.py`:
```python
import json

import httpx
import pytest
import respx

from trawl.errors import ProviderError
from trawl.providers.crawl4ai import Crawl4AIAdapter


@respx.mock
def test_crawl4ai_scrape_crawl_mode_normalizes_document():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [
                    {
                        "markdown": {"raw_markdown": "# Post", "fit_markdown": None},
                        "url": "https://example.com/post",
                    }
                ],
            },
        )
    )
    document = Crawl4AIAdapter().scrape("https://example.com/post")
    assert document.provider == "crawl4ai"
    assert document.content == "# Post"
    assert document.content_format == "markdown"


@respx.mock
def test_crawl4ai_scrape_crawl_mode_prefers_fit_markdown_when_present():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [
                    {
                        "markdown": {"raw_markdown": "# Full page", "fit_markdown": "# Fit"},
                        "url": "https://example.com/post",
                    }
                ],
            },
        )
    )
    document = Crawl4AIAdapter().scrape("https://example.com/post")
    assert document.content == "# Fit"


@respx.mock
def test_crawl4ai_scrape_md_mode_normalizes_document():
    respx.post("http://localhost:11235/md").mock(
        return_value=httpx.Response(200, json={"markdown": "# Fit content"})
    )
    document = Crawl4AIAdapter(mode="md").scrape("https://example.com/post")
    assert document.content == "# Fit content"


@respx.mock
def test_crawl4ai_sends_bearer_token_when_api_key_set():
    route = respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200, json={"success": True, "results": [{"markdown": {"raw_markdown": "x"}}]}
        )
    )
    Crawl4AIAdapter(api_key="token123").scrape("https://example.com")
    assert route.calls.last.request.headers["Authorization"] == "Bearer token123"


@respx.mock
def test_crawl4ai_sends_no_auth_header_when_no_key():
    route = respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200, json={"success": True, "results": [{"markdown": {"raw_markdown": "x"}}]}
        )
    )
    Crawl4AIAdapter().scrape("https://example.com")
    assert "Authorization" not in route.calls.last.request.headers


@respx.mock
def test_crawl4ai_scrape_raises_provider_error_on_success_false():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(200, json={"success": False, "results": []})
    )
    with pytest.raises(ProviderError) as err:
        Crawl4AIAdapter().scrape("https://example.com")
    assert err.value.provider == "crawl4ai"


@respx.mock
def test_crawl4ai_scrape_wraps_connection_error():
    respx.post("http://localhost:11235/crawl").mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(ProviderError):
        Crawl4AIAdapter().scrape("https://example.com")


def test_crawl4ai_custom_base_url():
    adapter = Crawl4AIAdapter(base_url="https://my-vps.example.com")
    assert adapter.base_url == "https://my-vps.example.com"
```

- [ ] **Step 2: Run to verify tests fail**

Run: `pytest tests/providers/test_crawl4ai.py -v`

Expected: FAIL — module doesn't exist yet.

- [ ] **Step 3: Implement the adapter's scrape path**

`src/trawl/providers/crawl4ai.py`:
```python
from __future__ import annotations

import time

import httpx

from trawl.errors import ProviderError
from trawl.models import CrawlResult, Document, RunMetadata
from trawl.providers.base import CRAWL, SCRAPE, BaseAdapter


class Crawl4AIAdapter(BaseAdapter):
    name = "crawl4ai"
    capabilities = {SCRAPE, CRAWL}
    base_url = "http://localhost:11235"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        mode: str = "crawl",
    ):
        super().__init__(api_key=api_key, base_url=base_url)
        self.mode = mode

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _post(self, path: str, json: dict) -> dict:
        try:
            response = httpx.post(
                f"{self.base_url}{path}", headers=self._headers(), json=json, timeout=60
            )
        except (httpx.ConnectError, httpx.TimeoutException) as exc:
            raise ProviderError("crawl4ai", "scrape", f"could not reach {self.base_url}: {exc}")
        if response.status_code >= 400:
            raise ProviderError("crawl4ai", "scrape", response.text, response.status_code)
        return response.json()

    def _extract_markdown(self, item: dict) -> str:
        markdown = item.get("markdown")
        if isinstance(markdown, dict):
            return markdown.get("fit_markdown") or markdown.get("raw_markdown") or ""
        return markdown or ""

    def scrape(self, url: str) -> Document:
        started = time.perf_counter()
        if self.mode == "md":
            data = self._post("/md", {"url": url, "f": "fit"})
            content = data.get("markdown") or ""
            raw = data
        else:
            data = self._post("/crawl", {"urls": [url]})
            if not data.get("success"):
                raise ProviderError("crawl4ai", "scrape", "crawl4ai reported success=false")
            result = (data.get("results") or [{}])[0]
            content = self._extract_markdown(result)
            raw = result
        latency_ms = int((time.perf_counter() - started) * 1000)
        return Document(
            provider="crawl4ai",
            url=url,
            content=content,
            content_format="markdown",
            metadata=RunMetadata(provider="crawl4ai", capability="scrape", latency_ms=latency_ms),
            raw=raw,
        )
```

> [!info] `/md` and `/crawl` response shapes — verified against Crawl4AI source
> Confirmed 2026-07-03 by reading `deploy/docker/schemas.py`, `deploy/docker/server.py`, and
> `deploy/docker/api.py` directly on the `unclecode/crawl4ai` `main` branch (not a live server —
> the source is authoritative for the wire format the server actually emits):
>
> - **`/md`** (`MarkdownRequest` → `handle_markdown_request`) returns
>   `{"url", "filter", "query", "cache", "markdown": <str>, "success": true}`. `markdown` is a
>   **plain string** (either `raw_markdown` or `fit_markdown` depending on the `f` filter param) —
>   the original `.get("markdown") or ""` handling was already correct here, simplified above
>   since the `"content"` fallback key never appears.
> - **`/crawl`** (`handle_crawl_request`) returns `{"success": bool, "results": [...], ...}`, and
>   **each item's `"markdown"` field is a *nested object*, not a string** — it's Crawl4AI's
>   internal `MarkdownGenerationResult.model_dump()`:
>   `{"raw_markdown": str, "markdown_with_citations": str, "references_markdown": str,
>   "fit_markdown": str | None, "fit_html": str | None}`. `fit_markdown` is only populated when a
>   content-filter strategy is configured (trawl doesn't configure one), so it's typically `None`
>   by default — hence `_extract_markdown` prefers `fit_markdown` when present and falls back to
>   `raw_markdown`. **The plan's original snippet (`result.get("markdown") or result.get("content")
>   or ""`) was wrong** — since the dict itself is truthy, it would have stored the raw dict object
>   as `Document.content` instead of extracting text. Fixed above and in the test mocks.

- [ ] **Step 4: Register in `ADAPTER_REGISTRY`**

`src/trawl/providers/__init__.py`:
```python
from trawl.providers.crawl4ai import Crawl4AIAdapter

ADAPTER_REGISTRY: dict[str, type[BaseAdapter]] = {
    "firecrawl": FirecrawlAdapter,
    "exa": ExaAdapter,
    "crawl4ai": Crawl4AIAdapter,
}
```

- [ ] **Step 5: Run to verify tests pass**

Run: `pytest tests/providers/test_crawl4ai.py -v`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/providers/crawl4ai.py src/trawl/providers/__init__.py tests/providers/test_crawl4ai.py
git commit -m "feat(mvp-1.1): add crawl4ai adapter scrape support"
```

## Task 3: `Crawl4AIAdapter.crawl()`

**Files:**
- Modify: `src/trawl/providers/crawl4ai.py`
- Modify: `tests/providers/test_crawl4ai.py`

**Why `/crawl`, not a separate endpoint:** Crawl4AI's deep-crawl behavior is configured via the
same `POST /crawl` endpoint, by adding a deep-crawl strategy to the request's crawler config
(BFS by default) rather than calling a different route. One synchronous call returns every page
the strategy found in `results`.

> [!info] Deep-crawl request schema — verified against Crawl4AI source
> Confirmed 2026-07-03 by reading `deploy/docker/server.py` (`crawler_config` is parsed via
> `CrawlerRunConfig.load(dict, provenance=Provenance.UNTRUSTED)`), `crawl4ai/async_configs.py`
> (`CrawlerRunConfig.load` deserializes nested `{"type": ..., "params": {...}}` structures via
> `from_serializable_dict`, and `deep_crawl_strategy: Optional[DeepCrawlStrategy]` requires that
> wrapper to know which strategy class to instantiate), and
> `crawl4ai/deep_crawling/bfs_strategy.py` (`BFSDeepCrawlStrategy.__init__`, whose only two
> scope-limiting params are `max_depth: int` — **required, no default** — and
> `max_pages: int = infinity`).
>
> The top-level `crawler_config` dict itself does **not** need a `{"type": "CrawlerRunConfig",
> "params": {...}}` wrapper — `from_kwargs` handles a flat dict of `CrawlerRunConfig` field names.
> Only the **nested** `deep_crawl_strategy` value needs the wrapper, since it's a polymorphic
> field. Corrected request shape (also fixes the missing required `max_depth`):
> ```json
> {
>   "urls": ["https://example.com"],
>   "crawler_config": {
>     "deep_crawl_strategy": {
>       "type": "BFSDeepCrawlStrategy",
>       "params": {"max_depth": 10, "max_pages": 10}
>     }
>   }
> }
> ```
> `max_depth` is set equal to `max_pages` below (trawl's `crawl()` only exposes `max_pages`, not a
> separate depth knob) — this keeps depth from being the binding constraint for typical sites
> while still bounding worst-case breadth-first fan-out to the same order as the page budget.
> Response shape: same as `/crawl` in Task 2 — each `results[]` item's `"markdown"` is the nested
> `MarkdownGenerationResult` dict, not a string; reuse `_extract_markdown` from Task 2.

- [ ] **Step 1: Write crawl tests against the approximate (to-be-verified) request/response shape**

Extend `tests/providers/test_crawl4ai.py`:
```python
@respx.mock
def test_crawl4ai_crawl_returns_multiple_documents():
    respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(
            200,
            json={
                "success": True,
                "results": [
                    {"markdown": {"raw_markdown": "# Home"}, "url": "https://example.com"},
                    {"markdown": {"raw_markdown": "# About"}, "url": "https://example.com/about"},
                ],
            },
        )
    )
    result = Crawl4AIAdapter().crawl("https://example.com", max_pages=10)
    assert result.seed_url == "https://example.com"
    assert len(result.documents) == 2
    assert result.documents[1].url == "https://example.com/about"
    assert result.documents[1].content == "# About"


@respx.mock
def test_crawl4ai_crawl_sends_bfs_deep_crawl_strategy_with_max_pages():
    route = respx.post("http://localhost:11235/crawl").mock(
        return_value=httpx.Response(200, json={"success": True, "results": []})
    )
    Crawl4AIAdapter().crawl("https://example.com", max_pages=3)
    sent = route.calls.last.request
    payload = json.loads(sent.content)
    strategy = payload["crawler_config"]["deep_crawl_strategy"]
    assert strategy["type"] == "BFSDeepCrawlStrategy"
    assert strategy["params"]["max_pages"] == 3
    assert strategy["params"]["max_depth"] == 3


@respx.mock
def test_crawl4ai_crawl_wraps_connection_error():
    respx.post("http://localhost:11235/crawl").mock(side_effect=httpx.ConnectError("refused"))
    with pytest.raises(ProviderError):
        Crawl4AIAdapter().crawl("https://example.com")
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/providers/test_crawl4ai.py -v`

Expected: FAIL — `crawl()` doesn't exist yet.

- [ ] **Step 3: Implement `crawl()`**

`src/trawl/providers/crawl4ai.py`, add:
```python
    def crawl(self, url: str, max_pages: int = 10) -> CrawlResult:
        started = time.perf_counter()
        data = self._post(
            "/crawl",
            {
                "urls": [url],
                "crawler_config": {
                    "deep_crawl_strategy": {
                        "type": "BFSDeepCrawlStrategy",
                        "params": {"max_depth": max_pages, "max_pages": max_pages},
                    }
                },
            },
            capability="crawl",
        )
        if not data.get("success"):
            raise ProviderError("crawl4ai", "crawl", "crawl4ai reported success=false")
        latency_ms = int((time.perf_counter() - started) * 1000)
        documents = [
            Document(
                provider="crawl4ai",
                url=item.get("url") or url,
                content=self._extract_markdown(item),
                content_format="markdown",
                metadata=RunMetadata(provider="crawl4ai", capability="crawl", latency_ms=latency_ms),
                raw=item,
            )
            for item in data.get("results", [])
        ]
        return CrawlResult(
            provider="crawl4ai",
            seed_url=url,
            documents=documents,
            metadata=RunMetadata(provider="crawl4ai", capability="crawl", latency_ms=latency_ms),
        )
```

Also update `_post`'s hardcoded `"scrape"` capability label in its `ProviderError` calls to accept
a `capability` parameter, since it's now shared by both `scrape()` and `crawl()`:
```python
def _post(self, path: str, json: dict, capability: str = "scrape") -> dict:
    try:
        response = httpx.post(
            f"{self.base_url}{path}", headers=self._headers(), json=json, timeout=60
        )
    except (httpx.ConnectError, httpx.TimeoutException) as exc:
        raise ProviderError("crawl4ai", capability, f"could not reach {self.base_url}: {exc}")
    if response.status_code >= 400:
        raise ProviderError("crawl4ai", capability, response.text, response.status_code)
    return response.json()
```

(update the two `_post` call sites in `scrape()` and the new call in `crawl()` to pass
`capability="scrape"` / `capability="crawl"` respectively.)

- [ ] **Step 4: Run to verify they pass**

Run: `pytest tests/providers/test_crawl4ai.py -v`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/trawl/providers/crawl4ai.py tests/providers/test_crawl4ai.py
git commit -m "feat(mvp-1.1): add crawl4ai adapter crawl support"
```

## Task 4: Example config

**Files:**
- Modify: `examples/trawl.toml`

- [ ] **Step 1: Add the block, disabled by default**

`examples/trawl.toml`:
```toml
[providers.crawl4ai]
enabled = false
base_url = "http://localhost:11235"
mode = "crawl"

[routing]
search = ["exa", "firecrawl"]
scrape = ["firecrawl", "exa"]
crawl = []
```

`enabled = false` and not added to `routing.scrape`/`routing.crawl` — unlike Firecrawl/Exa,
crawl4ai does nothing until the user has separately started a server; shipping it pre-enabled
would produce silent connection failures for anyone who runs `trawl init` without reading
further. `routing.crawl` ships as `[]` since no provider is enabled for it by default; a user who
enables `crawl4ai` adds `"crawl4ai"` to both lists themselves.

- [ ] **Step 2: Verify `trawl init` still produces a valid config**

Run: `trawl init --force && trawl providers`

Expected: `crawl4ai` shows `status: disabled`, no error.

- [ ] **Step 3: Commit**

```bash
git add examples/trawl.toml
git commit -m "feat(mvp-1.1): ship crawl4ai in example config, disabled by default"
```

## Task 5: Docs — README, CONTRIBUTING

**Files:**
- Modify: `README.md`
- Modify: `CONTRIBUTING.md`

- [ ] **Step 1: README — deployment modes section**

Add a short section (near the existing provider/config docs) explaining local vs. VPS are one
code path:

```markdown
## Crawl4AI (self-hosted, free)

trawl can also route to a [Crawl4AI](https://github.com/unclecode/crawl4ai) server you run
yourself — no API key required by default. Two deployment modes, same config shape:

- **Local:** run Crawl4AI's Docker container, point `base_url` at
  `http://localhost:11235` (the default).
- **Remote/VPS:** point `base_url` at your server's public URL. If you've enabled Crawl4AI's JWT
  auth for public exposure, set `api_key_env` to an environment variable holding the Bearer
  token your server issued.

trawl only connects to the server — it doesn't install, run, or secure it. See Crawl4AI's own
[self-hosting guide](https://docs.crawl4ai.com/core/self-hosting/) for standing the server up.
```

- [ ] **Step 2: CONTRIBUTING.md — note the new adapter shape**

Add to the Provider Adapter Checklist section:

```markdown
- If the provider is self-hosted/keyless (no vendor API key), leave `api_key_env` unset in the
  example config and use `base_url` for the server location instead of a hardcoded class
  attribute. Tests still use `respx` HTTP mocking — self-hosted providers are still plain HTTP
  clients, just pointed at a user-configured endpoint instead of a fixed vendor domain.
```

- [ ] **Step 3: Commit**

```bash
git add README.md CONTRIBUTING.md
git commit -m "docs(mvp-1.1): document crawl4ai deployment modes and adapter shape"
```

## Task 6: Optional live test

**Files:**
- Modify: `tests/providers/test_live_providers.py`

- [ ] **Step 1: Add a live test gated by an env var pointing at a running server**

```python
from trawl.providers.crawl4ai import Crawl4AIAdapter


@pytest.mark.skipif(
    not os.environ.get("CRAWL4AI_LIVE_TEST_URL"), reason="CRAWL4AI_LIVE_TEST_URL not set"
)
def test_live_crawl4ai_scrape():
    adapter = Crawl4AIAdapter(base_url=os.environ["CRAWL4AI_LIVE_TEST_URL"])
    document = adapter.scrape("https://example.com")
    assert document.provider == "crawl4ai"
```

- [ ] **Step 2: Run without the env var set**

Run: `pytest tests/providers/test_live_providers.py -v`

Expected: new test SKIPPED, existing Firecrawl/Exa live tests unaffected.

- [ ] **Step 3: Commit**

```bash
git add tests/providers/test_live_providers.py
git commit -m "test(mvp-1.1): add optional live crawl4ai test"
```

## Definition Of Done

- `crawl4ai` registered in `ADAPTER_REGISTRY`, `capabilities = {SCRAPE, CRAWL}`.
- `ProviderConfig.api_key_env` is optional; `resolve_api_key` returns `None` cleanly when unset.
- `Crawl4AIAdapter` works with no key against `http://localhost:11235`, and with a Bearer token
  against an arbitrary `base_url`.
- `/md` response parsing and the deep-crawl request payload are verified against Crawl4AI's own
  source (`deploy/docker/*`, `crawl4ai/async_configs.py`, `crawl4ai/deep_crawling/bfs_strategy.py`
  on `main`, confirmed 2026-07-03) — see the two `[!info]` callouts above.
- `examples/trawl.toml` ships the block disabled by default; `trawl init` + `trawl providers`
  work cleanly with no crawl4ai server running.
- README and CONTRIBUTING document the local/VPS deployment modes and the self-hosted adapter
  shape.
- `pytest -v` passes; live test skips cleanly without `CRAWL4AI_LIVE_TEST_URL`.

---
[[plans/mvp-1.1/README|MVP 1.1 index]] · [[decisions/0020-crawl4ai-adapter|ADR-0020]] · [[plans/mvp-1.1/0001-crawl-capability-foundation|Previous: Crawl Capability Foundation]]
