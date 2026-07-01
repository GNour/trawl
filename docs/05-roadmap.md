---
title: "05 · Roadmap"
tags:
  - type/project
  - status/in-progress
  - topic/business
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# 05 · Roadmap

Three phases. Each is gated on the previous proving out — we don't build resale before
intelligence, and we don't build the second brain before we have users to lock in.

| Phase | Onboarding | Key model | New capability |
|-------|-----------|-----------|----------------|
| **v1 / MVP** | Guided wizard: deep-link + paste + validate + toggles + order + quota caps; `trawl login` syncs down | BYOK, envelope-encrypted in cloud; user manages 1 trawl token | Search + scrape; policy + quota + quality routing; CLI/SDK/HTTP/MCP; **offline eval harness + public benchmark** |
| **Phase 2** | OAuth "Connect" for providers that support it | Still the user's accounts, fewer manual pastes | More providers (incl. community adapters); **crawl**; `LLMStrategy` + provider categories (categorized smart-search) |
| **Phase 3** | "Use trawl-managed providers" switch — zero provider setup | **Managed resale** — one master key, truly | Scheduled **deep research**; **second brain** (stored results → markdown reports → knowledge building) |

## The "one master key" north star

True auto-provisioning of provider keys on the user's behalf is mostly **not possible today**
(providers don't expose third-party account/key creation). The realistic path to "one master
key" is the **managed-resale tier** (Phase 3), built on provider reseller / revenue-share
partnerships — which is also where per-call margin and a real economic moat live. It is a
business-development effort as much as an engineering one.

## Guardrails carried from day one

So later phases are additive, not rewrites:

- Adapters declare **category & capability metadata** now (dormant) → powers Phase 2 categorized
  routing.
- The **usage-event / signal pipe** is the metadata spine → powers the routing model now and
  billing/leases for resale later.
- The **second brain stays local-first** with optional E2E-encrypted sync → preserves the
  privacy claim when Phase 3 storage lands.
- The router is a **pluggable strategy interface** → `LLMStrategy` drops in without touching
  callers.

---
[[04-v1-scope|← v1 Scope]] · [[docs/README|Index]] · [[06-testing|Next: Testing →]]
