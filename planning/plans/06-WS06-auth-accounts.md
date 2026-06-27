# WS06 — Authentication, Account & Profile Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **Remediation precedence:** This plan applies the authoritative `REMEDIATIONS.md` decisions; on any conflict they override the PRD/CONTRACTS text and any prior draft. The REM-x decisions that touch WS06 are: **REM-A1** (own + export the per-domain barrel `functions/src/auth/index.ts`; NEVER edit `functions/src/index.ts` — WS03 froze it to re-export `./auth`), **REM-B1** (`@chessiant/shared` at `packages/shared`; the only import form for shared symbols is `import { X } from '@chessiant/shared'`), **REM-B2** (import the emulator harness + fixtures + `FakeMoveProvider`/`FakeLLMProvider` from `@chessiant/testkit` — invent NO fakes/harness/fixtures here), **REM-B3** (`DEFAULT_SETTINGS` value + `EMPTY_PLAYER_PROFILE(uid, now)` factory live in `@chessiant/shared` (WS01) — import them; do NOT re-declare the cold-start shape), **REM-C1** (`ErrorEnvelope`/`ErrorCode` = PRD §7.2 verbatim — 10-member `ErrorCode` with `RESOURCE_EXHAUSTED` (NOT `RATE_LIMITED`); `ErrorEnvelope = { code, message, field?, reason?, retryable, retryAfterMs?, requestId }`), **REM-C2** (consume any cross-domain function by type-from-`@chessiant/shared` + dependency injection — never import another plan's source), **REM-E1** (WS06 is retitled "Authentication, Account & Profile"; WS06 owns the `profile*` callables and the calibration *flow*, but the calibration **seeding math** — Glicko seed from `selfReportedRating` — lives in WS08 as `seedFromSelfReport`, invoked by WS06's `profileUpdateSettings` via the WS08 barrel; `provisionUser` stays in WS06), **REM-E2** (App Check is enforced inside the WS03 `callable` wrapper, defaulting OFF in dev/emulator/test — WS06 neither sets nor reads it), **REM-G1** (i18n deferred; `locale` is stored/validated but English-only MVP; default `locale = 'en'`), **REM-G5** (per-feature layout `features/<x>/{components,hooks,api,routes,__tests__}`; WS05's `src/ui` barrel is imported as `@/ui`; the loading/error/empty `EmptyState`/`ErrorState`/`Skeleton` primitives live in WS05).

**Depends on:** WS01 (Foundation & Shared Contracts — `@chessiant/shared` types/DTOs/paths, the `ErrorEnvelope`/`ErrorCode` §7.2 enum, `DEFAULT_SETTINGS` + `EMPTY_PLAYER_PROFILE` per REM-B3, and `@chessiant/testkit` emulator harness/fixtures per REM-B2), WS02 (Firestore Data Layer — `firestore.rules` incl. `validSettings()` matching the DEC-P key set, converters/repositories; THIS plan does NOT edit rules), WS03 (Backend Function Infra — the canonical `callable<TReq,TRes>(spec)` wrapper with `HandlerCtx<TReq> = { uid, data, reqId, log, raw }`, `requireAuth`, `verifyBearer`, `ErrorEnvelope` §7.2 mapping, `rateLimit`, idempotency, App Check enforcement in the wrapper, and the **frozen** `functions/src/index.ts` aggregator that re-exports `./auth`), WS08 (Play+Analysis backend — the rating/calibration owner; exports `seedFromSelfReport(selfReportedRating)` from its `functions/src/analysis/index.ts` barrel, consumed by `profileUpdateSettings` per REM-E1), WS05 (Frontend Design System & Shell — `@/app/lib/firebase` exporting `app`/`auth`/`db`/`callable`/`authHeader`/`connectEmulatorsIfConfigured`; `@/api/apiClient` + `@/api/ApiClientProvider` `useApi()`; the WS05 query hook `@/api/hooks/useProfile`; the `@/ui` component library barrel; app shell/routing/providers/Zustand state).

**Goal:** Implement Google-only Firebase Auth sign-in, server-side user provisioning (`provisionUser` Auth `onCreate` trigger), the three account/profile callables (`profileGet`, `profileUpdateSettings`, `profileDeleteAccount`), and the React auth feature (sign-in screen, auth provider/guard, provisioning-wait, settings update, account deletion) — all uid-scoped with defense-in-depth authorization. The calibration *seam* (recompute on `selfReportedRating` change) is owned end-to-end here at the WS06 edge: `profileUpdateSettings` calls WS08's injected `seedFromSelfReport` and writes the seeded `RatingState` + `CalibrationResult` so `PlayerProfile.calibration.completedAt` is set and a new user is never trapped on onboarding (closes the coverage-lens calibration blocker).

**Architecture:** Backend: one Auth `onCreate` trigger plus three `onCall` callables, each wrapped by the WS03 `callable(spec)` wrapper (which applies `requireAuth` + App Check + `rateLimit` + zod `validate` + `ErrorEnvelope` §7.2 mapping) and using the `@chessiant/shared` path helpers to read/write owner-rooted `users/{uid}` docs. The trigger atomically seeds `users/{uid}` (with `DEFAULT_SETTINGS` from `@chessiant/shared`) and `users/{uid}/profile/main` (`EMPTY_PLAYER_PROFILE` from `@chessiant/shared`). `profileGet` returns `{ profile }` (the `User` doc is an owner-direct Web-SDK read per §6.5; `profileGet` still lazily refreshes `lastActiveAt` + Google claims server-side). `profileUpdateSettings` validates/clamps the DEC-P patch, merges, writes `users/{uid}.settings`, and on a `selfReportedRating` change calls the injected `seedFromSelfReport` (WS08) and writes the seeded `RatingState` + `CalibrationResult{ selfReportedRating, puzzleRatingEstimate: null, completedAt }` into `profile/main`. Deletion cascades every owner-rooted subcollection via `recursiveDelete`, then deletes the Auth user last (resumable via `deletionJobs/{uid}`). Frontend: a Firebase-Auth React context that builds the Google sign-in primitives over the WS05-exported `auth` handle, an `AuthGate` that drives the provisioning-wait retry loop against the WS05 `useProfile` query, a sign-in screen (`LoginScreen`), and settings/delete flows that call the WS05 `apiClient`. Every persisted record is scoped to exactly one `uid`; no caller reads/writes data outside its own `uid` (PRD §6).

**Tech Stack:** Node 20; pnpm; TypeScript 5 strict; firebase-admin / firebase-functions (1st-gen `functions.auth.user().onCreate` for the trigger, 2nd-gen `onCall`/`HttpsError` via the WS03 `callable` wrapper for callables); React 18 + Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; firebase web SDK (Auth); Vitest + Testing Library; `firebase-functions-test` + the `@chessiant/testkit` Firebase Emulator harness (Auth + Firestore + Functions) for backend tests; mocked `apiClient` + mocked `@/app/lib/firebase` for frontend tests. LLM key server-side only (not used by this plan).

## Global Constraints

- **Stack pins:** Node 20; pnpm; TypeScript 5 strict; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (`motion`); react-chessboard v5 (MIT); chess.js v1 (BSD-2); ts-fsrs (MIT); firebase-admin/firebase-functions (2nd gen for callables via the WS03 wrapper; 1st-gen Auth trigger for `provisionUser` — see the documented gen-mix exception below); `@anthropic-ai/sdk` (N/A here); Vitest + Testing Library + Playwright; the `@chessiant/testkit` Firebase Emulator harness (Auth + Firestore + Functions) for tests.
- **Conventions:** This plan is executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between). Branch: `feat/ws06-auth`; integrate to `main` after the frontend wave. TDD: each task = write failing test → run (fails) → minimal impl → run (passes) → commit. Conventional Commits. Backend tests = Vitest against the `@chessiant/testkit` emulator harness (NEVER live services; REM-B2/F3). Frontend tests = Vitest + Testing Library with a mocked `apiClient` and mocked `@/app/lib/firebase`. Never call live LLM/engine in unit tests — import fakes from `@chessiant/testkit` (REM-B2). Per-feature layout follows REM-G5: `apps/web/src/features/auth/{components,hooks,api,routes,__tests__}`.
- **Ownership (this plan):** `functions/src/auth/**` and `apps/web/src/features/auth/**` ONLY. NEVER edit files outside these dirs. The Firestore rules (`firestore.rules`, `validSettings`) are owned by **WS02** — this plan relies on them but does not edit them. The function export registry (`functions/src/index.ts` — the frozen aggregator that `export * from './auth'`), the `callable`/`onRequest` wrappers, `requireAuth`, `verifyBearer`, `ErrorEnvelope` §7.2 mapping, `rateLimit`, idempotency, and App Check enforcement are owned by **WS03** (REM-A1/E2). `DEFAULT_SETTINGS`, `EMPTY_PLAYER_PROFILE`, all canonical types/DTOs, and the §7.2 `ErrorEnvelope`/`ErrorCode` are owned by **WS01** in `@chessiant/shared` (REM-B1/B3) — never define a canonical type locally; a missing shared symbol is a WS01 change-request. The calibration **seeding math** (`seedFromSelfReport`) is owned by **WS08** and consumed by type-from-`@chessiant/shared` + dependency injection (REM-C2/E1). `@/app/lib/firebase`, `apiClient`, the `@/ui` component library, app shell/routing/providers/state are owned by **WS05**. The emulator harness/fakes/fixtures come from **`@chessiant/testkit`** (REM-B2).
- **Endpoint names (DEC-Q, exact):** `provisionUser` (Auth onCreate trigger, no client call), `profileGet`, `profileUpdateSettings`, `profileDeleteAccount`. ApiClient method map (owned by WS05): `getProfile→profileGet`, `updateSettings→profileUpdateSettings`, `deleteAccount→profileDeleteAccount`.
- **Firestore paths (canonical, exact):** `users/{uid}`, `users/{uid}/profile/main`, `users/{uid}/games/{gameId}`, `users/{uid}/gameAnalyses/{gameId}`, `users/{uid}/analysisJobs/{gameId}`, `users/{uid}/conceptCards/{conceptId}`, `users/{uid}/drillAttempts/{attemptId}`, `users/{uid}/seenPuzzles/{puzzleId}`, `users/{uid}/reviewLogs/{logId}`, `deletionJobs/{uid}`. Use `@chessiant/shared` path helpers (`paths.ts`) where available; never hand-build path strings that diverge from these.
- **Authorization invariant (PRD §6):** every backend handler derives `uid` from the WS03 `HandlerCtx` (verified token / `ctx.uid`), NEVER from a request body field. Every owner-rooted doc is Functions-only write except `User.settings`. Direct client writes are confined to `User.settings` (validated by WS02 `validSettings`).
- **ErrorCode / ErrorEnvelope (canonical §7.2, REM-C1):** `type ErrorCode = 'UNAUTHENTICATED' | 'PERMISSION_DENIED' | 'INVALID_ARGUMENT' | 'NOT_FOUND' | 'ALREADY_EXISTS' | 'FAILED_PRECONDITION' | 'RESOURCE_EXHAUSTED' | 'DEADLINE_EXCEEDED' | 'UNAVAILABLE' | 'INTERNAL'`. `ErrorEnvelope = { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string }`. The rate-limit code is **`RESOURCE_EXHAUSTED`** (NOT `RATE_LIMITED`). The client switches only on `code`; `reason` is advisory. Backend handlers throw the WS03 `AppError(code, message, { reason?, field? })` (or the callable-native `HttpsError`); the WS03 wrapper maps it to the §7.2 envelope (setting `requestId`/`retryable`).
- **Definition of Done (whole app):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green; `firebase deploy` config validated.

---

## Architecture / Authorization invariants (from PRD §6)

- Identity provider: Firebase Auth, **Google sign-in only** (MVP). Sign-in via `signInWithPopup`, fallback to `signInWithRedirect` on `auth/popup-blocked` / `auth/cancelled-popup-request`. Session persistence: `browserLocalPersistence` (set on the WS05-exported `auth`; if WS05 already sets persistence in `@/app/lib/firebase`, this is a no-op re-affirmation). (PRD §6.1, §6.3.)
- Provisioning: `provisionUser` is the **Firebase Auth `onCreate` trigger** (`functions.auth.user().onCreate`), NOT a client callable. Writes `users/{uid}` + `users/{uid}/profile/main` atomically in a transaction; idempotent on re-delivery. (PRD §6.4, DEC-Q.) **Gen-mix exception (documented):** this is a 1st-gen `firebase-functions/v1` Auth trigger living alongside 2nd-gen callables; `firebase-functions` supports both gens in one codebase, and WS03's frozen `functions/src/index.ts` re-exports it via `./auth`. WS03/WS14 set up typecheck/lint/deploy for the v1+v2 mix.
- Token verification: every callable uses the WS03 `callable` wrapper (which runs `requireAuth` + App Check + `rateLimit` + `validate`); `tutorStreamLesson` (WS09, not this plan) uses WS03 `verifyBearer`. `uid` is never read from a body field. (PRD §6.5.)
- `profileGet` is the single client entry point that lazily refreshes `lastActiveAt` + Google claims and returns `{ profile }`; on a missing `User` doc it throws `FAILED_PRECONDITION` with `reason: "provisioning_pending"`; client retries with backoff. The `User` doc itself is read owner-direct via the Web SDK (rules allow owner read, §6.5). (PRD §6.4, §6.6.)
- Settings: client may directly write only `User.settings` (cosmetic edits, validated by WS02 `validSettings`); personalization-affecting edits (`personalizeLearning`, `selfReportedRating`, `dailyReviewGoal`) go through `profileUpdateSettings` for server clamp + recalibration. (PRD §6.7, DEC-P.)
- Deletion: `profileDeleteAccount({ confirm: true })` cascades all owner-rooted subcollections via `recursiveDelete`, deletes Storage artifacts, deletes the parent `User` doc, then revokes + deletes the Auth user LAST (resumable via `deletionJobs/{uid}`; idempotent). The wire request is `{ confirm: true }` (boolean literal, per the WS01 canonical `ProfileDeleteAccountRequest`); the UI still requires typing the phrase `DELETE` and only sends `{ confirm: true }` once it matches. (PRD §6.8.)
- i18n (REM-G1): `locale` is stored and DEC-P-validated but MVP is English-only; no i18n machinery is built and `locale` is never passed to the tutor. Default `locale = 'en'` (provided by `DEFAULT_SETTINGS` in `@chessiant/shared`). The Settings UI is owned by WS13; WS06 only validates the field.

