---
title: "Slice 4 — `trawl login` + Sync-Down Implementation Plan"
tags:
  - type/project
  - status/todo
  - topic/backend
  - ai/ready
source: internal - trawl design sessions (2026-06-30)
created: 2026-06-30
updated: 2026-07-01
---

# Slice 4 — `trawl login` + Sync-Down Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the client↔cloud loop. `trawl login --token ...` stores credentials and pulls the user's config + keys from the control-plane `/v1/sync`; the engine then builds from that **synced store** instead of a hand-written TOML. The one credential the user manages locally is the **trawl token** ([[decisions/0009-onboarding|ADR-0009]]).

**Architecture:** A `LocalStore` persists the trawl token + control-plane URL and the synced config under `~/.trawl/` (file-based, restrictive perms; OS-keychain is later hardening). A `CloudClient` calls `GET /v1/sync` (Slice 3) with the bearer token. `Engine.from_synced(...)` builds adapters from the **inline decrypted keys** the cloud returns (no env vars). The CLI gains `login` and `sync`; `_load_engine()` prefers the synced store and falls back to the Slice 1 TOML — so both paths keep working.

**Tech Stack:** Builds on Slice 1 (engine/CLI) + Slice 3 (control plane). Adds nothing new — `httpx` (cloud client), stdlib `json`/`os`/`pathlib` (store), `respx` (client tests).

**Prerequisite:** Slices 1–3 implemented; their suites green. This plan calls the Slice 3 `/v1/sync` contract: `{"providers":[{"provider","enabled","api_key"}], "routing":{"order":[...]}}`.

**Scope note:** Token-paste login (`--token`) is the v1 flow; browser/OAuth login arrives with the dashboard (Slice 8). Quota fields in sync arrive in Slice 5. OS-keychain key storage is later hardening (file store with `0600` perms now).

---

## File Structure

```
src/trawl/
  errors.py        # MODIFY — add CloudError
  local_store.py   # NEW — LocalStore (credentials + synced config under ~/.trawl)
  cloud_client.py  # NEW — CloudClient.sync()
  engine.py        # MODIFY — add Engine.from_synced() + Engine.from_local_store()
  cli.py           # MODIFY — add login + sync; _load_engine prefers synced store
tests/
  test_local_store.py    # NEW
  test_cloud_client.py   # NEW
  test_engine_synced.py  # NEW
  test_cli_login_sync.py # NEW
README.md          # MODIFY — document login/sync flow
```

---

### Task 1: CloudError + LocalStore

**Files:**
- Modify: `src/trawl/errors.py`
- Create: `src/trawl/local_store.py`
- Test: `tests/test_local_store.py`

- [ ] **Step 1: Write the failing test**

`tests/test_local_store.py`:
```python
from trawl.local_store import LocalStore, trawl_home


def test_home_respects_env(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "home"))
    assert trawl_home() == tmp_path / "home"


def test_credentials_roundtrip(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    store = LocalStore()
    assert store.load_credentials() is None
    store.save_credentials(token="tok-123", url="https://cp.example")
    creds = store.load_credentials()
    assert creds == {"token": "tok-123", "url": "https://cp.example"}


def test_synced_roundtrip(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    store = LocalStore()
    assert store.load_synced() is None
    data = {"providers": [{"provider": "tavily", "enabled": True, "api_key": "k"}], "routing": {"order": ["tavily"]}}
    store.save_synced(data)
    assert store.load_synced() == data
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_local_store.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.local_store'`.

- [ ] **Step 3: Write the implementation**

Append to `src/trawl/errors.py`:
```python
class CloudError(TrawlError):
    """The control plane was unreachable or returned an error."""
```

