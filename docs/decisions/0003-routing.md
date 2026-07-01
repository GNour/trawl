---
title: "ADR-0003 · Policy-based routing via a pluggable strategy interface"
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

# ADR-0003 · Policy-based routing via a pluggable strategy interface

**Status:** Accepted · **Date:** 2026-06-30

## Context
The routing "brain" is the difference between a real product and a thin proxy. A pure
pass-through is commoditized; an always-on LLM router adds latency, cost, and unpredictability
to the hot path.

## Decision
Ship **policy-based routing** behind a **pluggable strategy interface**. v1 strategies:
`PriorityStrategy`, `QuotaAwareStrategy`, and `QualityStrategy` (benchmark-informed defaults).
An `LLMStrategy` (per-query smart routing) drops in later behind the same interface. **No LLM
in the v1 hot path.**

## Alternatives
- **Thin pass-through** — fastest, weakest moat.
- **LLM router as the v1 default** — most "magic", but latency/cost/unpredictability up front.

## Consequences
- Deterministic, explainable routing now; future intelligence without refactoring callers.
- The strategy interface is a load-bearing seam. See [[03-architecture|Architecture]],
  [[decisions/0010-quota-routing|ADR-0010]], [[decisions/0013-quality-signal|ADR-0013]].
