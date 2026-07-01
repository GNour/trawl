---
title: "Lesson 0014 - Recognizing Bugs Vs Design Trade-Offs"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/backend
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0014 - Recognizing Bugs Vs Design Trade-Offs

## What Is The Concept?

Not every surprising behavior found while verifying software is a bug to silently fix. Some are
**bugs** (the code doesn't do what it was supposed to do — like the two config-path issues in
[[learning-path/python/lessons/0006-config-loading|Lesson 0006]], where a test's own assumptions
were violated by real, unintended behavior). Others are **design trade-offs** (the code does
exactly what it was specified to do, and that specification has a real, known cost). Telling them
apart determines whether you fix the code yourself or flag the trade-off for a decision.

## Why Do We Need It In `trawl`?

MVP 1 Slice 4's final launch verification (running the exact checks in the plan's own Definition
of Done, on a genuinely clean install) surfaced this:

```text
trawl init                      # enables both firecrawl and exa by default
trawl bench workload.json ...   # crashes: ConfigError: firecrawl requires FIRECRAWL_API_KEY
```

Even though the workload was empty and never needed *any* provider, `Engine.from_config` still
raised, because `resolve_api_key` fails immediately for the *first* enabled provider missing a key
— by design, per the reference plan. This is exactly the specified behavior, working exactly as
written. It is not a bug the way the two `Path.cwd()`-timing issues were.

## What Did We Actually Do?

- **Did not** change `Engine.from_config` or `resolve_api_key` to silently skip providers with
  missing keys. That's a real product decision — "fail loudly if a configured provider is
  misconfigured" vs. "degrade gracefully and just skip it" — with real trade-offs either way
  (silent degradation can hide a real misconfiguration from a user who *did* mean to use that
  provider). That decision belongs to whoever owns the product, not to whoever happens to be
  running the verification checklist.
- **Did** update the README's Configure section to say so explicitly, so a new developer running
  through the quickstart understands *why* `trawl bench` might fail before they've set any keys,
  and how to work around it (set a placeholder key, or disable the provider in `trawl.toml`).

### The Decision Got Made

Flagging it was step one, not the end of it. Once asked directly, the answer was: skip providers
with missing keys instead of failing fast — but *visibly*, not silently. `Engine.from_config` now
catches `ConfigError` per provider and records it in `engine.skipped` instead of raising; the CLI's
shared `_engine()` helper prints a `warning: skipping provider '...'` line to stderr for each one,
and `trawl providers` reports real status (`active`/`skipped`/`disabled`/`unregistered`) instead of
just echoing declared config. This is the resolution to the "silent degradation can hide a real
misconfiguration" concern raised above: degrade gracefully, but never *quietly*.

## What Mistake Should We Avoid?

- Treating "this surprised me" as automatically meaning "this is broken, let me fix it." Two real
  bugs earlier in this project (Lesson 0006) *were* worth fixing directly, because they violated
  what the code was supposed to do (a test expecting isolation that wasn't actually isolated). This
  one is different: the code does what the plan asked for, and "asked for" is a value judgment, not
  a defect.
- Silently absorbing a design trade-off into a code change without flagging it. Even a *good* fix
  to "fail fast" behavior changes product behavior — that's not something to decide unilaterally
  mid-checklist, however tempting it is to "just fix it while you're in there."

## How Can I Practice It?

- For the next surprising behavior you hit anywhere in this project, ask explicitly: "does this
  violate what this code was supposed to do, or does it do exactly what was specified, with a cost
  I just noticed?" Answer before deciding whether to fix it or flag it.
- Decide, as a genuine design question (not a coding exercise): should `Engine.from_config` skip
  a provider whose key is missing (log a warning, continue with the rest) instead of raising
  immediately? Write down the trade-off in both directions before deciding.

---
[[learning-path/python/lessons/README|Lessons]]
