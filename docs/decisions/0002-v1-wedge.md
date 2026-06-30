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
- Natural entry point for AI/RAG developers (the [ICP](0014-icp.md)).
- Crawl and deep research are explicitly deferred. See [v1 Scope](../04-v1-scope.md).
