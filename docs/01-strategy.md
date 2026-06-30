---
status: status/in-progress
type: type/doc
topics: [topic/business, topic/ai]
ai: [ai/opinion]
source: "internal — trawl design sessions (2026-06-30)"
created: 2026-06-30
updated: 2026-06-30
---

# 01 · Strategy

_The business spine. Outcome of the 2026-06-30 grill-me / CEO review. Where this refines the
[architecture](03-architecture.md) or [scope](04-v1-scope.md), this page wins._

## Moat — what gets harder to copy as we grow

A wrapper is easy to start and hard to defend. Our defensibility comes from two data-driven,
compounding advantages — convenience is table stakes, not the moat.

1. **Routing-intelligence moat (primary, compounding).** A learned model of *which provider
   gives the best result, at the lowest cost, for this kind of query*. It improves with usage
   and is invisible/un-copyable — a dataset, not a feature. **This is the bet-the-company moat
   and the v1 hero.** See [ADR-0011](decisions/0011-moat.md).
2. **Second-brain lock-in moat (later phase).** Stored research → knowledge → reports. Once a
   user's accumulated knowledge lives in trawl, leaving means abandoning it. Demoted to a
   later phase — not a v1 headline.

Resale economics and distribution are **tactics / margin engines, not the identity**.

## How the routing intelligence learns (the quality signal)

The moat is only real if we can measure *"was this result good?"* — and our caller is often a
machine, so explicit feedback won't carry it. See [ADR-0013](decisions/0013-quality-signal.md).

- **Backbone — trawl-run offline evaluation harness.** Golden query sets per category, run
  across all providers periodically, scored by an LLM judge **offline (never in the hot
  path)**. Needs **no user data**. Solves cold-start, so we ship credible smart routing on day
  one.
- **Public benchmark.** The eval results published as *"The Web-Data Provider Benchmark"* — a
  content/distribution flywheel and the proof behind the routing claim. **Ships at launch.**
- **Amplifier — implicit user signals.** Success / latency / cost + behavioral tells (re-query
  = dissatisfaction, scraped-a-result = useful, agent stopped = satisfied) personalize routing
  on top of the global benchmark.

## Privacy ↔ intelligence reconciliation (signals, not content)

See [ADR-0012](decisions/0012-telemetry.md).

- We **never upload raw queries or raw results** — only **derived signals** (query
  embedding/category, chosen provider, latency, cost, quality proxy). Keeps the *"your results
  never touch our servers"* claim **literally true** while still training routing.
- The second brain is **local-first**, with optional **end-to-end-encrypted** cloud sync (we
  store ciphertext we cannot read).
- **Two-tier packaging:** a **privacy-max** mode (pure local, zero telemetry) and an
  **intelligence** mode (share signals → smart routing + synced second brain). Default to
  intelligence; privacy-max defuses hardliners and enterprise procurement.

## ICP — who v1 is for

See [ADR-0014](decisions/0014-icp.md).

- **Primary: builders / developers (infra-first).** Land via MCP server + SDK, bottoms-up,
  developer-led growth. Routing intelligence compounds fastest when machines hammer the API.
- Knowledge-workers / the second brain are a **deliberate later expansion**. v1 marketing
  language is developer-infra, **not** "deep research reports."

## Monetization — sell intelligence + reliability, not calls

See [ADR-0015](decisions/0015-monetization.md).

- The free-tier optimizer is **top-of-funnel acquisition**, not the business.
- **We do not compete on being the cheapest** — there's always a free tier or a cheaper proxy.
  We compete on being the **smartest and most reliable**, with a convenience tier for those
  who'd rather not think about it.
- **Resale (Phase 3) is the convenience / overflow valve** — "drain your free tiers first; the
  instant they run out, trawl catches you with managed credits, zero new signups."
  Complementary to free-tier draining; sells convenience, **not** price arbitrage.

## Distribution — open-core

See [ADR-0016](decisions/0016-open-core.md).

- **Open (Apache/MIT):** engine, provider adapters, CLI, MCP server. Wins developer trust +
  distribution, and lets the **community contribute adapters 5→40** — a moat accelerator we
  don't pay for.
- **Closed / cloud-only:** the learned routing model, control plane, benchmark data pipeline,
  second brain, team/governance, analytics.
- **Discipline:** the open/closed line is crisp and public — *open = plumbing, closed = brain*.
  No rug-pulls. A fork of the open part gets only a dumb local router.

## Pricing & enforcement (v1)

See [v1 Scope → Pricing](04-v1-scope.md#pricing) and [ADR-0017](decisions/0017-pricing-enforcement.md).

- **Free** and **Pro** tiers at launch. **MCP available on the free tier.**
- trawl meters its **own calls**, independent of provider quotas. Free = capped trawl-calls
  (even if provider limits aren't reached); Pro = expanded limits + the genuinely valuable,
  server-side capabilities (smart routing, reliability SLAs, higher rate limits, production
  `serve`, analytics).
- **Enforcement = signed allowance leases (bulk, not per-call).** Keeps the hot path 100%
  local; no DRM in the open client; the paid value lives server-side.

---
[← Overview](00-overview.md) · [Index](README.md) · [Next: Brand →](02-brand.md)
