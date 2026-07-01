---
title: "ADR-0007 · Engine = library + CLI + `serve` (HTTP + MCP) over one core"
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

# ADR-0007 · Engine = library + CLI + `serve` (HTTP + MCP) over one core

**Status:** Accepted · **Date:** 2026-06-30

## Context
LiteLLM split the difference between a library (for scripts) and a proxy (for infra). We have
the same fork, plus a strong reason to expose **MCP** for agent integration.

## Decision
One **pure core engine library**. The CLI and SDK call it directly for one-shot use;
**`trawl serve`** wraps the *same* engine as an optional local **HTTP API + MCP server** for
agent workloads. Zero logic duplication.

## Alternatives
- **Library + CLI only** — simplest, but no drop-in endpoint for agents, no MCP.
- **Daemon/proxy only** — great for agents, overkill for one-shot CLI use.

## Consequences
- Easy `pipx install` first run **and** a drop-in MCP/HTTP endpoint — "add one MCP server, get
  all providers behind smart routing."
- Build order: core lib + CLI → SDK → `serve`. See [[03-architecture|Architecture]].
