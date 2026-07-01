---
title: "ADR-0006 · Python core + Next.js dashboard"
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

# ADR-0006 · Python core + Next.js dashboard

**Status:** Accepted · **Date:** 2026-06-30

## Context
We ship a CLI, SDK, control-plane API, and web dashboard, for an AI-developer audience.

## Decision
**Python** for the core engine, CLI, SDK, and control-plane API (FastAPI); **Next.js/TypeScript**
for the web dashboard. Distribution via `pipx`/PyPI.

## Alternatives
- **TypeScript monorepo** — one language end to end, but further from the LiteLLM/AI-dev crowd.
- **Go core + TS dashboard** — single fast binary, but slower iteration, smaller hiring pool.

## Consequences
- At-home for the [[decisions/0014-icp|ICP]]; natural `pipx install trawl` + PyPI SDK.
- A thin non-Python SDK can be added later against the same local engine/HTTP endpoint.