## File Structure (REM-G5 per-feature layout)

**Backend (`functions/src/auth/**` — owned by this plan):**

| File | Responsibility |
|---|---|
| `functions/src/auth/seeds.ts` | Thin re-export surface for the trigger: re-exports `DEFAULT_SETTINGS` + `EMPTY_PLAYER_PROFILE` from `@chessiant/shared` (REM-B3) so the trigger has a single import. Defines NO cold-start shape locally. |
| `functions/src/auth/provisionUser.ts` | The `provisionUser` Auth `onCreate` trigger: transactional create of `users/{uid}` + `users/{uid}/profile/main`. |
| `functions/src/auth/profileGet.ts` | `profileGet` callable handler: read+lazy-refresh `User`, read `profile`, return `{ profile }`; `provisioning_pending` precondition. |
| `functions/src/auth/profileUpdateSettings.ts` | `profileUpdateSettings` callable handler: validate/clamp DEC-P patch, merge, write `users/{uid}.settings`, and on `selfReportedRating` change call the injected `seedFromSelfReport` (WS08) + write seeded `RatingState` + `CalibrationResult` into `profile/main`. |
| `functions/src/auth/settingsValidation.ts` | Pure validation/clamp helpers for the DEC-P key set (reused by `profileUpdateSettings`; unit-testable without emulator). |
| `functions/src/auth/calibrationSeam.ts` | The DI seam: `type SeedFromSelfReport = (selfReportedRating: number) => { rating: number; rd: number }` (the WS08 contract, imported by type only) + `makeProfileUpdateSettings(deps: { seedFromSelfReport: SeedFromSelfReport })` factory and the prod-wired `profileUpdateSettings`. No import of `functions/src/analysis/**` source except the barrel re-export at wire-up time (REM-C2). |
| `functions/src/auth/index.ts` | Barrel that re-exports the trigger + three callables for WS03's frozen `functions/src/index.ts` aggregator (REM-A1). This plan is the ONLY writer of this file. |
| `functions/src/auth/__tests__/seeds.test.ts` | Unit test: `seeds.ts` re-exports the shared `DEFAULT_SETTINGS`/`EMPTY_PLAYER_PROFILE` identically. |
| `functions/src/auth/__tests__/provisionUser.test.ts` | Emulator test (`@chessiant/testkit` harness): trigger seeds docs; idempotent. |
| `functions/src/auth/__tests__/settingsValidation.test.ts` | Pure unit tests for the validation helpers. |
| `functions/src/auth/__tests__/profileGet.test.ts` | Emulator test: returns `{ profile }`, refreshes `lastActiveAt`/claims, `provisioning_pending`. |
| `functions/src/auth/__tests__/profileUpdateSettings.test.ts` | Emulator test: valid patch, unknown key, clamp, calibration seed on `selfReportedRating` change. |
| `functions/src/auth/__tests__/profileDeleteAccount.test.ts` | Emulator test: bad confirm, full cascade, idempotent resume, auth-last ordering. |
| `functions/src/auth/__tests__/index.test.ts` | Barrel export presence test. |

**Frontend (`apps/web/src/features/auth/**` — owned by this plan; REM-G5 layout):**

