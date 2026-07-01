---
status: status/todo
type: type/project
topics: [topic/frontend, topic/business]
ai: [ai/ready]
source: "internal — trawl design sessions (2026-06-30)"
created: 2026-06-30
updated: 2026-06-30
---

# Slice 8 — Next.js Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the control-panel web app ([ADR-0004](../decisions/0004-surface.md)): the guided **setup wizard** (deep-link → paste → "Test key" → toggle), **provider ordering + quota caps**, **usage analytics**, and **billing/upgrade** — all against the Slice 3/5/7 control-plane APIs, in the trawl brand ([02-brand](../02-brand.md)).

**Architecture:** A separate **Next.js (App Router) + TypeScript + Tailwind v4** app in `dashboard/`, talking to the control plane over HTTP with a bearer trawl token (stored in `localStorage` for v1; OAuth later). The load-bearing seam is a **typed API client** (`lib/api.ts`) — every page/component calls it, and every test mocks it, so UI logic is tested without a live backend. A small **cloud addition** persists per-provider quota caps so the dashboard's edits flow through `/v1/sync` to the engine's `QuotaAwareStrategy` (Slice 5), closing the loop.

**Tech Stack:** Next.js 15 (App Router), React 19, TypeScript, Tailwind CSS v4, **Vitest + @testing-library/react + jsdom** (unit/component tests), Playwright (final smoke). Cloud additions: Python/SQLModel (Slices 3–5).

**Prerequisite:** Slices 3 (auth/providers/routing/sync), 5 (usage summary), 7 (billing checkout). The dashboard is the last v1 slice.

**Scope note:** Out of scope: OAuth "Connect", team/multi-seat, the second-brain UI, real-time streaming views, SSR data fetching (client-side fetch is fine for a control panel behind auth). Drag-to-order ships as accessible up/down controls with a pure reorder helper; `@dnd-kit` pointer-drag is a later visual upgrade over the same helper.

---

## File Structure

```
src/trawl_cloud/                       # cloud additions (closed)
  models.py                            # MODIFY — ProviderCredential: quota_limit, quota_window
  routers/providers.py                 # MODIFY — upsert accepts + list returns quota fields
  routers/sync.py                      # MODIFY — sync payload includes quota fields
src/trawl/engine.py                    # MODIFY (open) — from_synced maps synced quota -> caps

dashboard/                             # Next.js app
  package.json  next.config.mjs  tsconfig.json  vitest.config.ts
  tailwind.config.ts  postcss.config.mjs  test/setup.ts
  app/
    globals.css                        # Tailwind + brand tokens
    layout.tsx                         # brand shell
    page.tsx                           # home → redirect
    login/page.tsx
    providers/page.tsx                 # wizard + order + quota
    usage/page.tsx
    billing/page.tsx
  lib/
    token.ts  api.ts  reorder.ts  mask.ts  providers.ts
  components/
    ProviderRow.tsx  OrderList.tsx  UsageTable.tsx
  test/
    reorder.test.ts  mask.test.ts  api.test.ts
    ProviderRow.test.tsx  OrderList.test.tsx  UsageTable.test.tsx  login.test.tsx
README.md                              # MODIFY — dashboard dev instructions
```

---

### Task 1: Cloud — persist quota caps and flow them through sync

**Files:**
- Modify: `src/trawl_cloud/models.py`, `src/trawl_cloud/routers/providers.py`, `src/trawl_cloud/routers/sync.py`
- Modify: `src/trawl/engine.py` (`from_synced` quota mapping)
- Test: `tests/cloud/test_provider_quota.py`, `tests/test_engine_synced_quota.py`

- [ ] **Step 1: Write the failing tests**

`tests/cloud/test_provider_quota.py`:
```python
def test_provider_upsert_stores_quota_and_sync_returns_it(client, auth_headers):
    r = client.put("/v1/providers/exa", headers=auth_headers, json={
        "api_key": "exa-secret", "enabled": True, "quota_limit": 1000, "quota_window": "month",
    })
    assert r.status_code == 200

    items = {p["provider"]: p for p in client.get("/v1/providers", headers=auth_headers).json()}
    assert items["exa"]["quota_limit"] == 1000
    assert items["exa"]["quota_window"] == "month"

    sync = client.get("/v1/sync", headers=auth_headers).json()
    exa = next(p for p in sync["providers"] if p["provider"] == "exa")
    assert exa["api_key"] == "exa-secret"
    assert exa["quota_limit"] == 1000
    assert exa["quota_window"] == "month"


def test_quota_defaults_when_omitted(client, auth_headers):
    client.put("/v1/providers/tavily", headers=auth_headers, json={"api_key": "k"})
    exa = next(p for p in client.get("/v1/sync", headers=auth_headers).json()["providers"]
               if p["provider"] == "tavily")
    assert exa["quota_limit"] is None
    assert exa["quota_window"] == "month"
```

