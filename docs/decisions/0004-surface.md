---
title: "ADR-0004 · Primary surface is API + CLI/SDK/MCP; web app is a control panel"
tags:
  - type/decision
  - status/evergreen
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0004 · Primary surface is API + CLI/SDK/MCP; web app is a control panel

**Status:** Accepted · **Date:** 2026-06-30

## Context
trawl has multiple possible surfaces (CLI, SDK, HTTP, MCP, web app). A v1 needs a clear center
of gravity, matched to the [[decisions/0014-icp|ICP]].

## Decision
The product **is** the unified **API + CLI/SDK + MCP**. The **web app is a thin control panel**
(manage keys, set policy, view usage/billing).

## Alternatives
- **Web-app-first** (operator/interactive) — heavier frontend, better for non-technical users.
- **Equal CLI + web from day one** — broadest, but split focus and slowest v1.

## Consequences
- Fastest path to "install one tool, get all providers."
- Routing intelligence compounds fastest under machine/API traffic.
- See [[decisions/0007-engine-form-factor|ADR-0007]] for how the surfaces share one engine.