`src/trawl/local_store.py`:
```python
from __future__ import annotations

import json
import os
from pathlib import Path


def trawl_home() -> Path:
    override = os.environ.get("TRAWL_HOME")
    return Path(override) if override else Path.home() / ".trawl"


class LocalStore:
    """Persists the trawl token + synced config under ~/.trawl (file-based)."""

    def __init__(self, home: Path | None = None) -> None:
        self.home = home or trawl_home()
        self.credentials_path = self.home / "credentials.json"
        self.synced_path = self.home / "synced.json"

    def _write_secure(self, path: Path, data: dict) -> None:
        self.home.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        try:
            os.chmod(path, 0o600)  # best-effort; no-op semantics on some platforms
        except OSError:
            pass

    def _read(self, path: Path) -> dict | None:
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def save_credentials(self, token: str, url: str) -> None:
        self._write_secure(self.credentials_path, {"token": token, "url": url})

    def load_credentials(self) -> dict | None:
        return self._read(self.credentials_path)

    def save_synced(self, data: dict) -> None:
        self._write_secure(self.synced_path, data)

    def load_synced(self) -> dict | None:
        return self._read(self.synced_path)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_local_store.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/errors.py src/trawl/local_store.py tests/test_local_store.py
git commit -m "feat: add LocalStore for trawl token + synced config; CloudError"
```

---

### Task 2: CloudClient.sync()

**Files:**
- Create: `src/trawl/cloud_client.py`
- Test: `tests/test_cloud_client.py`

- [ ] **Step 1: Write the failing test**

`tests/test_cloud_client.py`:
```python
import httpx
import pytest
import respx

from trawl.cloud_client import CloudClient
from trawl.errors import CloudError


@respx.mock
def test_sync_returns_config():
    payload = {"providers": [{"provider": "tavily", "enabled": True, "api_key": "k"}], "routing": {"order": ["tavily"]}}
    route = respx.get("https://cp.example/v1/sync").mock(return_value=httpx.Response(200, json=payload))
    data = CloudClient("https://cp.example", "tok").sync()
    assert route.called
    assert route.calls.last.request.headers["authorization"] == "Bearer tok"
    assert data == payload


@respx.mock
def test_sync_strips_trailing_slash_in_base_url():
    respx.get("https://cp.example/v1/sync").mock(return_value=httpx.Response(200, json={"providers": [], "routing": {"order": []}}))
    assert CloudClient("https://cp.example/", "tok").sync()["routing"] == {"order": []}


@respx.mock
def test_sync_non_200_raises_cloud_error():
    respx.get("https://cp.example/v1/sync").mock(return_value=httpx.Response(401, text="invalid token"))
    with pytest.raises(CloudError):
        CloudClient("https://cp.example", "bad").sync()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cloud_client.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'trawl.cloud_client'`.

- [ ] **Step 3: Write the implementation**

`src/trawl/cloud_client.py`:
```python
from __future__ import annotations

import httpx

from .errors import CloudError


class CloudClient:
    def __init__(self, base_url: str, token: str, *, timeout: float = 20.0, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self._client = client or httpx.Client(timeout=timeout)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def sync(self) -> dict:
        url = f"{self.base_url}/v1/sync"
        try:
            resp = self._client.get(url, headers=self._headers())
        except httpx.RequestError as e:
            raise CloudError(f"control plane unreachable: {e}") from e
        if resp.status_code != 200:
            raise CloudError(f"sync failed (HTTP {resp.status_code}): {resp.text[:200]}")
        return resp.json()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cloud_client.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/cloud_client.py tests/test_cloud_client.py
git commit -m "feat: add CloudClient.sync() against control-plane /v1/sync"
```

---

### Task 3: Engine.from_synced() + from_local_store()

**Files:**
- Modify: `src/trawl/engine.py`
- Test: `tests/test_engine_synced.py`

- [ ] **Step 1: Write the failing test**

