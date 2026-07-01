---
title: "Lesson 0002 - Tests With pytest"
tags:
  - type/note
  - status/evergreen
  - topic/python
  - topic/tooling
  - ai/ready
source: trawl MVP 1 mentoring sessions
created: 2026-07-01
updated: 2026-07-01
---

# Lesson 0002 - Tests With pytest

## What Is The Concept?

Earlier tests (`test_smoke.py`, `test_models.py`, `test_errors.py`) just called functions and made
assertions. `tests/test_config.py` is the first one that needs **fixtures** — pytest's mechanism
for handing a test some prepared piece of state (a temp directory, a patched environment variable)
that gets set up before the test runs and cleaned up after, automatically.

## Why Do We Need It In `trawl`?

`load_config` reads a real file from disk, and `resolve_api_key` reads a real environment variable.
Testing that honestly — without fixtures — would mean writing actual files into the project
directory during tests (and cleaning them up, and worrying about leftover files from a crashed
test run) and permanently mutating `os.environ` for the rest of the test session. Fixtures solve
both problems.

## What Syntax Did We Use?

```python
def test_load_config_from_toml(tmp_path):
    path = tmp_path / "trawl.toml"
    path.write_text("...", encoding="utf-8")
    config = load_config(path)
    ...


def test_resolve_api_key_reads_env(monkeypatch):
    monkeypatch.setenv("EXA_API_KEY", "exa-key")
    ...
```

- `tmp_path` — a built-in pytest fixture. Just naming it as a parameter of the test function is
  enough; pytest sees the parameter name, recognizes it as a fixture, and injects a fresh, unique,
  automatically-deleted-after-the-test temporary directory (a `pathlib.Path`). No import needed.
- `monkeypatch` — another built-in fixture, for safely patching things (env vars, attributes,
  dict/list items) for the duration of one test. `monkeypatch.setenv(...)` sets an environment
  variable that pytest automatically restores to its original value (or removes it) after the test
  finishes, even if the test fails.
- `pytest.raises(ConfigError)` (used in `test_resolve_api_key_missing_env_raises_without_secret`)
  — a context manager that asserts the code inside its `with` block raises the given exception
  type. If it doesn't raise, the test fails; `err.value` gives you the actual exception instance to
  inspect afterward (e.g. `assert "MISSING_KEY" in str(err.value)`).

## What Mistake Should We Avoid?

- Manually setting `os.environ["SOME_KEY"] = "..."` in a test without cleaning it up. It leaks into
  every test that runs afterward in the same process — a classic source of tests that pass alone
  but fail when run as part of the full suite. `monkeypatch` exists specifically to prevent this.
- Writing test fixtures to a real path inside the repository "just this once." Any test that
  touches the filesystem should use `tmp_path` (or `tmp_path_factory`) so a crashed test run never
  leaves stray files behind.

## How Can I Practice It?

- Write a test using `monkeypatch.setenv`, then afterward (in a separate script, not the test) try
  to read that same env var — confirm it isn't actually set outside the test.
- Deliberately write a test that expects `pytest.raises(SomeError)` around code that *doesn't*
  raise, and read pytest's failure output to see how it reports that.

---
[[learning-path/python/lessons/README|Lessons]]