`tests/test_engine_synced_quota.py`:
```python
from trawl import engine as engine_mod
from trawl.adapters.base import BaseAdapter, SEARCH
from trawl.engine import Engine
from trawl.models import SearchResponse, SearchResult
from trawl.routing.quota import QuotaAwareStrategy


class _Fake(BaseAdapter):
    def __init__(self, api_key, name):
        self.api_key = api_key
        self.name = name
        self.capabilities = frozenset({SEARCH})

    def search(self, query, *, max_results=5):
        return SearchResponse(query=query, provider=self.name, latency_ms=1,
                              results=[SearchResult(title="t", url="u", provider=self.name)])


def test_from_synced_builds_quota_caps(monkeypatch, tmp_path):
    monkeypatch.setitem(engine_mod.ADAPTER_REGISTRY, "exa", lambda k: _Fake(k, "exa"))
    monkeypatch.setenv("TRAWL_HOME", str(tmp_path / "h"))
    synced = {"providers": [
        {"provider": "exa", "enabled": True, "api_key": "k", "quota_limit": 5, "quota_window": "month"},
    ], "routing": {"order": ["exa"]}}
    eng = Engine.from_synced(synced, emit=None)
    assert isinstance(eng.executor.strategy, QuotaAwareStrategy)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/cloud/test_provider_quota.py tests/test_engine_synced_quota.py -v`
Expected: FAIL — quota fields aren't stored/returned; `from_synced` doesn't build `QuotaAwareStrategy`.

- [ ] **Step 3: Add quota columns to `ProviderCredential` (`src/trawl_cloud/models.py`)**

In the `ProviderCredential` class, add two fields:
```python
    quota_limit: int | None = None
    quota_window: str = "month"
```

- [ ] **Step 4: Accept + return quota in `src/trawl_cloud/routers/providers.py`**

Extend `ProviderUpsert`:
```python
class ProviderUpsert(BaseModel):
    api_key: str
    enabled: bool = True
    quota_limit: int | None = None
    quota_window: str = "month"
```
In `upsert_provider`, after setting `cred.enabled`, also set:
```python
    cred.quota_limit = body.quota_limit
    cred.quota_window = body.quota_window
```
In `list_providers`, include the fields:
```python
    return [
        {"provider": c.provider, "enabled": c.enabled,
         "quota_limit": c.quota_limit, "quota_window": c.quota_window}
        for c in creds
    ]
```

- [ ] **Step 5: Include quota in the sync payload (`src/trawl_cloud/routers/sync.py`)**

In `sync`, extend the provider dict:
```python
        "providers": [
            {"provider": c.provider, "enabled": c.enabled, "api_key": km.decrypt(c.ciphertext),
             "quota_limit": c.quota_limit, "quota_window": c.quota_window}
            for c in creds
        ],
```

- [ ] **Step 6: Map synced quota into caps in `Engine.from_synced` (`src/trawl/engine.py`)**

In `from_synced`, while building `adapters`/`cfg_providers`, also carry quota onto the `ProviderConfig`:
```python
            cfg_providers[name] = ProviderConfig(
                api_key_env="(synced)",
                enabled=enabled,
                quota_limit=entry.get("quota_limit"),
                quota_window=entry.get("quota_window", "month"),
            )
```
Then reuse the Slice 5 quota-wrapping. If `from_synced` builds its executor inline, apply the same caps/tracker/wrapped-emit block used in `from_config` (Slice 5 Task 3) — extract it into a shared helper `self._assemble(...)` if not already, and call it from both. The result: when any synced provider has `quota_limit`, `executor.strategy` is a `QuotaAwareStrategy`.

- [ ] **Step 7: Run tests to verify they pass**