`tests/test_engine_synced.py`:
```python
import pytest

from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.errors import ConfigError
from trawl.local_store import LocalStore
from trawl.models import SearchResponse, SearchResult


class FakeAdapter(BaseAdapter):
    name = "fake"
    capabilities = frozenset({SEARCH})

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider="fake", latency_ms=1,
            results=[SearchResult(title="t", url="u", provider="fake")],
        )


SYNCED = {
    "providers": [
        {"provider": "fake", "enabled": True, "api_key": "k1"},
        {"provider": "fake_disabled", "enabled": False, "api_key": "k2"},
        {"provider": "unknown_future", "enabled": True, "api_key": "k3"},
    ],
    "routing": {"order": ["fake"]},
}


def test_from_synced_builds_enabled_known_providers(monkeypatch):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", FakeAdapter)
    eng = Engine.from_synced(SYNCED, emit=None)
    # only "fake" is active: disabled is skipped; unknown_future has no adapter
    assert set(eng.adapters.keys()) == {"fake"}
    assert eng.search("hi").provider == "fake"
    statuses = {s["provider"]: s for s in eng.provider_status()}
    assert statuses["fake"]["active"] is True
    assert statuses["fake_disabled"]["active"] is False
    assert statuses["unknown_future"]["active"] is False  # known to config, no adapter


def test_from_local_store_without_sync_raises(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    with pytest.raises(ConfigError):
        Engine.from_local_store(LocalStore(), emit=None)


def test_from_local_store_reads_synced(monkeypatch, tmp_path):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "fake", FakeAdapter)
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    store = LocalStore()
    store.save_synced(SYNCED)
    eng = Engine.from_local_store(store, emit=None)
    assert eng.search("hi").provider == "fake"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_engine_synced.py -v`
Expected: FAIL — `AttributeError: type object 'Engine' has no attribute 'from_synced'`.

- [ ] **Step 3: Write the implementation**

In `src/trawl/engine.py`, add these imports near the top (alongside existing imports):
```python
from .config import Config, ProviderConfig, RoutingConfig
from .local_store import LocalStore
```

Then add two classmethods to the `Engine` class (after `from_config`):
```python
    @classmethod
    def from_synced(cls, synced: dict, *, emit=_default_emit) -> "Engine":
        providers = synced.get("providers", [])
        order = (synced.get("routing") or {}).get("order", [])
        adapters: dict[str, BaseAdapter] = {}
        cfg_providers: dict[str, ProviderConfig] = {}
        for entry in providers:
            name = entry["provider"]
            enabled = entry.get("enabled", True)
            cfg_providers[name] = ProviderConfig(api_key_env="(synced)", enabled=enabled)
            if not enabled or name not in ADAPTER_REGISTRY:
                continue  # disabled, or a provider this client version doesn't know yet
            adapters[name] = ADAPTER_REGISTRY[name](entry["api_key"])
        config = Config(
            providers=cfg_providers,
            routing=RoutingConfig(order=order or list(adapters.keys())),
        )
        executor = Executor(adapters, PriorityStrategy(config.routing.order), emit=emit)
        return cls(adapters, executor, config)

    @classmethod
    def from_local_store(cls, store: LocalStore | None = None, *, emit=_default_emit) -> "Engine":
        store = store or LocalStore()
        synced = store.load_synced()
        if synced is None:
            raise ConfigError("Not synced. Run `trawl login --token ...` first.")
        return cls.from_synced(synced, emit=emit)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_engine_synced.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Run the engine + Slice 1 suite to confirm no regression**

Run: `pytest tests/test_engine.py tests/test_engine_synced.py -v`
Expected: PASS — Slice 1 `from_config` path and the new synced path both green.

- [ ] **Step 6: Commit**

```bash
git add src/trawl/engine.py tests/test_engine_synced.py
git commit -m "feat: Engine.from_synced/from_local_store build from cloud-synced config"
```

---

### Task 4: CLI `login` + `sync`

**Files:**
- Modify: `src/trawl/cli.py`
- Test: `tests/test_cli_login_sync.py`

- [ ] **Step 1: Write the failing test**

`tests/test_cli_login_sync.py`:
```python
from typer.testing import CliRunner

import trawl.cli as cli_mod
from trawl.cli import app
from trawl.local_store import LocalStore

runner = CliRunner()

SYNCED = {"providers": [{"provider": "tavily", "enabled": True, "api_key": "k"}], "routing": {"order": ["tavily"]}}


