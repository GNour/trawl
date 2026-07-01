---
title: "03 · Architecture"
tags:
  - type/doc
  - status/in-progress
  - topic/system-design
  - topic/backend
  - topic/ai
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# 03 · Architecture

## Two planes

trawl cleanly separates a **local data plane** (where calls execute) from a **cloud control
plane** (config, metering, billing). The control plane is **never** on the hot path. See
[[decisions/0005-data-path|ADR-0005]].

```
┌─────────────────────── User's machine (DATA PLANE) ───────────────────────┐
│  CLI ─┐                                                                     │
│  SDK ─┤                                                                     │
│  HTTP ┤──► trawl engine ──► [policy router] ──► provider adapter ──► 🌐    │
│  MCP ─┘         │                                  (Firecrawl/Exa/...)     │
│                 └── usage event / derived signal ──┐                        │
└──────────────────────────────────────────────────  │ ─────────────────────┘
                                                      ▼
                       ┌──────── Cloud (CONTROL PLANE) ──────────┐
                       │  auth · keys · policy sync · metering ·  │
                       │  leases · benchmark · billing · dashboard│
                       │  (future: managed-resale proxy)          │
                       └──────────────────────────────────────────┘
```

- **Data plane (local — the `trawl` engine):** a pure Python library. Every call loads synced
  config/keys → applies routing policy → calls provider adapter(s) → normalizes → emits a
  usage event. **Raw queries and results stay local.**
- **Control plane (cloud — Python/FastAPI + Postgres):** account/auth, trawl-token issuance,
  config/key custody (envelope-encrypted — see [[decisions/0008-key-custody|ADR-0008]]),
  policy storage + sync, usage/signal ingestion + metering, signed allowance leases, the
  benchmark pipeline, billing, and the dashboard. The only future case where a call routes
  *through* the cloud is managed-resale.
- **The resale seam:** every call emits a structured usage event (provider, capability,
  latency, success, est. cost). In BYOK it powers dashboards/metering; in managed mode the
  same event is the billing record. Built correctly on day one.

## Components

### Local engine (Python core — data plane)
1. **Provider adapters** — one module per provider implementing a tiny interface:
   `search(query, opts) -> NormalizedResults` and/or `scrape(url, opts) -> NormalizedDocument`.
   The only place provider quirks live. Each declares **category & capability metadata**
   (dormant in v1; consumed later by categorized smart-search). Adding a provider = one adapter.
2. **Normalization layer** — canonical `SearchResult` / `Document` schemas all adapters map into.
3. **Router (strategy interface)** — request + policy + quota state → ordered provider plan.
   v1 ships `PriorityStrategy`, `QuotaAwareStrategy`, and `QualityStrategy` (benchmark-informed
   defaults). `LLMStrategy` slots in later behind the same interface. **No LLM in the hot path.**
   See [[decisions/0003-routing|ADR-0003]], [[decisions/0010-quota-routing|ADR-0010]].
4. **Quota tracker** — local counter (offline-safe) + synced cross-device aggregate. Skips /
   demotes over-quota providers for the current window; they return on reset.
5. **Executor** — runs the plan: call → on failure/timeout fall back → normalize → return.
   Always emits a usage event.
6. **Config & key store (local)** — synced config/keys; keys in the OS keychain where available.
7. **Usage reporter** — buffers usage events + derived signals; offline-tolerant; never blocks.

### Surfaces (thin shells over the engine)
See [[decisions/0004-surface|ADR-0004]], [[decisions/0007-engine-form-factor|ADR-0007]].

8. **CLI** (`trawl`) — `login`, `sync`, `search`, `scrape`, `status`, `serve`.
9. **Python SDK** — `Client` wrapping the same engine in-process.
10. **`trawl serve`** — two listeners over one engine:
    - **HTTP API** (OpenAI-style local REST endpoint).
    - **MCP server** — `web_search` / `scrape_url` tools over **stdio** and **streamable-HTTP**.
      The primary agent integration surface: add one MCP server, get all providers behind smart
      routing.

### Control plane (cloud — Python/FastAPI + Postgres)
11. **Auth & accounts** — trawl token; OAuth/email dashboard login.
12. **Config/key service** — envelope-encrypted keys, enabled state, order, quota caps, policy;
    the **sync** endpoint; **"test key"** probes.
13. **Metering & signals** — ingests usage events + derived signals; aggregates for dashboards,
    leases, and the routing-intelligence model.
14. **Benchmark pipeline** — runs offline evals, publishes the public benchmark, derives routing
    defaults. See [[decisions/0013-quality-signal|ADR-0013]].
15. **Billing** — Stripe subscriptions; **signed allowance leases**.

### Dashboard (Next.js)
16. **Setup wizard** (deep-link + paste + "Test key" validate), **provider toggles + drag-order
    + quota caps**, usage analytics, billing, token management. See
    [[decisions/0009-onboarding|ADR-0009]].

**Load-bearing principle:** the engine is a pure library; every surface is a thin shell over
it; every provider is an isolated adapter behind one interface. Add providers and surfaces
without ripple.

## Data flow

### A) First-run / onboarding
```
pipx install trawl → `trawl login`
  → browser auth → dashboard setup wizard
  → paste/test provider keys, set toggles + order + quota caps
  → `trawl login` pulls encrypted config+keys → writes local store → ready
```
The one master key the user manages is the **trawl token**; provider keys are set-and-forget
in the dashboard.

### B) A search+scrape call (hot path)
```
caller (CLI / SDK / HTTP / MCP tool)
  → engine loads local config + policy + quota state
  → Router returns ordered plan, skipping over-quota providers   e.g. [Exa, Tavily, Firecrawl]
  → Executor tries #1 → success → normalize → return
                      → fail/timeout/over-quota → try next → …
  → emit usage event + derived signal (async, never blocks)
  → (combo) optionally pipe top-N result URLs into scrape()
```
Results return locally; only the usage event / derived signal goes to the cloud.

## Error handling & resilience

- **Provider failure / timeout** → fallback to next; bounded per-provider timeout.
- **All providers fail** → structured error listing what was tried + per-provider reason.
- **Bad/expired key** → fail fast, skip in fallback, surface "re-validate in dashboard."
- **No providers / config not synced** → actionable error pointing to `trawl login`.
- **Rate-limited (429)** → respect `Retry-After`; optionally demote for a cooldown.
- **Over-quota** → skip/demote per the quota tracker; roll to next in order.
- **Offline / control-plane unreachable** → calls still execute with last-synced config;
  events queue and flush later. Control plane is **never** on the critical path.
- **Partial scrape failure in a combo** → return what succeeded, mark failures.

> **Throughline:** degrade gracefully, always tell the caller exactly what happened, never let
> the cloud block a local call.

---
[[02-brand|← Brand]] · [[docs/README|Index]] · [[04-v1-scope|Next: v1 Scope →]]
