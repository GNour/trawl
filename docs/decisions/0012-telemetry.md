---
title: "ADR-0012 · Signals-not-content telemetry; privacy-max vs intelligence tiers"
tags:
  - type/decision
  - status/evergreen
  - topic/ai
  - topic/system-design
  - topic/cybersecurity
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0012 · Signals-not-content telemetry; privacy-max vs intelligence tiers

**Status:** Accepted · **Date:** 2026-06-30

## Context
The routing-intelligence moat ([[decisions/0011-moat|ADR-0011]]) needs cross-user data, which collides
with the privacy promise "results never touch our servers."

## Decision
Collect **signals, not content.** Never upload raw queries or results — only **derived
signals** (query embedding/category, chosen provider, latency, cost, quality proxy), enough to
train routing while keeping the privacy claim literally true. The second brain is
**local-first** with optional **E2E-encrypted** sync. Package as **two tiers**: privacy-max
(pure local, zero telemetry) and intelligence (share signals → smart routing + synced second
brain); default to intelligence.

## Alternatives
- **Collect queries + results centrally** — stronger dataset, but forfeits the privacy
  differentiator entirely.
- **Pure E2E / zero telemetry** — maximal privacy, but no routing intelligence.

## Consequences
- Marketing weapon: "smart routing that learns, without harvesting your data."
- The routing model trains on signals (weaker than full content); the quality-feedback loop
  recovers most of it. See [[decisions/0013-quality-signal|ADR-0013]].