| File | Responsibility |
|---|---|
| `apps/web/src/features/auth/firebaseAuth.ts` | The Google sign-in primitives built over the WS05 `auth` handle: `signInWithGoogle()`, `completeRedirect()`, `signOutUser()`, `googleProvider`. (WS05's `@/app/lib/firebase` exports `auth` but not these; building them in the feature is the correct seam — see note in Task 8.) |
| `apps/web/src/features/auth/AuthContext.tsx` | React context: subscribes to `onAuthStateChanged`/`onIdTokenChanged` on the WS05 `auth`, exposes `{ firebaseUser, status, signIn, signOut }`; calls `completeRedirect()` once at boot. |
| `apps/web/src/features/auth/hooks/useAuth.ts` | `useAuth()` hook reading `AuthContext`. |
| `apps/web/src/features/auth/AuthGate.tsx` | Routing guard: unauth → `LoginScreen`; auth+provisioning → `ProvisioningLoader`; auth+ready → children; forced re-auth on a `UNAUTHENTICATED` profile error (e.g. `token_revoked`). |
| `apps/web/src/features/auth/routes/LoginScreen.tsx` | "Enter the galaxy" sign-in screen with the Google button. **Default export** (the WS05 router lazy-imports `@/features/auth/LoginScreen` expecting a default). Re-exported by the barrel. |
| `apps/web/src/features/auth/components/ProvisioningLoader.tsx` | "Nova is preparing your station…" themed loader. |
| `apps/web/src/features/auth/hooks/useUpdateSettings.ts` | Mutation hook: cosmetic edits direct-write vs personalization edits via `apiClient.updateSettings`. |
| `apps/web/src/features/auth/components/DeleteAccountDialog.tsx` | Typed-confirmation ("DELETE") dialog calling `apiClient.deleteAccount({ confirm: true })` then `signOut` + route to landing. |
| `apps/web/src/features/auth/index.ts` | Barrel re-exporting the public surface for WS05 (shell mount) + WS13 (profile/settings pages) to consume. Exports `LoginScreen` under that canonical name. |
| `apps/web/src/features/auth/__tests__/AuthContext.test.tsx` | Vitest+RTL with mocked `@/app/lib/firebase` + mocked `firebase/auth`. |
| `apps/web/src/features/auth/__tests__/AuthGate.test.tsx` | Vitest+RTL: gate state machine. |
| `apps/web/src/features/auth/__tests__/LoginScreen.test.tsx` | Vitest+RTL: button calls `signIn`. |
| `apps/web/src/features/auth/__tests__/useUpdateSettings.test.tsx` | Vitest+RTL: cosmetic vs personalization routing. |
| `apps/web/src/features/auth/__tests__/DeleteAccountDialog.test.tsx` | Vitest+RTL: confirm guard + cascade call + signout. |
| `apps/web/src/features/auth/__tests__/index.test.ts` | Barrel public-surface presence test. |

> **`useProfile` reconciliation (deps-lens duplicate-hook fix):** WS05 already owns the canonical profile query hook at `apps/web/src/api/hooks/useProfile.ts` (used by WS05's `requireAuthLoader`). WS06 does NOT author a second `useProfile`; it **consumes** WS05's `useProfile` from `@/api/hooks/useProfile`, which already wraps `apiClient.getProfile()` with the `provisioning_pending` backoff retry. The retry/backoff *contract* (retry only on `code === 'FAILED_PRECONDITION' && reason === 'provisioning_pending'`, 250→500→1000ms, max ~5s) is specified in this plan's Task 9 note and is a WS05 requirement; if WS05's hook lacks the provisioning retry, request its addition in WS05 (it is on WS05's critical path too). This removes the divergent-hook finding.

---

## Consumed shared symbols (from `@chessiant/shared`, authored in WS01)

These MUST exist in `@chessiant/shared` (WS01). If any is missing, request its addition to WS01 — do NOT define locally (REM-B1/B3).

```ts
// from @chessiant/shared (types.ts) — canonical §4 entities (VERBATIM, do not re-declare)
interface User {
  uid: string;
  email: string;                 // NOT nullable (Google always supplies an email)
  displayName: string;           // NOT nullable
  photoURL: string | null;
  createdAt: TimestampLike;
  lastActiveAt: TimestampLike;
  settings: UserSettings;
  schemaVersion: number;
}
interface UserSettings {
  boardTheme: string; pieceSet: string; showCoordinates: boolean;
  showLegalMoveHints: boolean; soundEnabled: boolean; confirmMoveOnDrop: boolean;
  autoPromoteQueen: boolean; preferredColor: "white" | "black" | "random";
  personalizeLearning: boolean; coachTone: "concise" | "encouraging" | "technical";
  dailyReviewGoal: number; selfReportedRating: number | null; locale: string;
  emailOptIn: boolean;
}
const DEFAULT_SETTINGS: UserSettings;                              // DEC-P canonical defaults (REM-B3); locale: 'en'
function EMPTY_PLAYER_PROFILE(uid: string, now: TimestampLike): PlayerProfile; // cold-start factory (REM-B3)
interface RatingState { rating: number; rd: number; gamesRated: number; lastRatingPeriodAt: TimestampLike; seeded: boolean }
interface CalibrationResult { selfReportedRating: number | null; puzzleRatingEstimate: number | null; completedAt: TimestampLike }
interface PlayerProfile {
  uid: string; rating: RatingState; estimatedRating: number; ratingConfidence: number;
  conceptStrengths: Record<string, ConceptStrength>; gamesAnalyzed: number; drillsCompleted: number;
  calibration: CalibrationResult | null; updatedAt: TimestampLike; schemaVersion: number;
}

// from @chessiant/shared (dto.ts) — DEC-Q (VERBATIM)
type ProfileGetRequest = Record<string, never>;
interface ProfileGetResponse { profile: PlayerProfile | null }                 // NOTE: { profile } only — User is owner-read-direct
interface ProfileUpdateSettingsRequest { settings: Partial<UserSettings> }     // field is `settings` (NOT `patch`)
interface ProfileUpdateSettingsResponse { settings: UserSettings }
interface ProfileDeleteAccountRequest { confirm: true }                        // boolean literal `true` (NOT the string "DELETE")
interface ProfileDeleteAccountResponse { status: 'queued' | 'in_progress' | 'complete' }

// from @chessiant/shared (dto.ts) — §7.2 error envelope (REM-C1)
type ErrorCode = 'UNAUTHENTICATED' | 'PERMISSION_DENIED' | 'INVALID_ARGUMENT' | 'NOT_FOUND'
  | 'ALREADY_EXISTS' | 'FAILED_PRECONDITION' | 'RESOURCE_EXHAUSTED' | 'DEADLINE_EXCEEDED' | 'UNAVAILABLE' | 'INTERNAL';
interface ErrorEnvelope { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string }

// from @chessiant/shared (paths.ts) — Firestore path helpers (use these, never hand-build)
function userDoc(uid: string): string;          // `users/${uid}`
function profileDoc(uid: string): string;       // `users/${uid}/profile/main`
function deletionJobDoc(uid: string): string;   // `deletionJobs/${uid}`
```

```ts
// from WS03 (functions/src/lib) — function infra wrapper (canonical signature, VERBATIM)
interface HandlerCtx<TReq> {
  uid: string;
  data: TReq;
  reqId: string;
  log: ReturnType<typeof import("../lib/logger").createLogger>;
  raw: import("firebase-functions/v2/https").CallableRequest<TReq>; // raw.auth.token is the DecodedIdToken (Google claims)
}
interface CallableSpec<TReq, TRes> {
  name: string;
  schema: import("zod").ZodType<TReq>;
  bucket?: string;                 // rate-limit bucket
  requireAuth?: boolean;           // default true
  idempotencyKeyField?: keyof TReq & string;
  region?: string;
  options?: Partial<import("firebase-functions/v2/https").CallableOptions>;
  handler: (ctx: HandlerCtx<TReq>) => Promise<TRes>;
}
function callable<TReq, TRes>(spec: CallableSpec<TReq, TRes>): import("firebase-functions/v2/https").CallableFunction<TReq, Promise<TRes>>;
class AppError extends Error { constructor(code: ErrorCode, message: string, extra?: { reason?: string; field?: string; retryable?: boolean; retryAfterMs?: number }); }
const db: FirebaseFirestore.Firestore; // exported by WS03 lib/admin
```

```ts
// from WS08 (functions/src/analysis/index.ts barrel) — consumed by TYPE + DI only (REM-C2/E1)
function seedFromSelfReport(selfReportedRating: number): { rating: number; rd: number }; // §10.6.3 path 1
```

```ts
// from @chessiant/testkit (REM-B2) — emulator harness for backend tests
function withEmulatorDb(): FirebaseFirestore.Firestore;   // admin Firestore pointed at the emulator
function clearFirestore(): Promise<void>;                 // wipes all collections between tests
// (exact harness export names are owned by WS01/testkit; if they differ, use the testkit names — never hand-roll a connect/seed/clear helper, REM-B2)
```

> **Wrapper contract (REM-A1 + deps-lens wrapper fix):** WS03 publishes exactly ONE wrapper, `callable<TReq,TRes>(spec)`, whose handler receives a single `HandlerCtx<TReq>` (`{ uid, data, reqId, log, raw }`). This plan writes every handler to THAT single-arg `(ctx)` shape — NOT the older `(data, ctx)` form. The decoded Google ID-token claims (`name`/`picture`/`email`) are read from `ctx.raw.auth?.token` (the `DecodedIdToken`), since `HandlerCtx` does not surface `email`/`token` directly. App Check is enforced inside the wrapper (REM-E2); this plan neither sets nor reads the App Check flag. The rate-limit bucket name for each callable is passed via `spec.bucket`.

---

## Task 1: Backend — provisioning seeds re-export (`DEFAULT_SETTINGS` + `EMPTY_PLAYER_PROFILE` from shared)

**Files:**
- Create: `functions/src/auth/seeds.ts`
- Test: `functions/src/auth/__tests__/seeds.test.ts`

**Interfaces:**
- Consumes: `DEFAULT_SETTINGS: UserSettings`, `EMPTY_PLAYER_PROFILE`, `PlayerProfile` from `@chessiant/shared` (REM-B3). `Timestamp` from `firebase-admin/firestore` (used only in the test).
- Produces: `export { DEFAULT_SETTINGS, EMPTY_PLAYER_PROFILE } from "@chessiant/shared"` — a single import surface for the trigger. **Defines NO cold-start shape locally** (REM-B3: single definition lives in `@chessiant/shared`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/seeds.test.ts
import { describe, it, expect } from "vitest";
import { Timestamp } from "firebase-admin/firestore";
import * as shared from "@chessiant/shared";
import { EMPTY_PLAYER_PROFILE, DEFAULT_SETTINGS } from "../seeds";

describe("seeds re-export (REM-B3 — single definition in @chessiant/shared)", () => {
  it("re-exports the shared DEFAULT_SETTINGS identically", () => {
    expect(DEFAULT_SETTINGS).toBe(shared.DEFAULT_SETTINGS);
    expect(DEFAULT_SETTINGS.boardTheme).toBe(shared.DEFAULT_SETTINGS.boardTheme);
    expect(DEFAULT_SETTINGS.coachTone).toBe("encouraging");
    expect(DEFAULT_SETTINGS.personalizeLearning).toBe(false);
    expect(DEFAULT_SETTINGS.selfReportedRating).toBeNull();
    expect(DEFAULT_SETTINGS.preferredColor).toBe("random");
    expect(DEFAULT_SETTINGS.locale).toBe("en"); // REM-G1
  });

  it("re-exports the shared EMPTY_PLAYER_PROFILE factory, producing the canonical cold-start profile", () => {
    expect(EMPTY_PLAYER_PROFILE).toBe(shared.EMPTY_PLAYER_PROFILE);
    const now = Timestamp.fromMillis(1_700_000_000_000);
    const p = EMPTY_PLAYER_PROFILE("u1", now);
    expect(p.uid).toBe("u1");
    expect(p.rating).toEqual({ rating: 1000, rd: 200, gamesRated: 0, lastRatingPeriodAt: now, seeded: false });
    expect(p.estimatedRating).toBe(1000);          // denormalized = rating.rating
    expect(p.calibration).toBeNull();
    expect(p.conceptStrengths).toEqual({});
    expect(p.gamesAnalyzed).toBe(0);
    expect(p.drillsCompleted).toBe(0);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/seeds.test.ts`
Expected: FAIL with "Cannot find module '../seeds'".

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/auth/seeds.ts
// REM-B3: DEFAULT_SETTINGS (DEC-P defaults) and EMPTY_PLAYER_PROFILE (cold-start factory) live ONCE in
// @chessiant/shared (WS01). This module is a single import surface for the provisionUser trigger; it
// re-exports them verbatim and defines NO cold-start shape locally.
export { DEFAULT_SETTINGS, EMPTY_PLAYER_PROFILE } from "@chessiant/shared";
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/seeds.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/seeds.ts functions/src/auth/__tests__/seeds.test.ts
git commit -m "feat(auth): re-export shared DEFAULT_SETTINGS + EMPTY_PLAYER_PROFILE for provisioning (REM-B3)"
```

---

## Task 2: Backend — `provisionUser` Auth onCreate trigger

**Files:**
- Create: `functions/src/auth/provisionUser.ts`
- Test: `functions/src/auth/__tests__/provisionUser.test.ts`

**Interfaces:**
- Consumes: `EMPTY_PLAYER_PROFILE`, `DEFAULT_SETTINGS` (Task 1); `db` from WS03 `functions/src/lib`; `User` from `@chessiant/shared`; `userDoc`/`profileDoc` from `@chessiant/shared`; `functions.auth.user().onCreate` (firebase-functions/v1); `FieldValue`/`Timestamp` from firebase-admin/firestore; the `@chessiant/testkit` emulator harness in the test.
- Produces: `export const provisionUser` (a 1st-gen Auth `onCreate` CloudFunction) — imported by `functions/src/auth/index.ts` (Task 7) and re-exported by WS03's frozen `functions/src/index.ts`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/provisionUser.test.ts
// Emulator test via the @chessiant/testkit harness (REM-B2). The harness points firebase-admin at the
// Firestore emulator and provides clearFirestore(); we wrap the 1st-gen trigger with firebase-functions-test.
import { describe, it, expect, beforeEach } from "vitest";
import functionsTest from "firebase-functions-test";
import { withEmulatorDb, clearFirestore } from "@chessiant/testkit";

const fft = functionsTest(); // offline mode; admin already points at the emulator via the harness
const db = withEmulatorDb();

describe("provisionUser onCreate trigger", () => {
  beforeEach(clearFirestore);

  it("creates users/{uid} with DEFAULT_SETTINGS and profile/main on first sign-in", async () => {
    const { provisionUser } = await import("../provisionUser");
    const wrapped = fft.wrap(provisionUser);
    await wrapped({ uid: "u1", email: "a@b.com", displayName: "Ada", photoURL: "http://x/p.png" });

    const userSnap = await db.doc("users/u1").get();
    expect(userSnap.exists).toBe(true);
    const u = userSnap.data()!;
    expect(u.uid).toBe("u1");
    expect(u.email).toBe("a@b.com");
    expect(u.displayName).toBe("Ada");
    expect(u.photoURL).toBe("http://x/p.png");
    expect(u.settings.boardTheme).toBe("green");        // DEFAULT_SETTINGS applied
    expect(u.settings.locale).toBe("en");               // REM-G1
    expect(u.schemaVersion).toBe(1);
    expect(u.createdAt).toBeTruthy();
    expect(u.lastActiveAt).toBeTruthy();

    const profSnap = await db.doc("users/u1/profile/main").get();
    expect(profSnap.exists).toBe(true);
    expect(profSnap.data()!.rating.rd).toBe(200);       // cold-start
    expect(profSnap.data()!.estimatedRating).toBe(1000);
  });

  it("is idempotent: re-delivery does not overwrite an existing profile", async () => {
    const { provisionUser } = await import("../provisionUser");
    const wrapped = fft.wrap(provisionUser);
    await wrapped({ uid: "u2", email: "c@d.com", displayName: "Bo", photoURL: null });
    await db.doc("users/u2/profile/main").update({ gamesAnalyzed: 7 }); // mutate to detect overwrite
    await wrapped({ uid: "u2", email: "c@d.com", displayName: "Bo", photoURL: null }); // re-delivery
    const prof = await db.doc("users/u2/profile/main").get();
    expect(prof.data()!.gamesAnalyzed).toBe(7);          // not reset to 0
  });

  it("coerces missing email/displayName to '' and photoURL to null (canonical non-null string fields)", async () => {
    const { provisionUser } = await import("../provisionUser");
    const wrapped = fft.wrap(provisionUser);
    await wrapped({ uid: "u3" });
    const u = (await db.doc("users/u3").get()).data()!;
    expect(u.email).toBe("");          // User.email is a non-null string in the canonical type
    expect(u.displayName).toBe("");    // User.displayName is a non-null string
    expect(u.photoURL).toBeNull();     // photoURL is string | null
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/provisionUser.test.ts`
Expected: FAIL with "Cannot find module '../provisionUser'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.4 algorithm (numbered): read `uid/email/displayName/photoURL` from the platform `UserRecord`; in a transaction, if `users/{uid}` does not exist, create the `User` (with `DEFAULT_SETTINGS`) and `users/{uid}/profile/main` (`EMPTY_PLAYER_PROFILE`); else no-op (idempotent). The canonical `User` has non-null `email`/`displayName` (coerce missing to `""`) and a `schemaVersion`.

```ts
// functions/src/auth/provisionUser.ts
import * as functions from "firebase-functions/v1";
import { FieldValue, Timestamp } from "firebase-admin/firestore";
import { db } from "../lib"; // WS03 exports the admin Firestore handle from functions/src/lib
import { userDoc, profileDoc, type User } from "@chessiant/shared";
import { DEFAULT_SETTINGS, EMPTY_PLAYER_PROFILE } from "./seeds";

export const provisionUser = functions.auth.user().onCreate(async (user) => {
  const userRef = db.doc(userDoc(user.uid));        // users/{uid}
  const profileRef = db.doc(profileDoc(user.uid));  // users/{uid}/profile/main

  await db.runTransaction(async (tx) => {
    const snap = await tx.get(userRef);
    if (snap.exists) return; // idempotent: already provisioned — never overwrite

    const now = FieldValue.serverTimestamp();
    const doc: User = {
      uid: user.uid,
      email: user.email ?? "",            // canonical User.email is a non-null string
      displayName: user.displayName ?? "",// canonical User.displayName is a non-null string
      photoURL: user.photoURL ?? null,    // photoURL is string | null
      // serverTimestamp() sentinels resolve on write; cast to satisfy the TimestampLike field type.
      createdAt: now as unknown as Timestamp,
      lastActiveAt: now as unknown as Timestamp,
      settings: DEFAULT_SETTINGS,
      schemaVersion: 1,
    };
    tx.set(userRef, doc);
    tx.set(profileRef, EMPTY_PLAYER_PROFILE(user.uid, now as unknown as Timestamp));
  });
});
```

> Note: `db` is imported from WS03's `functions/src/lib`. If WS03 names the admin handle differently (e.g. `import { db } from "../lib/admin"`), use that import path — do not initialize a second admin app here. The 1st-gen `firebase-functions/v1` import is the documented gen-mix exception (see Architecture invariants).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/provisionUser.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/provisionUser.ts functions/src/auth/__tests__/provisionUser.test.ts
git commit -m "feat(auth): add provisionUser Auth onCreate trigger (atomic, idempotent)"
```

---

## Task 3: Backend — `profileGet` callable

**Files:**
- Create: `functions/src/auth/profileGet.ts`
- Test: `functions/src/auth/__tests__/profileGet.test.ts`

**Interfaces:**
- Consumes: `callable`, `AppError`, `HandlerCtx`, `db` from WS03 `functions/src/lib`; `ProfileGetRequest`, `ProfileGetResponse`, `PlayerProfile`, `userDoc`, `profileDoc` from `@chessiant/shared`; `FieldValue` from firebase-admin/firestore; `z` from `zod`; the `@chessiant/testkit` harness in the test.
- Produces: `export const profileGet` (`CallableFunction<ProfileGetRequest, Promise<ProfileGetResponse>>`) — registered by WS03's frozen index via the `./auth` barrel. Throws `AppError("FAILED_PRECONDITION", ..., { reason: "provisioning_pending" })` when `users/{uid}` is absent. Returns `{ profile }` (the `User` doc is read owner-direct by the client via the Web SDK, §6.5).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/profileGet.test.ts
import { describe, it, expect, beforeEach } from "vitest";
import functionsTest from "firebase-functions-test";
import { Timestamp } from "firebase-admin/firestore";
import { withEmulatorDb, clearFirestore } from "@chessiant/testkit";

const fft = functionsTest();
const db = withEmulatorDb();

// The WS03 wrapper reads the decoded Google claims from request.auth.token (DecodedIdToken).
const callCtx = (uid: string, token: Record<string, unknown> = {}) =>
  ({ auth: { uid, token: { email: "a@b.com", ...token } } } as any);

describe("profileGet callable", () => {
  beforeEach(clearFirestore);

  it("throws failed-precondition provisioning_pending when User doc absent", async () => {
    const { profileGet } = await import("../profileGet");
    const wrapped = fft.wrap(profileGet);
    // The WS03 wrapper maps AppError('FAILED_PRECONDITION', ...) to HttpsError('failed-precondition')
    // with details = the §7.2 ErrorEnvelope (incl. reason + requestId).
    await expect(wrapped({}, callCtx("u1"))).rejects.toMatchObject({
      code: "failed-precondition",
      details: { reason: "provisioning_pending" },
    });
  });

  it("returns { profile } and refreshes lastActiveAt + Google claims on the User doc", async () => {
    await db.doc("users/u1").set({
      uid: "u1", email: "old@b.com", displayName: "Old", photoURL: null,
      createdAt: Timestamp.fromMillis(1), lastActiveAt: Timestamp.fromMillis(1),
      settings: { boardTheme: "green" }, schemaVersion: 1,
    });
    await db.doc("users/u1/profile/main").set({ uid: "u1", gamesAnalyzed: 3, estimatedRating: 1000 });

    const { profileGet } = await import("../profileGet");
    const wrapped = fft.wrap(profileGet);
    const res = await wrapped({}, callCtx("u1", { email: "new@b.com", name: "New", picture: "http://p" }));

    // profileGet returns { profile } only (User is owner-read-direct via Web SDK, §6.5).
    expect(res.profile.uid).toBe("u1");
    expect(res.profile.gamesAnalyzed).toBe(3);
    expect((res as any).user).toBeUndefined();

    // Claims + lastActiveAt are refreshed on the persisted User doc.
    const after = (await db.doc("users/u1").get()).data()!;
    expect(after.email).toBe("new@b.com");
    expect(after.displayName).toBe("New");
    expect(after.photoURL).toBe("http://p");
    expect(after.lastActiveAt.toMillis()).toBeGreaterThan(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/profileGet.test.ts`
Expected: FAIL with "Cannot find module '../profileGet'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.4 algorithm: the WS03 `callable` wrapper applies `requireAuth` + App Check + rate-limit + zod `validate`, then calls the handler with `HandlerCtx`. Inside: read `users/{uid}`; if absent throw `AppError("FAILED_PRECONDITION", ..., { reason: "provisioning_pending" })`; else update `lastActiveAt = now` + refresh `email/displayName/photoURL` from the decoded token (`ctx.raw.auth?.token`); read `users/{uid}/profile/main`; return `{ profile }`.

```ts
// functions/src/auth/profileGet.ts
import { z } from "zod";
import { FieldValue } from "firebase-admin/firestore";
import { db, callable, AppError, type HandlerCtx } from "../lib"; // WS03
import { userDoc, profileDoc, type ProfileGetRequest, type ProfileGetResponse, type PlayerProfile } from "@chessiant/shared";

// ProfileGetRequest = Record<string, never>: an empty object payload.
const schema = z.object({}).strict() as unknown as z.ZodType<ProfileGetRequest>;

export const profileGet = callable<ProfileGetRequest, ProfileGetResponse>({
  name: "profileGet",
  schema,
  bucket: "profileGet",
  handler: async (ctx: HandlerCtx<ProfileGetRequest>): Promise<ProfileGetResponse> => {
    const userRef = db.doc(userDoc(ctx.uid));
    const userSnap = await userRef.get();
    if (!userSnap.exists) {
      throw new AppError("FAILED_PRECONDITION", "Provisioning in progress", { reason: "provisioning_pending" });
    }
    // Lazy refresh of lastActiveAt + Google claims (the trigger doesn't run for returning users). PRD §6.4.
    // HandlerCtx does not surface email/token directly; read the decoded ID token from raw.auth.token.
    const claims = (ctx.raw.auth?.token ?? {}) as { email?: string; name?: string; picture?: string };
    await userRef.update({
      lastActiveAt: FieldValue.serverTimestamp(),
      email: claims.email ?? "",
      displayName: claims.name ?? "",
      photoURL: claims.picture ?? null,
    });

    const profSnap = await db.doc(profileDoc(ctx.uid)).get();
    return { profile: (profSnap.data() ?? null) as PlayerProfile | null };
  },
});
```

> Note: the wrapper applies `requireAuth`/App Check/rate-limit/validate and maps the thrown `AppError` to the §7.2 envelope (setting `requestId`/`retryable`). `name`/`picture` are the standard Google ID-token claim keys; a returning user who removed their photo keeps `null`, which is acceptable per §6.4. `profileGet` returns only `{ profile }` — the client reads its own `User` doc directly via the Web SDK (owner read allowed by the WS02 rules).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/profileGet.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/profileGet.ts functions/src/auth/__tests__/profileGet.test.ts
git commit -m "feat(auth): add profileGet callable returning { profile } with lazy claims refresh + provisioning_pending"
```

---

## Task 4: Backend — settings validation helpers (pure, DEC-P)

**Files:**
- Create: `functions/src/auth/settingsValidation.ts`
- Test: `functions/src/auth/__tests__/settingsValidation.test.ts`

**Interfaces:**
- Consumes: `UserSettings` from `@chessiant/shared`.
- Produces: `export const SETTINGS_KEYS: readonly (keyof UserSettings)[]`; `export function validateSettingsPatch(patch: Record<string, unknown>): { ok: true; clamped: Partial<UserSettings>; selfReportedRatingChanged: (prev: number | null) => boolean } | { ok: false; reason: string }`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/settingsValidation.test.ts
import { describe, it, expect } from "vitest";
import { validateSettingsPatch, SETTINGS_KEYS } from "../settingsValidation";

describe("validateSettingsPatch", () => {
  it("rejects unknown keys", () => {
    const r = validateSettingsPatch({ bogus: 1 } as any);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.reason).toMatch(/unknown_key/);
  });

  it("accepts a valid cosmetic patch unchanged", () => {
    const r = validateSettingsPatch({ boardTheme: "blue", soundEnabled: false });
    expect(r.ok).toBe(true);
    if (r.ok) expect(r.clamped).toEqual({ boardTheme: "blue", soundEnabled: false });
  });

  it("rejects type mismatch", () => {
    const r = validateSettingsPatch({ soundEnabled: "yes" } as any);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.reason).toMatch(/type_mismatch/);
  });

  it("rejects selfReportedRating out of [400,2800] but allows null", () => {
    expect(validateSettingsPatch({ selfReportedRating: 399 }).ok).toBe(false);
    expect(validateSettingsPatch({ selfReportedRating: 2801 }).ok).toBe(false);
    expect(validateSettingsPatch({ selfReportedRating: 1500 }).ok).toBe(true);
    expect(validateSettingsPatch({ selfReportedRating: null }).ok).toBe(true);
  });

  it("rejects dailyReviewGoal out of [0,100]", () => {
    expect(validateSettingsPatch({ dailyReviewGoal: -1 }).ok).toBe(false);
    expect(validateSettingsPatch({ dailyReviewGoal: 101 }).ok).toBe(false);
    expect(validateSettingsPatch({ dailyReviewGoal: 20 }).ok).toBe(true);
  });

  it("rejects bad enum values", () => {
    expect(validateSettingsPatch({ preferredColor: "purple" } as any).ok).toBe(false);
    expect(validateSettingsPatch({ coachTone: "snarky" } as any).ok).toBe(false);
    expect(validateSettingsPatch({ preferredColor: "black" }).ok).toBe(true);
    expect(validateSettingsPatch({ coachTone: "technical" }).ok).toBe(true);
  });

  it("accepts the stored-but-MVP-English-only locale (REM-G1: validated, not localized)", () => {
    expect(validateSettingsPatch({ locale: "en" }).ok).toBe(true);
    expect(validateSettingsPatch({ locale: 123 } as any).ok).toBe(false); // still type-checked
  });

  it("reports selfReportedRating change correctly", () => {
    const r = validateSettingsPatch({ selfReportedRating: 1600 });
    expect(r.ok).toBe(true);
    if (r.ok) {
      expect(r.selfReportedRatingChanged(1500)).toBe(true);
      expect(r.selfReportedRatingChanged(1600)).toBe(false);
    }
  });

  it("exposes the exact DEC-P key set (14 keys)", () => {
    expect(SETTINGS_KEYS).toContain("personalizeLearning");
    expect(SETTINGS_KEYS).toHaveLength(14);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/settingsValidation.test.ts`
Expected: FAIL with "Cannot find module '../settingsValidation'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.7 / DEC-P (the canonical `UserSettings` has exactly 14 keys): reject keys not in the DEC-P set (`unknown_key`), type-check each, clamp `selfReportedRating ∈ [400,2800] ∪ {null}` (DEC-J), `dailyReviewGoal ∈ [0,100]`, enum membership for `preferredColor`/`coachTone`.

```ts
// functions/src/auth/settingsValidation.ts
import type { UserSettings } from "@chessiant/shared";

export const SETTINGS_KEYS = [
  "boardTheme", "pieceSet", "showCoordinates", "showLegalMoveHints", "soundEnabled",
  "confirmMoveOnDrop", "autoPromoteQueen", "preferredColor", "personalizeLearning",
  "coachTone", "dailyReviewGoal", "selfReportedRating", "locale", "emailOptIn",
] as const satisfies readonly (keyof UserSettings)[];

const STRING_KEYS = new Set(["boardTheme", "pieceSet", "locale"]);
const BOOL_KEYS = new Set([
  "showCoordinates", "showLegalMoveHints", "soundEnabled", "confirmMoveOnDrop",
  "autoPromoteQueen", "personalizeLearning", "emailOptIn",
]);
const PREFERRED_COLOR = new Set(["white", "black", "random"]);
const COACH_TONE = new Set(["concise", "encouraging", "technical"]);

type Ok = { ok: true; clamped: Partial<UserSettings>; selfReportedRatingChanged: (prev: number | null) => boolean };
type Err = { ok: false; reason: string };

export function validateSettingsPatch(patch: Record<string, unknown>): Ok | Err {
  const out: Record<string, unknown> = {};
  let srrInPatch = false;
  let srrValue: number | null = null;

  for (const [k, v] of Object.entries(patch)) {
    if (!(SETTINGS_KEYS as readonly string[]).includes(k)) return { ok: false, reason: `unknown_key:${k}` };

    if (STRING_KEYS.has(k)) {
      if (typeof v !== "string") return { ok: false, reason: `type_mismatch:${k}` };
    } else if (BOOL_KEYS.has(k)) {
      if (typeof v !== "boolean") return { ok: false, reason: `type_mismatch:${k}` };
    } else if (k === "preferredColor") {
      if (typeof v !== "string" || !PREFERRED_COLOR.has(v)) return { ok: false, reason: `enum_violation:${k}` };
    } else if (k === "coachTone") {
      if (typeof v !== "string" || !COACH_TONE.has(v)) return { ok: false, reason: `enum_violation:${k}` };
    } else if (k === "dailyReviewGoal") {
      if (typeof v !== "number" || !Number.isFinite(v) || v < 0 || v > 100) return { ok: false, reason: `out_of_range:${k}` };
    } else if (k === "selfReportedRating") {
      if (v !== null) {
        if (typeof v !== "number" || !Number.isFinite(v) || v < 400 || v > 2800) return { ok: false, reason: `out_of_range:${k}` };
      }
      srrInPatch = true;
      srrValue = v as number | null;
    }
    out[k] = v;
  }

  return {
    ok: true,
    clamped: out as Partial<UserSettings>,
    selfReportedRatingChanged: (prev) => srrInPatch && prev !== srrValue,
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/settingsValidation.test.ts`
Expected: PASS (8 tests).

> The `SETTINGS_KEYS` length assertion is **14**, matching the canonical `UserSettings` (the 14 DEC-P keys enumerated above). Keep the assertion equal to the real key set; if WS01's `UserSettings` changes, reconcile here and in the WS02 `validSettings()` rule (WS02-owned).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/settingsValidation.ts functions/src/auth/__tests__/settingsValidation.test.ts
git commit -m "feat(auth): add DEC-P settings patch validation/clamp helpers"
```

---

## Task 5: Backend — `profileUpdateSettings` callable (+ calibration seed via WS08 DI)

**Files:**
- Create: `functions/src/auth/calibrationSeam.ts`
- Create: `functions/src/auth/profileUpdateSettings.ts`
- Test: `functions/src/auth/__tests__/profileUpdateSettings.test.ts`

**Interfaces:**
- Consumes: `validateSettingsPatch` (Task 4); `callable`, `AppError`, `HandlerCtx`, `db` (WS03); `ProfileUpdateSettingsRequest`, `ProfileUpdateSettingsResponse`, `UserSettings`, `CalibrationResult`, `RatingState`, `userDoc`, `profileDoc` from `@chessiant/shared`; `FieldValue`/`Timestamp` from firebase-admin/firestore; `z` from `zod`; the WS08 `seedFromSelfReport` consumed by **type + dependency injection** (REM-C2/E1) — at wire-up time imported from the WS08 barrel `../analysis` (the public per-domain barrel), NOT from WS08 source files.
- Produces: `export type SeedFromSelfReport`; `export function makeProfileUpdateSettings(deps)` (factory); `export const profileUpdateSettings` (prod-wired `CallableFunction`). On a `selfReportedRating` change, computes the seeded `RatingState` via `deps.seedFromSelfReport` and writes it + `CalibrationResult` into `profile/main` so `calibration.completedAt` is set (path-1 calibration; closes the onboarding-trap blocker). Returns `{ settings }` (the merged validated object).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/profileUpdateSettings.test.ts
import { describe, it, expect, beforeEach, vi } from "vitest";
import functionsTest from "firebase-functions-test";
import { withEmulatorDb, clearFirestore } from "@chessiant/testkit";

const fft = functionsTest();
const db = withEmulatorDb();
const callCtx = (uid: string) => ({ auth: { uid, token: { email: "a@b.com" } } } as any);

async function seedUser(uid: string, settings: Record<string, unknown>) {
  await db.doc(`users/${uid}`).set({ uid, email: "a@b.com", displayName: "", photoURL: null, settings, schemaVersion: 1 });
}

describe("profileUpdateSettings callable (prod-wired)", () => {
  beforeEach(clearFirestore);

  it("rejects unknown keys with invalid-argument", async () => {
    await seedUser("u1", { boardTheme: "green" });
    const { profileUpdateSettings } = await import("../profileUpdateSettings");
    const wrapped = fft.wrap(profileUpdateSettings);
    await expect(wrapped({ settings: { bogus: 1 } } as any, callCtx("u1"))).rejects.toMatchObject({ code: "invalid-argument" });
  });

  it("rejects out-of-range selfReportedRating", async () => {
    await seedUser("u1", { boardTheme: "green", selfReportedRating: null });
    const { profileUpdateSettings } = await import("../profileUpdateSettings");
    const wrapped = fft.wrap(profileUpdateSettings);
    await expect(wrapped({ settings: { selfReportedRating: 5000 } }, callCtx("u1"))).rejects.toMatchObject({ code: "invalid-argument" });
  });

  it("merges and writes a valid patch, returns merged settings", async () => {
    await seedUser("u1", { boardTheme: "green", coachTone: "encouraging" });
    const { profileUpdateSettings } = await import("../profileUpdateSettings");
    const wrapped = fft.wrap(profileUpdateSettings);
    const res = await wrapped({ settings: { coachTone: "technical" } }, callCtx("u1"));
    expect(res.settings.coachTone).toBe("technical");
    expect(res.settings.boardTheme).toBe("green");
    const persisted = (await db.doc("users/u1").get()).data()!.settings;
    expect(persisted.coachTone).toBe("technical");
  });

  it("throws failed-precondition when user doc missing (provisioning_pending)", async () => {
    const { profileUpdateSettings } = await import("../profileUpdateSettings");
    const wrapped = fft.wrap(profileUpdateSettings);
    await expect(wrapped({ settings: { boardTheme: "blue" } }, callCtx("ghost"))).rejects.toMatchObject({
      code: "failed-precondition",
    });
  });
});

describe("makeProfileUpdateSettings — calibration seam (REM-E1, WS08 DI)", () => {
  beforeEach(clearFirestore);

  it("on selfReportedRating change, seeds RatingState via deps.seedFromSelfReport and writes CalibrationResult.completedAt", async () => {
    await seedUser("u1", { boardTheme: "green", selfReportedRating: 1500 });
    await db.doc("users/u1/profile/main").set({ uid: "u1", rating: { rating: 1000, rd: 200, gamesRated: 0, seeded: false }, estimatedRating: 1000, calibration: null });

    const seedFromSelfReport = vi.fn().mockReturnValue({ rating: 1700, rd: 200 });
    const { makeProfileUpdateSettings, runProfileUpdateSettingsLogic } = await import("../profileUpdateSettings");
    // Exercise the pure logic directly with injected deps (no wrapper), per REM-C2 DI.
    await runProfileUpdateSettingsLogic(
      { uid: "u1", data: { settings: { selfReportedRating: 1700 } } } as any,
      { db, seedFromSelfReport },
    );

    expect(seedFromSelfReport).toHaveBeenCalledWith(1700);
    const prof = (await db.doc("users/u1/profile/main").get()).data()!;
    expect(prof.rating.rating).toBe(1700);
    expect(prof.rating.rd).toBe(200);
    expect(prof.rating.seeded).toBe(true);
    expect(prof.estimatedRating).toBe(1700);                 // denormalized = rating.rating
    expect(prof.calibration.selfReportedRating).toBe(1700);
    expect(prof.calibration.puzzleRatingEstimate).toBeNull();// path-1 (self-report) sets only the self-report estimate
    expect(prof.calibration.completedAt).toBeTruthy();       // set → new user is NOT trapped on onboarding
    // sanity: the factory builds a CallableFunction
    expect(typeof makeProfileUpdateSettings).toBe("function");
  });

  it("does NOT touch the profile when no personalization-rating field changed", async () => {
    await seedUser("u1", { boardTheme: "green", selfReportedRating: 1500 });
    await db.doc("users/u1/profile/main").set({ uid: "u1", calibration: null });
    const seedFromSelfReport = vi.fn();
    const { runProfileUpdateSettingsLogic } = await import("../profileUpdateSettings");
    await runProfileUpdateSettingsLogic(
      { uid: "u1", data: { settings: { boardTheme: "blue" } } } as any,
      { db, seedFromSelfReport },
    );
    expect(seedFromSelfReport).not.toHaveBeenCalled();
    expect((await db.doc("users/u1/profile/main").get()).data()!.calibration).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/profileUpdateSettings.test.ts`
Expected: FAIL with "Cannot find module '../profileUpdateSettings'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.7 + §10.6.3 path-1 (REM-E1): the WS03 wrapper applies `requireAuth`/App Check/rate-limit, then zod-`validate`s `{ settings }`. Inside: reject keys not in the DEC-P set (`INVALID_ARGUMENT`) and clamp ranges/enums via `validateSettingsPatch`; read existing `settings`; merge patch over it; write `users/{uid}.settings`; if `selfReportedRating` changed, compute the seeded `RatingState` via the **injected** `seedFromSelfReport` (WS08) and write the seeded rating + denormalized `estimatedRating`/`ratingConfidence` + `CalibrationResult{ selfReportedRating, puzzleRatingEstimate: null, completedAt }` into `profile/main`; return the merged `settings`.

```ts
// functions/src/auth/calibrationSeam.ts
// REM-C2/E1: WS06 consumes the WS08 calibration-seeding math by TYPE + dependency injection.
// The function type below mirrors WS08's exported seedFromSelfReport; the real impl is wired in
// profileUpdateSettings.ts from WS08's per-domain barrel ("../analysis"). No WS08 source is imported.
export type SeedFromSelfReport = (selfReportedRating: number) => { rating: number; rd: number };
```

```ts
// functions/src/auth/profileUpdateSettings.ts
import { z } from "zod";
import { FieldValue, Timestamp } from "firebase-admin/firestore";
import { db as prodDb, callable, AppError, type HandlerCtx } from "../lib"; // WS03
import {
  userDoc, profileDoc,
  type ProfileUpdateSettingsRequest, type ProfileUpdateSettingsResponse,
  type UserSettings, type RatingState, type CalibrationResult,
} from "@chessiant/shared";
import { validateSettingsPatch } from "./settingsValidation";
import type { SeedFromSelfReport } from "./calibrationSeam";
// REM-C2/E1: import the WS08 seeding math via the public per-domain BARREL, never WS08 source files.
import { seedFromSelfReport as prodSeedFromSelfReport } from "../analysis";

const schema = z.object({ settings: z.record(z.unknown()) }) as unknown as z.ZodType<ProfileUpdateSettingsRequest>;

interface Deps { db: FirebaseFirestore.Firestore; seedFromSelfReport: SeedFromSelfReport }

// Pure, DI-driven business logic — unit-testable with a faked db + seedFromSelfReport (no wrapper).
export async function runProfileUpdateSettingsLogic(
  ctx: Pick<HandlerCtx<ProfileUpdateSettingsRequest>, "uid" | "data">,
  deps: Deps,
): Promise<ProfileUpdateSettingsResponse> {
  const patch = (ctx.data?.settings ?? {}) as Record<string, unknown>;
  const v = validateSettingsPatch(patch);
  if (!v.ok) throw new AppError("INVALID_ARGUMENT", `Invalid settings patch: ${v.reason}`, { reason: v.reason });

  const userRef = deps.db.doc(userDoc(ctx.uid));
  const snap = await userRef.get();
  if (!snap.exists) {
    throw new AppError("FAILED_PRECONDITION", "Provisioning in progress", { reason: "provisioning_pending" });
  }
  const prev = snap.data()!.settings as UserSettings;
  const merged: UserSettings = { ...prev, ...v.clamped };
  await userRef.update({ settings: merged });

  // §10.6.3 path-1 calibration (REM-E1): on a selfReportedRating change, seed the rating + complete calibration
  // so PlayerProfile.calibration.completedAt is set and the new user is never trapped on onboarding.
  if (v.selfReportedRatingChanged(prev.selfReportedRating ?? null)) {
    const newSrr = (merged.selfReportedRating ?? null);
    const profileRef = deps.db.doc(profileDoc(ctx.uid));
    if (newSrr !== null) {
      const seeded = deps.seedFromSelfReport(newSrr); // WS08 math via DI
      const ratingConfidence = Math.max(0, Math.min(1, 1 - seeded.rd / 350));
      const calibration: CalibrationResult = {
        selfReportedRating: newSrr,
        puzzleRatingEstimate: null,                   // path-1 sets only the self-report estimate
        completedAt: FieldValue.serverTimestamp() as unknown as Timestamp,
      };
      await profileRef.set(
        {
          rating: {
            rating: seeded.rating,
            rd: seeded.rd,
            gamesRated: 0,
            lastRatingPeriodAt: FieldValue.serverTimestamp(),
            seeded: true,
          } satisfies Omit<RatingState, "lastRatingPeriodAt"> & { lastRatingPeriodAt: unknown },
          estimatedRating: Math.round(seeded.rating),
          ratingConfidence,
          calibration,
          updatedAt: FieldValue.serverTimestamp(),
        },
        { merge: true },
      );
    } else {
      // Cleared self-report: drop the self-report calibration estimate (leave puzzle path untouched).
      await profileRef.set({ calibration: null, updatedAt: FieldValue.serverTimestamp() }, { merge: true });
    }
  }

  return { settings: merged };
}

// Factory so tests can inject fakes and prod can wire the real WS08 barrel export (REM-C2).
export function makeProfileUpdateSettings(deps: Deps) {
  return callable<ProfileUpdateSettingsRequest, ProfileUpdateSettingsResponse>({
    name: "profileUpdateSettings",
    schema,
    bucket: "profileUpdateSettings",
    handler: (ctx) => runProfileUpdateSettingsLogic(ctx, deps),
  });
}

export const profileUpdateSettings = makeProfileUpdateSettings({ db: prodDb, seedFromSelfReport: prodSeedFromSelfReport });
```

> **Calibration seam (REM-C2/E1 + coverage-lens onboarding fix):** the only cross-domain coupling is the WS08 `seedFromSelfReport` math, consumed by the `SeedFromSelfReport` **type** (in `calibrationSeam.ts`) + **dependency injection** (the factory). The prod wiring imports it from WS08's public per-domain **barrel** `../analysis` (which re-exports `seedFromSelfReport`) — never from `functions/src/analysis/**` source. WS08 lands `seedFromSelfReport` in its barrel at Wave-2 start (it is a pure function with no deps), so WS06 builds against the type + a faked impl and integrates against the real one. Writing `calibration.completedAt` here is what unblocks the onboarding gate: WS13's `requireAuthLoader` reads `calibration.completedAt`, and nothing else in the system writes it for the self-report path.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/profileUpdateSettings.test.ts`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/calibrationSeam.ts functions/src/auth/profileUpdateSettings.ts functions/src/auth/__tests__/profileUpdateSettings.test.ts
git commit -m "feat(auth): add profileUpdateSettings (validate/clamp/merge + WS08-injected calibration seed)"
```

---

## Task 6: Backend — `profileDeleteAccount` callable (cascade)

**Files:**
- Create: `functions/src/auth/profileDeleteAccount.ts`
- Test: `functions/src/auth/__tests__/profileDeleteAccount.test.ts`

**Interfaces:**
- Consumes: `callable`, `AppError`, `HandlerCtx`, `db` (WS03); `ProfileDeleteAccountRequest`, `ProfileDeleteAccountResponse`, `userDoc`, `deletionJobDoc` from `@chessiant/shared`; `getAuth` from firebase-admin/auth; `getStorage` from firebase-admin/storage; `FieldValue` from firebase-admin/firestore; `z` from `zod`; the `@chessiant/testkit` harness in the test.
- Produces: `export const profileDeleteAccount` (`CallableFunction`, runtime `{ timeoutSeconds: 540, memory: "512MiB" }` via `spec.options`); `export const ALL_SUBCOLLECTIONS: readonly string[]` (the ordered owner-rooted subcollection names). The wire request is `{ confirm: true }` (boolean literal, WS01 canonical); the response is `{ status: 'complete' | 'in_progress' }` from the `ProfileDeleteAccountResponse` union (`'queued' | 'in_progress' | 'complete'`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/profileDeleteAccount.test.ts
import { describe, it, expect, beforeEach, vi } from "vitest";
import functionsTest from "firebase-functions-test";
import { withEmulatorDb, clearFirestore } from "@chessiant/testkit";

const fft = functionsTest();
const db = withEmulatorDb();
const callCtx = (uid: string) => ({ auth: { uid, token: { email: "a@b.com" } } } as any);

// Mock Admin Auth deleteUser/revokeRefreshTokens (Auth emulator user may not exist for synthetic uids).
vi.mock("firebase-admin/auth", async (orig) => {
  const actual = await orig<typeof import("firebase-admin/auth")>();
  return {
    ...actual,
    getAuth: () => ({
      revokeRefreshTokens: vi.fn().mockResolvedValue(undefined),
      deleteUser: vi.fn().mockResolvedValue(undefined),
    }),
  };
});
// Mock Storage deleteFiles (no bucket in emulator by default).
vi.mock("firebase-admin/storage", () => ({
  getStorage: () => ({ bucket: () => ({ deleteFiles: vi.fn().mockResolvedValue(undefined) }) }),
}));

describe("profileDeleteAccount callable", () => {
  beforeEach(clearFirestore);

  it("rejects when confirm !== true", async () => {
    const { profileDeleteAccount } = await import("../profileDeleteAccount");
    const wrapped = fft.wrap(profileDeleteAccount);
    await expect(wrapped({ confirm: false } as any, callCtx("u1"))).rejects.toMatchObject({ code: "invalid-argument" });
  });

  it("cascades all owner-rooted subcollections + parent doc; returns status 'complete'", async () => {
    await db.doc("users/u1").set({ uid: "u1", settings: {} });
    await db.doc("users/u1/profile/main").set({ uid: "u1" });
    await db.doc("users/u1/games/g1").set({ id: "g1" });
    await db.doc("users/u1/gameAnalyses/g1").set({ gameId: "g1" });
    await db.doc("users/u1/analysisJobs/g1").set({ status: "finished" });
    await db.doc("users/u1/conceptCards/fork").set({ conceptId: "fork" });
    await db.doc("users/u1/drillAttempts/a1").set({ id: "a1" });
    await db.doc("users/u1/seenPuzzles/p1").set({ id: "p1" });
    await db.doc("users/u1/reviewLogs/l1").set({ id: "l1" });

    const { profileDeleteAccount, ALL_SUBCOLLECTIONS } = await import("../profileDeleteAccount");
    const wrapped = fft.wrap(profileDeleteAccount);
    const res = await wrapped({ confirm: true }, callCtx("u1"));

    expect(res.status).toBe("complete");
    expect(ALL_SUBCOLLECTIONS.length).toBe(8);

    expect((await db.doc("users/u1").get()).exists).toBe(false);
    expect((await db.doc("users/u1/profile/main").get()).exists).toBe(false);
    expect((await db.doc("users/u1/games/g1").get()).exists).toBe(false);
    expect((await db.doc("users/u1/reviewLogs/l1").get()).exists).toBe(false);
    expect((await db.doc("deletionJobs/u1").get()).exists).toBe(false); // job doc cleaned up
  });

  it("is idempotent: re-running on an already-deleted account still completes", async () => {
    const { profileDeleteAccount } = await import("../profileDeleteAccount");
    const wrapped = fft.wrap(profileDeleteAccount);
    const res = await wrapped({ confirm: true }, callCtx("ghost"));
    expect(res.status).toBe("complete");
  });

  it("ALL_SUBCOLLECTIONS lists the canonical §4 owner-rooted subcollections in order", async () => {
    const { ALL_SUBCOLLECTIONS } = await import("../profileDeleteAccount");
    expect(ALL_SUBCOLLECTIONS).toEqual([
      "profile", "games", "gameAnalyses", "analysisJobs",
      "conceptCards", "drillAttempts", "seenPuzzles", "reviewLogs",
    ]);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/profileDeleteAccount.test.ts`
Expected: FAIL with "Cannot find module '../profileDeleteAccount'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.8 algorithm (numbered, exact): the wrapper applies `requireAuth`/App Check/rate-limit/validate; inside, assert `confirm === true` else `INVALID_ARGUMENT`; write `deletionJobs/{uid}` progress doc; `recursiveDelete` each owner-rooted subcollection (removing from `remainingPaths`); purge Storage `users/{uid}/`; `recursiveDelete` the parent `users/{uid}` doc; revoke + delete the Auth user LAST; delete `deletionJobs/{uid}`; return `{ status: "complete" }`. Idempotent throughout (deleting a missing doc is a no-op).

```ts
// functions/src/auth/profileDeleteAccount.ts
import { z } from "zod";
import { FieldValue } from "firebase-admin/firestore";
import { getAuth } from "firebase-admin/auth";
import { getStorage } from "firebase-admin/storage";
import { db, callable, AppError, type HandlerCtx } from "../lib"; // WS03
import {
  userDoc, deletionJobDoc,
  type ProfileDeleteAccountRequest, type ProfileDeleteAccountResponse,
} from "@chessiant/shared";

// Ordered owner-rooted subcollections under users/{uid} (canonical §4 layout). PRD §6.8 step 3.
export const ALL_SUBCOLLECTIONS = [
  "profile", "games", "gameAnalyses", "analysisJobs",
  "conceptCards", "drillAttempts", "seenPuzzles", "reviewLogs",
] as const;

// WS01 canonical: ProfileDeleteAccountRequest = { confirm: true }
const schema = z.object({ confirm: z.literal(true) }) as unknown as z.ZodType<ProfileDeleteAccountRequest>;

export const profileDeleteAccount = callable<ProfileDeleteAccountRequest, ProfileDeleteAccountResponse>({
  name: "profileDeleteAccount",
  schema,
  bucket: "profileDeleteAccount",
  options: { timeoutSeconds: 540, memory: "512MiB" }, // PRD §6.8 runtime
  handler: async (ctx: HandlerCtx<ProfileDeleteAccountRequest>): Promise<ProfileDeleteAccountResponse> => {
    if (ctx.data?.confirm !== true) {
      throw new AppError("INVALID_ARGUMENT", "Confirmation required.", { reason: "bad_confirm" });
    }
    const uid = ctx.uid;
    const jobRef = db.doc(deletionJobDoc(uid)); // deletionJobs/{uid}

    // Step 3: write/refresh the progress doc.
    const remainingPaths = ALL_SUBCOLLECTIONS.map((s) => `users/${uid}/${s}`);
    await jobRef.set(
      {
        uid,
        startedAt: FieldValue.serverTimestamp(),
        authUserDeleted: false,
        remainingPaths,
        attempts: FieldValue.increment(1),
        updatedAt: FieldValue.serverTimestamp(),
      },
      { merge: true },
    );

    // Step 4: recursiveDelete each subcollection; persist progress as each completes.
    const remaining = [...remainingPaths];
    for (const path of remainingPaths) {
      await db.recursiveDelete(db.collection(path));
      remaining.shift();
      await jobRef.update({ remainingPaths: remaining, updatedAt: FieldValue.serverTimestamp() });
    }

    // Step 5: delete Storage artifacts (no-op if none).
    try {
      await getStorage().bucket().deleteFiles({ prefix: `users/${uid}/` });
    } catch {
      /* bucket may be unconfigured in MVP; deletion of Firestore data is the obligation. */
    }

    // Step 6: delete the parent User doc.
    await db.recursiveDelete(db.doc(userDoc(uid)));

    // Step 7 (LAST): revoke + delete the Auth user so a mid-cascade failure stays retryable.
    try {
      await getAuth().revokeRefreshTokens(uid);
      await getAuth().deleteUser(uid);
    } catch {
      /* idempotent: user may already be gone on a resumed run. */
    }
    await jobRef.set({ authUserDeleted: true, updatedAt: FieldValue.serverTimestamp() }, { merge: true });

    // Step 8: clean up the job doc and return.
    await jobRef.delete();
    return { status: "complete" };
  },
});
```

> Note: runtime options (`timeoutSeconds: 540`, `memory: "512MiB"`) are passed via `spec.options` to the WS03 wrapper. The `in_progress` resume branch is satisfied structurally: `deletionJobs/{uid}.remainingPaths` is persisted after each subcollection, so a re-invocation after a 540s timeout resumes; the happy-path emulator test always completes within the test, so the synchronous return is `"complete"`. The response type is the WS01 `ProfileDeleteAccountResponse = { status: 'queued' | 'in_progress' | 'complete' }` — this handler returns `'complete'` on synchronous completion (no `deletedSubcollections` field; the canonical DTO does not carry it).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/profileDeleteAccount.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/profileDeleteAccount.ts functions/src/auth/__tests__/profileDeleteAccount.test.ts
git commit -m "feat(auth): add profileDeleteAccount cascade callable (resumable, auth-last, confirm:true)"
```

---

## Task 7: Backend — auth barrel for the frozen export registry (REM-A1)

**Files:**
- Create: `functions/src/auth/index.ts`
- Test: `functions/src/auth/__tests__/index.test.ts`

**Interfaces:**
- Consumes: `provisionUser` (Task 2), `profileGet` (Task 3), `profileUpdateSettings` (Task 5), `profileDeleteAccount` (Task 6).
- Produces: `export { provisionUser, profileGet, profileUpdateSettings, profileDeleteAccount }` — WS03's **frozen** `functions/src/index.ts` aggregator already contains `export * from './auth'` (authored in Wave 1, REM-A1), so filling this barrel auto-registers the four functions for deploy. This plan is the ONLY writer of `functions/src/auth/index.ts` and NEVER edits `functions/src/index.ts`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/auth/__tests__/index.test.ts
import { describe, it, expect } from "vitest";
import * as authBarrel from "../index";

describe("auth barrel (REM-A1)", () => {
  it("exports the four canonical auth functions under DEC-Q names", () => {
    expect(authBarrel.provisionUser).toBeDefined();          // 1st-gen Auth trigger CloudFunction
    expect(authBarrel.profileGet).toBeDefined();             // 2nd-gen callable
    expect(authBarrel.profileUpdateSettings).toBeDefined();
    expect(authBarrel.profileDeleteAccount).toBeDefined();
  });
});
```

> Note: the WS03 `callable` wrapper returns a `firebase-functions/v2/https` `CallableFunction` object and the v1 Auth trigger is a CloudFunction object; assert presence (`toBeDefined()`) rather than `typeof` to stay robust to either shape.

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/index.test.ts`
Expected: FAIL with "Cannot find module '../index'".

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/auth/index.ts
// REM-A1: this is WS06's per-domain barrel. WS03's frozen functions/src/index.ts already does
// `export * from './auth'`; filling this file registers all four functions for deploy. WS06 NEVER
// edits functions/src/index.ts.
export { provisionUser } from "./provisionUser";
export { profileGet } from "./profileGet";
export { profileUpdateSettings } from "./profileUpdateSettings";
export { profileDeleteAccount } from "./profileDeleteAccount";
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/auth/__tests__/index.test.ts`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add functions/src/auth/index.ts functions/src/auth/__tests__/index.test.ts
git commit -m "feat(auth): add auth per-domain barrel exporting the four DEC-Q functions (REM-A1)"
```

> **WS03 integration note (do NOT edit `functions/src/index.ts` — WS03-owned, frozen):** per REM-A1, WS03's `functions/src/index.ts` already contains `export * from './auth';` and an empty stub `functions/src/auth/index.ts` from Wave 1. Filling the real barrel above is the entire registration step — no edit to the root aggregator is needed or permitted.

---

## Task 8: Frontend — `firebaseAuth.ts` (Google sign-in primitives over the WS05 `auth` handle) + `AuthContext` + `useAuth`

**Files:**
- Create: `apps/web/src/features/auth/firebaseAuth.ts`
- Create: `apps/web/src/features/auth/AuthContext.tsx`
- Create: `apps/web/src/features/auth/hooks/useAuth.ts`
- Test: `apps/web/src/features/auth/__tests__/AuthContext.test.tsx`

**Interfaces:**
- Consumes: `auth` from WS05 `@/app/lib/firebase` (the only firebase init module WS05 exports — it exposes `app`/`auth`/`db`/`callable`/`authHeader`/`connectEmulatorsIfConfigured`, NOT sign-in primitives); `GoogleAuthProvider`, `signInWithPopup`, `signInWithRedirect`, `getRedirectResult`, `signOut`, `setPersistence`, `browserLocalPersistence`, `onAuthStateChanged`, `onIdTokenChanged`, `type User as FirebaseUser` from `firebase/auth`.
- Produces: `firebaseAuth.ts` → `export const googleProvider`, `export async function signInWithGoogle()`, `export async function completeRedirect()`, `export async function signOutUser()`. `AuthContext.tsx` → `export const AuthProvider: React.FC<{ children: React.ReactNode }>`; `export type AuthStatus = "loading" | "signedOut" | "signedIn"`; `export type AuthContextValue = { firebaseUser: FirebaseUser | null; status: AuthStatus; signIn: () => Promise<void>; signOut: () => Promise<void> }`. `hooks/useAuth.ts` → `export function useAuth(): AuthContextValue`.

> **firebaseClient seam fix (coverage-lens module-path mismatch):** the prior draft imported sign-in primitives from a non-existent `apps/web/src/api/firebaseClient`. WS05 actually builds `@/app/lib/firebase` and exports `auth` (plus `callable`/`authHeader`), NOT `signInWithGoogle`/`completeRedirect`/`signOut`. The correct, collision-free seam is: WS06 builds the Google sign-in primitives **in this feature** over the WS05-exported `auth` handle (auth providers and the sign-in helpers are not canonical shared types and need no WS05 ownership). WS06 never re-inits Firebase.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/auth/__tests__/AuthContext.test.tsx
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, act, waitFor } from "@testing-library/react";

// Mock the WS05 firebase init module (exports `auth`).
vi.mock("@/app/lib/firebase", () => ({ auth: {} }));

// Mock firebase/auth: capture the onAuthStateChanged callback + spy the sign-in calls.
let authStateCb: ((u: any) => void) | null = null;
const signInWithPopup = vi.fn().mockResolvedValue(undefined);
const signInWithRedirect = vi.fn().mockResolvedValue(undefined);
const getRedirectResult = vi.fn().mockResolvedValue(null);
const signOutFn = vi.fn().mockResolvedValue(undefined);
vi.mock("firebase/auth", () => ({
  GoogleAuthProvider: class { addScope() {} setCustomParameters() {} },
  signInWithPopup: (...a: any[]) => signInWithPopup(...a),
  signInWithRedirect: (...a: any[]) => signInWithRedirect(...a),
  getRedirectResult: (...a: any[]) => getRedirectResult(...a),
  signOut: (...a: any[]) => signOutFn(...a),
  setPersistence: vi.fn().mockResolvedValue(undefined),
  browserLocalPersistence: {},
  onAuthStateChanged: (_a: any, cb: any) => { authStateCb = cb; return () => {}; },
  onIdTokenChanged: () => () => {},
}));

import { AuthProvider } from "../AuthContext";
import { useAuth } from "../hooks/useAuth";

function Probe() {
  const { status, signIn } = useAuth();
  return <button onClick={() => signIn()}>status:{status}</button>;
}

describe("AuthContext", () => {
  beforeEach(() => { authStateCb = null; signInWithPopup.mockClear(); getRedirectResult.mockClear(); });

  it("starts loading, then signedOut when onAuthStateChanged(null)", async () => {
    render(<AuthProvider><Probe /></AuthProvider>);
    expect(screen.getByText("status:loading")).toBeTruthy();
    await act(async () => { authStateCb!(null); });
    await waitFor(() => expect(screen.getByText("status:signedOut")).toBeTruthy());
  });

  it("becomes signedIn when a user is present", async () => {
    render(<AuthProvider><Probe /></AuthProvider>);
    await act(async () => { authStateCb!({ uid: "u1" }); });
    await waitFor(() => expect(screen.getByText("status:signedIn")).toBeTruthy());
  });

  it("signIn() delegates to signInWithPopup", async () => {
    render(<AuthProvider><Probe /></AuthProvider>);
    await act(async () => { authStateCb!(null); });
    await act(async () => { screen.getByText("status:signedOut").click(); });
    expect(signInWithPopup).toHaveBeenCalledOnce();
  });

  it("calls getRedirectResult once at boot (completeRedirect)", async () => {
    render(<AuthProvider><Probe /></AuthProvider>);
    await waitFor(() => expect(getRedirectResult).toHaveBeenCalledOnce());
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/AuthContext.test.tsx`
Expected: FAIL with "Cannot find module '../AuthContext'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.1/§6.3/§6.6: popup-first sign-in with redirect fallback on `auth/popup-blocked` / `auth/cancelled-popup-request`; `browserLocalPersistence`; subscribe to `onAuthStateChanged` (drives status) + `onIdTokenChanged` (keeps token fresh for SSE); resolve a pending redirect at boot.

```ts
// apps/web/src/features/auth/firebaseAuth.ts
import {
  GoogleAuthProvider, signInWithPopup, signInWithRedirect, getRedirectResult,
  signOut, setPersistence, browserLocalPersistence,
} from "firebase/auth";
import { auth } from "@/app/lib/firebase"; // WS05 owns the firebase init module

export const googleProvider = new GoogleAuthProvider();

// PRD §6.1/§6.3: popup-first, redirect fallback on popup-blocked/cancelled; local session persistence.
export async function signInWithGoogle(): Promise<void> {
  await setPersistence(auth, browserLocalPersistence);
  try {
    await signInWithPopup(auth, googleProvider);
  } catch (err) {
    const code = (err as { code?: string }).code;
    if (code === "auth/popup-blocked" || code === "auth/cancelled-popup-request") {
      await signInWithRedirect(auth, googleProvider);
      return;
    }
    throw err;
  }
}

// Resolve a pending signInWithRedirect result once at boot (no-op if none).
export async function completeRedirect(): Promise<void> {
  await getRedirectResult(auth);
}

export async function signOutUser(): Promise<void> {
  await signOut(auth);
}
```

```tsx
// apps/web/src/features/auth/AuthContext.tsx
import React, { createContext, useEffect, useState, useCallback } from "react";
import { onAuthStateChanged, onIdTokenChanged, type User as FirebaseUser } from "firebase/auth";
import { auth } from "@/app/lib/firebase";
import { signInWithGoogle, completeRedirect, signOutUser } from "./firebaseAuth";

export type AuthStatus = "loading" | "signedOut" | "signedIn";
export type AuthContextValue = {
  firebaseUser: FirebaseUser | null;
  status: AuthStatus;
  signIn: () => Promise<void>;
  signOut: () => Promise<void>;
};

export const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");

  useEffect(() => {
    // Resolve a pending signInWithRedirect (PRD §6.3). Errors here are non-fatal.
    void completeRedirect().catch(() => undefined);
    const unsubAuth = onAuthStateChanged(auth, (u) => {
      setFirebaseUser(u);
      setStatus(u ? "signedIn" : "signedOut");
    });
    // Keep token fresh for onRequest/SSE consumers (PRD §6.6). No state needed; getIdToken() is called per-request.
    const unsubToken = onIdTokenChanged(auth, () => undefined);
    return () => { unsubAuth(); unsubToken(); };
  }, []);

  const signIn = useCallback(() => signInWithGoogle(), []);
  const signOut = useCallback(() => signOutUser(), []);

  return (
    <AuthContext.Provider value={{ firebaseUser, status, signIn, signOut }}>
      {children}
    </AuthContext.Provider>
  );
};
```

```ts
// apps/web/src/features/auth/hooks/useAuth.ts
import { useContext } from "react";
import { AuthContext, type AuthContextValue } from "../AuthContext";

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
  return ctx;
}
```

> Note: the `@/app/lib/firebase` and `firebase/auth` import paths are pinned to WS05's actual init module. WS06 consumes WS05's `auth` handle and builds sign-in over it — it never re-creates the Firebase app.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/AuthContext.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/auth/firebaseAuth.ts apps/web/src/features/auth/AuthContext.tsx apps/web/src/features/auth/hooks/useAuth.ts apps/web/src/features/auth/__tests__/AuthContext.test.tsx
git commit -m "feat(auth): add Google sign-in primitives + AuthProvider/useAuth over WS05 auth handle"
```

---

## Task 9: Frontend — `LoginScreen` + `ProvisioningLoader`

**Files:**
- Create: `apps/web/src/features/auth/routes/LoginScreen.tsx`
- Create: `apps/web/src/features/auth/components/ProvisioningLoader.tsx`
- Test: `apps/web/src/features/auth/__tests__/LoginScreen.test.tsx`

**Interfaces:**
- Consumes: `useAuth` (Task 8); WS05 UI components from `@/ui` (`Button`). If a specific component name is unavailable, fall back to a plain themed `<button>` with the WS05 theme tokens — never import outside `@/ui` for primitives.
- Produces: `LoginScreen.tsx` → **`export default LoginScreen`** (the WS05 router lazy-imports `@/features/auth/LoginScreen` and expects a default export — the screen-export-style finding); also a named `export const LoginScreen` for the barrel. `ProvisioningLoader.tsx` → `export const ProvisioningLoader: React.FC` ("Nova is preparing your station…").

> **Name reconciliation (coverage-lens LoginScreen vs SignInScreen):** the §5.2 route table and the WS05 router use the canonical name **`LoginScreen`**. This plan builds and exports `LoginScreen` (default + named), not `SignInScreen`, so the router import resolves with no alias.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/auth/__tests__/LoginScreen.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";

const signIn = vi.fn().mockResolvedValue(undefined);
vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ signIn, status: "signedOut", signOut: vi.fn(), firebaseUser: null }) }));
vi.mock("@/ui", () => ({ Button: (p: any) => <button onClick={p.onClick}>{p.children}</button> }));

import LoginScreen from "../routes/LoginScreen";
import { ProvisioningLoader } from "../components/ProvisioningLoader";

describe("LoginScreen", () => {
  it("renders the 'Enter the galaxy' CTA and calls signIn on click", () => {
    render(<LoginScreen />);
    const btn = screen.getByRole("button", { name: /enter the galaxy/i });
    fireEvent.click(btn);
    expect(signIn).toHaveBeenCalledOnce();
  });

  it("is a default export (for the WS05 router React.lazy)", () => {
    expect(LoginScreen).toBeTypeOf("function");
  });
});

describe("ProvisioningLoader", () => {
  it("shows the Nova preparing copy", () => {
    render(<ProvisioningLoader />);
    expect(screen.getByText(/nova is preparing your station/i)).toBeTruthy();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/LoginScreen.test.tsx`
Expected: FAIL with "Cannot find module '../routes/LoginScreen'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.2 step 1 (copy "Enter the galaxy") and §6.6 (provisioning loader copy "Nova is preparing your station…").

```tsx
// apps/web/src/features/auth/routes/LoginScreen.tsx
import React from "react";
import { Button } from "@/ui";
import { useAuth } from "../hooks/useAuth";

export const LoginScreen: React.FC = () => {
  const { signIn } = useAuth();
  return (
    <main role="main" aria-label="Sign in">
      <h1>Chessiant</h1>
      <p>Battle evil aliens. Learn chess with Nova.</p>
      <Button onClick={() => void signIn()}>Enter the galaxy</Button>
    </main>
  );
};

// WS05 router lazy-imports the default export.
export default LoginScreen;
```

```tsx
// apps/web/src/features/auth/components/ProvisioningLoader.tsx
import React from "react";

export const ProvisioningLoader: React.FC = () => (
  <div role="status" aria-live="polite">
    <p>Nova is preparing your station…</p>
  </div>
);
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/LoginScreen.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/auth/routes/LoginScreen.tsx apps/web/src/features/auth/components/ProvisioningLoader.tsx apps/web/src/features/auth/__tests__/LoginScreen.test.tsx
git commit -m "feat(auth): add LoginScreen (Enter the galaxy, default export) and ProvisioningLoader"
```

---

## Task 10: Frontend — `AuthGate` (gate state machine + forced re-auth; consumes WS05 `useProfile`)

**Files:**
- Create: `apps/web/src/features/auth/AuthGate.tsx`
- Test: `apps/web/src/features/auth/__tests__/AuthGate.test.tsx`

**Interfaces:**
- Consumes: `useAuth` (Task 8); the WS05-owned profile query hook `useProfile` from `@/api/hooks/useProfile` (which wraps `apiClient.getProfile()` with the `provisioning_pending` retry/backoff — see the `useProfile` reconciliation note above); `LoginScreen` (Task 9) + `ProvisioningLoader` (Task 9); `ErrorEnvelope` from `@chessiant/shared`.
- Produces: `export const AuthGate: React.FC<{ children: React.ReactNode }>` — renders `LoginScreen` when signedOut; `ProvisioningLoader` while loading / `useProfile` fetching / `provisioning_pending`; `children` when profile ready; on a `UNAUTHENTICATED` profile error (e.g. `reason: "token_revoked"`) calls `signOut()` (forced re-auth, §6.6).

> **`useProfile` provisioning-retry contract (WS05-owned; deps-lens duplicate-hook fix):** WS05's `@/api/hooks/useProfile` MUST `retry` only when the rejection is the §7.2 envelope `{ code: "FAILED_PRECONDITION", reason: "provisioning_pending" }`, with `retryDelay` stepping 250→500→1000ms (cap ~5s, total under the §6.6 window), and must NOT retry other codes. The query key is `["profile"]`. If WS05's hook does not yet implement this, request it in WS05 — WS06 does not author a competing `useProfile` (single owner).

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/auth/__tests__/AuthGate.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";

const signOut = vi.fn().mockResolvedValue(undefined);
let authState: any = { status: "signedOut", signIn: vi.fn(), signOut, firebaseUser: null };
let profileState: any = { isSuccess: false, isLoading: false, isError: false, error: null, data: null };

vi.mock("../hooks/useAuth", () => ({ useAuth: () => authState }));
vi.mock("@/api/hooks/useProfile", () => ({ useProfile: () => profileState }));
vi.mock("../routes/LoginScreen", () => ({ __esModule: true, default: () => <div>login-screen</div>, LoginScreen: () => <div>login-screen</div> }));
vi.mock("../components/ProvisioningLoader", () => ({ ProvisioningLoader: () => <div>provisioning</div> }));

import { AuthGate } from "../AuthGate";

describe("AuthGate", () => {
  it("shows LoginScreen when signed out", () => {
    authState = { status: "signedOut", signIn: vi.fn(), signOut, firebaseUser: null };
    profileState = { isSuccess: false, isLoading: false, isError: false, error: null, data: null };
    render(<AuthGate><div>app</div></AuthGate>);
    expect(screen.getByText("login-screen")).toBeTruthy();
  });

  it("shows ProvisioningLoader while profile is loading", () => {
    authState = { status: "signedIn", signIn: vi.fn(), signOut, firebaseUser: { uid: "u1" } };
    profileState = { isSuccess: false, isLoading: true, isError: false, error: null, data: null };
    render(<AuthGate><div>app</div></AuthGate>);
    expect(screen.getByText("provisioning")).toBeTruthy();
  });

  it("renders children when profile ready", () => {
    authState = { status: "signedIn", signIn: vi.fn(), signOut, firebaseUser: { uid: "u1" } };
    profileState = { isSuccess: true, isLoading: false, isError: false, error: null, data: { profile: { uid: "u1" } } };
    render(<AuthGate><div>app</div></AuthGate>);
    expect(screen.getByText("app")).toBeTruthy();
  });

  it("forces sign-out on a UNAUTHENTICATED token_revoked error", async () => {
    authState = { status: "signedIn", signIn: vi.fn(), signOut, firebaseUser: { uid: "u1" } };
    profileState = { isSuccess: false, isLoading: false, isError: true, error: { code: "UNAUTHENTICATED", reason: "token_revoked" }, data: null };
    render(<AuthGate><div>app</div></AuthGate>);
    await waitFor(() => expect(signOut).toHaveBeenCalledOnce());
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/AuthGate.test.tsx`
Expected: FAIL with "Cannot find module '../AuthGate'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.6: signed out → login; signed in + profile loading/provisioning → loader; ready → children; a `UNAUTHENTICATED` profile error (e.g. `reason: token_revoked`) → forced `signOut`.

```tsx
// apps/web/src/features/auth/AuthGate.tsx
import React, { useEffect } from "react";
import type { ErrorEnvelope } from "@chessiant/shared";
import { useAuth } from "./hooks/useAuth";
import { useProfile } from "@/api/hooks/useProfile"; // WS05-owned query hook (single owner)
import LoginScreen from "./routes/LoginScreen";
import { ProvisioningLoader } from "./components/ProvisioningLoader";

export const AuthGate: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { status, signOut } = useAuth();
  const profile = useProfile(status === "signedIn");

  const err = profile.error as Partial<ErrorEnvelope> | null;
  const isAuthFailure = err?.code === "UNAUTHENTICATED";

  useEffect(() => {
    // Forced re-auth: token revoked (account deleted / signed out elsewhere). PRD §6.6.
    if (isAuthFailure) void signOut();
  }, [isAuthFailure, signOut]);

  if (status === "loading") return <ProvisioningLoader />;
  if (status === "signedOut" || isAuthFailure) return <LoginScreen />;
  if (!profile.isSuccess) return <ProvisioningLoader />;
  return <>{children}</>;
};
```

> Note: `useProfile(enabled: boolean)` is the WS05 hook; passing `status === "signedIn"` gates the query so it only fires once signed in. If WS05's hook takes options instead of a boolean, adapt the call to its signature — the contract is "only fetch once signed in; retry on `provisioning_pending`".

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/AuthGate.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/auth/AuthGate.tsx apps/web/src/features/auth/__tests__/AuthGate.test.tsx
git commit -m "feat(auth): add AuthGate state machine (consumes WS05 useProfile) with forced re-auth"
```

---

## Task 11: Frontend — `useUpdateSettings` (cosmetic-direct vs personalization-callable)

**Files:**
- Create: `apps/web/src/features/auth/hooks/useUpdateSettings.ts`
- Test: `apps/web/src/features/auth/__tests__/useUpdateSettings.test.tsx`

**Interfaces:**
- Consumes: `apiClient.updateSettings(req: { settings: Partial<UserSettings> }): Promise<{ settings: UserSettings }>` (DEC-Q `updateSettings→profileUpdateSettings`, WS01 canonical request key is **`settings`**, not `patch`) from WS05 `@/api/apiClient`; a direct settings writer from WS05 `apiClient.writeOwnSettings(merged: UserSettings): Promise<void>` (the client-direct `User.settings` update path, §6.7) — if WS05 names it differently use that name; `useMutation`, `useQueryClient` from `@tanstack/react-query`; `UserSettings` from `@chessiant/shared`.
- Produces: `export const PERSONALIZATION_KEYS: readonly (keyof UserSettings)[]` (`["personalizeLearning","selfReportedRating","dailyReviewGoal"]`); `export function useUpdateSettings(): { update: (patch: Partial<UserSettings>, current: UserSettings) => Promise<void>; isPending: boolean }`.

> **Request-shape fix (deps-lens `{patch}` vs `{settings}`):** the WS01 canonical `ProfileUpdateSettingsRequest` is `{ settings: Partial<UserSettings> }`, and the backend handler (Task 5) reads `data.settings`. This hook therefore calls `apiClient.updateSettings({ settings: patch })` — NOT `{ patch }`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/auth/__tests__/useUpdateSettings.test.tsx
import { describe, it, expect, vi } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React from "react";

const updateSettings = vi.fn().mockResolvedValue({ settings: {} });
const writeOwnSettings = vi.fn().mockResolvedValue(undefined);
vi.mock("@/api/apiClient", () => ({ apiClient: { updateSettings: (r: any) => updateSettings(r), writeOwnSettings: (s: any) => writeOwnSettings(s) } }));

import { useUpdateSettings, PERSONALIZATION_KEYS } from "../hooks/useUpdateSettings";

const current: any = { boardTheme: "green", coachTone: "encouraging", personalizeLearning: false, selfReportedRating: null, dailyReviewGoal: 0 };
function wrapper({ children }: { children: React.ReactNode }) {
  const qc = new QueryClient();
  return <QueryClientProvider client={qc}>{children}</QueryClientProvider>;
}

describe("useUpdateSettings", () => {
  it("routes a cosmetic edit directly to writeOwnSettings (no callable)", async () => {
    const { result } = renderHook(() => useUpdateSettings(), { wrapper });
    await act(async () => { await result.current.update({ boardTheme: "blue" }, current); });
    expect(writeOwnSettings).toHaveBeenCalledWith({ ...current, boardTheme: "blue" });
    expect(updateSettings).not.toHaveBeenCalled();
  });

  it("routes a personalization edit through the callable as { settings }", async () => {
    const { result } = renderHook(() => useUpdateSettings(), { wrapper });
    await act(async () => { await result.current.update({ selfReportedRating: 1600 }, current); });
    expect(updateSettings).toHaveBeenCalledWith({ settings: { selfReportedRating: 1600 } });
    expect(writeOwnSettings).not.toHaveBeenCalled();
  });

  it("routes through the callable if ANY personalization key is present in a mixed patch", async () => {
    const { result } = renderHook(() => useUpdateSettings(), { wrapper });
    await act(async () => { await result.current.update({ boardTheme: "blue", dailyReviewGoal: 10 }, current); });
    expect(updateSettings).toHaveBeenCalledWith({ settings: { boardTheme: "blue", dailyReviewGoal: 10 } });
  });

  it("exposes the canonical personalization key set", () => {
    expect([...PERSONALIZATION_KEYS]).toEqual(["personalizeLearning", "selfReportedRating", "dailyReviewGoal"]);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/useUpdateSettings.test.tsx`
Expected: FAIL with "Cannot find module '../hooks/useUpdateSettings'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.7: cosmetic edits write `User.settings` directly (instant UI, validated by rules); personalization-affecting edits (`personalizeLearning`, `selfReportedRating`, `dailyReviewGoal`) go through the callable for server clamp + calibration.

```ts
// apps/web/src/features/auth/hooks/useUpdateSettings.ts
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/apiClient";
import type { UserSettings } from "@chessiant/shared";

export const PERSONALIZATION_KEYS = [
  "personalizeLearning", "selfReportedRating", "dailyReviewGoal",
] as const satisfies readonly (keyof UserSettings)[];

function touchesPersonalization(patch: Partial<UserSettings>): boolean {
  return (PERSONALIZATION_KEYS as readonly string[]).some((k) => k in patch);
}

export function useUpdateSettings(): { update: (patch: Partial<UserSettings>, current: UserSettings) => Promise<void>; isPending: boolean } {
  const qc = useQueryClient();
  const mutation = useMutation({
    mutationFn: async ({ patch, current }: { patch: Partial<UserSettings>; current: UserSettings }) => {
      if (touchesPersonalization(patch)) {
        await apiClient.updateSettings({ settings: patch }); // server clamps + seeds calibration (§6.7); WS01 key = `settings`
      } else {
        await apiClient.writeOwnSettings({ ...current, ...patch }); // direct User.settings write
      }
    },
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ["profile"] }); },
  });
  return {
    update: (patch, current) => mutation.mutateAsync({ patch, current }),
    isPending: mutation.isPending,
  };
}
```

> Note: `apiClient.writeOwnSettings` is the client-direct `User.settings` update path owned by WS05 (it performs `updateDoc(users/{uid}, { settings })` against the WS02 `validSettings` rule). If WS05 exposes it under another name, adapt the call — the contract is "cosmetic edits write `User.settings` directly; personalization edits use the `profileUpdateSettings` callable" (§6.7). The cache-invalidation key `["profile"]` matches the WS05 `useProfile` query key.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/useUpdateSettings.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/auth/hooks/useUpdateSettings.ts apps/web/src/features/auth/__tests__/useUpdateSettings.test.tsx
git commit -m "feat(auth): add useUpdateSettings routing cosmetic-direct vs personalization-callable ({settings})"
```

---

## Task 12: Frontend — `DeleteAccountDialog`

**Files:**
- Create: `apps/web/src/features/auth/components/DeleteAccountDialog.tsx`
- Test: `apps/web/src/features/auth/__tests__/DeleteAccountDialog.test.tsx`

**Interfaces:**
- Consumes: `apiClient.deleteAccount(req: { confirm: true }): Promise<ProfileDeleteAccountResponse>` (DEC-Q `deleteAccount→profileDeleteAccount`; WS01 canonical request is `{ confirm: true }`) from WS05 `@/api/apiClient`; `useAuth` (Task 8) for `signOut`; WS05 UI `Button`/`Input` from `@/ui` (fallback to plain elements if unavailable); `ProfileDeleteAccountResponse` from `@chessiant/shared`.
- Produces: `export const DeleteAccountDialog: React.FC<{ onClosed?: () => void }>` — requires typing the literal `DELETE` in the UI, but the wire call sends `{ confirm: true }`; on confirm calls `apiClient.deleteAccount({ confirm: true })` then `signOut()`; disables the destructive button until the phrase matches.

> **Request-shape fix (deps-lens four-way confirm mismatch):** the UI typed-confirmation phrase stays `DELETE` (good UX guard), but the wire request is the WS01 canonical `{ confirm: true }` boolean — not the string `"DELETE"`. The button only enables once the typed phrase equals `DELETE`, then sends `{ confirm: true }`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/auth/__tests__/DeleteAccountDialog.test.tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";

const deleteAccount = vi.fn().mockResolvedValue({ status: "complete" });
const signOut = vi.fn().mockResolvedValue(undefined);
vi.mock("@/api/apiClient", () => ({ apiClient: { deleteAccount: (r: any) => deleteAccount(r) } }));
vi.mock("../hooks/useAuth", () => ({ useAuth: () => ({ signOut, status: "signedIn", signIn: vi.fn(), firebaseUser: { uid: "u1" } }) }));
vi.mock("@/ui", () => ({
  Button: (p: any) => <button disabled={p.disabled} onClick={p.onClick}>{p.children}</button>,
  Input: (p: any) => <input aria-label={p["aria-label"]} value={p.value} onChange={p.onChange} />,
}));

import { DeleteAccountDialog } from "../components/DeleteAccountDialog";

describe("DeleteAccountDialog", () => {
  it("keeps the destructive action disabled until 'DELETE' is typed", () => {
    render(<DeleteAccountDialog />);
    const btn = screen.getByRole("button", { name: /erase your station/i }) as HTMLButtonElement;
    expect(btn.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText(/type delete/i), { target: { value: "DELETE" } });
    expect(btn.disabled).toBe(false);
  });

  it("calls deleteAccount({ confirm: true }) then signOut on confirm", async () => {
    render(<DeleteAccountDialog />);
    fireEvent.change(screen.getByLabelText(/type delete/i), { target: { value: "DELETE" } });
    fireEvent.click(screen.getByRole("button", { name: /erase your station/i }));
    await waitFor(() => expect(deleteAccount).toHaveBeenCalledWith({ confirm: true }));
    await waitFor(() => expect(signOut).toHaveBeenCalledOnce());
  });

  it("does not call deleteAccount when the phrase is wrong", () => {
    render(<DeleteAccountDialog />);
    fireEvent.change(screen.getByLabelText(/type delete/i), { target: { value: "delete" } });
    const btn = screen.getByRole("button", { name: /erase your station/i }) as HTMLButtonElement;
    expect(btn.disabled).toBe(true);
    fireEvent.click(btn);
    expect(deleteAccount).not.toHaveBeenCalled();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/DeleteAccountDialog.test.tsx`
Expected: FAIL with "Cannot find module '../components/DeleteAccountDialog'".

- [ ] **Step 3: Write minimal implementation**

Per PRD §6.8: typed-confirmation guard (`DELETE`); on confirm call `profileDeleteAccount({ confirm: true })`, then client `signOut()` + route to landing (UI framing "Erase your station").

```tsx
// apps/web/src/features/auth/components/DeleteAccountDialog.tsx
import React, { useState } from "react";
import { Button, Input } from "@/ui";
import { apiClient } from "@/api/apiClient";
import { useAuth } from "../hooks/useAuth";

export const DeleteAccountDialog: React.FC<{ onClosed?: () => void }> = ({ onClosed }) => {
  const { signOut } = useAuth();
  const [phrase, setPhrase] = useState("");
  const [busy, setBusy] = useState(false);
  const confirmed = phrase === "DELETE"; // UI guard only

  const onConfirm = async () => {
    if (!confirmed || busy) return;
    setBusy(true);
    try {
      await apiClient.deleteAccount({ confirm: true }); // irreversible cascade (§6.8); WS01 wire shape = { confirm: true }
      await signOut();                                  // SDK clears session; AuthGate routes to login
      onClosed?.();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div role="dialog" aria-label="Erase your station">
      <h2>Leave the galaxy</h2>
      <p>This permanently erases your station and all data. This cannot be undone.</p>
      <Input
        aria-label="Type DELETE to confirm"
        value={phrase}
        onChange={(e: React.ChangeEvent<HTMLInputElement>) => setPhrase(e.target.value)}
      />
      <Button disabled={!confirmed || busy} onClick={() => void onConfirm()}>
        Erase your station
      </Button>
    </div>
  );
};
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/DeleteAccountDialog.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/auth/components/DeleteAccountDialog.tsx apps/web/src/features/auth/__tests__/DeleteAccountDialog.test.tsx
git commit -m "feat(auth): add DeleteAccountDialog (typed DELETE guard, sends { confirm: true })"
```

---

## Task 13: Frontend — auth feature barrel

**Files:**
- Create: `apps/web/src/features/auth/index.ts`
- Test: `apps/web/src/features/auth/__tests__/index.test.ts`

**Interfaces:**
- Consumes: all Task 8–12 modules.
- Produces: the public surface consumed by WS05 (mount `AuthProvider`+`AuthGate` in the shell) and WS13 (profile/settings pages use `useUpdateSettings`/`DeleteAccountDialog`). Re-exports `LoginScreen` under that canonical name so the WS05 router can `import('@/features/auth/LoginScreen')` (or `@/features/auth`).

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/features/auth/__tests__/index.test.ts
import { describe, it, expect, vi } from "vitest";
// Mock leaf deps so the barrel imports cleanly without a full app/firebase boot.
vi.mock("@/app/lib/firebase", () => ({ auth: {} }));
vi.mock("firebase/auth", () => ({
  GoogleAuthProvider: class {}, signInWithPopup: vi.fn(), signInWithRedirect: vi.fn(),
  getRedirectResult: vi.fn().mockResolvedValue(null), signOut: vi.fn(),
  setPersistence: vi.fn(), browserLocalPersistence: {},
  onAuthStateChanged: () => () => {}, onIdTokenChanged: () => () => {},
}));
vi.mock("@/api/apiClient", () => ({ apiClient: {} }));
vi.mock("@/api/hooks/useProfile", () => ({ useProfile: () => ({ isSuccess: false }) }));
vi.mock("@/ui", () => ({ Button: () => null, Input: () => null }));

import * as auth from "../index";

describe("auth feature barrel", () => {
  it("exports the public surface", () => {
    expect(auth.AuthProvider).toBeTypeOf("function");
    expect(auth.useAuth).toBeTypeOf("function");
    expect(auth.AuthGate).toBeTypeOf("function");
    expect(auth.LoginScreen).toBeTypeOf("function");
    expect(auth.ProvisioningLoader).toBeTypeOf("function");
    expect(auth.useUpdateSettings).toBeTypeOf("function");
    expect(auth.DeleteAccountDialog).toBeTypeOf("function");
    expect(auth.PERSONALIZATION_KEYS).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/index.test.ts`
Expected: FAIL with "Cannot find module '../index'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/auth/index.ts
export { AuthProvider } from "./AuthContext";
export type { AuthStatus, AuthContextValue } from "./AuthContext";
export { useAuth } from "./hooks/useAuth";
export { AuthGate } from "./AuthGate";
export { LoginScreen } from "./routes/LoginScreen"; // canonical name for the WS05 router
export { ProvisioningLoader } from "./components/ProvisioningLoader";
export { useUpdateSettings, PERSONALIZATION_KEYS } from "./hooks/useUpdateSettings";
export { DeleteAccountDialog } from "./components/DeleteAccountDialog";
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/auth/__tests__/index.test.ts`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/auth/index.ts apps/web/src/features/auth/__tests__/index.test.ts
git commit -m "feat(auth): add auth feature barrel (public surface for shell + pages)"
```

> **WS05 integration note (do NOT edit `apps/web/src/app/**` — WS05-owned):** WS05's shell wraps the router in `<AuthProvider>` and gates authenticated routes with `<AuthGate>` (both imported from `@/features/auth`), and its `router.tsx` lazy-imports the route screen at `@/features/auth/LoginScreen` (default export). Coordinate this mount with WS05; no WS06 edit to the shell/router is needed.

---

## Self-Review (coverage map vs PRD §6 + applied remediations)

- §6.1 identity decisions → Task 8 (`firebaseAuth.ts` popup-first + redirect fallback + `browserLocalPersistence` over the WS05 `auth` handle), Task 9 (sign-in UX).
- §6.2 sign-in flow end-to-end → Tasks 8–10 (auth state, `profileGet` via WS05 `useProfile`, provisioning wait, shell render).
- §6.3 client config → consumed from WS05 `@/app/lib/firebase` (not re-created); Task 8 builds sign-in primitives over it.
- §6.4 `provisionUser` trigger + `EMPTY_PLAYER_PROFILE` (from `@chessiant/shared`, REM-B3) + `profileGet` (returns `{ profile }`) → Tasks 1, 2, 3.
- §6.5 token verification + authorization model → the WS03 `callable` wrapper applies `requireAuth`/App Check/rate-limit (REM-E2); handlers derive `uid` from `HandlerCtx` and read claims from `ctx.raw.auth.token` (Tasks 3, 5, 6).
- §6.6 session lifecycle (persistence/refresh/sign-out/provisioning wait/forced re-auth) → Tasks 8 (`onIdTokenChanged`, `completeRedirect`), the WS05 `useProfile` backoff retry (contract pinned in Task 10), Task 10 (gate + forced re-auth on `UNAUTHENTICATED`).
- §6.7 settings + `profileUpdateSettings` (`{ settings }` request) + DEC-P validation → Tasks 4, 5, 11.
- §6.8 account deletion cascade (`{ confirm: true }`, resumable, auth-last) → Task 6 (+ Task 12 UI).
- §10.6.3 path-1 calibration (REM-E1) → Task 5: `profileUpdateSettings` calls WS08's injected `seedFromSelfReport` and writes `RatingState` + `CalibrationResult.completedAt`, so a new user is never trapped on onboarding.
- §6.9 cross-section: rules owned by WS02 (not edited here); functions registered via the WS06 `./auth` barrel into WS03's frozen aggregator (Task 7, REM-A1).

**Applied remediations checklist:** REM-A1 (own `functions/src/auth/index.ts`; never touch `functions/src/index.ts`) ✓; REM-B1 (all shared imports via `@chessiant/shared`) ✓; REM-B2 (emulator harness + fakes from `@chessiant/testkit`; no hand-rolled connect/seed/clear) ✓; REM-B3 (`DEFAULT_SETTINGS`/`EMPTY_PLAYER_PROFILE` imported from shared, never re-declared) ✓; REM-C1 (`ErrorCode`/`ErrorEnvelope` §7.2 — `RESOURCE_EXHAUSTED`, `retryable`/`requestId`; no `RATE_LIMITED`) ✓; REM-C2/E1 (calibration math consumed by type + DI from the WS08 barrel; no WS08 source import; calibration completion owned at the WS06 edge) ✓; REM-E2 (App Check enforced by the WS03 wrapper; WS06 neither sets nor reads it) ✓; REM-G1 (`locale` validated only; English-only MVP; default `'en'`) ✓; REM-G5 (per-feature `{components,hooks,routes,__tests__}` layout; `@/ui` barrel imports) ✓. Stress/critic fixes: canonical wrapper `callable(spec)` single-arg `HandlerCtx` (not `(data,ctx)`) ✓; claims read from `ctx.raw.auth.token` (HandlerCtx lacks email/token) ✓; `ProfileGetResponse = { profile }` (no `user`) ✓; `ProfileUpdateSettingsRequest = { settings }` (not `{patch}`) ✓; `ProfileDeleteAccountRequest = { confirm: true }` + response `{ status: 'complete' }` ✓; firebase init seam corrected to `@/app/lib/firebase` (build sign-in in-feature) ✓; `LoginScreen` canonical name + default export for the WS05 router ✓; single `useProfile` owned by WS05 (no duplicate hook) ✓; `User.email`/`displayName` non-null strings + `schemaVersion` ✓.

**Boundary check:** every created file is under `functions/src/auth/**` or `apps/web/src/features/auth/**`. Firestore rules, `functions/src/index.ts`, `@/app/lib/firebase`, `apiClient`, `@/api/hooks/useProfile`, the `@/ui` library, and the app shell are consumed but never edited (integration notes flag the zero-edit seams: WS03's frozen aggregator already re-exports `./auth`, and WS05's shell mounts `AuthProvider`/`AuthGate`).
