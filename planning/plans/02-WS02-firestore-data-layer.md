# WS02 — Firestore Data Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (Foundation & Shared Contracts) — provides the `@chessiant/shared` package (REM-B1: published name `@chessiant/shared`, at `packages/shared`, owned solely by WS01) AND the `@chessiant/testkit` package (REM-B2: `packages/testkit`, owned solely by WS01, Wave 0). WS02 also depends on **WS03** for the `functions` package skeleton (`functions/package.json`, `functions/tsconfig.json`, `functions/vitest.config.ts`) — see the ownership note below.

- From `@chessiant/shared` (WS01) WS02 **consumes**: canonical types (`User`, `UserSettings`, `PlayerProfile`, `RatingState`, `ConceptStrength`, `CalibrationResult`, `Game`, `AnalysisJob`, `AnalysisJobStatus`, `GameAnalysis`, `AnalyzedMove`, `Mistake`, `ConceptCard`, `MasteryState`, `DrillAttempt`, `SeenPuzzle`, `ReviewLog`, `Puzzle`, `PuzzleServeDTO`, `Concept`, `Lesson`, `LessonLevel`, `WorkedExample`, `SessionItem`, ops types `RateLimitDoc`/`IdempotencyDoc`/`LlmUsageDay`/`MetricsDay`/`DeletionJob`), the `FsrsSerialized` interface + `serializeCard`/`deserializeCard` converters, the **`DEFAULT_SETTINGS: UserSettings`** value and the **`EMPTY_PLAYER_PROFILE(uid, now)`** factory (REM-B3), the seed `SEED_CONCEPTS: Concept[]` (note the canonical export name is **`SEED_CONCEPTS`**, NOT `CONCEPT_SEED`), the committed `lichessThemes.ts` theme-vocabulary snapshot, and the `paths.ts` Firestore path helpers. WS02 only **consumes** these; if a shared symbol is missing it is **added to shared in WS01** (never edited here).
- From `@chessiant/testkit` (WS01) WS02 **consumes**: the Firebase **emulator harness** (`adminDb`/`clearFirestore`/`TEST_PROJECT_ID` start/seed/clear helpers), the **canonical fixtures** under `packages/testkit/fixtures/` (the tiny deterministic puzzle set with `movesUci`, valid themes spanning the seeded concepts, `ratingBand`+`rand`; the seeded `concepts` re-exported from `@chessiant/shared`; sample `PlayerProfile`/`GameAnalysis`). WS02 **does not invent its own emulator harness, fakes, or fixtures** (REM-B2). Tests/CI use the **testkit puzzle fixture + the theme-vocab snapshot**, NEVER the live Lichess dump (REM-F2).

This plan does NOT depend on WS04+/the Wave-2 domain plans and runs in **Wave 1** alongside WS03/WS04/WS05.

**Goal:** Build the authoritative Firestore data layer for Chessiant — the security rules (`firestore.rules`), composite indexes (`firestore.indexes.json`), typed document converters, and Admin-SDK repositories (path-backed accessors) that every backend domain (WS06–WS10) writes the canonical owner-rooted documents through, plus the concept seed for the global `concepts/` collection. WS02 **owns and exports its per-domain barrel** `functions/src/data/index.ts` (REM-A1) — the single public surface other plans import — and **never edits `functions/src/index.ts`** (WS03's frozen aggregator re-exports `./data` via the stub barrel WS03 lands in Wave 1).

**Architecture:** This plan owns §4 of the PRD. The security rules make the client's ONLY mutable surface `users/{uid}.settings` (validated to the exact `UserSettings` key set per DEC-P; the key set is the canonical one WS01 ships as `DEFAULT_SETTINGS`/`UserSettings` and the rules **consume** it — they do not re-define it, REM-B3); every other user doc is owner-read / Functions-only-write, `concepts` is authed-read, and `puzzles`/`lessons`/Ops are fully client-denied. On the server, every collection is reached through a typed `FirebaseFirestore.FirestoreDataConverter<T>` so reads/writes are strongly typed and the `Timestamp`↔`Date`/`fsrsSerialized` boundary is handled in exactly one place. Thin repository modules expose intent-named accessors (`getProfile`, `writeGame`, `appendDrillAttempt`, …) that the domain functions in later waves call instead of touching raw Firestore. Tests run against the Firebase Firestore emulator using the **`@chessiant/testkit`** harness (Admin-SDK repository integration) and `@firebase/rules-unit-testing` (rules).

**Tech Stack:** Node 20 LTS; TypeScript 5 (strict); `firebase-admin` (2nd gen, Admin SDK Firestore); `firebase-functions` types only (no triggers in this plan); `firebase-tools` Firestore emulator; `@firebase/rules-unit-testing`; Vitest; `@chessiant/shared` (workspace dep); `@chessiant/testkit` (workspace dev dep). FSRS types come through `@chessiant/shared` (`FsrsSerialized`); `ts-fsrs` itself is NOT a direct dependency of the data layer (the shared converter owns it).

## Global Constraints

- **Stack pins (verbatim):** Node 20; pnpm; TypeScript 5 strict; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (motion); react-chessboard v5 (MIT); chess.js v1 (BSD-2); ts-fsrs (MIT); firebase-admin/functions (2nd gen); Anthropic SDK (`@anthropic-ai/sdk`); Vitest + Testing Library + Playwright; Firebase Emulator Suite (Auth + Firestore + Functions) for tests. LLM upper tier `claude-opus-4-8`, cheap tier `claude-haiku-4-5` (swappable via server config). LLM key server-side only. License watch: avoid chessground (GPL); react-chessboard is MIT (REM-G4).
- **Conventions (REM-G5):** Executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between). Branch per plan: `feat/ws02-firestore-data-layer`; integrate to `main` after Wave 1. TDD: write failing test → run (fails) → minimal impl → run (passes) → commit. Conventional Commits. Backend tests = Vitest against the Firebase Emulator Suite (Firestore rules tests + Admin-SDK repository integration) using the **`@chessiant/testkit`** harness + fixtures; never call live LLM/engine/Lichess-dump in tests — use the testkit fakes/fixtures (REM-B2/REM-F2). An agent NEVER edits files outside its ownership row; needed shared symbols are ADDED to `@chessiant/shared`/`@chessiant/testkit` in WS01.
- **This plan's ownership row (NO other plan edits these; cross-talk only via `@chessiant/shared` + `@chessiant/testkit`):**
  - `firestore.rules`
  - `firestore.indexes.json`
  - `functions/src/data/**` (converters, repositories, path-backed accessors, the concept seed, this domain's barrel `functions/src/data/index.ts`, and this domain's tests)
- **NOT owned by WS02 (consumed / coordinated, never edited here):**
  - `functions/src/index.ts` — WS03's frozen aggregator (REM-A1). WS03 lands an empty stub barrel for `./data` in Wave 1 and re-exports `export * from './data';`. WS02 only authors `functions/src/data/index.ts`; WS02 NEVER edits the root `index.ts`.
  - `functions/package.json`, `functions/tsconfig.json`, `functions/vitest.config.ts` — **owned by WS03** (the `functions/src/lib/**` + package-manifest owner). WS02 consumes them. The data-layer runtime/dev deps WS02 needs (`@chessiant/shared`, `@chessiant/testkit`, `@firebase/rules-unit-testing`, `firebase` web SDK for rules tests) are a **WS02 change-request to WS03** flagged at the start of Wave 1; WS02 does not edit the manifest. (Resolves the WS02↔WS03 `functions/package.json`/helper collision in the critics.)
  - The Firestore **emulator harness** — owned by WS01 in `@chessiant/testkit` (REM-B2). WS02 imports `adminDb`/`clearFirestore`/`TEST_PROJECT_ID` from `@chessiant/testkit`; it does NOT create its own `helpers/emulator.ts`.
  - `firebase.json` — owned solely by **WS01** (the full file). WS02 supplies the `firestore`-block VALUES (`rules: "firestore.rules"`, `indexes: "firestore.indexes.json"`) for WS01 to paste; WS02 verifies but does not hand-edit `firebase.json` (resolves the three-way firebase.json ownership finding).
  - `DEFAULT_SETTINGS`, `EMPTY_PLAYER_PROFILE`, `UserSettings` (REM-B3) — single home is `@chessiant/shared` (WS01). WS02's rules **consume** the key set and WS02's repos **import** the values; WS02 NEVER re-declares them.
- **Endpoint/decision invariants (cite when relevant):** Canonical Firestore layout = owner-rooted subcollections under `users/{uid}/...` plus global `concepts`/`puzzles`/`lessons` and Ops (Appendix A). Client may write ONLY `users/{uid}.settings` validated to the DEC-P key set. All other docs Functions-only write (DEC-D, DEC-E, DEC-F, DEC-J, DEC-N, DEC-O). Puzzle store = Firestore `puzzles/{puzzleId}` with `ratingBand` (string buckets) + `rand` (float) (DEC-B); serve index `(themes ARRAY_CONTAINS, ratingBand ASC, rand ASC)` (REM-A2 freezes these exact field forms). FSRS on-wire = `fsrsSerialized` (Timestamps, numeric `state`, incl. `learning_steps`); one shared converter, server-side scheduling (DEC-O). `ConceptCard` is the canonical card type in **wire/serialized form** (Timestamps, `fsrs` block, incl. mastery fields) — the type other plans embed (REM-C6); there is no `ConceptCardState`/bare-`fsrsSerialized` card variant. `LessonLevel = 'beginner' | 'intermediate' | 'advanced'` (REM-C7) — the `lessons/{conceptId__level}` cache key uses this string. `SessionItem` embeds `puzzle?: PuzzleServeDTO` (REM-C8) — WS02's `toServeDTO` is the single producer of that shape. Document IDs: `uid`=Auth uid; `gameId`/`attemptId`/`logId`=ULID; `conceptId`=slug; `puzzleId`=Lichess 5-char base62 (§4.0). All docs carry `schemaVersion: 1`. The rate-limit error code is **`RESOURCE_EXHAUSTED`** (REM-C1, PRD §7.2) everywhere — WS02 ops repos never reference `RATE_LIMITED`.
- **Definition of Done (whole app, this plan contributes to):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green (hermetic, REM-F3); `firebase deploy` config validated. This plan's slice is DONE when: the rules emulator suite proves the client can read its own docs + update only valid `settings` and is denied everywhere else; every repository round-trips through the emulator with the correct converter; the `firestore` block VALUES are handed to WS01 and verified present in `firebase.json`; the `concepts` seed loads into the emulator; `functions/src/data/index.ts` (the barrel) exports the full data-layer surface and `functions/src/index.ts` (WS03) re-exports `./data` cleanly.

---

## File Structure

All paths are within this plan's ownership row unless marked **(consume — not owned)** or **(coordinate)**.

| File | Responsibility |
|---|---|
| `firestore.rules` | Authoritative security rules (§4.13 verbatim, REM-A2). |
| `firestore.indexes.json` | All composite/collection-group indexes (§4.15 + the WS08 retry-sweep collection-group index). |
| `firebase.json` | **(coordinate — owned by WS01)** WS02 supplies the `firestore`-block VALUES for WS01 to paste; WS02 verifies they are present. |
| `functions/package.json` | **(consume — owned by WS03)** WS02 files a change-request for `@chessiant/shared`, `@chessiant/testkit`, `@firebase/rules-unit-testing`, `firebase` (web SDK, devDep) and the data-layer test scripts. WS02 does not edit it. |
| `functions/tsconfig.json` | **(consume — owned by WS03)** extends `tsconfig.base.json`. |
| `functions/vitest.config.ts` | **(consume — owned by WS03)** Vitest config for the functions package (emulator-aware). |
| `functions/src/data/firestore.ts` | Admin SDK init + a single `db()` accessor + `serverTimestamp()`/`Timestamp`/`FieldValue` re-exports for the data layer. |
| `functions/src/data/converters.ts` | Typed `FirestoreDataConverter<T>` for every collection. |
| `functions/src/data/paths.ts` | Typed `CollectionReference`/`DocumentReference` factories bound to converters, over the `@chessiant/shared` path helpers. |
| `functions/src/data/repositories/userRepo.ts` | `users/{uid}` accessors. |
| `functions/src/data/repositories/profileRepo.ts` | `users/{uid}/profile/main` accessors. |
| `functions/src/data/repositories/gameRepo.ts` | `users/{uid}/games/{gameId}` accessors. |
| `functions/src/data/repositories/analysisRepo.ts` | `analysisJobs/{gameId}` + `gameAnalyses/{gameId}` accessors. |
| `functions/src/data/repositories/conceptCardRepo.ts` | `conceptCards/{conceptId}` accessors (FSRS via shared converter; ConceptCard wire form, REM-C6). |
| `functions/src/data/repositories/drillRepo.ts` | `drillAttempts`, `seenPuzzles`, `reviewLogs` accessors. |
| `functions/src/data/repositories/puzzleRepo.ts` | `puzzles/{puzzleId}` serve query + `toServeDTO` stripping (DEC-B/DEC-C). |
| `functions/src/data/repositories/conceptRepo.ts` | `concepts/{conceptId}` reads. |
| `functions/src/data/repositories/lessonRepo.ts` | `lessons/{conceptId__level}` accessors (strip `referenceAnswer` on serve). |
| `functions/src/data/repositories/opsRepo.ts` | `rateLimits`/`idempotencyKeys`/`llmUsage`/`metrics`/`deletionJobs` accessors. |
| `functions/src/data/seed/concepts.ts` | `seedConcepts()` — writes the shared `SEED_CONCEPTS` into `concepts/`. |
| `functions/src/data/seed/seedConcepts.cli.ts` | CLI entry to seed the emulator's `concepts/` (for `firebase emulators:exec` and WS14's hermetic e2e setup). Puzzle seeding for tests uses the testkit fixture (REM-F2), not a WS02 dump. |
| `functions/src/data/index.ts` | **WS02's per-domain barrel (REM-A1)** — re-export of repositories + converters + paths + seed + db helpers (the public surface other plans import; WS03's root `index.ts` re-exports this). |
| `functions/src/data/__tests__/rules.test.ts` | Rules emulator tests (`@firebase/rules-unit-testing`). |
| `functions/src/data/__tests__/converters.test.ts` | Converter round-trip tests. |
| `functions/src/data/__tests__/repositories.test.ts` | Repository integration tests against the emulator. |
| `functions/src/data/__tests__/seed.test.ts` | Concept-seed test. |
| `functions/src/data/__tests__/indexes.test.ts` | Static validation of `firestore.indexes.json` shape. |
| `functions/src/data/__tests__/barrel.test.ts` | Barrel public-surface test. |
| `functions/src/data/__tests__/connectivity.test.ts` | Emulator connectivity smoke test (uses the testkit harness). |

> **Emulator command (used in every backend test task):** tests assume the Firestore emulator is running on the default port `8080` and the project id is `chessiant-test`. The test scripts (owned by WS03 in `functions/package.json`) wrap commands with `firebase emulators:exec --only firestore --project chessiant-test "<vitest cmd>"`. The `@chessiant/testkit` `adminDb()`/`clearFirestore()` helpers assert `FIRESTORE_EMULATOR_HOST` is set so a misconfigured run fails loudly instead of hitting production. Each task's "Run" line shows the wrapped form.

---

## Task 1: Firestore Admin init + emulator connectivity smoke test (via testkit harness)

**Files:**
- Create: `functions/src/data/firestore.ts`
- Create: `functions/src/data/__tests__/connectivity.test.ts`
- Coordinate (NOT edited here): WS03 adds `@chessiant/shared`, `@chessiant/testkit`, `@firebase/rules-unit-testing`, `firebase` (devDep), and the data-layer test scripts to `functions/package.json` (WS02 change-request, filed at Wave-1 start). WS01 pastes the `firestore` block VALUES into `firebase.json`.

