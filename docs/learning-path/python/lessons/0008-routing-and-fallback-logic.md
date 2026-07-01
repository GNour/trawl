---
title: "Lesson 0008 - Routing And Fallback Logic"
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

# Lesson 0008 - Routing And Fallback Logic

## What Is The Concept?

Two small, separate pieces of plain-Python logic (no new library needed):

- `PriorityRouter.plan(...)` decides **which providers to try, in what order**, given a preferred
  order, which providers are enabled, and which ones actually support the requested capability.
- `Executor.search(...)` / `.scrape(...)` **walks that plan and tries each provider in turn**,
  catching `ProviderError` and moving to the next one, only giving up (raising
  `AllProvidersFailed`) once every provider in the plan has failed.

## Why Do We Need It In `trawl`?

This is the actual "smart routing" trawl is built around: if the user's preferred provider is
down, rate-limited, or missing a key, a call still succeeds by falling back — and the caller finds
out *which* providers were tried via `metadata.attempts` / `metadata.fallbacks_attempted`, rather
than a fallback happening silently.

## What Syntax Did We Use?

```python
def plan(self, capability, enabled, capabilities, forced=None):
    eligible = [name for name in enabled if capability in capabilities.get(name, set())]
    if forced:
        return [forced] if forced in eligible else []
    ordered = [name for name in self.order if name in eligible]
    remaining = [name for name in eligible if name not in ordered]
    return ordered + remaining
```

```python
def search(self, plan, query, max_results=5):
    attempts = []
    for provider_name in plan:
        attempts.append(provider_name)
        try:
            response = self.adapters[provider_name].search(query, max_results=max_results)
            response.metadata.attempts = attempts
            response.metadata.fallbacks_attempted = attempts[:-1]
            return response
        except ProviderError:
            continue
    raise AllProvidersFailed("search", attempts)
```

- `capabilities.get(name, set())` — `dict.get(key, default)` returns the default instead of
  raising `KeyError` if `name` isn't in the dict. Safer than `capabilities[name]` when a provider
  might not have an entry at all.
- Two list comprehensions build the plan: `eligible` filters by capability support, then `ordered`
  re-sorts by preference while `remaining` catches anything eligible but not explicitly ordered
  (so newly-added providers aren't silently dropped just for missing an explicit position).
- `except ProviderError: continue` — catch *only* the specific expected failure type and move to
  the next loop iteration. Anything else (a real bug, `TypeError`, etc.) is **not** caught here and
  propagates normally — same discipline as [Lesson 0005](0005-exceptions-and-custom-errors.md).
- `response.metadata.attempts = attempts` mutates the pydantic model *after* construction. pydantic
  models are mutable by default (unless you opt into `model_config = ConfigDict(frozen=True)`),
  so this is legal — the executor fills in routing detail the adapter itself couldn't know.

## What Mistake Should We Avoid?

- Catching bare `except Exception` in the fallback loop "to be extra safe." That would silently
  swallow real bugs (a typo inside an adapter, a missing import) as if they were just "provider
  unavailable," making debugging much harder. Only the specific, expected `ProviderError` is caught.
- Forgetting the `remaining` half of `plan()` and assuming every enabled provider is always listed
  in `self.order`. Without it, a provider added to config but not yet added to the preferred
  routing order would be silently excluded from every plan, not just deprioritized.

## Note: Test Doubles Don't Need To Subclass `BaseAdapter`

`tests/test_executor.py` defines `FailingAdapter` and `GoodAdapter` as plain classes — neither
inherits from `BaseAdapter` (the `ABC` from [Lesson 0007](0007-classes-and-provider-interfaces.md)).
That's fine: `Executor` never checks `isinstance(adapter, BaseAdapter)`, it just calls
`.search(...)` on whatever object is in the `adapters` dict. Python uses **duck typing** — "if it
has a `.search()` method that behaves right, it works here" — at the call site. The `ABC` contract
only matters for adapters that actually want to be instantiated as real `BaseAdapter` subclasses
(the Firecrawl/Exa adapters coming next); a lightweight test double doesn't need that ceremony.

## How Can I Practice It?

- Trace through `plan()` by hand for `order=["exa","firecrawl"]`,
  `enabled=["firecrawl","tavily"]`, `capabilities={"firecrawl": {"search"}, "tavily": {"search"}}` —
  predict the output before running it.
- Add a third adapter to `test_executor_falls_back_after_provider_error` that also fails, and
  confirm `fallbacks_attempted` lists both failed providers in order.

---
[[learning-path/python/lessons/README|Lessons]]
