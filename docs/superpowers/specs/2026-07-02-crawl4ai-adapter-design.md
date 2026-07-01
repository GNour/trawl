---
title: "Crawl4AI provider adapter — Design"
tags:
  - type/spec
  - status/proposed
  - topic/providers
source: brainstorming session, 2026-07-02
created: 2026-07-02
updated: 2026-07-02
---

# Crawl4AI provider adapter — Design

> **Status: design only.** This document specifies the change. No implementation has started;
> nothing here is code. See [[../../research/crawl4ai/report|docs/research/crawl4ai/report.md]] for
> the background research this design builds on (Crawl4AI's license, feature set, and fit for
> trawl).

> [!info] Scope extended after this spec was written
> This spec scoped the adapter as **scrape-only** (see "Non-goals" below). A follow-up planning
> session extended the scope to include basic multi-page crawling, un-deferring trawl's `crawl`
> capability for this one provider — see
> [[../../decisions/0020-crawl4ai-adapter|ADR-0020]] and the execution plans in
> [[../../plans/mvp-1.1/README|docs/plans/mvp-1.1/]]. The config/adapter-contract sections below
> (optional API key, configurable `base_url`) are unchanged and still accurate; only the
> scrape-only framing in "Non-goals" and the alternatives section is superseded.

## Problem

