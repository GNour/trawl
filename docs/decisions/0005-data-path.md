---
title: "ADR-0005 · Local hot path + cloud control plane"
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

# ADR-0005 · Local hot path + cloud control plane

**Status:** Accepted · **Date:** 2026-06-30

## Context
With BYOK, the search/scrape call can execute on the user's machine or through our cloud. This
decides infra cost, latency, the privacy story, and how cleanly resale bolts on later.

## Decision
**Local hot path + cloud control plane.** The CLI/SDK calls providers **directly** with the
user's keys (fast, private, near-zero infra cost). The cloud handles config/keys, policy sync,
metering, leases, and billing — and is **never on the critical path**. Managed-resale (later)
is the only mode that routes through the cloud.

## Alternatives
- **Hosted proxy for everything** — simplest single path, trivial resale, but egress + latency
  + privacy concerns + abuse risk from day one.
- **User chooses per environment** — flexible, but doubles v1 surface area.

## Consequences
- Best BYOK privacy story; raw results never touch our servers (see [[decisions/0012-telemetry|ADR-0012]]).
- Quota counts are eventually consistent across devices (accepted). See
  [[03-architecture|Architecture]], [[06-testing|Testing]].
