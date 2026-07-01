---
title: "ADR-0010 · Ordered, quota-aware routing (drain free tiers)"
tags:
  - type/decision
  - status/evergreen
  - topic/system-design
  - topic/backend
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0010 · Ordered, quota-aware routing (drain free tiers)

**Status:** Accepted · **Date:** 2026-06-30

## Context
Many providers have free tiers. A cost-conscious developer wants to drain them in a preferred
order before paying anyone — a genuine acquisition hook.

## Decision
The routing policy has two user-controlled layers: **order** (drag-to-rank, via
`PriorityStrategy`) and **per-provider quota caps** (free-tier limit + reset cadence, via
`QuotaAwareStrategy`). A **quota tracker** (local counter + synced cross-device aggregate)
feeds the router so over-quota providers are skipped/demoted for the window and return on reset.

## Alternatives
- **Query each provider's usage API for real balance** — most accurate, but every provider
  differs and many don't expose it. Too heavy for v1.

## Consequences
- "Walk my ordered list, skip anyone over quota, try the rest with fallback."
- Counts are eventually consistent across devices (rare free-cap spillover, accepted).
- This is an acquisition hook, **not** the business — see [[decisions/0015-monetization|ADR-0015]].
