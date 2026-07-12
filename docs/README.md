---
title: "trawl — Documentation"
tags:
  - type/project
  - status/in-progress
  - topic/ai
  - topic/system-design
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-12
---

# trawl — Documentation

> **trawl** — the open-source web-data layer for AI agents.
> *Every source. Routed to the best one.*

This is the trawl knowledge base. Each page is focused and cross-linked; read top to bottom
for the full picture, or jump to a topic.

## Map of content

| #   | Page                  | What's inside  |                                                            |
| --- | --------------------- | -------------- | ---------------------------------------------------------- |
| 00  | [[00-overview]]       | Overview       | What trawl is, the UVP, the one-paragraph pitch            |
| 01  | [[01-strategy]]       | Strategy       | Moat, ICP, telemetry, monetization, open-core, enforcement |
| 02  | [[02-brand]]          | Brand          | Name, tagline, logo, palette, type, voice                  |
| 03  | [[03-architecture]]   | Architecture   | Two-plane model, components, data flow, error handling     |
| 04  | [[04-v1-scope]]       | v1 Scope       | MVP scope cut + pricing                                    |
| 05  | [[05-roadmap]]        | Roadmap        | Phases v1 → 2 → 3                                          |
| 06  | [[06-testing]]        | Testing        | Testing strategy                                           |
| 07  | [[07-open-questions]] | Open questions | TBDs and decisions still open                              |

## Decisions

The **[[decisions/README|Architecture Decision Records]]** capture the *why* behind every
significant choice — the reasoning, alternatives considered, and consequences.

## Plans

Implementation plans live in [[plans/README|`plans/`]] (generated as we break v1 into build slices).

The lean open-source cut shipped separately as **[[plans/mvp-1/README|MVP 1]]** (frozen, verified,
complete), extended by **[[plans/mvp-1.1/README|MVP 1.1]]** (self-hosted Crawl4AI provider + a new
`crawl` capability — see [[decisions/0020-crawl4ai-adapter|ADR-0020]]).

Slice 3 now has a development control-plane implementation: encrypted credential custody,
bearer-token auth, provider validation, routing policy, and authenticated sync. The local engine
still has no login/sync-down client; that remains Slice 4.

---

*Source of truth for product, strategy, architecture, and brand. Last updated 2026-07-12.*
