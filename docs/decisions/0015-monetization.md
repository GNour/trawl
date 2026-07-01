---
title: "ADR-0015 · Sell intelligence + reliability; resale as overflow valve"
tags:
  - type/decision
  - status/evergreen
  - topic/business
  - ai/opinion
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0015 · Sell intelligence + reliability; resale as overflow valve

**Status:** Accepted · **Date:** 2026-06-30

## Context
Our hero v1 feature (quota-aware free-tier draining) helps users spend *less* — which attracts
the least monetizable users and, in Phase 3, would cannibalize resale margin by routing away
from our paid credits.

## Decision
Don't monetize the calls; **monetize intelligence + reliability.** The free-tier optimizer is
top-of-funnel. **Pro** sells the smart routing, reliability/fallback SLAs, higher rate limits,
production `serve`/MCP, and analytics. Reposition **resale (Phase 3) as the convenience /
overflow valve** — "drain your free tiers first; the instant they run out, trawl catches you
with managed credits, zero new signups" — selling convenience, **not** price arbitrage.

## Alternatives
- **Compete on price/cheapest calls** — there's always a free tier or a cheaper proxy; a race
  to the bottom.

## Consequences
- Turns the cannibalization contradiction into a coherent funnel.
- Core mental model: *we are the smartest and most reliable, not the cheapest.* See
  [[04-v1-scope#Pricing|Pricing]], [[decisions/0017-pricing-enforcement|ADR-0017]].
