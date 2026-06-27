# WS14 — Cross-cutting: CI/CD, E2E, Deploy & Observability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (`@chessiant/shared` types/DTOs/paths + **`@chessiant/testkit`** emulator harness/fakes/fixtures, REM-B1/B2; the `lichessThemes` theme-vocab snapshot at `packages/shared/src/lichessThemes.ts`, REM-F2; `firebase.json` skeleton — WS01 is the SOLE hand-editor — + root `package.json` scripts incl. `lint`/`typecheck`/`test`/`build`/`test:emulator`/`verify:themes`), WS02 (`firestore.rules`, `firestore.indexes.json` authored verbatim from PRD §4.13/§4.15 per REM-A2, data layer, concept seed + `seedEmulator`), WS03 (function infra: the canonical `callable`/`onRequestAuthed` wrappers + `HandlerCtx` exposing `{uid, email, token, reqId, log, raw, data}`, `verifyBearer(req)`, `ErrorEnvelope` mapping per §7.2, `rateLimit`, idempotency, `functions/src/lib/logging.ts` + the **metrics-write interface**, **`functions/src/lib/llmCeiling.ts`** = `recordLlmUsage`/`checkLlmCeiling`/`utcDayKey`/price table, and the **frozen `functions/src/index.ts` aggregator + the empty `functions/src/ops/index.ts` stub barrel**, REM-A1/E4), WS04 (`@chessiant/engine` node/browser entries per REM-D2 + `FakeMoveProvider` re-exported via testkit, REM-B2), WS05 (web shell, `ApiClient`, Vite/Tailwind config, App Check client init, `analytics.logEvent()` util, REM-E2/E3), WS06 (auth + `provisionUser` + `profile*`), WS07 (puzzle/content functions + `contentIndexHealthCheck`), WS08 (play + analysis backend + `analysisRetrySweep`), WS09 (LLM tutor + `FakeLLMProvider` behavior + nightly contract test), WS10 (learning backend), WS11/WS12/WS13 (pages). This is **Wave 4**: it wires CI, runs the whole emulator-integration + Playwright suite end-to-end **hermetically** (testkit fixtures + fakes, never live LLM/engine/dump — REM-F2/F3), supplies deploy config, and adds the WS14-owned **`functions/src/ops/**` domain** (the `opsLogEvent` analytics sink, the `moveLatencyBeacon` `play.move.latencyMs` beacon, the `opsGc` scheduled GC) plus the observability docs. It is the wave that *proves "the app works in one go."*

