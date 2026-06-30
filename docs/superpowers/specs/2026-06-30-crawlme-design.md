# crawlme — Design Document

**Date:** 2026-06-30
**Status:** Approved for planning
**Authors:** Founding team

---

## 1. Summary

**crawlme** is a unified wrapper over the best web-search / scrape / crawl / deep-research
providers (Firecrawl, Exa, Tavily, SERP APIs, etc.) — "OpenRouter/LiteLLM, but for web
data." A developer installs one tool, connects multiple providers, and gets a single API +
CLI + SDK + MCP server with smart, policy-based routing across all of them.

The v1/MVP is deliberately narrow: **BYOK (bring-your-own-keys)** with a flat subscription,
a **search + scrape** wedge, **policy-based routing**, and an **API/CLI/MCP-first** surface.
Later phases add categorized smart-search, scheduled deep research, a "second brain"
knowledge layer, and a managed-resale tier (the "one master key" north star).

---

## 2. Goals & non-goals

### v1 goals
- One install (`pipx install crawlme`) gives an AI dev unified access to multiple web-data
  providers through CLI, Python SDK, a local HTTP endpoint, and an **MCP server**.
- **Policy-based routing** with user-controlled ordering and **quota-aware fallback**, so a
  user can drain free tiers across providers in their preferred order before paying anyone.
- **Delightful onboarding** through a web dashboard: a guided wizard to paste/validate keys,
  toggle providers, and set order + quota caps — then sync that config down to the machine.
- Strong privacy posture: **search/scrape calls execute locally on the user's machine; web
  results never touch crawlme's servers.**
- A clean metering spine (usage events) that powers dashboards now and billing later.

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

---

## 4. Architecture

Two cleanly separated planes.

```
┌─────────────────────── User's machine (DATA PLANE) ───────────────────────┐
│  CLI ─┐                                                                     │
│  SDK ─┤                                                                     │
│  HTTP ┤──► crawlme engine ──► [policy router] ──► provider adapter ──► 🌐  │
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

### Data plane (local — the `crawlme` engine)
A pure Python core library. Every call: load synced config/keys → apply routing policy →
call provider adapter(s) → normalize → emit a usage event. **Results stay local.**

### Control plane (cloud — Python/FastAPI + Postgres)
Not on the hot path. Handles account/auth, crawlme-token issuance, config/key custody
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
8. **CLI** (`crawlme`) — `login`, `sync`, `search`, `scrape`, `status`, `serve`.
9. **Python SDK** — `Client` wrapping the same engine in-process.
10. **`crawlme serve`** — boots two listeners over the one engine:
    - **HTTP API** (OpenAI-style local REST endpoint).
    - **MCP server** exposing `web_search` and `scrape_url` tools over **stdio** (desktop
      agents) and **streamable-HTTP** (networked agents). Each tool routes through the policy
      engine. This is the primary agent integration surface — add one MCP server, get all
      providers behind smart routing.

### Control plane (cloud — Python/FastAPI + Postgres)
11. **Auth & accounts** — issues the crawlme token; OAuth/email login for the dashboard.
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
install (pipx install crawlme) → `crawlme login`
  → opens browser → authenticate → dashboard setup wizard
  → user pastes/tests provider keys, sets toggles + order + quota caps
  → `crawlme login` pulls encrypted config+keys → writes local store → ready
```
The one master key the user manages is the **crawlme token** itself; provider keys are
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
  `crawlme login` / the wizard.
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
- Python core engine: adapters, normalization, `PriorityStrategy` + `QuotaAwareStrategy`,
  executor w/ fallback, local config/key store, quota tracker, usage reporter.
- **Launch providers: Firecrawl, Exa, Tavily, + one SERP (Serper)** — covers semantic,
  citation, full-content, and raw SERP. More adapters follow once the contract is proven.
- Capabilities: **search + scrape combo** only.
- Surfaces: **CLI + Python SDK + `crawlme serve` (HTTP + MCP)**.
- Control plane: auth, config/key service (envelope-encrypted) + "test key", sync, usage
  ingestion, Stripe subscription.
- Dashboard: setup wizard, provider toggles + drag-order + quota caps, basic usage view,
  billing.

### Out (designed-for, built-later)
Crawl; scheduled deep research; `LLMStrategy` / categorized smart-search; provider categories
as routing input; second-brain result storage + reports; OAuth-connect; managed-resale tier;
team/multi-seat; non-Python SDKs.

---

## 10. Pricing (v1)

BYOK means no per-call markup in v1; revenue comes from the **subscription**:
- **Free tier** — capped crawlme calls/month + limited providers, to drive adoption.
- **Pro (flat monthly)** — unlimited providers, quota-aware routing, `serve` (HTTP + MCP),
  usage analytics.

Per-call margin arrives with the **managed-resale tier (Phase 3)**. Exact numbers are TBD and
the architecture does not depend on them.

---

## 11. Roadmap (phases)

| Phase | Onboarding | Key model | New capability |
|---|---|---|---|
| **v1 / MVP** | Guided wizard: deep-link + paste + validate + toggles + order + quota caps; `crawlme login` syncs down | BYOK, envelope-encrypted in cloud, user manages 1 crawlme token | Search + scrape, policy+quota routing, CLI/SDK/HTTP/MCP |
| **Phase 2** | OAuth "Connect" for providers that support it | Still user's accounts, fewer manual pastes | More providers; crawl; `LLMStrategy` + provider categories (smart-search) |
| **Phase 3** | "Use crawlme-managed providers" switch — zero provider setup | **Managed resale** — one master key, truly | Scheduled deep research; second-brain storage + markdown reports + knowledge building |

---

## 12. Open questions / TBD
- Exact pricing tiers and free-tier limits (does not affect architecture).
- Local result-store technology choice (deferred to the second-brain phase; v1 only stores
  usage events, not results).
- Which providers, if any, support OAuth "connect" for Phase 2.
