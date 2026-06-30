---
status: status/in-progress
type: type/project
topics: [topic/ai, topic/business]
ai: [ai/ready]
source: "internal — trawl design sessions (2026-06-30)"
created: 2026-06-30
updated: 2026-06-30
---

# 00 · Overview

## What trawl is

**trawl** is a unified layer over the best web-search / scrape / crawl / deep-research
providers (Firecrawl, Exa, Tavily, SERP APIs, …) — *"OpenRouter/LiteLLM, but for web data."*
A developer installs one tool, connects multiple providers, and gets a single API + CLI + SDK
+ **MCP server**, with smart routing that sends each query to the best provider for it.

## The one-paragraph pitch

> Serious agentic web work means juggling 3–5 provider accounts, SDKs, and bills, with no way
> to say "use the best one for this query." trawl is the open-source web-data layer that fixes
> that: one MCP server / SDK connects every provider, and trawl routes each query to the best
> one — proven by our open provider benchmark, with quota-aware fallback that drains your free
> tiers first. Your results never touch our servers.

## Positioning (UVP)

> **trawl — the open-source web-data layer for AI agents.**
> *Every source. Routed to the best one.*

The standout claim is an intersection **no incumbent occupies today**:

- **Intelligent** — best-provider routing, benchmark-backed
- **Open** — distribution, trust, community-contributed adapters
- **MCP-native** — rides the agent wave
- **Privacy-credible** — signals-not-content telemetry
- **Cost-smart** — free-tier draining as the acquisition hook

…all true *at launch*. LiteLLM/OpenRouter route LLMs; Firecrawl is a single first-party
provider; SERP APIs are dumb pipes. The intersection is the white space.

## The shape of v1

A deliberately narrow MVP: **BYOK** (bring-your-own-keys) + a flat subscription, a **search +
scrape** wedge, **policy-based routing**, and an **API/CLI/MCP-first** surface. The hero
deliverable is **benchmark-backed smart routing**. Everything else — crawl, scheduled deep
research, the "second brain", managed resale — is designed-for but built later.

See [Strategy](01-strategy.md) for the *why*, [Architecture](03-architecture.md) for the
*how*, and [v1 Scope](04-v1-scope.md) for exactly what ships first.

---
[Index](README.md) · [Next: Strategy →](01-strategy.md)