Run: `pytest tests/cloud/test_provider_quota.py tests/test_engine_synced_quota.py -v`
Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add src/trawl_cloud/models.py src/trawl_cloud/routers/providers.py src/trawl_cloud/routers/sync.py src/trawl/engine.py tests/cloud/test_provider_quota.py tests/test_engine_synced_quota.py
git commit -m "feat: persist provider quota caps through sync into QuotaAwareStrategy"
```

---

### Task 2: Next.js scaffold + brand + Vitest

**Files:**
- Create: `dashboard/package.json`, `dashboard/next.config.mjs`, `dashboard/tsconfig.json`, `dashboard/vitest.config.ts`, `dashboard/test/setup.ts`, `dashboard/postcss.config.mjs`, `dashboard/tailwind.config.ts`, `dashboard/app/globals.css`, `dashboard/app/layout.tsx`, `dashboard/app/page.tsx`
- Test: `dashboard/test/reorder.test.ts` (proves the toolchain runs)

- [ ] **Step 1: Write config + a first failing test**

`dashboard/package.json`:
```json
{
  "name": "trawl-dashboard",
  "private": true,
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "test": "vitest run"
  },
  "dependencies": {
    "next": "^15.0.0",
    "react": "^19.0.0",
    "react-dom": "^19.0.0"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^6.4.0",
    "@testing-library/react": "^16.0.0",
    "@types/react": "^19.0.0",
    "@vitejs/plugin-react": "^4.3.0",
    "jsdom": "^25.0.0",
    "tailwindcss": "^4.0.0",
    "@tailwindcss/postcss": "^4.0.0",
    "typescript": "^5.6.0",
    "vitest": "^2.1.0"
  }
}
```

`dashboard/vitest.config.ts`:
```ts
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: { environment: "jsdom", globals: true, setupFiles: ["./test/setup.ts"] },
});
```

`dashboard/test/setup.ts`:
```ts
import "@testing-library/jest-dom/vitest";
```

`dashboard/tsconfig.json`:
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "ES2022"],
    "jsx": "preserve",
    "module": "esnext",
    "moduleResolution": "bundler",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "noEmit": true,
    "paths": { "@/*": ["./*"] },
    "plugins": [{ "name": "next" }]
  },
  "include": ["**/*.ts", "**/*.tsx"],
  "exclude": ["node_modules"]
}
```

`dashboard/next.config.mjs`:
```js
/** @type {import('next').NextConfig} */
export default {};
```

`dashboard/postcss.config.mjs`:
```js
export default { plugins: { "@tailwindcss/postcss": {} } };
```

`dashboard/tailwind.config.ts`:
```ts
import type { Config } from "tailwindcss";

export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#0F172A", indigo: "#6366F1", cyan: "#22D3EE",
        periwinkle: "#818CF8", paper: "#FFFFFF",
      },
    },
  },
} satisfies Config;
```

`dashboard/test/reorder.test.ts`:
```ts
import { describe, expect, it } from "vitest";

import { move } from "@/lib/reorder";

describe("move", () => {
  it("moves an item up", () => {
    expect(move(["a", "b", "c"], 1, 0)).toEqual(["b", "a", "c"]);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd dashboard && npm install && npm test`
Expected: FAIL — `Cannot find module '@/lib/reorder'` (toolchain runs; module missing).

- [ ] **Step 3: Write the brand shell + reorder stub**

`dashboard/app/globals.css`:
```css
@import "tailwindcss";

:root { color-scheme: dark; }
body { background: #0F172A; color: #FFFFFF; font-family: Inter, system-ui, sans-serif; }
```

`dashboard/app/layout.tsx`:
```tsx
import "./globals.css";

export const metadata = { title: "trawl — dashboard" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="border-b border-white/10 px-6 py-4">
          <span className="text-xl font-extrabold tracking-tight">trawl</span>
          <nav className="ml-6 inline-flex gap-4 text-sm text-white/70">
            <a href="/providers">Providers</a>
            <a href="/usage">Usage</a>
            <a href="/billing">Billing</a>
          </nav>
        </header>
        <main className="mx-auto max-w-4xl p-6">{children}</main>
      </body>
    </html>
  );
}
```

`dashboard/app/page.tsx`:
```tsx
import { redirect } from "next/navigation";

export default function Home() {
  redirect("/providers");
}
```

`dashboard/lib/reorder.ts`:
```ts
export function move<T>(items: readonly T[], from: number, to: number): T[] {
  const next = [...items];
  if (from < 0 || from >= next.length || to < 0 || to >= next.length) return next;
  const [item] = next.splice(from, 1);
  next.splice(to, 0, item);
  return next;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd dashboard && npm test`
Expected: PASS (1 passed) — the Next/Vitest/Tailwind toolchain is wired.

- [ ] **Step 5: Commit**

```bash
git add dashboard/package.json dashboard/*.mjs dashboard/*.ts dashboard/tsconfig.json dashboard/test/ dashboard/app/ dashboard/lib/reorder.ts
git commit -m "feat(dashboard): scaffold Next.js app with brand shell + Vitest"
```

> Add `dashboard/node_modules/` and `dashboard/.next/` to `.gitignore` if not already covered.

---

### Task 3: Typed API client + token storage + helpers

**Files:**
- Create: `dashboard/lib/token.ts`, `dashboard/lib/api.ts`, `dashboard/lib/mask.ts`
- Test: `dashboard/test/api.test.ts`, `dashboard/test/mask.test.ts`

- [ ] **Step 1: Write the failing tests**

`dashboard/test/mask.test.ts`:
```ts
import { describe, expect, it } from "vitest";

import { mask } from "@/lib/mask";

describe("mask", () => {
  it("shows only the last 4 chars", () => {
    expect(mask("tvly-supersecret")).toBe("••••cret");
    expect(mask("abc")).toBe("••••");
  });
});
```

