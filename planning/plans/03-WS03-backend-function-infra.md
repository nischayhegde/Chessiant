# WS03 — Backend Function Infrastructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (Foundation & Shared Contracts — provides the `@chessiant/shared` package (`@chessiant/shared`) with the canonical §7.2 `ErrorCode`/`ErrorEnvelope`, the §13.2.2 config types `AppConfig`/`LLMTierConfig`/`MoveProviderConfig`/`FeatureFlags`, the §13.3.4 `LlmUsageRecord`, the ops doc types `RateLimitDoc`/`IdempotencyDoc`/`LlmUsageDay`/`MetricsDay`, the §11.2 `LLMProvider`/`LLMCompleteParams` contract, `paths.ts` id/doc helpers, `tsconfig.base.json`, and the `functions/` package manifest scaffold) and **WS01 also creates `@chessiant/testkit`** (`@chessiant/testkit`) — the single home for the Firebase **emulator harness** (`startEmulators`/`seedUser`/`clearFirestore`/`testDb`), the `FakeLLMProvider`, the canonical fixtures, and (re-exported from `@chessiant/engine`) the `FakeMoveProvider`. **This plan consumes ONLY `@chessiant/shared` and `@chessiant/testkit`** (REM-B1/REM-B2) — it never invents its own fakes, fixtures, or emulator harness. This plan starts in **Wave 1** after WS01 typecheck is green, in parallel with WS02/WS04/WS05. It produces the cross-cutting Cloud Functions infrastructure (the callable/onRequest wrapper, auth, error envelope, rate limiting, idempotency, App Check enforcement, the LLM-ceiling/metrics-write **interface seam**, config loader, secrets, structured logging) and the **frozen aggregator** `functions/src/index.ts` (REM-A1) plus the **empty stub barrels** every backend domain plan (WS06–WS10, WS14) later fills.

**Goal:** Build the shared server-side infrastructure layer under `functions/src/lib/**` (plus `functions/src/config/**`, `functions/src/secrets.ts`, `functions/src/index.ts`, and the Wave-1 stub barrels) so every backend domain function is defined through **one canonical wrapper** that enforces App Check, auth, Zod validation, ownership, rate limiting, idempotency, the global LLM spend ceiling (via an injectable metrics seam), the canonical §7.2 `ErrorEnvelope`, and structured logging.

**Architecture:** A single canonical `callable(spec)` factory (with stable aliases `defineCallable`/`wrapCallable`/`onCallV2`/`onCallAuthed` so every domain plan's hedged import name resolves) wraps each handler and runs the §13.1.4 pipeline in order (App-Check gate → authn → rate limit → schema parse → business logic; authz/semantic run inside the domain handler). The handler always receives the canonical `ctx = { uid, email, token, reqId, requestId, log, db, raw }` and the already-validated `data` as `(data, ctx)` (single canonical handler shape). Every failure maps to the canonical `ErrorCode → HttpsError` status table (§7.2) with an `ErrorEnvelope` in `details`. Cross-cutting primitives (`requireAuth`, `assertOwner`, `validate`, `rateLimit`, `idempotent`, `checkLlmCeiling`, `verifyBearer`, `appError`) are pure, individually unit-testable helpers backed by Firestore Ops collections (`rateLimits/`, `idempotencyKeys/`, `metrics/`). The **LLM spend ceiling and usage recording are NOT owned here** (REM-E4): WS14 owns `functions/src/lib/metrics/**` (`recordLlmUsage`, `checkSpendCeiling`, the price table, `metricsDoc`). WS03 owns `functions/src/lib/logging.ts` (the structured logger) and the **metrics-write interface** — a `MetricsSink` contract + a `setMetricsSink()` registration seam consumed by the wrapper and by `checkLlmCeiling`, with a safe no-op default so the Wave-1 wrapper compiles and runs before WS14's Wave-4 sink exists. Config is a 60 s-cached `config/app` document layered over compiled defaults; secrets are bound by name via `defineSecret`. `index.ts` is a **frozen aggregator** that re-exports exactly the fixed per-domain barrel paths and admin-inits firebase-admin.

**Tech Stack:** Node.js 20, pnpm, TypeScript 5 (strict), Firebase Cloud Functions **2nd gen** (`firebase-functions/v2`), `firebase-admin`, `firebase-functions/params` (`defineSecret`), Zod (validation), Vitest, the `@chessiant/testkit` emulator harness over the Firebase Emulator Suite (Auth + Firestore + Functions). LLM/engine are NEVER called in unit/integration tests — fakes from `@chessiant/testkit` only.

## Global Constraints

- **Stack pins (verbatim):** Node 20; pnpm; TypeScript 5 strict; Cloud Functions **2nd gen** (`firebase-functions` v2; region `us-central1`); `firebase-admin`; Vitest + the `@chessiant/testkit` Firebase Emulator Suite harness (Auth + Firestore + Functions) for backend tests; Zod for input validation. LLM upper tier `claude-opus-4-8`, cheap tier `claude-haiku-4-5` (swappable via server config). LLM key server-side only (Invariant T-1). No secret ever reaches the browser.
- **Authoritative remediations (REM-x override the PRD/CONTRACTS on any conflict):**
  - **REM-A1** — `functions/src/index.ts` (owned by WS03) does NOT import domain modules directly. It is a **frozen aggregator** authored in Wave 1 that re-exports exactly the fixed per-domain barrel paths: `./auth` (WS06), `./content` (WS07), `./play` + `./analysis` (WS08), `./tutor` (WS09), `./learning` (WS10), `./ops` (WS14). WS03 also creates an **empty stub barrel** (`export {}`) at each of those paths in Wave 1 so `index.ts` typechecks at the Wave-1 boundary; each Wave-2/Wave-4 domain agent then fills ONLY its own barrel + modules. **No domain plan ever edits `functions/src/index.ts`; WS03 never edits a domain barrel after creating the stub.**
  - **REM-C2** — Cross-domain functions are consumed by **type-from-`@chessiant/shared` + dependency injection**, never by importing another plan's source. (Not directly exercised by WS03's own files, but the wrapper/ctx + registry seam are what make DI possible; do not add any cross-domain runtime import to `functions/src/index.ts` beyond the six frozen barrel re-exports.)
  - **REM-B1/REM-B2** — use `@chessiant/shared` and `@chessiant/testkit` exactly. Import the emulator harness/fakes/fixtures from `@chessiant/testkit`; do not create `functions/test/helpers/emulator.ts`, a local `fakeCallableContext`, or any local fixtures.
  - **REM-C1** — `ErrorEnvelope`/`ErrorCode` are **PRD §7.2 verbatim**, sourced from `@chessiant/shared`. Use `RESOURCE_EXHAUSTED` (never `RATE_LIMITED`).
  - **REM-C3** — the `LLMProvider.complete` contract (`LLMCompleteParams` §11.2) lives in `@chessiant/shared`; WS03 does not implement it (WS09 does) but the wrapper's metrics seam types `recordLlmUsage` against the shared `LlmUsageRecord` (§13.3.4).
  - **REM-C5** — the SSE `error` frame is the §7.8.2 / §7.2 envelope shape (`event: error`, `data: { code, message, reason?, requestId }`). WS03's `onRequestAuthed` emits exactly this.
  - **REM-E2 (App Check, required §13.1.5)** — WS03 **enforces App Check** in the callable/onRequest wrappers, gated on `config.flags.appCheckEnforced`, **default OFF** in dev/emulator/test so the integration + e2e suites pass. WS05 initializes the client provider (not this plan).
  - **REM-E4 (metrics lib ownership)** — WS03 owns `functions/src/lib/logging.ts` + the **metrics-write interface** (the `MetricsSink` contract + `setMetricsSink()` seam + `checkLlmCeiling`/`recordLlmUsage` thin shims that delegate to the sink). **WS14 owns `functions/src/lib/metrics/**`** (`recordLlmUsage`, `checkSpendCeiling`, the price table, `metricsDoc`, `opsLogEvent`) and the daily LLM-cost ceiling wiring on `metrics/{yyyymmdd}` (DEC-T). **There is no overlap on `functions/src/lib/**` files** — WS03 never creates a file under `functions/src/lib/metrics/`.
  - **REM-F1/REM-F3** — operator bootstrap (project/secret/App-Check creation) is NOT this plan's task; tests/CI use the `@chessiant/testkit` emulator harness + fixtures, never live services.
  - **REM-G5 (conventions)** — TDD per task; Conventional Commits.
