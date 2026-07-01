---
title: "ADR-0020 · Add a self-hosted Crawl4AI adapter and un-defer crawl, scoped to it"
tags:
  - type/decision
  - status/accepted
  - topic/system-design
  - topic/providers
  - ai/ready
source: internal - trawl design sessions (2026-07-02), grill-me interview
created: 2026-07-02
updated: 2026-07-02
---

# ADR-0020 · Add a self-hosted Crawl4AI adapter and un-defer crawl, scoped to it

**Status:** Accepted · **Date:** 2026-07-02

## Context

[[decisions/0002-v1-wedge|ADR-0002]] made search + scrape the v1 wedge and explicitly deferred
**crawl** (fetching many pages from one seed URL) as a capability — see
[[04-v1-scope|v1 Scope]], which lists "Crawl" under things deferred past v1. [MVP
1](plans/mvp-1/README.md) shipped that wedge with exactly two hosted providers, Firecrawl and
Exa, and its Definition of Done deliberately gates further providers: *"`ADAPTER_REGISTRY`
contains exactly the MVP providers unless another provider has been explicitly approved"*
([[plans/mvp-1/0002-two-provider-adapters|0002]]).

A user requested trawl support [Crawl4AI](https://github.com/unclecode/crawl4ai) — an
open-source, self-hosted crawler the user runs themselves (local Docker container, or their own
VPS, optionally publicly exposed) rather than a hosted SaaS API. Research
([[research/crawl4ai/report|report]]) found it Apache-2.0 licensed, free, and — because its
Docker server exposes a plain REST API (`/crawl`, `/md`, deep-crawl config) — connectable with a
plain `httpx` client identical in shape to the existing adapters, adding **zero new
dependencies** to `pyproject.toml`. An initial design
([[superpowers/specs/2026-07-02-crawl4ai-adapter-design|spec]]) scoped this as a `scrape`-only
addition. A follow-up planning session asked to go further: use Crawl4AI's native deep-crawl
support for basic multi-page crawling too, which means un-deferring the "Crawl" capability ADR-0002
put off.

## Decision

1. **Add Crawl4AI as a new provider adapter**, connecting over HTTP to a Crawl4AI server the user
   already runs (local or remote/VPS) — trawl does not install, run, or manage that server. This
   is the "explicit approval" [[plans/mvp-1/0002-two-provider-adapters|MVP 1's DoD]] requires for
   a third provider.
2. **Un-defer the "Crawl" capability, scoped to Crawl4AI only.** Add `crawl` as a first-class
   third capability on `BaseAdapter` (alongside `search`/`scrape`), returning many `Document`s
   from one seed URL. No other adapter implements it today — Firecrawl and Exa simply don't
   declare the capability, the same pattern Crawl4AI uses for not declaring `search`. This is a
   narrow, adapter-scoped un-deferral: it does not reopen scheduled deep research or any other
   deferred v1 item, and it stays "basic" (bounded page count, synchronous call, no job queue).
3. **This work lands as its own phase, `docs/plans/mvp-1.1/`, not inside `docs/plans/mvp-1/`.**
   MVP 1 stays frozen as the shipped, verified artifact its docs describe; mvp-1.1 is additive.
4. **`search`/`scrape`/`crawl` all become capability-gated, non-abstract methods** on
   `BaseAdapter` (default implementation raises `NotImplementedError`) instead of `search`/`scrape`
   being mandatory-abstract while `crawl` is optional. `PriorityRouter` already filters adapters by
   declared `capabilities` before calling any method, so this default body is a safety net for
   forced/out-of-band calls, not a routing behavior change.

## Alternatives

- **Embed the `crawl4ai` Python package in-process** instead of talking to a server over HTTP —
  rejected in the original design spec: it would bundle Playwright + a Chromium download into
  trawl's own install, and can't represent "connect to a remote VPS" at all.
- **Keep this scrape-only** (the original design spec's scope) — rejected on request in favor of
  also covering basic multi-page crawling, since Crawl4AI's server natively supports deep-crawl
  and the marginal cost of exposing it as a real capability (vs. a one-off adapter-internal hack)
  is a cleaner, reusable architecture.
- **Adapter-internal multi-page fetch with no new capability** — rejected: `Document` is
  fundamentally one-URL-in/one-content-out; representing "many pages" without a new response
  shape (`CrawlResult`) would be a workaround bolted onto `scrape`, not a real capability.
- **Full crawl support in `trawl bench`** — rejected for this phase. `bench.py`'s workload/scoring
  shape (`expected_domains`, `must_include` against one document) doesn't yet have a sensible
  multi-document equivalent; forcing one now would be scope creep. `bench.py` instead gets an
  explicit "crawl not yet benchmarkable" branch so a `crawl`-capability workload item fails loudly
  instead of silently falling through to a `scrape` call it was never meant to make.
- **Land Crawl4AI inside `docs/plans/mvp-1/`** — rejected because MVP 1 is documented elsewhere as
  "Status: implemented" with a closed Definition of Done; reopening it to add a third provider and
  a new capability would blur what "MVP 1 shipped" actually means for anyone reading it later.

## Consequences

- trawl gains a genuinely free, zero-key `scrape` path, reinforcing its own
  "local-only, bring-your-own-keys, no billing" positioning — one provider now needs no key at
  all.
- trawl also gains a real `crawl` capability for the first time, three phases early relative to
  the original roadmap's "Phase 2: more providers ... crawl" ([[05-roadmap|Roadmap]]), but scoped
  narrowly enough (one provider, bounded page count, no bench support, no job queue) that it
  doesn't pull forward the rest of Phase 2.
- `docs/plans/mvp-1/README.md` and `CONTRIBUTING.md`'s MVP-1-scoped language (the "exactly the MVP
  providers" DoD line, the "MVP 1 accepts..." scope section) becomes a historical snapshot rather
  than the current state; both get a one-line pointer to this ADR and `mvp-1.1/` rather than a
  rewrite, so they remain accurate as *what MVP 1 shipped* while not misleading a reader about
  what's true today.
- Firecrawl and Exa do not gain `crawl` support as part of this decision. If a future need arises
  to route crawl calls across multiple providers the way search/scrape already do, that's a
  separate decision when it's actually needed, not spec'd speculatively here.

## Plans

- [[plans/mvp-1.1/README|mvp-1.1 index]]
- [[plans/mvp-1.1/0001-crawl-capability-foundation|0001 · Crawl capability foundation]]
- [[plans/mvp-1.1/0002-crawl4ai-adapter|0002 · Crawl4AI adapter]]
