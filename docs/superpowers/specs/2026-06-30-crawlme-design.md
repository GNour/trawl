# trawl — Design Document

**Date:** 2026-06-30
**Status:** Approved for planning
**Authors:** Founding team
**Name:** trawl (trawl.dev) — formerly "crawlme"; renamed during brand work to fit the
intelligent-routing positioning. Repo folder still `crawlme/` for now.

---

## 1. Summary

**trawl** is a unified wrapper over the best web-search / scrape / crawl / deep-research
providers (Firecrawl, Exa, Tavily, SERP APIs, etc.) — "OpenRouter/LiteLLM, but for web
data." A developer installs one tool, connects multiple providers, and gets a single API +
CLI + SDK + MCP server with smart, policy-based routing across all of them.

The v1/MVP is deliberately narrow: **BYOK (bring-your-own-keys)** with a flat subscription,
a **search + scrape** wedge, **policy-based routing**, and an **API/CLI/MCP-first** surface.
Later phases add categorized smart-search, scheduled deep research, a "second brain"
knowledge layer, and a managed-resale tier (the "one master key" north star).

**Positioning (UVP):**
> **trawl — the open-source web-data layer for AI agents.**
> One MCP server / SDK connects every search + scrape provider, and trawl routes each
> query to the *best* one — proven by our open provider benchmark, with quota-aware fallback
> that drains your free tiers first. Your results never touch our servers.

The standout claim is the intersection no incumbent occupies today: **intelligent** (best-
provider routing, benchmark-backed) + **open** (distribution, trust, community adapters) +
**MCP-native** + **privacy-credible** (signals-not-content) + **cost-smart** (free-tier
draining) — all true at launch. LiteLLM/OpenRouter are LLM routing; Firecrawl is a single
first-party provider; SERP APIs are dumb pipes. The intersection is the white space.

---

## 1A. Business strategy, moat & positioning

_Outcome of the 2026-06-30 grill-me / CEO review. These decisions take precedence where they
refine §1–§12 below._

### Moat — what gets harder to copy as we grow
1. **Routing-intelligence moat (primary, compounding).** A learned model of "which provider
   gives the best result, at the lowest cost, for *this kind* of query." It improves with
   usage and is invisible/un-copyable (a dataset, not a feature). This is the bet-the-company
   moat and the v1 hero.
2. **Second-brain lock-in moat (later phase).** Stored research → knowledge → reports. Once a
   user's accumulated knowledge lives in trawl, leaving means abandoning it. Demoted to a
   later phase; not a v1 headline.
3. Resale economics and distribution are **tactics/margin engines, not the identity.**

### How the routing intelligence learns (the quality signal)
- **Backbone: trawl-run offline evaluation harness.** We maintain golden query sets per
  category and periodically run them across all providers, scoring relevance with an LLM judge
  **offline (never in the hot path)**. Needs **no user data**. Solves cold-start (we can ship
  "smart routing" credibly on day one) and doubles as marketing.
- **Public benchmark.** The eval results are published as "The Web-Data Provider Benchmark"
  (best provider for finance vs. code vs. news, etc.) — a content/distribution flywheel and
  the proof behind the routing claim. **Ships with launch.**
- **Amplifier: implicit user signals.** Success/latency/cost + behavioral tells (re-query =
  dissatisfaction, scraped-a-result = useful, agent stopped = satisfied) personalize routing
  on top of the global benchmark. Explicit `feedback()` API is a bonus, not a dependency.

### Privacy ↔ intelligence reconciliation (signals, not content)
- We **never upload raw queries or raw results.** We upload **derived signals**: query
  embedding/category, chosen provider, latency, cost, quality proxy. Enough to train routing;
  keeps the "your results never touch our servers" claim **literally true**.
- The second brain is **local-first**, with optional **end-to-end-encrypted** cloud sync
  (we store ciphertext we cannot read).
- **Two-tier packaging:** a **privacy-max** mode (pure local, zero telemetry, no second brain)
  and an **intelligence** mode (share signals → smart routing + synced second brain).
  Default to intelligence; privacy-max defuses hardliners and enterprise procurement.

### ICP — who v1 is for
- **Primary: builders/developers (infra-first).** Land via MCP server + SDK, bottoms-up,
  developer-led growth. Routing intelligence compounds fastest when machines hammer the API.
- Knowledge-workers / the second brain are a **deliberate later expansion**, not parallel
  work. v1 marketing language is developer-infra, **not** "deep research reports."