- **Conventions:** TDD per task (write failing test → run fails → minimal impl → run passes → commit). Conventional Commits. Branch per plan: `feat/ws03-backend-fn-infra`; integrate to `main` after Wave 1. Each task = one independently testable deliverable. An agent NEVER edits files outside this plan's ownership; a missing shared symbol is added to `@chessiant/shared` in WS01 (the §13.2.2 config types and `LlmUsageRecord` are WS01 `addedTypes`), never invented here.
- **Ownership row (this plan, reconciled to REMEDIATIONS):** WS03 Backend Function Infra owns and is the sole writer of:
  - `functions/src/lib/**` **except `functions/src/lib/metrics/**`** (REM-E4) — i.e. the callable/onRequest wrappers, `auth`/`verifyBearer`, `errors`/`ErrorEnvelope` mapping, `requestId`, `logging.ts` (structured logger), `validate`, `rateLimit`, `idempotency`, `llmCeiling.ts` (the **metrics-write interface seam** only — delegates to WS14's sink), `admin`, and the `lib/index.ts` barrel.
  - `functions/src/config/**` (`defaults.ts`, `loader.ts`) and `functions/src/secrets.ts`.
  - `functions/src/index.ts` — the **frozen aggregator** (REM-A1).
  - The Wave-1 **empty stub barrels** `functions/src/auth/index.ts`, `functions/src/content/index.ts`, `functions/src/play/index.ts`, `functions/src/analysis/index.ts`, `functions/src/tutor/index.ts`, `functions/src/learning/index.ts`, `functions/src/ops/index.ts` (each `export {}`). After Wave 1 these belong to their domain plans (WS06/WS07/WS08×2/WS09/WS10/WS14); WS03 only seeds the stubs.
  - `functions/package.json`, `functions/tsconfig.json`, and `functions/vitest.config.ts` (the single owner of the functions package manifest + TS/test config — resolves the WS02↔WS03 collision; WS02 consumes these and only adds its own `functions/src/data/**` deps via a coordinated entry, see Task 0).

  **NOT owned by WS03:** `functions/src/lib/metrics/**` (WS14, REM-E4); `functions/src/data/**` (WS02); the per-domain function folders (`functions/src/auth/**` except the stub seed, `.../content/**`, `.../play/**`, `.../analysis/**`, `.../tutor/**`, `.../learning/**`, `.../ops/**`) — WS06–WS10/WS14 own those and consume the wrapper/helpers from `functions/src/lib` and fill their own barrel.
- **Naming & contract rules:** Endpoint names are exactly the DEC-Q set. Rate-limit bucket names are exactly the §7.12 set. `ErrorCode`, `ErrorEnvelope`, and the status mapping are exactly §7.2 (sourced from `@chessiant/shared`; `RESOURCE_EXHAUSTED`, never `RATE_LIMITED`). Firestore Ops paths are exactly Appendix-A: `rateLimits/{uid__bucket}`, `idempotencyKeys/{uid__key}`, `llmUsage/{yyyymmdd}`, `metrics/{yyyymmdd}` (the last two are written by WS14's sink, not directly here). All timestamps at the callable boundary are ISO-8601 UTC strings; Firestore `Timestamp` only inside Firestore. Ops doc types (`RateLimitDoc`, `IdempotencyDoc`, `LlmUsageDay`, `MetricsDay`) are **imported from `@chessiant/shared`** — never redeclared locally.
- **Validation order (§13.1.4, every handler):** (0) App Check gate (if `flags.appCheckEnforced`) → (1) authn → (2) rate limit (§13.13 step 1, immediately after authn for cheap flood rejection) → (3) Zod schema parse → (4) authz (ownership) → (5) semantic/chess validation → (6) business logic. Steps 0–3 are applied by the wrapper; steps 4–6 run inside the domain handler.
- **Canonical wrapper contract (frozen here; resolves the WS06/07/08/09/10 divergence — stress deps finding):** WS03 publishes ONE wrapper, `callable<Req,Res>(spec)`, with handler signature `(data: Req, ctx: HandlerCtx) => Promise<Res>` and `ctx = { uid, email, token, reqId, requestId, log, db, raw }`. WS03 also exports the aliases `defineCallable = wrapCallable = onCallV2 = onCallAuthed = callable` and the `appError(code, message, opts)` factory so every domain plan's hedged import name and `(data,ctx)`/`(req,ctx)` usage compiles against the same implementation. `bucket` is the canonical rate-limit field name (alias `rateBucket` accepted in the spec). `verifyBearer(req)` takes the Express request and returns `{ uid, email, token }` for onRequest/SSE consumers.
- **Definition of Done (whole app, this plan contributes to):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green; `firebase deploy` config validated. This plan's own DoD: every helper has unit tests; the wrapper has emulator integration tests proving the full §13.1.4 pipeline (App Check gate, auth, rate limit, validate, idempotency, ceiling seam, envelope); `index.ts` compiles standalone against the six empty stub barrels with the frozen aggregator in place.

## File Structure

Every path below is within this plan's ownership (per the reconciled ownership row above).

| File | Responsibility |
|---|---|
| `functions/src/lib/errors.ts` | `AppError` class, `appError(...)` factory, `ERROR_STATUS_MAP`, `toHttpsError(err, requestId)`, `makeEnvelope(...)` over the `@chessiant/shared` §7.2 `ErrorCode`/`ErrorEnvelope`. |
| `functions/src/lib/requestId.ts` | `newRequestId()` (`req_` + base36); `withRequestId(base)` context helper. |
| `functions/src/lib/logging.ts` | `createLogger(base)` wrapping `firebase-functions/logger`; mandatory-field JSON lines; PII redaction (§13.3.1). (REM-E4: WS03 owns `logging.ts`.) |
| `functions/src/lib/auth.ts` | `requireAuth(request)`, `assertOwner(uid, resourceUid)`, `verifyBearer(req)` (§6.5/§7.3); App Check helper `assertAppCheck(request, enforced)`. |
| `functions/src/lib/validate.ts` | `validate(schema, data)` Zod parse → `AppError('INVALID_ARGUMENT', field)` (§7.3). |
| `functions/src/lib/rateLimit.ts` | `rateLimit(uid, bucket)` fixed-window token-bucket transaction (§13.13.1 / DEC-T); consumes `limitFor` (Task 6) and the `@chessiant/shared` `RateLimitDoc`. |
| `functions/src/lib/idempotency.ts` | `idempotent(uid, key, fn)` store/replay in `idempotencyKeys/{uid__key}` (§13.13.3 / DEC-T) over the `@chessiant/shared` `IdempotencyDoc`. |
| `functions/src/lib/llmCeiling.ts` | **Metrics-write interface seam only (REM-E4):** the `MetricsSink` contract, the no-op default sink, `setMetricsSink(sink)` (called by WS14 at boot), and `checkLlmCeiling()` / `recordLlmUsage(record)` thin shims that delegate to the registered sink. Contains NO price table, NO direct `metrics/{yyyymmdd}` write — those live in WS14's `functions/src/lib/metrics/**`. |
| `functions/src/lib/wrapper.ts` | `callable(spec)` (+ aliases `defineCallable`/`wrapCallable`/`onCallV2`/`onCallAuthed`) and `onRequestAuthed(spec)` factories composing the full §13.1.4 pipeline; `runCallablePipeline` (pure, unit-testable); `resolveCors`, `sseFrame`. |
| `functions/src/lib/admin.ts` | Lazy `getDb()`/`getAuthAdmin()` singletons over `firebase-admin` so emulator tests and prod share one init path. |
| `functions/src/lib/index.ts` | Re-export of all WS03 `lib/*` symbols for domain plans to import from `functions/src/lib`. |
| `functions/src/config/defaults.ts` | Compiled `AppConfig` defaults (§13.2.2) so the system boots without `config/app`. |
| `functions/src/config/loader.ts` | `getConfig()` with 60 s in-instance cache + `limitFor(bucket)` resolver + `BUCKET_DEFAULTS` (§7.12 / §13.2.2). |
| `functions/src/secrets.ts` | `defineSecret` bindings: `ANTHROPIC_API_KEY_UPPER`, `ANTHROPIC_API_KEY_CHEAP`, `ENGINE_API_KEY_PRIMARY` (§13.1.3). |
| `functions/src/index.ts` | The **frozen aggregator** (REM-A1): admin init + `export * from './auth' \| './content' \| './play' \| './analysis' \| './tutor' \| './learning' \| './ops'`. |
| `functions/src/{auth,content,play,analysis,tutor,learning,ops}/index.ts` | **Wave-1 empty stub barrels** (`export {}`), one per domain (REM-A1), so the aggregator typechecks before Wave 2/4 fills them. |
| `functions/package.json`, `functions/tsconfig.json`, `functions/vitest.config.ts` | The single-owned functions package manifest + TS/test config (Task 0). |

---

### Task 0: Package manifest, TS/test config & testkit wiring

**Files:**
- Create (sole owner): `functions/package.json` (name `@chessiant/functions`; deps `firebase-admin`, `firebase-functions`, `zod`, `@chessiant/shared`; devDeps `@chessiant/testkit`, `vitest`, `typescript`, `firebase-tools`; scripts `typecheck`, `test`, `test:emulator`)
- Create (sole owner): `functions/tsconfig.json` (extends `tsconfig.base.json`)
- Create (sole owner): `functions/vitest.config.ts`
- Create: `functions/src/lib/admin.ts`
- Test: `functions/test/lib/admin.test.ts`

**Interfaces:**
- Consumes: WS01's `tsconfig.base.json` and the `@chessiant/testkit` emulator harness (`startEmulators`, `clearFirestore`, `seedUser`, `testDb` — REM-B2). This plan does NOT create its own emulator helper.
- Produces:
  - `functions/src/lib/admin.ts`: `getDb(): FirebaseFirestore.Firestore`, `getAuthAdmin(): import('firebase-admin/auth').Auth`, and a re-export `db = getDb()` lazy accessor used by domain handlers' ctx.
  - The single functions package manifest + TS/test config (resolves the WS02↔WS03 duplicate-manifest collision: WS03 owns these; WS02 adds `ts-fsrs` and any `functions/src/data/**` dep via a coordinated single PR entry, never a parallel re-create).

> **Coordination note (resolves followability finding):** Both WS02 and WS03 previously created `functions/package.json` + `functions/vitest.config.ts`. Per the reconciled ownership row, **WS03 is the sole owner**. WS02 consumes them and contributes its `ts-fsrs` dependency by handing WS03 the line to add (or WS01 scaffolds the bare manifest in Wave 0 and WS03 fills deps/scripts). The `@chessiant/testkit` harness is the single emulator helper — neither plan writes a local `emulator.ts`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/admin.test.ts
import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { startEmulators, clearFirestore, seedUser, testDb } from '@chessiant/testkit';
import { getDb } from '../../src/lib/admin';

describe('admin singleton against the testkit emulator', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); });

  it('getDb() reads a seeded user doc against the emulator', async () => {
    await seedUser('u1', { displayName: 'Cadet' });
    const snap = await getDb().doc('users/u1').get();
    expect(snap.exists).toBe(true);
    expect(snap.data()?.displayName).toBe('Cadet');
  });

  it('getDb() returns the same Firestore instance as the harness testDb()', async () => {
    await seedUser('u2', { displayName: 'Pilot' });
    const a = await getDb().doc('users/u2').get();
    const b = await testDb().doc('users/u2').get();
    expect(a.data()).toEqual(b.data());
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/admin.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/admin'` (or `@chessiant/testkit` not resolvable until deps are added).

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/admin.ts
import { initializeApp, getApps, type App } from 'firebase-admin/app';
import { getFirestore } from 'firebase-admin/firestore';
import { getAuth } from 'firebase-admin/auth';

let app: App | undefined;
function ensureApp(): App {
  if (!app) app = getApps().length ? getApps()[0]! : initializeApp();
  return app;
}
export function getDb() { return getFirestore(ensureApp()); }
export function getAuthAdmin() { return getAuth(ensureApp()); }
```

```jsonc
// functions/package.json
{
  "name": "@chessiant/functions",
  "private": true,
  "type": "module",
  "engines": { "node": "20" },
  "main": "lib/index.js",
  "scripts": {
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "test:emulator": "firebase emulators:exec --only firestore,auth \"vitest run\""
  },
  "dependencies": {
    "firebase-admin": "^12",
    "firebase-functions": "^5",
    "zod": "^3",
    "@chessiant/shared": "workspace:*"
  },
  "devDependencies": {
    "@chessiant/testkit": "workspace:*",
    "firebase-tools": "^13",
    "typescript": "^5",
    "vitest": "^2"
  }
}
```

```jsonc
// functions/tsconfig.json
{ "extends": "../tsconfig.base.json", "compilerOptions": { "outDir": "lib", "rootDir": "src" }, "include": ["src", "test"] }
```

```ts
// functions/vitest.config.ts
import { defineConfig } from 'vitest/config';
export default defineConfig({
  test: { environment: 'node', include: ['test/**/*.test.ts'], hookTimeout: 30000, testTimeout: 30000 },
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm run test:emulator -- test/lib/admin.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/package.json functions/tsconfig.json functions/vitest.config.ts functions/src/lib/admin.ts functions/test/lib/admin.test.ts
git commit -m "chore(functions): own package manifest + TS/test config + admin singleton over testkit harness"
```

---

### Task 1: Error envelope, codes & HttpsError mapping (§7.2, REM-C1)

**Files:**
- Create: `functions/src/lib/errors.ts`
- Test: `functions/test/lib/errors.test.ts`

**Interfaces:**
- Consumes: `ErrorCode`, `ErrorEnvelope` from `@chessiant/shared` (WS01, **PRD §7.2 verbatim, REM-C1**). Exact shapes (authored in WS01, NOT redefined here):
  - `type ErrorCode = 'UNAUTHENTICATED' | 'PERMISSION_DENIED' | 'INVALID_ARGUMENT' | 'NOT_FOUND' | 'ALREADY_EXISTS' | 'FAILED_PRECONDITION' | 'RESOURCE_EXHAUSTED' | 'DEADLINE_EXCEEDED' | 'UNAVAILABLE' | 'INTERNAL'`
  - `interface ErrorEnvelope { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string }`
  - The shared package uses `RESOURCE_EXHAUSTED` (not `RATE_LIMITED`) — this is the rate-limit/ceiling code throughout WS03 (REM-C1).
- Produces:
  - `class AppError extends Error { constructor(code: ErrorCode, message: string, opts?: { field?: string; reason?: string; retryAfterMs?: number; cause?: unknown }); readonly code: ErrorCode; readonly field?: string; readonly reason?: string; readonly retryAfterMs?: number }`
  - `function appError(code: ErrorCode, message: string, opts?): AppError` — the factory every domain plan imports (`appError` per WS07's `Consumes`).
  - `const ERROR_STATUS_MAP: Record<ErrorCode, { status: import('firebase-functions/v2/https').FunctionsErrorCode; retryable: boolean }>`
  - `function makeEnvelope(err: AppError, requestId: string): ErrorEnvelope`
  - `function toHttpsError(err: unknown, requestId: string): import('firebase-functions/v2/https').HttpsError`

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/errors.test.ts
import { describe, it, expect } from 'vitest';
import { AppError, appError, ERROR_STATUS_MAP, makeEnvelope, toHttpsError } from '../../src/lib/errors';

describe('errors', () => {
  it('maps every §7.2 ErrorCode to the HttpsError status and retryable flag', () => {
    expect(ERROR_STATUS_MAP.UNAUTHENTICATED).toEqual({ status: 'unauthenticated', retryable: false });
    expect(ERROR_STATUS_MAP.PERMISSION_DENIED).toEqual({ status: 'permission-denied', retryable: false });
    expect(ERROR_STATUS_MAP.INVALID_ARGUMENT).toEqual({ status: 'invalid-argument', retryable: false });
    expect(ERROR_STATUS_MAP.NOT_FOUND).toEqual({ status: 'not-found', retryable: false });
    expect(ERROR_STATUS_MAP.ALREADY_EXISTS).toEqual({ status: 'already-exists', retryable: false });
    expect(ERROR_STATUS_MAP.FAILED_PRECONDITION).toEqual({ status: 'failed-precondition', retryable: false });
    expect(ERROR_STATUS_MAP.RESOURCE_EXHAUSTED).toEqual({ status: 'resource-exhausted', retryable: true });
    expect(ERROR_STATUS_MAP.DEADLINE_EXCEEDED).toEqual({ status: 'deadline-exceeded', retryable: true });
    expect(ERROR_STATUS_MAP.UNAVAILABLE).toEqual({ status: 'unavailable', retryable: true });
    expect(ERROR_STATUS_MAP.INTERNAL).toEqual({ status: 'internal', retryable: false });
  });

  it('appError() builds an AppError carrying code/field', () => {
    const e = appError('INVALID_ARGUMENT', 'fen: invalid FEN string.', { field: 'fen' });
    expect(e).toBeInstanceOf(AppError);
    expect(e.code).toBe('INVALID_ARGUMENT');
    expect(e.field).toBe('fen');
  });

  it('makeEnvelope produces the canonical §7.2 ErrorEnvelope', () => {
    const err = new AppError('INVALID_ARGUMENT', 'fen: invalid FEN string.', { field: 'fen' });
    expect(makeEnvelope(err, 'req_abc')).toEqual({
      code: 'INVALID_ARGUMENT', message: 'fen: invalid FEN string.',
      field: 'fen', retryable: false, requestId: 'req_abc',
    });
  });

  it('includes retryAfterMs for RESOURCE_EXHAUSTED and marks retryable', () => {
    const err = new AppError('RESOURCE_EXHAUSTED', 'rate_limited', { retryAfterMs: 5000 });
    const env = makeEnvelope(err, 'req_x');
    expect(env.retryable).toBe(true);
    expect(env.retryAfterMs).toBe(5000);
  });

  it('toHttpsError wraps an AppError with envelope in details', () => {
    const he = toHttpsError(new AppError('NOT_FOUND', 'gone'), 'req_1');
    expect(he.code).toBe('not-found');
    expect((he.details as any).code).toBe('NOT_FOUND');
    expect((he.details as any).requestId).toBe('req_1');
  });

  it('toHttpsError maps an unknown error to INTERNAL', () => {
    const he = toHttpsError(new Error('boom'), 'req_2');
    expect(he.code).toBe('internal');
    expect((he.details as any).code).toBe('INTERNAL');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/errors.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/errors'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/errors.ts
import { HttpsError, type FunctionsErrorCode } from 'firebase-functions/v2/https';
import type { ErrorCode, ErrorEnvelope } from '@chessiant/shared';

export const ERROR_STATUS_MAP: Record<ErrorCode, { status: FunctionsErrorCode; retryable: boolean }> = {
  UNAUTHENTICATED:     { status: 'unauthenticated',     retryable: false },
  PERMISSION_DENIED:   { status: 'permission-denied',   retryable: false },
  INVALID_ARGUMENT:    { status: 'invalid-argument',    retryable: false },
  NOT_FOUND:           { status: 'not-found',           retryable: false },
  ALREADY_EXISTS:      { status: 'already-exists',      retryable: false },
  FAILED_PRECONDITION: { status: 'failed-precondition', retryable: false },
  RESOURCE_EXHAUSTED:  { status: 'resource-exhausted',  retryable: true  },
  DEADLINE_EXCEEDED:   { status: 'deadline-exceeded',   retryable: true  },
  UNAVAILABLE:         { status: 'unavailable',         retryable: true  },
  INTERNAL:            { status: 'internal',            retryable: false },
};

export class AppError extends Error {
  readonly code: ErrorCode;
  readonly field?: string;
  readonly reason?: string;
  readonly retryAfterMs?: number;
  constructor(code: ErrorCode, message: string,
              opts: { field?: string; reason?: string; retryAfterMs?: number; cause?: unknown } = {}) {
    super(message, { cause: opts.cause });
    this.name = 'AppError';
    this.code = code;
    this.field = opts.field;
    this.reason = opts.reason;
    this.retryAfterMs = opts.retryAfterMs;
  }
}

/** Factory every domain plan imports (WS07 `appError`, etc.). */
export function appError(code: ErrorCode, message: string,
  opts?: { field?: string; reason?: string; retryAfterMs?: number; cause?: unknown }): AppError {
  return new AppError(code, message, opts);
}

export function makeEnvelope(err: AppError, requestId: string): ErrorEnvelope {
  const env: ErrorEnvelope = {
    code: err.code,
    message: err.message,
    retryable: ERROR_STATUS_MAP[err.code].retryable,
    requestId,
  };
  if (err.field !== undefined) env.field = err.field;
  if (err.reason !== undefined) env.reason = err.reason;
  if (err.retryAfterMs !== undefined) env.retryAfterMs = err.retryAfterMs;
  return env;
}

export function toHttpsError(err: unknown, requestId: string): HttpsError {
  const appErr = err instanceof AppError ? err : new AppError('INTERNAL', 'Unexpected server error.', { cause: err });
  const { status } = ERROR_STATUS_MAP[appErr.code];
  return new HttpsError(status, appErr.message, makeEnvelope(appErr, requestId));
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/lib/errors.test.ts`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/errors.ts functions/test/lib/errors.test.ts
git commit -m "feat(functions): §7.2 ErrorEnvelope, AppError/appError and HttpsError mapping"
```

---

### Task 2: Request IDs (§7.3 withRequestId)

**Files:**
- Create: `functions/src/lib/requestId.ts`
- Test: `functions/test/lib/requestId.test.ts`

**Interfaces:**
- Consumes: nothing.
- Produces: `function newRequestId(): string` (returns `req_` + 12 base36 chars); `function withRequestId<T extends object>(base: T): T & { reqId: string }` (attaches a fresh `reqId`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/requestId.test.ts
import { describe, it, expect } from 'vitest';
import { newRequestId, withRequestId } from '../../src/lib/requestId';

describe('newRequestId', () => {
  it('starts with req_ and is reasonably long', () => {
    expect(newRequestId()).toMatch(/^req_[0-9a-z]{8,}$/);
  });
  it('is unique across calls', () => {
    const ids = new Set(Array.from({ length: 1000 }, () => newRequestId()));
    expect(ids.size).toBe(1000);
  });
});

describe('withRequestId', () => {
  it('attaches a fresh reqId to the base context', () => {
    const ctx = withRequestId({ fn: 'demoFn' });
    expect(ctx.fn).toBe('demoFn');
    expect(ctx.reqId).toMatch(/^req_/);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/requestId.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/requestId'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/requestId.ts
import { randomBytes } from 'node:crypto';

export function newRequestId(): string {
  return 'req_' + randomBytes(9).toString('base64url').replace(/[^0-9a-z]/gi, '').toLowerCase().slice(0, 12);
}

export function withRequestId<T extends object>(base: T): T & { reqId: string } {
  return { ...base, reqId: newRequestId() };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/lib/requestId.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/requestId.ts functions/test/lib/requestId.test.ts
git commit -m "feat(functions): request-id generator + withRequestId context helper"
```

---

### Task 3: Structured logger with PII redaction (§13.3.1, REM-E4 `logging.ts`)

**Files:**
- Create: `functions/src/lib/logging.ts`
- Test: `functions/test/lib/logging.test.ts`

> **Note (REM-E4):** the structured logger file is named `logging.ts` (WS03-owned). This is the metrics-adjacent logging WS03 owns; the metrics **aggregation** lib (`functions/src/lib/metrics/**`) is WS14's.

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `interface LogBase { reqId: string; uid?: string; fn: string; env: string }`
  - `function createLogger(base: LogBase): { info(event: string, fields?: Record<string, unknown>): void; warn(...): void; error(...): void; debug(...): void }`
  - `const PII_KEYS: readonly string[]` (stripped from every payload: `email`, `displayName`, `photoURL`, `password`, `idToken`, `prompt`, `completion`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/logging.test.ts
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import * as fnLogger from 'firebase-functions/logger';
import { createLogger } from '../../src/lib/logging';

describe('createLogger', () => {
  let infoSpy: any;
  beforeEach(() => { infoSpy = vi.spyOn(fnLogger, 'info').mockImplementation(() => {}); });
  afterEach(() => { vi.restoreAllMocks(); });

  it('emits the event plus mandatory base fields', () => {
    const log = createLogger({ reqId: 'req_1', uid: 'u1', fn: 'learningGradeMove', env: 'test' });
    log.info('drill.move.graded', { conceptId: 'fork', status: 'solved' });
    expect(infoSpy).toHaveBeenCalledWith('drill.move.graded', expect.objectContaining({
      reqId: 'req_1', uid: 'u1', fn: 'learningGradeMove', env: 'test',
      conceptId: 'fork', status: 'solved',
    }));
  });

  it('redacts PII fields from the payload', () => {
    const log = createLogger({ reqId: 'req_2', fn: 'profileGet', env: 'test' });
    log.info('profile.read', { email: 'a@b.com', displayName: 'Bob', conceptId: 'pin' });
    const payload = infoSpy.mock.calls[0][1];
    expect(payload.email).toBeUndefined();
    expect(payload.displayName).toBeUndefined();
    expect(payload.conceptId).toBe('pin');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/logging.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/logging'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/logging.ts
import * as logger from 'firebase-functions/logger';

export interface LogBase { reqId: string; uid?: string; fn: string; env: string }

export const PII_KEYS = ['email', 'displayName', 'photoURL', 'password', 'idToken', 'prompt', 'completion'] as const;

function redact(fields: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(fields)) {
    if ((PII_KEYS as readonly string[]).includes(k)) continue;
    out[k] = v;
  }
  return out;
}

export function createLogger(base: LogBase) {
  const emit = (level: 'info' | 'warn' | 'error' | 'debug') =>
    (event: string, fields: Record<string, unknown> = {}) =>
      logger[level](event, { ...base, ...redact(fields) });
  return { info: emit('info'), warn: emit('warn'), error: emit('error'), debug: emit('debug') };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/lib/logging.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/logging.ts functions/test/lib/logging.test.ts
git commit -m "feat(functions): structured logger (logging.ts) with mandatory fields + PII redaction"
```

---

### Task 4: Zod validate helper (§7.3 / §13.1.4)

**Files:**
- Create: `functions/src/lib/validate.ts`
- Test: `functions/test/lib/validate.test.ts`

**Interfaces:**
- Consumes: `AppError` from `functions/src/lib/errors.ts` (Task 1); `zod`.
- Produces: `function validate<T>(schema: import('zod').ZodType<T>, data: unknown): T` — on parse failure throws `AppError('INVALID_ARGUMENT', '<path>: <message>', { field: '<path>' })` where `<path>` is the first failing issue's dotted path (empty path → no `field`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/validate.test.ts
import { describe, it, expect } from 'vitest';
import { z } from 'zod';
import { validate } from '../../src/lib/validate';
import { AppError } from '../../src/lib/errors';

const Schema = z.object({ fen: z.string().min(15), limit: z.number().int().min(1).max(20) });

describe('validate', () => {
  it('returns the parsed value on success', () => {
    const v = validate(Schema, { fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w', limit: 5 });
    expect(v.limit).toBe(5);
  });
  it('throws INVALID_ARGUMENT with field = first failing path', () => {
    try {
      validate(Schema, { fen: 'short', limit: 5 });
      throw new Error('should have thrown');
    } catch (e) {
      expect(e).toBeInstanceOf(AppError);
      expect((e as AppError).code).toBe('INVALID_ARGUMENT');
      expect((e as AppError).field).toBe('fen');
      expect((e as AppError).message).toContain('fen');
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/validate.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/validate'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/validate.ts
import type { ZodType } from 'zod';
import { AppError } from './errors';

export function validate<T>(schema: ZodType<T>, data: unknown): T {
  const result = schema.safeParse(data);
  if (result.success) return result.data;
  const issue = result.error.issues[0]!;
  const field = issue.path.length ? issue.path.join('.') : undefined;
  const message = field ? `${field}: ${issue.message}` : issue.message;
  throw new AppError('INVALID_ARGUMENT', message, field ? { field } : {});
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/lib/validate.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/validate.ts functions/test/lib/validate.test.ts
git commit -m "feat(functions): zod validate helper mapping to INVALID_ARGUMENT"
```

---

### Task 5: Auth helpers — requireAuth, assertOwner, verifyBearer, assertAppCheck (§7.3 / §6.5 / §13.1.5, REM-E2)

**Files:**
- Create: `functions/src/lib/auth.ts`
- Test: `functions/test/lib/auth.test.ts`
- Test: `functions/test/lib/auth.verifyBearer.test.ts`

**Interfaces:**
- Consumes: `AppError` (Task 1); `getAuthAdmin` (Task 0, `functions/src/lib/admin.ts`); `firebase-functions/v2/https` `CallableRequest`; `express` `Request`.
- Produces:
  - `interface AuthContext { uid: string; email: string | null; token: import('firebase-admin/auth').DecodedIdToken }`
  - `function requireAuth(request: { auth?: { uid: string; token?: import('firebase-admin/auth').DecodedIdToken } | null }): AuthContext` — returns `{ uid, email, token }` (so WS06's `profileGet` can read `ctx.token`/`ctx.email`, resolving the stress deps finding); throws `AppError('UNAUTHENTICATED', 'Mission control needs you signed in.', { reason: 'missing_bearer' })` when absent.
  - `function assertOwner(uid: string, resourceUid: string): void` — throws `AppError('PERMISSION_DENIED', ...)` on mismatch.
  - `async function verifyBearer(req: { headers: { authorization?: string } }): Promise<AuthContext>` — extracts `Authorization: Bearer <idToken>` **from the Express request** (so WS09's `tutorStreamLesson` and WS14's `moveLatencyBeacon` call `verifyBearer(req)` directly — resolving the stress deps finding), verifies via `getAuthAdmin().verifyIdToken(token, true)`; maps failures to `AppError('UNAUTHENTICATED', ..., { reason })` where `reason ∈ {'missing_bearer','invalid_token','token_expired','token_revoked'}` (§7.2).
  - `function assertAppCheck(request: { app?: unknown }, enforced: boolean): void` — when `enforced` and `request.app` (the verified App Check token) is absent, throws `AppError('PERMISSION_DENIED', 'App verification failed.', { reason: 'app_check_failed' })`; otherwise no-op (REM-E2: default OFF in dev/emulator/test via `flags.appCheckEnforced`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/auth.test.ts
import { describe, it, expect } from 'vitest';
import { requireAuth, assertOwner, assertAppCheck } from '../../src/lib/auth';
import { AppError } from '../../src/lib/errors';

describe('requireAuth', () => {
  it('returns {uid,email,token} when auth present', () => {
    const ctx = requireAuth({ auth: { uid: 'u1', token: { email: 'a@b.com' } as any } });
    expect(ctx.uid).toBe('u1');
    expect(ctx.email).toBe('a@b.com');
    expect(ctx.token).toBeDefined();
  });
  it('throws UNAUTHENTICATED when auth absent', () => {
    try { requireAuth({ auth: null }); throw new Error('no throw'); }
    catch (e) {
      expect((e as AppError).code).toBe('UNAUTHENTICATED');
      expect((e as AppError).reason).toBe('missing_bearer');
    }
  });
});

describe('assertOwner', () => {
  it('passes when uids match', () => { expect(() => assertOwner('u1', 'u1')).not.toThrow(); });
  it('throws PERMISSION_DENIED on mismatch', () => {
    try { assertOwner('u1', 'u2'); throw new Error('no throw'); }
    catch (e) { expect((e as AppError).code).toBe('PERMISSION_DENIED'); }
  });
});

describe('assertAppCheck (REM-E2)', () => {
  it('no-ops when enforcement is off', () => {
    expect(() => assertAppCheck({}, false)).not.toThrow();
  });
  it('passes when enforced and an App Check token is present', () => {
    expect(() => assertAppCheck({ app: { appId: 'x' } }, true)).not.toThrow();
  });
  it('throws PERMISSION_DENIED when enforced and the token is missing', () => {
    try { assertAppCheck({}, true); throw new Error('no throw'); }
    catch (e) {
      expect((e as AppError).code).toBe('PERMISSION_DENIED');
      expect((e as AppError).reason).toBe('app_check_failed');
    }
  });
});
```

```ts
// functions/test/lib/auth.verifyBearer.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';
import * as admin from '../../src/lib/admin';
import { verifyBearer } from '../../src/lib/auth';

describe('verifyBearer(req)', () => {
  beforeEach(() => vi.restoreAllMocks());
  it('returns {uid,email,token} for a valid token, extracting the header from req', async () => {
    vi.spyOn(admin, 'getAuthAdmin').mockReturnValue({
      verifyIdToken: async () => ({ uid: 'u9', email: 'n@b.com' }),
    } as any);
    const ctx = await verifyBearer({ headers: { authorization: 'Bearer abc.def.ghi' } });
    expect(ctx).toMatchObject({ uid: 'u9', email: 'n@b.com' });
    expect(ctx.token).toBeDefined();
  });
  it('throws UNAUTHENTICATED with missing_bearer when header absent', async () => {
    await expect(verifyBearer({ headers: {} })).rejects.toMatchObject({ code: 'UNAUTHENTICATED', reason: 'missing_bearer' });
  });
  it('maps expired token to token_expired', async () => {
    vi.spyOn(admin, 'getAuthAdmin').mockReturnValue({
      verifyIdToken: async () => { const e: any = new Error('expired'); e.code = 'auth/id-token-expired'; throw e; },
    } as any);
    await expect(verifyBearer({ headers: { authorization: 'Bearer x' } }))
      .rejects.toMatchObject({ code: 'UNAUTHENTICATED', reason: 'token_expired' });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/auth.test.ts test/lib/auth.verifyBearer.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/auth'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/auth.ts
import type { DecodedIdToken } from 'firebase-admin/auth';
import { AppError } from './errors';
import { getAuthAdmin } from './admin';

export interface AuthContext { uid: string; email: string | null; token: DecodedIdToken }

export function requireAuth(
  request: { auth?: { uid: string; token?: DecodedIdToken } | null },
): AuthContext {
  if (!request.auth?.uid) {
    throw new AppError('UNAUTHENTICATED', 'Mission control needs you signed in.', { reason: 'missing_bearer' });
  }
  const token = (request.auth.token ?? {}) as DecodedIdToken;
  return { uid: request.auth.uid, email: (token.email as string | undefined) ?? null, token };
}

export function assertOwner(uid: string, resourceUid: string): void {
  if (uid !== resourceUid) {
    throw new AppError('PERMISSION_DENIED', 'You can only access your own data.');
  }
}

export function assertAppCheck(request: { app?: unknown }, enforced: boolean): void {
  if (enforced && !request.app) {
    throw new AppError('PERMISSION_DENIED', 'App verification failed.', { reason: 'app_check_failed' });
  }
}

const FIREBASE_AUTH_REASON: Record<string, string> = {
  'auth/id-token-expired': 'token_expired',
  'auth/id-token-revoked': 'token_revoked',
  'auth/argument-error': 'invalid_token',
};

export async function verifyBearer(req: { headers: { authorization?: string } }): Promise<AuthContext> {
  const match = /^Bearer (.+)$/.exec(req.headers.authorization ?? '');
  if (!match) {
    throw new AppError('UNAUTHENTICATED', 'Mission control needs you signed in.', { reason: 'missing_bearer' });
  }
  try {
    const decoded = await getAuthAdmin().verifyIdToken(match[1]!, true);
    return { uid: decoded.uid, email: (decoded.email as string | undefined) ?? null, token: decoded };
  } catch (e) {
    const code = (e as { code?: string }).code ?? '';
    const reason = FIREBASE_AUTH_REASON[code] ?? 'invalid_token';
    throw new AppError('UNAUTHENTICATED', 'Your session has expired — sign in again.', { reason, cause: e });
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/lib/auth.test.ts test/lib/auth.verifyBearer.test.ts`
Expected: PASS (10 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/auth.ts functions/test/lib/auth.test.ts functions/test/lib/auth.verifyBearer.test.ts
git commit -m "feat(functions): requireAuth(AuthContext), assertOwner, verifyBearer(req), assertAppCheck (REM-E2)"
```

---

### Task 6: App config defaults & 60s-cached loader (§13.2.2)

**Files:**
- Create: `functions/src/config/defaults.ts`
- Create: `functions/src/config/loader.ts`
- Test: `functions/test/config/loader.test.ts`

**Interfaces:**
- Consumes: `getDb` (Task 0). The `AppConfig`/`LLMTierConfig`/`MoveProviderConfig`/`FeatureFlags` types come from `@chessiant/shared` (WS01, §13.2.2 `addedTypes`). **These are not currently in WS01's enumerated exports — they are §13.2.2 `addedTypes` and MUST be added to `@chessiant/shared` in WS01 (server-only config types); do NOT define them locally** (resolves the stress deps finding "WS01 never exports AppConfig").
- Produces:
  - `const DEFAULT_CONFIG: AppConfig` (compiled defaults; `flags.appCheckEnforced = false` for dev/emulator/test default per REM-E2).
  - `async function getConfig(): Promise<AppConfig>` — reads `config/app`, merges over `DEFAULT_CONFIG`, caches in-instance for 60 000 ms.
  - `function limitFor(bucket: string): { windowLenMs: number; max: number }` — resolves a §7.12 bucket from `config.rateLimits` + the compiled `BUCKET_DEFAULTS` (defined here, re-used by Task 7).
  - `const BUCKET_DEFAULTS: Record<string, { windowLenMs: number; max: number }>` (the exact §7.12 table).
  - `function __resetConfigCache(): void` (test-only cache reset).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/config/loader.test.ts
import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { startEmulators, clearFirestore, testDb } from '@chessiant/testkit';
import { getConfig, limitFor, BUCKET_DEFAULTS, __resetConfigCache } from '../../src/config/loader';
import { DEFAULT_CONFIG } from '../../src/config/defaults';

const HOUR = 3_600_000, DAY = 86_400_000;

describe('config loader', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); __resetConfigCache(); });

  it('returns compiled defaults when config/app is missing', async () => {
    const cfg = await getConfig();
    expect(cfg.llm.dailyUsdCeiling).toBe(DEFAULT_CONFIG.llm.dailyUsdCeiling);
    expect(cfg.flags.appCheckEnforced).toBe(false); // REM-E2: OFF by default
  });

  it('merges config/app over defaults', async () => {
    await testDb().doc('config/app').set({ llm: { dailyUsdCeiling: 99 }, updatedAt: Date.now() });
    const cfg = await getConfig();
    expect(cfg.llm.dailyUsdCeiling).toBe(99);
  });

  it('limitFor resolves the canonical §7.12 buckets', () => {
    expect(limitFor('play.persist')).toEqual({ windowLenMs: HOUR, max: 60 });
    expect(limitFor('learning.grade')).toEqual({ windowLenMs: DAY, max: 600 });
    expect(limitFor('tutor.lesson')).toEqual({ windowLenMs: DAY, max: 20 });
    expect(limitFor('profile.delete')).toEqual({ windowLenMs: DAY, max: 3 });
  });

  it('BUCKET_DEFAULTS contains every §7.12 bucket name', () => {
    for (const b of ['play.persist','analysis.rerun','analysis.get','content.puzzles','content.concepts',
      'tutor.lesson','tutor.coach','tutor.grade','learning.session','learning.grade','learning.queue',
      'learning.cards','learning.curriculum','profile.get','profile.settings','profile.delete']) {
      expect(BUCKET_DEFAULTS[b]).toBeDefined();
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm run test:emulator -- test/config/loader.test.ts`
Expected: FAIL — `Cannot find module '../../src/config/loader'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/config/defaults.ts
import type { AppConfig } from '@chessiant/shared';

export const DEFAULT_CONFIG: AppConfig = {
  env: (process.env.APP_ENV as AppConfig['env']) ?? 'dev',
  llm: {
    upper: { provider: 'anthropic', modelId: 'claude-opus-4-8', apiKeyRef: 'ANTHROPIC_API_KEY_UPPER',
             baseUrl: 'https://api.anthropic.com', maxOutputTokens: 4096, temperature: 0.7,
             enablePromptCaching: true, thinking: 'off' },
    cheap: { provider: 'anthropic', modelId: 'claude-haiku-4-5', apiKeyRef: 'ANTHROPIC_API_KEY_CHEAP',
             baseUrl: 'https://api.anthropic.com', maxOutputTokens: 1024, temperature: 0.3,
             enablePromptCaching: true, thinking: 'off' },
    dailyUsdCeiling: 50,
  },
  engine: {
    primary: { adapter: 'chess-api', baseUrl: 'https://chess-api.com/v1', wsUrl: 'wss://chess-api.com/v1',
               apiKeyRef: 'ENGINE_API_KEY_PRIMARY', defaultDepth: 12, maxDepth: 18,
               maxThinkingTimeMs: 100, timeoutMs: 8000 },
    fallback: { adapter: 'stockfish-wasm', build: 'stockfish-18-single', allowMultiThread: false },
    failoverPolicy: { maxPrimaryFailures: 3, cooldownMs: 30000 },
  },
  flags: { learnSurfaceEnabled: true, personalizedCurriculum: true, llmLessonStreaming: true,
           multiPvAnalysis: false, appCheckEnforced: false }, // REM-E2: OFF in dev/emulator/test
  rateLimits: {},
  updatedAt: 0,
};
```

```ts
// functions/src/config/loader.ts
import type { AppConfig } from '@chessiant/shared';
import { getDb } from '../lib/admin';
import { DEFAULT_CONFIG } from './defaults';

const HOUR = 3_600_000, DAY = 86_400_000;

// §7.12 canonical buckets (bucket name → window + max).
export const BUCKET_DEFAULTS: Record<string, { windowLenMs: number; max: number }> = {
  'play.persist':        { windowLenMs: HOUR, max: 60  },
  'analysis.rerun':      { windowLenMs: HOUR, max: 20  },
  'analysis.get':        { windowLenMs: HOUR, max: 300 },
  'content.puzzles':     { windowLenMs: HOUR, max: 200 },
  'content.concepts':    { windowLenMs: HOUR, max: 120 },
  'tutor.lesson':        { windowLenMs: DAY,  max: 20  },
  'tutor.coach':         { windowLenMs: DAY,  max: 60  },
  'tutor.grade':         { windowLenMs: DAY,  max: 100 },
  'learning.session':    { windowLenMs: DAY,  max: 60  },
  'learning.grade':      { windowLenMs: DAY,  max: 600 },
  'learning.queue':      { windowLenMs: HOUR, max: 120 },
  'learning.cards':      { windowLenMs: HOUR, max: 120 },
  'learning.curriculum': { windowLenMs: HOUR, max: 120 },
  'profile.get':         { windowLenMs: HOUR, max: 120 },
  'profile.settings':    { windowLenMs: HOUR, max: 120 },
  'profile.delete':      { windowLenMs: DAY,  max: 3   },
};

let cache: { value: AppConfig; fetchedAt: number } | null = null;
const TTL_MS = 60_000;

export function __resetConfigCache(): void { cache = null; }

function deepMerge<T>(base: T, over: Partial<T>): T {
  const out: any = Array.isArray(base) ? [...(base as any)] : { ...(base as any) };
  for (const [k, v] of Object.entries(over ?? {})) {
    out[k] = v && typeof v === 'object' && !Array.isArray(v) && typeof (base as any)[k] === 'object'
      ? deepMerge((base as any)[k], v as any) : v;
  }
  return out;
}

export async function getConfig(): Promise<AppConfig> {
  const now = Date.now();
  if (cache && now - cache.fetchedAt < TTL_MS) return cache.value;
  let docData: Partial<AppConfig> = {};
  try {
    const snap = await getDb().doc('config/app').get();
    if (snap.exists) docData = snap.data() as Partial<AppConfig>;
  } catch { /* fall back to defaults */ }
  const value = deepMerge(DEFAULT_CONFIG, docData);
  cache = { value, fetchedAt: now };
  return value;
}

export function limitFor(bucket: string): { windowLenMs: number; max: number } {
  const fallback = BUCKET_DEFAULTS[bucket];
  if (!fallback) throw new Error(`unknown rate-limit bucket: ${bucket}`);
  const cfg = cache?.value.rateLimits?.[bucket];
  if (cfg?.perDay) return { windowLenMs: DAY, max: cfg.perDay };
  if (cfg?.perMin) return { windowLenMs: 60_000, max: cfg.perMin };
  return fallback;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm run test:emulator -- test/config/loader.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/config/defaults.ts functions/src/config/loader.ts functions/test/config/loader.test.ts
git commit -m "feat(functions): AppConfig defaults (appCheck off) + 60s cached loader + §7.12 bucket table"
```

---

### Task 7: Rate limiter — fixed-window token bucket (§13.13.1 / DEC-T)

**Files:**
- Create: `functions/src/lib/rateLimit.ts`
- Test: `functions/test/lib/rateLimit.test.ts`

**Interfaces:**
- Consumes: `getDb` (Task 0), `limitFor` (Task 6), `AppError` (Task 1), and the **`RateLimitDoc` type imported from `@chessiant/shared`** (WS01 — `{ windowStart: TimestampLike; count: number }`; do NOT redeclare locally — resolves followability finding). At the Admin-SDK boundary the stored value is a `firebase-admin` `Timestamp`; cast `windowStart` to `Timestamp` where `.toMillis()` is needed.
- Produces: `async function rateLimit(uid: string, bucket: string): Promise<void>` — increments the window count transactionally on `rateLimits/{uid__bucket}`; throws `AppError('RESOURCE_EXHAUSTED', 'rate_limited', { retryAfterMs })` when `count >= max` where `retryAfterMs = (windowStart + windowLen) − now` (DEC-T).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/rateLimit.test.ts
import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { Timestamp } from 'firebase-admin/firestore';
import { startEmulators, clearFirestore, testDb } from '@chessiant/testkit';
import { getConfig, __resetConfigCache } from '../../src/config/loader';
import { rateLimit } from '../../src/lib/rateLimit';
import { AppError } from '../../src/lib/errors';

describe('rateLimit', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); __resetConfigCache(); await getConfig(); });

  it('allows up to max requests then throws RESOURCE_EXHAUSTED', async () => {
    // profile.delete = 3/day
    await rateLimit('u1', 'profile.delete');
    await rateLimit('u1', 'profile.delete');
    await rateLimit('u1', 'profile.delete');
    try { await rateLimit('u1', 'profile.delete'); throw new Error('no throw'); }
    catch (e) {
      expect((e as AppError).code).toBe('RESOURCE_EXHAUSTED');
      expect((e as AppError).retryAfterMs).toBeGreaterThan(0);
    }
  });

  it('counts are per (uid, bucket)', async () => {
    await rateLimit('a', 'profile.delete');
    await rateLimit('a', 'profile.delete');
    await rateLimit('a', 'profile.delete');
    await expect(rateLimit('b', 'profile.delete')).resolves.toBeUndefined();
  });

  it('resets after the window elapses', async () => {
    const ref = testDb().doc('rateLimits/u3__profile.delete');
    await ref.set({ windowStart: Timestamp.fromMillis(Date.now() - 86_400_001), count: 3 });
    await expect(rateLimit('u3', 'profile.delete')).resolves.toBeUndefined();
    const snap = await ref.get();
    expect(snap.data()?.count).toBe(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm run test:emulator -- test/lib/rateLimit.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/rateLimit'`.

- [ ] **Step 3: Write minimal implementation** (algorithm verbatim per §13.13.1 / DEC-T)

```ts
// functions/src/lib/rateLimit.ts
import { Timestamp } from 'firebase-admin/firestore';
import type { RateLimitDoc } from '@chessiant/shared';
import { getDb } from './admin';
import { limitFor } from '../config/loader';
import { AppError } from './errors';

export async function rateLimit(uid: string, bucket: string): Promise<void> {
  const { windowLenMs, max } = limitFor(bucket);
  const ref = getDb().doc(`rateLimits/${uid}__${bucket}`);
  await getDb().runTransaction(async (tx) => {
    const now = Date.now();
    const snap = await tx.get(ref);
    const doc = snap.exists ? (snap.data() as RateLimitDoc) : null;
    const ws = doc ? (doc.windowStart as Timestamp).toMillis() : 0;
    if (!doc || now - ws >= windowLenMs) {
      tx.set(ref, { windowStart: Timestamp.fromMillis(now), count: 1 });
      return;
    }
    if (doc.count >= max) {
      const retryAfterMs = (ws + windowLenMs) - now;
      throw new AppError('RESOURCE_EXHAUSTED', 'rate_limited', { retryAfterMs });
    }
    tx.update(ref, { count: doc.count + 1 });
  });
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm run test:emulator -- test/lib/rateLimit.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/rateLimit.ts functions/test/lib/rateLimit.test.ts
git commit -m "feat(functions): fixed-window token-bucket rate limiter over shared RateLimitDoc (DEC-T)"
```

---

### Task 8: Idempotency — store/replay results (§13.13.3 / DEC-T)

**Files:**
- Create: `functions/src/lib/idempotency.ts`
- Test: `functions/test/lib/idempotency.test.ts`

**Interfaces:**
- Consumes: `getDb` (Task 0) and the **`IdempotencyDoc` type imported from `@chessiant/shared`** (WS01 — `{ result: unknown; createdAt: TimestampLike; ttl: TimestampLike }`; do NOT redeclare). Firestore doc `idempotencyKeys/{uid__key}`.
- Produces: `async function idempotent<T>(uid: string, key: string, fn: () => Promise<T>): Promise<T>` — if a non-expired record exists for `uid__key`, returns its stored `result` WITHOUT running `fn`; otherwise runs `fn`, stores `{ result, createdAt: now, ttl: now+24h }`, and returns the result.

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/idempotency.test.ts
import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { Timestamp } from 'firebase-admin/firestore';
import { startEmulators, clearFirestore, testDb } from '@chessiant/testkit';
import { idempotent } from '../../src/lib/idempotency';

describe('idempotent', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); });

  it('runs fn once and replays the stored result on the second call', async () => {
    let calls = 0;
    const run = () => idempotent('u1', 'k1', async () => { calls++; return { gameId: 'g1', n: calls }; });
    const first = await run();
    const second = await run();
    expect(calls).toBe(1);
    expect(second).toEqual(first);
    expect(second).toEqual({ gameId: 'g1', n: 1 });
  });

  it('stores the record under idempotencyKeys/{uid__key} with a ttl', async () => {
    await idempotent('u2', 'k2', async () => ({ ok: true }));
    const snap = await testDb().doc('idempotencyKeys/u2__k2').get();
    expect(snap.exists).toBe(true);
    expect(snap.data()?.result).toEqual({ ok: true });
    expect(snap.data()?.ttl).toBeInstanceOf(Timestamp);
  });

  it('re-runs fn when the stored record is past ttl', async () => {
    const ref = testDb().doc('idempotencyKeys/u3__k3');
    await ref.set({ result: { stale: true }, createdAt: Timestamp.fromMillis(Date.now() - 90_000_000),
                    ttl: Timestamp.fromMillis(Date.now() - 3_600_000) });
    const out = await idempotent('u3', 'k3', async () => ({ fresh: true }));
    expect(out).toEqual({ fresh: true });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm run test:emulator -- test/lib/idempotency.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/idempotency'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/idempotency.ts
import { Timestamp } from 'firebase-admin/firestore';
import type { IdempotencyDoc } from '@chessiant/shared';
import { getDb } from './admin';

const TTL_MS = 24 * 3_600_000;

export async function idempotent<T>(uid: string, key: string, fn: () => Promise<T>): Promise<T> {
  const ref = getDb().doc(`idempotencyKeys/${uid}__${key}`);
  const now = Date.now();
  const existing = await ref.get();
  if (existing.exists) {
    const doc = existing.data() as IdempotencyDoc;
    if ((doc.ttl as Timestamp).toMillis() > now) return doc.result as T;
  }
  const result = await fn();
  await ref.set({
    result,
    createdAt: Timestamp.fromMillis(now),
    ttl: Timestamp.fromMillis(now + TTL_MS),
  } satisfies IdempotencyDoc);
  return result;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm run test:emulator -- test/lib/idempotency.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/idempotency.ts functions/test/lib/idempotency.test.ts
git commit -m "feat(functions): idempotent store/replay over shared IdempotencyDoc (DEC-T)"
```

---

### Task 9: LLM spend-ceiling metrics-write **interface seam** (§13.13.2 / §13.3.4 / DEC-T, REM-E4)

> **Ownership boundary (REM-E4):** the LLM **spend-ceiling wiring and usage recording** (the price table, the `metrics/{yyyymmdd}` transactional writes, `checkSpendCeiling`, `recordLlmUsage`) are **WS14's** under `functions/src/lib/metrics/**` — WS03 does NOT build them and creates NO file under `functions/src/lib/metrics/`. This task builds ONLY the **metrics-write interface** that the WS03 wrapper and downstream callers depend on, plus a safe no-op default, so the Wave-1 wrapper compiles and runs before WS14's Wave-4 sink exists. WS14 calls `setMetricsSink(realSink)` at Functions boot; WS09 imports `checkLlmCeiling`/`recordLlmUsage` from `functions/src/lib` (these shims delegate to the registered sink). This resolves both the stress deps finding ("duplicate LLM cost/ceiling across two plans") and the REM-E4 "no overlap on `functions/src/lib/**` files" rule: the only WS03 file here is `functions/src/lib/llmCeiling.ts`, which is an interface + delegation shim, never a metrics writer.

**Files:**
- Create: `functions/src/lib/llmCeiling.ts`
- Test: `functions/test/lib/llmCeiling.test.ts`

**Interfaces:**
- Consumes: `AppError` (Task 1), `getConfig` (Task 6). `LlmUsageRecord` type from `@chessiant/shared` (§13.3.4 — WS01 `addedType`).
- Produces:
  - `interface MetricsSink { readDailySpendUsd(): Promise<number>; recordLlmUsage(record: LlmUsageRecord): Promise<void> }` — the contract WS14's `functions/src/lib/metrics/**` implements (its `checkSpendCeiling`/`recordLlmUsage`/`metricsDoc` back this).
  - `function setMetricsSink(sink: MetricsSink): void` — registration seam called by WS14 at boot; default sink is a no-op (`readDailySpendUsd → 0`, `recordLlmUsage → resolve`) so Wave-1 callers run without WS14.
  - `function getMetricsSink(): MetricsSink` (test/inspection accessor).
  - `function utcDayKey(now?: number): string` — `YYYYMMDD` UTC (the canonical day key; mirrors WS14's `yyyymmdd` — kept here for the ceiling-reset retry hint, NOT for writes).
  - `function msToNextUtcMidnight(now?: number): number`.
  - `async function checkLlmCeiling(): Promise<void>` — reads `sink.readDailySpendUsd()`; throws `AppError('RESOURCE_EXHAUSTED', 'Nova is resting — daily transmission budget reached.', { reason: 'llm_ceiling', retryAfterMs: msToNextUtcMidnight() })` when spend `>= config.llm.dailyUsdCeiling` (DEC-T §13.13.2). Used by WS09 before every UPPER-tier call.
  - `async function recordLlmUsage(record: LlmUsageRecord): Promise<void>` — delegates to `sink.recordLlmUsage(record)`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/llmCeiling.test.ts
import { describe, it, expect, beforeAll, beforeEach, vi } from 'vitest';
import { startEmulators, clearFirestore } from '@chessiant/testkit';
import { getConfig, __resetConfigCache } from '../../src/config/loader';
import {
  checkLlmCeiling, recordLlmUsage, setMetricsSink, getMetricsSink,
  utcDayKey, msToNextUtcMidnight, type MetricsSink,
} from '../../src/lib/llmCeiling';
import { AppError } from '../../src/lib/errors';

function fakeSink(spend: number): MetricsSink & { recorded: any[] } {
  const recorded: any[] = [];
  return { recorded, readDailySpendUsd: async () => spend, recordLlmUsage: async (r) => { recorded.push(r); } };
}

describe('llmCeiling metrics-write seam (REM-E4)', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); __resetConfigCache(); await getConfig(); });

  it('utcDayKey is YYYYMMDD (UTC)', () => {
    expect(utcDayKey(Date.UTC(2026, 5, 27, 18, 0, 0))).toBe('20260627');
  });

  it('msToNextUtcMidnight is positive and < 24h', () => {
    expect(msToNextUtcMidnight(Date.UTC(2026, 5, 27, 23, 0, 0))).toBe(3_600_000);
  });

  it('default sink is a no-op so Wave-1 callers never block', async () => {
    await expect(checkLlmCeiling()).resolves.toBeUndefined();
    await expect(recordLlmUsage({ reqId: 'r', uid: 'u', tier: 'cheap', modelId: 'claude-haiku-4-5',
      purpose: 'coachMistake', inputTokens: 0, outputTokens: 0, cacheReadTokens: 0, cacheWriteTokens: 0,
      estimatedUsd: 0, latencyMs: 1, createdAt: Date.now() })).resolves.toBeUndefined();
  });

  it('checkLlmCeiling passes when the registered sink reports spend under the ceiling', async () => {
    setMetricsSink(fakeSink(10));
    await expect(checkLlmCeiling()).resolves.toBeUndefined();
  });

  it('checkLlmCeiling throws RESOURCE_EXHAUSTED at/over the ceiling', async () => {
    setMetricsSink(fakeSink(50)); // DEFAULT_CONFIG.llm.dailyUsdCeiling = 50
    try { await checkLlmCeiling(); throw new Error('no throw'); }
    catch (e) {
      expect((e as AppError).code).toBe('RESOURCE_EXHAUSTED');
      expect((e as AppError).reason).toBe('llm_ceiling');
      expect((e as AppError).retryAfterMs).toBeGreaterThan(0);
    }
  });

  it('recordLlmUsage delegates to the registered sink', async () => {
    const sink = fakeSink(0);
    setMetricsSink(sink);
    await recordLlmUsage({ reqId: 'r1', uid: 'u1', tier: 'upper', modelId: 'claude-opus-4-8',
      purpose: 'lesson', inputTokens: 1000, outputTokens: 200, cacheReadTokens: 0, cacheWriteTokens: 0,
      estimatedUsd: 5, latencyMs: 1200, createdAt: Date.now() });
    expect(sink.recorded).toHaveLength(1);
    expect(sink.recorded[0].estimatedUsd).toBe(5);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm run test:emulator -- test/lib/llmCeiling.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/llmCeiling'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/llmCeiling.ts
// REM-E4: this file is the METRICS-WRITE INTERFACE SEAM only. The real spend
// accounting (price table + metrics/{yyyymmdd} writes) lives in WS14's
// functions/src/lib/metrics/**, registered here via setMetricsSink() at boot.
import type { LlmUsageRecord } from '@chessiant/shared';
import { getConfig } from '../config/loader';
import { AppError } from './errors';

export interface MetricsSink {
  /** today's metrics/{yyyymmdd}.llmSpendUsd (WS14 reads it transactionally). */
  readDailySpendUsd(): Promise<number>;
  /** persist one LLM call (WS14 writes llmUsage/{yyyymmdd} + increments spend). */
  recordLlmUsage(record: LlmUsageRecord): Promise<void>;
}

const NOOP_SINK: MetricsSink = {
  async readDailySpendUsd() { return 0; },
  async recordLlmUsage() { /* no-op until WS14 registers the real sink */ },
};

let sink: MetricsSink = NOOP_SINK;
export function setMetricsSink(s: MetricsSink): void { sink = s; }
export function getMetricsSink(): MetricsSink { return sink; }

export function utcDayKey(now: number = Date.now()): string {
  const d = new Date(now);
  return `${d.getUTCFullYear()}${String(d.getUTCMonth() + 1).padStart(2, '0')}${String(d.getUTCDate()).padStart(2, '0')}`;
}

export function msToNextUtcMidnight(now: number = Date.now()): number {
  const d = new Date(now);
  return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate() + 1, 0, 0, 0, 0) - now;
}

export async function checkLlmCeiling(): Promise<void> {
  const cfg = await getConfig();
  const spend = await sink.readDailySpendUsd();
  if (spend >= cfg.llm.dailyUsdCeiling) {
    throw new AppError('RESOURCE_EXHAUSTED', 'Nova is resting — daily transmission budget reached.',
      { reason: 'llm_ceiling', retryAfterMs: msToNextUtcMidnight() });
  }
}

export async function recordLlmUsage(record: LlmUsageRecord): Promise<void> {
  await sink.recordLlmUsage(record);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm run test:emulator -- test/lib/llmCeiling.test.ts`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/llmCeiling.ts functions/test/lib/llmCeiling.test.ts
git commit -m "feat(functions): LLM ceiling + usage metrics-write interface seam (REM-E4; WS14 supplies the sink)"
```

---

### Task 10: Secret bindings (§13.1.3)

**Files:**
- Create: `functions/src/secrets.ts`
- Test: `functions/test/secrets.test.ts`

**Interfaces:**
- Consumes: `firebase-functions/params` `defineSecret`.
- Produces: `const ANTHROPIC_KEY_UPPER`, `const ANTHROPIC_KEY_CHEAP`, `const ENGINE_KEY_PRIMARY` — each a `SecretParam` bound to the canonical Secret Manager names `ANTHROPIC_API_KEY_UPPER`, `ANTHROPIC_API_KEY_CHEAP`, `ENGINE_API_KEY_PRIMARY` (REM-F1: these secrets are created by the operator bootstrap pre-step — this plan only binds them). `const ALL_LLM_SECRETS: SecretParam[]` (the two Anthropic ones, for binding on tutor functions).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/secrets.test.ts
import { describe, it, expect } from 'vitest';
import { ANTHROPIC_KEY_UPPER, ANTHROPIC_KEY_CHEAP, ENGINE_KEY_PRIMARY, ALL_LLM_SECRETS } from '../src/secrets';

describe('secrets', () => {
  it('binds the canonical Secret Manager names', () => {
    expect(ANTHROPIC_KEY_UPPER.name).toBe('ANTHROPIC_API_KEY_UPPER');
    expect(ANTHROPIC_KEY_CHEAP.name).toBe('ANTHROPIC_API_KEY_CHEAP');
    expect(ENGINE_KEY_PRIMARY.name).toBe('ENGINE_API_KEY_PRIMARY');
  });
  it('ALL_LLM_SECRETS contains both Anthropic secrets', () => {
    expect(ALL_LLM_SECRETS.map((s) => s.name).sort())
      .toEqual(['ANTHROPIC_API_KEY_CHEAP', 'ANTHROPIC_API_KEY_UPPER']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/secrets.test.ts`
Expected: FAIL — `Cannot find module '../src/secrets'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/secrets.ts
import { defineSecret } from 'firebase-functions/params';

export const ANTHROPIC_KEY_UPPER = defineSecret('ANTHROPIC_API_KEY_UPPER');
export const ANTHROPIC_KEY_CHEAP = defineSecret('ANTHROPIC_API_KEY_CHEAP');
export const ENGINE_KEY_PRIMARY  = defineSecret('ENGINE_API_KEY_PRIMARY');

export const ALL_LLM_SECRETS = [ANTHROPIC_KEY_UPPER, ANTHROPIC_KEY_CHEAP];
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/secrets.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/secrets.ts functions/test/secrets.test.ts
git commit -m "feat(functions): Secret Manager bindings for LLM and engine keys (§13.1.3)"
```

---

### Task 11: Canonical callable wrapper factory composing the full pipeline (§7.3 / §13.1.4, REM-E2)

> **Canonical contract (frozen, resolves the WS06/07/08/09/10 wrapper divergence — stress deps finding).** WS03 publishes ONE wrapper, `callable(spec)`, with handler `(data, ctx)` and `ctx = { uid, email, token, reqId, requestId, log, db, raw }`. The aliases `defineCallable`, `wrapCallable`, `onCallV2`, `onCallAuthed` all point to `callable`, and `appError` is re-exported, so every domain plan's hedged import name and signature compiles unchanged. The `bucket` field (alias `rateBucket`) names the §7.12 rate-limit bucket. The pipeline applies App Check (REM-E2) → authn → rate limit → validate, then runs the handler (authz/semantic inside the handler).

**Files:**
- Create: `functions/src/lib/wrapper.ts`
- Test: `functions/test/lib/wrapper.test.ts`

**Interfaces:**
- Consumes: `requireAuth`, `assertAppCheck` (Task 5); `validate` (Task 4); `rateLimit` (Task 7); `idempotent` (Task 8); `newRequestId` (Task 2); `createLogger` (Task 3); `toHttpsError`, `AppError`, `appError` (Task 1); `getConfig` (Task 6); `getDb` (Task 0). `firebase-functions/v2/https` `onCall`, `CallableRequest`, `CallableOptions`, `CallableFunction`. `zod` `ZodType`. `@chessiant/testkit` `makeCallableRequest` (the canonical fake `CallableRequest` builder — REM-B2; do NOT create a local `fakeCallableContext.ts`).
- Produces:
  - `interface HandlerCtx { uid: string; email: string | null; token: import('firebase-admin/auth').DecodedIdToken; reqId: string; requestId: string; log: ReturnType<typeof createLogger>; db: FirebaseFirestore.Firestore; raw: CallableRequest<unknown> }`
  - `interface CallableSpec<TReq, TRes> { name: string; schema: ZodType<TReq>; bucket?: string; rateBucket?: string; requireAuth?: boolean; idempotencyKeyField?: keyof TReq & string; region?: string; options?: Partial<CallableOptions>; handler: (data: TReq, ctx: HandlerCtx) => Promise<TRes> }`
  - `function callable<TReq, TRes>(spec): CallableFunction<TReq, Promise<TRes>>` — builds an `onCall` running: requestId → App Check gate (`assertAppCheck` if `config.flags.appCheckEnforced`) → authn (unless `requireAuth===false`) → `rateLimit(uid, bucket)` (if bucket) → `validate(schema, data)` → handler `(data, ctx)`, wrapping with `idempotent` when `idempotencyKeyField` is set, mapping every thrown `AppError`/unknown to `toHttpsError`.
  - `const defineCallable`, `const wrapCallable`, `const onCallV2`, `const onCallAuthed` = `callable` (aliases for the five domain plans).
  - `function runCallablePipeline<TReq, TRes>(spec, request): Promise<TRes>` — the pure pipeline extracted for unit testing without deploying.

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/wrapper.test.ts
import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { z } from 'zod';
import { HttpsError } from 'firebase-functions/v2/https';
import { startEmulators, clearFirestore, makeCallableRequest } from '@chessiant/testkit';
import { getConfig, __resetConfigCache } from '../../src/config/loader';
import { runCallablePipeline, defineCallable, wrapCallable, onCallV2, onCallAuthed, callable } from '../../src/lib/wrapper';

const Req = z.object({ value: z.number().int().min(0) });
type Req = z.infer<typeof Req>;

const spec = {
  name: 'demoFn', schema: Req, bucket: 'profile.get', requireAuth: true,
  handler: async (data: Req, ctx: any) => ({ uid: ctx.uid, doubled: data.value * 2, reqId: ctx.reqId, email: ctx.email }),
};

describe('callable pipeline', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); __resetConfigCache(); await getConfig(); });

  it('exposes the canonical name + all alias names', () => {
    expect(defineCallable).toBe(callable);
    expect(wrapCallable).toBe(callable);
    expect(onCallV2).toBe(callable);
    expect(onCallAuthed).toBe(callable);
  });

  it('runs handler(data, ctx) and returns its result on the happy path', async () => {
    const res = await runCallablePipeline(spec, makeCallableRequest({ value: 3 }, { uid: 'u1', email: 'a@b.com' }));
    expect(res.doubled).toBe(6);
    expect(res.uid).toBe('u1');
    expect(res.email).toBe('a@b.com');
    expect(res.reqId).toMatch(/^req_/);
  });

  it('throws unauthenticated HttpsError when auth missing', async () => {
    await expect(runCallablePipeline(spec, makeCallableRequest({ value: 3 })))
      .rejects.toMatchObject({ code: 'unauthenticated' });
  });

  it('throws invalid-argument HttpsError with envelope on bad schema', async () => {
    try { await runCallablePipeline(spec, makeCallableRequest({ value: -1 } as Req, { uid: 'u1' })); throw new Error('no throw'); }
    catch (e) {
      expect(e).toBeInstanceOf(HttpsError);
      expect((e as HttpsError).code).toBe('invalid-argument');
      expect(((e as HttpsError).details as any).code).toBe('INVALID_ARGUMENT');
      expect(((e as HttpsError).details as any).field).toBe('value');
      expect(((e as HttpsError).details as any).requestId).toMatch(/^req_/);
    }
  });

  it('enforces rate limiting via the bucket', async () => {
    const delSpec = { ...spec, bucket: 'profile.delete' }; // 3/day
    for (let i = 0; i < 3; i++) await runCallablePipeline(delSpec, makeCallableRequest({ value: 1 }, { uid: 'rl' }));
    await expect(runCallablePipeline(delSpec, makeCallableRequest({ value: 1 }, { uid: 'rl' })))
      .rejects.toMatchObject({ code: 'resource-exhausted' });
  });

  it('App Check gate is OFF by default (dev/emulator) so calls pass without an app token', async () => {
    await expect(runCallablePipeline(spec, makeCallableRequest({ value: 2 }, { uid: 'u1' }))).resolves.toBeDefined();
  });

  it('idempotency replays a prior result without re-running the handler', async () => {
    let calls = 0;
    const idSpec = {
      name: 'idemFn', schema: z.object({ clientRequestId: z.string() }),
      requireAuth: true, idempotencyKeyField: 'clientRequestId' as const,
      handler: async () => { calls++; return { n: calls }; },
    };
    const r1 = await runCallablePipeline(idSpec, makeCallableRequest({ clientRequestId: 'abc' }, { uid: 'u2' }));
    const r2 = await runCallablePipeline(idSpec, makeCallableRequest({ clientRequestId: 'abc' }, { uid: 'u2' }));
    expect(calls).toBe(1);
    expect(r2).toEqual(r1);
  });
});
```

> The `@chessiant/testkit` `makeCallableRequest(data, { uid?, email?, app? })` builds a `CallableRequest` whose `auth.token` carries `email` (so `requireAuth` resolves `ctx.email`) and whose `app` is set only when passed (so the App Check gate can be exercised). This is the single shared fake — WS03 does not author its own.

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm run test:emulator -- test/lib/wrapper.test.ts`
Expected: FAIL — `Cannot find module '../../src/lib/wrapper'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/wrapper.ts
import { onCall, type CallableRequest, type CallableOptions, type CallableFunction } from 'firebase-functions/v2/https';
import type { ZodType } from 'zod';
import type { DecodedIdToken } from 'firebase-admin/auth';
import { newRequestId } from './requestId';
import { createLogger } from './logging';
import { requireAuth, assertAppCheck } from './auth';
import { validate } from './validate';
import { rateLimit } from './rateLimit';
import { idempotent } from './idempotency';
import { toHttpsError } from './errors';
import { getConfig } from '../config/loader';
import { getDb } from './admin';

export interface HandlerCtx {
  uid: string;
  email: string | null;
  token: DecodedIdToken;
  reqId: string;
  requestId: string;            // alias of reqId, for WS07/WS08 ctx.requestId consumers
  log: ReturnType<typeof createLogger>;
  db: FirebaseFirestore.Firestore;
  raw: CallableRequest<unknown>;
}

export interface CallableSpec<TReq, TRes> {
  name: string;
  schema: ZodType<TReq>;
  bucket?: string;
  rateBucket?: string;          // alias of bucket (WS08 `rateBucket`)
  requireAuth?: boolean;        // default true
  idempotencyKeyField?: keyof TReq & string;
  region?: string;              // default 'us-central1'
  options?: Partial<CallableOptions>;
  handler: (data: TReq, ctx: HandlerCtx) => Promise<TRes>;
}

// Pure pipeline (unit-testable without deploying).
export async function runCallablePipeline<TReq, TRes>(
  spec: CallableSpec<TReq, TRes>,
  request: CallableRequest<TReq>,
): Promise<TRes> {
  const reqId = newRequestId();
  const env = process.env.APP_ENV ?? 'dev';
  const bucket = spec.bucket ?? spec.rateBucket;
  try {
    const cfg = await getConfig();
    // (0) App Check gate (REM-E2; OFF by default in dev/emulator/test)
    assertAppCheck(request as { app?: unknown }, cfg.flags.appCheckEnforced);
    // (1) authn
    const auth = spec.requireAuth === false
      ? { uid: request.auth?.uid ?? '', email: null as string | null, token: (request.auth?.token ?? {}) as DecodedIdToken }
      : requireAuth(request);
    // (2) rate-limit (immediately after authn, §13.13 step 1)
    if (bucket && auth.uid) await rateLimit(auth.uid, bucket);
    // (3) schema parse
    const data = validate(spec.schema, request.data);
    const log = createLogger({ reqId, uid: auth.uid || undefined, fn: spec.name, env });
    const ctx: HandlerCtx = {
      uid: auth.uid, email: auth.email, token: auth.token,
      reqId, requestId: reqId, log, db: getDb(), raw: request as CallableRequest<unknown>,
    };
    // (4 authz / 5 semantic happen inside the handler) → (6) business logic
    const run = () => spec.handler(data, ctx);
    if (spec.idempotencyKeyField) {
      const key = String((data as Record<string, unknown>)[spec.idempotencyKeyField]);
      return await idempotent(auth.uid, key, run);
    }
    return await run();
  } catch (err) {
    createLogger({ reqId, fn: spec.name, env }).error('fn.error', { code: (err as { code?: string }).code });
    throw toHttpsError(err, reqId);
  }
}

export function callable<TReq, TRes>(spec: CallableSpec<TReq, TRes>): CallableFunction<TReq, Promise<TRes>> {
  const opts: CallableOptions = {
    region: spec.region ?? 'us-central1',
    cors: (process.env.ALLOWED_ORIGINS ?? 'http://localhost:5173').split(','),
    ...spec.options,
  };
  return onCall<TReq, Promise<TRes>>(opts, (request) => runCallablePipeline(spec, request));
}

// Canonical aliases so every domain plan's hedged import name resolves to the
// same implementation (resolves the WS06/07/08/09/10 wrapper-name divergence).
export const defineCallable = callable;
export const wrapCallable = callable;
export const onCallV2 = callable;
export const onCallAuthed = callable;
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm run test:emulator -- test/lib/wrapper.test.ts`
Expected: PASS (7 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/wrapper.ts functions/test/lib/wrapper.test.ts
git commit -m "feat(functions): canonical callable wrapper (+aliases) with App Check, authn, rate-limit, validate, idempotency, envelope"
```

---

### Task 12: onRequest (SSE) wrapper with verifyBearer + App Check + CORS (§7.1 / §13.1.6 / DEC-R, REM-C5/REM-E2)

**Files:**
- Modify: `functions/src/lib/wrapper.ts` (append `resolveCors`, `sseFrame`, `onRequestAuthed`)
- Test: `functions/test/lib/onRequestAuthed.test.ts`

**Interfaces:**
- Consumes: `verifyBearer`, `assertAppCheck` (Task 5), `newRequestId` (Task 2), `createLogger` (Task 3), `makeEnvelope`/`AppError` (Task 1), `getConfig` (Task 6). `firebase-functions/v2/https` `onRequest`, `Request`, `HttpsFunction`. `express` `Response`. `firebase-functions/params` `SecretParam`.
- Produces:
  - `function resolveCors(origin: string | undefined): string | null` — returns the matched allowed origin or `null`.
  - `function sseFrame(event: string, data: unknown): string` — `event: <event>\ndata: <json>\n\n` (DEC-R wire format; the canonical SSE shape WS09 mirrors).
  - `interface SseHandlerCtx { uid: string; email: string | null; token: import('firebase-admin/auth').DecodedIdToken; reqId: string; body: unknown; write: (event: string, data: unknown) => void; log: ReturnType<typeof createLogger> }`
  - `function onRequestAuthed(spec: { name: string; region?: string; secrets?: SecretParam[]; handler: (ctx: SseHandlerCtx, res: import('express').Response) => Promise<void> }): HttpsFunction` — handles CORS preflight (204), App Check gate (REM-E2, gated on `config.flags.appCheckEnforced`), `verifyBearer(req)`, sets SSE headers, and on a thrown `AppError` emits an `error` SSE frame **in the §7.2/§7.8.2 envelope shape `{ code, message, reason?, requestId }`** (REM-C5) then closes.

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/lib/onRequestAuthed.test.ts
import { describe, it, expect } from 'vitest';
import { resolveCors, sseFrame } from '../../src/lib/wrapper';

describe('onRequest helpers', () => {
  it('sseFrame formats event/data per DEC-R', () => {
    expect(sseFrame('delta', { text: 'hi' })).toBe('event: delta\ndata: {"text":"hi"}\n\n');
  });
  it('error frame carries the §7.2 envelope shape (REM-C5)', () => {
    expect(sseFrame('error', { code: 'RESOURCE_EXHAUSTED', message: 'busy', reason: 'llm_ceiling', requestId: 'req_1' }))
      .toBe('event: error\ndata: {"code":"RESOURCE_EXHAUSTED","message":"busy","reason":"llm_ceiling","requestId":"req_1"}\n\n');
  });
  it('resolveCors matches an allowed origin and rejects others', () => {
    process.env.ALLOWED_ORIGINS = 'https://chessiant.web.app,http://localhost:5173';
    expect(resolveCors('http://localhost:5173')).toBe('http://localhost:5173');
    expect(resolveCors('https://evil.example')).toBeNull();
    expect(resolveCors(undefined)).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/lib/onRequestAuthed.test.ts`
Expected: FAIL — `resolveCors`/`sseFrame` not exported.

- [ ] **Step 3: Write minimal implementation** (append to `functions/src/lib/wrapper.ts`)

```ts
// --- append to functions/src/lib/wrapper.ts ---
import { onRequest, type Request, type HttpsFunction } from 'firebase-functions/v2/https';
import type { Response } from 'express';
import type { SecretParam } from 'firebase-functions/params';
import { verifyBearer } from './auth';
import { AppError, makeEnvelope } from './errors';

const ALLOWED = () => (process.env.ALLOWED_ORIGINS ?? 'http://localhost:5173').split(',');

export function resolveCors(origin: string | undefined): string | null {
  if (!origin) return null;
  return ALLOWED().includes(origin) ? origin : null;
}

export function sseFrame(event: string, data: unknown): string {
  return `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
}

export interface SseHandlerCtx {
  uid: string;
  email: string | null;
  token: import('firebase-admin/auth').DecodedIdToken;
  reqId: string;
  body: unknown;
  write: (event: string, data: unknown) => void;
  log: ReturnType<typeof createLogger>;
}

export function onRequestAuthed(spec: {
  name: string; region?: string; secrets?: SecretParam[];
  handler: (ctx: SseHandlerCtx, res: Response) => Promise<void>;
}): HttpsFunction {
  return onRequest(
    { region: spec.region ?? 'us-central1', cors: false, secrets: spec.secrets ?? [] },
    async (req: Request, res: Response) => {
      const reqId = newRequestId();
      const env = process.env.APP_ENV ?? 'dev';
      const log = createLogger({ reqId, fn: spec.name, env });
      const origin = resolveCors(req.headers.origin as string | undefined);
      if (origin) {
        res.setHeader('Access-Control-Allow-Origin', origin);
        res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
        res.setHeader('Access-Control-Allow-Headers', 'Authorization, Content-Type, X-Firebase-AppCheck');
      }
      if (req.method === 'OPTIONS') { res.status(204).end(); return; }
      try {
        const cfg = await getConfig();
        // App Check gate (REM-E2): verified token arrives in the X-Firebase-AppCheck header.
        assertAppCheck({ app: req.headers['x-firebase-appcheck'] ? {} : undefined }, cfg.flags.appCheckEnforced);
        const { uid, email, token } = await verifyBearer(req);
        res.setHeader('Content-Type', 'text/event-stream');
        res.setHeader('Cache-Control', 'no-cache');
        res.setHeader('Connection', 'keep-alive');
        const write = (event: string, data: unknown) => res.write(sseFrame(event, data));
        await spec.handler(
          { uid, email, token, reqId, body: req.body, write, log: createLogger({ reqId, uid, fn: spec.name, env }) },
          res,
        );
        res.end();
      } catch (err) {
        const appErr = err instanceof AppError ? err : new AppError('INTERNAL', 'Unexpected server error.', { cause: err });
        log.error('sse.error', { code: appErr.code });
        const e = makeEnvelope(appErr, reqId); // §7.2 envelope (REM-C5)
        if (!res.headersSent) res.setHeader('Content-Type', 'text/event-stream');
        res.write(sseFrame('error', { code: e.code, message: e.message, reason: e.reason, requestId: e.requestId }));
        res.end();
      }
    },
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/lib/onRequestAuthed.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/wrapper.ts functions/test/lib/onRequestAuthed.test.ts
git commit -m "feat(functions): onRequest SSE wrapper with verifyBearer, App Check, CORS, §7.2 error frame (DEC-R/REM-C5)"
```

---

### Task 13: lib barrel + frozen aggregator `index.ts` + empty stub barrels (§7.14, REM-A1)

> **REM-A1 (frozen aggregator + stub barrels).** `functions/src/index.ts` does NOT contain a "seam comment block." It is the **frozen aggregator** that re-exports exactly the six fixed per-domain barrel paths and admin-inits firebase-admin. WS03 ALSO creates one **empty stub barrel** (`export {}`) per path so the aggregator typechecks in Wave 1 before any domain module exists. Each Wave-2/Wave-4 domain agent then fills ONLY its own barrel; **no domain plan ever edits `functions/src/index.ts`, and WS03 never re-touches a domain barrel after seeding the stub.**

**Files:**
- Create: `functions/src/lib/index.ts`
- Create: `functions/src/index.ts`
- Create: `functions/src/auth/index.ts` (`export {}`)
- Create: `functions/src/content/index.ts` (`export {}`)
- Create: `functions/src/play/index.ts` (`export {}`)
- Create: `functions/src/analysis/index.ts` (`export {}`)
- Create: `functions/src/tutor/index.ts` (`export {}`)
- Create: `functions/src/learning/index.ts` (`export {}`)
- Create: `functions/src/ops/index.ts` (`export {}`)
- Test: `functions/test/index.test.ts`

**Interfaces:**
- Consumes: every `functions/src/lib/*` symbol (Tasks 1–12), `getDb`/`getAuthAdmin` (Task 0), `getConfig`/`limitFor`/`BUCKET_DEFAULTS` (Task 6), the secret bindings (Task 10).
- Produces:
  - `functions/src/lib/index.ts` — re-exports `callable`, `defineCallable`, `wrapCallable`, `onCallV2`, `onCallAuthed`, `onRequestAuthed`, `runCallablePipeline`, `resolveCors`, `sseFrame`, `HandlerCtx`, `CallableSpec`, `SseHandlerCtx`, `requireAuth`, `assertOwner`, `verifyBearer`, `assertAppCheck`, `AuthContext`, `validate`, `rateLimit`, `idempotent`, `checkLlmCeiling`, `recordLlmUsage`, `setMetricsSink`, `getMetricsSink`, `MetricsSink`, `utcDayKey`, `msToNextUtcMidnight`, `AppError`, `appError`, `makeEnvelope`, `toHttpsError`, `ERROR_STATUS_MAP`, `createLogger`, `newRequestId`, `withRequestId`, `getDb`, `getAuthAdmin`, `getConfig`, `limitFor`, `BUCKET_DEFAULTS`, `__resetConfigCache`, `DEFAULT_CONFIG`, and (re-exported for domains binding them) `ANTHROPIC_KEY_UPPER`, `ANTHROPIC_KEY_CHEAP`, `ENGINE_KEY_PRIMARY`, `ALL_LLM_SECRETS`. (Also exports `db = getDb()`-style accessor expected by WS06/WS07 `Consumes`.)
  - `functions/src/index.ts` — admin init + the frozen aggregator `export * from './auth' | './content' | './play' | './analysis' | './tutor' | './learning' | './ops'`.
  - Seven empty stub barrels (`export {}`), one per domain path.

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/index.test.ts
import { describe, it, expect } from 'vitest';
import * as lib from '../src/lib';

describe('lib barrel', () => {
  it('exports the canonical wrapper, aliases and core helpers', () => {
    for (const name of ['callable','defineCallable','wrapCallable','onCallV2','onCallAuthed','onRequestAuthed',
      'requireAuth','assertOwner','verifyBearer','assertAppCheck','validate','rateLimit','idempotent',
      'checkLlmCeiling','recordLlmUsage','setMetricsSink','AppError','appError','toHttpsError','createLogger',
      'newRequestId','getConfig','limitFor','getDb','getAuthAdmin']) {
      expect((lib as any)[name], `missing export: ${name}`).toBeDefined();
    }
  });

  it('the four wrapper aliases all point to callable', () => {
    expect(lib.defineCallable).toBe(lib.callable);
    expect(lib.wrapCallable).toBe(lib.callable);
    expect(lib.onCallV2).toBe(lib.callable);
    expect(lib.onCallAuthed).toBe(lib.callable);
  });

  it('functions/src/index.ts imports without side-effect errors against the empty stub barrels', async () => {
    const mod = await import('../src/index');
    expect(mod).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run test/index.test.ts`
Expected: FAIL — `Cannot find module '../src/lib'` (and the domain stub barrels do not yet exist).

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/lib/index.ts
export * from './errors';
export * from './requestId';
export * from './logging';
export * from './auth';
export * from './validate';
export * from './rateLimit';
export * from './idempotency';
export * from './llmCeiling';
export * from './wrapper';
export { getDb, getAuthAdmin } from './admin';
export { getConfig, limitFor, BUCKET_DEFAULTS, __resetConfigCache } from '../config/loader';
export { DEFAULT_CONFIG } from '../config/defaults';
export { ANTHROPIC_KEY_UPPER, ANTHROPIC_KEY_CHEAP, ENGINE_KEY_PRIMARY, ALL_LLM_SECRETS } from '../secrets';
// `db` convenience handle (WS06/WS07 `Consumes: db from WS03 functions/src/lib`).
import { getDb as _getDb } from './admin';
export const db = _getDb();
```

```ts
// functions/src/index.ts
// ── FROZEN AGGREGATOR (REM-A1) ──────────────────────────────────────────────
// Owned by WS03. Inits firebase-admin and re-exports EXACTLY the six fixed
// per-domain barrel paths below. Domain plans (WS06–WS10, WS14) fill ONLY their
// own barrel — they NEVER edit this file. WS03 never edits a domain barrel after
// seeding its Wave-1 stub. The barrel path list is frozen and matches the
// orchestration contract.
import { getApps, initializeApp } from 'firebase-admin/app';
if (!getApps().length) initializeApp();

export * from './auth';       // WS06: provisionUser, profileGet, profileUpdateSettings, profileDeleteAccount
export * from './content';    // WS07: contentGetPuzzles, contentGetConcepts, contentIndexHealthCheck
export * from './play';       // WS08: playPersistGame
export * from './analysis';   // WS08: analysisOnGameFinalized, analysisRerun, analysisGet, analysisRetrySweep
export * from './tutor';      // WS09: tutorGenerateLesson, tutorStreamLesson, tutorCoachMistake, tutorGradeCheck, tutorLabelMistake
export * from './learning';   // WS10: learningStartSession, learningGradeMove, learningGetReviewQueue, learningGetConceptCards, learningGetCurriculum
export * from './ops';        // WS14: opsLogEvent, opsGc, moveLatencyBeacon
```

```ts
// functions/src/auth/index.ts      (Wave-1 stub; WS06 fills it)
export {};
```
```ts
// functions/src/content/index.ts   (Wave-1 stub; WS07 fills it)
export {};
```
```ts
// functions/src/play/index.ts      (Wave-1 stub; WS08 fills it)
export {};
```
```ts
// functions/src/analysis/index.ts  (Wave-1 stub; WS08 fills it)
export {};
```
```ts
// functions/src/tutor/index.ts     (Wave-1 stub; WS09 fills it)
export {};
```
```ts
// functions/src/learning/index.ts  (Wave-1 stub; WS10 fills it)
export {};
```
```ts
// functions/src/ops/index.ts       (Wave-1 stub; WS14 fills it)
export {};
```

> **Why `./ops` (not `./infra`):** REM-A1 freezes the barrel set as `./auth, ./content, ./play, ./analysis, ./tutor, ./learning, ./ops` (WS14 owns `functions/src/ops/index.ts`). The scheduled/ops functions `opsGc`, `contentIndexHealthCheck`, `moveLatencyBeacon`, and `opsLogEvent` are exported from their owners' barrels (`contentIndexHealthCheck` from `./content` per WS07; `opsGc`/`moveLatencyBeacon`/`opsLogEvent` from `./ops` per WS14) — never registered separately here. WS08's `analysisRetrySweep` ships in `./analysis`.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run test/index.test.ts && pnpm run typecheck`
Expected: PASS (3 tests) and clean `tsc --noEmit` (the aggregator typechecks against the seven empty stub barrels).

- [ ] **Step 5: Commit**

```bash
git add functions/src/lib/index.ts functions/src/index.ts functions/src/auth/index.ts functions/src/content/index.ts functions/src/play/index.ts functions/src/analysis/index.ts functions/src/tutor/index.ts functions/src/learning/index.ts functions/src/ops/index.ts functions/test/index.test.ts
git commit -m "feat(functions): lib barrel + frozen index.ts aggregator + 7 empty domain stub barrels (REM-A1)"
```

---

### Task 14: End-to-end wrapper integration test against the emulator (Definition of Done)

**Files:**
- Test: `functions/test/integration/wrapper.integration.test.ts`

**Interfaces:**
- Consumes: `callable`/`runCallablePipeline` (Task 11), `assertOwner` (Task 5), `setMetricsSink`/`checkLlmCeiling`/`recordLlmUsage` (Task 9), the full helper stack, and the `@chessiant/testkit` emulator harness + `makeCallableRequest` (REM-B2). No new production code — this task proves the composed infrastructure end-to-end against emulated Firestore/Auth with a fake handler and a fake metrics sink. If a defect is found, fix it in the owning task's source file and re-run.
- Produces: nothing (verification task).

- [ ] **Step 1: Write the failing test**

```ts
// functions/test/integration/wrapper.integration.test.ts
import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { z } from 'zod';
import { HttpsError } from 'firebase-functions/v2/https';
import { startEmulators, clearFirestore, seedUser, testDb, makeCallableRequest } from '@chessiant/testkit';
import { getConfig, __resetConfigCache } from '../../src/config/loader';
import { runCallablePipeline } from '../../src/lib/wrapper';
import { assertOwner } from '../../src/lib/auth';
import { setMetricsSink, checkLlmCeiling } from '../../src/lib/llmCeiling';

const PersistReq = z.object({ clientRequestId: z.string().min(1), gameValue: z.number().int() });
const persistSpec = {
  name: 'playPersistGame', schema: PersistReq, bucket: 'play.persist',
  requireAuth: true, idempotencyKeyField: 'clientRequestId' as const,
  handler: async (data: z.infer<typeof PersistReq>, ctx: any) => {
    assertOwner(ctx.uid, ctx.uid); // owner-check pattern domains use
    await ctx.db.doc(`users/${ctx.uid}/games/g1`).set({ status: 'finished', v: data.gameValue });
    return { gameId: 'g1', status: 'finished' as const };
  },
};

describe('infra integration', () => {
  beforeAll(async () => { await startEmulators(); });
  beforeEach(async () => { await clearFirestore(); __resetConfigCache(); await getConfig(); await seedUser('u1'); });

  it('full pipeline writes through and is idempotent on replay', async () => {
    const r1 = await runCallablePipeline(persistSpec, makeCallableRequest({ clientRequestId: 'c1', gameValue: 7 }, { uid: 'u1' }));
    const r2 = await runCallablePipeline(persistSpec, makeCallableRequest({ clientRequestId: 'c1', gameValue: 999 }, { uid: 'u1' }));
    expect(r1).toEqual(r2);
    const game = await testDb().doc('users/u1/games/g1').get();
    expect(game.data()?.v).toBe(7); // replay did NOT re-run with 999
  });

  it('rate-limit bucket and error envelope surface as HttpsError', async () => {
    const delSpec = { ...persistSpec, name: 'profileDeleteAccount', bucket: 'profile.delete', idempotencyKeyField: undefined };
    for (let i = 0; i < 3; i++) await runCallablePipeline(delSpec, makeCallableRequest({ clientRequestId: `k${i}`, gameValue: 1 }, { uid: 'u1' }));
    try { await runCallablePipeline(delSpec, makeCallableRequest({ clientRequestId: 'k9', gameValue: 1 }, { uid: 'u1' })); throw new Error('no throw'); }
    catch (e) {
      expect(e).toBeInstanceOf(HttpsError);
      expect((e as HttpsError).code).toBe('resource-exhausted');
      expect(((e as HttpsError).details as any).retryAfterMs).toBeGreaterThan(0);
      expect(((e as HttpsError).details as any).retryable).toBe(true);
    }
  });

  it('LLM ceiling short-circuits once the registered metrics sink reports spend at the ceiling (REM-E4 seam)', async () => {
    // WS14 supplies the real sink in prod; here a fake stands in for it.
    setMetricsSink({ readDailySpendUsd: async () => 50, recordLlmUsage: async () => {} });
    await expect(checkLlmCeiling()).rejects.toMatchObject({ code: 'RESOURCE_EXHAUSTED', reason: 'llm_ceiling' });
    // reset to no-op for other suites
    setMetricsSink({ readDailySpendUsd: async () => 0, recordLlmUsage: async () => {} });
  });

  it('App Check gate enforces when the flag is on and rejects calls lacking an app token', async () => {
    await testDb().doc('config/app').set({ flags: { appCheckEnforced: true }, updatedAt: Date.now() });
    __resetConfigCache();
    await expect(runCallablePipeline(persistSpec, makeCallableRequest({ clientRequestId: 'cX', gameValue: 1 }, { uid: 'u1' })))
      .rejects.toMatchObject({ code: 'permission-denied' });
    await expect(runCallablePipeline(persistSpec, makeCallableRequest({ clientRequestId: 'cY', gameValue: 1 }, { uid: 'u1', app: { appId: 'app' } })))
      .resolves.toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm run test:emulator -- test/integration/wrapper.integration.test.ts`
Expected: FAIL initially if any seam is wrong (e.g. idempotency replaying with new args, envelope missing `retryable`, App Check gate not wired). If it passes immediately, that confirms the stack already composes — proceed.

- [ ] **Step 3: Fix any defect in the owning source file**

If a test fails, fix the root cause in the relevant `functions/src/lib/*.ts` / `functions/src/config/*.ts` from its task (do not patch the test). No new files.

- [ ] **Step 4: Run the full functions suite to verify everything passes**

Run: `cd functions && pnpm run test:emulator && pnpm run typecheck`
Expected: PASS — all lib unit tests, the config/rateLimit/idempotency/llmCeiling emulator tests, the wrapper unit + integration tests, and clean `tsc --noEmit` (including the frozen aggregator against the empty stub barrels).

- [ ] **Step 5: Commit**

```bash
git add functions/test/integration/wrapper.integration.test.ts
git commit -m "test(functions): end-to-end infra pipeline (App Check, auth, rate-limit, idempotency, ceiling seam, envelope)"
```

---

## Self-Review Notes (coverage map)

- **REM-A1 (frozen aggregator + stub barrels)** → Task 13. `functions/src/index.ts` is `export * from './auth' | './content' | './play' | './analysis' | './tutor' | './learning' | './ops'` with seven Wave-1 `export {}` stub barrels; no domain plan edits `index.ts`, WS03 never re-touches a domain barrel. (Fixes stress blockers "WS03 index.ts export registry" ×2 and the followability "no task concretely wires the registry" — the wiring is now the frozen aggregator + each domain filling its own barrel.)
- **REM-B1/REM-B2 (shared + testkit)** → Tasks 0/6/7/8/9/11/14 import the emulator harness (`startEmulators`/`clearFirestore`/`seedUser`/`testDb`), `makeCallableRequest`, and (where needed) fakes from `@chessiant/testkit`. No local `functions/test/helpers/emulator.ts` or `fakeCallableContext.ts` is created (fixes the followability "duplicate emulator helper / package.json" finding — WS03 now also solely owns `functions/package.json` / `tsconfig.json` / `vitest.config.ts`).
- **REM-C1 (ErrorEnvelope/ErrorCode §7.2)** → Task 1, sourced from `@chessiant/shared`; `RESOURCE_EXHAUSTED` (never `RATE_LIMITED`) throughout rate-limit/ceiling code (fixes the cross-plan ErrorCode followability + interface findings).
- **REM-C5 (SSE error frame)** → Task 12: the SSE `error` frame is the §7.2/§7.8.2 envelope `{ code, message, reason?, requestId }`.
- **REM-E2 (App Check, required)** → `assertAppCheck` (Task 5), wired into both the callable pipeline (Task 11) and `onRequestAuthed` (Task 12), gated on `config.flags.appCheckEnforced` (DEFAULT OFF in dev/emulator/test via Task 6's `DEFAULT_CONFIG`), proven in Task 14 (fixes the two App Check findings).
- **REM-E4 (metrics-lib ownership)** → Task 3 (`logging.ts`, WS03) + Task 9 (`llmCeiling.ts` is the **metrics-write interface seam** — `MetricsSink`/`setMetricsSink` + `checkLlmCeiling`/`recordLlmUsage` shims delegating to WS14's sink). WS03 creates NO file under `functions/src/lib/metrics/`; WS14 owns `recordLlmUsage`/`checkSpendCeiling`/price table/`metricsDoc`. This removes the duplicate LLM-cost implementation (fixes the stress deps "duplicate LLM cost/ceiling" + the minor "two owners for functions/src/lib/**" finding).
- **Canonical wrapper (frozen)** → Task 11: ONE `callable(spec)` with handler `(data, ctx)` and `ctx = {uid, email, token, reqId, requestId, log, db, raw}`, plus aliases `defineCallable`/`wrapCallable`/`onCallV2`/`onCallAuthed` and the `appError` factory, so WS06/WS07/WS08/WS09/WS10's divergent import names + the `ctx.email`/`ctx.token` reads all resolve (fixes the stress deps "five domains consume a different wrapper" and "AuthContext lacks email/token" blockers).
- **verifyBearer(req)** → Task 5 takes the Express request and returns `{uid,email,token}` so WS09's `tutorStreamLesson` and WS14's `moveLatencyBeacon` call it directly (fixes the stress deps "verifyBearer signature mismatch" blocker).
- **Shared ops/config types** → Tasks 6/7/8/9 import `AppConfig`/`LLMTierConfig`/`MoveProviderConfig`/`FeatureFlags`/`RateLimitDoc`/`IdempotencyDoc`/`LlmUsageRecord` from `@chessiant/shared` (the §13.2.2 config types + `LlmUsageRecord` are WS01 `addedTypes` to be added in WS01); no local redeclaration (fixes the stress deps "WS01 never exports AppConfig" and the followability "WS03 redeclares RateLimitDoc" findings).
- **§7.2 ErrorEnvelope + status mapping** → Task 1. **§7.3 cross-cutting helpers** (`requireAuth`, `assertOwner`, `validate`, `rateLimit`, `withRequestId`, `idempotent`, `checkLlmCeiling`, `appError`) → Tasks 2,4,5,7,8,9,11. **§6.5/§7.3 verifyBearer** → Task 5. **§13.1.4 validation order** → enforced in the Task 11 pipeline (App Check→authn→rate-limit→schema; authz/semantic inside domain handlers). **§13.13.1 rate limit (DEC-T)** → Task 7. **§13.13.3 idempotency (DEC-T)** → Task 8. **§13.13.2 LLM ceiling + §13.3.4 usage** → Task 9 (interface seam; WS14 implements). **§7.12 bucket table** → Task 6 `BUCKET_DEFAULTS` (all 16 buckets) + completeness test. **§13.2.2 config defaults + 60s cache** → Task 6. **§13.1.3 secrets** → Task 10. **§7.1/§13.1.6/DEC-R onRequest SSE + CORS** → Task 12. **§13.3.1 structured logging + PII redaction** → Task 3. **§7.14 export registry** → Task 13 (frozen aggregator). **DoD emulator integration** → Task 14.
- **Out of scope (other plans), confirmed not built here:** the domain functions themselves (`playPersistGame`, `analysis*`, `content*`, `tutor*`, `learning*`, `profile*`, `provisionUser`, `opsGc`, `contentIndexHealthCheck`, `opsLogEvent`, `moveLatencyBeacon`) — authored by WS06–WS10/WS14, consuming this plan's wrapper/helpers and filling their own barrel (REM-A1/REM-C2). The metrics aggregation lib `functions/src/lib/metrics/**` (WS14, REM-E4). `firestore.rules`/indexes and `functions/src/data/**` (WS02). The client App Check provider init (WS05, REM-E2). The operator bootstrap that creates the Anthropic/engine secrets + App Check key (REM-F1).
- **Shared-symbol dependencies to confirm in WS01 (add there if missing, never define locally):** `ErrorCode`/`ErrorEnvelope` (§7.2, already present), `AppConfig`/`LLMTierConfig`/`MoveProviderConfig`/`FeatureFlags` (§13.2.2 `addedTypes` — currently absent from WS01's enumerated exports; MUST be added), `LlmUsageRecord` (§13.3.4 `addedType` — MUST be added), `RateLimitDoc`/`IdempotencyDoc`/`LlmUsageDay`/`MetricsDay` (already present).
- **Testkit dependencies to confirm in WS01 (`@chessiant/testkit`):** `startEmulators`, `clearFirestore`, `seedUser`, `testDb`, and `makeCallableRequest(data, { uid?, email?, app? })`. If `makeCallableRequest` is absent from the testkit, it is added there in WS01 (REM-B2) — WS03 never authors its own fake `CallableRequest`.
