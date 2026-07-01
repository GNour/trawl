---
title: "MVP 1.1 Implementation Plans"
tags:
  - type/project
  - status/in-progress
  - topic/backend
  - topic/ai
  - topic/providers
  - ai/ready
source: derived from grill-me planning session (2026-07-02), see decisions/0020-crawl4ai-adapter
created: 2026-07-02
updated: 2026-07-02
---

# MVP 1.1 Implementation Plans

> [!info] Relationship to MVP 1
> [[plans/mvp-1/README|MVP 1]] is complete and frozen as shipped — its plans describe what was
> built and verified, not what's true going forward. **mvp-1.1 is additive**, not a reopening of
> MVP 1: it adds a third provider adapter and a new capability on top of the MVP 1 surface,
> under the explicit approval recorded in [[decisions/0020-crawl4ai-adapter|ADR-0020]].

mvp-1.1 connects trawl to a self-hosted [Crawl4AI](https://github.com/unclecode/crawl4ai) server
— local Docker container or a user's own VPS, optionally publicly exposed — as a new provider
adapter. Unlike Firecrawl and Exa, it needs no API key by default and talks to a `base_url` the
user configures rather than a fixed vendor domain. It also un-defers trawl's **crawl** capability
(many pages from one seed URL), scoped narrowly to this one provider — see
[[decisions/0020-crawl4ai-adapter|ADR-0020]] for the full reasoning and alternatives considered.

## Source Inputs

- Research: [[research/crawl4ai/report|Would Crawl4AI Benefit trawl? — Deep Research]]
- Design: [[superpowers/specs/2026-07-02-crawl4ai-adapter-design|Crawl4AI provider adapter — Design]]
  (note: that spec scoped `scrape`-only; [[decisions/0020-crawl4ai-adapter|ADR-0020]] extended the
  scope to include basic crawl, superseding the spec's non-goals section on that point)
- Decision: [[decisions/0020-crawl4ai-adapter|ADR-0020 · Add a self-hosted Crawl4AI adapter and un-defer crawl, scoped to it]]

## Plan Set

| # | Plan | Purpose |
|---|---|---|
| 0001 | [[plans/mvp-1.1/0001-crawl-capability-foundation\|Crawl Capability Foundation]] | Add `crawl` as a first-class, capability-gated engine capability (models, `BaseAdapter`, routing, executor, CLI, MCP, bench guard) with no adapter implementing it yet. |
| 0002 | [[plans/mvp-1.1/0002-crawl4ai-adapter\|Crawl4AI Adapter]] | Add `Crawl4AIAdapter` (scrape + crawl) over HTTP to a user-run Crawl4AI server, config plumbing, docs, and tests. |

## Execution Order

Run in order — 0002 depends on the capability plumbing 0001 adds.

1. `0001-crawl-capability-foundation.md`
2. `0002-crawl4ai-adapter.md`

## Explicitly Deferred

- `trawl bench` support for the `crawl` capability (no multi-document scoring shape exists yet).
- `crawl` support on Firecrawl or Exa (they keep `capabilities = {SEARCH, SCRAPE}` unchanged).
- Crawl4AI's async job-queue endpoints (`/crawl/job`, `/job/{task_id}`, webhooks) — this stays
  synchronous, bounded (`max_pages`, default 10, no hard ceiling).
- Any other Crawl4AI feature not needed for `scrape`/`crawl`: screenshots, PDF export, structured
  CSS/LLM extraction, session management. Possible future adapter extensions, not part of this
  phase.

## Definition Of Done

- `crawl4ai` is registered in `ADAPTER_REGISTRY`, `capabilities = {SCRAPE, CRAWL}`.
- `trawl providers` shows `crawl4ai` with correct status when no key is configured (key is
  optional, unlike Firecrawl/Exa).
- `trawl scrape <url> --provider crawl4ai` works against a local Crawl4AI Docker server.
- `trawl crawl <url> --provider crawl4ai [--max-pages N]` works against a local Crawl4AI Docker
  server, defaults to 10 pages, no domain restriction imposed by trawl.
- Pointing `base_url` at a remote/VPS Crawl4AI server with a Bearer token (via `api_key_env`)
  works identically to the local case.
- `search()` is not implemented by `Crawl4AIAdapter` (capability not declared) and is never called
  by normal routing.
- A `crawl`-capability workload item in `trawl bench` fails with a clear, explicit error, not a
  silent fallthrough to `scrape`.
- `examples/trawl.toml` ships a `[providers.crawl4ai]` block, `enabled = false`.
- Mocked HTTP tests cover both endpoints trawl calls (`/crawl`, `/md`) and connection-failure
  handling; an optional live test skips cleanly without a running server.
- `docs/plans/mvp-1/README.md` and `CONTRIBUTING.md` carry pointers to
  [[decisions/0020-crawl4ai-adapter|ADR-0020]] and this plan set next to their now-superseded
  MVP-1-only language.

---
[[plans/mvp-1/README|← MVP 1 index]] · [[decisions/0020-crawl4ai-adapter|ADR-0020]] · [[docs/README|Docs index]]