`dashboard/test/api.test.ts`:
```ts
import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "@/lib/api";
import { setToken } from "@/lib/token";

function mockFetch(status: number, body: unknown) {
  return vi.fn(async () => new Response(JSON.stringify(body), { status }));
}

afterEach(() => vi.restoreAllMocks());

describe("api client", () => {
  it("register posts email and returns token", async () => {
    const f = mockFetch(200, { token: "tok-1", email: "a@b.c" });
    vi.stubGlobal("fetch", f);
    const out = await api.register("a@b.c");
    expect(out.token).toBe("tok-1");
    const [url, init] = f.mock.calls[0];
    expect(String(url)).toContain("/v1/auth/register");
    expect(JSON.parse(init!.body as string)).toEqual({ email: "a@b.c" });
  });

  it("attaches the bearer token on authed calls", async () => {
    setToken("tok-xyz");
    const f = mockFetch(200, []);
    vi.stubGlobal("fetch", f);
    await api.listProviders();
    const init = f.mock.calls[0][1]!;
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer tok-xyz");
  });

  it("throws on non-2xx", async () => {
    vi.stubGlobal("fetch", mockFetch(401, { detail: "nope" }));
    await expect(api.listProviders()).rejects.toThrow();
  });

  it("testProvider posts to the test endpoint", async () => {
    const f = mockFetch(200, { provider: "exa", ok: true, detail: "ok" });
    vi.stubGlobal("fetch", f);
    const out = await api.testProvider("exa");
    expect(out.ok).toBe(true);
    expect(String(f.mock.calls[0][0])).toContain("/v1/providers/exa/test");
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd dashboard && npm test`
Expected: FAIL — `@/lib/api` / `@/lib/token` / `@/lib/mask` not found.

- [ ] **Step 3: Write the implementation**

`dashboard/lib/mask.ts`:
```ts
export function mask(key: string): string {
  return key.length >= 4 ? "••••" + key.slice(-4) : "••••";
}
```

`dashboard/lib/token.ts`:
```ts
const KEY = "trawl_token";

export function getToken(): string | null {
  if (typeof localStorage === "undefined") return null;
  return localStorage.getItem(KEY);
}

export function setToken(token: string): void {
  if (typeof localStorage !== "undefined") localStorage.setItem(KEY, token);
}

export function clearToken(): void {
  if (typeof localStorage !== "undefined") localStorage.removeItem(KEY);
}
```

`dashboard/lib/api.ts`:
```ts
import { getToken } from "./token";

const BASE = process.env.NEXT_PUBLIC_TRAWL_API ?? "http://127.0.0.1:8000";

export interface Provider {
  provider: string;
  enabled: boolean;
  quota_limit: number | null;
  quota_window: string;
}
export interface TestResult { provider: string; ok: boolean; detail: string }
export interface UsageRow { provider: string; capability: string; calls: number; successes: number }

async function request<T>(path: string, init: RequestInit = {}, auth = true): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", ...(init.headers as any) };
  if (auth) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }
  const resp = await fetch(`${BASE}${path}`, { ...init, headers });
  if (!resp.ok) throw new Error(`${init.method ?? "GET"} ${path} failed: ${resp.status}`);
  const text = await resp.text();
  return (text ? JSON.parse(text) : null) as T;
}

export const api = {
  register: (email: string) =>
    request<{ token: string; email: string }>("/v1/auth/register",
      { method: "POST", body: JSON.stringify({ email }) }, false),

  listProviders: () => request<Provider[]>("/v1/providers"),

  upsertProvider: (provider: string, body: {
    api_key: string; enabled: boolean; quota_limit: number | null; quota_window: string;
  }) => request<Provider>(`/v1/providers/${provider}`, { method: "PUT", body: JSON.stringify(body) }),

  testProvider: (provider: string) =>
    request<TestResult>(`/v1/providers/${provider}/test`, { method: "POST" }),

  getRouting: () => request<{ order: string[] }>("/v1/routing"),
  setRouting: (order: string[]) =>
    request<{ order: string[] }>("/v1/routing", { method: "PUT", body: JSON.stringify({ order }) }),

  usageSummary: () => request<UsageRow[]>("/v1/usage/summary"),
  checkout: (plan: string) =>
    request<{ url: string }>("/v1/billing/checkout", { method: "POST", body: JSON.stringify({ plan }) }),
};
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd dashboard && npm test`
Expected: PASS (mask + 4 api tests).

- [ ] **Step 5: Commit**

```bash
git add dashboard/lib/token.ts dashboard/lib/api.ts dashboard/lib/mask.ts dashboard/test/api.test.ts dashboard/test/mask.test.ts
git commit -m "feat(dashboard): typed control-plane API client, token storage, mask helper"
```

---

### Task 4: ProviderRow (paste → test → toggle → save) + provider catalog

**Files:**
- Create: `dashboard/lib/providers.ts`, `dashboard/components/ProviderRow.tsx`
- Test: `dashboard/test/ProviderRow.test.tsx`