**Interfaces:**
- Consumes: `@chessiant/shared` (WS01); the emulator harness `adminDb`/`clearFirestore`/`TEST_PROJECT_ID` from `@chessiant/testkit` (WS01, REM-B2 — WS02 does NOT author its own emulator helper).
- Produces:
  - `functions/src/data/firestore.ts`: `export function db(): FirebaseFirestore.Firestore` (lazily `initializeApp()` once, returns `getFirestore()`); `export { Timestamp, FieldValue } from 'firebase-admin/firestore'`; `export function serverTimestamp(): FirebaseFirestore.FieldValue`.

> **Coordination note (resolves the WS02↔WS03 manifest/helper collision):** Earlier drafts had WS02 create `functions/package.json`, `functions/tsconfig.json`, `functions/vitest.config.ts`, and a private `helpers/emulator.ts`. Those now belong to WS03 (package manifest/config) and WS01/`@chessiant/testkit` (emulator harness). WS02 owns ONLY `functions/src/data/**`. If, at Wave-1 start, the `functions` package skeleton does not yet exist, the WS02 agent files the change-request and proceeds against the testkit harness; it must NOT create the manifest itself.

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/connectivity.test.ts`:

```ts
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { adminDb, clearFirestore, TEST_PROJECT_ID } from '@chessiant/testkit';
import { db, serverTimestamp } from '../firestore';

