---
title: "ADR-0016 · Open-core distribution (open plumbing, closed brain)"
tags:
  - type/decision
  - status/evergreen
  - topic/business
  - ai/opinion
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0016 · Open-core distribution (open plumbing, closed brain)

**Status:** Accepted · **Date:** 2026-06-30

## Context
The Python client is inherently inspectable/patchable, and our ICP is developers who adopt
open-source infra readily. This is the LiteLLM/Supabase/PostHog fork.

## Decision
**Open-core.** Open-source (Apache/MIT) the **engine, provider adapters, CLI, MCP server**.
Keep **proprietary/cloud-only** the learned routing model, control plane, benchmark data
pipeline, second brain, team/governance, and analytics. The open/closed line is **crisp and
public** — open = plumbing, closed = brain — and we never yank open features back (no rug-pull).

## Alternatives
- **Closed/proprietary** — uphill on developer trust/distribution; we build every adapter
  ourselves.
- **Source-available (BSL/Elastic-style)** — hedges forks but spooks the developer crowd.

## Consequences
- Distribution + trust + **community-contributed adapters (5→40)** — a moat accelerator we
  don't pay for.
- A fork of the open part gets only a dumb local router; the brain is server-side. Reinforces
  [[decisions/0017-pricing-enforcement|ADR-0017]] (no DRM needed in the client).