- [ ] **Step 1: Write the failing test**

`dashboard/test/ProviderRow.test.tsx`:
```tsx
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ProviderRow } from "@/components/ProviderRow";
import { api } from "@/lib/api";

afterEach(() => vi.restoreAllMocks());

describe("ProviderRow", () => {
  it("renders the provider name and a key-page link", () => {
    render(<ProviderRow name="exa" />);
    expect(screen.getByText(/exa/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /get key/i })).toHaveAttribute("href");
  });

  it("tests a pasted key and shows the result", async () => {
    vi.spyOn(api, "testProvider").mockResolvedValue({ provider: "exa", ok: true, detail: "ok" });
    render(<ProviderRow name="exa" />);
    fireEvent.change(screen.getByLabelText(/api key/i), { target: { value: "exa-key" } });
    fireEvent.click(screen.getByRole("button", { name: /test/i }));
    await waitFor(() => expect(screen.getByText("✅")).toBeInTheDocument());
  });

  it("saves the key, enabled flag, and quota", async () => {
    const spy = vi.spyOn(api, "upsertProvider").mockResolvedValue({
      provider: "exa", enabled: true, quota_limit: 1000, quota_window: "month",
    });
    render(<ProviderRow name="exa" />);
    fireEvent.change(screen.getByLabelText(/api key/i), { target: { value: "exa-key" } });
    fireEvent.change(screen.getByLabelText(/quota/i), { target: { value: "1000" } });
    fireEvent.click(screen.getByRole("button", { name: /save/i }));
    await waitFor(() => expect(spy).toHaveBeenCalledWith("exa", {
      api_key: "exa-key", enabled: true, quota_limit: 1000, quota_window: "month",
    }));
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd dashboard && npm test`
Expected: FAIL — `@/components/ProviderRow` / `@/lib/providers` not found.

- [ ] **Step 3: Write the implementation**

`dashboard/lib/providers.ts`:
```ts
export interface ProviderInfo { name: string; keyUrl: string; blurb: string }

export const PROVIDERS: ProviderInfo[] = [
  { name: "tavily", keyUrl: "https://app.tavily.com/home", blurb: "Search + extract" },
  { name: "exa", keyUrl: "https://dashboard.exa.ai/api-keys", blurb: "Neural / semantic search" },
  { name: "firecrawl", keyUrl: "https://www.firecrawl.dev/app/api-keys", blurb: "Search + full-content scrape" },
  { name: "serper", keyUrl: "https://serper.dev/api-key", blurb: "Google SERP (search only)" },
];
```

`dashboard/components/ProviderRow.tsx`:
```tsx
"use client";

import { useState } from "react";

import { api } from "@/lib/api";
import { PROVIDERS } from "@/lib/providers";

export function ProviderRow({ name }: { name: string }) {
  const info = PROVIDERS.find((p) => p.name === name);
  const [apiKey, setApiKey] = useState("");
  const [enabled, setEnabled] = useState(true);
  const [quota, setQuota] = useState("");
  const [tested, setTested] = useState<null | boolean>(null);
  const [status, setStatus] = useState("");

  async function onTest() {
    setStatus("testing…");
    try {
      const r = await api.testProvider(name);
      setTested(r.ok);
      setStatus(r.detail);
    } catch (e) {
      setTested(false);
      setStatus(String(e));
    }
  }

  async function onSave() {
    setStatus("saving…");
    try {
      await api.upsertProvider(name, {
        api_key: apiKey,
        enabled,
        quota_limit: quota ? Number(quota) : null,
        quota_window: "month",
      });
      setStatus("saved");
    } catch (e) {
      setStatus(String(e));
    }
  }

  return (
    <div className="rounded-xl border border-white/10 p-4">
      <div className="flex items-center justify-between">
        <div>
          <span className="font-semibold">{name}</span>
          <span className="ml-2 text-sm text-white/60">{info?.blurb}</span>
        </div>
        <a className="text-sm text-cyan" href={info?.keyUrl} target="_blank" rel="noreferrer">Get key ↗</a>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <label className="flex flex-col text-xs text-white/60">
          API key
          <input aria-label="API key" className="mt-1 rounded bg-black/30 px-2 py-1 text-sm"
                 value={apiKey} onChange={(e) => setApiKey(e.target.value)} />
        </label>
        <label className="flex flex-col text-xs text-white/60">
          Free-tier quota / month
          <input aria-label="quota" type="number" className="mt-1 w-32 rounded bg-black/30 px-2 py-1 text-sm"
                 value={quota} onChange={(e) => setQuota(e.target.value)} />
        </label>
        <label className="flex items-center gap-1 text-sm">
          <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} /> enabled
        </label>
        <button className="rounded bg-white/10 px-3 py-1 text-sm" onClick={onTest}>Test</button>
        <button className="rounded bg-indigo px-3 py-1 text-sm font-medium" onClick={onSave}>Save</button>
        {tested !== null && <span>{tested ? "✅" : "❌"}</span>}
        <span className="text-xs text-white/50">{status}</span>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd dashboard && npm test`
