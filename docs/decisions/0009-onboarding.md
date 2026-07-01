---
title: "ADR-0009 · Guided web wizard + sync-down onboarding"
tags:
  - type/decision
  - status/evergreen
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0009 · Guided web wizard + sync-down onboarding

**Status:** Accepted · **Date:** 2026-06-30

## Context
First-run setup could be a hand-edited local YAML or a polished web flow. We want delightful
onboarding and multi-device/team sync. True auto-provisioning of provider keys is **not
broadly possible** today (providers don't expose third-party key creation).

## Decision
A **guided web wizard**: per provider, a deep-link to its API-key page + instructions, a paste
field, an instant **"Test key"** probe, plus enable/disable toggles and drag-to-order + quota
caps. `trawl login` pulls the encrypted config + keys down to the machine. The single key the
user manages day-to-day is the **trawl token**.

## Alternatives
- **Local config file** — no cloud dependency, but poor UX and no sync.
- **Auto-provision provider keys ("one master key")** — not feasible across providers in v1;
  the realistic version is the Phase 3 managed-resale tier.

## Consequences
- Set-up-once, sync-everywhere; provider keys are set-and-forget.
- "One master key" reframed as the [[05-roadmap|managed-resale north star]], not v1.
