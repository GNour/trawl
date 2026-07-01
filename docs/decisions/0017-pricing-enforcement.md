---
title: "ADR-0017 · Free/Pro tiers; trawl-call metering; signed-lease enforcement"
tags:
  - type/decision
  - status/evergreen
  - topic/business
  - topic/system-design
  - ai/opinion
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0017 · Free/Pro tiers; trawl-call metering; signed-lease enforcement

**Status:** Accepted · **Date:** 2026-06-30

## Context
We want a Free and Pro tier at launch, with MCP on Free and a hard call-cap on Free — but our
architecture says the cloud is **never on the hot path** ([[decisions/0005-data-path|ADR-0005]]) and
the client is open/patchable ([[decisions/0016-open-core|ADR-0016]]).

## Decision
Meter **trawl's own calls**, independent of provider quotas (Free = capped; Pro = expanded).
Enforce with **signed allowance leases (bulk, not per-call)**: on sync the control plane issues
a signed, short-lived allowance (e.g., "N calls, valid 24h"); the engine decrements locally and
re-leases in bulk when exhausted/expired. **No DRM in the open client** — the genuinely
valuable capabilities live **server-side**, so a cracked free client is stuck with dumb routing.

## Alternatives
- **Per-call cloud check** — perfect enforcement, but puts the cloud on the hot path (kills
  latency/offline/infra story). Non-starter.
- **Pure local soft-limit** — keeps the architecture, but trivially bypassed.

## Consequences
- Real-enough enforcement without breaking a single architectural principle.
- Hot path stays 100% local; offline works within the lease window.
- Exact lease sizes / prices are [[07-open-questions|open]].