class FakeClient:
    def __init__(self, base_url, token, **kwargs):
        self.base_url = base_url
        self.token = token

    def sync(self):
        return SYNCED


def test_login_saves_credentials_and_syncs(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    monkeypatch.setattr(cli_mod, "CloudClient", FakeClient)
    res = runner.invoke(app, ["login", "--token", "tok-1", "--url", "https://cp.example"])
    assert res.exit_code == 0
    store = LocalStore()
    assert store.load_credentials() == {"token": "tok-1", "url": "https://cp.example"}
    assert store.load_synced() == SYNCED


def test_sync_requires_login(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "empty"))
    res = runner.invoke(app, ["sync"])
    assert res.exit_code == 1


def test_sync_after_login(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    monkeypatch.setattr(cli_mod, "CloudClient", FakeClient)
    LocalStore().save_credentials("tok-1", "https://cp.example")
    res = runner.invoke(app, ["sync"])
    assert res.exit_code == 0
    assert LocalStore().load_synced() == SYNCED
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli_login_sync.py -v`
Expected: FAIL — `login`/`sync` commands don't exist (exit code 2, "No such command").

- [ ] **Step 3: Write the implementation**

In `src/trawl/cli.py`, add imports near the top (with the existing imports):
```python
from .cloud_client import CloudClient
from .local_store import LocalStore
```

Add a private helper and two commands (place them above the existing `serve` command):
```python
def _do_sync(store: LocalStore) -> dict:
    creds = store.load_credentials()
    client = CloudClient(creds["url"], creds["token"])
    data = client.sync()
    store.save_synced(data)
    return data


@app.command()
def login(
    token: str = typer.Option(..., "--token", help="Your trawl token from the dashboard."),
    url: str = typer.Option("https://api.trawl.dev", "--url", help="Control-plane base URL."),
) -> None:
    """Save your trawl token and pull config + keys from the control plane."""
    store = LocalStore()
    store.save_credentials(token=token, url=url)
    try:
        data = _do_sync(store)
    except TrawlError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1)
    typer.secho(f"Logged in and synced {len(data.get('providers', []))} provider(s).", fg="green")


@app.command()
def sync() -> None:
    """Re-pull config + keys from the control plane."""
    store = LocalStore()
    if store.load_credentials() is None:
        typer.echo("error: not logged in. Run `trawl login --token ...`", err=True)
        raise typer.Exit(1)
    try:
        data = _do_sync(store)
    except TrawlError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(1)
    typer.secho(f"Synced {len(data.get('providers', []))} provider(s).", fg="green")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli_login_sync.py -v`
Expected: PASS (3 passed).

- [ ] **Step 5: Commit**

```bash
git add src/trawl/cli.py tests/test_cli_login_sync.py
git commit -m "feat: add trawl login + sync commands"
```

---

### Task 5: Prefer synced store in `_load_engine` + end-to-end + README

**Files:**
- Modify: `src/trawl/cli.py` (`_load_engine`)
- Create: `tests/test_cli_uses_synced.py`
- Modify: `README.md`

- [ ] **Step 1: Write the failing test**

`tests/test_cli_uses_synced.py`:
```python
from typer.testing import CliRunner

import trawl.cli as cli_mod
import trawl.engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.cli import app
from trawl.local_store import LocalStore
from trawl.models import SearchResponse, SearchResult

runner = CliRunner()


class FakeAdapter(BaseAdapter):
    name = "tavily"
    capabilities = frozenset({SEARCH})

    def __init__(self, api_key):
        self.api_key = api_key

    def search(self, query, *, max_results=5):
        return SearchResponse(
            query=query, provider="tavily", latency_ms=1,
            results=[SearchResult(title="t", url="https://u", provider="tavily")],
        )


def test_search_uses_synced_store(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "tavily", FakeAdapter)
    LocalStore().save_synced(
        {"providers": [{"provider": "tavily", "enabled": True, "api_key": "k"}], "routing": {"order": ["tavily"]}}
    )
    res = runner.invoke(app, ["search", "hello", "--json"])
    assert res.exit_code == 0
    assert '"provider": "tavily"' in res.stdout