Expected: PASS (3 ProviderRow tests).

- [ ] **Step 5: Commit**

```bash
git add dashboard/lib/providers.ts dashboard/components/ProviderRow.tsx dashboard/test/ProviderRow.test.tsx
git commit -m "feat(dashboard): ProviderRow wizard (paste/test/toggle/quota/save)"
```

---

### Task 5: OrderList (reorder + save routing)

**Files:**
- Create: `dashboard/components/OrderList.tsx`
- Test: `dashboard/test/OrderList.test.tsx`

- [ ] **Step 1: Write the failing test**

`dashboard/test/OrderList.test.tsx`:
```tsx
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { OrderList } from "@/components/OrderList";
import { api } from "@/lib/api";

afterEach(() => vi.restoreAllMocks());

describe("OrderList", () => {
  it("renders providers in order", () => {
    render(<OrderList initial={["exa", "tavily", "serper"]} />);
    const items = screen.getAllByTestId("order-item").map((el) => el.textContent);
    expect(items[0]).toContain("exa");
    expect(items[1]).toContain("tavily");
  });

  it("moves an item up and saves the new order", async () => {
    const spy = vi.spyOn(api, "setRouting").mockResolvedValue({ order: ["tavily", "exa"] });
    render(<OrderList initial={["exa", "tavily"]} />);
    fireEvent.click(screen.getAllByRole("button", { name: /move up/i })[1]); // move "tavily" up
    fireEvent.click(screen.getByRole("button", { name: /save order/i }));
    await waitFor(() => expect(spy).toHaveBeenCalledWith(["tavily", "exa"]));
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd dashboard && npm test`
Expected: FAIL — `@/components/OrderList` not found.

- [ ] **Step 3: Write the implementation**

`dashboard/components/OrderList.tsx`:
```tsx
"use client";

import { useState } from "react";

import { api } from "@/lib/api";
import { move } from "@/lib/reorder";

export function OrderList({ initial }: { initial: string[] }) {
  const [order, setOrder] = useState<string[]>(initial);
  const [status, setStatus] = useState("");

  async function save() {
    setStatus("saving…");
    try {
      await api.setRouting(order);
      setStatus("saved");
    } catch (e) {
      setStatus(String(e));
    }
  }

  return (
    <div>
      <p className="mb-2 text-sm text-white/60">
        Routing order — trawl drains providers top-to-bottom, skipping any over quota.
      </p>
      <ul className="space-y-1">
        {order.map((name, i) => (
          <li key={name} data-testid="order-item"
              className="flex items-center justify-between rounded bg-black/20 px-3 py-2">
            <span>{i + 1}. {name}</span>
            <span className="flex gap-1">
              <button aria-label={`move ${name} up`} className="rounded bg-white/10 px-2"
                      onClick={() => setOrder(move(order, i, i - 1))} disabled={i === 0}>↑</button>
              <button aria-label={`move ${name} down`} className="rounded bg-white/10 px-2"
                      onClick={() => setOrder(move(order, i, i + 1))} disabled={i === order.length - 1}>↓</button>
            </span>
          </li>
        ))}
      </ul>
      <button className="mt-3 rounded bg-indigo px-3 py-1 text-sm font-medium" onClick={save}>Save order</button>
      <span className="ml-2 text-xs text-white/50">{status}</span>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd dashboard && npm test`
Expected: PASS (2 OrderList tests).

- [ ] **Step 5: Commit**

```bash
git add dashboard/components/OrderList.tsx dashboard/test/OrderList.test.tsx
git commit -m "feat(dashboard): OrderList reorder + save routing"
```

---

### Task 6: UsageTable + login + pages wired

**Files:**
- Create: `dashboard/components/UsageTable.tsx`, `dashboard/app/login/page.tsx`, `dashboard/app/providers/page.tsx`, `dashboard/app/usage/page.tsx`, `dashboard/app/billing/page.tsx`
- Test: `dashboard/test/UsageTable.test.tsx`, `dashboard/test/login.test.tsx`

- [ ] **Step 1: Write the failing tests**

`dashboard/test/UsageTable.test.tsx`:
```tsx
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { UsageTable } from "@/components/UsageTable";
import { api } from "@/lib/api";

afterEach(() => vi.restoreAllMocks());

describe("UsageTable", () => {
  it("loads and renders usage rows", async () => {
    vi.spyOn(api, "usageSummary").mockResolvedValue([
      { provider: "exa", capability: "search", calls: 12, successes: 11 },
    ]);
    render(<UsageTable />);
    await waitFor(() => expect(screen.getByText("exa")).toBeInTheDocument());
    expect(screen.getByText("12")).toBeInTheDocument();
  });

  it("shows an empty state when there is no usage", async () => {
    vi.spyOn(api, "usageSummary").mockResolvedValue([]);
    render(<UsageTable />);
    await waitFor(() => expect(screen.getByText(/no usage yet/i)).toBeInTheDocument());
  });
});
```

