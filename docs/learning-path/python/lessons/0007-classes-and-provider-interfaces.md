---
title: "Lesson 0007 - Classes And Provider Interfaces"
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

# Lesson 0007 - Classes And Provider Interfaces

## What Is The Concept?

`abc.ABC` and `@abstractmethod` are Python's built-in way to define a **formal contract**: a base
class that describes what subclasses must implement, without providing a usable implementation
itself. `BaseAdapter` declares `search()` and `scrape()` as abstract — any subclass (Firecrawl, Exa,
future providers) *must* override both, or Python refuses to let you instantiate it.

## Why Do We Need It In `trawl`?

Every part of `trawl` that calls a provider (`Executor`, the benchmark runner, the CLI) only knows
about `BaseAdapter` — it never needs to know whether it's talking to Firecrawl or Exa. This is
possible because every adapter is guaranteed, by the interface, to expose the same two methods with
the same signatures. Add a tenth provider later and nothing outside `providers/` needs to change.

## What Syntax Did We Use?

```python
from abc import ABC, abstractmethod

SEARCH = "search"
SCRAPE = "scrape"


class BaseAdapter(ABC):
    name: str
    capabilities: set[str]

    def __init__(self, api_key: str):
        self.api_key = api_key

    def supports(self, capability: str) -> bool:
        return capability in self.capabilities

    @abstractmethod
    def search(self, query: str, max_results: int = 5) -> SearchResponse:
        raise NotImplementedError

    @abstractmethod
    def scrape(self, url: str) -> Document:
        raise NotImplementedError
```

- `name: str` and `capabilities: set[str]` with no `= value` are **class-level annotations**, not
  assignments — they document that every subclass must *set* these (as class attributes, e.g.
  `name = "firecrawl"`), but `BaseAdapter` itself doesn't provide a value. Compare this to
  `self.api_key = api_key` inside `__init__`, which sets a per-*instance* attribute — every adapter
  object gets its own `api_key`, but shares one `name` across all instances of that adapter class.
- `capabilities: set[str]` uses a **set**, not a list — `{"search", "scrape"}`. Sets don't allow
  duplicates and membership checks (`"search" in capabilities`) are the natural operation here;
  order never matters for "does this adapter support X."
- `@abstractmethod` only has teeth combined with `ABC` as the base class. Try
  `BaseAdapter("key")` directly (or a subclass missing `scrape`) and Python raises
  `TypeError: Can't instantiate abstract class ... with abstract method ...` — at object-creation
  time, not buried somewhere later when the missing method finally gets called.

## What Mistake Should We Avoid?

- Skipping the abstract base entirely and just writing "duck typing" adapters (any object with a
  `search`/`scrape` method works, nothing enforces it). That works until someone adds a fifth
  adapter, forgets `scrape`, and the bug doesn't surface until a scrape call is actually attempted
  against that provider in production. `ABC` turns that into an immediate, load-bearing error.
- Defining `capabilities` as a plain mutable class-level list intended to be *mutated* per instance
  — since it's a class attribute shared by every instance, appending to it on one adapter would leak
  into every adapter of that class. (Different failure mode than the `Field(default_factory=...)`
  case from [Lesson 0004](0004-data-models-with-pydantic.md), same root cause: shared mutable state
  at class-definition time.)

## How Can I Practice It?

- Try instantiating `BaseAdapter("fake-key")` directly in a scratch script and read the `TypeError`.
- Define a subclass that only implements `search` (not `scrape`) and try to instantiate it — same
  error, naming the specific missing method.
- Once Firecrawl and Exa adapters exist, write a function that accepts `adapter: BaseAdapter` and
  calls `.search(...)` on it — pass in either concrete adapter and confirm it works unchanged.

---
[[learning-path/python/lessons/README|Lessons]]
