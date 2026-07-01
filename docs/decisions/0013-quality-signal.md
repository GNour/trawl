---
title: "ADR-0013 · Quality signal = offline eval harness + public benchmark"
tags:
  - type/decision
  - status/evergreen
  - topic/ai
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0013 · Quality signal = offline eval harness + public benchmark

**Status:** Accepted · **Date:** 2026-06-30

## Context
The routing-intelligence moat only works if we can measure "was this result good?" — but our
caller is often a machine, so explicit feedback gets ~0% adoption. We also have a cold-start
problem: no users yet means nothing to learn from.

## Decision
Anchor the quality signal on a **trawl-run offline evaluation harness**: golden query sets per
category, run across all providers periodically, scored by an **LLM judge offline (never in the
hot path)** — needing **no user data**. Publish the results as a **public benchmark**. Amplify
with **implicit user signals** (re-query, scraped-a-result, agent-stopped). Explicit
`feedback()` is a bonus.

## Alternatives
- **Implicit signals only** — free but noisy; doesn't solve cold-start.
- **Explicit feedback API as the backbone** — high-signal but near-zero adoption from agents.

## Consequences
- Ships credible smart routing on **day one** (trained on our evals).
- The public benchmark doubles as a content/distribution flywheel and the proof behind the
  routing claim. A **first-class v1 deliverable**. See [[04-v1-scope|v1 Scope]].
