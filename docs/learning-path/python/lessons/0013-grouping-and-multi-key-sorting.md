---
title: "Lesson 0013 - Grouping And Multi-Key Sorting"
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

# Lesson 0013 - Grouping And Multi-Key Sorting

## What Is The Concept?

`recommend_routes` needs to group a flat list of `ProviderRun` records by capability, then by
provider, then rank providers within each capability by two criteria at once (most successes
first, then lowest average latency). No new library — just two common, reusable plain-Python
patterns: nested `dict.setdefault` for grouping, and a tuple sort key for multi-criteria ordering.

## Why Do We Need It In `trawl`?

The whole point of `trawl bench` is turning raw per-run data into an actionable answer: "put this
provider first for search." That requires aggregating potentially many runs per provider into one
score, and resolving ties (equal success count) with a second criterion, deterministically.

## What Syntax Did We Use?

```python
by_capability: dict[str, dict[str, list[ProviderRun]]] = {}
for run in result.runs:
    by_capability.setdefault(run.capability, {}).setdefault(run.provider, []).append(run)
```

- `dict.setdefault(key, default)` returns the existing value for `key` if present, otherwise
  inserts `default` and returns *that*. Chaining two of them builds a nested structure
  (`{capability: {provider: [runs...]}}`) in one line per run, without a `try/except KeyError` or
  a manual "does this key exist yet" check.

```python
scored.sort(key=lambda item: (-item[1], item[2], item[0]))
```

- Python tuples sort **lexicographically** — compare the first elements; only compare the second if
  the first is tied; and so on. `(-item[1], item[2], item[0])` means: sort by success count
  descending (`-item[1]`, since Python has no built-in "descending" sort — negating a number is the
  standard trick for numbers), then by latency ascending (`item[2]`, no negation needed), then by
  provider name ascending (`item[0]`) purely to make ties deterministic instead of arbitrary.

## What Mistake Should We Avoid?

- Sorting by only one criterion (`successes`) and leaving ties in whatever order the dict happened
  to produce them. Dict *insertion* order is preserved in modern Python, but relying on "whatever
  order they happened to be inserted" as your tie-breaker is fragile and non-obvious to a reader —
  the explicit `item[0]` (provider name) tie-breaker makes the result reproducible and easy to
  reason about.
- Using `reverse=True` on `.sort()` to get descending order when you have *multiple* sort keys with
  different directions (some ascending, some descending). `reverse=True` flips *all* keys at once —
  it can't express "successes descending, latency ascending" in one call. Negating just the
  descending numeric key inside the tuple is the standard workaround.

## How Can I Practice It?

- Trace `recommend_routes` by hand for three providers with success counts `2, 2, 1` and average
  latencies `50, 30, 10` — predict the exact output order before running it.
- Rewrite the `setdefault` chain as an equivalent nested `if key not in dict: dict[key] = {}` block,
  to see explicitly what `setdefault` is doing for you.

---
[[learning-path/python/lessons/README|Lessons]]