`dashboard/test/login.test.tsx`:
```tsx
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/login/page";
import { api } from "@/lib/api";
import { getToken } from "@/lib/token";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: vi.fn() }) }));
afterEach(() => vi.restoreAllMocks());

describe("LoginPage", () => {
  it("registers and stores the returned token", async () => {
    vi.spyOn(api, "register").mockResolvedValue({ token: "tok-9", email: "a@b.c" });
    render(<LoginPage />);
    fireEvent.change(screen.getByLabelText(/email/i), { target: { value: "a@b.c" } });
    fireEvent.click(screen.getByRole("button", { name: /continue/i }));
    await waitFor(() => expect(getToken()).toBe("tok-9"));
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd dashboard && npm test`
Expected: FAIL — the components/pages don't exist yet.

- [ ] **Step 3: Write the implementation**

`dashboard/components/UsageTable.tsx`:
```tsx
"use client";

import { useEffect, useState } from "react";

import { api, type UsageRow } from "@/lib/api";

export function UsageTable() {
  const [rows, setRows] = useState<UsageRow[] | null>(null);

  useEffect(() => {
    api.usageSummary().then(setRows).catch(() => setRows([]));
  }, []);

  if (rows === null) return <p className="text-white/60">Loading…</p>;
  if (rows.length === 0) return <p className="text-white/60">No usage yet.</p>;

  return (
    <table className="w-full text-sm">
      <thead className="text-left text-white/60">
        <tr><th>Provider</th><th>Capability</th><th>Calls</th><th>Successes</th></tr>
      </thead>
      <tbody>
        {rows.map((r) => (
          <tr key={`${r.provider}:${r.capability}`} className="border-t border-white/10">
            <td>{r.provider}</td><td>{r.capability}</td><td>{r.calls}</td><td>{r.successes}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

`dashboard/app/login/page.tsx`:
```tsx
"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { api } from "@/lib/api";
import { setToken } from "@/lib/token";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");

  async function onSubmit() {
    try {
      const { token } = await api.register(email);
      setToken(token);
      router.push("/providers");
    } catch (e) {
      setError(String(e));
    }
  }

  return (
    <div className="mx-auto max-w-sm">
      <h1 className="mb-4 text-2xl font-bold">Sign in to trawl</h1>
      <label className="block text-sm text-white/60">Email
        <input aria-label="email" className="mt-1 w-full rounded bg-black/30 px-2 py-2"
               value={email} onChange={(e) => setEmail(e.target.value)} />
      </label>
      <button className="mt-4 w-full rounded bg-indigo px-3 py-2 font-medium" onClick={onSubmit}>Continue</button>
      {error && <p className="mt-2 text-sm text-red-400">{error}</p>}
    </div>
  );
}
```

`dashboard/app/providers/page.tsx`:
```tsx
import { OrderList } from "@/components/OrderList";
import { ProviderRow } from "@/components/ProviderRow";
import { PROVIDERS } from "@/lib/providers";

export default function ProvidersPage() {
  return (
    <div className="space-y-6">
      <section>
        <h1 className="mb-3 text-2xl font-bold">Providers</h1>
        <div className="space-y-3">
          {PROVIDERS.map((p) => <ProviderRow key={p.name} name={p.name} />)}
        </div>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-semibold">Routing order</h2>
        <OrderList initial={PROVIDERS.map((p) => p.name)} />
      </section>
    </div>
  );
}
```

`dashboard/app/usage/page.tsx`:
```tsx
import { UsageTable } from "@/components/UsageTable";

export default function UsagePage() {
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Usage</h1>
      <UsageTable />
    </div>
  );
}
```

`dashboard/app/billing/page.tsx`:
```tsx
"use client";

import { useState } from "react";

import { api } from "@/lib/api";