### Monetization — sell intelligence + reliability, not calls
- The free-tier optimizer is **top-of-funnel acquisition**, not the business.
- **We do not compete on being the cheapest web-data calls** (there's always a free tier or a
  cheaper proxy). We compete on being the **smartest and most reliable**, with a convenience
  tier for those who'd rather not think about it.
- **Resale (Phase 3) is repositioned as the convenience/overflow valve** — "drain your free
  tiers first; the instant they run out, trawl catches you with managed credits, zero new
  signups." Complementary to free-tier draining, sells convenience, **not** price arbitrage.

### Distribution model — open-core
- **Open (Apache/MIT):** engine, provider adapters, CLI, MCP server. Wins developer trust +
  distribution, and lets the **community contribute adapters 5→40** (a moat accelerator we
  don't pay for).
- **Closed / cloud-only:** the learned routing model, control plane, benchmark data pipeline,
  second brain, team/governance, analytics.
- **Discipline:** the open/closed line is crisp and public — open = plumbing, closed = brain.
  We never yank open features back behind the paywall (no rug-pull). A fork of the open part
  gets only a *dumb local router*; the brain is server-side.

### Pricing & enforcement (v1)
- **Free tier** and **Pro tier** at launch. **MCP is available on the free tier.**
- trawl meters its **own calls**, independent of provider quotas. Free tier = capped
  trawl-calls (even if provider limits aren't reached); Pro = expanded limits + the smart
  routing, reliability/fallback SLAs, higher local rate limits, production `serve`/MCP, and
  usage analytics.
- **Enforcement = signed allowance leases (bulk, not per-call).** On sync, the control plane
  issues a signed, short-lived allowance (e.g., "N calls, valid 24h"; Pro = larger/longer).
  The engine decrements locally (hot path stays 100% local; offline works within the lease)
  and re-leases in bulk when exhausted/expired. **No DRM in the open client** — the genuinely
  valuable capabilities live server-side, so a cracked free client is stuck with dumb routing.

---

## 1B. Brand & identity

_Outcome of the 2026-06-30 brand session._

- **Name / domain:** **trawl** — trawl.dev. The name *is* the strategy: cast one net across
  every provider, keep the best catch.
- **Hero tagline:** **"Every source. Routed to the best one."** (sells the routing intelligence)
- **Descriptor / subtitle:** "The open web-data layer for AI agents."
- **Direction:** "Signal" — sells the *intelligence*, not the net. Developer-infra credibility
  with a routing-forward mark.
- **Logo:** primary mark = **"Converge"** (three source nodes curving into one bright "best"
  node); favicon/app-icon = gradient **"t" monogram** for small sizes.
- **Palette:** Ink `#0F172A` (base), Indigo `#6366F1` (primary), Cyan `#22D3EE` (accent — the
  "best result"), Periwinkle `#818CF8` (secondary), Paper `#FFFFFF` (text on dark).
- **Type:** Inter (wordmark / headings / UI); JetBrains Mono (CLI / code / API docs).
- **Voice:** precise, developer-first, no hype — "smart and reliable infra," not "magic."

---

## 2. Goals & non-goals

### v1 goals
- One install (`pipx install trawl`) gives an AI dev unified access to multiple web-data
  providers through CLI, Python SDK, a local HTTP endpoint, and an **MCP server**.
- **Policy-based routing** with user-controlled ordering and **quota-aware fallback**, so a
  user can drain free tiers across providers in their preferred order before paying anyone.
- **Delightful onboarding** through a web dashboard: a guided wizard to paste/validate keys,
  toggle providers, and set order + quota caps — then sync that config down to the machine.
- Strong privacy posture: **search/scrape calls execute locally on the user's machine; raw
  queries and web results never touch trawl's servers.** We upload only **derived signals**
  (see §1A "signals, not content") to train routing — and only in intelligence mode.
- A clean metering spine (usage events + derived routing signals) that powers dashboards,
  the routing-intelligence model, and billing/leases.
- Benchmark-backed **smart routing as the v1 hero**, with the public benchmark shipped at launch.

### Non-goals (v1) — designed-for, built-later
- Crawl and scheduled deep research capabilities.
- LLM-based smart routing / categorized smart-search.
- Provider categories (finance/software/web/news) as a routing input.
- "Second brain": storing searches + results, analysis, markdown reports, knowledge building.
- OAuth "connect" onboarding for providers that support it.
- Managed-resale tier ("one master key", auto-provisioned provider keys).
- Team / multi-seat, non-Python SDKs.

---

## 3. Key decisions

| Decision | Choice | Rationale |
|---|---|---|
| Business model | **Hybrid** — BYOK + subscription in v1; managed-resale later | Avoids provider-ToS resale risk and billing complexity at launch; metering built day-one so resale bolts on cleanly |
| v1 wedge | **Search + Scrape** combo | Highest-frequency agentic loop; worst schema fragmentation; natural entry for AI/RAG devs |
| Routing | **Policy-based** (pluggable strategy interface); LLM router later | Deterministic, explainable, no LLM in the hot path; future `LLMStrategy` drops in behind same interface |
| Primary surface | **API + CLI/SDK first**; web app = control panel | Fastest path to "install one tool, get all providers" |
| Data path | **Local hot path + cloud control plane** | Fast, private, near-zero infra cost; results never leave the machine; control plane never on critical path |
| Stack | **Python core/CLI/API + Next.js dashboard** | At-home for the LiteLLM/AI-dev audience; `pipx`/PyPI distribution |
| Engine form factor | **Library + CLI + `serve` (HTTP + MCP)** over one core | Library for scripts, proxy/MCP for agents — same engine, zero logic duplication |
| Key custody | **Server-side envelope encryption** (KMS); deep hardening later | Enables "test key" validation now and managed-resale later; webapp is source of truth for config |
| Moat | **Routing intelligence (primary) + second-brain lock-in (later)** | Only data-driven, compounding, un-copyable advantages; wrapper convenience is table stakes |
| ICP | **Builders/developers, infra-first** | Matches MCP/SDK/BYOK; bottoms-up DLG; routing model compounds fastest under machine traffic |
| Telemetry | **Signals, not content** (intelligence vs privacy-max tiers) | Trains routing without harvesting raw queries/results; keeps privacy claim literally true |
| Quality signal | **Offline eval harness + public benchmark**, amplified by implicit signals | Objective, no user data, solves cold-start, doubles as marketing/distribution |
| Distribution | **Open-core** (open engine/adapters/CLI/MCP; closed brain) | Developer trust + distribution + community-contributed adapters; fork gets only dumb router |
| Enforcement | **Signed allowance leases (bulk, not per-call)** + server-side value | Real-enough limits without putting cloud on hot path; no DRM in open client |

---

## 4. Architecture

Two cleanly separated planes.

```
┌─────────────────────── User's machine (DATA PLANE) ───────────────────────┐
│  CLI ─┐                                                                     │
│  SDK ─┤                                                                     │
│  HTTP ┤──► trawl engine ──► [policy router] ──► provider adapter ──► 🌐  │
│  MCP ─┘         │                                   (Firecrawl/Exa/...)    │
│                 └── usage event ──────────┐                                 │
└────────────────────────────────────────── │ ──────────────────────────────┘
                                             ▼
                       ┌──────── Your cloud (CONTROL PLANE) ────────┐
                       │  auth · keys · policy sync · metering ·     │
                       │  billing · Next.js dashboard                │
                       │  (future: managed-resale proxy)             │
                       └─────────────────────────────────────────────┘
```

### Data plane (local — the `trawl` engine)
A pure Python core library. Every call: load synced config/keys → apply routing policy →
call provider adapter(s) → normalize → emit a usage event. **Results stay local.**

### Control plane (cloud — Python/FastAPI + Postgres)
Not on the hot path. Handles account/auth, trawl-token issuance, config/key custody
(envelope-encrypted), policy storage + sync, usage ingestion + metering, billing, and the
dashboard. This is also where managed-resale plugs in later — the only future case where a
call routes *through* the cloud.

### The resale seam
Every call emits a structured usage event (provider, capability, latency, success, est.
cost). In BYOK it powers dashboards/metering; in future managed mode the same event is the
billing record. The metering pipe is built correctly on day one.

---

## 5. Components

### Local engine (Python core — data plane)
1. **Provider adapters** — one module per provider implementing a tiny interface:
   `search(query, opts) -> NormalizedResults` and/or `scrape(url, opts) -> NormalizedDocument`.
   The only place provider-specific quirks live. Each adapter also declares **category &
   capability metadata** (dormant in v1; consumed later by categorized smart-search).
   Adding a provider = adding one adapter.
2. **Normalization layer** — canonical `SearchResult` and `Document` schemas all adapters
   map into, so callers get one shape regardless of provider.
3. **Router (strategy interface)** — takes request + synced policy + quota state, returns an
   ordered provider plan. v1 ships `PriorityStrategy` and `QuotaAwareStrategy`
   (cost/speed strategies optional). `LLMStrategy` slots in later behind the same interface.
   **No LLM in the v1 hot path.**
4. **Quota tracker** — local counter (offline-safe, zero added hot-path latency) + synced
   cross-device aggregate from the control plane. Feeds the router so over-quota providers
   are skipped/demoted for the current window and return when it resets. Eventually
   consistent across devices (accepted trade-off — see §8).
5. **Executor** — runs the router's plan: call provider → on failure/timeout fall back to
   next → normalize → return. Emits a usage event regardless of outcome.
6. **Config & key store (local)** — holds synced config/keys; keys at rest in the OS keychain
   where available (plaintext-file fallback with a clear warning). Refreshed by sync.
7. **Usage reporter** — buffers usage events and ships them to the control plane; tolerant of
   offline (queue + retry); never blocks a call.

### Surfaces (thin shells over the engine)
8. **CLI** (`trawl`) — `login`, `sync`, `search`, `scrape`, `status`, `serve`.
9. **Python SDK** — `Client` wrapping the same engine in-process.
10. **`trawl serve`** — boots two listeners over the one engine:
    - **HTTP API** (OpenAI-style local REST endpoint).
    - **MCP server** exposing `web_search` and `scrape_url` tools over **stdio** (desktop
      agents) and **streamable-HTTP** (networked agents). Each tool routes through the policy
      engine. This is the primary agent integration surface — add one MCP server, get all
      providers behind smart routing.

### Control plane (cloud — Python/FastAPI + Postgres)
11. **Auth & accounts** — issues the trawl token; OAuth/email login for the dashboard.
12. **Config/key service** — stores provider keys (envelope-encrypted via KMS), enabled state,
    order, quota caps, routing policy; serves the **sync** endpoint; runs **"test key"** probes.
13. **Metering service** — ingests usage events; aggregates per user/provider/capability for
    dashboards and (later) billing; serves the quota aggregate back to engines.
14. **Billing** — Stripe subscription management.

### Dashboard (Next.js)
15. **Setup wizard** (deep-link + paste + instant "Test key" validate), **provider toggles +
    drag-to-order + per-provider quota caps**, usage analytics, billing, token management.

**Load-bearing principle:** the engine is a pure library; every surface (CLI, SDK, HTTP, MCP)
is a thin shell over it, and every provider is an isolated adapter behind one interface. This
keeps it testable and lets us add providers and surfaces without ripple.

---

## 6. Data flow

### A) First-run / onboarding
```
install (pipx install trawl) → `trawl login`
  → opens browser → authenticate → dashboard setup wizard
  → user pastes/tests provider keys, sets toggles + order + quota caps
  → `trawl login` pulls encrypted config+keys → writes local store → ready
```
The one master key the user manages is the **trawl token** itself; provider keys are
set-and-forget in the dashboard.

### B) A search+scrape call (hot path)
```
caller (CLI / SDK / HTTP / MCP tool)
  → engine loads local config + policy + quota state
  → Router returns ordered provider plan, skipping over-quota providers
       (e.g. [Exa, Tavily, Firecrawl])
  → Executor tries provider #1
       success → normalize → return to caller
       fail/timeout/over-quota → try next → …
  → emit usage event (provider, capability, latency, success, est. cost)
  → (search+scrape combo) optionally pipe top-N result URLs into scrape()
```
Results return locally; only the usage event goes to the cloud (buffered, async — never
blocks the response).

---

## 7. Error handling & resilience

- **Provider failure / timeout** → automatic fallback to next provider; bounded per-provider
  timeout so one slow provider can't hang the call.
- **All providers fail** → structured error listing what was tried and per-provider reason
  (not a generic 500), so agents/CLIs can act on it.
- **Bad/expired key** → fail that provider fast, skip in fallback, surface "re-validate this
  key in the dashboard"; no silent retries.
- **No providers enabled / config not synced** → actionable error pointing to
  `trawl login` / the wizard.
- **Rate-limited (429)** → respect `Retry-After`; optionally demote that provider for a
  cooldown window.
- **Over-quota** → skip/demote per the quota tracker; roll to next provider in order.
- **Offline / control-plane unreachable** → calls still execute locally with last-synced
  config; usage events queue and flush later. Control plane is **never** on the critical path.
- **Partial scrape failure in a combo** → return the results that succeeded, mark failures,
  never fail the whole batch for one bad URL.

Throughline: **degrade gracefully, always tell the caller exactly what happened, never let
the cloud block a local call.**

---

## 8. Testing strategy

- **Adapter contract tests** — one shared suite every adapter must pass (recorded provider
  response → valid normalized output). VCR-style fixtures: fast, offline, deterministic. The
  safety net that makes "add a provider" low-risk.
- **Router/quota unit tests** — pure functions: given policy + quota state, assert the exact
  ordered plan (over-quota skipped, fallback order, window reset). No network.
- **Executor tests** — simulate failures/timeouts/429s; assert correct fallback + structured
  errors + that a usage event is always emitted.
- **Surface smoke tests** — CLI, SDK, HTTP, and **MCP tool call** all hit the same engine and
  return normalized output (one fake adapter behind all four).
- **Control-plane tests** — config/key encryption round-trip, sync endpoint correctness,
  usage ingestion aggregation.
- **One end-to-end happy path** — `login → sync → search` against a sandbox/fake provider.

Philosophy: the engine is a pure library, so the bulk of value is covered by fast offline
unit/contract tests; network is mocked everywhere except the single e2e.

**Note on quota consistency:** across multiple machines the count is eventually consistent,
so in rare cases a user may spill a handful of calls past a free cap. Accepted trade-off for
free-tier optimization — it keeps the cloud off the critical path.

---

## 9. v1 / MVP scope cut

### In
- Python core engine: adapters, normalization, `PriorityStrategy` + `QuotaAwareStrategy` +
  **`QualityStrategy`** (benchmark-informed routing defaults, no LLM in hot path), executor
  w/ fallback, local config/key store, quota tracker, usage reporter.
- **Launch providers: Firecrawl, Exa, Tavily, + one SERP (Serper)** — covers semantic,
  citation, full-content, and raw SERP. More adapters follow once the contract is proven.
- Capabilities: **search + scrape combo** only.
- Surfaces: **CLI + Python SDK + `trawl serve` (HTTP + MCP)**.
- **Hero deliverable — offline eval harness + public benchmark:** golden query sets per
  category, an offline LLM-judge scoring pipeline, published benchmark results, and the
  benchmark-derived routing defaults that power `QualityStrategy`. Ships at launch — it is the
  proof behind "routes to the best provider" and the cold-start for routing intelligence.
- Control plane: auth, config/key service (envelope-encrypted) + "test key", sync, usage
  ingestion, **signed allowance leases**, derived-signal ingestion, Stripe subscription.
- Dashboard: setup wizard, provider toggles + drag-order + quota caps, basic usage view,
  billing.

### Out (designed-for, built-later)
Crawl; scheduled deep research; `LLMStrategy` / categorized smart-search; provider categories
as routing input; second-brain result storage + reports; OAuth-connect; managed-resale tier;
team/multi-seat; non-Python SDKs.

---

## 10. Pricing (v1)

BYOK means no per-call markup in v1; revenue comes from the **subscription**, metered on
**trawl's own calls** (independent of provider quotas). See §1A for the full rationale.
- **Free tier** — capped trawl-calls/month (enforced even when provider limits aren't
  reached), **MCP included**, basic local routing, free-tier-drainer (top-of-funnel).
- **Pro (flat monthly)** — expanded trawl-call limits + the genuinely valuable, server-side
  capabilities: **benchmark-backed smart routing**, reliability/fallback SLAs, higher local
  rate limits, production `serve` (HTTP + MCP), and usage analytics.
- **Enforcement:** signed allowance leases (bulk, not per-call); paid value lives server-side.

Per-call margin arrives with the **managed-resale tier (Phase 3)**, positioned as the
convenience/overflow valve (not price arbitrage). Exact numbers are TBD and the architecture
does not depend on them.

---

## 11. Roadmap (phases)

| Phase | Onboarding | Key model | New capability |
|---|---|---|---|
| **v1 / MVP** | Guided wizard: deep-link + paste + validate + toggles + order + quota caps; `trawl login` syncs down | BYOK, envelope-encrypted in cloud, user manages 1 trawl token | Search + scrape, policy+quota routing, CLI/SDK/HTTP/MCP |
| **Phase 2** | OAuth "Connect" for providers that support it | Still user's accounts, fewer manual pastes | More providers; crawl; `LLMStrategy` + provider categories (smart-search) |
| **Phase 3** | "Use trawl-managed providers" switch — zero provider setup | **Managed resale** — one master key, truly | Scheduled deep research; second-brain storage + markdown reports + knowledge building |

---

## 12. Open questions / TBD
- Exact pricing tiers and free-tier limits (does not affect architecture).
- Local result-store technology choice (deferred to the second-brain phase; v1 only stores
  usage events, not results).
- Which providers, if any, support OAuth "connect" for Phase 2.