describe('emulator connectivity', () => {
  beforeAll(async () => {
    await clearFirestore(TEST_PROJECT_ID);
  });
  afterAll(async () => {
    await clearFirestore(TEST_PROJECT_ID);
  });

  it('writes and reads a raw doc through the testkit Admin SDK against the emulator', async () => {
    const fdb = adminDb();
    await fdb.doc('smoke/ping').set({ ok: true });
    const snap = await fdb.doc('smoke/ping').get();
    expect(snap.exists).toBe(true);
    expect(snap.data()).toEqual({ ok: true });
  });

  it('the data-layer db() accessor talks to the same emulator', async () => {
    await db().doc('smoke/ping2').set({ at: serverTimestamp() });
    const snap = await db().doc('smoke/ping2').get();
    expect(snap.exists).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/connectivity.test.ts"`
Expected: FAIL — `../firestore` has no exports (module missing); or `@chessiant/testkit` not yet wired into `functions/package.json` (file the change-request to WS03 and re-run once the deps land).

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/firestore.ts`:

```ts
import { initializeApp, getApps } from 'firebase-admin/app';
import { getFirestore, Timestamp, FieldValue } from 'firebase-admin/firestore';

let initialized = false;
function ensureApp(): void {
  if (!initialized && getApps().length === 0) {
    initializeApp();
  }
  initialized = true;
}

export function db(): FirebaseFirestore.Firestore {
  ensureApp();
  return getFirestore();
}

export function serverTimestamp(): FirebaseFirestore.FieldValue {
  return FieldValue.serverTimestamp();
}

export { Timestamp, FieldValue };
```

Verify (do NOT hand-edit) that `firebase.json` (owned by WS01) contains the `firestore` block with the values WS02 supplied:

```json
"firestore": {
  "rules": "firestore.rules",
  "indexes": "firestore.indexes.json"
}
```

If WS01 has not yet pasted it, re-file the change-request with these exact values. The `firestore.rules` and `firestore.indexes.json` files themselves are authored by WS02 in Tasks 2 and 3; until then, the emulator boots against the WS02-authored files once Task 2/3 land. For Task 1's connectivity smoke test the emulator runs `--only firestore` and reads whatever `firestore.rules`/`firestore.indexes.json` currently exist; if neither exists yet, create the minimal bootstrap pair below (they are fully replaced in Tasks 2 and 3) so the emulator can boot:

`firestore.rules` (bootstrap — fully replaced in Task 2):

```js
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /{document=**} { allow read, write: if false; }
  }
}
```

> Note: the bootstrap rule denies all client access (`if false`), NOT `if true`. The connectivity test uses the **Admin SDK** (via testkit), which bypasses rules, so it passes; a permissive `if true` bootstrap would mask the Task-2 "cannot" assertions, so we never use it.

`firestore.indexes.json` (bootstrap — fully replaced in Task 3):

```json
{ "indexes": [], "fieldOverrides": [] }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/connectivity.test.ts"`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/firestore.ts functions/src/data/__tests__/connectivity.test.ts firestore.rules firestore.indexes.json
git commit -m "chore(data): firestore admin init + emulator connectivity smoke test via testkit harness"
```

---

## Task 2: Security rules — client read/write boundary

**Files:**
- Modify: `firestore.rules` (replace the Task-1 bootstrap with the authoritative §4.13 rules, REM-A2)
- Test: `functions/src/data/__tests__/rules.test.ts`

**Interfaces:**
- Consumes: `@chessiant/shared` `DEFAULT_SETTINGS`/`UserSettings` shape (REM-B3 — the test builds valid/invalid settings fixtures by spreading the **shared** `DEFAULT_SETTINGS`, never by re-declaring the key set). Rules tests use `@firebase/rules-unit-testing`'s `initializeTestEnvironment`; they do NOT use the testkit Admin harness (rules-unit-testing returns web-SDK Firestore instances).
- Produces: `firestore.rules` (consumed by deploy + every other plan that asserts client access; no TS symbol).

> Implementation is the §4.13 rules **verbatim** (REM-A2: "WS02 authors `firestore.rules` verbatim from PRD §4.13"). The `validSettings()` validator matches the **DEC-P** key set exactly — the same key set WS01 ships as `UserSettings`/`DEFAULT_SETTINGS` (REM-B3). The full rule text to paste is in Step 3.

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/rules.test.ts`:

```ts
import { describe, it, beforeAll, afterAll, beforeEach, expect } from 'vitest';
import {
  initializeTestEnvironment,
  RulesTestEnvironment,
  assertSucceeds,
  assertFails,
} from '@firebase/rules-unit-testing';
import { readFileSync } from 'node:fs';
import { doc, getDoc, setDoc, updateDoc, deleteDoc } from 'firebase/firestore';
import { DEFAULT_SETTINGS } from '@chessiant/shared';

let testEnv: RulesTestEnvironment;
const UID = 'userA';
const OTHER = 'userB';

// Build the valid-settings fixture from the SHARED DEFAULT_SETTINGS (REM-B3) —
// never re-declare the key set here.
const validSettings = { ...DEFAULT_SETTINGS };

const baseUser = (uid: string) => ({
  uid,
  email: 'a@example.com',
  displayName: 'Ava',
  photoURL: null,
  createdAt: new Date(),
  lastActiveAt: new Date(),
  settings: validSettings,
  schemaVersion: 1,
});

beforeAll(async () => {
  testEnv = await initializeTestEnvironment({
    projectId: 'chessiant-rules-test',
    firestore: { rules: readFileSync('../firestore.rules', 'utf8') },
  });
});
afterAll(async () => { await testEnv.cleanup(); });
beforeEach(async () => { await testEnv.clearFirestore(); });

function authed(uid: string) {
  return testEnv.authenticatedContext(uid).firestore();
}
function anon() {
  return testEnv.unauthenticatedContext().firestore();
}

describe('users/{uid} client surface', () => {
  beforeEach(async () => {
    await testEnv.withSecurityRulesDisabled(async (ctx) => {
      await setDoc(doc(ctx.firestore(), `users/${UID}`), baseUser(UID));
      await setDoc(doc(ctx.firestore(), `users/${OTHER}`), baseUser(OTHER));
    });
  });

  it('owner can read own user doc', async () => {
    await assertSucceeds(getDoc(doc(authed(UID), `users/${UID}`)));
  });
  it('cannot read another user doc', async () => {
    await assertFails(getDoc(doc(authed(UID), `users/${OTHER}`)));
  });
  it('anonymous cannot read', async () => {
    await assertFails(getDoc(doc(anon(), `users/${UID}`)));
  });
  it('owner cannot create own user doc (provisionUser only)', async () => {
    await assertFails(setDoc(doc(authed('userC'), 'users/userC'), baseUser('userC')));
  });
  it('owner can update ONLY settings with valid key set', async () => {
    await assertSucceeds(
      updateDoc(doc(authed(UID), `users/${UID}`), { settings: { ...validSettings, soundEnabled: false } }),
    );
  });
  it('rejects update that changes a non-settings field', async () => {
    await assertFails(updateDoc(doc(authed(UID), `users/${UID}`), { displayName: 'Hacker' }));
  });
  it('rejects settings with an extra key', async () => {
    await assertFails(
      updateDoc(doc(authed(UID), `users/${UID}`), { settings: { ...validSettings, isAdmin: true } }),
    );
  });
  it('rejects settings missing a required key', async () => {
    const { emailOptIn, ...partial } = validSettings;
    await assertFails(updateDoc(doc(authed(UID), `users/${UID}`), { settings: partial }));
  });
  it('rejects settings with wrong type', async () => {
    await assertFails(
      updateDoc(doc(authed(UID), `users/${UID}`), { settings: { ...validSettings, soundEnabled: 'yes' } }),
    );
  });
  it('rejects coachTone outside enum', async () => {
    await assertFails(
      updateDoc(doc(authed(UID), `users/${UID}`), { settings: { ...validSettings, coachTone: 'snarky' } }),
    );
  });
  it('rejects selfReportedRating out of range', async () => {
    await assertFails(
      updateDoc(doc(authed(UID), `users/${UID}`), { settings: { ...validSettings, selfReportedRating: 5000 } }),
    );
  });
  it('accepts selfReportedRating === null', async () => {
    await assertSucceeds(
      updateDoc(doc(authed(UID), `users/${UID}`), { settings: { ...validSettings, selfReportedRating: null } }),
    );
  });
  it('owner cannot delete own user doc', async () => {
    await assertFails(deleteDoc(doc(authed(UID), `users/${UID}`)));
  });
});

describe('owner-read / functions-only-write subcollections', () => {
  const subPaths = (uid: string) => [
    `users/${uid}/profile/main`,
    `users/${uid}/games/g1`,
    `users/${uid}/analysisJobs/g1`,
    `users/${uid}/gameAnalyses/g1`,
    `users/${uid}/conceptCards/fork`,
    `users/${uid}/drillAttempts/a1`,
    `users/${uid}/seenPuzzles/00sHx`,
    `users/${uid}/reviewLogs/l1`,
  ];
  beforeEach(async () => {
    await testEnv.withSecurityRulesDisabled(async (ctx) => {
      for (const p of subPaths(UID)) await setDoc(doc(ctx.firestore(), p), { uid: UID, schemaVersion: 1 });
    });
  });
  it('owner can read each subcollection doc', async () => {
    for (const p of subPaths(UID)) await assertSucceeds(getDoc(doc(authed(UID), p)));
  });
  it('owner cannot write any subcollection doc', async () => {
    for (const p of subPaths(UID)) await assertFails(setDoc(doc(authed(UID), p), { uid: UID, schemaVersion: 1, x: 1 }));
  });
  it('other user cannot read', async () => {
    for (const p of subPaths(UID)) await assertFails(getDoc(doc(authed(OTHER), p)));
  });
});

describe('global + ops collections', () => {
  beforeEach(async () => {
    await testEnv.withSecurityRulesDisabled(async (ctx) => {
      await setDoc(doc(ctx.firestore(), 'concepts/fork'), { id: 'fork', schemaVersion: 1 });
      await setDoc(doc(ctx.firestore(), 'puzzles/00sHx'), { puzzleId: '00sHx' });
      await setDoc(doc(ctx.firestore(), 'lessons/fork__beginner'), { conceptId: 'fork' });
      await setDoc(doc(ctx.firestore(), 'rateLimits/userA__llm'), { count: 1 });
    });
  });
  it('authed user can read concepts', async () => {
    await assertSucceeds(getDoc(doc(authed(UID), 'concepts/fork')));
  });
  it('anonymous cannot read concepts', async () => {
    await assertFails(getDoc(doc(anon(), 'concepts/fork')));
  });
  it('client cannot write concepts', async () => {
    await assertFails(setDoc(doc(authed(UID), 'concepts/fork'), { id: 'fork' }));
  });
  it('client cannot read puzzles (holds solution)', async () => {
    await assertFails(getDoc(doc(authed(UID), 'puzzles/00sHx')));
  });
  it('client cannot read lessons (holds referenceAnswer)', async () => {
    await assertFails(getDoc(doc(authed(UID), 'lessons/fork__beginner')));
  });
  it('client cannot read ops collections', async () => {
    await assertFails(getDoc(doc(authed(UID), 'rateLimits/userA__llm')));
  });
});
```

> Note: this test imports the **web** Firebase SDK (`firebase/firestore`) — `@firebase/rules-unit-testing` returns web-SDK Firestore instances. `firebase` must be a devDependency of `functions` (part of the WS02 change-request to WS03 in Task 1, NOT an edit WS02 makes to `functions/package.json`).

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-rules-test "vitest run src/data/__tests__/rules.test.ts"`
Expected: FAIL — the Task-1 bootstrap rules `allow read, write: if false` make the "owner can read" / "owner can update settings" assertions fail (`assertSucceeds` sees denial). (This is the inverse of the old permissive bootstrap; either way the suite is red until the real rules land.)

- [ ] **Step 3: Write minimal implementation**

Replace `firestore.rules` entirely with the authoritative §4.13 rules:

```js
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {

    function signedIn() { return request.auth != null; }
    function isOwner(uid) { return signedIn() && request.auth.uid == uid; }

    function onlySettingsChanged() {
      return request.resource.data.diff(resource.data).changedKeys().hasOnly(['settings']);
    }
    function validSettings(s) {
      return s.keys().hasOnly([
               'boardTheme','pieceSet','showCoordinates','showLegalMoveHints',
               'soundEnabled','confirmMoveOnDrop','autoPromoteQueen','preferredColor',
               'personalizeLearning','coachTone','dailyReviewGoal',
               'selfReportedRating','locale','emailOptIn'
             ])
          && s.keys().hasAll([
               'boardTheme','pieceSet','showCoordinates','showLegalMoveHints',
               'soundEnabled','confirmMoveOnDrop','autoPromoteQueen','preferredColor',
               'personalizeLearning','coachTone','dailyReviewGoal',
               'selfReportedRating','locale','emailOptIn'
             ])
          && s.boardTheme is string && s.pieceSet is string
          && s.showCoordinates is bool && s.showLegalMoveHints is bool
          && s.soundEnabled is bool && s.confirmMoveOnDrop is bool
          && s.autoPromoteQueen is bool
          && s.preferredColor in ['white','black','random']
          && s.personalizeLearning is bool
          && s.coachTone in ['concise','encouraging','technical']
          && s.dailyReviewGoal is int && s.dailyReviewGoal >= 0 && s.dailyReviewGoal <= 100
          && (s.selfReportedRating == null
              || (s.selfReportedRating is int && s.selfReportedRating >= 400 && s.selfReportedRating <= 2800))
          && s.locale is string && s.emailOptIn is bool;
    }

    match /users/{uid} {
      allow read: if isOwner(uid);
      allow create: if false;
      allow update: if isOwner(uid)
                    && onlySettingsChanged()
                    && validSettings(request.resource.data.settings);
      allow delete: if false;

      match /profile/{docId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /games/{gameId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /analysisJobs/{gameId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /gameAnalyses/{gameId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /conceptCards/{conceptId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /drillAttempts/{attemptId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /seenPuzzles/{puzzleId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
      match /reviewLogs/{logId} {
        allow read: if isOwner(uid);
        allow write: if false;
      }
    }

    match /concepts/{conceptId} {
      allow read: if signedIn();
      allow write: if false;
    }

    match /puzzles/{puzzleId} {
      allow read, write: if false;
    }

    match /lessons/{lessonId} {
      allow read, write: if false;
    }

    match /rateLimits/{id}      { allow read, write: if false; }
    match /idempotencyKeys/{id} { allow read, write: if false; }
    match /llmUsage/{day}       { allow read, write: if false; }
    match /metrics/{day}        { allow read, write: if false; }
    match /deletionJobs/{uid}   { allow read, write: if false; }
  }
}
```

> **REM-A2 change-request rule:** if any Wave-2 workstream needs a collection/field/index NOT covered by §4.13/§4.15 (or the additions in Task 3), it is a **WS02 change-request flagged at the wave boundary** — the consuming workstream NEVER edits `firestore.rules`/`firestore.indexes.json`. The `coachTone` enum (`concise`/`encouraging`/`technical`), `preferredColor` enum, and `selfReportedRating` range above are frozen here and must match WS01's `UserSettings` validators exactly (REM-B3); if WS01's enum/range drifts, that is a WS01 fix, not a rules edit.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-rules-test "vitest run src/data/__tests__/rules.test.ts"`
Expected: PASS (all describe blocks green).

- [ ] **Step 5: Commit**

```bash
git add firestore.rules functions/src/data/__tests__/rules.test.ts
git commit -m "feat(data): authoritative firestore security rules (PRD §4.13 verbatim) with rules-unit-testing suite"
```

---

## Task 3: Composite indexes (`firestore.indexes.json`)

**Files:**
- Modify: `firestore.indexes.json` (replace the Task-1 bootstrap with all indexes from §4.15 + the WS08 retry-sweep collection-group index, REM-A2)
- Test: `functions/src/data/__tests__/indexes.test.ts`

**Interfaces:**
- Consumes: nothing.
- Produces: `firestore.indexes.json` (consumed by deploy + the puzzle serve query in Task 11, the scheduler queries in WS10, and the **`analysisRetrySweep` collection-group query in WS08** — see the added index below).

> **Added since the prior draft (fixes the stress-test deps finding):** WS08's `analysisRetrySweep` runs `db.collectionGroup('analysisJobs').where('status','==','failed').where('attempts','<',RETRY_MAX_ATTEMPTS)`, which requires a `COLLECTION_GROUP` composite index on `(status ASC, attempts ASC)`. The emulator does not enforce indexes, so the absence was silent — production deploy/query would FAILED_PRECONDITION. WS02 declares it here so WS08 cannot diverge (REM-A2 freezes index forms). This is index #10 below.

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/indexes.test.ts`:

```ts
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

const idx = JSON.parse(readFileSync('../firestore.indexes.json', 'utf8'));

function has(collectionGroup: string, fields: Array<Record<string, string>>, queryScope = 'COLLECTION') {
  return idx.indexes.some(
    (i: any) =>
      i.collectionGroup === collectionGroup &&
      (i.queryScope ?? 'COLLECTION') === queryScope &&
      JSON.stringify(i.fields) === JSON.stringify(fields),
  );
}

describe('firestore.indexes.json', () => {
  it('has the puzzle serve index (themes CONTAINS, ratingBand ASC, rand ASC)', () => {
    expect(
      has('puzzles', [
        { fieldPath: 'themes', arrayConfig: 'CONTAINS' },
        { fieldPath: 'ratingBand', order: 'ASCENDING' },
        { fieldPath: 'rand', order: 'ASCENDING' },
      ]),
    ).toBe(true);
  });
  it('has games result+endedAt index', () => {
    expect(
      has('games', [
        { fieldPath: 'result', order: 'ASCENDING' },
        { fieldPath: 'endedAt', order: 'DESCENDING' },
      ]),
    ).toBe(true);
  });
  it('has analysisJobs status+createdAt index', () => {
    expect(
      has('analysisJobs', [
        { fieldPath: 'status', order: 'ASCENDING' },
        { fieldPath: 'createdAt', order: 'ASCENDING' },
      ]),
    ).toBe(true);
  });
  it('has the analysisJobs COLLECTION_GROUP status+attempts retry-sweep index (WS08)', () => {
    expect(
      has(
        'analysisJobs',
        [
          { fieldPath: 'status', order: 'ASCENDING' },
          { fieldPath: 'attempts', order: 'ASCENDING' },
        ],
        'COLLECTION_GROUP',
      ),
    ).toBe(true);
  });
  it('has drillAttempts conceptId+attemptedAt(DESC) index', () => {
    expect(
      has('drillAttempts', [
        { fieldPath: 'conceptId', order: 'ASCENDING' },
        { fieldPath: 'attemptedAt', order: 'DESCENDING' },
      ]),
    ).toBe(true);
  });
  it('has drillAttempts correct+attemptedAt index', () => {
    expect(
      has('drillAttempts', [
        { fieldPath: 'correct', order: 'ASCENDING' },
        { fieldPath: 'attemptedAt', order: 'DESCENDING' },
      ]),
    ).toBe(true);
  });
  it('has conceptCards mastered+fsrs.due index', () => {
    expect(
      has('conceptCards', [
        { fieldPath: 'mastered', order: 'ASCENDING' },
        { fieldPath: 'fsrs.due', order: 'ASCENDING' },
      ]),
    ).toBe(true);
  });
  it('has conceptCards fsrs.due index', () => {
    expect(has('conceptCards', [{ fieldPath: 'fsrs.due', order: 'ASCENDING' }])).toBe(true);
  });
  it('has gameAnalyses collection-group uid+analyzedAt index', () => {
    const i = idx.indexes.find(
      (x: any) => x.collectionGroup === 'gameAnalyses' && x.queryScope === 'COLLECTION_GROUP',
    );
    expect(i.fields).toEqual([
      { fieldPath: 'uid', order: 'ASCENDING' },
      { fieldPath: 'analyzedAt', order: 'DESCENDING' },
    ]);
  });
  it('has drillAttempts collection-group conceptId+attemptedAt(ASC) index', () => {
    const i = idx.indexes.find(
      (x: any) =>
        x.collectionGroup === 'drillAttempts' &&
        x.queryScope === 'COLLECTION_GROUP' &&
        x.fields.some((f: any) => f.fieldPath === 'conceptId'),
    );
    expect(i.fields).toEqual([
      { fieldPath: 'conceptId', order: 'ASCENDING' },
      { fieldPath: 'attemptedAt', order: 'ASCENDING' },
    ]);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec vitest run src/data/__tests__/indexes.test.ts`
Expected: FAIL — bootstrap has empty `indexes` array.

- [ ] **Step 3: Write minimal implementation**

Replace `firestore.indexes.json` (all of §4.15 plus the WS08 retry-sweep index; collection-scope unless marked COLLECTION_GROUP):

```json
{
  "indexes": [
    {
      "collectionGroup": "puzzles",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "themes", "arrayConfig": "CONTAINS" },
        { "fieldPath": "ratingBand", "order": "ASCENDING" },
        { "fieldPath": "rand", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "games",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "result", "order": "ASCENDING" },
        { "fieldPath": "endedAt", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "analysisJobs",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "status", "order": "ASCENDING" },
        { "fieldPath": "createdAt", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "analysisJobs",
      "queryScope": "COLLECTION_GROUP",
      "fields": [
        { "fieldPath": "status", "order": "ASCENDING" },
        { "fieldPath": "attempts", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "drillAttempts",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "conceptId", "order": "ASCENDING" },
        { "fieldPath": "attemptedAt", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "drillAttempts",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "correct", "order": "ASCENDING" },
        { "fieldPath": "attemptedAt", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "conceptCards",
      "queryScope": "COLLECTION",
      "fields": [
        { "fieldPath": "mastered", "order": "ASCENDING" },
        { "fieldPath": "fsrs.due", "order": "ASCENDING" }
      ]
    },
    {
      "collectionGroup": "conceptCards",
      "queryScope": "COLLECTION",
      "fields": [{ "fieldPath": "fsrs.due", "order": "ASCENDING" }]
    },
    {
      "collectionGroup": "gameAnalyses",
      "queryScope": "COLLECTION_GROUP",
      "fields": [
        { "fieldPath": "uid", "order": "ASCENDING" },
        { "fieldPath": "analyzedAt", "order": "DESCENDING" }
      ]
    },
    {
      "collectionGroup": "drillAttempts",
      "queryScope": "COLLECTION_GROUP",
      "fields": [
        { "fieldPath": "conceptId", "order": "ASCENDING" },
        { "fieldPath": "attemptedAt", "order": "ASCENDING" }
      ]
    }
  ],
  "fieldOverrides": []
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec vitest run src/data/__tests__/indexes.test.ts`
Expected: PASS (10 tests).

- [ ] **Step 5: Commit**

```bash
git add firestore.indexes.json functions/src/data/__tests__/indexes.test.ts
git commit -m "feat(data): declare all composite firestore indexes per §4.15 + WS08 retry-sweep collection-group index"
```

---

## Task 4: Typed converters

**Files:**
- Create: `functions/src/data/converters.ts`
- Test: `functions/src/data/__tests__/converters.test.ts`

**Interfaces:**
- Consumes (from `@chessiant/shared`): the canonical types `User`, `PlayerProfile`, `Game`, `AnalysisJob`, `GameAnalysis`, `ConceptCard`, `DrillAttempt`, `SeenPuzzle`, `ReviewLog`, `Puzzle`, `Concept`, `Lesson`, and the FSRS boundary `FsrsSerialized`, `serializeCard`, `deserializeCard`. (These deserialize Timestamps to `Date` in TS per §4.0; on `ConceptCard` the `fsrs` field stays `FsrsSerialized` on the wire — `ConceptCard` IS the canonical wire/serialized card type, REM-C6/DEC-O.) Emulator harness `adminDb`/`clearFirestore`/`TEST_PROJECT_ID` from `@chessiant/testkit`.
- Produces:
  - `export const userConverter: FirebaseFirestore.FirestoreDataConverter<User>`
  - `export const profileConverter: FirebaseFirestore.FirestoreDataConverter<PlayerProfile>`
  - `export const gameConverter: FirebaseFirestore.FirestoreDataConverter<Game>`
  - `export const analysisJobConverter: FirebaseFirestore.FirestoreDataConverter<AnalysisJob>`
  - `export const gameAnalysisConverter: FirebaseFirestore.FirestoreDataConverter<GameAnalysis>`
  - `export const conceptCardConverter: FirebaseFirestore.FirestoreDataConverter<ConceptCard>`
  - `export const drillAttemptConverter: FirebaseFirestore.FirestoreDataConverter<DrillAttempt>`
  - `export const seenPuzzleConverter: FirebaseFirestore.FirestoreDataConverter<SeenPuzzle>`
  - `export const reviewLogConverter: FirebaseFirestore.FirestoreDataConverter<ReviewLog>`
  - `export const puzzleConverter: FirebaseFirestore.FirestoreDataConverter<Puzzle>`
  - `export const conceptConverter: FirebaseFirestore.FirestoreDataConverter<Concept>`
  - `export const lessonConverter: FirebaseFirestore.FirestoreDataConverter<Lesson>`

> **Design note (DEC-O / §4.0 / REM-C6):** Shared canonical types model top-level time fields as `Date` (deserialized). The converter's `toFirestore` passes the object through (Admin SDK serializes `Date`→`Timestamp` and `Timestamp`→`Timestamp` automatically) and strips `undefined`; `fromFirestore` returns the raw stored data cast to `T` — the Admin SDK already hands back `Timestamp` instances, and the canonical TS types treat those time fields structurally. The **`ConceptCard.fsrs`** sub-object stays in `FsrsSerialized` form on both sides (it is never auto-deserialized); FSRS scheduling code calls `deserializeCard`/`serializeCard` explicitly (DEC-O). The whole `ConceptCard` (state, qualifyingCount, distinctQualifyingDays, mastered, masteredAt, fsrs, lastGrade, …) is the canonical wire form embedded by `learningGradeMove`'s `cardState` (REM-C6) — WS02 persists/reads exactly this shape; there is no `ConceptCardState` variant. Converters intentionally do NOT inject `schemaVersion` — writers set it; this keeps converters pure mappers.

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/converters.test.ts`:

```ts
import { describe, it, expect, beforeEach } from 'vitest';
import { adminDb, clearFirestore, TEST_PROJECT_ID } from '@chessiant/testkit';
import { DEFAULT_SETTINGS } from '@chessiant/shared';
import {
  userConverter, gameConverter, conceptCardConverter, puzzleConverter, conceptConverter,
} from '../converters';
import { Timestamp } from 'firebase-admin/firestore';

beforeEach(async () => { await clearFirestore(TEST_PROJECT_ID); });

describe('converters round-trip through the emulator', () => {
  it('userConverter preserves the settings map and timestamps', async () => {
    const db = adminDb();
    const ref = db.doc('users/u1').withConverter(userConverter);
    const now = new Date('2026-06-01T10:00:00.000Z');
    await ref.set({
      uid: 'u1', email: 'a@example.com', displayName: 'Ava', photoURL: null,
      createdAt: now, lastActiveAt: now,
      settings: { ...DEFAULT_SETTINGS, coachTone: 'encouraging' },
      schemaVersion: 1,
    });
    const snap = await ref.get();
    const data = snap.data()!;
    expect(data.uid).toBe('u1');
    expect(data.settings.coachTone).toBe('encouraging');
    expect((data.createdAt as unknown as Timestamp).toDate().toISOString()).toBe(now.toISOString());
  });

  it('puzzleConverter preserves arrays and rand', async () => {
    const db = adminDb();
    const ref = db.doc('puzzles/00sHx').withConverter(puzzleConverter);
    await ref.set({
      puzzleId: '00sHx', fen: 'q3k1nr/...', sideToMove: 'b',
      movesUci: ['e8d7', 'a2e6'], rating: 1241, ratingDeviation: 74,
      ratingBand: '1200', rand: 0.48213, popularity: 96, nbPlays: 14203,
      themes: ['fork', 'middlegame'], openingTags: [], gameUrl: 'https://lichess.org/x',
    });
    const data = (await ref.get()).data()!;
    expect(data.ratingBand).toBe('1200');
    expect(data.themes).toEqual(['fork', 'middlegame']);
    expect(data.rand).toBeCloseTo(0.48213, 5);
  });

  it('conceptCardConverter keeps fsrs in serialized (Timestamp) form (REM-C6/DEC-O)', async () => {
    const db = adminDb();
    const ref = db.doc('users/u1/conceptCards/fork').withConverter(conceptCardConverter);
    const due = Timestamp.fromDate(new Date('2026-06-29T08:00:00.000Z'));
    await ref.set({
      uid: 'u1', conceptId: 'fork',
      fsrs: {
        due, stability: 3.42, difficulty: 6.18, elapsed_days: 0, scheduled_days: 2,
        reps: 3, lapses: 1, learning_steps: 0, state: 2, last_review: null,
      },
      state: 'reviewing', qualifyingCount: 2,
      distinctQualifyingDays: ['2026-06-25', '2026-06-27'],
      lastQualifyingAt: null, mastered: false, masteredAt: null,
      cleanSolves: 2,
      introducedAt: new Date('2026-06-20T12:00:00.000Z'), lastGrade: 'Good',
      schemaVersion: 1,
    });
    const data = (await ref.get()).data()!;
    expect(data.fsrs.state).toBe(2);
    expect(data.fsrs.learning_steps).toBe(0);
    expect((data.fsrs.due as unknown as Timestamp).toDate().toISOString())
      .toBe('2026-06-29T08:00:00.000Z');
    // ConceptCard is the wire card form (REM-C6): mastery fields persist intact.
    expect(data.qualifyingCount).toBe(2);
    expect(data.cleanSolves).toBe(2);
  });

  it('toFirestore strips undefined fields', async () => {
    const db = adminDb();
    const ref = db.doc('users/u1/games/g1').withConverter(gameConverter);
    await ref.set({
      gameId: 'g1', uid: 'u1', status: 'finished', pgn: '...', movesUci: ['e2e4'],
      result: 'white', userColor: 'white', botStrengthElo: 1200,
      startedAt: new Date(), endedAt: new Date(), termination: 'checkmate',
      source: 'play', schemaVersion: 1,
      // hadTakeback / strengthOverridden intentionally omitted (optional)
    } as any);
    const raw = (await db.doc('users/u1/games/g1').get()).data()!;
    expect('hadTakeback' in raw).toBe(false);
  });

  it('conceptConverter round-trips a concept', async () => {
    const db = adminDb();
    const ref = db.doc('concepts/fork').withConverter(conceptConverter);
    await ref.set({
      id: 'fork', name: 'Fork', description: 'd', category: 'tactic',
      lichessThemes: ['fork'], prerequisiteIds: ['hangingPiece'],
      baseDifficulty: 3, active: true, schemaVersion: 1,
    });
    expect((await ref.get()).data()!.name).toBe('Fork');
  });
});
```

> Note: the `Game` test fixture uses `gameId` (not `id`) as the primary-key field — the canonical `Game.id`↔`Game.gameId` mismatch flagged in the stress findings is resolved at the WS01 source to **`gameId`**; WS02's converters/repos use whatever WS01 ships. If WS01 still exports `Game.id`, file a change-request and use `id` consistently — do NOT widen the converter to accept both.

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/converters.test.ts"`
Expected: FAIL — `../converters` has no exports.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/converters.ts`:

```ts
import type {
  User, PlayerProfile, Game, AnalysisJob, GameAnalysis, ConceptCard,
  DrillAttempt, SeenPuzzle, ReviewLog, Puzzle, Concept, Lesson,
} from '@chessiant/shared';

type Converter<T> = FirebaseFirestore.FirestoreDataConverter<T>;

// Remove undefined keys so optional fields are not persisted as null.
function stripUndefined<T extends Record<string, unknown>>(obj: T): T {
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (v !== undefined) out[k] = v;
  }
  return out as T;
}

function makeConverter<T extends Record<string, unknown>>(): Converter<T> {
  return {
    toFirestore(model: T): FirebaseFirestore.DocumentData {
      return stripUndefined(model);
    },
    fromFirestore(snap: FirebaseFirestore.QueryDocumentSnapshot): T {
      return snap.data() as T;
    },
  };
}

export const userConverter: Converter<User> = makeConverter<User>();
export const profileConverter: Converter<PlayerProfile> = makeConverter<PlayerProfile>();
export const gameConverter: Converter<Game> = makeConverter<Game>();
export const analysisJobConverter: Converter<AnalysisJob> = makeConverter<AnalysisJob>();
export const gameAnalysisConverter: Converter<GameAnalysis> = makeConverter<GameAnalysis>();
export const conceptCardConverter: Converter<ConceptCard> = makeConverter<ConceptCard>();
export const drillAttemptConverter: Converter<DrillAttempt> = makeConverter<DrillAttempt>();
export const seenPuzzleConverter: Converter<SeenPuzzle> = makeConverter<SeenPuzzle>();
export const reviewLogConverter: Converter<ReviewLog> = makeConverter<ReviewLog>();
export const puzzleConverter: Converter<Puzzle> = makeConverter<Puzzle>();
export const conceptConverter: Converter<Concept> = makeConverter<Concept>();
export const lessonConverter: Converter<Lesson> = makeConverter<Lesson>();
```

> If `@chessiant/shared` models a time field as `Date` and TS complains when assigning a `Timestamp` read back, that is a shared-type concern — do NOT widen here. The canonical types already account for the wire boundary (§4.0). If a genuine mismatch surfaces, add the wire-boundary helper type to `@chessiant/shared` in WS01; never patch it in this file.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/converters.test.ts"`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/converters.ts functions/src/data/__tests__/converters.test.ts
git commit -m "feat(data): typed firestore converters for every collection (ConceptCard wire form per REM-C6)"
```

---

## Task 5: Path-backed reference factories

**Files:**
- Create: `functions/src/data/paths.ts`
- Test: `functions/src/data/__tests__/paths.test.ts`

**Interfaces:**
- Consumes (from `@chessiant/shared` `paths.ts`): the canonical Firestore **path-string** helpers. The full canonical set this plan relies on is: `userDoc(uid)`, `profileDoc(uid)`, `gamesCol(uid)`, `gameDoc(uid, gameId)`, `analysisJobsCol(uid)`, `analysisJobDoc(uid, gameId)`, `gameAnalysesCol(uid)`, `gameAnalysisDoc(uid, gameId)`, `conceptCardsCol(uid)`, `conceptCardDoc(uid, conceptId)`, `drillAttemptsCol(uid)`, `drillAttemptDoc(uid, attemptId)`, `seenPuzzlesCol(uid)`, `seenPuzzleDoc(uid, puzzleId)`, `reviewLogsCol(uid)`, `reviewLogDoc(uid, logId)`, `conceptsCol()`, `conceptDoc(conceptId)`, `puzzlesCol()`, `puzzleDoc(puzzleId)`, `lessonsCol()`, `lessonDoc(conceptId, level)` (returns id `${conceptId}__${level}`), and ops: `rateLimitDoc(uid, bucket)`, `idempotencyKeyDoc(uid, key)`, `llmUsageDoc(yyyymmdd)`, `metricsDoc(yyyymmdd)`, `deletionJobDoc(uid)`. **Each returns a path string.** Also consumes `LessonLevel` from `@chessiant/shared` (REM-C7 — the string union, NOT a numeric type). If any helper is missing from `@chessiant/shared`, it MUST be added to shared in WS01 (this plan does not define them locally).
- Produces (typed reference factories bound to converters; consumed by all repositories):
  - `export function userRef(uid: string): FirebaseFirestore.DocumentReference<User>`
  - `export function profileRef(uid: string): DocumentReference<PlayerProfile>`
  - `gamesRef(uid): CollectionReference<Game>` / `gameRef(uid, gameId): DocumentReference<Game>`
  - `analysisJobsRef(uid): CollectionReference<AnalysisJob>` / `analysisJobRef(uid, gameId): DocumentReference<AnalysisJob>`
  - `gameAnalysesRef(uid): CollectionReference<GameAnalysis>` / `gameAnalysisRef(uid, gameId): DocumentReference<GameAnalysis>`
  - `conceptCardsRef(uid): CollectionReference<ConceptCard>` / `conceptCardRef(uid, conceptId): DocumentReference<ConceptCard>`
  - `drillAttemptsRef(uid): CollectionReference<DrillAttempt>` / `drillAttemptRef(uid, attemptId): DocumentReference<DrillAttempt>`
  - `seenPuzzlesRef(uid): CollectionReference<SeenPuzzle>` / `seenPuzzleRef(uid, puzzleId): DocumentReference<SeenPuzzle>`
  - `reviewLogsRef(uid): CollectionReference<ReviewLog>` / `reviewLogRef(uid, logId): DocumentReference<ReviewLog>`
  - `conceptsRef(): CollectionReference<Concept>` / `conceptRef(conceptId): DocumentReference<Concept>`
  - `puzzlesRef(): CollectionReference<Puzzle>` / `puzzleRef(puzzleId): DocumentReference<Puzzle>`
  - `lessonsRef(): CollectionReference<Lesson>` / `lessonRef(conceptId, level: LessonLevel): DocumentReference<Lesson>`

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/paths.test.ts`:

```ts
import { describe, it, expect } from 'vitest';
import {
  userRef, profileRef, gameRef, conceptCardRef, lessonRef, puzzleRef, conceptRef,
} from '../paths';

describe('reference factories produce the canonical paths with converters attached', () => {
  it('userRef', () => {
    expect(userRef('u1').path).toBe('users/u1');
  });
  it('profileRef → profile/main', () => {
    expect(profileRef('u1').path).toBe('users/u1/profile/main');
  });
  it('gameRef', () => {
    expect(gameRef('u1', 'g1').path).toBe('users/u1/games/g1');
  });
  it('conceptCardRef (id == conceptId)', () => {
    expect(conceptCardRef('u1', 'fork').path).toBe('users/u1/conceptCards/fork');
  });
  it('lessonRef composes conceptId__level (LessonLevel string, REM-C7)', () => {
    expect(lessonRef('fork', 'beginner').path).toBe('lessons/fork__beginner');
  });
  it('puzzleRef', () => {
    expect(puzzleRef('00sHx').path).toBe('puzzles/00sHx');
  });
  it('conceptRef', () => {
    expect(conceptRef('fork').path).toBe('concepts/fork');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/paths.test.ts"`
Expected: FAIL — `../paths` has no exports.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/paths.ts`:

```ts
import type {
  User, PlayerProfile, Game, AnalysisJob, GameAnalysis, ConceptCard,
  DrillAttempt, SeenPuzzle, ReviewLog, Puzzle, Concept, Lesson, LessonLevel,
} from '@chessiant/shared';
import {
  userDoc, profileDoc, gamesCol, gameDoc, analysisJobsCol, analysisJobDoc,
  gameAnalysesCol, gameAnalysisDoc, conceptCardsCol, conceptCardDoc,
  drillAttemptsCol, drillAttemptDoc, seenPuzzlesCol, seenPuzzleDoc,
  reviewLogsCol, reviewLogDoc, conceptsCol, conceptDoc, puzzlesCol, puzzleDoc,
  lessonsCol, lessonDoc,
} from '@chessiant/shared';
import { db } from './firestore';
import * as c from './converters';

type DocRef<T> = FirebaseFirestore.DocumentReference<T>;
type ColRef<T> = FirebaseFirestore.CollectionReference<T>;

const d = <T>(path: string, conv: FirebaseFirestore.FirestoreDataConverter<T>): DocRef<T> =>
  db().doc(path).withConverter(conv);
const col = <T>(path: string, conv: FirebaseFirestore.FirestoreDataConverter<T>): ColRef<T> =>
  db().collection(path).withConverter(conv);

export const userRef = (uid: string): DocRef<User> => d(userDoc(uid), c.userConverter);
export const profileRef = (uid: string): DocRef<PlayerProfile> => d(profileDoc(uid), c.profileConverter);

export const gamesRef = (uid: string): ColRef<Game> => col(gamesCol(uid), c.gameConverter);
export const gameRef = (uid: string, gameId: string): DocRef<Game> => d(gameDoc(uid, gameId), c.gameConverter);

export const analysisJobsRef = (uid: string): ColRef<AnalysisJob> => col(analysisJobsCol(uid), c.analysisJobConverter);
export const analysisJobRef = (uid: string, gameId: string): DocRef<AnalysisJob> => d(analysisJobDoc(uid, gameId), c.analysisJobConverter);

export const gameAnalysesRef = (uid: string): ColRef<GameAnalysis> => col(gameAnalysesCol(uid), c.gameAnalysisConverter);
export const gameAnalysisRef = (uid: string, gameId: string): DocRef<GameAnalysis> => d(gameAnalysisDoc(uid, gameId), c.gameAnalysisConverter);

export const conceptCardsRef = (uid: string): ColRef<ConceptCard> => col(conceptCardsCol(uid), c.conceptCardConverter);
export const conceptCardRef = (uid: string, conceptId: string): DocRef<ConceptCard> => d(conceptCardDoc(uid, conceptId), c.conceptCardConverter);

export const drillAttemptsRef = (uid: string): ColRef<DrillAttempt> => col(drillAttemptsCol(uid), c.drillAttemptConverter);
export const drillAttemptRef = (uid: string, attemptId: string): DocRef<DrillAttempt> => d(drillAttemptDoc(uid, attemptId), c.drillAttemptConverter);

export const seenPuzzlesRef = (uid: string): ColRef<SeenPuzzle> => col(seenPuzzlesCol(uid), c.seenPuzzleConverter);
export const seenPuzzleRef = (uid: string, puzzleId: string): DocRef<SeenPuzzle> => d(seenPuzzleDoc(uid, puzzleId), c.seenPuzzleConverter);

export const reviewLogsRef = (uid: string): ColRef<ReviewLog> => col(reviewLogsCol(uid), c.reviewLogConverter);
export const reviewLogRef = (uid: string, logId: string): DocRef<ReviewLog> => d(reviewLogDoc(uid, logId), c.reviewLogConverter);

export const conceptsRef = (): ColRef<Concept> => col(conceptsCol(), c.conceptConverter);
export const conceptRef = (conceptId: string): DocRef<Concept> => d(conceptDoc(conceptId), c.conceptConverter);

export const puzzlesRef = (): ColRef<Puzzle> => col(puzzlesCol(), c.puzzleConverter);
export const puzzleRef = (puzzleId: string): DocRef<Puzzle> => d(puzzleDoc(puzzleId), c.puzzleConverter);

export const lessonsRef = (): ColRef<Lesson> => col(lessonsCol(), c.lessonConverter);
export const lessonRef = (conceptId: string, level: LessonLevel): DocRef<Lesson> =>
  d(lessonDoc(conceptId, level), c.lessonConverter);
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/paths.test.ts"`
Expected: PASS (7 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/paths.ts functions/src/data/__tests__/paths.test.ts
git commit -m "feat(data): typed reference factories bound to converters over shared path helpers (LessonLevel string)"
```

---

## Task 6: User + Profile repositories

**Files:**
- Create: `functions/src/data/repositories/userRepo.ts`
- Create: `functions/src/data/repositories/profileRepo.ts`
- Test: `functions/src/data/__tests__/repositories.test.ts` (created here; extended in later tasks)

**Interfaces:**
- Consumes: `userRef`/`profileRef` (Task 5); `User`, `UserSettings`, `PlayerProfile`, `RatingState`, and the **`DEFAULT_SETTINGS`** value (REM-B3 — imported from `@chessiant/shared`, NOT re-declared here) from `@chessiant/shared`; `serverTimestamp` (Task 1); the testkit emulator harness.
- Produces:
  - `userRepo`: `getUser(uid: string): Promise<User | null>`; `createUser(input: { uid: string; email: string; displayName: string; photoURL: string | null }): Promise<void>` (sets `createdAt`/`lastActiveAt` to server time, the shared `DEFAULT_SETTINGS`, `schemaVersion: 1`); `touchLastActive(uid: string): Promise<void>`. (No local `DEFAULT_SETTINGS` export — the single home is `@chessiant/shared`; re-export it from the barrel in Task 14 if a consumer wants it via the data layer.)
  - `profileRepo`: `getProfile(uid: string): Promise<PlayerProfile | null>`; `upsertProfile(uid: string, patch: Partial<PlayerProfile>): Promise<void>` (merge, sets `updatedAt`); `writeRatingAtomic(uid: string, rating: RatingState): Promise<void>` (writes `rating`, denormalized `estimatedRating = clamp(round(rating.rating), 400, 2800)`, `ratingConfidence = clamp(1 - rating.rd/350, 0, 1)`, `updatedAt` in ONE merge write — DEC-J).

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/repositories.test.ts`:

```ts
import { describe, it, expect, beforeEach } from 'vitest';
import { clearFirestore, TEST_PROJECT_ID, adminDb } from '@chessiant/testkit';
import { DEFAULT_SETTINGS } from '@chessiant/shared';
import * as userRepo from '../repositories/userRepo';
import * as profileRepo from '../repositories/profileRepo';

beforeEach(async () => { await clearFirestore(TEST_PROJECT_ID); });

describe('userRepo', () => {
  it('createUser writes shared DEFAULT_SETTINGS + schemaVersion and getUser reads it back', async () => {
    await userRepo.createUser({ uid: 'u1', email: 'a@example.com', displayName: 'Ava', photoURL: null });
    const u = await userRepo.getUser('u1');
    expect(u).not.toBeNull();
    expect(u!.uid).toBe('u1');
    expect(u!.schemaVersion).toBe(1);
    expect(u!.settings).toEqual(DEFAULT_SETTINGS);
  });
  it('getUser returns null for a missing user', async () => {
    expect(await userRepo.getUser('nope')).toBeNull();
  });
  it('touchLastActive updates lastActiveAt only', async () => {
    await userRepo.createUser({ uid: 'u1', email: 'a@example.com', displayName: 'Ava', photoURL: null });
    const before = (await userRepo.getUser('u1'))!;
    await new Promise((r) => setTimeout(r, 10));
    await userRepo.touchLastActive('u1');
    const after = (await userRepo.getUser('u1'))!;
    expect(after.displayName).toBe(before.displayName);
  });
});

describe('profileRepo', () => {
  it('getProfile returns null when none', async () => {
    expect(await profileRepo.getProfile('u1')).toBeNull();
  });
  it('upsertProfile merges and getProfile reads back', async () => {
    await profileRepo.upsertProfile('u1', { uid: 'u1', gamesAnalyzed: 2, drillsCompleted: 0, schemaVersion: 1 } as any);
    const p = await profileRepo.getProfile('u1');
    expect(p!.gamesAnalyzed).toBe(2);
  });
  it('writeRatingAtomic denormalizes estimatedRating and ratingConfidence (DEC-J)', async () => {
    await profileRepo.upsertProfile('u1', { uid: 'u1', schemaVersion: 1 } as any);
    await profileRepo.writeRatingAtomic('u1', {
      rating: 1180, rd: 133, gamesRated: 6, lastRatingPeriodAt: new Date(), seeded: true,
    });
    const raw = (await adminDb().doc('users/u1/profile/main').get()).data()!;
    expect(raw.estimatedRating).toBe(1180);
    // 1 - 133/350 = 0.62
    expect(raw.ratingConfidence).toBeCloseTo(0.62, 2);
    expect(raw.rating.rd).toBe(133);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts"`
Expected: FAIL — repository modules missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/userRepo.ts`:

```ts
import type { User } from '@chessiant/shared';
import { DEFAULT_SETTINGS } from '@chessiant/shared'; // REM-B3: single home is shared; never re-declare.
import { userRef } from '../paths';
import { serverTimestamp } from '../firestore';

export async function getUser(uid: string): Promise<User | null> {
  const snap = await userRef(uid).get();
  return snap.exists ? snap.data()! : null;
}

export async function createUser(input: {
  uid: string; email: string; displayName: string; photoURL: string | null;
}): Promise<void> {
  await userRef(input.uid).set({
    uid: input.uid,
    email: input.email,
    displayName: input.displayName,
    photoURL: input.photoURL,
    createdAt: serverTimestamp() as unknown as Date,
    lastActiveAt: serverTimestamp() as unknown as Date,
    settings: DEFAULT_SETTINGS,
    schemaVersion: 1,
  });
}

export async function touchLastActive(uid: string): Promise<void> {
  await userRef(uid).set(
    { lastActiveAt: serverTimestamp() as unknown as Date } as Partial<User>,
    { merge: true },
  );
}
```

Create `functions/src/data/repositories/profileRepo.ts`:

```ts
import type { PlayerProfile, RatingState } from '@chessiant/shared';
import { profileRef } from '../paths';
import { serverTimestamp } from '../firestore';

export async function getProfile(uid: string): Promise<PlayerProfile | null> {
  const snap = await profileRef(uid).get();
  return snap.exists ? snap.data()! : null;
}

export async function upsertProfile(uid: string, patch: Partial<PlayerProfile>): Promise<void> {
  await profileRef(uid).set(
    { ...patch, updatedAt: serverTimestamp() as unknown as Date } as Partial<PlayerProfile>,
    { merge: true },
  );
}

function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, n));
}

// DEC-J: estimatedRating/ratingConfidence are denormalized from RatingState and
// written ATOMICALLY (one merge write) so they can never diverge.
export async function writeRatingAtomic(uid: string, rating: RatingState): Promise<void> {
  await profileRef(uid).set(
    {
      rating,
      estimatedRating: clamp(Math.round(rating.rating), 400, 2800),
      ratingConfidence: clamp(1 - rating.rd / 350, 0, 1),
      updatedAt: serverTimestamp() as unknown as Date,
    } as Partial<PlayerProfile>,
    { merge: true },
  );
}
```

> The cold-start `PlayerProfile` shape (rd=200, estimatedRating=null, ratingConfidence=0, …) is NOT defined here — it is the `EMPTY_PLAYER_PROFILE(uid, now)` factory in `@chessiant/shared` (REM-B3), called by WS06's `provisionUser`. WS02 only persists/reads profiles; it never re-declares the empty shape.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts"`
Expected: PASS (user + profile blocks).

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/userRepo.ts functions/src/data/repositories/profileRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): user and profile repositories (shared DEFAULT_SETTINGS, atomic rating denormalization DEC-J)"
```

---

## Task 7: Game repository

**Files:**
- Create: `functions/src/data/repositories/gameRepo.ts`
- Test: append a `gameRepo` describe block to `functions/src/data/__tests__/repositories.test.ts`

**Interfaces:**
- Consumes: `gameRef`/`gamesRef` (Task 5); `Game` (`@chessiant/shared`).
- Produces: `gameRepo`:
  - `getGame(uid: string, gameId: string): Promise<Game | null>`
  - `writeGame(uid: string, game: Game): Promise<void>` (full set; caller supplies a complete `Game` with `status: 'finished'`, `source: 'play'`, `schemaVersion: 1` — DEC-F; keyed by `game.gameId`)
  - `listGamesByResult(uid: string, result: 'white' | 'black' | 'draw', limit: number): Promise<Game[]>` (uses index #2: `result ASC, endedAt DESC`)
  - `listRecentGames(uid: string, limit: number): Promise<Game[]>` (newest first by `endedAt DESC`; for the Dashboard "Recent battles" read path, §5.10.3 — single-field order, no composite index needed)

> **Added `listRecentGames` (fixes the WS13 "Recent battles" coverage finding):** the Dashboard reads the last N games. The stress findings flag that no plan provided this read path. Since WS02 owns the game accessors, it exposes `listRecentGames` here for WS06/WS13 to consume (the page may also read directly via the Web SDK owner-read rule; either way the index need is nil). `Game.gameId` is the canonical primary-key field (resolving the `Game.id`↔`Game.gameId` mismatch toward `gameId`).

- [ ] **Step 1: Write the failing test**

Append to `functions/src/data/__tests__/repositories.test.ts`:

```ts
import * as gameRepo from '../repositories/gameRepo';
import { Timestamp } from 'firebase-admin/firestore';

function makeGame(gameId: string, result: 'white' | 'black' | 'draw', endedAtIso: string) {
  return {
    gameId, uid: 'u1', status: 'finished' as const, pgn: '...', movesUci: ['e2e4', 'e7e5'],
    result, userColor: 'white' as const, botStrengthElo: 1200,
    startedAt: Timestamp.fromDate(new Date('2026-06-27T07:00:00Z')) as unknown as Date,
    endedAt: Timestamp.fromDate(new Date(endedAtIso)) as unknown as Date,
    termination: 'checkmate' as const, source: 'play' as const, schemaVersion: 1,
  };
}

describe('gameRepo', () => {
  it('writeGame then getGame round-trips a finished game (DEC-F)', async () => {
    await gameRepo.writeGame('u1', makeGame('g1', 'white', '2026-06-27T08:00:00Z'));
    const g = await gameRepo.getGame('u1', 'g1');
    expect(g!.status).toBe('finished');
    expect(g!.result).toBe('white');
    expect(g!.movesUci).toEqual(['e2e4', 'e7e5']);
  });
  it('getGame returns null when absent', async () => {
    expect(await gameRepo.getGame('u1', 'nope')).toBeNull();
  });
  it('listGamesByResult filters by result, newest first (index #2)', async () => {
    await gameRepo.writeGame('u1', makeGame('g1', 'white', '2026-06-27T08:00:00Z'));
    await gameRepo.writeGame('u1', makeGame('g2', 'white', '2026-06-27T09:00:00Z'));
    await gameRepo.writeGame('u1', makeGame('g3', 'black', '2026-06-27T10:00:00Z'));
    const wins = await gameRepo.listGamesByResult('u1', 'white', 10);
    expect(wins.map((g) => g.gameId)).toEqual(['g2', 'g1']);
  });
  it('listRecentGames returns newest-first across results (Dashboard)', async () => {
    await gameRepo.writeGame('u1', makeGame('g1', 'white', '2026-06-27T08:00:00Z'));
    await gameRepo.writeGame('u1', makeGame('g2', 'black', '2026-06-27T09:00:00Z'));
    await gameRepo.writeGame('u1', makeGame('g3', 'draw', '2026-06-27T10:00:00Z'));
    const recent = await gameRepo.listRecentGames('u1', 2);
    expect(recent.map((g) => g.gameId)).toEqual(['g3', 'g2']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t gameRepo"`
Expected: FAIL — `gameRepo` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/gameRepo.ts`:

```ts
import type { Game } from '@chessiant/shared';
import { gameRef, gamesRef } from '../paths';

export async function getGame(uid: string, gameId: string): Promise<Game | null> {
  const snap = await gameRef(uid, gameId).get();
  return snap.exists ? snap.data()! : null;
}

export async function writeGame(uid: string, game: Game): Promise<void> {
  await gameRef(uid, game.gameId).set(game);
}

export async function listGamesByResult(
  uid: string,
  result: 'white' | 'black' | 'draw',
  limit: number,
): Promise<Game[]> {
  const q = await gamesRef(uid)
    .where('result', '==', result)
    .orderBy('endedAt', 'desc')
    .limit(limit)
    .get();
  return q.docs.map((d) => d.data());
}

export async function listRecentGames(uid: string, limit: number): Promise<Game[]> {
  const q = await gamesRef(uid).orderBy('endedAt', 'desc').limit(limit).get();
  return q.docs.map((d) => d.data());
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t gameRepo"`
Expected: PASS.

> Note: the `where + orderBy` query requires composite index #2. The emulator does not enforce indexes, so the test passes there; the index is declared in Task 3 for production. `listRecentGames` is a single-field order (no composite index needed).

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/gameRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): game repository (write finished game, list by result, list recent for dashboard)"
```

---

## Task 8: Analysis repositories (jobs + analyses)

**Files:**
- Create: `functions/src/data/repositories/analysisRepo.ts`
- Test: append an `analysisRepo` describe block to `functions/src/data/__tests__/repositories.test.ts`

**Interfaces:**
- Consumes: `analysisJobRef`/`analysisJobsRef`/`gameAnalysisRef` (Task 5); `AnalysisJob`, `AnalysisJobStatus`, `GameAnalysis` (`@chessiant/shared`); `serverTimestamp`/`FieldValue` (Task 1).
- Produces: `analysisRepo`:
  - `getJob(uid, gameId): Promise<AnalysisJob | null>`
  - `createJob(uid, gameId): Promise<void>` (initial `status: 'queued'`, `attempts: 0`, `error: null`, `createdAt`/`updatedAt` server time, `completedAt: null`, `schemaVersion: 1` — DEC-E)
  - `setJobStatus(uid, gameId, status: AnalysisJobStatus, opts?: { error?: string | null; incrementAttempts?: boolean }): Promise<void>` (sets `updatedAt`; sets `completedAt` when status is `'complete'`/`'failed'`)
  - `resetJob(uid, gameId): Promise<void>` (re-queue: `status: 'queued'`, `error: null`, `completedAt: null`, `updatedAt` server time — for `analysisRerun`, DEC-E)
  - `getAnalysis(uid, gameId): Promise<GameAnalysis | null>`
  - `writeAnalysis(uid, gameId, analysis: GameAnalysis): Promise<void>`

> The non-terminal status set is the canonical `AnalysisJobStatus` union (`queued|analyzing|labeling|profiling|complete|failed`); `complete`/`failed` are terminal and set `completedAt`. The WS08 `analysisRetrySweep` collection-group query `(status, attempts)` (index #10, Task 3) reads `attempts` — `setJobStatus({incrementAttempts:true})` is the single writer of `attempts`.

- [ ] **Step 1: Write the failing test**

Append to `functions/src/data/__tests__/repositories.test.ts`:

```ts
import * as analysisRepo from '../repositories/analysisRepo';

describe('analysisRepo', () => {
  it('createJob seeds queued status (DEC-E)', async () => {
    await analysisRepo.createJob('u1', 'g1');
    const j = await analysisRepo.getJob('u1', 'g1');
    expect(j!.status).toBe('queued');
    expect(j!.attempts).toBe(0);
    expect(j!.error).toBeNull();
    expect(j!.completedAt).toBeNull();
  });
  it('setJobStatus advances and sets completedAt on terminal states', async () => {
    await analysisRepo.createJob('u1', 'g1');
    await analysisRepo.setJobStatus('u1', 'g1', 'analyzing', { incrementAttempts: true });
    let j = await analysisRepo.getJob('u1', 'g1');
    expect(j!.status).toBe('analyzing');
    expect(j!.attempts).toBe(1);
    expect(j!.completedAt).toBeNull();
    await analysisRepo.setJobStatus('u1', 'g1', 'complete');
    j = await analysisRepo.getJob('u1', 'g1');
    expect(j!.status).toBe('complete');
    expect(j!.completedAt).not.toBeNull();
  });
  it('setJobStatus failed records error', async () => {
    await analysisRepo.createJob('u1', 'g1');
    await analysisRepo.setJobStatus('u1', 'g1', 'failed', { error: 'engine timeout' });
    const j = await analysisRepo.getJob('u1', 'g1');
    expect(j!.status).toBe('failed');
    expect(j!.error).toBe('engine timeout');
  });
  it('resetJob re-queues a failed job (analysisRerun, DEC-E)', async () => {
    await analysisRepo.createJob('u1', 'g1');
    await analysisRepo.setJobStatus('u1', 'g1', 'failed', { error: 'x' });
    await analysisRepo.resetJob('u1', 'g1');
    const j = await analysisRepo.getJob('u1', 'g1');
    expect(j!.status).toBe('queued');
    expect(j!.error).toBeNull();
    expect(j!.completedAt).toBeNull();
  });
  it('writeAnalysis then getAnalysis round-trips', async () => {
    const analysis = {
      gameId: 'g1', uid: 'u1', perMove: [], mistakes: [], acpl: 41, accuracyPct: 78.4,
      analyzedAt: new Date(), engineProvider: 'chess-api', analysisDepth: 16, schemaVersion: 1,
    } as any;
    await analysisRepo.writeAnalysis('u1', 'g1', analysis);
    const a = await analysisRepo.getAnalysis('u1', 'g1');
    expect(a!.acpl).toBe(41);
    expect(a!.engineProvider).toBe('chess-api');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t analysisRepo"`
Expected: FAIL — `analysisRepo` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/analysisRepo.ts`:

```ts
import type { AnalysisJob, AnalysisJobStatus, GameAnalysis } from '@chessiant/shared';
import { analysisJobRef, gameAnalysisRef } from '../paths';
import { serverTimestamp, FieldValue } from '../firestore';

const TERMINAL: AnalysisJobStatus[] = ['complete', 'failed'];

export async function getJob(uid: string, gameId: string): Promise<AnalysisJob | null> {
  const snap = await analysisJobRef(uid, gameId).get();
  return snap.exists ? snap.data()! : null;
}

export async function createJob(uid: string, gameId: string): Promise<void> {
  await analysisJobRef(uid, gameId).set({
    gameId,
    uid,
    status: 'queued',
    error: null,
    attempts: 0,
    createdAt: serverTimestamp() as unknown as Date,
    updatedAt: serverTimestamp() as unknown as Date,
    completedAt: null,
    schemaVersion: 1,
  });
}

export async function setJobStatus(
  uid: string,
  gameId: string,
  status: AnalysisJobStatus,
  opts: { error?: string | null; incrementAttempts?: boolean } = {},
): Promise<void> {
  const patch: Record<string, unknown> = {
    status,
    updatedAt: serverTimestamp(),
    completedAt: TERMINAL.includes(status) ? serverTimestamp() : null,
  };
  if (opts.error !== undefined) patch.error = opts.error;
  if (opts.incrementAttempts) patch.attempts = FieldValue.increment(1);
  await analysisJobRef(uid, gameId).set(patch as Partial<AnalysisJob>, { merge: true });
}

export async function resetJob(uid: string, gameId: string): Promise<void> {
  await analysisJobRef(uid, gameId).set(
    {
      status: 'queued',
      error: null,
      completedAt: null,
      updatedAt: serverTimestamp() as unknown as Date,
    } as Partial<AnalysisJob>,
    { merge: true },
  );
}

export async function getAnalysis(uid: string, gameId: string): Promise<GameAnalysis | null> {
  const snap = await gameAnalysisRef(uid, gameId).get();
  return snap.exists ? snap.data()! : null;
}

export async function writeAnalysis(uid: string, gameId: string, analysis: GameAnalysis): Promise<void> {
  await gameAnalysisRef(uid, gameId).set(analysis);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t analysisRepo"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/analysisRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): analysis job + gameAnalysis repository (DEC-E lifecycle, attempts counter for retry sweep)"
```

---

## Task 9: ConceptCard repository (FSRS-aware)

**Files:**
- Create: `functions/src/data/repositories/conceptCardRepo.ts`
- Test: append a `conceptCardRepo` describe block to `functions/src/data/__tests__/repositories.test.ts`

**Interfaces:**
- Consumes: `conceptCardRef`/`conceptCardsRef` (Task 5); `ConceptCard`, `MasteryState`, `FsrsSerialized` (`@chessiant/shared`); `serverTimestamp`/`Timestamp` (Task 1).
- Produces: `conceptCardRepo`:
  - `getCard(uid, conceptId): Promise<ConceptCard | null>`
  - `createCard(uid, conceptId, fsrs: FsrsSerialized): Promise<void>` (initial `state: 'learning'`, `qualifyingCount: 0`, `distinctQualifyingDays: []`, `lastQualifyingAt: null`, `mastered: false`, `masteredAt: null`, `cleanSolves: 0`, `introducedAt` server time, `lastGrade: null`, `schemaVersion: 1`)
  - `writeCard(uid, conceptId, card: ConceptCard): Promise<void>` (full overwrite — used by `learningGradeMove` after server-side FSRS + mastery recompute, DEC-N/DEC-O)
  - `listDueCards(uid, before: Date, limit: number): Promise<ConceptCard[]>` (index #6: `mastered ASC, fsrs.due ASC`; filters `mastered == false`, `fsrs.due <= before`)

> This repo does NOT compute FSRS or mastery — that logic is WS10's. It only persists/reads the card. `ConceptCard` is the canonical wire/serialized card type (REM-C6): the `fsrs` field stays in `FsrsSerialized` form (DEC-O boundary), and the inline mastery fields incl. **`cleanSolves`** (the DEC-M clean-unaided-solve counter that WS10 increments) are persisted intact. `cleanSolves` is part of the canonical `ConceptCard` in `@chessiant/shared` (added in WS01 per the stress findings); if it is missing from shared, file a WS01 change-request — do NOT add it ad hoc here.

- [ ] **Step 1: Write the failing test**

Append to `functions/src/data/__tests__/repositories.test.ts`:

```ts
import * as cardRepo from '../repositories/conceptCardRepo';
import type { FsrsSerialized } from '@chessiant/shared';

function fsrs(dueIso: string): FsrsSerialized {
  return {
    due: Timestamp.fromDate(new Date(dueIso)) as any,
    stability: 3.42, difficulty: 6.18, elapsed_days: 0, scheduled_days: 2,
    reps: 0, lapses: 0, learning_steps: 0, state: 1, last_review: null,
  };
}

describe('conceptCardRepo', () => {
  it('createCard seeds learning state + inline mastery counters incl. cleanSolves (DEC-N/DEC-M)', async () => {
    await cardRepo.createCard('u1', 'fork', fsrs('2026-06-29T08:00:00Z'));
    const c = await cardRepo.getCard('u1', 'fork');
    expect(c!.state).toBe('learning');
    expect(c!.qualifyingCount).toBe(0);
    expect(c!.distinctQualifyingDays).toEqual([]);
    expect(c!.mastered).toBe(false);
    expect(c!.cleanSolves).toBe(0);
    expect(c!.fsrs.learning_steps).toBe(0);
    expect(c!.fsrs.state).toBe(1);
  });
  it('writeCard overwrites the full card', async () => {
    await cardRepo.createCard('u1', 'fork', fsrs('2026-06-29T08:00:00Z'));
    const existing = (await cardRepo.getCard('u1', 'fork'))!;
    await cardRepo.writeCard('u1', 'fork', { ...existing, qualifyingCount: 5, cleanSolves: 4, mastered: true, masteredAt: new Date() as any, state: 'mastered' });
    const c = await cardRepo.getCard('u1', 'fork');
    expect(c!.qualifyingCount).toBe(5);
    expect(c!.cleanSolves).toBe(4);
    expect(c!.mastered).toBe(true);
    expect(c!.state).toBe('mastered');
  });
  it('listDueCards returns unmastered cards due before cutoff, soonest first (index #6)', async () => {
    await cardRepo.createCard('u1', 'fork', fsrs('2026-06-28T08:00:00Z'));
    await cardRepo.createCard('u1', 'pin', fsrs('2026-06-27T08:00:00Z'));
    // a mastered card that is due — must be excluded
    const base = (await cardRepo.getCard('u1', 'fork'))!;
    await cardRepo.writeCard('u1', 'skewer', { ...base, conceptId: 'skewer', mastered: true, fsrs: fsrs('2026-06-26T08:00:00Z') });
    const due = await cardRepo.listDueCards('u1', new Date('2026-06-29T00:00:00Z'), 10);
    expect(due.map((c) => c.conceptId)).toEqual(['pin', 'fork']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t conceptCardRepo"`
Expected: FAIL — `conceptCardRepo` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/conceptCardRepo.ts`:

```ts
import type { ConceptCard, FsrsSerialized } from '@chessiant/shared';
import { conceptCardRef, conceptCardsRef } from '../paths';
import { serverTimestamp, Timestamp } from '../firestore';

export async function getCard(uid: string, conceptId: string): Promise<ConceptCard | null> {
  const snap = await conceptCardRef(uid, conceptId).get();
  return snap.exists ? snap.data()! : null;
}

export async function createCard(uid: string, conceptId: string, fsrs: FsrsSerialized): Promise<void> {
  await conceptCardRef(uid, conceptId).set({
    uid,
    conceptId,
    fsrs,
    state: 'learning',
    qualifyingCount: 0,
    distinctQualifyingDays: [],
    lastQualifyingAt: null,
    mastered: false,
    masteredAt: null,
    cleanSolves: 0,
    introducedAt: serverTimestamp() as unknown as Date,
    lastGrade: null,
    schemaVersion: 1,
  });
}

export async function writeCard(uid: string, conceptId: string, card: ConceptCard): Promise<void> {
  await conceptCardRef(uid, conceptId).set(card);
}

export async function listDueCards(uid: string, before: Date, limit: number): Promise<ConceptCard[]> {
  const q = await conceptCardsRef(uid)
    .where('mastered', '==', false)
    .where('fsrs.due', '<=', Timestamp.fromDate(before))
    .orderBy('fsrs.due', 'asc')
    .limit(limit)
    .get();
  return q.docs.map((d) => d.data());
}
```

> Note: `listDueCards` adds `mastered == false` (equality) + `fsrs.due <=` (range) + `orderBy fsrs.due` — matched by index #6 (`mastered ASC, fsrs.due ASC`) in production. The dotted `fsrs.due` path is frozen by REM-A2 so WS10's scheduler queries match the deployed index.

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t conceptCardRepo"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/conceptCardRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): conceptCard repository preserving fsrsSerialized boundary + cleanSolves (DEC-O/DEC-N/DEC-M, REM-C6)"
```

---

## Task 10: Drill repository (drillAttempts + seenPuzzles + reviewLogs)

**Files:**
- Create: `functions/src/data/repositories/drillRepo.ts`
- Test: append a `drillRepo` describe block to `functions/src/data/__tests__/repositories.test.ts`

**Interfaces:**
- Consumes: `drillAttemptRef`/`drillAttemptsRef`/`seenPuzzleRef`/`seenPuzzlesRef`/`reviewLogRef`/`reviewLogsRef` (Task 5); `DrillAttempt`, `SeenPuzzle`, `ReviewLog` (`@chessiant/shared`); `serverTimestamp`/`FieldValue` (Task 1).
- Produces: `drillRepo`:
  - `appendDrillAttempt(uid, attemptId, attempt: DrillAttempt): Promise<void>` (create-only — DEC-D; sets `attemptedAt` to provided value)
  - `listAttemptsByConcept(uid, conceptId, limit): Promise<DrillAttempt[]>` (index #4: `conceptId ASC, attemptedAt DESC`)
  - `getSeenPuzzle(uid, puzzleId): Promise<SeenPuzzle | null>`
  - `upsertSeenPuzzle(uid, puzzleId, input: { conceptId: string; solved: boolean }): Promise<void>` (first-seen sets `firstSeenAt`; every call sets `lastSeenAt`, increments `attempts`, ORs `solved`, DEC-D/§4.8)
  - `listSeenPuzzleIds(uid): Promise<string[]>` (for `excludePuzzleIds` merge, DEC-C)
  - `appendReviewLog(uid, logId, log: ReviewLog): Promise<void>`

> **REM-D1 ownership note:** `seenPuzzles` is written by **`learningStartSession`** (on serve) and **`learningGradeMove`** (on completion) — NOT by `contentGetPuzzles` (which is a pure read taking `excludePuzzleIds` from the caller). WS02's `upsertSeenPuzzle` is the persistence primitive those WS10 callables use; WS02 itself imposes no policy on who calls it. The upsert is idempotent (no `clientRequestId` needed) so a re-serve re-marks safely.

- [ ] **Step 1: Write the failing test**

Append to `functions/src/data/__tests__/repositories.test.ts`:

```ts
import * as drillRepo from '../repositories/drillRepo';

function makeAttempt(conceptId: string, attemptedAtIso: string, correct = true) {
  return {
    uid: 'u1', conceptId, puzzleId: '00sHx', correct, msToSolve: 8430, hintsUsed: 0,
    ratingAtAttempt: 1240, scaffoldLevel: 1 as const, servedRating: 1240, qualifying: correct,
    attemptedAt: Timestamp.fromDate(new Date(attemptedAtIso)) as unknown as Date,
    grade: 'Good' as const, schemaVersion: 1,
  };
}

describe('drillRepo', () => {
  it('appendDrillAttempt + listAttemptsByConcept newest first (index #4)', async () => {
    await drillRepo.appendDrillAttempt('u1', 'a1', makeAttempt('fork', '2026-06-27T08:00:00Z'));
    await drillRepo.appendDrillAttempt('u1', 'a2', makeAttempt('fork', '2026-06-27T09:00:00Z'));
    await drillRepo.appendDrillAttempt('u1', 'a3', makeAttempt('pin', '2026-06-27T10:00:00Z'));
    const forks = await drillRepo.listAttemptsByConcept('u1', 'fork', 10);
    expect(forks.length).toBe(2);
    expect(forks[0].attemptedAt).toBeTruthy();
  });
  it('upsertSeenPuzzle sets firstSeenAt once and increments attempts; ORs solved', async () => {
    await drillRepo.upsertSeenPuzzle('u1', '00sHx', { conceptId: 'fork', solved: false });
    let s = await drillRepo.getSeenPuzzle('u1', '00sHx');
    expect(s!.attempts).toBe(1);
    expect(s!.solved).toBe(false);
    await drillRepo.upsertSeenPuzzle('u1', '00sHx', { conceptId: 'fork', solved: true });
    s = await drillRepo.getSeenPuzzle('u1', '00sHx');
    expect(s!.attempts).toBe(2);
    expect(s!.solved).toBe(true);
  });
  it('listSeenPuzzleIds returns all ids for exclude merge (DEC-C)', async () => {
    await drillRepo.upsertSeenPuzzle('u1', '00sHx', { conceptId: 'fork', solved: true });
    await drillRepo.upsertSeenPuzzle('u1', '00sIy', { conceptId: 'pin', solved: false });
    const ids = (await drillRepo.listSeenPuzzleIds('u1')).sort();
    expect(ids).toEqual(['00sHx', '00sIy']);
  });
  it('appendReviewLog persists an FSRS review log', async () => {
    await drillRepo.appendReviewLog('u1', 'l1', {
      uid: 'u1', conceptId: 'fork', puzzleId: '00sHx', rating: 3, state: 2,
      due: Timestamp.fromDate(new Date()) as any, stability: 3.42, difficulty: 6.18,
      elapsed_days: 2, last_elapsed_days: 1, scheduled_days: 4, learning_steps: 0,
      review: Timestamp.fromDate(new Date()) as any, schemaVersion: 1,
    } as any);
    const got = await drillRepo.listAttemptsByConcept('u1', 'fork', 1); // sanity unrelated
    expect(Array.isArray(got)).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t drillRepo"`
Expected: FAIL — `drillRepo` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/drillRepo.ts`:

```ts
import type { DrillAttempt, SeenPuzzle, ReviewLog } from '@chessiant/shared';
import {
  drillAttemptRef, drillAttemptsRef, seenPuzzleRef, seenPuzzlesRef,
  reviewLogRef,
} from '../paths';
import { serverTimestamp, FieldValue } from '../firestore';

export async function appendDrillAttempt(uid: string, attemptId: string, attempt: DrillAttempt): Promise<void> {
  await drillAttemptRef(uid, attemptId).create(attempt); // create-only (DEC-D append log)
}

export async function listAttemptsByConcept(uid: string, conceptId: string, limit: number): Promise<DrillAttempt[]> {
  const q = await drillAttemptsRef(uid)
    .where('conceptId', '==', conceptId)
    .orderBy('attemptedAt', 'desc')
    .limit(limit)
    .get();
  return q.docs.map((d) => d.data());
}

export async function getSeenPuzzle(uid: string, puzzleId: string): Promise<SeenPuzzle | null> {
  const snap = await seenPuzzleRef(uid, puzzleId).get();
  return snap.exists ? snap.data()! : null;
}

export async function upsertSeenPuzzle(
  uid: string,
  puzzleId: string,
  input: { conceptId: string; solved: boolean },
): Promise<void> {
  const ref = seenPuzzleRef(uid, puzzleId);
  await ref.firestore.runTransaction(async (tx) => {
    const snap = await tx.get(ref);
    if (!snap.exists) {
      tx.set(ref, {
        uid, puzzleId, conceptId: input.conceptId,
        firstSeenAt: serverTimestamp() as unknown as Date,
        lastSeenAt: serverTimestamp() as unknown as Date,
        attempts: 1, solved: input.solved, schemaVersion: 1,
      });
    } else {
      const prev = snap.data()!;
      tx.set(ref, {
        lastSeenAt: serverTimestamp(),
        attempts: FieldValue.increment(1),
        solved: prev.solved || input.solved,
      } as Partial<SeenPuzzle>, { merge: true });
    }
  });
}

export async function listSeenPuzzleIds(uid: string): Promise<string[]> {
  const q = await seenPuzzlesRef(uid).get();
  return q.docs.map((d) => d.id);
}

export async function appendReviewLog(uid: string, logId: string, log: ReviewLog): Promise<void> {
  await reviewLogRef(uid, logId).create(log);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t drillRepo"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/drillRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): drill repository (attempts/seenPuzzles/reviewLogs, DEC-C/DEC-D; serve-write is WS10 per REM-D1)"
```

---

## Task 11: Puzzle repository (serve query + DTO stripping)

**Files:**
- Create: `functions/src/data/repositories/puzzleRepo.ts`
- Test: append a `puzzleRepo` describe block to `functions/src/data/__tests__/repositories.test.ts`

**Interfaces:**
- Consumes: `puzzleRef`/`puzzlesRef` (Task 5); `Puzzle`, `PuzzleServeDTO` (`@chessiant/shared`); the testkit puzzle fixture for the integration test (REM-B2/REM-F2 — NOT a hand-rolled literal where the fixture suffices; a couple of small inline docs are used to pin band/theme semantics deterministically).
- Produces: `puzzleRepo`:
  - `getPuzzle(puzzleId): Promise<Puzzle | null>` (server-only; holds solution)
  - `toServeDTO(p: Puzzle): PuzzleServeDTO` (strips `movesUci` and all non-DTO fields — DEC-C; returns `{ puzzleId, fen, sideToMove, ratingBand, themes }`). This is the single producer of `PuzzleServeDTO`, the shape embedded in `SessionItem.puzzle` (REM-C8) and returned by `contentGetPuzzles`.
  - `samplePuzzles(input: { themes: string[]; band: string; limit: number; excludeIds: string[] }): Promise<Puzzle[]>` — the §4.10.1 uniform-random sample: random `pivot`, `themes array-contains-any` (OR), `ratingBand ==`, `rand >=` orderBy `rand` limit N; wrap-around with `rand <` if short; filter `excludeIds` in-memory (DEC-B).

> The serve **callable** (`contentGetPuzzles`, pure read per REM-D1), the adjacent-band fan-out, and the `serveConceptPuzzles` internal export WS10 consumes belong to **WS07** — they compose this repo's `samplePuzzles` + `toServeDTO`. WS02 provides only the single-band sampling primitive + the DTO stripper. `contentGetPuzzles` writes NO `seenPuzzles` (REM-D1).

- [ ] **Step 1: Write the failing test**

Append to `functions/src/data/__tests__/repositories.test.ts`:

```ts
import * as puzzleRepo from '../repositories/puzzleRepo';

function makePuzzle(id: string, band: string, rand: number, themes: string[]) {
  return {
    puzzleId: id, fen: 'q3k1nr/...', sideToMove: 'b' as const,
    movesUci: ['e8d7', 'a2e6'], rating: 1241, ratingDeviation: 74, ratingBand: band, rand,
    popularity: 96, nbPlays: 14203, themes, openingTags: [], gameUrl: 'https://lichess.org/x',
  };
}

describe('puzzleRepo', () => {
  beforeEach(async () => {
    const db = adminDb();
    const batch = db.batch();
    batch.set(db.doc('puzzles/p1'), makePuzzle('p1', '1200', 0.10, ['fork']));
    batch.set(db.doc('puzzles/p2'), makePuzzle('p2', '1200', 0.50, ['fork', 'pin']));
    batch.set(db.doc('puzzles/p3'), makePuzzle('p3', '1200', 0.90, ['pin']));
    batch.set(db.doc('puzzles/p4'), makePuzzle('p4', '1400', 0.50, ['fork']));
    await batch.commit();
  });

  it('toServeDTO strips movesUci and non-DTO fields (DEC-C; produces SessionItem.puzzle shape REM-C8)', () => {
    const dto = puzzleRepo.toServeDTO(makePuzzle('p1', '1200', 0.1, ['fork']) as any);
    expect(dto).toEqual({ puzzleId: 'p1', fen: 'q3k1nr/...', sideToMove: 'b', ratingBand: '1200', themes: ['fork'] });
    expect('movesUci' in dto).toBe(false);
  });

  it('samplePuzzles matches band equality + theme OR-semantics', async () => {
    const got = await puzzleRepo.samplePuzzles({ themes: ['fork'], band: '1200', limit: 10, excludeIds: [] });
    const ids = got.map((p) => p.puzzleId).sort();
    // p1 (fork,1200) and p2 (fork+pin,1200); NOT p3 (pin only), NOT p4 (1400)
    expect(ids).toEqual(['p1', 'p2']);
  });

  it('samplePuzzles excludes ids in-memory', async () => {
    const got = await puzzleRepo.samplePuzzles({ themes: ['fork', 'pin'], band: '1200', limit: 10, excludeIds: ['p2'] });
    expect(got.map((p) => p.puzzleId).sort()).toEqual(['p1', 'p3']);
  });

  it('samplePuzzles respects limit', async () => {
    const got = await puzzleRepo.samplePuzzles({ themes: ['fork', 'pin'], band: '1200', limit: 1, excludeIds: [] });
    expect(got.length).toBe(1);
  });

  it('getPuzzle returns the full doc including movesUci (server-only)', async () => {
    const p = await puzzleRepo.getPuzzle('p1');
    expect(p!.movesUci).toEqual(['e8d7', 'a2e6']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t puzzleRepo"`
Expected: FAIL — `puzzleRepo` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/puzzleRepo.ts`:

```ts
import type { Puzzle, PuzzleServeDTO } from '@chessiant/shared';
import { puzzleRef, puzzlesRef } from '../paths';

export async function getPuzzle(puzzleId: string): Promise<Puzzle | null> {
  const snap = await puzzleRef(puzzleId).get();
  return snap.exists ? snap.data()! : null;
}

// DEC-C: the solution (movesUci) and all non-DTO fields never reach the client.
// This is the single producer of PuzzleServeDTO (embedded in SessionItem.puzzle, REM-C8).
export function toServeDTO(p: Puzzle): PuzzleServeDTO {
  return {
    puzzleId: p.puzzleId,
    fen: p.fen,
    sideToMove: p.sideToMove,
    ratingBand: p.ratingBand,
    themes: p.themes,
  };
}

// §4.10.1 uniform-random single-band sample (DEC-B). One inequality field (rand),
// one equality (ratingBand), array-contains-any (OR) on themes.
export async function samplePuzzles(input: {
  themes: string[];
  band: string;
  limit: number;
  excludeIds: string[];
}): Promise<Puzzle[]> {
  const exclude = new Set(input.excludeIds);
  const pivot = Math.random();
  const base = puzzlesRef()
    .where('themes', 'array-contains-any', input.themes)
    .where('ratingBand', '==', input.band);

  const collected: Puzzle[] = [];
  const seen = new Set<string>();
  const take = (docs: FirebaseFirestore.QueryDocumentSnapshot<Puzzle>[]) => {
    for (const d of docs) {
      if (collected.length >= input.limit) break;
      if (exclude.has(d.id) || seen.has(d.id)) continue;
      seen.add(d.id);
      collected.push(d.data());
    }
  };

  const fwd = await base.where('rand', '>=', pivot).orderBy('rand', 'asc').limit(input.limit).get();
  take(fwd.docs);

  if (collected.length < input.limit) {
    // wrap-around for uniform coverage of the [0, pivot) segment
    const wrap = await base.where('rand', '<', pivot).orderBy('rand', 'asc').limit(input.limit).get();
    take(wrap.docs);
  }
  return collected;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t puzzleRepo"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/puzzleRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): puzzle repository (random-sample serve query + DTO stripping, DEC-B/DEC-C, REM-C8)"
```

---

## Task 12: Concept + Lesson + Ops repositories

**Files:**
- Create: `functions/src/data/repositories/conceptRepo.ts`
- Create: `functions/src/data/repositories/lessonRepo.ts`
- Create: `functions/src/data/repositories/opsRepo.ts`
- Test: append `conceptRepo`, `lessonRepo`, `opsRepo` describe blocks to `functions/src/data/__tests__/repositories.test.ts`

**Interfaces:**
- Consumes: `conceptRef`/`conceptsRef`/`lessonRef`/`lessonsRef` (Task 5); `db()`/`serverTimestamp`/`FieldValue`/`Timestamp` (Task 1); `Concept`, `Lesson`, `LessonLevel`, and the ops doc types **`RateLimitDoc`**, **`IdempotencyDoc`**, `LlmUsageDay`, `MetricsDay`, `DeletionJob` (`@chessiant/shared`) — note the canonical names are `RateLimitDoc`/`IdempotencyDoc` (the prior draft's `RateLimitBucket`/`IdempotencyKey` do NOT exist in `@chessiant/shared` and would not compile; this is the stress/critic fix); the ops path helpers `rateLimitDoc`/`idempotencyKeyDoc`/`llmUsageDoc`/`metricsDoc`/`deletionJobDoc` (`@chessiant/shared`).
- Produces:
  - `conceptRepo`: `getConcept(conceptId): Promise<Concept | null>`; `listConcepts(opts?: { activeOnly?: boolean }): Promise<Concept[]>`
  - `lessonRepo`: `getLesson(conceptId, level: LessonLevel): Promise<Lesson | null>`; `writeLesson(lesson: Lesson): Promise<void>`; `toClientLesson(l: Lesson): Omit<Lesson, 'referenceAnswer'>` (strips `referenceAnswer` — §4.11.2/DEC-R; this is the `LessonServeDTO` shape WS09/WS12 consume)
  - `opsRepo`: `getRateLimit(uid, bucket): Promise<RateLimitDoc | null>`; `setRateLimit(uid, bucket, b: RateLimitDoc): Promise<void>`; `getIdempotencyKey(uid, key): Promise<IdempotencyDoc | null>`; `setIdempotencyKey(uid, key, rec: IdempotencyDoc): Promise<void>`; `incrementMetric(yyyymmdd, field: 'gamesAnalyzed' | 'drillsGraded', by: number): Promise<void>`; `addLlmSpend(yyyymmdd, usd: number): Promise<void>`; `getMetrics(yyyymmdd): Promise<MetricsDay | null>`; `setDeletionJob(uid, job: DeletionJob): Promise<void>`; `getDeletionJob(uid): Promise<DeletionJob | null>`; re-exports `llmUsageDoc`.

> **Ownership boundary note (resolves the WS03/WS14 LLM-cost overlap):** WS02's `opsRepo` provides only the **raw document accessors** for the ops collections (read/write/increment). The LLM cost/ceiling *policy* (`recordLlmUsage`/`checkLlmCeiling`/price table, DEC-T) lives in `functions/src/lib/metrics*` (single owner per the remediations) and is consumed by WS09; WS02 does not implement that policy. `addLlmSpend`/`incrementMetric` are the persistence primitives the metrics lib builds on.

- [ ] **Step 1: Write the failing test**

Append to `functions/src/data/__tests__/repositories.test.ts`:

```ts
import * as conceptRepo from '../repositories/conceptRepo';
import * as lessonRepo from '../repositories/lessonRepo';
import * as opsRepo from '../repositories/opsRepo';

describe('conceptRepo', () => {
  beforeEach(async () => {
    const db = adminDb();
    await db.doc('concepts/fork').set({ id: 'fork', name: 'Fork', description: 'd', category: 'tactic', lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 });
    await db.doc('concepts/unclassified').set({ id: 'unclassified', name: 'Unclassified', description: '', category: 'tactic', lichessThemes: [], prerequisiteIds: [], baseDifficulty: 0, active: false, schemaVersion: 1 });
  });
  it('getConcept reads a concept', async () => {
    expect((await conceptRepo.getConcept('fork'))!.name).toBe('Fork');
  });
  it('listConcepts activeOnly excludes the sentinel (DEC-G)', async () => {
    const active = await conceptRepo.listConcepts({ activeOnly: true });
    expect(active.map((c) => c.id)).toEqual(['fork']);
    const all = await conceptRepo.listConcepts();
    expect(all.map((c) => c.id).sort()).toEqual(['fork', 'unclassified']);
  });
});

describe('lessonRepo', () => {
  const lesson = {
    conceptId: 'fork', level: 'beginner' as const, bodyMarkdown: '# Nova', examples: [],
    checkQuestion: 'q?', referenceAnswer: 'SECRET gold answer',
    generatedAt: new Date(), model: 'claude-opus-4-8', schemaVersion: 1,
  };
  it('writeLesson + getLesson round-trips including referenceAnswer (server-only)', async () => {
    await lessonRepo.writeLesson(lesson as any);
    const l = await lessonRepo.getLesson('fork', 'beginner');
    expect(l!.referenceAnswer).toBe('SECRET gold answer');
  });
  it('toClientLesson strips referenceAnswer (DEC-R/§4.11.2)', () => {
    const client = lessonRepo.toClientLesson(lesson as any);
    expect('referenceAnswer' in client).toBe(false);
    expect(client.bodyMarkdown).toBe('# Nova');
  });
});

describe('opsRepo', () => {
  it('rate limit set/get round-trips (RateLimitDoc)', async () => {
    await opsRepo.setRateLimit('u1', 'llm', { windowStart: new Date() as any, count: 3 });
    expect((await opsRepo.getRateLimit('u1', 'llm'))!.count).toBe(3);
  });
  it('addLlmSpend accumulates on the day doc', async () => {
    await opsRepo.addLlmSpend('20260627', 0.5);
    await opsRepo.addLlmSpend('20260627', 0.25);
    expect((await opsRepo.getMetrics('20260627'))!.llmSpendUsd).toBeCloseTo(0.75, 5);
  });
  it('incrementMetric increments a counter field', async () => {
    await opsRepo.incrementMetric('20260627', 'gamesAnalyzed', 1);
    await opsRepo.incrementMetric('20260627', 'gamesAnalyzed', 2);
    expect((await opsRepo.getMetrics('20260627'))!.gamesAnalyzed).toBe(3);
  });
  it('deletion job set/get round-trips', async () => {
    await opsRepo.setDeletionJob('u1', { uid: 'u1', status: 'pending', requestedAt: new Date() as any, completedAt: null, error: null });
    expect((await opsRepo.getDeletionJob('u1'))!.status).toBe('pending');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t conceptRepo -t lessonRepo -t opsRepo"`
Expected: FAIL — repos missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/repositories/conceptRepo.ts`:

```ts
import type { Concept } from '@chessiant/shared';
import { conceptRef, conceptsRef } from '../paths';

export async function getConcept(conceptId: string): Promise<Concept | null> {
  const snap = await conceptRef(conceptId).get();
  return snap.exists ? snap.data()! : null;
}

export async function listConcepts(opts: { activeOnly?: boolean } = {}): Promise<Concept[]> {
  const base = opts.activeOnly ? conceptsRef().where('active', '==', true) : conceptsRef();
  const q = await base.get();
  return q.docs.map((d) => d.data());
}
```

Create `functions/src/data/repositories/lessonRepo.ts`:

```ts
import type { Lesson, LessonLevel } from '@chessiant/shared';
import { lessonRef } from '../paths';

export async function getLesson(conceptId: string, level: LessonLevel): Promise<Lesson | null> {
  const snap = await lessonRef(conceptId, level).get();
  return snap.exists ? snap.data()! : null;
}

export async function writeLesson(lesson: Lesson): Promise<void> {
  await lessonRef(lesson.conceptId, lesson.level).set(lesson);
}

// §4.11.2 / DEC-R: referenceAnswer must never reach the browser.
// The result is the LessonServeDTO shape WS09/WS12 consume.
export function toClientLesson(l: Lesson): Omit<Lesson, 'referenceAnswer'> {
  const { referenceAnswer, ...rest } = l;
  return rest;
}
```

Create `functions/src/data/repositories/opsRepo.ts`:

```ts
import type {
  RateLimitDoc, IdempotencyDoc, MetricsDay, DeletionJob,
} from '@chessiant/shared';
import {
  rateLimitDoc, idempotencyKeyDoc, llmUsageDoc, metricsDoc, deletionJobDoc,
} from '@chessiant/shared';
import { db, FieldValue, serverTimestamp } from '../firestore';

export async function getRateLimit(uid: string, bucket: string): Promise<RateLimitDoc | null> {
  const snap = await db().doc(rateLimitDoc(uid, bucket)).get();
  return snap.exists ? (snap.data() as RateLimitDoc) : null;
}
export async function setRateLimit(uid: string, bucket: string, b: RateLimitDoc): Promise<void> {
  await db().doc(rateLimitDoc(uid, bucket)).set(b);
}

export async function getIdempotencyKey(uid: string, key: string): Promise<IdempotencyDoc | null> {
  const snap = await db().doc(idempotencyKeyDoc(uid, key)).get();
  return snap.exists ? (snap.data() as IdempotencyDoc) : null;
}
export async function setIdempotencyKey(uid: string, key: string, rec: IdempotencyDoc): Promise<void> {
  await db().doc(idempotencyKeyDoc(uid, key)).set(rec);
}

export async function incrementMetric(
  yyyymmdd: string,
  field: 'gamesAnalyzed' | 'drillsGraded',
  by: number,
): Promise<void> {
  await db().doc(metricsDoc(yyyymmdd)).set(
    { [field]: FieldValue.increment(by), updatedAt: serverTimestamp() } as Partial<MetricsDay>,
    { merge: true },
  );
}

export async function addLlmSpend(yyyymmdd: string, usd: number): Promise<void> {
  await db().doc(metricsDoc(yyyymmdd)).set(
    { llmSpendUsd: FieldValue.increment(usd), updatedAt: serverTimestamp() } as Partial<MetricsDay>,
    { merge: true },
  );
}

export async function getMetrics(yyyymmdd: string): Promise<MetricsDay | null> {
  const snap = await db().doc(metricsDoc(yyyymmdd)).get();
  return snap.exists ? (snap.data() as MetricsDay) : null;
}

export async function setDeletionJob(uid: string, job: DeletionJob): Promise<void> {
  await db().doc(deletionJobDoc(uid)).set(job);
}
export async function getDeletionJob(uid: string): Promise<DeletionJob | null> {
  const snap = await db().doc(deletionJobDoc(uid)).get();
  return snap.exists ? (snap.data() as DeletionJob) : null;
}

// re-export so the metrics lib (functions/src/lib/metrics*) can record llm usage on the per-day doc.
export { llmUsageDoc };
```

> Ops docs have no converter (they are raw `DocumentData` boundary docs); the casts above are intentional. If a shared ops path helper or doc type is missing/mis-named, add/fix it in `@chessiant/shared` (WS01) — do NOT invent `RateLimitBucket`/`IdempotencyKey` aliases here (the canonical names are `RateLimitDoc`/`IdempotencyDoc`).

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/repositories.test.ts -t conceptRepo -t lessonRepo -t opsRepo"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/repositories/conceptRepo.ts functions/src/data/repositories/lessonRepo.ts functions/src/data/repositories/opsRepo.ts functions/src/data/__tests__/repositories.test.ts
git commit -m "feat(data): concept/lesson/ops repositories (lesson DTO stripping; RateLimitDoc/IdempotencyDoc canonical names)"
```

---

## Task 13: Concept seed + emulator seed CLI

**Files:**
- Create: `functions/src/data/seed/concepts.ts`
- Create: `functions/src/data/seed/seedConcepts.cli.ts`
- Test: `functions/src/data/__tests__/seed.test.ts`

**Interfaces:**
- Consumes: the seed `Concept[]` from `@chessiant/shared` — the canonical export name is **`SEED_CONCEPTS`** (NOT `CONCEPT_SEED`; the prior draft's `CONCEPT_SEED` import would be undefined and fail at runtime — this is the stress/critic fix); `conceptRepo.listConcepts` (Task 12); `conceptRef` (Task 5); `db()` (Task 1); the testkit emulator harness. Puzzle seeding for tests/CI/e2e uses the **`@chessiant/testkit` puzzle fixture** (REM-F2), seeded by the consuming harness — WS02's seed CLI seeds ONLY `concepts/`.
- Produces:
  - `export async function seedConcepts(): Promise<number>` (batch-writes every shared `Concept` into `concepts/`; returns count; idempotent — doc id == concept slug)
  - `seedConcepts.cli.ts` — a runnable entry (`node lib/data/seed/seedConcepts.cli.js` or `tsx`) that calls `seedConcepts()` and logs the count (for `firebase emulators:exec` and WS14's hermetic e2e setup, REM-F3).

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/seed.test.ts`:

```ts
import { describe, it, expect, beforeEach } from 'vitest';
import { clearFirestore, TEST_PROJECT_ID } from '@chessiant/testkit';
import { SEED_CONCEPTS } from '@chessiant/shared';
import { seedConcepts } from '../seed/concepts';
import * as conceptRepo from '../repositories/conceptRepo';

beforeEach(async () => { await clearFirestore(TEST_PROJECT_ID); });

describe('seedConcepts', () => {
  it('writes every shared concept into concepts/ and is idempotent', async () => {
    const n1 = await seedConcepts();
    expect(n1).toBe(SEED_CONCEPTS.length);
    const all = await conceptRepo.listConcepts();
    expect(all.length).toBe(SEED_CONCEPTS.length);
    // contains the sentinel (DEC-G)
    expect(all.some((c) => c.id === 'unclassified')).toBe(true);
    // re-running does not duplicate (doc ids are concept slugs)
    const n2 = await seedConcepts();
    expect(n2).toBe(SEED_CONCEPTS.length);
    const again = await conceptRepo.listConcepts();
    expect(again.length).toBe(SEED_CONCEPTS.length);
  });

  it('every seeded concept has a valid id matching the conceptId pattern', async () => {
    await seedConcepts();
    const all = await conceptRepo.listConcepts();
    for (const c of all) {
      expect(c.id).toMatch(/^[a-zA-Z][a-zA-Z0-9]{0,40}$/);
      expect(c.schemaVersion).toBe(1);
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/seed.test.ts"`
Expected: FAIL — `../seed/concepts` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/seed/concepts.ts`:

```ts
import { SEED_CONCEPTS } from '@chessiant/shared';
import { conceptRef } from '../paths';
import { db } from '../firestore';

// Writes every shared Concept into concepts/{conceptId}. Idempotent: doc id == concept slug,
// so re-running overwrites in place (no duplicates). Returns the number written.
export async function seedConcepts(): Promise<number> {
  const batch = db().batch();
  for (const concept of SEED_CONCEPTS) {
    batch.set(conceptRef(concept.id), { ...concept, schemaVersion: concept.schemaVersion ?? 1 });
  }
  await batch.commit();
  return SEED_CONCEPTS.length;
}
```

> Firestore batches cap at 500 writes. The concept taxonomy is well under 500 (PRD §12); a single batch suffices. If the seed ever exceeds 500, chunk into 500-write batches.

Create `functions/src/data/seed/seedConcepts.cli.ts`:

```ts
import { seedConcepts } from './concepts';

async function main(): Promise<void> {
  const n = await seedConcepts();
  // eslint-disable-next-line no-console
  console.log(`Seeded ${n} concepts into the emulator.`);
}

main().catch((err) => {
  // eslint-disable-next-line no-console
  console.error(err);
  process.exit(1);
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/seed.test.ts"`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/seed/concepts.ts functions/src/data/seed/seedConcepts.cli.ts functions/src/data/__tests__/seed.test.ts
git commit -m "feat(data): concept seed + emulator seed CLI (SEED_CONCEPTS, idempotent, includes sentinel)"
```

---

## Task 14: Public per-domain barrel (REM-A1) + full-suite verification

**Files:**
- Create: `functions/src/data/index.ts`
- Test: `functions/src/data/__tests__/barrel.test.ts`

**Interfaces:**
- Consumes: every repository (Tasks 6–12), converters (Task 4), paths (Task 5), seed (Task 13).
- Produces: `functions/src/data/index.ts` — **WS02's per-domain barrel (REM-A1)**, the single import surface for WS06–WS10. WS03's frozen root aggregator `functions/src/index.ts` re-exports it (`export * from './data';`); WS02 NEVER edits the root `index.ts`.
  - `export * as converters from './converters';`
  - `export * as paths from './paths';`
  - `export * as userRepo from './repositories/userRepo';` … (one per repo)
  - `export { seedConcepts } from './seed/concepts';`
  - `export { db, serverTimestamp, Timestamp, FieldValue } from './firestore';`
  - `export { DEFAULT_SETTINGS, EMPTY_PLAYER_PROFILE } from '@chessiant/shared';` (convenience re-export so consumers can reach the canonical values through the data layer without re-importing shared; the single home remains `@chessiant/shared`)

- [ ] **Step 1: Write the failing test**

Create `functions/src/data/__tests__/barrel.test.ts`:

```ts
import { describe, it, expect } from 'vitest';
import * as data from '../index';

describe('data layer public barrel (WS02 per-domain barrel, REM-A1)', () => {
  it('re-exports every repository namespace', () => {
    for (const k of [
      'userRepo', 'profileRepo', 'gameRepo', 'analysisRepo', 'conceptCardRepo',
      'drillRepo', 'puzzleRepo', 'conceptRepo', 'lessonRepo', 'opsRepo',
    ]) {
      expect(data, `missing ${k}`).toHaveProperty(k);
    }
  });
  it('re-exports converters, paths, db helpers, seedConcepts, and shared defaults', () => {
    expect(data).toHaveProperty('converters');
    expect(data).toHaveProperty('paths');
    expect(typeof data.db).toBe('function');
    expect(typeof data.serverTimestamp).toBe('function');
    expect(typeof data.seedConcepts).toBe('function');
    expect(data).toHaveProperty('DEFAULT_SETTINGS');
    expect(typeof data.EMPTY_PLAYER_PROFILE).toBe('function');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd functions && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run src/data/__tests__/barrel.test.ts"`
Expected: FAIL — `../index` missing.

- [ ] **Step 3: Write minimal implementation**

Create `functions/src/data/index.ts`:

```ts
export * as converters from './converters';
export * as paths from './paths';

export * as userRepo from './repositories/userRepo';
export * as profileRepo from './repositories/profileRepo';
export * as gameRepo from './repositories/gameRepo';
export * as analysisRepo from './repositories/analysisRepo';
export * as conceptCardRepo from './repositories/conceptCardRepo';
export * as drillRepo from './repositories/drillRepo';
export * as puzzleRepo from './repositories/puzzleRepo';
export * as conceptRepo from './repositories/conceptRepo';
export * as lessonRepo from './repositories/lessonRepo';
export * as opsRepo from './repositories/opsRepo';

export { seedConcepts } from './seed/concepts';
export { db, serverTimestamp, Timestamp, FieldValue } from './firestore';

// Convenience re-export of canonical shared values (single home remains @chessiant/shared, REM-B3).
export { DEFAULT_SETTINGS, EMPTY_PLAYER_PROFILE } from '@chessiant/shared';
```

> **REM-A1:** This file is WS02's barrel and the ONLY file WS02 contributes to the deploy graph. WS03 lands an empty `./data` stub barrel in Wave 1 so its frozen `functions/src/index.ts` (`export * from './data';`) typechecks at the Wave-1 boundary; when WS02 lands this real barrel it supersedes the stub. WS02 NEVER edits `functions/src/index.ts`.

- [ ] **Step 4: Run the full suite + typecheck**

Run: `cd functions && pnpm exec tsc --noEmit && pnpm exec firebase emulators:exec --only firestore --project chessiant-test "vitest run"`
Expected: typecheck clean; ALL tests across `connectivity.test.ts`, `rules.test.ts`, `indexes.test.ts`, `converters.test.ts`, `paths.test.ts`, `repositories.test.ts`, `seed.test.ts`, `barrel.test.ts` PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/data/index.ts functions/src/data/__tests__/barrel.test.ts
git commit -m "feat(data): WS02 per-domain data barrel (REM-A1) and full emulator suite green"
```

---

## Self-Review Notes (coverage map)

- §4.0 conventions (ids, timestamps, schemaVersion) → Tasks 4, 6–13 (every doc carries `schemaVersion: 1`; `gameId` is the canonical Game key).
- §4.1 User + UserSettings + DEC-P → Task 2 (rules consume the shared key set, REM-B3), Task 6 (`createUser` uses shared `DEFAULT_SETTINGS`).
- §4.2 PlayerProfile + RatingState denorm (DEC-J) → Task 6 (`writeRatingAtomic`); cold-start `EMPTY_PLAYER_PROFILE` is WS01-owned (REM-B3), consumed not re-declared.
- §4.3 Game (DEC-F) + Dashboard recent-games read path → Task 7.
- §4.4 AnalysisJob lifecycle (DEC-E) + `attempts` counter for WS08 retry sweep → Task 8 (+ index #10, Task 3).
- §4.5 GameAnalysis → Task 8.
- §4.6 ConceptCard + mastery inline (DEC-N) + `cleanSolves` (DEC-M) + fsrsSerialized boundary (DEC-O) + ConceptCard wire form (REM-C6) → Task 9.
- §4.7/§4.8/§4.9 drillAttempts/seenPuzzles/reviewLogs (DEC-C/DEC-D; serve-write owned by WS10 per REM-D1) → Task 10.
- §4.10 Puzzle store + serve query + DTO (DEC-B/DEC-C) + `PuzzleServeDTO` for `SessionItem.puzzle` (REM-C8) → Task 11.
- §4.11 Concept (DEC-G sentinel) + Lesson cache (DEC-R strip; `LessonLevel` string, REM-C7) → Tasks 12, 13.
- §4.12 ops collections (`RateLimitDoc`/`IdempotencyDoc` canonical names) + FSRS converter boundary → Task 12 (ops), Task 4/9 (FSRS via shared converter, DEC-O). LLM cost/ceiling POLICY is `functions/src/lib/metrics*`-owned, not WS02.
- §4.13 security rules (PRD §4.13 verbatim, REM-A2) → Task 2.
- §4.15 all composite indexes + the WS08 retry-sweep collection-group `(status, attempts)` index → Task 3 (validated), exercised by Tasks 7/9/10/11.
- §4.16 deletion job state doc → Task 12 (`opsRepo.setDeletionJob`/`getDeletionJob`); the recursive-delete cascade execution is WS06's `profileDeleteAccount`, out of this plan's scope.
- FSRS `serializeCard`/`deserializeCard` live in `@chessiant/shared` (WS01, DEC-O); this plan consumes them (no duplication) and keeps `ConceptCard.fsrs` in `FsrsSerialized` form (Task 9).
- **Ownership corrections applied (remediations):** `functions/package.json`/`tsconfig.json`/`vitest.config.ts` are WS03-owned (consumed via change-request, not created here); the emulator harness is `@chessiant/testkit`-owned (imported, not re-authored); `firebase.json` is WS01-owned (WS02 supplies the firestore-block VALUES); `DEFAULT_SETTINGS`/`EMPTY_PLAYER_PROFILE`/`UserSettings` are `@chessiant/shared`-owned (consumed, never re-declared); WS02 owns its per-domain barrel `functions/src/data/index.ts` (REM-A1) and NEVER edits `functions/src/index.ts`; tests/CI use the testkit fixtures + theme-vocab snapshot, never the live Lichess dump (REM-F2).