**Goal:** Deliver the cross-cutting CI/CD pipelines (PR validation + deploy), the Playwright happy-path E2E suite running **hermetically** against the Firebase Emulator Suite with the **`@chessiant/testkit`** puzzle fixture + `FakeLLMProvider` + `FakeMoveProvider` (REM-F3), the WS14-owned `functions/src/ops/**` domain (the `opsLogEvent` §14.5 analytics callable, the `moveLatencyBeacon` `onRequest` endpoint, and the `opsGc` daily GC of `rateLimits`/`idempotencyKeys`), the deploy/preview/rollback configuration, `.env.example` (REM-F1), and the observability/runbook documentation — so the Definition of Done for the whole app is mechanically verifiable. **WS14 does NOT own the LLM cost/ceiling library** (`recordLlmUsage`/`checkLlmCeiling`/price table) — that is WS03's `functions/src/lib/llmCeiling.ts` per REM-E4; WS14's ops functions *consume* it by import. **WS14 owns NO file under `functions/src/lib/**`** (REM-E4 resolves the earlier `functions/src/lib/metrics*` overlap entirely in WS03's favor).

**Architecture:** GitHub Actions runs three workflows: `ci.yml` (on `pull_request`) gates merge on lint + typecheck + test+coverage + build + emulator-backed rules/integration tests + the **committed Lichess-theme-snapshot** build assertion (`verify:themes`, REM-F2) + a built-bundle secret-leak grep + the hermetic Playwright E2E, and posts a Firebase Hosting preview URL; `deploy.yml` (push to `main` → staging, tag `v*` → prod behind a required-reviewers GitHub Environment) re-runs the validate gate then `firebase deploy`; `nightly-contract.yml` (scheduled, staging-only, flag-gated) runs WS09's live LLM contract test. Playwright drives the real Vite app against `firebase emulators:exec`, with the network layer pointed at emulated Firestore/Auth/Functions; the emulated Functions run with `CHESSIANT_FAKE_PROVIDERS=1` so WS04/WS09 swap to `FakeMoveProvider`/`FakeLLMProvider` (REM-F3). The WS14 ops domain (`functions/src/ops/**`) provides: `opsLogEvent` (the §14.5 event sink writing to `metrics/{yyyymmdd}/events` + bumping `metrics/{yyyymmdd}.counters['event.<name>']` — REM-E3), the `moveLatencyBeacon` `onRequest` handler (`play.move.latencyMs` + `engine.primary.failoverRate`, client-sampled per §13.3.3), and the `opsGc` daily scheduled function (§7.11.2). The daily-aggregate `metrics/{yyyymmdd}` `llmSpendUsd` field + the `llmUsage/{yyyymmdd}` rows + spend-ceiling gate are **WS03-owned** (`functions/src/lib/llmCeiling.ts`); the ops functions write `metrics/{yyyymmdd}.counters`/`.events` through the WS03 metrics-write interface and consume `recordLlmUsage`/`checkLlmCeiling` by import.

**Tech Stack:** GitHub Actions (`actions/checkout@v4`, `actions/setup-node@v4`, `pnpm/action-setup@v4`); pnpm + Node 20 LTS + TypeScript 5 strict; Vitest (unit/integration) + `@firebase/rules-unit-testing` (both surfaced through `@chessiant/testkit`); Playwright `@playwright/test` + `@axe-core/playwright`; Firebase Emulator Suite (Auth + Firestore + Functions) via `firebase-tools`; Firebase Hosting preview channels (`FirebaseExtended/action-hosting-deploy@v0`); `firebase-admin`/`firebase-functions` (2nd gen) for the ops domain (incl. `firebase-functions/v2/scheduler` for `opsGc`); Sentry source-map upload (`@sentry/cli`).

## Global Constraints

> **Remediation precedence:** This plan applies the authoritative REMEDIATIONS.md decisions; on any conflict they override the PRD/CONTRACTS text. The REM-x decisions that touch WS14 are: **REM-A1** (own + export the per-domain barrel `functions/src/ops/index.ts`; WS14 is the SOLE writer; never edit `functions/src/index.ts`, which WS03 froze in Wave 1 to re-export `./ops`), **REM-B1/B2** (use `@chessiant/shared` + `@chessiant/testkit` exactly; import fakes/fixtures/harness from `@chessiant/testkit` — `FakeMoveProvider` lives in `@chessiant/engine`/WS04 and is re-exported via testkit, `FakeLLMProvider` is testkit-owned, the ~120-puzzle deterministic fixture with `movesUci`+valid themes+`ratingBand`+`rand` is testkit-owned — do not invent your own), **REM-C1** (`ErrorEnvelope`/`ErrorCode` = PRD §7.2 verbatim, incl. `RESOURCE_EXHAUSTED`/`retryable`/`retryAfterMs`/`requestId`; **never `RATE_LIMITED`**), **REM-D2** (engine node vs browser entry split — WS14 only consumes the *behavior* of these via fakes; the e2e never imports engine source), **REM-E2** (App Check enforced by the WS03 wrapper but **default OFF in dev/emulator/test** so the integration + e2e suites pass; `VITE_RECAPTCHA_SITE_KEY` is a non-secret build-time value listed in `.env.example`), **REM-E3** (`opsLogEvent` analytics sink is WS14's; WS05 supplies the client `analytics.logEvent()` util; pages call it at the named §14.5 events), **REM-E4** (WS03 owns ALL of `functions/src/lib/**` incl. `logging.ts` + the metrics-write interface + `llmCeiling.ts` with the LLM cost/ceiling/price-table; WS14 owns ONLY the `functions/src/ops/**` sink + `opsLogEvent` + dashboards/docs + the ceiling *consumption wiring* — **no overlap on `functions/src/lib/**`**), **REM-F1** (operator bootstrap is NOT WS14's task; WS14 only authors `.env.example` + documents the bootstrap checklist in the RUNBOOK), **REM-F2** (`verify:themes` runs against the committed `packages/shared/src/lichessThemes.ts` snapshot, NOT the live dump; tests/CI use the testkit puzzle fixture, never the dump), **REM-F3** (hermetic e2e against the emulator + testkit fixtures + fakes), **REM-G2** (WS14 owns the Hosting headers VALUES fragment; default stockfish.js is single-threaded so **no COOP/COEP** — headers documented off-by-default), **REM-G4** (WS13 ships the Licenses/About screen with the stockfish.js GPL-3.0 corresponding-source link; WS14's release checklist verifies it).

- **Runtime/toolchain pins:** Node 20 LTS; **pnpm** (workspace); TypeScript 5 **strict**. (PRD §13.5 illustrates the workflow with `npm`; CONTRACTS/REMEDIATIONS pin pnpm and are authoritative — all CI uses `pnpm`, `pnpm -r`, and `pnpm --filter`.)
- **Library pins:** React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (`motion`); react-chessboard v5 (MIT); chess.js v1 (BSD-2); ts-fsrs (MIT); firebase-admin/functions (2nd gen); Anthropic SDK (`@anthropic-ai/sdk`); Vitest + Testing Library + Playwright; Firebase Emulator Suite (Auth + Firestore + Functions) for tests.
- **LLM tiers:** UPPER `claude-opus-4-8` ($5/$25 per 1M in/out, 1M ctx); CHEAP `claude-haiku-4-5` ($1/$5 per 1M). Keys server-side only (Secret Manager: `ANTHROPIC_API_KEY_UPPER`, `ANTHROPIC_API_KEY_CHEAP`, `ENGINE_API_KEY_PRIMARY`). **Anthropic is never called from the browser** and is intentionally absent from CSP `connect-src`. The LLM price table + spend ceiling live in **WS03's `functions/src/lib/llmCeiling.ts`** (REM-E4); WS14 does not re-implement them and owns no `functions/src/lib/**` file.
- **License watch:** avoid chessground (GPL); react-chessboard is MIT; stockfish.js is GPL-3.0 (shipped by WS04 as a separate WASM worker; the third-party-notices entry + GPL corresponding-source link are surfaced on WS13's Licenses/About screen per REM-G4 — WS14's release checklist verifies both the notice AND the corresponding-source link to the exact `stockfish-18-single` upstream commit).
- **Never call live LLM/engine/dump in tests or CI** (REM-F2/F3) — use the `@chessiant/testkit` `FakeLLMProvider`/`FakeMoveProvider` and committed puzzle fixture; any live "smoke"/contract call is gated behind `RUN_LIVE_CONTRACT=1` and runs nightly on staging only.
- **Endpoint names are exactly DEC-Q** (`profileGet`, `profileUpdateSettings`, `profileDeleteAccount`, `playPersistGame`, `analysisGet`, `analysisRerun`, `tutorGenerateLesson`, `tutorStreamLesson`, `tutorGradeCheck`, `tutorCoachMistake`, `contentGetPuzzles`, `contentGetConcepts`, `learningGradeMove`, `learningStartSession`, `learningGetReviewQueue`, `learningGetConceptCards`, `learningGetCurriculum`; `provisionUser` = Auth `onCreate`). **WS14-owned function names:** `opsLogEvent` (callable), `moveLatencyBeacon` (`onRequest`), `opsGc` (scheduled). (`analysisRetrySweep` is WS08's; `contentIndexHealthCheck` is WS07's — WS14 does NOT build those, correcting the orchestration's earlier `./infra` attribution.)
- **Firestore paths are exactly the canonical owner-rooted layout** (Appendix A); Ops collections `rateLimits/{uid__bucket}`, `idempotencyKeys/{uid__key}`, `llmUsage/{yyyymmdd}`, `metrics/{yyyymmdd}`, `deletionJobs/{uid}` are Functions-only with no client access. WS14's ops functions write `metrics/{yyyymmdd}` (`.counters`, `.events`) and read/GC `rateLimits`/`idempotencyKeys`. The ops-doc shapes WS14 reads (`RateLimitDoc { windowStart; count }`, `IdempotencyDoc { result; createdAt; ttl }`) are WS01's canonical names (REM-B1) — never re-declared.
- **Ownership boundary (REM-A1/E4 + orchestration row):** WS14 creates/edits ONLY `.github/workflows/**`, `.github/actions/**`, `.github/CODEOWNERS`, `e2e/**`, **`functions/src/ops/**`** (the WS14 per-domain barrel `functions/src/ops/index.ts` + its modules — WS14 is the sole writer; WS03 created the empty stub in Wave 1), `docs/ops/**`, `docs/monitoring/**`, `scripts/ci/**`, `.env.example` (REM-F1), and the WS14 deploy/hosting-headers VALUES fragments under `scripts/ci/`. **WS14 never edits** `functions/src/index.ts` (REM-A1; WS03 froze it to re-export `./ops`), `functions/src/lib/**` (REM-E4; WS03 — incl. the metrics/llmUsage write helpers, which moved to WS03 because the Wave-1 wrapper depends on them), `firestore.rules`, `firestore.indexes.json` (REM-A2; WS02), `packages/shared/**`, `packages/testkit/**`, `packages/engine/**`, other `functions/src/**` domains, `firebase.json` (WS01 is the sole hand-editor), or `apps/web/**`. Any shared symbol WS14 needs that is missing is added to `@chessiant/shared` **in WS01** (this plan lists the exact additions to request).
- **Cross-domain consumption (REM-C2 pattern, applied to infra):** WS14's ops modules consume WS03 infra (`callable`, `onRequestAuthed`, `verifyBearer`, `getDb`, `recordLlmUsage`, `checkLlmCeiling`, `utcDayKey`, the metrics-write helper, `AppError`, `makeEnvelope`) by **importing from WS03's `functions/src/lib` barrel** (the published infra surface) and consume types **from `@chessiant/shared`** — never by reaching into another domain's source. The ops barrel is registered for deploy because WS03's frozen `functions/src/index.ts` already contains `export * from './ops'` (REM-A1).
- **`firebase.json` ownership (REM-G2 + critic minor "three plans touch firebase.json"):** **WS01 is the sole hand-editor of `firebase.json`.** WS02 supplies the firestore-block VALUES (rules/indexes filenames) for WS01 to paste; WS14 supplies the hosting-headers VALUES fragment `scripts/ci/firebase.hosting.headers.json` (copied verbatim from PRD §13.1.7, **no COOP/COEP** per REM-G2) and a deploy-targets fragment `scripts/ci/firebase.deploy.targets.json`, plus a `--check` validator `scripts/ci/compose-firebase-json.mjs` that asserts WS01's committed `firebase.json` `hosting.headers` equals the WS14 fragment so drift fails CI. WS14 validates; WS01 pastes the values. The CSP `connect-src`/`worker-src` values are load-bearing for the engine paths and the client-direct chess-api path and must match §13.1.7 verbatim.
- **Root scripts + fake-provider flag are upstream contracts WS14 *invokes* (critic followability finding):** `ci.yml`/`deploy.yml`/`verify-dod.mjs` invoke the root scripts `lint`, `typecheck`, `test`, `build`, `test:emulator`, `verify:themes` — these are **WS01-owned** root `package.json` scripts (request them from WS01 if absent; `verify:themes` must run WS07's DEC-V assertion against the committed `packages/shared/src/lichessThemes.ts` snapshot). The hermetic E2E harness sets `CHESSIANT_FAKE_PROVIDERS=1`, which **WS04** (engine construction → `FakeMoveProvider`) and **WS09** (LLMProvider construction → `FakeLLMProvider`) must honor (request the flag wiring if absent). WS14 does not author these scripts or the fake-swap logic; it depends on them and the Integration checklist verifies they exist.
- **TDD per task:** write the failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). Branch `feat/ws14-cicd-e2e-deploy-obs`; integrate to `main` after the wave.
- **Coverage gate (CI):** ≥80% lines on `functions/src` and on shared chess/profiling/FSRS logic; UI components ≥60%. WS14 enforces the gate in `ci.yml`; it does not author the domain tests that produce the coverage.
- **Definition of Done (whole app, this wave proves it):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green (testkit fixtures + emulator; no live services); emulator integration suite green; `pnpm --filter web build` succeeds; the **hermetic** Playwright happy-path E2E (sign in → play a game → see analysis → do a lesson+drill → see profile update) green against the emulator + testkit fixtures + fakes; `firebase deploy` config validated.

---

## File Structure

WS14 creates/modifies only the following (all within its ownership row):

```
.github/
  workflows/
    ci.yml                      # PR validation: lint, typecheck, test+cov, build, emulator, themes-snapshot, secret-grep, hermetic e2e, preview
    deploy.yml                  # main → staging; tag v* → prod (manual approval Environment)
    nightly-contract.yml        # staging-only live LLM contract test (flag-gated, WS09 test)
  actions/
    setup-pnpm/action.yml       # composite: pnpm+node20+install cache
  CODEOWNERS                    # maps WS14-owned paths
.env.example                    # REM-F1: non-secret config surface (incl. VITE_RECAPTCHA_SITE_KEY) the operator fills
e2e/
  package.json                  # @chessiant/e2e workspace pkg (playwright + axe + firebase-tools + @chessiant/testkit devdeps)
  playwright.config.ts          # webServer = vite preview against emulator; projects
  tsconfig.json
  global-setup.ts               # seeds concepts + testkit puzzle fixture; creates emulator auth user
  fixtures/
    emulatorEnv.ts              # emulator host/port constants + VITE env injection
    seed.ts                     # seeds via @chessiant/testkit harness + fixtures (NO hand-rolled puzzle data)
    testUser.ts                 # creates an emulator Auth user + token
    __tests__/emulatorEnv.test.ts
  pages/
    SignInPage.ts               # POM: sign-in
    PlayPage.ts                 # POM: select alien, play to finish
    AnalysisPage.ts             # POM: open battle debrief
    LearnPage.ts                # POM: lesson + drill
    ProfilePage.ts              # POM: dashboard
    __tests__/poms.smoke.test.ts
  specs/
    happy-path.spec.ts          # the DoD E2E: signin→play→analysis→lesson+drill→profile
    auth-guard.spec.ts          # protected-route redirect when signed out
    a11y-smoke.spec.ts          # axe-core on play + drill (WCAG smoke)
functions/
  src/ops/                      # WS14-owned per-domain barrel + modules (REM-A1; WS03 stubbed it empty in Wave 1)
    yyyymmdd.ts                 # UTC date-key helper for metrics/{yyyymmdd} (local to ops; pure; asserted == WS03 utcDayKey)
    eventNames.ts               # canonical §14.5 EventName union + payload guard (mirrors @chessiant/shared if present)
    metricsCounters.ts          # incrementCounter()/readCounter() over metrics/{yyyymmdd}.counters via WS03 metrics-write iface
    opsLogEvent.ts              # callable: append §14.5 event to metrics/{yyyymmdd}/events (REM-E3)
    moveLatencyBeacon.ts        # onRequest beacon: play.move.latencyMs + engine.primary.failoverRate (§13.3.3)
    opsGc.ts                    # scheduled (03:00 UTC): GC expired rateLimits/* + idempotencyKeys/* (§7.11.2)
    index.ts                    # the ops barrel: re-exports opsLogEvent, moveLatencyBeacon, opsGc (+ cores for tests)
    __tests__/
      yyyymmdd.test.ts
      eventNames.test.ts
      metricsCounters.test.ts
      opsLogEvent.test.ts
      moveLatencyBeacon.test.ts
      opsGc.test.ts
      index.test.ts
      wiring.integration.test.ts
scripts/ci/
  compose-firebase-json.mjs     # validates firebase.json hosting.headers == WS14 fragment (WS01 edits the file)
  firebase.hosting.headers.json # WS14-owned hosting headers/CSP fragment (PRD §13.1.7; NO COOP/COEP per REM-G2)
  firebase.deploy.targets.json  # WS14-owned deploy --only targets per env
  check-bundle-secrets.mjs      # greps web dist/ for forbidden secret-env names → exit 1 on hit
  run-e2e.mjs                   # boots emulators with CHESSIANT_FAKE_PROVIDERS=1 + runs playwright
  verify-dod.mjs                # the single "app works in one go" verifier
  __tests__/
    compose-firebase-json.test.mjs
    check-bundle-secrets.test.mjs
    env-example.test.mjs
    setup-pnpm-action.test.mjs
    ci-workflow.test.mjs
    deploy-workflow.test.mjs
    nightly-workflow.test.mjs
    docs-completeness.test.mjs
    run-e2e.test.mjs
    verify-dod.test.mjs
docs/ops/
  RUNBOOK.md                    # rotation, rollback, deploy, dead-letter re-enqueue, opsGc, bootstrap checklist (REM-F1), v1+v2 coexistence
  RELEASE-CHECKLIST.md          # incl. manual NVDA/VoiceOver a11y pass + stockfish GPL corresponding-source link (REM-G4)
docs/monitoring/
  DASHBOARDS.md                 # Cloud Monitoring dashboards + alert policies (§13.3.3 + §13.3.5 dead-letter)
  METRICS.md                    # metric catalog + §14.5 event payloads (§13.3 / §14.5)
```

**Shared symbols to be ADDED/CONFIRMED by WS01 (request, do not author here):**
- `LlmUsageRecord` (PRD §13.3.4 — consumed by WS03's `recordLlmUsage`; WS14 references it only for `opsLogEvent`'s optional `llm_call` payload). WS01 currently exports `LlmUsageDay`/`MetricsDay`; **request `LlmUsageRecord` be added** (the per-call shape below) so WS03 and WS14 share one definition. (Both WS03 and WS14 consume it but neither WS01 task currently creates it — flagged by the deps critic; this is the explicit request.)
- `MetricsDay` aggregate shape — already exported by WS01 (`{ llmSpendUsd; gamesAnalyzed; drillsGraded; updatedAt }`). WS14 requests two **additive** optional fields: `counters?: Record<string, number>` (WS14-written via `FieldValue.increment`) and the `events` subcollection (not a field) — see Task 4/5.
- `EventName` (the §14.5 event-name union) + `OpsLogEventRequest`/`OpsLogEventResponse` DTOs + `OpsLogEventSchema` (zod), and `MoveLatencyBeaconReq` DTO. If WS01 has not yet exported these, the task adds a local mirror against the declared signature and the integration step (Task 12) verifies the WS01 export matches.
- `ErrorEnvelope`/`ErrorCode` per **PRD §7.2** (REM-C1) — already a WS01/WS03 contract; WS14's `moveLatencyBeacon` error frame and `opsLogEvent` errors use it verbatim (`code: 'UNAUTHENTICATED' | 'INVALID_ARGUMENT' | 'RESOURCE_EXHAUSTED' | …`, `retryable`, `retryAfterMs?`, `requestId`). **Never `RATE_LIMITED`** — that value does not exist in the §7.2 enum.
- `AppConfig`/`FeatureFlags` (PRD §13.2.2) — consumed read-only via WS03's `getConfig()`; WS14 reads `flags.appCheckEnforced` (default false in dev/emulator/test, REM-E2) and `llm.dailyUsdCeiling` only through WS03 helpers, never re-declaring config types.

**Canonical `LlmUsageRecord` (PRD §13.3.4 — to be exported from `@chessiant/shared` by WS01):**
```ts
interface LlmUsageRecord {
  reqId: string; uid: string;
  tier: 'upper' | 'cheap';
  modelId: string;
  purpose: 'lesson' | 'lessonStructure' | 'mistakeLabel' | 'comprehension' | 'coachMistake';
  inputTokens: number; outputTokens: number; cacheReadTokens: number; cacheWriteTokens: number;
  estimatedUsd: number; latencyMs: number; ttftMs?: number; createdAt: number;
}
```

---

## Task 1: UTC date-key helper (`ops/yyyymmdd`)

> **Why local to `ops/`, not `lib/`:** the daily-aggregate writer (`recordLlmUsage`) and its date key (`utcDayKey`) live in WS03's `functions/src/lib/llmCeiling.ts` (REM-E4 — WS14 must not touch `lib/**`). WS14's ops functions write `metrics/{yyyymmdd}.counters`/`.events`, so they need the *same* UTC key. To avoid a cross-`lib` edit while staying drift-free, WS14 keeps a pure, self-contained copy under its own `ops/` dir whose behavior is asserted identical to WS03's `utcDayKey` (the integration step Task 12 confirms equal output).

**Files:**
- Create: `functions/src/ops/yyyymmdd.ts`
- Test: `functions/src/ops/__tests__/yyyymmdd.test.ts`

**Interfaces:**
- Consumes: (none)
- Produces: `export function yyyymmdd(d?: Date): string` — returns the UTC date key `"YYYYMMDD"` used for `metrics/{yyyymmdd}` (DEC-T; resets at UTC midnight by key rollover). Output must match WS03's `utcDayKey` exactly.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/ops/__tests__/yyyymmdd.test.ts
import { describe, it, expect } from 'vitest';
import { yyyymmdd } from '../yyyymmdd';

describe('yyyymmdd', () => {
  it('formats a UTC date as YYYYMMDD', () => {
    expect(yyyymmdd(new Date('2026-06-27T13:45:00Z'))).toBe('20260627');
  });
  it('uses UTC, not local time, across the day boundary', () => {
    expect(yyyymmdd(new Date('2026-06-27T23:30:00Z'))).toBe('20260627');
    expect(yyyymmdd(new Date('2026-06-28T00:30:00Z'))).toBe('20260628');
  });
  it('zero-pads month and day', () => {
    expect(yyyymmdd(new Date('2026-01-05T00:00:00Z'))).toBe('20260105');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/yyyymmdd.test.ts`
Expected: FAIL — `Cannot find module '../yyyymmdd'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/yyyymmdd.ts
/** UTC date key "YYYYMMDD" for daily Ops docs (DEC-T; resets at UTC midnight by key rollover).
 *  MUST produce identical output to WS03 functions/src/lib/llmCeiling.ts `utcDayKey`. */
export function yyyymmdd(d: Date = new Date()): string {
  const y = d.getUTCFullYear();
  const m = String(d.getUTCMonth() + 1).padStart(2, '0');
  const day = String(d.getUTCDate()).padStart(2, '0');
  return `${y}${m}${day}`;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/yyyymmdd.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/yyyymmdd.ts functions/src/ops/__tests__/yyyymmdd.test.ts
git commit -m "feat(ops): add UTC yyyymmdd date-key helper for daily metrics docs"
```

---

## Task 2: Canonical §14.5 event-name union + payload guard (`ops/eventNames`)

**Files:**
- Create: `functions/src/ops/eventNames.ts`
- Test: `functions/src/ops/__tests__/eventNames.test.ts`

**Interfaces:**
- Consumes: `EventName` from `@chessiant/shared` if WS01 exports it (request it); otherwise this file declares the canonical union and the integration step (Task 12) swaps to the shared import. The union is the §14.5 catalog so WS05's `analytics.logEvent()` and WS11–13 emit names that the sink accepts.
- Produces:
  - `export type EventName = …` — the §14.5 union.
  - `export const EVENT_NAMES: readonly EventName[]`.
  - `export function isEventName(x: unknown): x is EventName`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/ops/__tests__/eventNames.test.ts
import { describe, it, expect } from 'vitest';
import { EVENT_NAMES, isEventName } from '../eventNames';

describe('eventNames', () => {
  it('includes every §14.5 client/server event', () => {
    for (const n of [
      'game_started','game_finished','session_started','engine_call','engine_failover','engine_error',
      'analysis_started','analysis_completed','analysis_failed','mistake_labeled',
      'lesson_started','lesson_completed','drill_graded','card_reviewed',
      'concept_mastered','concept_reopened','profile_updated','llm_call',
    ]) {
      expect(EVENT_NAMES).toContain(n);
    }
  });
  it('isEventName accepts a known name and rejects an unknown one', () => {
    expect(isEventName('drill_graded')).toBe(true);
    expect(isEventName('not_a_real_event')).toBe(false);
    expect(isEventName(42)).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/eventNames.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/eventNames.ts
// Canonical §14.5 success-metric events. Mirror of @chessiant/shared EventName;
// if WS01 exports EventName, replace this local union with `import type { EventName } from '@chessiant/shared'`.
export type EventName =
  | 'game_started' | 'game_finished' | 'session_started'
  | 'engine_call' | 'engine_failover' | 'engine_error'
  | 'analysis_started' | 'analysis_completed' | 'analysis_failed' | 'mistake_labeled'
  | 'lesson_started' | 'lesson_completed' | 'drill_graded' | 'card_reviewed'
  | 'concept_mastered' | 'concept_reopened' | 'profile_updated' | 'llm_call';

export const EVENT_NAMES: readonly EventName[] = [
  'game_started', 'game_finished', 'session_started',
  'engine_call', 'engine_failover', 'engine_error',
  'analysis_started', 'analysis_completed', 'analysis_failed', 'mistake_labeled',
  'lesson_started', 'lesson_completed', 'drill_graded', 'card_reviewed',
  'concept_mastered', 'concept_reopened', 'profile_updated', 'llm_call',
] as const;

const SET = new Set<string>(EVENT_NAMES as readonly string[]);
export function isEventName(x: unknown): x is EventName {
  return typeof x === 'string' && SET.has(x);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/eventNames.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/eventNames.ts functions/src/ops/__tests__/eventNames.test.ts
git commit -m "feat(ops): add canonical §14.5 EventName union + isEventName guard"
```

---

## Task 3: Metrics counter writer over `metrics/{yyyymmdd}.counters` (`ops/metricsCounters`)

> This is the only `metrics/{yyyymmdd}` mutation WS14 performs directly (the daily `llmSpendUsd` aggregate + `llmUsage` rows are WS03's). It uses `FieldValue.increment` for lock-free, additive counters (`play.move.*`, `engine.*`) so concurrent beacons/events never lose updates. It writes through the same `getDb()` WS03 publishes.

**Files:**
- Create: `functions/src/ops/metricsCounters.ts`
- Test: `functions/src/ops/__tests__/metricsCounters.test.ts`

**Interfaces:**
- Consumes: `yyyymmdd` (Task 1); `firebase-admin/firestore` `Firestore`, `FieldValue`. (The DB handle is passed in for testability; production callers pass WS03's `getDb()`.) `MetricsDay` shape from `@chessiant/shared` (WS01 — the doc this writes into; WS14 only ever touches the additive `counters` map + `updatedAt`).
- Produces:
  - `export async function incrementCounter(db: Firestore, name: string, by?: number, now?: Date): Promise<void>` — bumps `metrics/{yyyymmdd}.counters[name]`.
  - `export async function readCounter(db: Firestore, name: string, now?: Date): Promise<number>` — current value (0 if absent).

- [ ] **Step 1: Write the failing test (Firestore emulator via testkit)**

```ts
// functions/src/ops/__tests__/metricsCounters.test.ts
import { describe, it, expect, afterAll, beforeEach } from 'vitest';
import { initializeApp, deleteApp } from 'firebase-admin/app';
import { getFirestore } from 'firebase-admin/firestore';
import { incrementCounter, readCounter } from '../metricsCounters';

process.env.FIRESTORE_EMULATOR_HOST = process.env.FIRESTORE_EMULATOR_HOST ?? '127.0.0.1:8080';
const app = initializeApp({ projectId: 'chessiant-test' }, 'metricsCounters-test');
const db = getFirestore(app);
const NOW = new Date('2026-06-27T10:00:00Z');

afterAll(async () => { await deleteApp(app); });
beforeEach(async () => { await db.doc('metrics/20260627').delete().catch(() => {}); });

describe('metricsCounters', () => {
  it('readCounter returns 0 when the day doc is absent', async () => {
    expect(await readCounter(db, 'play.move.samples', NOW)).toBe(0);
  });
  it('incrementCounter bumps a named counter (default by=1)', async () => {
    await incrementCounter(db, 'play.move.samples', 1, NOW);
    await incrementCounter(db, 'play.move.samples', 2, NOW);
    expect(await readCounter(db, 'play.move.samples', NOW)).toBe(3);
  });
  it('concurrent increments do not lose updates (FieldValue.increment)', async () => {
    await Promise.all(Array.from({ length: 10 }, () => incrementCounter(db, 'engine.call.count', 1, NOW)));
    expect(await readCounter(db, 'engine.call.count', NOW)).toBe(10);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/metricsCounters.test.ts"`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/metricsCounters.ts
import { Firestore, FieldValue } from 'firebase-admin/firestore';
import { yyyymmdd } from './yyyymmdd';

const ref = (db: Firestore, now: Date) => db.doc(`metrics/${yyyymmdd(now)}`);

/** Bump metrics/{yyyymmdd}.counters[name] by `by` (default 1), additively and lock-free. */
export async function incrementCounter(db: Firestore, name: string, by = 1, now: Date = new Date()): Promise<void> {
  await ref(db, now).set(
    { counters: { [name]: FieldValue.increment(by) }, updatedAt: Date.now() },
    { merge: true },
  );
}

/** Current metrics/{yyyymmdd}.counters[name] (0 if the day doc or key is absent). */
export async function readCounter(db: Firestore, name: string, now: Date = new Date()): Promise<number> {
  const snap = await ref(db, now).get();
  return snap.exists ? ((snap.data()?.counters?.[name] as number) ?? 0) : 0;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/metricsCounters.test.ts"`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/metricsCounters.ts functions/src/ops/__tests__/metricsCounters.test.ts
git commit -m "feat(ops): add lock-free metrics/{yyyymmdd}.counters writer/reader"
```

---

## Task 4: `opsLogEvent` callable — the §14.5 analytics sink (REM-E3)

**Files:**
- Create: `functions/src/ops/opsLogEvent.ts`
- Test: `functions/src/ops/__tests__/opsLogEvent.test.ts`

**Interfaces:**
- Consumes: WS03 `callable` wrapper + `HandlerCtx<TReq>` (from `functions/src/lib` — the SINGLE canonical wrapper signature `callable<Req,Res>({ name, schema, bucket, requireAuth?, idempotent?, handler:(ctx)=>Promise<Res> })` where `ctx = { uid, email, token, reqId, log, raw, data }`); `getDb` (WS03); `isEventName` (Task 2); `incrementCounter` (Task 3); `yyyymmdd` (Task 1). Request/response DTOs from `@chessiant/shared` (request `OpsLogEventRequest`/`OpsLogEventResponse` from WS01; local mirror below). The WS03 wrapper enforces auth + App Check (App Check **default OFF** in dev/emulator/test per REM-E2 so this passes hermetically) + rate limiting (bucket `opsLogEvent`) + the §7.2 `ErrorEnvelope` (codes from the §7.2 enum — `INVALID_ARGUMENT`, never `RATE_LIMITED`).
- Produces:
  - `export async function handleOpsLogEvent(db, uid, body, now?): Promise<OpsLogEventResponse>` — validates the event name, appends `metrics/{yyyymmdd}/events/{auto}` `{ name, uid, ts, props }`, and bumps `metrics/{yyyymmdd}.counters['event.'+name]`. The testable core.
  - `export const opsLogEvent` — the WS03 `callable`-wrapped deploy export.
- DTO (request from WS01; mirror here until exported):
```ts
interface OpsLogEventRequest { name: EventName; props?: Record<string, string | number | boolean | null> }
interface OpsLogEventResponse { ok: true }
```

> **Why a callable, not GA4 (REM-E3):** MVP is analytics-light — no third-party analytics, no GA4 in the stack or CSP. The single `opsLogEvent` callable is the client→server event path; WS05's `analytics.logEvent(name, props)` util calls it; WS11–13 emit at the named §14.5 events. Server-originated events (`analysis_*`, `mistake_labeled`, `llm_call`) are written by their owning domains via the same `metrics/{yyyymmdd}` doc — WS14 only owns this client sink + the catalog docs. (Resolves the stress finding "Client-side analytics / 14.5 event instrumentation — no ingest endpoint": this callable IS the owned ingest endpoint.)

- [ ] **Step 1: Write the failing test (Firestore emulator via testkit)**

```ts
// functions/src/ops/__tests__/opsLogEvent.test.ts
import { describe, it, expect, afterAll, beforeEach } from 'vitest';
import { initializeApp, deleteApp } from 'firebase-admin/app';
import { getFirestore } from 'firebase-admin/firestore';
import { handleOpsLogEvent } from '../opsLogEvent';
import { readCounter } from '../metricsCounters';

process.env.FIRESTORE_EMULATOR_HOST = process.env.FIRESTORE_EMULATOR_HOST ?? '127.0.0.1:8080';
const app = initializeApp({ projectId: 'chessiant-test' }, 'opsLogEvent-test');
const db = getFirestore(app);
const NOW = new Date('2026-06-27T10:00:00Z');

afterAll(async () => { await deleteApp(app); });
beforeEach(async () => {
  await db.doc('metrics/20260627').delete().catch(() => {});
  const ev = await db.collection('metrics/20260627/events').get();
  await Promise.all(ev.docs.map((d) => d.ref.delete()));
});

describe('handleOpsLogEvent', () => {
  it('appends an event row and bumps the per-name counter', async () => {
    const res = await handleOpsLogEvent(db, 'u1', { name: 'game_started', props: { botStrengthElo: 800 } }, NOW);
    expect(res).toEqual({ ok: true });
    const ev = await db.collection('metrics/20260627/events').get();
    expect(ev.size).toBe(1);
    expect(ev.docs[0].data()).toMatchObject({ name: 'game_started', uid: 'u1', props: { botStrengthElo: 800 } });
    expect(await readCounter(db, 'event.game_started', NOW)).toBe(1);
  });
  it('rejects an unknown event name with INVALID_ARGUMENT', async () => {
    await expect(handleOpsLogEvent(db, 'u1', { name: 'totally_fake' as any }, NOW))
      .rejects.toMatchObject({ code: 'INVALID_ARGUMENT' });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/opsLogEvent.test.ts"`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/opsLogEvent.ts
import { Firestore } from 'firebase-admin/firestore';
import type { EventName } from './eventNames';
import { isEventName } from './eventNames';
import { incrementCounter } from './metricsCounters';
import { yyyymmdd } from './yyyymmdd';

export interface OpsLogEventRequest { name: EventName; props?: Record<string, string | number | boolean | null> }
export interface OpsLogEventResponse { ok: true }

/** Core sink: append metrics/{yyyymmdd}/events/{auto} and bump the per-name counter (§14.5). */
export async function handleOpsLogEvent(
  db: Firestore, uid: string, body: OpsLogEventRequest, now: Date = new Date(),
): Promise<OpsLogEventResponse> {
  if (!isEventName(body?.name)) {
    // Surfaced as ErrorEnvelope §7.2 INVALID_ARGUMENT by the WS03 wrapper (never RATE_LIMITED, REM-C1).
    throw Object.assign(new Error(`invalid event name: ${String(body?.name)}`), { code: 'INVALID_ARGUMENT' });
  }
  const props = body.props ?? {};
  await db.collection(`metrics/${yyyymmdd(now)}/events`).add({ name: body.name, uid, ts: now.getTime(), props });
  await incrementCounter(db, `event.${body.name}`, 1, now);
  return { ok: true };
}

// ── Deploy export via the WS03 callable wrapper (imported, never edited here). ──
// The WS03 wrapper applies auth + App Check (default OFF in dev/emulator/test, REM-E2),
// Zod validation, rate limiting (bucket 'opsLogEvent'), and §7.2 ErrorEnvelope mapping.
import { callable, getDb } from '../lib';                       // WS03-owned barrel
import { OpsLogEventSchema } from '@chessiant/shared/schemas';  // WS01 zod schema (request if absent)

export const opsLogEvent = callable<OpsLogEventRequest, OpsLogEventResponse>({
  name: 'opsLogEvent',
  schema: OpsLogEventSchema,
  bucket: 'opsLogEvent',
  requireAuth: true,
  handler: (ctx) => handleOpsLogEvent(getDb(), ctx.uid, ctx.data),
});
```

> If WS01 has not yet exported `OpsLogEventSchema`/`OpsLogEventRequest`, keep `handleOpsLogEvent` (fully tested) and gate the `opsLogEvent` export behind a `// @ws01-integration` comment; Task 12 verifies the schema import resolves and that the ops barrel re-exports it. WS14 never edits `functions/src/index.ts` — WS03's frozen aggregator already contains `export * from './ops'` (REM-A1). The handler is written to WS03's actual `(ctx)` single-arg signature (deps critic: "WS03 produces exactly one wrapper `(ctx)` — consuming plans must match it"); do NOT use `(data, ctx)` or `(req, ctx)` forms.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/opsLogEvent.test.ts"`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/opsLogEvent.ts functions/src/ops/__tests__/opsLogEvent.test.ts
git commit -m "feat(ops): add opsLogEvent §14.5 analytics-sink callable (REM-E3)"
```

---

## Task 5: Move-latency beacon endpoint (`play.move.latencyMs`)

**Files:**
- Create: `functions/src/ops/moveLatencyBeacon.ts`
- Test: `functions/src/ops/__tests__/moveLatencyBeacon.test.ts`

**Interfaces:**
- Consumes: `incrementCounter` (Task 3); WS03 `onRequestAuthed` SSE/onRequest wrapper (which internally calls `verifyBearer(req)` — extracting `req.headers.authorization` itself — and handles CORS preflight, App Check, and §7.2 error frames). `MoveLatencyBeaconReq` DTO (request from WS01): `{ latencyMs: number; provider: 'chessapi' | 'wasm'; op: 'getMove' | 'analyze'; depth?: number; ok: boolean; failover?: boolean }`.
- Produces: `export const moveLatencyBeacon` (built via WS03 `onRequestAuthed`) and the testable core `export async function handleMoveLatency(db, uid, body, now?): Promise<void>` — records `play.move.latencyMs` samples + `engine.primary.failoverRate` numerator/denominator into `metrics/{yyyymmdd}.counters` (client-sampled per §13.3.3). The core is unit-tested without HTTP.

> **verifyBearer signature (deps-blocker fix):** WS03 standardized `verifyBearer(req): Promise<{ uid, email, token }>` (extracts the Authorization header internally), and the `onRequestAuthed` wrapper calls it. WS14 uses the **wrapper** (`onRequestAuthed`) rather than calling `verifyBearer` directly, so there is no argument-shape mismatch (the deps critic flagged WS09/WS14 passing the wrong arg shape; using the wrapper sidesteps it entirely).

- [ ] **Step 1: Write the failing test (Firestore emulator via testkit)**

```ts
// functions/src/ops/__tests__/moveLatencyBeacon.test.ts
import { describe, it, expect, afterAll, beforeEach } from 'vitest';
import { initializeApp, deleteApp } from 'firebase-admin/app';
import { getFirestore } from 'firebase-admin/firestore';
import { handleMoveLatency } from '../moveLatencyBeacon';

process.env.FIRESTORE_EMULATOR_HOST = process.env.FIRESTORE_EMULATOR_HOST ?? '127.0.0.1:8080';
const app = initializeApp({ projectId: 'chessiant-test' }, 'beacon-test');
const db = getFirestore(app);
const NOW = new Date('2026-06-27T10:00:00Z');

afterAll(async () => { await deleteApp(app); });
beforeEach(async () => { await db.doc('metrics/20260627').delete().catch(() => {}); });

describe('handleMoveLatency', () => {
  it('counts a move-latency sample and the engine-call denominator', async () => {
    await handleMoveLatency(db, 'u1', { latencyMs: 900, provider: 'chessapi', op: 'getMove', depth: 12, ok: true }, NOW);
    const c = (await db.doc('metrics/20260627').get()).data()?.counters ?? {};
    expect(c['play.move.samples']).toBe(1);
    expect(c['play.move.latencyMs.sum']).toBe(900);
    expect(c['engine.call.count']).toBe(1);
  });
  it('counts a failover toward the failover-rate numerator', async () => {
    await handleMoveLatency(db, 'u1', { latencyMs: 2100, provider: 'wasm', op: 'getMove', ok: true, failover: true }, NOW);
    const c = (await db.doc('metrics/20260627').get()).data()?.counters ?? {};
    expect(c['engine.failover.count']).toBe(1);
    expect(c['engine.call.count']).toBe(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/moveLatencyBeacon.test.ts"`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/moveLatencyBeacon.ts
import { Firestore } from 'firebase-admin/firestore';
import type { MoveLatencyBeaconReq } from '@chessiant/shared'; // request from WS01 if absent
import { incrementCounter } from './metricsCounters';

/** Core beacon recorder (PRD §13.3.3 play.move.latencyMs + engine.primary.failoverRate). */
export async function handleMoveLatency(
  db: Firestore, _uid: string, body: MoveLatencyBeaconReq, now: Date = new Date(),
): Promise<void> {
  await incrementCounter(db, 'play.move.samples', 1, now);
  await incrementCounter(db, 'play.move.latencyMs.sum', Math.max(0, Math.round(body.latencyMs)), now);
  await incrementCounter(db, 'engine.call.count', 1, now);
  if (body.failover) await incrementCounter(db, 'engine.failover.count', 1, now);
}

// ── Deploy export via the WS03 onRequestAuthed wrapper (imported, never edited here). ──
// onRequestAuthed handles CORS preflight (204), verifyBearer(req), App Check (default OFF in
// dev/emulator/test, REM-E2), and §7.2 ErrorEnvelope error frames. Region us-central1.
import { onRequestAuthed, getDb } from '../lib'; // WS03-owned barrel

export const moveLatencyBeacon = onRequestAuthed({
  name: 'moveLatencyBeacon',
  region: 'us-central1',
  handler: async (ctx, res) => {
    await handleMoveLatency(getDb(), ctx.uid, ctx.body as MoveLatencyBeaconReq);
    res.status(204).end();
  },
});
```

> If WS03 has not yet published `onRequestAuthed`/`getDb` at integration time, keep `handleMoveLatency` (fully tested) and gate the HTTP export behind a `// @ws03-integration` comment; Task 12 verifies the wrapper import resolves. The export of `moveLatencyBeacon` reaches deploy via WS03's frozen `functions/src/index.ts` `export * from './ops'` — WS14 does not edit that file (REM-A1).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/moveLatencyBeacon.test.ts"`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/moveLatencyBeacon.ts functions/src/ops/__tests__/moveLatencyBeacon.test.ts
git commit -m "feat(ops): add move-latency beacon core + onRequestAuthed wrapper (PRD §13.3.3)"
```

---

## Task 6: `opsGc` scheduled GC of `rateLimits` + `idempotencyKeys` (§7.11.2)

> **Coverage finding fix:** §7.14 lists `opsGc` (daily 03:00 UTC — GC expired `rateLimits/*` + `idempotencyKeys/*` past TTL) as a canonical MVP function with no owner; the orchestration's `./infra` seam attributed it to WS14. This task builds it. Without it the Ops collections grow unbounded. (`contentIndexHealthCheck` is WS07's; `analysisRetrySweep` is WS08's — WS14 does NOT build those. The §13.3.5 5-min stuck-non-terminal-job dead-letter monitor is reconciled into WS08's `analysisRetrySweep` per the coverage finding; WS14 only documents the dead-letter alert + re-enqueue runbook and emits the `analysis.deadletter.count` metric catalog entry in Task 21.)

**Files:**
- Create: `functions/src/ops/opsGc.ts`
- Test: `functions/src/ops/__tests__/opsGc.test.ts`

**Interfaces:**
- Consumes: `getDb` (WS03); `incrementCounter` (Task 3); `firebase-functions/v2/scheduler` `onSchedule`. The TTL semantics from WS01's canonical ops-doc shapes (`RateLimitDoc.windowStart`, `IdempotencyDoc.ttl` — never re-declared) and the rate-limit window/idempotency TTL from `AppConfig` (read via WS03 `getConfig()` — WS14 never re-declares config types).
- Produces:
  - `export async function gcExpired(db, now?): Promise<{ rateLimitsDeleted: number; idempotencyDeleted: number }>` — deletes `rateLimits/*` whose `windowStart` is older than the longest rate-limit window and `idempotencyKeys/*` whose `ttl` is in the past; records `ops.gc.deleted` counter. The testable core.
  - `export const opsGc` — the `onSchedule('0 3 * * *', …)` deploy export (region `us-central1`).

- [ ] **Step 1: Write the failing test (Firestore emulator via testkit)**

```ts
// functions/src/ops/__tests__/opsGc.test.ts
import { describe, it, expect, afterAll, beforeEach } from 'vitest';
import { initializeApp, deleteApp } from 'firebase-admin/app';
import { getFirestore, Timestamp } from 'firebase-admin/firestore';
import { gcExpired } from '../opsGc';

process.env.FIRESTORE_EMULATOR_HOST = process.env.FIRESTORE_EMULATOR_HOST ?? '127.0.0.1:8080';
const app = initializeApp({ projectId: 'chessiant-test' }, 'opsGc-test');
const db = getFirestore(app);
const NOW = new Date('2026-06-27T03:00:00Z');

afterAll(async () => { await deleteApp(app); });
beforeEach(async () => {
  for (const col of ['rateLimits', 'idempotencyKeys']) {
    const s = await db.collection(col).get();
    await Promise.all(s.docs.map((d) => d.ref.delete()));
  }
});

describe('gcExpired', () => {
  it('deletes expired idempotency keys and stale rate-limit buckets but keeps fresh ones', async () => {
    // Stale idempotency key (ttl in the past) + fresh one (ttl in the future).
    await db.doc('idempotencyKeys/u1__old').set({ result: {}, createdAt: Timestamp.fromMillis(NOW.getTime() - 86_400_000), ttl: Timestamp.fromMillis(NOW.getTime() - 1000) });
    await db.doc('idempotencyKeys/u1__new').set({ result: {}, createdAt: Timestamp.fromMillis(NOW.getTime()), ttl: Timestamp.fromMillis(NOW.getTime() + 86_400_000) });
    // Stale rate-limit bucket (windowStart far in the past) + fresh one (current window).
    await db.doc('rateLimits/u1__play').set({ windowStart: Timestamp.fromMillis(NOW.getTime() - 86_400_000), count: 3 });
    await db.doc('rateLimits/u1__now').set({ windowStart: Timestamp.fromMillis(NOW.getTime()), count: 1 });

    const r = await gcExpired(db, NOW);
    expect(r.idempotencyDeleted).toBe(1);
    expect(r.rateLimitsDeleted).toBe(1);
    expect((await db.doc('idempotencyKeys/u1__new').get()).exists).toBe(true);
    expect((await db.doc('idempotencyKeys/u1__old').get()).exists).toBe(false);
    expect((await db.doc('rateLimits/u1__now').get()).exists).toBe(true);
    expect((await db.doc('rateLimits/u1__play').get()).exists).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/opsGc.test.ts"`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/opsGc.ts
import { Firestore } from 'firebase-admin/firestore';
import { incrementCounter } from './metricsCounters';

// Longest rate-limit window across DEC-T buckets is well under 1 day; GC anything older
// than 24h to be safe (buckets are recreated on next use). Idempotency keys carry an
// explicit `ttl` (DEC, §7.11.2) so we GC strictly past-ttl rows.
const RATE_LIMIT_MAX_AGE_MS = 24 * 60 * 60 * 1000;

/** Core GC: delete expired idempotencyKeys (past ttl) + stale rateLimits (windowStart older than max age). */
export async function gcExpired(
  db: Firestore, now: Date = new Date(),
): Promise<{ rateLimitsDeleted: number; idempotencyDeleted: number }> {
  let idempotencyDeleted = 0;
  let rateLimitsDeleted = 0;

  const expiredIdem = await db.collection('idempotencyKeys').where('ttl', '<', now).get();
  for (const d of expiredIdem.docs) { await d.ref.delete(); idempotencyDeleted++; }

  const cutoff = new Date(now.getTime() - RATE_LIMIT_MAX_AGE_MS);
  const staleRl = await db.collection('rateLimits').where('windowStart', '<', cutoff).get();
  for (const d of staleRl.docs) { await d.ref.delete(); rateLimitsDeleted++; }

  await incrementCounter(db, 'ops.gc.deleted', idempotencyDeleted + rateLimitsDeleted, now);
  return { rateLimitsDeleted, idempotencyDeleted };
}

// ── Deploy export: daily 03:00 UTC scheduled function. ──
import { onSchedule } from 'firebase-functions/v2/scheduler';
import { getDb } from '../lib'; // WS03-owned barrel

export const opsGc = onSchedule(
  { schedule: '0 3 * * *', timeZone: 'Etc/UTC', region: 'us-central1' },
  async () => { await gcExpired(getDb()); },
);
```

> The `rateLimits`/`idempotencyKeys` queries use single-field range filters (`ttl`, `windowStart`) which Firestore auto-provisions — no `firestore.indexes.json` change required (and WS14 cannot edit it; if a composite were ever needed it is a WS02 change-request per REM-A2).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec firebase emulators:exec --only firestore "vitest run src/ops/__tests__/opsGc.test.ts"`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/opsGc.ts functions/src/ops/__tests__/opsGc.test.ts
git commit -m "feat(ops): add daily opsGc of expired rateLimits + idempotencyKeys (§7.11.2)"
```

---

## Task 7: Ops domain barrel export (`functions/src/ops/index.ts`)

> **REM-A1:** WS14 owns and is the sole writer of `functions/src/ops/index.ts`. WS03 created it in Wave 1 as an empty stub (`export {}`) so its frozen `functions/src/index.ts` (`export * from './ops'`) typechecks; WS14 now fills it. WS14 never edits `functions/src/index.ts`.

**Files:**
- Modify: `functions/src/ops/index.ts` (replace WS03's `export {}` stub)
- Test: `functions/src/ops/__tests__/index.test.ts`

**Interfaces:**
- Consumes: all of Tasks 1–6.
- Produces: the deploy exports (`opsLogEvent`, `moveLatencyBeacon`, `opsGc`) plus the testable cores/helpers re-exported for cross-domain consumers and tests.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/ops/__tests__/index.test.ts
import { describe, it, expect } from 'vitest';
import * as ops from '../index';

describe('ops barrel', () => {
  it('re-exports the deploy functions WS03 index.ts aggregates', () => {
    for (const name of ['opsLogEvent', 'moveLatencyBeacon', 'opsGc']) {
      expect(ops).toHaveProperty(name);
    }
  });
  it('re-exports the testable cores + helpers consumers may import', () => {
    for (const name of ['handleOpsLogEvent', 'handleMoveLatency', 'gcExpired', 'incrementCounter', 'readCounter', 'yyyymmdd', 'isEventName']) {
      expect(ops).toHaveProperty(name);
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/index.test.ts`
Expected: FAIL — the stub barrel exports nothing.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/ops/index.ts — WS14 per-domain barrel (REM-A1). WS03's index.ts does `export * from './ops'`.
export * from './yyyymmdd';
export * from './eventNames';
export * from './metricsCounters';
export * from './opsLogEvent';
export * from './moveLatencyBeacon';
export * from './opsGc';
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/index.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/index.ts functions/src/ops/__tests__/index.test.ts
git commit -m "feat(ops): fill the ops per-domain barrel (opsLogEvent/moveLatencyBeacon/opsGc) (REM-A1)"
```

---

## Task 8: Built-bundle secret-leak grep (`check-bundle-secrets.mjs`)

**Files:**
- Create: `scripts/ci/check-bundle-secrets.mjs`
- Test: `scripts/ci/__tests__/check-bundle-secrets.test.mjs`

**Interfaces:**
- Consumes: (none — scans a built `dist/` dir for forbidden tokens).
- Produces: `export async function scanForSecrets(distDir: string): Promise<{ ok: boolean; hits: Array<{ file: string; token: string }> }>` and a CLI entrypoint that exits non-zero on any hit. Forbidden tokens = the secret-env NAMES that must never appear in the client bundle (M0 DoD #4): `ANTHROPIC_API_KEY_UPPER`, `ANTHROPIC_API_KEY_CHEAP`, `ENGINE_API_KEY_PRIMARY`, plus any literal Anthropic key prefix `sk-ant-`. **`VITE_RECAPTCHA_SITE_KEY` is intentionally NOT forbidden** — it is a public, non-secret App Check value baked into the bundle (REM-E2).

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/check-bundle-secrets.test.mjs
import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { mkdtemp, writeFile, rm, mkdir } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { scanForSecrets } from '../check-bundle-secrets.mjs';

let dir;
beforeEach(async () => { dir = await mkdtemp(join(tmpdir(), 'cbs-')); await mkdir(join(dir, 'assets'), { recursive: true }); });
afterEach(async () => { await rm(dir, { recursive: true, force: true }); });

describe('scanForSecrets', () => {
  it('passes a clean bundle (and a public reCAPTCHA site key is allowed)', async () => {
    await writeFile(join(dir, 'assets', 'app.js'), 'const k = import.meta.env.VITE_RECAPTCHA_SITE_KEY; console.log("hi");');
    const r = await scanForSecrets(dir);
    expect(r.ok).toBe(true);
    expect(r.hits).toHaveLength(0);
  });
  it('flags a leaked secret-env name', async () => {
    await writeFile(join(dir, 'assets', 'app.js'), 'const k = process.env.ANTHROPIC_API_KEY_UPPER;');
    const r = await scanForSecrets(dir);
    expect(r.ok).toBe(false);
    expect(r.hits[0].token).toBe('ANTHROPIC_API_KEY_UPPER');
  });
  it('flags a literal sk-ant- key prefix', async () => {
    await writeFile(join(dir, 'assets', 'leak.js'), 'const k = "sk-ant-abc123";');
    const r = await scanForSecrets(dir);
    expect(r.ok).toBe(false);
    expect(r.hits.some((h) => h.token === 'sk-ant-')).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/check-bundle-secrets.test.mjs`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```js
// scripts/ci/check-bundle-secrets.mjs
import { readdir, readFile, stat } from 'node:fs/promises';
import { join } from 'node:path';

export const FORBIDDEN = ['ANTHROPIC_API_KEY_UPPER', 'ANTHROPIC_API_KEY_CHEAP', 'ENGINE_API_KEY_PRIMARY', 'sk-ant-'];

async function* walk(dir) {
  for (const name of await readdir(dir)) {
    const p = join(dir, name);
    const s = await stat(p);
    if (s.isDirectory()) yield* walk(p);
    else yield p;
  }
}

/** Scan a built dist/ for forbidden secret tokens (M0 DoD #4). VITE_RECAPTCHA_SITE_KEY is allowed (public, REM-E2). */
export async function scanForSecrets(distDir) {
  const hits = [];
  for await (const file of walk(distDir)) {
    const text = await readFile(file, 'utf8').catch(() => '');
    for (const token of FORBIDDEN) if (text.includes(token)) hits.push({ file, token });
  }
  return { ok: hits.length === 0, hits };
}

// CLI: node scripts/ci/check-bundle-secrets.mjs apps/web/dist
if (import.meta.url === `file://${process.argv[1]}`) {
  const dist = process.argv[2] ?? 'apps/web/dist';
  const r = await scanForSecrets(dist);
  if (!r.ok) {
    for (const h of r.hits) console.error(`SECRET LEAK: ${h.token} in ${h.file}`);
    process.exit(1);
  }
  console.log(`OK: no forbidden secrets in ${dist}`);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/check-bundle-secrets.test.mjs`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add scripts/ci/check-bundle-secrets.mjs scripts/ci/__tests__/check-bundle-secrets.test.mjs
git commit -m "feat(ci): add built-bundle secret-leak grep (M0 DoD #4)"
```

---

## Task 9: `firebase.json` hosting-headers validator + WS14 fragments (REM-G2)

**Files:**
- Create: `scripts/ci/firebase.hosting.headers.json`
- Create: `scripts/ci/firebase.deploy.targets.json`
- Create: `scripts/ci/compose-firebase-json.mjs`
- Test: `scripts/ci/__tests__/compose-firebase-json.test.mjs`

**Interfaces:**
- Consumes: WS01's committed `firebase.json` (read-only — the `--check` mode reads its `hosting.headers` and asserts equality against the WS14 fragment so drift fails CI; **WS01 is the only hand-editor of `firebase.json`**). The hosting-headers fragment is copied **verbatim from PRD §13.1.7** and, per REM-G2, **omits COOP/COEP** (default stockfish.js is single-threaded; headers are only added if multi-threaded WASM is later enabled — documented off by default).
- Produces: `export function composeFirebaseJson(skeleton, headersFragment, targetsFragment): object` (pure merge, used by WS01 to paste values) + a CLI `--check` mode that exits non-zero if the committed `firebase.json` `hosting.headers` ≠ the WS14 fragment.

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/compose-firebase-json.test.mjs
import { describe, it, expect } from 'vitest';
import { composeFirebaseJson } from '../compose-firebase-json.mjs';

const headers = [
  { source: '**', headers: [
    { key: 'X-Content-Type-Options', value: 'nosniff' },
    { key: 'Content-Security-Policy', value: "default-src 'self'" },
  ]},
];
const targets = { staging: ['hosting','functions','firestore:rules','firestore:indexes'] };

describe('composeFirebaseJson', () => {
  it('injects the WS14 hosting headers into the skeleton', () => {
    const out = composeFirebaseJson({ hosting: { public: 'apps/web/dist' } }, headers, targets);
    expect(out.hosting.headers).toEqual(headers);
  });
  it('preserves the skeleton public dir', () => {
    const out = composeFirebaseJson({ hosting: { public: 'apps/web/dist' } }, headers, targets);
    expect(out.hosting.public).toBe('apps/web/dist');
  });
  it('does not set COOP/COEP globally (PRD §13.1.7 + REM-G2 single-thread decision)', () => {
    const out = composeFirebaseJson({ hosting: { public: 'apps/web/dist' } }, headers, targets);
    const keys = out.hosting.headers.flatMap((h) => h.headers.map((x) => x.key));
    expect(keys).not.toContain('Cross-Origin-Opener-Policy');
    expect(keys).not.toContain('Cross-Origin-Embedder-Policy');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/compose-firebase-json.test.mjs`
Expected: FAIL — module not found.

- [ ] **Step 3: Write the fragments + validator**

Create `scripts/ci/firebase.hosting.headers.json` copying §13.1.7 verbatim (CSP includes `wasm-unsafe-eval`, `worker-src 'self' blob:`, and `connect-src` allow-listing cloudfunctions/run.app/chess-api/googleapis/firebaseio — **load-bearing for the engine + chess-api paths**; no COOP/COEP per REM-G2):
```json
[
  { "source": "**",
    "headers": [
      { "key": "X-Content-Type-Options", "value": "nosniff" },
      { "key": "X-Frame-Options", "value": "DENY" },
      { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
      { "key": "Strict-Transport-Security", "value": "max-age=31536000; includeSubDomains" },
      { "key": "Content-Security-Policy", "value": "default-src 'self'; img-src 'self' data: https://lh3.googleusercontent.com; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; connect-src 'self' https://*.cloudfunctions.net https://*.run.app https://chess-api.com wss://chess-api.com https://*.googleapis.com https://*.firebaseio.com wss://*.firebaseio.com; worker-src 'self' blob:; frame-src https://*.firebaseapp.com https://accounts.google.com" }
    ]
  },
  { "source": "**/*.@(js|css|wasm)",
    "headers": [{ "key": "Cache-Control", "value": "public, max-age=31536000, immutable" }] }
]
```

Create `scripts/ci/firebase.deploy.targets.json`:
```json
{
  "staging": ["hosting", "functions", "firestore:rules", "firestore:indexes"],
  "prod":    ["hosting", "functions", "firestore:rules", "firestore:indexes"]
}
```

Create `scripts/ci/compose-firebase-json.mjs`:
```js
import { readFile } from 'node:fs/promises';

/** Pure merge: inject WS14 hosting headers into WS01's skeleton (WS01 pastes the result). */
export function composeFirebaseJson(skeleton, headersFragment, _targetsFragment) {
  return { ...skeleton, hosting: { ...(skeleton.hosting ?? {}), headers: headersFragment } };
}

// CLI --check: assert the committed firebase.json hosting.headers match the WS14 fragment.
if (import.meta.url === `file://${process.argv[1]}`) {
  const [skeleton, headers] = await Promise.all([
    readFile('firebase.json', 'utf8').then(JSON.parse),
    readFile('scripts/ci/firebase.hosting.headers.json', 'utf8').then(JSON.parse),
  ]);
  const expected = JSON.stringify(headers);
  const actual = JSON.stringify(skeleton.hosting?.headers ?? null);
  if (expected !== actual) {
    console.error('firebase.json hosting.headers drifted from scripts/ci/firebase.hosting.headers.json');
    process.exit(1);
  }
  console.log('OK: firebase.json hosting headers match the WS14 fragment');
}
```

> **Coordination note for WS01 (the sole `firebase.json` editor):** WS01 must set `hosting.headers` to the exact contents of `scripts/ci/firebase.hosting.headers.json`. The `--check` enforces this in CI; WS14 never edits `firebase.json`. WS02 separately supplies the firestore-block values for WS01 to paste — the three plans coordinate by values + `--check`, with WS01 as the only hand-editor (resolves the critic minor "three plans touch firebase.json").

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/compose-firebase-json.test.mjs`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add scripts/ci/firebase.hosting.headers.json scripts/ci/firebase.deploy.targets.json scripts/ci/compose-firebase-json.mjs scripts/ci/__tests__/compose-firebase-json.test.mjs
git commit -m "feat(ci): add firebase.json hosting-headers validator + WS14 CSP/deploy fragments (PRD §13.1.7, REM-G2)"
```

---

## Task 10: `.env.example` config surface (REM-F1)

> **REM-F1:** WS14 owns the root **`.env.example`** (the non-secret config surface the operator copies to `.env` and fills during the Wave −1 bootstrap). WS05 separately owns `apps/web/.env.example` (the `VITE_*` client surface); this root file is the project/CI/secrets-binding surface and documents which values are secrets (Secret Manager, never in this file) vs public config. The `VITE_RECAPTCHA_SITE_KEY` (public App Check value, REM-E2) is listed here for completeness and cross-referenced to WS05's file.

**Files:**
- Create: `.env.example`
- Test: `scripts/ci/__tests__/env-example.test.mjs`

**Interfaces:**
- Consumes: (none).
- Produces: a committed `.env.example` enumerating every non-secret config key and naming (without values) the Secret Manager secrets the operator must bind.

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/env-example.test.mjs
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';

describe('.env.example', () => {
  it('lists the project/env config keys (no secret values)', async () => {
    const t = await readFile('.env.example', 'utf8');
    for (const k of ['FIREBASE_PROJECT_ID', 'APP_ENV', 'VITE_RECAPTCHA_SITE_KEY', 'VITE_USE_EMULATORS']) {
      expect(t).toContain(`${k}=`);
    }
  });
  it('names the Secret Manager secrets as comments, never with values', async () => {
    const t = await readFile('.env.example', 'utf8');
    for (const s of ['ANTHROPIC_API_KEY_UPPER', 'ANTHROPIC_API_KEY_CHEAP', 'ENGINE_API_KEY_PRIMARY']) {
      expect(t).toContain(s);
    }
    // No actual key material may be committed.
    expect(t).not.toMatch(/sk-ant-[A-Za-z0-9]/);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/env-example.test.mjs`
Expected: FAIL — file not found.

- [ ] **Step 3: Write minimal implementation**

```bash
# .env.example — WS14-owned config surface (REM-F1). Copy to .env and fill during Wave −1 bootstrap.
# Non-secret project/env config:
APP_ENV=dev                       # dev | staging | prod
FIREBASE_PROJECT_ID=chessiant-dev
VITE_USE_EMULATORS=true           # web app talks to the local Emulator Suite (dev/test)
VITE_RECAPTCHA_SITE_KEY=          # public App Check (reCAPTCHA Enterprise) site key; appCheckEnforced=false in dev (REM-E2)

# CI/CD (set as GitHub Actions secrets, NOT here):
#   FIREBASE_SA_STAGING, FIREBASE_SA_PROD   — deploy service-account JSON
#   SENTRY_AUTH_TOKEN                        — source-map upload
#   ANTHROPIC_API_KEY_CHEAP                  — nightly live-contract job ONLY

# Server secrets (bind in Secret Manager during bootstrap; NEVER place values in any committed file):
#   ANTHROPIC_API_KEY_UPPER
#   ANTHROPIC_API_KEY_CHEAP
#   ENGINE_API_KEY_PRIMARY
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/env-example.test.mjs`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add .env.example scripts/ci/__tests__/env-example.test.mjs
git commit -m "feat(config): add root .env.example config surface (REM-F1)"
```

---

## Task 11: Composite pnpm setup action

**Files:**
- Create: `.github/actions/setup-pnpm/action.yml`
- Test: `scripts/ci/__tests__/setup-pnpm-action.test.mjs` (YAML-shape assertions)

**Interfaces:**
- Consumes: (none).
- Produces: a reusable composite action `setup-pnpm` invoked by `ci.yml` / `deploy.yml` / `nightly-contract.yml` to install pnpm + Node 20 + run a cached `pnpm install --frozen-lockfile`.

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/setup-pnpm-action.test.mjs
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';
import yaml from 'yaml';

const load = async () => yaml.parse(await readFile('.github/actions/setup-pnpm/action.yml', 'utf8'));

describe('setup-pnpm composite action', () => {
  it('is a composite action', async () => {
    expect((await load()).runs.using).toBe('composite');
  });
  it('pins Node 20 and uses pnpm (not npm)', async () => {
    const a = await load();
    const steps = JSON.stringify(a.runs.steps);
    expect(steps).toContain('pnpm/action-setup');
    expect(steps).toContain('20');
    expect(steps).toContain('--frozen-lockfile');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/setup-pnpm-action.test.mjs`
Expected: FAIL — `ENOENT` on `action.yml`. (Add `yaml` to root devDeps if absent: `pnpm add -Dw yaml`.)

- [ ] **Step 3: Write minimal implementation**

```yaml
# .github/actions/setup-pnpm/action.yml
name: setup-pnpm
description: Install pnpm + Node 20 and run a frozen-lockfile install.
runs:
  using: composite
  steps:
    - uses: pnpm/action-setup@v4
      with: { version: 9 }
    - uses: actions/setup-node@v4
      with:
        node-version: 20
        cache: pnpm
    - run: pnpm install --frozen-lockfile
      shell: bash
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/setup-pnpm-action.test.mjs`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add .github/actions/setup-pnpm/action.yml scripts/ci/__tests__/setup-pnpm-action.test.mjs
git commit -m "feat(ci): add reusable setup-pnpm composite action (Node 20 + pnpm)"
```

---

## Task 12: Ops integration verification (barrel wiring + WS03 seam, no new prod code)

> Mirrors WS03's verification pattern: a verification-only task proving the ops domain composes against the WS03 infra + the frozen aggregator before the E2E wave depends on it. Catches the `// @ws03-integration` / `// @ws01-integration` seams left in Tasks 4–6 and confirms the canonical WS03 wrapper `(ctx)` signature and `verifyBearer(req)`/`onRequestAuthed` surface resolved (deps-critic blockers on the wrapper/verifyBearer seams).

**Files:**
- Test: `functions/src/ops/__tests__/wiring.integration.test.ts`

**Interfaces:**
- Consumes: the ops barrel (Task 7); WS03's `functions/src/lib` barrel (`callable`, `onRequestAuthed`, `getDb`, `recordLlmUsage`, `checkLlmCeiling`, `utcDayKey`); `@chessiant/shared` (`MetricsDay`, `LlmUsageRecord`, `EventName`, `MoveLatencyBeaconReq`, `OpsLogEventRequest`, `OpsLogEventSchema`); WS03's frozen `functions/src/index.ts` (read-only assertion that it re-exports `./ops`).
- Produces: nothing (verification). If a seam is unresolved, fix it in the owning ops module and/or file the WS01/WS03 request, then re-run.

- [ ] **Step 1: Write the verification test**

```ts
// functions/src/ops/__tests__/wiring.integration.test.ts
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import * as ops from '../index';

describe('ops domain wiring', () => {
  it('the deploy exports are defined firebase functions', () => {
    for (const name of ['opsLogEvent', 'moveLatencyBeacon', 'opsGc']) {
      expect(ops[name as keyof typeof ops]).toBeDefined();
    }
  });
  it('the yyyymmdd key matches WS03 utcDayKey for a sample instant', async () => {
    const { utcDayKey } = await import('../../lib'); // WS03 barrel re-exports utcDayKey
    expect(ops.yyyymmdd(new Date('2026-06-27T23:59:59Z'))).toBe(utcDayKey(new Date('2026-06-27T23:59:59Z')));
  });
  it('functions/src/index.ts (WS03, frozen) re-exports ./ops — WS14 never edits it', () => {
    const idx = readFileSync('src/index.ts', 'utf8');
    expect(idx).toMatch(/export \* from ['"]\.\/ops['"]/);
  });
});
```

- [ ] **Step 2: Run to verify it fails (until seams resolved)**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/wiring.integration.test.ts`
Expected: FAIL initially if (a) the WS03 `lib` barrel does not yet re-export `utcDayKey`, (b) `functions/src/index.ts` lacks `export * from './ops'`, or (c) a `// @ws03-integration`/`// @ws01-integration` seam is still stubbed.

- [ ] **Step 3: Resolve seams (no new production logic)**

For each failure: confirm the WS03/WS01 export exists (file the request if not), then un-stub the `opsLogEvent`/`moveLatencyBeacon` deploy exports in Tasks 4/5 by switching the local mirror to the `@chessiant/shared` import and binding to the canonical WS03 `callable`/`onRequestAuthed` surface. WS14 edits only its own `functions/src/ops/**` files.

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm --filter @chessiant/functions exec vitest run src/ops/__tests__/wiring.integration.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/ops/__tests__/wiring.integration.test.ts
git commit -m "test(ops): verify ops barrel wiring against WS03 infra + frozen index.ts (REM-A1/E4)"
```

---

## Task 13: E2E workspace + Playwright config + emulator fixtures (testkit-seeded, REM-F3)

**Files:**
- Create: `e2e/package.json`
- Create: `e2e/tsconfig.json`
- Create: `e2e/playwright.config.ts`
- Create: `e2e/fixtures/emulatorEnv.ts`
- Create: `e2e/fixtures/testUser.ts`
- Create: `e2e/fixtures/seed.ts`
- Create: `e2e/global-setup.ts`
- Test: `e2e/fixtures/__tests__/emulatorEnv.test.ts`

**Interfaces:**
- Consumes: Firebase Emulator Suite (Auth `9099`, Firestore `8080`, Functions `5001` — standard `firebase.json` emulator ports owned by WS01); **`@chessiant/testkit`** for ALL seed data — the committed concept seed (re-exported from `@chessiant/shared`), the tiny deterministic puzzle fixture (with `movesUci`, valid themes, `ratingBand`+`rand`, REM-B2), and the emulator harness helpers. **WS14 hand-rolls no puzzle/concept data** (REM-B2/F2). WS05 web app served by `vite preview`. `@chessiant/shared` `paths` helpers for doc refs.
- Produces:
  - `e2e/fixtures/emulatorEnv.ts` → `export const EMU = { authHost, firestoreHost, functionsHost, projectId }` and `export function viteEmulatorEnv(): Record<string,string>` (the `VITE_*` env that points the web app at the emulator).
  - `e2e/fixtures/testUser.ts` → `export async function createTestUser(): Promise<{ uid: string; email: string }>`.
  - `e2e/fixtures/seed.ts` → `export async function seedFixtures(): Promise<void>` (delegates to the testkit harness + fixtures; seeds `concepts` incl. `unclassified`, and the testkit puzzle fixture).
  - `e2e/global-setup.ts` → Playwright `globalSetup` that runs `seedFixtures()` once.

- [ ] **Step 1: Write the failing test**

```ts
// e2e/fixtures/__tests__/emulatorEnv.test.ts
import { describe, it, expect } from 'vitest';
import { EMU, viteEmulatorEnv } from '../emulatorEnv';

describe('emulatorEnv', () => {
  it('uses the canonical emulator ports', () => {
    expect(EMU.authHost).toContain(':9099');
    expect(EMU.firestoreHost).toContain(':8080');
    expect(EMU.functionsHost).toContain(':5001');
  });
  it('produces VITE env that targets the emulator (never prod) with App Check off', () => {
    const env = viteEmulatorEnv();
    expect(env.VITE_USE_EMULATORS).toBe('true');
    expect(env.VITE_FIREBASE_PROJECT_ID).toBe('chessiant-test');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/e2e exec vitest run fixtures/__tests__/emulatorEnv.test.ts`
Expected: FAIL — module not found (and workspace pkg not yet present).

- [ ] **Step 3: Write minimal implementation**

`e2e/package.json` (consumes `@chessiant/testkit`; never live services):
```json
{
  "name": "@chessiant/e2e",
  "private": true,
  "type": "module",
  "scripts": {
    "test:e2e": "playwright test",
    "test:e2e:ci": "node ../scripts/ci/run-e2e.mjs"
  },
  "devDependencies": {
    "@playwright/test": "^1.48.0",
    "@axe-core/playwright": "^4.10.0",
    "@chessiant/testkit": "workspace:*",
    "@chessiant/shared": "workspace:*",
    "firebase-admin": "^13.0.0",
    "firebase-tools": "^13.0.0",
    "vitest": "^2.0.0"
  }
}
```

`e2e/tsconfig.json`:
```json
{ "extends": "../tsconfig.base.json", "compilerOptions": { "types": ["node"], "module": "ESNext", "moduleResolution": "Bundler" }, "include": ["**/*.ts"] }
```

`e2e/fixtures/emulatorEnv.ts`:
```ts
export const EMU = {
  projectId: 'chessiant-test',
  authHost: '127.0.0.1:9099',
  firestoreHost: '127.0.0.1:8080',
  functionsHost: '127.0.0.1:5001',
};

/** VITE env that makes the web app talk to the emulator, never prod. App Check stays unenforced (REM-E2). */
export function viteEmulatorEnv(): Record<string, string> {
  return {
    VITE_USE_EMULATORS: 'true',
    VITE_FIREBASE_PROJECT_ID: EMU.projectId,
    VITE_FIREBASE_API_KEY: 'fake-emulator-key',
    VITE_AUTH_EMULATOR_HOST: `http://${EMU.authHost}`,
    VITE_FIRESTORE_EMULATOR_HOST: EMU.firestoreHost,
    VITE_FUNCTIONS_EMULATOR_HOST: `http://${EMU.functionsHost}`,
    // No reCAPTCHA site key in emulator runs — App Check is unenforced server-side in dev/test.
    VITE_RECAPTCHA_SITE_KEY: '',
  };
}
```

`e2e/fixtures/testUser.ts`:
```ts
import { initializeApp } from 'firebase-admin/app';
import { getAuth } from 'firebase-admin/auth';
import { EMU } from './emulatorEnv';

process.env.FIREBASE_AUTH_EMULATOR_HOST = EMU.authHost;
const app = initializeApp({ projectId: EMU.projectId }, `e2e-user-${Date.now()}`);

/** Create an emulator Auth user the web app signs in as via the Auth-emulator Google flow. */
export async function createTestUser(): Promise<{ uid: string; email: string }> {
  const email = `e2e-${Date.now()}@example.com`;
  const user = await getAuth(app).createUser({ email, emailVerified: true, displayName: 'E2E Tester' });
  return { uid: user.uid, email };
}
```

`e2e/fixtures/seed.ts` (delegates entirely to `@chessiant/testkit` — REM-B2/F3; no hand-rolled puzzle/concept data):
```ts
import { initializeApp } from 'firebase-admin/app';
import { getFirestore } from 'firebase-admin/firestore';
import { EMU } from './emulatorEnv';
// From @chessiant/testkit (WS01): the emulator-seed helpers + the committed fixtures.
// Names below are the testkit surface; if a name differs, use the canonical export WS01 ships.
import { seedConcepts, seedPuzzleFixture } from '@chessiant/testkit';

process.env.FIRESTORE_EMULATOR_HOST = EMU.firestoreHost;
const app = initializeApp({ projectId: EMU.projectId }, `e2e-seed-${Date.now()}`);
const db = getFirestore(app);

/** Seed concepts (incl. unclassified) + the committed testkit puzzle fixture (with movesUci). */
export async function seedFixtures(): Promise<void> {
  await seedConcepts(db);        // testkit: writes SEED_CONCEPTS (re-exported from @chessiant/shared)
  await seedPuzzleFixture(db);   // testkit: writes the tiny deterministic puzzle set (REM-B2)
}
```

`e2e/global-setup.ts`:
```ts
import type { FullConfig } from '@playwright/test';
import { seedFixtures } from './fixtures/seed';

export default async function globalSetup(_config: FullConfig): Promise<void> {
  await seedFixtures();
}
```

`e2e/playwright.config.ts`:
```ts
import { defineConfig, devices } from '@playwright/test';
import { viteEmulatorEnv } from './fixtures/emulatorEnv';

export default defineConfig({
  testDir: './specs',
  globalSetup: './global-setup.ts',
  timeout: 60_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: { baseURL: 'http://127.0.0.1:4173', trace: 'on-first-retry' },
  webServer: {
    // Build once with emulator env, then serve the static bundle.
    command: 'pnpm --filter web build && pnpm --filter web exec vite preview --port 4173 --strictPort',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: !process.env.CI,
    timeout: 180_000,
    env: viteEmulatorEnv(),
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm install && pnpm --filter @chessiant/e2e exec vitest run fixtures/__tests__/emulatorEnv.test.ts`
Expected: PASS (2 tests).

> If the testkit export names (`seedConcepts`/`seedPuzzleFixture`) differ from WS01's, switch `e2e/fixtures/seed.ts` to the canonical names — never re-author the fixtures here (REM-B2).

- [ ] **Step 5: Commit**

```bash
git add e2e/package.json e2e/tsconfig.json e2e/playwright.config.ts e2e/fixtures e2e/global-setup.ts
git commit -m "feat(e2e): add Playwright workspace + testkit-seeded emulator fixtures (REM-F3)"
```

---

## Task 14: Page Object Models (POMs)

**Files:**
- Create: `e2e/pages/SignInPage.ts`
- Create: `e2e/pages/PlayPage.ts`
- Create: `e2e/pages/AnalysisPage.ts`
- Create: `e2e/pages/LearnPage.ts`
- Create: `e2e/pages/ProfilePage.ts`
- Test: `e2e/pages/__tests__/poms.smoke.test.ts` (construction-only smoke; no browser)

**Interfaces:**
- Consumes: `@playwright/test` `Page`. Stable `data-testid` hooks that WS05/WS11/WS12/WS13 expose (this plan lists the exact testids required — request them from those plans if absent). The drill solve coordinates come from the **testkit puzzle fixture** (whatever mate-in-1/tactic the fixture pins) — the POM reads the solution from the seeded fixture rather than hard-coding board squares, so it stays in sync with REM-B2.
- Produces: typed POMs with the methods the happy-path spec calls (signatures below).

**Required `data-testid` contract (request from page plans):** `signin-google-btn`, `app-shell`, `nav-play`, `alien-select-{band}` (use `alien-select-800`), `play-color-white`, `chess-board-view`, `board-square-{sq}` (e.g. `board-square-e2`), `resign-btn`, `confirm-resign-btn`, `game-over-banner`, `analyze-link`, `debrief-view`, `move-classification-{ply}`, `nav-learn`, `lesson-body`, `lesson-check-answer`, `lesson-check-submit`, `drill-board`, `drill-square-{sq}`, `drill-result`, `nav-profile`, `profile-rating`, `profile-rank`, `profile-weakness-bar-{conceptId}`. (`chess-board-view` is the agreed root testid pinned with WS05 per the followability finding "WS11 Task 14 ChessBoardView testid"; the earlier `board` is renamed to `chess-board-view` and WS05 must add `data-testid='chess-board-view'` to the ChessBoardView root.)

- [ ] **Step 1: Write the failing test**

```ts
// e2e/pages/__tests__/poms.smoke.test.ts
import { describe, it, expect, vi } from 'vitest';
import { SignInPage } from '../SignInPage';
import { PlayPage } from '../PlayPage';
import { ProfilePage } from '../ProfilePage';

const fakePage = () => ({ goto: vi.fn(), click: vi.fn(), getByTestId: vi.fn(() => ({ click: vi.fn(), waitFor: vi.fn(), textContent: vi.fn(), fill: vi.fn(), count: vi.fn() })) }) as any;

describe('POM construction', () => {
  it('exposes the methods the happy path needs', () => {
    expect(typeof new SignInPage(fakePage()).signInWithGoogle).toBe('function');
    expect(typeof new PlayPage(fakePage()).playToResign).toBe('function');
    expect(typeof new ProfilePage(fakePage()).readRating).toBe('function');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/e2e exec vitest run pages/__tests__/poms.smoke.test.ts`
Expected: FAIL — modules not found.

- [ ] **Step 3: Write minimal implementation**

`e2e/pages/SignInPage.ts`:
```ts
import type { Page } from '@playwright/test';
export class SignInPage {
  constructor(private page: Page) {}
  async goto() { await this.page.goto('/'); }
  /** Emulator Google sign-in: the Auth-emulator UI auto-confirms; the app's button triggers it. */
  async signInWithGoogle() {
    await this.page.getByTestId('signin-google-btn').click();
    await this.page.getByTestId('app-shell').waitFor({ state: 'visible' });
  }
}
```

`e2e/pages/PlayPage.ts`:
```ts
import type { Page } from '@playwright/test';
export class PlayPage {
  constructor(private page: Page) {}
  async open() { await this.page.getByTestId('nav-play').click(); }
  async selectAlien(band = '800') { await this.page.getByTestId(`alien-select-${band}`).click(); }
  async chooseWhite() { await this.page.getByTestId('play-color-white').click(); }
  async move(from: string, to: string) {
    await this.page.getByTestId(`board-square-${from}`).click();
    await this.page.getByTestId(`board-square-${to}`).click();
  }
  /** Make one legal opening move, then resign to reach a finished game fast. */
  async playToResign() {
    await this.move('e2', 'e4');
    await this.page.getByTestId('resign-btn').click();
    await this.page.getByTestId('confirm-resign-btn').click();
    await this.page.getByTestId('game-over-banner').waitFor({ state: 'visible' });
  }
  async openAnalysis() { await this.page.getByTestId('analyze-link').click(); }
}
```

`e2e/pages/AnalysisPage.ts`:
```ts
import type { Page } from '@playwright/test';
export class AnalysisPage {
  constructor(private page: Page) {}
  async waitForDebrief() { await this.page.getByTestId('debrief-view').waitFor({ state: 'visible', timeout: 45_000 }); }
  async hasClassification(ply: number) {
    return (await this.page.getByTestId(`move-classification-${ply}`).count()) > 0;
  }
}
```

`e2e/pages/LearnPage.ts` (the drill solution comes from the testkit fixture, passed in by the spec):
```ts
import type { Page } from '@playwright/test';
export class LearnPage {
  constructor(private page: Page) {}
  async open() { await this.page.getByTestId('nav-learn').click(); }
  async readLessonBody() { await this.page.getByTestId('lesson-body').waitFor({ state: 'visible' }); }
  async answerCheck(text: string) {
    await this.page.getByTestId('lesson-check-answer').fill(text);
    await this.page.getByTestId('lesson-check-submit').click();
  }
  /** Solve the seeded drill by playing the fixture's solution move (from→to UCI squares). */
  async solveDrill(from: string, to: string) {
    await this.page.getByTestId(`drill-square-${from}`).click();
    await this.page.getByTestId(`drill-square-${to}`).click();
    await this.page.getByTestId('drill-result').waitFor({ state: 'visible' });
  }
  async drillResultText() { return this.page.getByTestId('drill-result').textContent(); }
}
```

`e2e/pages/ProfilePage.ts`:
```ts
import type { Page } from '@playwright/test';
export class ProfilePage {
  constructor(private page: Page) {}
  async open() { await this.page.getByTestId('nav-profile').click(); }
  async readRating() {
    await this.page.getByTestId('profile-rating').waitFor({ state: 'visible' });
    return this.page.getByTestId('profile-rating').textContent();
  }
  async readRank() { return this.page.getByTestId('profile-rank').textContent(); }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/e2e exec vitest run pages/__tests__/poms.smoke.test.ts`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add e2e/pages
git commit -m "feat(e2e): add Page Object Models for signin/play/analysis/learn/profile"
```

---

## Task 15: Happy-path E2E spec (the DoD flow)

**Files:**
- Create: `e2e/specs/happy-path.spec.ts`

**Interfaces:**
- Consumes: all POMs (Task 14); `seedFixtures` (Task 13, via globalSetup); the **first puzzle of the testkit fixture** (to derive the drill solution UCI deterministically — REM-B2); a live emulator + built web app driven by `playwright.config.ts` `webServer`, with the emulated Functions running under `CHESSIANT_FAKE_PROVIDERS=1` (Task 16 harness) so engine/LLM are faked (REM-F3). The DoD flow: **sign in → play a game → see analysis → do a lesson+drill → see profile update**.
- Produces: the gating E2E test the whole-app Definition of Done requires.

> **Onboarding/calibration note (coverage blocker fix):** the coverage critic flagged that `calibration.completedAt` may never be written, trapping every new user on `/onboarding` and blocking this exact happy-path. That fix is owned by WS10 (`learningCompleteCalibration` / a calibration branch in `learningStartSession`/`learningGradeMove`) + WS06 (`profileUpdateSettings` enqueue). WS14 does NOT build it; the e2e simply drives the real onboarding flow against the emulator + fakes. If the spec stalls on `/onboarding`, the failure is the upstream calibration owner's, not WS14's — file the blocker against WS10/WS06, do not patch around it in `e2e/**`.

- [ ] **Step 1: Write the failing test (this IS the deliverable test)**

```ts
// e2e/specs/happy-path.spec.ts
import { test, expect } from '@playwright/test';
import { SAMPLE_PUZZLES } from '@chessiant/testkit'; // committed fixture (REM-B2); first puzzle drives the drill
import { SignInPage } from '../pages/SignInPage';
import { PlayPage } from '../pages/PlayPage';
import { AnalysisPage } from '../pages/AnalysisPage';
import { LearnPage } from '../pages/LearnPage';
import { ProfilePage } from '../pages/ProfilePage';

test('happy path: signin → battle → debrief → lesson+drill → profile update', async ({ page }) => {
  // Derive the drill solution from the testkit fixture's first puzzle (movesUci[0] = e.g. 'e1e8').
  const sol = SAMPLE_PUZZLES[0].movesUci[0];
  const [from, to] = [sol.slice(0, 2), sol.slice(2, 4)];

  // 1. Sign in (emulated Google).
  const signin = new SignInPage(page);
  await signin.goto();
  await signin.signInWithGoogle();

  // 2. Play a battle vs an evil alien at band 800, as white, then resign to finish.
  const play = new PlayPage(page);
  await play.open();
  await play.selectAlien('800');
  await play.chooseWhite();
  await play.playToResign();

  // 3. See Nova's battle debrief (async analysis completes against the emulator + FakeMoveProvider).
  await play.openAnalysis();
  const analysis = new AnalysisPage(page);
  await analysis.waitForDebrief();
  expect(await analysis.hasClassification(0)).toBe(true);

  // 4. Do a lesson (FakeLLMProvider) + solve the seeded fixture drill.
  const learn = new LearnPage(page);
  await learn.open();
  await learn.readLessonBody();
  await learn.solveDrill(from, to);
  expect((await learn.drillResultText())?.toLowerCase()).toContain('solved');

  // 5. Profile reflects the analyzed battle (estimatedRating present, Rank shown).
  const profile = new ProfilePage(page);
  await profile.open();
  const rating = await profile.readRating();
  expect(rating).toBeTruthy();
  expect(await profile.readRank()).toBeTruthy();
});
```

- [ ] **Step 2: Run the spec to verify it fails (no harness wiring yet)**

Run: `pnpm --filter @chessiant/e2e exec firebase emulators:exec --only auth,firestore,functions "playwright test specs/happy-path.spec.ts"`
Expected: FAIL — the run requires the full app + functions in the emulator with fakes bound. Until the harness (Task 16) sets `CHESSIANT_FAKE_PROVIDERS=1`, this fails at the analysis-debrief or drill step. This is the intended red state for the wave's capstone.

- [ ] **Step 3: Minimal implementation = the spec itself + the emulator-fake wiring it depends on**

The spec is complete code. The "implementation" that turns it green is the emulator running WS-built Functions with **WS04 `FakeMoveProvider`** and **WS09 `FakeLLMProvider`** bound via `CHESSIANT_FAKE_PROVIDERS=1` (REM-F3) — WS04/WS09 honor this flag in their provider construction (request the flag if absent). WS14 supplies the run harness (Task 16) that sets it. No additional production code is written in this task.

- [ ] **Step 4: Run to verify it passes (after Task 16 harness exists)**

Run: `pnpm --filter @chessiant/e2e run test:e2e:ci`
Expected: PASS — the five-leg DoD flow completes hermetically.

- [ ] **Step 5: Commit**

```bash
git add e2e/specs/happy-path.spec.ts
git commit -m "test(e2e): add hermetic happy-path DoD flow (signin→battle→debrief→lesson+drill→profile)"
```

---

## Task 16: Hermetic E2E run harness (emulator + fake providers, REM-F3)

**Files:**
- Create: `scripts/ci/run-e2e.mjs`
- Test: `scripts/ci/__tests__/run-e2e.test.mjs`

**Interfaces:**
- Consumes: Firebase Emulator Suite; the single fake-provider flag `CHESSIANT_FAKE_PROVIDERS=1` (REM-F3 — WS04/WS09 read it to swap to `FakeMoveProvider`/`FakeLLMProvider`); Playwright config (Task 13).
- Produces: a single command that boots emulators with fakes, builds+serves the web app, runs all `e2e/specs/*`, and tears down — the green path for Tasks 15/17.

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/run-e2e.test.mjs
import { describe, it, expect } from 'vitest';
import { buildEmulatorEnv, emulatorExecCommand } from '../run-e2e.mjs';

describe('run-e2e harness', () => {
  it('forces fake providers (never live engine/LLM/dump in E2E)', () => {
    const env = buildEmulatorEnv();
    expect(env.CHESSIANT_FAKE_PROVIDERS).toBe('1');
    expect(env.RUN_LIVE_CONTRACT).toBeUndefined();
  });
  it('execs the Auth+Firestore+Functions emulators around playwright', () => {
    const cmd = emulatorExecCommand();
    expect(cmd).toContain('emulators:exec');
    expect(cmd).toContain('--only auth,firestore,functions');
    expect(cmd).toContain('playwright test');
  });
});
```

- [ ] **Step 2: Run to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/run-e2e.test.mjs`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```js
// scripts/ci/run-e2e.mjs
import { spawnSync } from 'node:child_process';

/** Env that forces deterministic fakes for engine + LLM in E2E (REM-F3; never live providers/dump). */
export function buildEmulatorEnv() {
  const env = { ...process.env, CHESSIANT_FAKE_PROVIDERS: '1', GCLOUD_PROJECT: 'chessiant-test' };
  delete env.RUN_LIVE_CONTRACT;
  return env;
}

/** The firebase emulators:exec command wrapping the Playwright run. */
export function emulatorExecCommand() {
  return 'firebase emulators:exec --only auth,firestore,functions --project chessiant-test "playwright test"';
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const r = spawnSync(emulatorExecCommand(), { stdio: 'inherit', shell: true, env: buildEmulatorEnv(), cwd: 'e2e' });
  process.exit(r.status ?? 1);
}
```

(`e2e/package.json`'s `test:e2e:ci` already points at `node ../scripts/ci/run-e2e.mjs` from Task 13.)

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/run-e2e.test.mjs`
Expected: PASS (2 tests).

Then run the real harness once the wave's Functions exist:
Run: `pnpm --filter @chessiant/e2e run test:e2e:ci`
Expected: PASS — Tasks 15 + 17 specs all green (the whole-app DoD E2E).

- [ ] **Step 5: Commit**

```bash
git add scripts/ci/run-e2e.mjs scripts/ci/__tests__/run-e2e.test.mjs
git commit -m "ci(e2e): add hermetic emulator+fake-providers run harness (REM-F3)"
```

---

## Task 17: Auth-guard + a11y smoke specs

**Files:**
- Create: `e2e/specs/auth-guard.spec.ts`
- Create: `e2e/specs/a11y-smoke.spec.ts`

**Interfaces:**
- Consumes: POMs (Task 14); `@axe-core/playwright`. Verifies PRD M1 DoD #3 (protected routes redirect when signed out) and §13.7 a11y smoke (axe on Play + Drill).
- Produces: two CI-gating E2E specs.

- [ ] **Step 1: Write the failing tests**

```ts
// e2e/specs/auth-guard.spec.ts
import { test, expect } from '@playwright/test';

test('protected route redirects to landing when signed out', async ({ page }) => {
  await page.goto('/play');
  await expect(page.getByTestId('signin-google-btn')).toBeVisible();
  await expect(page.getByTestId('app-shell')).toHaveCount(0);
});
```

```ts
// e2e/specs/a11y-smoke.spec.ts
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { SignInPage } from '../pages/SignInPage';
import { PlayPage } from '../pages/PlayPage';

test('Play surface has no serious/critical axe violations', async ({ page }) => {
  const signin = new SignInPage(page);
  await signin.goto();
  await signin.signInWithGoogle();
  const play = new PlayPage(page);
  await play.open();
  await play.selectAlien('800');
  await play.chooseWhite();
  await page.getByTestId('chess-board-view').waitFor({ state: 'visible' });
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa']).analyze();
  const serious = results.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
  expect(serious, JSON.stringify(serious.map((v) => v.id))).toEqual([]);
});
```

- [ ] **Step 2: Run to verify they fail**

Run: `pnpm --filter @chessiant/e2e run test:e2e:ci`
Expected: FAIL — requires the running app/harness (Task 16) and the WS05/WS11 testids.

- [ ] **Step 3: Minimal implementation**

No production code — the specs are the deliverable; they go green once the harness (Task 16) and page testids exist.

- [ ] **Step 4: Run to verify they pass (after Task 16)**

Run: `pnpm --filter @chessiant/e2e run test:e2e:ci`
Expected: PASS — both specs green.

- [ ] **Step 5: Commit**

```bash
git add e2e/specs/auth-guard.spec.ts e2e/specs/a11y-smoke.spec.ts
git commit -m "test(e2e): add auth-guard redirect + axe a11y smoke specs (PRD M1 DoD#3, §13.7)"
```

---

## Task 18: PR validation workflow (`ci.yml`)

**Files:**
- Create: `.github/workflows/ci.yml`
- Create: `.github/CODEOWNERS`
- Test: `scripts/ci/__tests__/ci-workflow.test.mjs`

**Interfaces:**
- Consumes: `setup-pnpm` action (Task 11); `check-bundle-secrets.mjs` (Task 8); `compose-firebase-json.mjs --check` (Task 9); `e2e` package scripts (Task 13/16). Root `package.json` scripts (owned by WS01 — **request these from WS01 if absent**, per the followability finding "WS14 root scripts assumed but unowned"): `lint`, `typecheck`, `test`, `build`, `test:emulator`, `verify:themes`. **`verify:themes` asserts every active `Concept.lichessThemes` value exists in the committed `packages/shared/src/lichessThemes.ts` snapshot — NOT the live dump (REM-F2).**
- Produces: the merge-gating workflow.

- [ ] **Step 1: Write the failing test (workflow-shape assertions)**

```js
// scripts/ci/__tests__/ci-workflow.test.mjs
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';
import yaml from 'yaml';

const load = async () => yaml.parse(await readFile('.github/workflows/ci.yml', 'utf8'));

describe('ci.yml', () => {
  it('runs on pull_request', async () => {
    const w = await load();
    expect(w.on.pull_request ?? w.on).toBeTruthy();
  });
  it('runs every required gate (PRD §13.5)', async () => {
    const text = await readFile('.github/workflows/ci.yml', 'utf8');
    for (const cmd of ['lint', 'typecheck', 'test', 'build', 'test:emulator', 'verify:themes', 'check-bundle-secrets', 'compose-firebase-json', 'test:e2e:ci']) {
      expect(text).toContain(cmd);
    }
  });
  it('uses pnpm, not npm ci', async () => {
    const text = await readFile('.github/workflows/ci.yml', 'utf8');
    expect(text).toContain('setup-pnpm');
    expect(text).not.toContain('npm ci');
  });
  it('posts a Firebase Hosting preview that auto-expires', async () => {
    const text = await readFile('.github/workflows/ci.yml', 'utf8');
    expect(text).toContain('FirebaseExtended/action-hosting-deploy');
    expect(text).toContain('7d');
  });
});
```

- [ ] **Step 2: Run to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/ci-workflow.test.mjs`
Expected: FAIL — `ci.yml` not found.

- [ ] **Step 3: Write minimal implementation**

```yaml
# .github/workflows/ci.yml
name: ci
on:
  pull_request:
    branches: [main]
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true
jobs:
  validate:
    runs-on: ubuntu-latest
    env:
      FIREBASE_PROJECT_ID: chessiant-staging
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/setup-pnpm
      - name: Lint
        run: pnpm -r lint
      - name: Typecheck
        run: pnpm -r typecheck
      - name: Unit + integration tests (coverage)
        run: pnpm -r test -- --coverage
      - name: Build (web + functions)
        run: pnpm -r build
      - name: Secret-leak grep on web bundle (M0 DoD #4)
        run: node scripts/ci/check-bundle-secrets.mjs apps/web/dist
      - name: firebase.json hosting headers match WS14 fragment (REM-G2)
        run: node scripts/ci/compose-firebase-json.mjs --check
      - name: Lichess theme assertion against committed snapshot (DEC-V / REM-F2)
        run: pnpm run verify:themes
      - name: Firestore rules + Functions integration (emulator, testkit fixtures)
        run: pnpm run test:emulator
      - name: Install Playwright browser
        run: pnpm --filter @chessiant/e2e exec playwright install --with-deps chromium
      - name: Hermetic E2E happy-path + guards (emulator + fake providers)
        run: pnpm --filter @chessiant/e2e run test:e2e:ci
      - name: Upload Playwright report
        if: always()
        uses: actions/upload-artifact@v4
        with: { name: playwright-report, path: e2e/playwright-report, retention-days: 7 }
      - name: Preview deploy (Hosting only; Functions tested via emulator)
        if: ${{ github.event.pull_request.head.repo.full_name == github.repository }}
        uses: FirebaseExtended/action-hosting-deploy@v0
        with:
          repoToken: ${{ secrets.GITHUB_TOKEN }}
          firebaseServiceAccount: ${{ secrets.FIREBASE_SA_STAGING }}
          projectId: chessiant-staging
          expires: 7d
```

`.github/CODEOWNERS`:
```
# WS14 owns cross-cutting CI/CD, E2E, deploy config, the ops domain, ops docs.
/.github/workflows/        @chessiant/ws14
/.github/actions/          @chessiant/ws14
/.github/CODEOWNERS        @chessiant/ws14
/e2e/                      @chessiant/ws14
/functions/src/ops/        @chessiant/ws14
/scripts/ci/               @chessiant/ws14
/docs/ops/                 @chessiant/ws14
/docs/monitoring/          @chessiant/ws14
/.env.example              @chessiant/ws14
```

> **Reconciliation note:** PRD §13.5 example uses `npm ci` / `npm run …`; CONTRACTS/REMEDIATIONS pin pnpm, so the workflow uses `pnpm -r …`. The gate set is §13.5 (lint, typecheck, test+coverage, build, rules+integration, theme assertion against the committed snapshot, preview) plus the WS14 additions (secret grep, `firebase.json` drift check, hermetic E2E). `verify:themes` reads `packages/shared/src/lichessThemes.ts`, never the multi-GB dump (REM-F2). `pnpm -r build` builds functions too; the secret grep then scans only `apps/web/dist`.

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/ci-workflow.test.mjs`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/ci.yml .github/CODEOWNERS scripts/ci/__tests__/ci-workflow.test.mjs
git commit -m "ci: add PR validation workflow (lint/typecheck/test/build/emulator/themes-snapshot/secrets/hermetic-e2e/preview)"
```

---

## Task 19: Deploy workflow (`deploy.yml`)

**Files:**
- Create: `.github/workflows/deploy.yml`
- Test: `scripts/ci/__tests__/deploy-workflow.test.mjs`

**Interfaces:**
- Consumes: `setup-pnpm` (Task 11); same validate gate as `ci.yml`; `firebase deploy` targets from `firebase.deploy.targets.json` (Task 9). Secrets `FIREBASE_SA_STAGING`, `FIREBASE_SA_PROD`, `SENTRY_AUTH_TOKEN` (GitHub Actions secrets only; Anthropic/engine keys NEVER in CI per §13.5).
- Produces: the promotion workflow (main → staging; tag `v*` → prod behind required reviewers).

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/deploy-workflow.test.mjs
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';
import yaml from 'yaml';

const text = () => readFile('.github/workflows/deploy.yml', 'utf8');

describe('deploy.yml', () => {
  it('triggers on push to main and on v* tags', async () => {
    const w = yaml.parse(await text());
    expect(w.on.push.branches).toContain('main');
    expect(w.on.push.tags).toContain('v*');
  });
  it('gates prod behind the production GitHub Environment (required reviewers)', async () => {
    expect(await text()).toContain('environment: production');
  });
  it('deploys the canonical firebase targets', async () => {
    const t = await text();
    expect(t).toContain('firebase deploy');
    expect(t).toContain('hosting,functions,firestore:rules,firestore:indexes');
  });
  it('never references Anthropic/engine keys (only SA + Sentry)', async () => {
    const t = await text();
    expect(t).not.toContain('ANTHROPIC_API_KEY');
    expect(t).not.toContain('ENGINE_API_KEY');
  });
});
```

- [ ] **Step 2: Run to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/deploy-workflow.test.mjs`
Expected: FAIL — `deploy.yml` not found.

- [ ] **Step 3: Write minimal implementation**

```yaml
# .github/workflows/deploy.yml
name: deploy
on:
  push:
    branches: [main]
    tags: ['v*']
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/setup-pnpm
      - run: pnpm -r lint
      - run: pnpm -r typecheck
      - run: pnpm -r test -- --coverage
      - run: pnpm -r build
      - run: node scripts/ci/check-bundle-secrets.mjs apps/web/dist
      - run: node scripts/ci/compose-firebase-json.mjs --check
      - run: pnpm run verify:themes
      - run: pnpm run test:emulator

  deploy-staging:
    needs: validate
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/setup-pnpm
      - run: pnpm -r build
      - name: Upload web source maps to Sentry (staging)
        env: { SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }} }
        run: pnpm --filter web exec sentry-cli sourcemaps upload --release ${{ github.sha }} apps/web/dist || true
      - name: Deploy to staging
        env: { GOOGLE_APPLICATION_CREDENTIALS: ${{ runner.temp }}/sa.json }
        run: |
          echo '${{ secrets.FIREBASE_SA_STAGING }}' > "$GOOGLE_APPLICATION_CREDENTIALS"
          pnpm exec firebase use chessiant-staging
          pnpm exec firebase deploy --only hosting,functions,firestore:rules,firestore:indexes --project chessiant-staging --non-interactive

  deploy-prod:
    needs: validate
    if: startsWith(github.ref, 'refs/tags/v')
    runs-on: ubuntu-latest
    environment: production   # required reviewers configured on the GitHub Environment (manual approval)
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/setup-pnpm
      - run: pnpm -r build
      - name: Upload web source maps to Sentry (prod)
        env: { SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }} }
        run: pnpm --filter web exec sentry-cli sourcemaps upload --release ${{ github.ref_name }} apps/web/dist || true
      - name: Deploy to prod
        env: { GOOGLE_APPLICATION_CREDENTIALS: ${{ runner.temp }}/sa.json }
        run: |
          echo '${{ secrets.FIREBASE_SA_PROD }}' > "$GOOGLE_APPLICATION_CREDENTIALS"
          pnpm exec firebase use chessiant-prod
          pnpm exec firebase deploy --only hosting,functions,firestore:rules,firestore:indexes --project chessiant-prod --non-interactive
```

> The 1st-gen `provisionUser` Auth `onCreate` trigger (WS06's deliberate exception) and the 2nd-gen callables/`onRequest`/scheduled functions coexist in one codebase; `firebase deploy --only functions` ships both — no special handling needed beyond `firebase-functions` supporting v1+v2 imports (confirmed; documented in the RUNBOOK per the deps-minor on v1/v2 coexistence). The deploy DoD is "config validates"; the actual staging/prod projects, service accounts (`FIREBASE_SA_STAGING`/`FIREBASE_SA_PROD`), Secret Manager secrets, and reCAPTCHA Enterprise keys are the operator's Wave −1 bootstrap (REM-F1) — WS14 documents this checklist in the RUNBOOK (Task 21) but does not provision it.

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/deploy-workflow.test.mjs`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/deploy.yml scripts/ci/__tests__/deploy-workflow.test.mjs
git commit -m "ci: add deploy workflow (main→staging, v* tag→prod behind required reviewers)"
```

---

## Task 20: Nightly live-contract workflow (flag-gated drift detector)

**Files:**
- Create: `.github/workflows/nightly-contract.yml`
- Test: `scripts/ci/__tests__/nightly-workflow.test.mjs`

**Interfaces:**
- Consumes: `setup-pnpm` (Task 11); the LLM contract test that hits the real Anthropic API (owned by WS09; WS14 only schedules it; the recorded golden fixtures + eval set are a WS09/human pre-step per the feasibility critic, NOT WS14's). Runs on staging only, behind `RUN_LIVE_CONTRACT=1` (§13.4.1 / REM-F2 carve-out for the *nightly* job only — never in `ci.yml`/`deploy.yml`).
- Produces: a scheduled workflow that detects LLM output-shape drift against the Zod schema.

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/nightly-workflow.test.mjs
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';
import yaml from 'yaml';
const text = () => readFile('.github/workflows/nightly-contract.yml', 'utf8');

describe('nightly-contract.yml', () => {
  it('is scheduled (cron) and manually dispatchable', async () => {
    const w = yaml.parse(await text());
    expect(w.on.schedule?.[0]?.cron).toBeTruthy();
    expect('workflow_dispatch' in w.on).toBe(true);
  });
  it('runs only with the live-contract flag set', async () => {
    expect(await text()).toContain('RUN_LIVE_CONTRACT');
  });
});
```

- [ ] **Step 2: Run to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/nightly-workflow.test.mjs`
Expected: FAIL — file not found.

- [ ] **Step 3: Write minimal implementation**

```yaml
# .github/workflows/nightly-contract.yml
name: nightly-contract
on:
  schedule: [{ cron: '0 7 * * *' }]   # 07:00 UTC daily
  workflow_dispatch: {}
jobs:
  contract:
    runs-on: ubuntu-latest
    environment: staging
    env:
      RUN_LIVE_CONTRACT: '1'
      ANTHROPIC_API_KEY_CHEAP: ${{ secrets.ANTHROPIC_API_KEY_CHEAP }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/setup-pnpm
      - name: Live LLM output-shape contract test (WS09, staging only)
        run: pnpm --filter @chessiant/functions run test:contract
```

> The Anthropic key is injected here **only** for the nightly staging contract job (not in `ci.yml`/`deploy.yml`), per §13.4.1 + §13.5; production code never reads it from CI. This is the sole sanctioned live-call path and is the carve-out to REM-F2's "never live in CI" rule (the daily merge gate stays hermetic). The deploy/CI secret-grep tests (Task 8/19) keep this key out of any shipped bundle.

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/nightly-workflow.test.mjs`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/nightly-contract.yml scripts/ci/__tests__/nightly-workflow.test.mjs
git commit -m "ci: add nightly live-contract workflow (LLM drift, staging, flag-gated)"
```

---

## Task 21: Observability + ops documentation

**Files:**
- Create: `docs/monitoring/METRICS.md`
- Create: `docs/monitoring/DASHBOARDS.md`
- Create: `docs/ops/RUNBOOK.md`
- Create: `docs/ops/RELEASE-CHECKLIST.md`
- Test: `scripts/ci/__tests__/docs-completeness.test.mjs`

**Interfaces:**
- Consumes: the canonical metric/event catalog (§13.3.3, §14.5), alert policies (§13.3.3 + §13.3.5 dead-letter), rotation/rollback runbook (§13.1.3, §13.5), the Wave −1 bootstrap checklist (REM-F1), a11y release pass (§13.7), the stockfish.js GPL-3.0 corresponding-source obligation (REM-G4 / day-one finding).
- Produces: docs whose presence + required-section coverage is asserted in CI so they cannot silently drift.

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/docs-completeness.test.mjs
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';

describe('ops/monitoring docs cover the canonical catalog', () => {
  it('METRICS.md lists every §13.3.3 metric and the §14.5 events incl. the analytics sink', async () => {
    const t = await readFile('docs/monitoring/METRICS.md', 'utf8');
    for (const m of ['play.move.latencyMs','analysis.game.latencyMs','llm.ttft.ms','engine.primary.failoverRate','drill.correctRate']) {
      expect(t).toContain(m);
    }
    for (const e of ['game_started','drill_graded','engine_failover','opsLogEvent']) {
      expect(t).toContain(e);
    }
  });
  it('DASHBOARDS.md lists the §13.3.3 alert policies + the dead-letter alert', async () => {
    const t = (await readFile('docs/monitoring/DASHBOARDS.md', 'utf8')).toLowerCase();
    for (const a of ['analysis p95','engine failover','llm daily spend','error rate','dead-letter']) expect(t).toContain(a);
  });
  it('RUNBOOK.md documents secret rotation + rollback + opsGc + the bootstrap checklist', async () => {
    const t = (await readFile('docs/ops/RUNBOOK.md', 'utf8')).toLowerCase();
    expect(t).toContain('rotation');
    expect(t).toContain('hosting:rollback');
    expect(t).toContain('dead-letter');
    expect(t).toContain('opsgc');
    expect(t).toContain('bootstrap');
  });
  it('RELEASE-CHECKLIST.md requires the manual screen-reader a11y pass + GPL source link', async () => {
    const t = (await readFile('docs/ops/RELEASE-CHECKLIST.md', 'utf8')).toLowerCase();
    expect(t).toContain('nvda');
    expect(t).toContain('voiceover');
    expect(t).toContain('gpl');
    expect(t).toContain('corresponding source');
  });
});
```

- [ ] **Step 2: Run to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/docs-completeness.test.mjs`
Expected: FAIL — docs not found.

- [ ] **Step 3: Write minimal implementation**

`docs/monitoring/METRICS.md` — table of every metric from §13.3.3 (`play.move.latencyMs`, `analysis.game.latencyMs`, `analysis.job.depth`, `llm.ttft.ms`, `engine.primary.failoverRate`, `drill.correctRate`, `auth.signin.success/failure`, plus `analysis.deadletter.count` from §13.3.5) with type + source; the `LlmUsageRecord` field catalog (§13.3.4, **written by WS03's `recordLlmUsage` in `functions/src/lib/llmCeiling.ts`** — note the ownership explicitly so readers do not look for it in `ops/`, resolving the lib-overlap critic minor); and the §14.5 event→payload table for the `opsLogEvent` sink (`game_started`, `game_finished`, `session_started`, `engine_call`, `engine_failover`, `engine_error`, `analysis_started/completed/failed`, `mistake_labeled`, `profile_updated`, `llm_call`, `lesson_started/completed`, `drill_graded`, `concept_mastered/reopened`, `card_reviewed`) including the derived-metric formulas (analysis coverage, cache-hit rate, failover rate = `engine.failover.count / engine.call.count`, cost/active user, label agreement, drill solve rate). State that client events flow through `opsLogEvent` → `metrics/{yyyymmdd}/events` + `counters['event.<name>']` (REM-E3), that `play.move.latencyMs` is the `moveLatencyBeacon` `onRequest` path (§13.3.3), and that the per-event emit sites live in the domain plans (engine events WS04/WS05, analysis events WS08, drill_graded WS10, lesson events WS12) — WS14 owns the sink + catalog, not the distributed emit calls (coverage-minor on emission sites).

`docs/monitoring/DASHBOARDS.md` — the five Cloud Monitoring dashboards (Play health, Analysis pipeline, LLM cost, Engine failover, Auth) and the four alert policies verbatim from §13.3.3: *analysis p95 > 2× budget for 10 min; engine failover rate > 25% for 5 min; LLM daily spend > 80% of ceiling; Function error rate > 2% for 5 min → notify on-call channel*; plus the §13.3.5 analysis **dead-letter** alert (`analysis.deadletter.count > 0`, sourced from WS08's stuck-non-terminal-job sweep). Note the LLM-spend source is `metrics/{yyyymmdd}.llmSpendUsd` (WS03-written) and the failover source is `metrics/{yyyymmdd}.counters` (WS14 beacon-written).

`docs/ops/RUNBOOK.md` — the Wave −1 **bootstrap checklist** (REM-F1: create `chessiant-dev`/`-staging`/`-prod`; enable Auth(Google)/Firestore/Functions/Hosting each; create deploy service accounts + add `FIREBASE_SA_STAGING`/`FIREBASE_SA_PROD` to GitHub; populate Secret Manager `ANTHROPIC_API_KEY_UPPER`/`CHEAP` + `ENGINE_API_KEY_PRIMARY`; create reCAPTCHA Enterprise keys + record the site key into `VITE_RECAPTCHA_SITE_KEY`; record project ids into `.firebaserc` + per-env `.env` from `.env.example`); secret **rotation** (§13.1.3: create version → deploy/rollover ≤24h → disable old after 48h; rotate on leak or ≥180 days); **rollback** (`firebase hosting:rollback`; Functions redeploy previous tag; rules/indexes = redeploy prior `firestore.rules`/`firestore.indexes.json`); deploy promotion (main→staging, tag→prod approval); the **opsGc** schedule (daily 03:00 UTC GC of `rateLimits`/`idempotencyKeys` — Task 6); and analysis **dead-letter** re-enqueue (§13.3.5: WS08's stuck-job sweep; `analysisRerun({gameId})` for manual reset). Document the v1+v2 functions coexistence (`provisionUser` 1st-gen) so the typecheck/lint config supports both gens.

`docs/ops/RELEASE-CHECKLIST.md` — pre-release gate: all CI green; preview reviewed; **manual NVDA/VoiceOver screen-reader pass on play + drill flows** (§13.7); CSP/headers verified (§13.1.7, **no COOP/COEP** — single-thread WASM, REM-G2); third-party-notices includes stockfish.js **GPL-3.0** text **and a link to the exact upstream corresponding source/commit of the `stockfish-18-single` build** surfaced on WS13's Licenses/About screen (REM-G4 / day-one finding); secret-leak grep green; `.env.example` ↔ Secret Manager parity (REM-F1); backups confirmed (§13.8.2 daily Firestore export). Note that MVP is English-only (REM-G1) — no language picker is shipped, so no localized-Nova QA item is required.

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/docs-completeness.test.mjs`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add docs/monitoring/METRICS.md docs/monitoring/DASHBOARDS.md docs/ops/RUNBOOK.md docs/ops/RELEASE-CHECKLIST.md scripts/ci/__tests__/docs-completeness.test.mjs
git commit -m "docs(ops): add metrics catalog, dashboards/alerts, runbook+bootstrap, release checklist (§13.3/§13.7, REM-F1/G2/G4)"
```

---

## Task 22: Whole-app Definition-of-Done verifier

**Files:**
- Create: `scripts/ci/verify-dod.mjs`
- Test: `scripts/ci/__tests__/verify-dod.test.mjs`

**Interfaces:**
- Consumes: all prior tasks + the wave's built artifacts.
- Produces: `export function dodSteps(): Array<{ name: string; cmd: string }>` (the canonical ordered DoD command list from the orchestration's "one go" runbook) + a CLI that runs them in order and exits non-zero on the first failure. This is the single command an integrator runs to prove "the app works in one go."

- [ ] **Step 1: Write the failing test**

```js
// scripts/ci/__tests__/verify-dod.test.mjs
import { describe, it, expect } from 'vitest';
import { dodSteps } from '../verify-dod.mjs';

describe('verify-dod', () => {
  it('encodes the orchestration DoD command list in order', () => {
    const cmds = dodSteps().map((s) => s.cmd);
    expect(cmds[0]).toContain('pnpm install');
    expect(cmds.join(' ')).toContain('pnpm -r typecheck');
    expect(cmds.join(' ')).toContain('pnpm -r lint');
    expect(cmds.join(' ')).toContain('pnpm -r test');
    expect(cmds.join(' ')).toContain('test:emulator');
    expect(cmds.join(' ')).toContain('pnpm --filter web build');
    expect(cmds.join(' ')).toContain('test:e2e:ci');
  });
});
```

- [ ] **Step 2: Run to verify it fails**

Run: `pnpm exec vitest run scripts/ci/__tests__/verify-dod.test.mjs`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```js
// scripts/ci/verify-dod.mjs
import { spawnSync } from 'node:child_process';

/** The whole-app Definition of Done, in order (00-orchestration "one go" runbook). */
export function dodSteps() {
  return [
    { name: 'install',     cmd: 'pnpm install' },
    { name: 'typecheck',   cmd: 'pnpm -r typecheck' },
    { name: 'lint',        cmd: 'pnpm -r lint' },
    { name: 'unit+integ',  cmd: 'pnpm -r test' },
    { name: 'emulator',    cmd: 'pnpm run test:emulator' },
    { name: 'web build',   cmd: 'pnpm --filter web build' },
    { name: 'secret grep', cmd: 'node scripts/ci/check-bundle-secrets.mjs apps/web/dist' },
    { name: 'firebase cfg',cmd: 'node scripts/ci/compose-firebase-json.mjs --check' },
    { name: 'e2e',         cmd: 'pnpm --filter @chessiant/e2e run test:e2e:ci' },
  ];
}

if (import.meta.url === `file://${process.argv[1]}`) {
  for (const step of dodSteps()) {
    console.log(`\n=== DoD: ${step.name} → ${step.cmd} ===`);
    const r = spawnSync(step.cmd, { stdio: 'inherit', shell: true });
    if ((r.status ?? 1) !== 0) { console.error(`DoD FAILED at: ${step.name}`); process.exit(1); }
  }
  console.log('\nDoD PASSED: the app works in one go.');
}
```

- [ ] **Step 4: Run to verify it passes**

Run: `pnpm exec vitest run scripts/ci/__tests__/verify-dod.test.mjs`
Expected: PASS (1 test).

Then, after the full wave is integrated, run the real verifier:
Run: `node scripts/ci/verify-dod.mjs`
Expected: PASS — prints "DoD PASSED: the app works in one go."

- [ ] **Step 5: Commit**

```bash
git add scripts/ci/verify-dod.mjs scripts/ci/__tests__/verify-dod.test.mjs
git commit -m "ci: add whole-app Definition-of-Done verifier (single proof-of-integration command)"
```

---

## Integration & Self-Review Checklist (run after all tasks)

- [ ] **Ops domain wiring (REM-A1):** `functions/src/ops/index.ts` exports `opsLogEvent`, `moveLatencyBeacon`, `opsGc`; WS03's frozen `functions/src/index.ts` contains `export * from './ops'`; **WS14 never edited `functions/src/index.ts`** (`git diff --name-only main...HEAD` must not list it).
- [ ] **No `functions/src/lib/**` edits (REM-E4):** confirm WS14 added NO file under `functions/src/lib/`; the LLM cost/ceiling (`recordLlmUsage`/`checkLlmCeiling`/price table) is WS03's `llmCeiling.ts`, consumed by import only; the metrics/llmUsage write helpers also live in WS03 (the Wave-1 wrapper depends on them). `ops/yyyymmdd.ts` output matches WS03's `utcDayKey` (Task 12).
- [ ] **Canonical WS03 wrapper surface (deps blockers):** the `opsLogEvent` handler is written to WS03's single `(ctx)` signature with `bucket` (not `rateBucket`); `moveLatencyBeacon` uses `onRequestAuthed` (never `verifyBearer(req)` directly); both resolve the wrapper/verifyBearer seam blockers.
- [ ] **Shared symbols (REM-B1/C1):** confirm WS01 exports `LlmUsageRecord`, `MetricsDay` (+ additive `counters`), `EventName`, `OpsLogEventRequest`/`OpsLogEventResponse`, `MoveLatencyBeaconReq`, `ErrorEnvelope`/`ErrorCode` (§7.2 — `RESOURCE_EXHAUSTED`, never `RATE_LIMITED`), `OpsLogEventSchema`; if any is still a local mirror, file the WS01 request and switch the import (Task 12).
- [ ] **Testkit-only fixtures (REM-B2/F3):** `e2e/fixtures/seed.ts` seeds via `@chessiant/testkit` (`seedConcepts`/`seedPuzzleFixture`) and the happy-path drill solution is derived from `SAMPLE_PUZZLES[0]`; **no hand-rolled puzzle/concept data anywhere in `e2e/**`**.
- [ ] **Fake providers + upstream root scripts (REM-F3 + followability finding):** confirm WS04 + WS09 honor `CHESSIANT_FAKE_PROVIDERS=1` in the emulator; confirm WS01's root `package.json` defines `lint`/`typecheck`/`test`/`build`/`test:emulator`/`verify:themes` (request if absent); the happy-path E2E (Task 15) reaches the debrief + drill legs deterministically with no live LLM/engine/dump.
- [ ] **Theme snapshot (REM-F2):** `verify:themes` (WS01 root script) reads `packages/shared/src/lichessThemes.ts`, never the dump; CI green.
- [ ] **App Check (REM-E2):** App Check is unenforced in dev/emulator/test (so the integration + e2e suites pass); `VITE_RECAPTCHA_SITE_KEY` is in `.env.example` and is NOT flagged by `check-bundle-secrets`.
- [ ] **`firebase.json` (REM-G2 + critic minor):** `node scripts/ci/compose-firebase-json.mjs --check` green (WS01's `firebase.json` hosting headers equal the WS14 CSP fragment; **COOP/COEP absent**; `connect-src`/`worker-src` match §13.1.7 verbatim). WS14 did not edit `firebase.json`; WS01 is the sole hand-editor.
- [ ] **No cross-ownership edits:** `git diff --name-only main...HEAD` touches only WS14-owned paths (Global Constraints ownership list): `.github/**`, `e2e/**`, `functions/src/ops/**`, `scripts/ci/**`, `docs/ops/**`, `docs/monitoring/**`, `.env.example`.
- [ ] **DoD:** `node scripts/ci/verify-dod.mjs` prints "DoD PASSED" — sign-in → play → analysis → lesson+drill → profile update all green; `pnpm --filter web build` succeeds; `firebase deploy` targets validated by `firebase deploy --only … --dry-run` (run manually against the dev alias).
- [ ] **Spec coverage:** §13.5 CI gates ✓ (Task 18/19), §13.4 hermetic E2E layer ✓ (Tasks 13–17), §13.3 metrics/events ✓ (Tasks 2–7, 21), §13.1.7 headers/CSP ✓ (Task 9), §13.1.3 rotation + §13.5 rollback + REM-F1 bootstrap ✓ (Task 21), §13.7 a11y smoke + release pass ✓ (Tasks 17, 21), §14.5 event catalog + sink ✓ (Tasks 2, 4, 21), §7.11.2 `opsGc` ✓ (Task 6), REM-E3 analytics sink ✓ (Task 4), REM-F1 `.env.example` ✓ (Task 10).
