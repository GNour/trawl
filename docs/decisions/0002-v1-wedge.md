---
title: "ADR-0002 · v1 wedge is search + scrape"
tags:
  - type/decision
  - status/evergreen
  - topic/system-design
  - topic/business
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0002 · v1 wedge is search + scrape

**Status:** Accepted · **Date:** 2026-06-30

## Context
trawl could lead with search, scrape, crawl, or scheduled deep research. Normalizing all four
at launch is how the project stalls. We need one painful-enough capability to drive adoption.

## Decision
Make **search + scrape (combo)** the v1 wedge: unified web search across providers with a
one-call "search then fetch full clean content."

## Alternatives
- **Scrape only** — easiest, but low differentiation (closer to a thin proxy).
- **Crawl** — stickier but heavy (long-running jobs, concurrency, dedup).
- **Scheduled deep research** — flashiest, but the heaviest to build; risky as v1.

## Consequences
- Targets the highest-frequency agentic loop and the worst schema fragmentation.
- Natural entry point for AI/RAG developers (the [[decisions/0014-icp|ICP]]).
- Crawl and deep research are explicitly deferred. See [[04-v1-scope|v1 Scope]].