export default function BillingPage() {
  const [status, setStatus] = useState("");
  async function upgrade() {
    setStatus("redirecting…");
    try {
      const { url } = await api.checkout("pro");
      window.location.href = url;
    } catch (e) {
      setStatus(String(e));
    }
  }
  return (
    <div>
      <h1 className="mb-4 text-2xl font-bold">Billing</h1>
      <p className="mb-3 text-white/70">Upgrade to Pro for expanded limits and smart routing.</p>
      <button className="rounded bg-indigo px-4 py-2 font-medium" onClick={upgrade}>Upgrade to Pro</button>
      <span className="ml-2 text-xs text-white/50">{status}</span>
    </div>
  );
}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd dashboard && npm test`
Expected: PASS (UsageTable + login).

- [ ] **Step 5: Full dashboard suite + typecheck + build**

Run: `cd dashboard && npm test && npx tsc --noEmit && npm run build`
Expected: all tests pass, no type errors, production build succeeds.

- [ ] **Step 6: Commit**

```bash
git add dashboard/components/UsageTable.tsx dashboard/app/ dashboard/test/UsageTable.test.tsx dashboard/test/login.test.tsx
git commit -m "feat(dashboard): usage table, login, and wired provider/usage/billing pages"
```

---

### Task 7: End-to-end smoke + docs

**Files:**
- Create: `dashboard/README.md`
- Modify: `README.md` (root — link the dashboard)

- [ ] **Step 1: Manual end-to-end smoke (Playwright optional)**

Start both services and click through once:
```bash
# terminal 1 — control plane
TRAWL_CLOUD_MASTER_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())") \
  python -m trawl_cloud.app   # or: uvicorn via run_cloud()
# terminal 2 — dashboard
cd dashboard && NEXT_PUBLIC_TRAWL_API=http://127.0.0.1:8000 npm run dev
```
Verify: `/login` (register) → `/providers` (paste a key, Test shows ✅/❌, Save, reorder + Save order) → `/usage` (empty state) → `/billing` (Upgrade → checkout URL). If you use the `webapp-testing`/`playwright-best-practices` skills, capture this as a Playwright spec under `dashboard/e2e/`.

> **CORS:** the control plane (FastAPI) must allow the dashboard origin. If the browser blocks requests, add `fastapi.middleware.cors.CORSMiddleware` to `create_app` allowing `http://localhost:3000` — track as a follow-up if not already present.

- [ ] **Step 2: Write `dashboard/README.md`**

```markdown
# trawl dashboard

Next.js control panel for trawl. Talks to the control plane over HTTP with a bearer token.

## Dev

```bash
npm install
NEXT_PUBLIC_TRAWL_API=http://127.0.0.1:8000 npm run dev
```

## Test

```bash
npm test          # Vitest unit + component tests
npx tsc --noEmit  # typecheck
npm run build     # production build
```

Pages: `/login`, `/providers` (setup wizard + routing order + quota caps), `/usage`, `/billing`.
```

- [ ] **Step 3: Link it from the root README**

In `README.md`, add:
```markdown
## Dashboard

A Next.js control panel lives in [`dashboard/`](dashboard/README.md) — setup wizard, provider
toggles + routing order + quota caps, usage analytics, and Pro upgrade.
```

- [ ] **Step 4: Commit**

```bash
git add dashboard/README.md README.md
git commit -m "docs(dashboard): dev + e2e smoke instructions; link from root README"
```

---

## Definition of done (Slice 8)

- `cd dashboard && npm test` green; `npx tsc --noEmit` clean; `npm run build` succeeds.
- A user can, in the browser: sign in → paste + **Test** + save each provider key → set **routing order** → set **quota caps** → view **usage** → click **Upgrade to Pro**.
- Quota caps set in the dashboard persist in the control plane and flow through `/v1/sync` into the engine's `QuotaAwareStrategy` (Task 1) — the setup loop is closed end-to-end.
- Brand applied (Ink background, Inter, Indigo/Cyan accents); every network call goes through the typed `lib/api.ts` and is covered by a mocked test.

## Self-review notes (author checklist run against the spec)

- **Spec coverage:** setup wizard (deep-link + paste + Test-key + toggle) ✓ (Task 4), provider ordering ✓ (Task 5), quota caps ✓ (Tasks 1, 4), usage analytics ✓ (Task 6), billing/upgrade ✓ (Task 6), login ✓ (Task 6). Matches [02-brand](../02-brand.md) direction and the Dashboard row in [04-v1-scope](../04-v1-scope.md).
- **Placeholder scan:** none — every config/component/test is complete.
- **Type/contract consistency:** `lib/api.ts` types (`Provider`, `TestResult`, `UsageRow`) and endpoints match the cloud responses from Slices 3/5/7 (incl. the quota fields added in Task 1); components consume only `api.*`, so every test mocks that one seam.
- **Loop closure:** Task 1 adds the missing cloud persistence + sync + `from_synced` mapping so a dashboard-set quota cap actually reaches `QuotaAwareStrategy` — the one gap between Slice 5 (client-only quota) and a cloud-managed setup.
- **Known follow-ups (flagged, not blocking):** browser OAuth login (v1 uses token/register), CORS middleware on the control plane, and pointer drag-and-drop via `@dnd-kit` layered over the pure `move()` helper.

---
[Plans index](README.md) · [Slice 7](0007-slice-7-leases-billing.md) · [Brand](../02-brand.md) · [ADR-0004](../decisions/0004-surface.md)
