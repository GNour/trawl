---
title: "04 · v1 / MVP scope cut"
tags:
  - type/project
  - status/in-progress
  - topic/system-design
  - topic/business
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# 04 · v1 / MVP scope cut

The v1 is deliberately narrow. The bet is that **benchmark-backed smart routing** (the hero)
plus a frictionless multi-provider experience is enough to earn developer adoption.

## In

- **Python core engine:** adapters, normalization, `PriorityStrategy` + `QuotaAwareStrategy` +
  **`QualityStrategy`** (benchmark-informed routing defaults, no LLM in the hot path), executor
  w/ fallback, local config/key store, quota tracker, usage reporter.
- **Launch providers (4):** **Firecrawl, Exa, Tavily, + one SERP (Serper)** — covering
  full-content, semantic, citation, and raw SERP. More follow once the adapter contract is
  proven (and the community contributes the long tail — see [[01-strategy#Distribution — open-core|open-core]]).
- **Capabilities:** **search + scrape combo** only.
- **Surfaces:** CLI + Python SDK + `trawl serve` (**HTTP + MCP**).
- **Hero deliverable — offline eval harness + public benchmark:** golden query sets per
  category, an offline LLM-judge scoring pipeline, published results, and the benchmark-derived
  routing defaults that power `QualityStrategy`. **Ships at launch** — the proof behind "routes
  to the best provider" and the cold-start for routing intelligence.
- **Control plane:** auth, config/key service (envelope-encrypted) + "test key", sync, usage +
  derived-signal ingestion, **signed allowance leases**, Stripe subscription.
- **Dashboard:** setup wizard, provider toggles + drag-order + quota caps, basic usage view,
  billing.

## Out (designed-for, built-later)

Crawl · scheduled deep research · `LLMStrategy` / categorized smart-search · provider
categories as a routing input · second-brain result storage + reports · OAuth "connect"
onboarding · managed-resale tier · team / multi-seat · non-Python SDKs.

See the [[05-roadmap|Roadmap]] for when these land.

## Pricing

BYOK means no per-call markup in v1; revenue comes from the **subscription**, metered on
**trawl's own calls** (independent of provider quotas). See
[[decisions/0017-pricing-enforcement|ADR-0017]].

- **Free tier** — capped trawl-calls/month (enforced even when provider limits aren't reached),
  **MCP included**, basic local routing, the free-tier-drainer (top-of-funnel).
- **Pro (flat monthly)** — expanded trawl-call limits + the server-side value:
  **benchmark-backed smart routing**, reliability/fallback SLAs, higher local rate limits,
  production `serve` (HTTP + MCP), usage analytics.
- **Enforcement:** signed allowance leases (bulk, not per-call); the paid value lives
  server-side, so a cracked free client is stuck with dumb local routing.

Per-call margin arrives with the **managed-resale tier (Phase 3)**, positioned as the
convenience/overflow valve — not price arbitrage. Exact numbers are [[07-open-questions|open]]
and the architecture doesn't depend on them.

---
[[03-architecture|← Architecture]] · [[docs/README|Index]] · [[05-roadmap|Next: Roadmap →]]
