---
title: "ADR-0008 · Server-side envelope encryption for provider keys"
tags:
  - type/decision
  - status/evergreen
  - topic/system-design
  - topic/cybersecurity
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# ADR-0008 · Server-side envelope encryption for provider keys

**Status:** Accepted · **Date:** 2026-06-30

## Context
Onboarding happens in the web app, which becomes the source of truth for provider config and
**holds users' provider API keys**. That makes the cloud a custodian of sensitive third-party
credentials — a real security obligation.

## Decision
Store provider keys with **server-side envelope encryption (KMS)**, decryptable server-side
only for explicit actions (sync-down, "test key", and future managed-resale). Deep hardening
(audit, scoped access reviews) is scheduled for a later phase.

## Alternatives
- **End-to-end (zero-knowledge)** — smallest breach blast radius, but no server-side "test key"
  validation and it **blocks** managed-resale (server can't use keys it can't read).
- **Hybrid (E2E by default, opt-in server-decryptable)** — best of both, but more complex for v1.

## Consequences
- Enables "test key" validation now and managed-resale later.
- The cloud carries credential-custody responsibility; encryption + access discipline is
  mandatory. The privacy crown jewel (results never leave the machine) is unaffected — only
  **keys** live in the cloud. See [[decisions/0005-data-path|ADR-0005]], [[decisions/0012-telemetry|ADR-0012]].