trawl currently has two provider adapters — Firecrawl and Exa — both hosted SaaS APIs that require
a paid API key and have a fixed, hardcoded `base_url`. A user asked to connect trawl to
[Crawl4AI](https://github.com/unclecode/crawl4ai) instead: an open-source, self-hosted crawler that
runs as a server the *user* stands up themselves, either on their own machine (local Docker
container) or on a VPS they control and optionally expose publicly.

This is a genuinely free `scrape` path — no vendor, no billing, no forced API key — which fits
trawl's own "local-only, bring-your-own-keys, no billing" positioning better than a third hosted
provider would. But it doesn't fit trawl's current adapter shape, which assumes every provider is a
fixed SaaS endpoint identified by an API key.

## What Crawl4AI actually is, for this design's purposes

Crawl4AI ships a Docker server (`unclecode/crawl4ai` image) that exposes a plain REST API, by
default on port `11235`:

- `POST /crawl` — crawl one or more URLs, returns a rich result per URL (`markdown`,
  `extracted_content`, `links`, etc.) inside `{"success": bool, "results": [...]}`.
- `POST /md` — lighter-weight, markdown-only extraction for a single URL, with a `"f"` (filter)
  parameter (`raw`, `fit`, `bm25`, `llm`) to control noise filtering.
- `GET /health` — liveness check.

The server runs the actual browser (Playwright/Chromium) on its own side. **A client of this API —
trawl — never needs Playwright, Chromium, or the `crawl4ai` Python package installed.** It's a
plain `httpx` client, architecturally identical to how `FirecrawlAdapter` and `ExaAdapter` already
work.

As of Crawl4AI v0.9.0, the server is secure-by-default: it binds to loopback only unless the
operator configures a token, and protected endpoints expect `Authorization: Bearer <token>`. This
means "local machine" and "VPS, publicly exposed" are **the same client code path** — only the
`base_url` and whether a token is configured differ. trawl does not manage the Crawl4AI server's
lifecycle or security configuration; it only talks to whatever server the user points it at.

## Non-goals

- trawl does not install, run, or manage a Crawl4AI server. Standing up the server (Docker locally,
  or on a VPS) is the user's responsibility; trawl's docs point to Crawl4AI's own self-hosting guide.
- No `search` capability. Crawl4AI has no query-based web search endpoint — it crawls URLs you give
  it, not a search index. This adapter only ever satisfies trawl's `scrape` capability.
- No support for Crawl4AI's async job-queue endpoints (`/crawl/job`, `/job/{task_id}`, webhooks) in
  this design. trawl's adapter interface is synchronous, single-call; the plain `/crawl` and `/md`
  endpoints already match that shape. Job-queue support (useful for very slow/large crawls) is a
  possible future extension, not part of this design.
- No changes to `search()`'s abstract-method contract on `BaseAdapter` beyond what's needed for this
  one adapter. Broader "capability-optional methods" refactors are out of scope.

## Design

### 1. Config & adapter-contract changes (shared, backward-compatible)

`ProviderConfig` (`src/trawl/config.py`) gains three fields, all optional, all defaulting to today's
behavior for existing providers:

- `api_key_env: str | None = None` — was required (`str`); now optional. A provider with no key
  configured is valid, not an error.
- `base_url: str | None = None` — new. Lets a provider's endpoint be configured per-instance instead
  of hardcoded on the adapter class.
- `mode: str = "crawl"` — new. Provider-specific tuning knob; only Crawl4AI reads it (selects
  `/crawl` vs `/md`), but it lives on the shared config model rather than a Crawl4AI-only subclass,
  matching trawl's existing flat `ProviderConfig` shape.

`resolve_api_key(name, provider)` changes: if `provider.api_key_env` is `None`, return `None`
immediately (no key required, no error). If it's set but the env var is unset/empty, behavior is
unchanged from today (raises `ConfigError`, which `Engine.from_config` already catches and records
as a skipped provider).

`BaseAdapter.__init__` (`src/trawl/providers/base.py`) changes from `(self, api_key: str)` to
`(self, api_key: str | None = None, base_url: str | None = None)`.

`Engine.from_config` (`src/trawl/engine.py`) changes its adapter-construction call from
`registry[name](resolve_api_key(name, provider))` to
`registry[name](api_key=resolve_api_key(name, provider), base_url=provider.base_url)`.

`FirecrawlAdapter` and `ExaAdapter` are unaffected in behavior: they keep their hardcoded
`base_url` class attribute as the default and simply accept (and currently ignore) the new
constructor parameter. `resolve_api_key` still raises for them exactly as before, since their
`api_key_env` stays set in `examples/trawl.toml`.

### 2. `Crawl4AIAdapter`

New file `src/trawl/providers/crawl4ai.py`, following the existing adapter shape
(`FirecrawlAdapter`/`ExaAdapter`) as closely as possible:

- `name = "crawl4ai"`
- `capabilities = {SCRAPE}` (no `SEARCH`)
- `base_url` defaults to `"http://localhost:11235"` when the config doesn't set one — covers the
  zero-config local-Docker case out of the box.
- `mode` (`"crawl"` or `"md"`) comes from `ProviderConfig.mode`, passed through the constructor.
- `_headers()`: `{"Content-Type": "application/json"}`, plus `Authorization: Bearer {api_key}` only
  when `api_key` is truthy. No key configured → no `Authorization` header sent at all (the plain
  local-loopback case). A key configured → sent as a Bearer token (the VPS/JWT-protected case).

**`scrape(url)`:**

- `mode="crawl"` (default): `POST {base_url}/crawl`, body `{"urls": [url]}`, timeout 60s. Response
  is `{"success": bool, "results": [...]}`. Take `results[0]`; map `.get("markdown")` (falling back
  the way `FirecrawlAdapter` does: `data.get("markdown") or data.get("content") or ""`) into
  `Document.content`; put the full result dict into `Document.raw`.
- `mode="md"`: `POST {base_url}/md`, body `{"url": url, "f": "fit"}` (fit-filtered markdown as the
  default filter — the closest analog to Firecrawl's default clean-markdown behavior). Map the
  response's markdown field into `Document.content`.
- Failure handling: non-2xx status, or `success: false` in a `/crawl` response, raises
  `ProviderError("crawl4ai", "scrape", ...)`, matching the existing adapters' error shape.
  Additionally — unlike the hosted adapters, which can assume the vendor's server is always
  reachable — this adapter must catch connection-level failures (`httpx.ConnectError`,
  `httpx.TimeoutException`) explicitly and wrap them into the same `ProviderError`, since "the user
  forgot to start their Docker container" is an expected, common failure mode here, not an edge
  case.

**`search(query, max_results)`:** raises
`ProviderError("crawl4ai", "search", "crawl4ai does not support search")`. This satisfies
`BaseAdapter`'s abstract method (required for the class to be instantiable) but is unreachable
through normal routing — `PriorityRouter.plan()` already filters providers by capability before any
method is called, so `search()` only fires if a caller forces `provider="crawl4ai"` on a search
request. It should fail loudly and clearly in that case rather than silently returning nothing.

Register in `ADAPTER_REGISTRY` (`src/trawl/providers/__init__.py`): `"crawl4ai": Crawl4AIAdapter`.

### 3. Example config and docs

`examples/trawl.toml` gains:

```toml
[providers.crawl4ai]
enabled = false
base_url = "http://localhost:11235"
mode = "crawl"
```

`enabled = false` by default — unlike Firecrawl/Exa, Crawl4AI does nothing useful until the user has
separately stood up a server, so shipping it pre-enabled would mean silent, confusing failures for
anyone who runs `trawl init` without reading further. It's not added to `routing.scrape` by default
for the same reason; a user who enables it adds `"crawl4ai"` to their own routing order.

README gets a short section explaining the two deployment modes are one code path: set `base_url` to
`http://localhost:11235` for a local Docker container, or to a VPS's public URL with `api_key_env`
pointing at an env var holding a Bearer token if JWT auth is enabled on that server. It links to
Crawl4AI's own [self-hosting guide](https://docs.crawl4ai.com/core/self-hosting/) for actually
running the server — trawl documents how to *connect*, not how to *host*.

`CONTRIBUTING.md`'s provider-adapter checklist gets a note that `base_url`-configurable, optionally
keyless providers are now a supported adapter shape, not just the keyed-SaaS shape the checklist
currently implies.

### 4. Testing

Mocked HTTP tests via `respx`, same pattern as the existing Firecrawl/Exa test files: success case
for both `/crawl` and `/md` modes, `success: false` response, non-2xx response, and a simulated
connection failure (server not running) asserting it surfaces as a `ProviderError`, not a raw
`httpx` exception. An optional live test, gated behind an environment variable (e.g.
`CRAWL4AI_LIVE_TEST_URL` pointing at a real running server), skips cleanly when unset — matching
the existing live-test convention in `CONTRIBUTING.md`.

## Alternatives considered

**Embed the `crawl4ai` Python package in-process** (call `AsyncWebCrawler().arun(url)` directly
instead of talking to a server over HTTP) — this was the shape recommended in the earlier
[[../../research/crawl4ai/report|research report]], before this conversation's requirement
("connect to a local install *or* a publicly-exposed VPS install") came up. Rejected for this
design because:

- It requires bundling Playwright + a ~300 MB Chromium download into trawl's own install footprint,
  which the HTTP-client approach avoids entirely — the browser lives on the server, wherever that
  is.
- It can't represent "connect to a remote VPS" at all — an in-process library only ever runs
  locally. The HTTP-client approach handles local and remote with the same code, just a different
  `base_url`.
- It would need process-level mocking in tests (mocking `AsyncWebCrawler.arun`) instead of the
  `respx` HTTP mocking every other adapter test already uses.

**Generic `options: dict[str, Any]` config field** instead of a typed `mode: str` field — considered
for the `/crawl`-vs-`/md` toggle, to avoid growing `ProviderConfig` with adapter-specific fields
long-term. Rejected for now as premature generality: there's exactly one such toggle needed today,
and trawl's existing config models favor small, explicit, typed fields over opaque dicts. If more
providers need adapter-specific knobs later, revisit then.

## Open questions

- Should the `mode` field's read access be adapter-specific (only `Crawl4AIAdapter` looks at it) in
  a way that's discoverable, or does it need a comment in `config.py` noting which providers consume
  it? Leaning toward a code comment; not a blocker.
- Crawl4AI's JWT flow includes a `POST /token` endpoint that mints a token from an email address with
  no real credential check (a known, disclosed upstream behavior, not a trawl concern) — trawl's
  docs should be clear that the Bearer token in `api_key_env` is *whatever token the operator's
  server setup produced*, not something trawl requests or manages on the user's behalf.
- Exact JSON key names in `/md`'s response body weren't pinned down during this design pass (the
  scraped docs showed request shapes clearly but not a full response example for `/md` specifically,
  only for `/crawl`). Implementation should verify against a running server or Crawl4AI's
  `CrawlResult` API reference before finalizing the `/md` parsing path, and use the same defensive
  `.get(...) or ...` fallback style already used elsewhere rather than assuming one exact key.