def test_load_engine_without_config_errors(monkeypatch, tmp_path):
    # No synced store and no TOML config → actionable error.
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "empty"))
    monkeypatch.setenv("TRAWL_CONFIG", str(tmp_path / "nope.toml"))
    res = runner.invoke(app, ["search", "hello"])
    assert res.exit_code == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_cli_uses_synced.py -v`
Expected: FAIL — `test_search_uses_synced_store` fails because the Slice 1 `_load_engine` only reads the TOML config and ignores the synced store.

- [ ] **Step 3: Update `_load_engine` in `src/trawl/cli.py`**

Replace the existing `_load_engine` function (from Slice 1) with:
```python
def _load_engine() -> Engine:
    store = LocalStore()
    if store.load_synced() is not None:
        return Engine.from_local_store(store)
    return Engine.from_config()  # Slice 1 TOML fallback (env-var keys)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_cli_uses_synced.py -v`
Expected: PASS (2 passed).

- [ ] **Step 5: Update the README**

In `README.md`, replace the `## Configure` section with a cloud-first flow (keep the TOML block as a "local/offline" fallback):
```markdown
## Configure

The easy path — log in and sync from the dashboard (control plane):

```bash
trawl login --token <YOUR_TOKEN> --url https://api.trawl.dev
```

This pulls your enabled providers, keys, and routing order to `~/.trawl/synced.json`.
Re-pull anytime with `trawl sync`.

### Local / offline fallback

Without logging in, trawl reads a local TOML at `~/.trawl/config.toml` (or `$TRAWL_CONFIG`),
resolving keys from environment variables:

```toml
[providers.tavily]
enabled = true
api_key_env = "TAVILY_API_KEY"

[routing]
order = ["tavily"]
```
```

- [ ] **Step 6: Run the full suite**

Run: `pytest -v`
Expected: PASS — all of Slices 1–4 green.

- [ ] **Step 7: Commit**

```bash
git add src/trawl/cli.py tests/test_cli_uses_synced.py README.md
git commit -m "feat: prefer synced store in CLI engine load; docs: login/sync flow"
```

---

## Definition of done (Slice 4)

- `pytest -v` green across Slices 1–4.
- `trawl login --token ... --url ...` saves credentials and writes `~/.trawl/synced.json`; `trawl sync` re-pulls.
- `trawl search` / `trawl scrape` / `trawl status` use the synced store when present, with the Slice 1 TOML as an offline fallback.
- A provider the cloud enables but this client version lacks an adapter for is **skipped gracefully** (forward-compatible), shown as inactive in `status`.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** `trawl login` + sync-down ✓ (Tasks 2, 4); local config/key store replacing TOML as the primary source ✓ (Tasks 1, 5); the user manages a single trawl token ✓ ([[decisions/0009-onboarding|ADR-0009]]). Consumes the Slice 3 `/v1/sync` contract verbatim.
- **Placeholder scan:** none — all steps complete.
- **Type consistency:** `LocalStore` (`save/load_credentials`, `save/load_synced`), `CloudClient.sync()`, `Engine.from_synced`/`from_local_store`, and the `{providers:[{provider,enabled,api_key}], routing:{order}}` shape are consistent across tasks and match Slice 3's response.
- **Security note (intentional):** the synced store holds plaintext provider keys on disk under `~/.trawl/` with best-effort `0600` perms; OS-keychain storage is later hardening (the data plane still keeps results local — only keys are cached, mirroring [[decisions/0008-key-custody|ADR-0008]]).
- **No regression:** the Slice 1 `from_config`/TOML path is untouched and remains the offline fallback; `_load_engine` only *prefers* the synced store when present.

---
[[plans/README|Plans index]] · [[plans/0003-slice-3-control-plane|Slice 3]] · [[decisions/0009-onboarding|ADR-0009]] · [[03-architecture|Architecture]]
