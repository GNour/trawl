---
title: "ADR-0001 · Hybrid business model — BYOK + subscription now, managed-resale later"
tags:
  - type/decision
  - status/evergreen
  - topic/business
  - ai/opinion
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0001 · Hybrid business model — BYOK + subscription now, managed-resale later

**Status:** Accepted · **Date:** 2026-06-30

## Context
Reselling providers' APIs at a markup ("take a % per search") is the original idea, but it
carries provider-ToS resale risk, fraud/abuse exposure, and makes us a payments + metering
company on day one. Pure BYOK avoids all that but forgoes per-call margin.

## Decision
Launch **BYOK + a flat subscription**. Build the metering spine (usage events) correctly from
day one so a **managed-resale tier** can bolt on later for providers whose terms allow it.

## Alternatives
- **Reseller / markup per call from day one** — captures margin but maximal legal + billing risk.
- **Pure BYOK forever** — simplest, but leaves the highest-margin tier permanently on the table.

## Consequences
- v1 has zero resale/ToS risk and never touches provider billing.
- Metering must be first-class immediately (it's the resale seam).
- Per-call margin is deferred to Phase 3. See [[05-roadmap|Roadmap]],
  [[01-strategy|Strategy]].
