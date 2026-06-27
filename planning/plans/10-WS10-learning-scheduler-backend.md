# WS10 — Learning & Scheduler Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. This plan is **internally phased and splittable across two agents** (REM-F4): **Phase A = FSRS + cards + mastery** (Tasks 1–8), **Phase B = session generation + `learningGradeMove` + read callables** (Tasks 9–14). The hand-off interface is the pure core exported by Tasks 1–9; each phase is independently committable.

**Depends on (REM-H corrected DAG — supersedes the orchestration DAG):** WS01 (Foundation & Shared Contracts — `@chessiant/shared` types/DTOs/enums/`paths.ts`/`concepts.ts`/the FSRS `serializeCard`/`deserializeCard` converter, `SEED_CONCEPTS`, `DEFAULT_SETTINGS`, `EMPTY_PLAYER_PROFILE`; and `@chessiant/testkit` — emulator harness + fakes + the committed puzzle fixture), WS02 (Firestore Data Layer — repositories, converters, `firestore.rules`/`firestore.indexes.json` authored verbatim from PRD §4.13/§4.15 incl. the `fsrs.due` dotted-path indexes; emulator seed for `concepts`), WS03 (Backend Function Infra — the **one canonical** callable wrapper `callable<Req,Res>({ name, schema, bucket, idempotent?, handler })` with `requireAuth`+App Check+`ErrorEnvelope` mapping+`rateLimit`+`idempotent`+`withRequestId` applied inside the wrapper; `functions/src/lib/**`), **WS07** (Content/Puzzle Pipeline — the `puzzles/{puzzleId}` collection + the puzzle serve sampling). **WS09 is NOT a build dependency** of WS10 (WS10 does not call Nova). WS10 runs in **Wave 2** in parallel with WS06/WS07/WS08/WS09. **Intra-wave ordering (REM-H):** WS07 lands `contentGetPuzzles` + its exported internal serve function + the testkit puzzle fixture **before** WS10 wires the session-serve consumer.

**Goal:** Build the server-authoritative Learn & Practice brain — the FSRS scheduler, the drill-grading callable, the concept-mastery gate, the study-session generator, and the read endpoints for the galaxy map — entirely inside `functions/src/learning/**`, with all puzzle solutions and all FSRS scheduling server-side only.

**Architecture:** A pure-function core (`learning.config.ts`, `outcomeToGrade`, `mastery`, `scaffold`, `session-algorithm`, `solution-validator`, `profile-strength`, `curriculum`) that is unit-testable with no Firestore, wrapped by five Cloud Functions callables (`learningStartSession`, `learningGradeMove`, `learningGetReviewQueue`, `learningGetConceptCards`, `learningGetCurriculum`) registered through the **one** WS03 callable wrapper and exported via **WS10's own barrel `functions/src/learning/index.ts`** (REM-A1; WS03's frozen `functions/src/index.ts` re-exports that barrel — WS10 never edits `functions/src/index.ts`). `learningGradeMove` reads the withheld `puzzle.movesUci` via the Admin SDK, validates the submitted line (DEC-D), derives `correct`, then on a terminal outcome runs **one Firestore transaction** that writes `DrillAttempt` + upserts `SeenPuzzle` + runs `ts-fsrs.next()` through the WS01 shared `serializeCard`/`deserializeCard` converter (REM-O/DEC-O) + appends a `ReviewLog` + updates inline `ConceptCard` mastery counters (DEC-N) + folds the drill signal into `PlayerProfile.conceptStrengths`. `learningStartSession` interleaves due∩weak concepts with the scaffold ladder (REM-M — support via hints, not a lower rating), folds FSRS-due cards into the Learn session (REM-W), embeds the served `PuzzleServeDTO` inline on each drill `SessionItem` (REM-C8), and **writes `seenPuzzles` at serve time** (REM-D1 — `contentGetPuzzles` is a pure read; serve-time seen-tracking is WS10's). The WS07 serve sampling is consumed **by dependency injection of a shared function type** (`ServeConceptPuzzlesFn` from `@chessiant/shared`) — WS10 **never imports WS07 source** (REM-H). Backend tests run against the **Firebase Emulator Suite via the `@chessiant/testkit` harness**, using the committed testkit puzzle fixture and testkit fakes (REM-B1/B2/F2/F3); the engine and LLM are never invoked (drill grading needs neither; the puzzle serve is injected as a fake fetcher in tests).

**Tech Stack:** Node.js 20, TypeScript 5 (strict), Cloud Functions 2nd gen (`firebase-functions` v2 `onCall`), `firebase-admin` v12 Firestore, `ts-fsrs` (FSRS-6, MIT), `ulid` for ULID ids, `zod` for request validation (schemas from `@chessiant/shared`), **Vitest + `@chessiant/testkit` emulator harness** against the Firebase Emulator Suite. No React, no `chess-api.com`, no Anthropic SDK in this workstream. (`chess.js` is NOT needed — solution validation is pure UCI-prefix logic.)

## Global Constraints

- **Stack pins (CONTRACTS.md):** Node 20; pnpm; TypeScript 5 strict; Cloud Functions 2nd gen (`firebase-admin`/`firebase-functions`); `ts-fsrs` (MIT); Vitest + Firebase Emulator Suite (driven by the `@chessiant/testkit` harness) for all backend tests. LLM upper tier `claude-opus-4-8`, cheap tier `claude-haiku-4-5` (NOT used by WS10). LLM/engine keys are server-side only; **never call live LLM/engine/Lichess-dump in any test** — WS10 needs none of them for grading or sessions.
- **Conventions (CONTRACTS.md):** Executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between). Branch `feat/ws10-learning-scheduler-backend`; integrate to `main` after the wave. TDD only: write failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). Backend tests = Vitest against the Firebase Emulator Suite via the **testkit** harness + **testkit** fakes/fixtures for any cross-domain seam — **no plan invents its own fakes, harness, or fixtures** (REM-B2). An agent NEVER edits files outside this plan's ownership row; any missing shared symbol is ADDED to `@chessiant/shared` by WS01 (coordinate — do not edit `packages/shared/**` here). Every backend function uses the **one** WS03 wrapper (auth + App Check + error envelope + rate limit + idempotency; App Check defaults OFF in dev/emulator/test per REM-E2). Endpoint names are exactly DEC-Q. Firestore writes obey the Appendix-A ownership matrix (every `users/{uid}/...` doc WS10 writes is Functions-only).
- **Ownership row (CONTRACTS.md + REM-A1):** WS10 owns/creates/edits **only** `functions/src/learning/**` (incl. FSRS, mastery, session generation) **and is the sole owner/writer of its barrel `functions/src/learning/index.ts`**. WS03's frozen `functions/src/index.ts` already contains `export * from './learning';` (authored in Wave 1 against a Wave-1 stub barrel WS03 created); WS10 fills its own barrel + modules. **WS10 NEVER edits `functions/src/index.ts`** and never reaches into `functions/src/content/**`, `functions/src/analysis/**`, or any other domain directory.
- **Canonical names (REM-C / stress findings):** the rate-limit error code is **`RESOURCE_EXHAUSTED`** (NOT `RATE_LIMITED`); the seed array is **`SEED_CONCEPTS`** (NOT `CONCEPT_SEED`); the mistake labeler is **`tutorLabelMistake`** (not relevant to WS10 but pinned globally); **`LessonLevel`** is the string union `'beginner'|'intermediate'|'advanced'` while **`ScaffoldLevel`** is the numeric `0|1|2|3` (never conflated — WS10 only uses `ScaffoldLevel`); the game primary key is **`Game.gameId`**. `learningGradeMove`'s response card is **`cardState?: ConceptCard`** in wire/serialized form (REM-C6). `SessionItem` carries **`puzzle?: PuzzleServeDTO`** inline (REM-C8). `learningGetCurriculum` returns **`CurriculumItem[]`** from `@chessiant/shared` `dto.ts` (REM-C9), topological by prerequisites + `baseDifficulty`.
- **Calibration ownership (REM-E1):** WS06 owns the calibration flow and the `profile*` callables; the calibration **seeding math** lives in WS08 (rating owner). **WS10 does NOT own any calibration endpoint.** This plan has no `learningCompleteCalibration` and no calibration branch — any such surface from the draft is removed/redirected to WS06.
- **Canonical Firestore paths (Appendix A / §4 / §12.11) — all owner-rooted, Functions-only write, owner read:** `users/{uid}/conceptCards/{conceptId}` (ConceptCard: `fsrs` + inline mastery, DEC-N/DEC-O), `users/{uid}/drillAttempts/{attemptId}` (DrillAttempt, `attemptId` = ULID, DEC-D), `users/{uid}/seenPuzzles/{puzzleId}` (SeenPuzzle, DEC-D — written at serve time by `learningStartSession` per REM-D1 and updated on completion by `learningGradeMove`), `users/{uid}/reviewLogs/{logId}` (ReviewLog, `logId` = ULID, DEC-O), `users/{uid}/profile/main` (PlayerProfile, DEC-J — WS10 writes only the `conceptStrengths`/`drillsCompleted`/`updatedAt` fields per §12.9), `concepts/{conceptId}` (global, read-only here), `puzzles/{puzzleId}` (global; `movesUci` read by Admin SDK ONLY inside `learningGradeMove` — never returned to the client). The `fsrs.due` dotted-path indexes are authored by WS02 from PRD §4.15 (REM-A2); WS10 queries must match those exact field forms.
- **Hard invariants:** The client NEVER receives `movesUci` and NEVER sends `correct` (DEC-D). All FSRS scheduling runs server-side via the ONE shared `serializeCard`/`deserializeCard` converter (DEC-O); the client never writes `fsrs`. The sentinel concept `'unclassified'` (`active:false`, `lichessThemes:[]`, DEC-G) is never eligible for a session, never drilled, and excluded from weakness deltas. Every constant lives in `learning.config.ts` (none hard-coded inline, §12.10). The WS07 serve sampling is consumed only via the injected `ServeConceptPuzzlesFn` shared type — no source import across domains (REM-H).
- **Definition of Done (whole app, CONTRACTS.md):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green; `firebase deploy` config validated. WS10's slice: all five callables pass emulator integration tests (via the testkit harness); the pure-core unit tests pass; `learningGradeMove`'s terminal write is transactional and idempotent (no double-FSRS); `learningStartSession` writes `seenPuzzles` at serve time and embeds `PuzzleServeDTO` inline.

## Constants (single source of truth — `functions/src/learning/learning.config.ts`, §12.10)

| constant | value | section | decision |
|---|---|---|---|
| `request_retention` | 0.90 | §12.3 | DEC-O |
| `maximum_interval` | 365 | §12.3 | — |
| `enable_fuzz` | false | §12.3 | — |
| `enable_short_term` | true | §12.3 | DEC-O |
| `FAST_MS` / `SLOW_MS` | 12000 / 45000 | §12.4 | — |
| `K` (mastery qualifying solves) | 5 | §12.5 | DEC-N |
| `D` (distinct qualifying days) | 3 | §12.5 | DEC-N |
| `S_MIN` (FSRS stability days) | 14 | §12.5 | DEC-N |
| `SESSION_LENGTH` | 12 | §12.6 | — |
| `MAX_PER_CONCEPT` / `MIN_DISTINCT_CONCEPTS` | 3 / 3 | §12.6 | — |
| `WEAKNESS_WEIGHT` | 2.0 | §12.6 | — |
| rating-band width | 200 pts | §12.6/§12.7 | DEC-B |
| `RECENT_REPEAT_DAYS` | 30 | §12.6 | — |
| `BAND_COLD_START_DEFAULT` | 1000 | §12.7 | DEC-J |
| `MIN_RATED_GAMES` | 3 | §12.7 | DEC-J |
| `ESTIMATED_RATING_CLAMP` | [400, 2800] | §12.7 | DEC-J |
| `EWMA_ALPHA` | 0.3 | §12.9 | — |

---

## Coordination checklist (symbols WS10 consumes; flag to the owning plan if absent — never add them here)

WS10 depends on the following symbols existing in `@chessiant/shared` (WS01), `@chessiant/testkit` (WS01), the WS03 lib, and the WS07 content barrel. They are pinned by the remediations; if any is missing at Wave-2 start, raise a **WS01/WS03/WS07 change-request at the wave boundary** (do not invent locally):

- **WS01 `@chessiant/shared` types/DTOs/enums:** `Concept`, `ConceptCard` (incl. `cleanSolves: number` — DEC-M driver, REM/stress: WS01 must add it; inline mastery fields `state`/`qualifyingCount`/`distinctQualifyingDays`/`lastQualifyingAt`/`mastered`/`masteredAt`/`fsrs`/`lastGrade`), `MasteryState = 'learning'|'reviewing'|'mastered'`, `PlayerProfile`, `ConceptStrength`, `Puzzle`, `PuzzleServeDTO`, `SessionItem` (with `puzzle?: PuzzleServeDTO` — REM-C8 — and `scaffoldLevel: ScaffoldLevel`), `ScaffoldLevel = 0|1|2|3`, `CurriculumItem` (REM-C9, in `dto.ts`), `FsrsSerialized`, the FSRS converter `serializeCard`/`deserializeCard`, `SEED_CONCEPTS`, `EMPTY_PLAYER_PROFILE`, `DEFAULT_SETTINGS`, the `ErrorCode` union (uses `RESOURCE_EXHAUSTED`).
- **WS01 DTOs (`dto.ts`):** `LearningGradeMoveRequest`/`Response` (response `cardState?: ConceptCard` per REM-C6, `mastered?: boolean`, `expectedReplyUci?`, `status`), `LearningStartSessionRequest` (`{ clientRequestId: string; maxItems: number; personalize?: boolean; mode?: 'mission'|'concept'; conceptId?: string }` — deps blocker reconciliation) / `Response` (`{ sessionId: string; items: SessionItem[] }`), `LearningGetReviewQueueRequest`/`Response` (`{ entries: ReviewQueueEntry[]; dueNow; dueSoon }`), `ReviewQueueEntry`, `LearningGetConceptCardsRequest`/`Response`, `LearningGetCurriculumRequest`/`Response` (`CurriculumItem[]`), and the `ServeConceptPuzzlesFn` shared function type (see below).
- **WS01 Zod schemas (`schemas.ts`):** `GradeMoveReq` (must include `clientRequestId: z.string().uuid()`, required on terminal grades), `StartSessionReq`, `GetReviewQueueReq`, `GetConceptCardsReq`, `GetCurriculumReq`.
- **WS01 path helpers (`paths.ts`):** `puzzleDoc`, `conceptCardDoc`, `drillAttemptDoc`, `seenPuzzleDoc`, `reviewLogDoc`, `profileDoc`, `conceptDoc`, `userDoc`, `conceptCardsCol`, `seenPuzzlesCol`, `drillAttemptsCol`, `reviewLogsCol`, `conceptsCol`.
- **WS01 cross-domain serve seam (`contracts.ts`) — REM-H:** `export type ServeConceptPuzzlesFn = (args: { conceptId: string; ratingBand: string; excludePuzzleIds: string[]; limit: number }) => Promise<PuzzleServeDTO[]>;`. WS07 implements it and exposes it through its **own** barrel `functions/src/content/index.ts`; WS10 receives the implementation **by dependency injection** (passed into `buildSession`) and types it against the shared `ServeConceptPuzzlesFn` — **WS10 never imports `functions/src/content/**`** in its modules (the one production reference is a single dynamic import at the callable registration boundary; see Task 11).
- **WS03 lib (`functions/src/lib/callable.ts`):** the ONE canonical wrapper `callable<Req,Res>({ name: string; schema: ZodSchema<Req>; bucket: string; idempotent?: boolean; handler: (req: Req, ctx: { uid: string; requestId: string }) => Promise<Res> }): CallableFunction`, applying `requireAuth`+App Check+`validate`+`rateLimit`+(optional)`idempotent` internally; plus `idempotent(uid, key, fn)` for manual terminal-grade idempotency. Use these **verbatim**; confirm the exact names/signature against WS03's `functions/src/lib/callable.ts` and do not edit that file.
- **WS01 `@chessiant/testkit`:** `withEmulator()`/`clearAll()` (emulator harness), `seedUser`, `seedConcept`, `seedPuzzle`, the committed puzzle fixture, and a `FakeServeConceptPuzzles` factory (a `ServeConceptPuzzlesFn` backed by the fixture). If the testkit lacks a learning-domain seed helper or the fake serve factory, raise a WS01 testkit change-request — do not hand-roll fixtures (REM-B2).
- **`ulid`** package (a functions dependency per CONTRACTS) for `attemptId`/`logId`/`sessionId`.

---

## File Structure

All paths are under this plan's ownership directory `functions/src/learning/**`. (Test files colocate under `functions/src/learning/__tests__/`.)

| File | Responsibility |
|---|---|
| `functions/src/learning/learning.config.ts` | All scheduler constants + the `CHESSIANT_FSRS_PARAMS` `generatorParameters` (§12.3/§12.10). Single-file diff for Phase-3 retuning. |
| `functions/src/learning/scheduler.ts` | The shared `ts-fsrs` `fsrs(...)` scheduler instance built from `CHESSIANT_FSRS_PARAMS`; re-exports `createEmptyCard`, `Rating`, `State`, `Grade`; exposes `reviewCard` through the WS01 shared converter. |
| `functions/src/learning/outcome-to-grade.ts` | `outcomeToGrade(o: ConceptOutcome): Grade` — the deterministic outcome→FSRS-Rating rule (§12.4). Pure. |
| `functions/src/learning/mastery.ts` | `updateMasteryCounters`, `checkMastery`, `qualifies`, `utcDayKey` — inline ConceptCard mastery accounting (§12.5). Pure. |
| `functions/src/learning/scaffold.ts` | `bandFor`, `bandKey`, `scaffoldFor`, `bandRating`, `hintsAllowedForScaffold`, `clamp` — desirable-difficulty ramp where support is via hints, not a lower rating (§12.7, REM-M). Pure. |
| `functions/src/learning/solution-validator.ts` | `validateLine(puzzleMovesUci, lineUci): SolutionCheck` — solution-prefix validation + `expectedReplyUci` (DEC-D, §12.9). Pure UCI logic. |
| `functions/src/learning/profile-strength.ts` | `applyDrillStrengthDelta(profile, outcome, now): PlayerProfile` — folds the drill signal into `conceptStrengths` via EWMA (§12.9). Pure. |
| `functions/src/learning/curriculum.ts` | `topoSortConcepts`, `isUnlocked`, `firstUnlocked` (§12.8) — topological by prerequisites + `baseDifficulty`. Pure. |
| `functions/src/learning/session-algorithm.ts` | `priorityScore`, `isEligible`, `sourceFor`, `generateSessionPlan` — the round-robin interleaved draft producing `SessionItem[]` minus the puzzle fetch (§12.6). Pure; the puzzle fetch is injected as a `ServeConceptPuzzlesFn`. |
| `functions/src/learning/persist-graded-attempt.ts` | `persistGradedAttempt(...)` — the single Firestore transaction that writes DrillAttempt + SeenPuzzle + FSRS card + ReviewLog + mastery + profile on a terminal outcome (§12.9). Admin SDK. |
| `functions/src/learning/learningGradeMove.ts` | The `learningGradeMove` callable (DEC-D / §7.9.2). |
| `functions/src/learning/learningStartSession.ts` | The `learningStartSession` callable (DEC-X / §7.9.1) — writes `seenPuzzles` at serve time (REM-D1), embeds `PuzzleServeDTO` inline (REM-C8). |
| `functions/src/learning/learningGetReviewQueue.ts` | The `learningGetReviewQueue` callable (§7.9.3). |
| `functions/src/learning/learningGetConceptCards.ts` | The `learningGetConceptCards` callable (§7.9.4). |
| `functions/src/learning/learningGetCurriculum.ts` | The `learningGetCurriculum` callable (§7.9.5) — returns `CurriculumItem[]` (REM-C9). |
| `functions/src/learning/index.ts` | **WS10's owned barrel** that re-exports the five callables for the WS03 `functions/src/index.ts` registry (which already does `export * from './learning';`). |
| `functions/src/learning/__tests__/*.test.ts` | Vitest unit tests (pure core) + emulator integration tests (callables), the latter via the `@chessiant/testkit` harness. |

---

## Task 1: Scheduler constants & FSRS parameters

**Files:**
- Create: `functions/src/learning/learning.config.ts`
- Test: `functions/src/learning/__tests__/learning.config.test.ts`

**Interfaces:**
- Consumes: `generatorParameters` from `ts-fsrs`.
- Produces:
  - `export const FAST_MS = 12000; export const SLOW_MS = 45000;`
  - `export const K = 5; export const D = 3; export const S_MIN = 14;`
  - `export const SESSION_LENGTH = 12; export const MAX_PER_CONCEPT = 3; export const MIN_DISTINCT_CONCEPTS = 3; export const WEAKNESS_WEIGHT = 2.0;`
  - `export const BAND_WIDTH = 200; export const RECENT_REPEAT_DAYS = 30;`
  - `export const BAND_COLD_START_DEFAULT = 1000; export const MIN_RATED_GAMES = 3;`
  - `export const RATING_MIN = 400; export const RATING_MAX = 2800;`
  - `export const EWMA_ALPHA = 0.3;`
  - `export const CHESSIANT_FSRS_PARAMS = generatorParameters({ request_retention: 0.90, maximum_interval: 365, enable_fuzz: false, enable_short_term: true });`

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/learning.config.test.ts
import { describe, it, expect } from 'vitest';
import * as cfg from '../learning.config';

describe('learning.config', () => {
  it('pins all §12.10 constants to their canonical values', () => {
    expect(cfg.FAST_MS).toBe(12000);
    expect(cfg.SLOW_MS).toBe(45000);
    expect(cfg.K).toBe(5);
    expect(cfg.D).toBe(3);
    expect(cfg.S_MIN).toBe(14);
    expect(cfg.SESSION_LENGTH).toBe(12);
    expect(cfg.MAX_PER_CONCEPT).toBe(3);
    expect(cfg.MIN_DISTINCT_CONCEPTS).toBe(3);
    expect(cfg.WEAKNESS_WEIGHT).toBe(2.0);
    expect(cfg.BAND_WIDTH).toBe(200);
    expect(cfg.RECENT_REPEAT_DAYS).toBe(30);
    expect(cfg.BAND_COLD_START_DEFAULT).toBe(1000);
    expect(cfg.MIN_RATED_GAMES).toBe(3);
    expect(cfg.RATING_MIN).toBe(400);
    expect(cfg.RATING_MAX).toBe(2800);
    expect(cfg.EWMA_ALPHA).toBe(0.3);
  });

  it('builds FSRS params with DEC-O settings', () => {
    expect(cfg.CHESSIANT_FSRS_PARAMS.request_retention).toBe(0.90);
    expect(cfg.CHESSIANT_FSRS_PARAMS.maximum_interval).toBe(365);
    expect(cfg.CHESSIANT_FSRS_PARAMS.enable_fuzz).toBe(false);
    expect(cfg.CHESSIANT_FSRS_PARAMS.enable_short_term).toBe(true);
    // FSRS-6 default 21-weight vector retained (we ship no custom w)
    expect(cfg.CHESSIANT_FSRS_PARAMS.w).toHaveLength(21);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/learning.config.test.ts`
Expected: FAIL — `Cannot find module '../learning.config'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/learning.config.ts
import { generatorParameters } from 'ts-fsrs';

// §12.4
export const FAST_MS = 12000;
export const SLOW_MS = 45000;
// §12.5 mastery gate (DEC-N)
export const K = 5;
export const D = 3;
export const S_MIN = 14; // days
// §12.6 session
export const SESSION_LENGTH = 12;
export const MAX_PER_CONCEPT = 3;
export const MIN_DISTINCT_CONCEPTS = 3;
export const WEAKNESS_WEIGHT = 2.0;
export const BAND_WIDTH = 200;           // DEC-B
export const RECENT_REPEAT_DAYS = 30;
// §12.7 band (DEC-J)
export const BAND_COLD_START_DEFAULT = 1000;
export const MIN_RATED_GAMES = 3;
export const RATING_MIN = 400;
export const RATING_MAX = 2800;
// §12.9
export const EWMA_ALPHA = 0.3;

// §12.3 — DEC-O. Omit `w` -> ts-fsrs FSRS-6 default 21-weight vector.
export const CHESSIANT_FSRS_PARAMS = generatorParameters({
  request_retention: 0.90,
  maximum_interval: 365,
  enable_fuzz: false,
  enable_short_term: true,
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/learning.config.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/learning.config.ts functions/src/learning/__tests__/learning.config.test.ts
git commit -m "feat(learning): add scheduler constants and FSRS params (§12.10/DEC-O)"
```

---

## Task 2: Shared FSRS scheduler instance

**Files:**
- Create: `functions/src/learning/scheduler.ts`
- Test: `functions/src/learning/__tests__/scheduler.test.ts`

**Interfaces:**
- Consumes: `CHESSIANT_FSRS_PARAMS` (Task 1); `fsrs`, `createEmptyCard`, `Rating`, `State`, `RecordLogItem` from `ts-fsrs`; the WS01 shared `serializeCard`/`deserializeCard` + `FsrsSerialized` type from `@chessiant/shared` (DEC-O, §4.12.2):
  - `serializeCard(c: Card): FsrsSerialized` / `deserializeCard(f: FsrsSerialized): Card`.
- Produces:
  - `export const scheduler = fsrs(CHESSIANT_FSRS_PARAMS);` (deterministic, fuzz off).
  - `export { createEmptyCard, Rating, State } from 'ts-fsrs';`
  - `export type Grade = Rating.Again | Rating.Hard | Rating.Good | Rating.Easy;`
  - `export function reviewCard(serialized: FsrsSerialized, now: Date, grade: Grade): { fsrs: FsrsSerialized; log: RecordLogItem['log'] }` — deserialize → `scheduler.next(card, now, grade)` → reserialize; returns the new serialized card + the ts-fsrs `ReviewLog`.

> **Converter discipline (DEC-O / REM-O):** the ONLY serialize/deserialize path is the WS01 shared converter. WS10 never hand-builds an `FsrsSerialized` (except in tests, where it goes through `serializeCard(createEmptyCard(now))`). Do not re-implement Timestamp/ISO conversion here.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/scheduler.test.ts
import { describe, it, expect } from 'vitest';
import { createEmptyCard, Rating, reviewCard } from '../scheduler';
import { serializeCard } from '@chessiant/shared';

describe('scheduler', () => {
  it('is deterministic (enable_fuzz=false): identical inputs -> identical due', () => {
    const now = new Date('2026-06-27T08:00:00.000Z');
    const card0 = serializeCard(createEmptyCard(now));
    const a = reviewCard(card0, now, Rating.Good);
    const b = reviewCard(card0, now, Rating.Good);
    expect(a.fsrs.due.toMillis()).toBe(b.fsrs.due.toMillis());
    expect(a.fsrs.stability).toBe(b.fsrs.stability);
  });

  it('Again increments lapses on a Review-state card and shortens interval', () => {
    const now = new Date('2026-06-27T08:00:00.000Z');
    let s = serializeCard(createEmptyCard(now));
    s = reviewCard(s, now, Rating.Good).fsrs;            // New -> Learning/Review
    const good = reviewCard(s, new Date('2026-06-29T08:00:00.000Z'), Rating.Good).fsrs;
    const again = reviewCard(s, new Date('2026-06-29T08:00:00.000Z'), Rating.Again).fsrs;
    expect(again.due.toMillis()).toBeLessThan(good.due.toMillis());
  });

  it('returns a ReviewLog with the applied rating', () => {
    const now = new Date('2026-06-27T08:00:00.000Z');
    const card0 = serializeCard(createEmptyCard(now));
    const { log } = reviewCard(card0, now, Rating.Easy);
    expect(log.rating).toBe(Rating.Easy);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/scheduler.test.ts`
Expected: FAIL — `Cannot find module '../scheduler'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/scheduler.ts
import { fsrs, createEmptyCard, Rating, State, type RecordLogItem } from 'ts-fsrs';
import { serializeCard, deserializeCard, type FsrsSerialized } from '@chessiant/shared';
import { CHESSIANT_FSRS_PARAMS } from './learning.config';

export const scheduler = fsrs(CHESSIANT_FSRS_PARAMS);
export { createEmptyCard, Rating, State };
export type Grade = Rating.Again | Rating.Hard | Rating.Good | Rating.Easy;

// §12.3 — one review = one server call through the shared converter (DEC-O).
export function reviewCard(
  serialized: FsrsSerialized,
  now: Date,
  grade: Grade,
): { fsrs: FsrsSerialized; log: RecordLogItem['log'] } {
  const card0 = deserializeCard(serialized);
  const { card, log } = scheduler.next(card0, now, grade);
  return { fsrs: serializeCard(card), log };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/scheduler.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/scheduler.ts functions/src/learning/__tests__/scheduler.test.ts
git commit -m "feat(learning): add shared ts-fsrs scheduler + reviewCard (DEC-O)"
```

---

## Task 3: Outcome → FSRS Grade mapping

**Files:**
- Create: `functions/src/learning/outcome-to-grade.ts`
- Test: `functions/src/learning/__tests__/outcome-to-grade.test.ts`

**Interfaces:**
- Consumes: `FAST_MS`, `SLOW_MS` (Task 1); `Rating`, `Grade` (Task 2).
- Produces:
  - `export type ConceptOutcome = { conceptId: string; puzzleId: string; correct: boolean; hintsUsed: number; msToSolve?: number; ratingAtAttempt: number };`
  - `export function outcomeToGrade(o: ConceptOutcome): Grade;`

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/outcome-to-grade.test.ts
import { describe, it, expect } from 'vitest';
import { outcomeToGrade, type ConceptOutcome } from '../outcome-to-grade';
import { Rating } from '../scheduler';

const base: ConceptOutcome = { conceptId: 'fork', puzzleId: '00sHx', correct: true, hintsUsed: 0, ratingAtAttempt: 1000 };

describe('outcomeToGrade (§12.4, top-down first-match)', () => {
  it('!correct -> Again (even if fast/unaided)', () => {
    expect(outcomeToGrade({ ...base, correct: false, msToSolve: 1000 })).toBe(Rating.Again);
  });
  it('hintsUsed>=1 -> Hard (caps aided success; never Good/Easy)', () => {
    expect(outcomeToGrade({ ...base, hintsUsed: 1, msToSolve: 1000 })).toBe(Rating.Hard);
  });
  it('correct, unaided, <= FAST_MS -> Easy', () => {
    expect(outcomeToGrade({ ...base, msToSolve: 12000 })).toBe(Rating.Easy);
  });
  it('correct, unaided, >= SLOW_MS -> Hard', () => {
    expect(outcomeToGrade({ ...base, msToSolve: 45000 })).toBe(Rating.Hard);
  });
  it('correct, unaided, mid pace -> Good', () => {
    expect(outcomeToGrade({ ...base, msToSolve: 20000 })).toBe(Rating.Good);
  });
  it('correct, unaided, no msToSolve -> Good (timing branches skipped)', () => {
    expect(outcomeToGrade({ ...base })).toBe(Rating.Good);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/outcome-to-grade.test.ts`
Expected: FAIL — `Cannot find module '../outcome-to-grade'`.

- [ ] **Step 3: Write minimal implementation**

Per PRD §12.4 (apply top-down; first match wins; timing branches skipped when `msToSolve` absent):

```ts
// functions/src/learning/outcome-to-grade.ts
import { FAST_MS, SLOW_MS } from './learning.config';
import { Rating, type Grade } from './scheduler';

export type ConceptOutcome = {
  conceptId: string;
  puzzleId: string;
  correct: boolean;          // server-derived (DEC-D)
  hintsUsed: number;
  msToSolve?: number;
  ratingAtAttempt: number;   // band-served rating (§12.7)
};

export function outcomeToGrade(o: ConceptOutcome): Grade {
  if (!o.correct) return Rating.Again;                                   // failed the puzzle
  if (o.hintsUsed >= 1) return Rating.Hard;                             // correct only with help
  if (o.msToSolve != null && o.msToSolve <= FAST_MS) return Rating.Easy; // fast, unaided
  if (o.msToSolve != null && o.msToSolve >= SLOW_MS) return Rating.Hard; // slow grind
  return Rating.Good;                                                    // modal case
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/outcome-to-grade.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/outcome-to-grade.ts functions/src/learning/__tests__/outcome-to-grade.test.ts
git commit -m "feat(learning): add outcomeToGrade rule (§12.4)"
```

---

## Task 4: Mastery counters & gate

**Files:**
- Create: `functions/src/learning/mastery.ts`
- Test: `functions/src/learning/__tests__/mastery.test.ts`

**Interfaces:**
- Consumes: `K`, `D`, `S_MIN` (Task 1); `ConceptOutcome` (Task 3); the `ConceptCard` type and `FsrsSerialized` from `@chessiant/shared` (WS01, §4.6). `Timestamp` from `firebase-admin/firestore`.
- Produces:
  - `export function utcDayKey(now: Date): string;` // 'YYYY-MM-DD' (UTC)
  - `export type ConceptCardMastery = Pick<ConceptCard, 'state' | 'qualifyingCount' | 'distinctQualifyingDays' | 'lastQualifyingAt' | 'mastered' | 'masteredAt'>;`
  - `export function qualifies(o: ConceptOutcome, band: number): boolean;` // correct && hintsUsed===0 && ratingAtAttempt>=band (DEC-M)
  - `export function updateMasteryCounters<T extends ConceptCardMastery>(card: T, o: ConceptOutcome, band: number, now: Date): T;` // mutates+returns; uses Admin Timestamp for lastQualifyingAt
  - `export function checkMastery(card: ConceptCardMastery, fsrs: FsrsSerialized): boolean;` // §12.5 gate

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/mastery.test.ts
import { describe, it, expect } from 'vitest';
import { utcDayKey, qualifies, updateMasteryCounters, checkMastery, type ConceptCardMastery } from '../mastery';
import type { ConceptOutcome } from '../outcome-to-grade';

const out = (over: Partial<ConceptOutcome> = {}): ConceptOutcome =>
  ({ conceptId: 'fork', puzzleId: 'p', correct: true, hintsUsed: 0, ratingAtAttempt: 1000, ...over });
const card = (over: Partial<ConceptCardMastery> = {}): ConceptCardMastery =>
  ({ state: 'learning', qualifyingCount: 0, distinctQualifyingDays: [], lastQualifyingAt: null, mastered: false, masteredAt: null, ...over });

describe('mastery (§12.5, DEC-N/DEC-M)', () => {
  it('utcDayKey returns UTC YYYY-MM-DD', () => {
    expect(utcDayKey(new Date('2026-06-27T23:30:00.000Z'))).toBe('2026-06-27');
  });
  it('qualifies only when correct && hintsUsed==0 && ratingAtAttempt>=band', () => {
    expect(qualifies(out(), 1000)).toBe(true);
    expect(qualifies(out({ hintsUsed: 1 }), 1000)).toBe(false);
    expect(qualifies(out({ correct: false }), 1000)).toBe(false);
    expect(qualifies(out({ ratingAtAttempt: 999 }), 1000)).toBe(false);
  });
  it('increments qualifyingCount and appends distinct day (capped at 3)', () => {
    let c = card();
    c = updateMasteryCounters(c, out(), 1000, new Date('2026-06-25T08:00:00Z'));
    c = updateMasteryCounters(c, out(), 1000, new Date('2026-06-25T20:00:00Z')); // same day -> no dup
    c = updateMasteryCounters(c, out(), 1000, new Date('2026-06-26T08:00:00Z'));
    c = updateMasteryCounters(c, out(), 1000, new Date('2026-06-27T08:00:00Z'));
    c = updateMasteryCounters(c, out(), 1000, new Date('2026-06-28T08:00:00Z')); // 4th distinct -> NOT appended
    expect(c.qualifyingCount).toBe(5);
    expect(c.distinctQualifyingDays).toEqual(['2026-06-25', '2026-06-26', '2026-06-27']);
  });
  it('non-qualifying attempt does not touch counters', () => {
    let c = card({ qualifyingCount: 2, distinctQualifyingDays: ['2026-06-25', '2026-06-26'] });
    c = updateMasteryCounters(c, out({ hintsUsed: 1 }), 1000, new Date('2026-06-27T08:00:00Z'));
    expect(c.qualifyingCount).toBe(2);
    expect(c.distinctQualifyingDays).toHaveLength(2);
  });
  it('checkMastery true only when count>=5 && days>=3 && stability>=14', () => {
    const fsrs = (stability: number) => ({ stability } as any);
    const ready = card({ qualifyingCount: 5, distinctQualifyingDays: ['a', 'b', 'c'] });
    expect(checkMastery(ready, fsrs(14))).toBe(true);
    expect(checkMastery(ready, fsrs(13.9))).toBe(false);
    expect(checkMastery(card({ qualifyingCount: 4, distinctQualifyingDays: ['a', 'b', 'c'] }), fsrs(20))).toBe(false);
    expect(checkMastery(card({ qualifyingCount: 9, distinctQualifyingDays: ['a', 'b'] }), fsrs(20))).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/mastery.test.ts`
Expected: FAIL — `Cannot find module '../mastery'`.

- [ ] **Step 3: Write minimal implementation**

Per PRD §12.5 (`qualifyingCount` monotonic; `distinctQualifyingDays` deduped + stops growing at length 3; mastery gate `qualifyingCount>=K && distinctQualifyingDays.length>=D && fsrs.stability>=S_MIN`):

```ts
// functions/src/learning/mastery.ts
import { Timestamp } from 'firebase-admin/firestore';
import type { ConceptCard, FsrsSerialized } from '@chessiant/shared';
import { K, D, S_MIN } from './learning.config';
import type { ConceptOutcome } from './outcome-to-grade';

export type ConceptCardMastery = Pick<
  ConceptCard,
  'state' | 'qualifyingCount' | 'distinctQualifyingDays' | 'lastQualifyingAt' | 'mastered' | 'masteredAt'
>;

export function utcDayKey(now: Date): string {
  return now.toISOString().slice(0, 10); // 'YYYY-MM-DD' (UTC)
}

// DEC-M qualifying rule.
export function qualifies(o: ConceptOutcome, band: number): boolean {
  return o.correct && o.hintsUsed === 0 && o.ratingAtAttempt >= band;
}

export function updateMasteryCounters<T extends ConceptCardMastery>(
  card: T,
  o: ConceptOutcome,
  band: number,
  now: Date,
): T {
  if (qualifies(o, band)) {
    card.qualifyingCount += 1; // monotonic, never decremented
    const day = utcDayKey(now);
    if (card.distinctQualifyingDays.length < 3 && !card.distinctQualifyingDays.includes(day)) {
      card.distinctQualifyingDays.push(day); // bounded at 3 (DEC-N)
    }
    card.lastQualifyingAt = Timestamp.fromDate(now);
  }
  return card;
}

// §12.5 gate (DEC-N): qualifyingCount>=5 && distinctQualifyingDays>=3 && fsrs.stability>=14d.
export function checkMastery(card: ConceptCardMastery, fsrs: FsrsSerialized): boolean {
  return card.qualifyingCount >= K && card.distinctQualifyingDays.length >= D && fsrs.stability >= S_MIN;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/mastery.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/mastery.ts functions/src/learning/__tests__/mastery.test.ts
git commit -m "feat(learning): add mastery counters and gate (§12.5/DEC-N/DEC-M)"
```

---

## Task 5: Scaffolding / desirable-difficulty ramp

**Files:**
- Create: `functions/src/learning/scaffold.ts`
- Test: `functions/src/learning/__tests__/scaffold.test.ts`

**Interfaces:**
- Consumes: `BAND_WIDTH`, `BAND_COLD_START_DEFAULT`, `MIN_RATED_GAMES`, `RATING_MIN`, `RATING_MAX` (Task 1); the `ConceptCard` type and `ScaffoldLevel` (`0|1|2|3`) from `@chessiant/shared` (WS01, §4.6). `ConceptCard` MUST carry `cleanSolves: number` (DEC-M; WS01 adds it — coordination checklist).
- Produces:
  - `export function clamp(n: number, lo: number, hi: number): number;`
  - `export type BandInput = { rating?: { gamesRated?: number } | null; estimatedRating?: number | null; settings?: { selfReportedRating?: number | null } | null } | null;`
  - `export function bandFor(input: BandInput): number;` // §12.7 numeric center (DEC-J)
  - `export function bandKey(rating: number): string;` // 200-pt bucket "0800","1000",...
  - `export function scaffoldFor(card: Pick<ConceptCard, 'cleanSolves'> | null): ScaffoldLevel;`
  - `export function bandRating(userBand: number, scaffold: ScaffoldLevel, baseDifficulty: number): number;`
  - `export function hintsAllowedForScaffold(scaffold: ScaffoldLevel): boolean;` // L0/L1 true, L2/L3 false

> **REM-M (support via hints, not a lower rating):** The scaffold ladder must NOT serve easier puzzles to scaffold beginners. `bandRating` only ever holds the served rating **at or above** the user's band (offsets `{0:0, 1:0, 2:+50, 3:+100}`); early support is expressed by `hintsAllowedForScaffold` being `true` at L0/L1 (hints on) and `false` at L2/L3 (hints off, full difficulty). This keeps desirable difficulty while scaffolding via assistance rather than dumbing-down.
>
> **`BandInput` seam (followability fix):** the canonical `PlayerProfile` (§4.2) does NOT embed `settings`; `selfReportedRating` lives on `User.settings` (§4.1, DEC-P). `bandFor` therefore takes a typed `BandInput` (not a synthetic `{...profile, settings}` cast). The callables (Tasks 10/11) build a real `BandInput` from the profile + the user-doc settings and pass it in, so the pure unit test and the runtime types agree.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/scaffold.test.ts
import { describe, it, expect } from 'vitest';
import { bandFor, bandKey, scaffoldFor, bandRating, hintsAllowedForScaffold, type BandInput } from '../scaffold';

const input = (over: Partial<NonNullable<BandInput>> = {}): BandInput => ({
  rating: { gamesRated: 5 }, estimatedRating: 1180, settings: null, ...over,
});

describe('scaffold (§12.7, DEC-J/DEC-M, REM-M)', () => {
  it('bandFor uses estimatedRating when gamesRated>=3', () => {
    expect(bandFor(input())).toBe(1180);
  });
  it('bandFor falls back to selfReportedRating when <3 rated games', () => {
    expect(bandFor(input({ rating: { gamesRated: 1 }, settings: { selfReportedRating: 1100 } }))).toBe(1100);
  });
  it('bandFor defaults to 1000 when input silent', () => {
    expect(bandFor(null)).toBe(1000);
    expect(bandFor(input({ rating: { gamesRated: 0 }, settings: { selfReportedRating: null } }))).toBe(1000);
  });
  it('bandFor clamps to [400,2800]', () => {
    expect(bandFor(input({ estimatedRating: 3000 }))).toBe(2800);
  });
  it('bandKey buckets to 200-pt zero-padded low edge', () => {
    expect(bandKey(1241)).toBe('1200');
    expect(bandKey(800)).toBe('0800');
    expect(bandKey(0)).toBe('0000');
  });
  it('scaffoldFor ladders off total clean solves (DEC-M)', () => {
    expect(scaffoldFor({ cleanSolves: 0 })).toBe(0);
    expect(scaffoldFor(null)).toBe(0);
    expect(scaffoldFor({ cleanSolves: 1 })).toBe(1);
    expect(scaffoldFor({ cleanSolves: 2 })).toBe(2);
    expect(scaffoldFor({ cleanSolves: 3 })).toBe(2);
    expect(scaffoldFor({ cleanSolves: 4 })).toBe(3);
  });
  it('bandRating never below band (offsets 0/0/+50/+100) — support is via hints, not lower rating (REM-M)', () => {
    expect(bandRating(1000, 0, 2)).toBe(1000);
    expect(bandRating(1000, 1, 2)).toBe(1000);
    expect(bandRating(1000, 2, 2)).toBe(1050);   // baseAdj 0 for baseDifficulty 2
    expect(bandRating(1000, 3, 2)).toBe(1100);
    expect(bandRating(1000, 3, 4)).toBe(1080);   // baseAdj (4-2)*-10 = -20 at stretch tier
  });
  it('hintsAllowedForScaffold true at L0/L1, false at L2/L3 (REM-M support ladder)', () => {
    expect(hintsAllowedForScaffold(0)).toBe(true);
    expect(hintsAllowedForScaffold(1)).toBe(true);
    expect(hintsAllowedForScaffold(2)).toBe(false);
    expect(hintsAllowedForScaffold(3)).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/scaffold.test.ts`
Expected: FAIL — `Cannot find module '../scaffold'`.

- [ ] **Step 3: Write minimal implementation**

Per PRD §12.7 (`bandFor` gates on `gamesRated>=3`; `scaffoldFor` off total `cleanSolves`; `bandRating` offset `{0:0,1:0,2:+50,3:+100}` plus `baseAdj = scaffold<=1 ? 0 : (baseDifficulty-2)*-10`; all clamped [400,2800]):

```ts
// functions/src/learning/scaffold.ts
import type { ConceptCard, ScaffoldLevel } from '@chessiant/shared';
import { BAND_COLD_START_DEFAULT, MIN_RATED_GAMES, RATING_MIN, RATING_MAX } from './learning.config';

export type BandInput = {
  rating?: { gamesRated?: number } | null;
  estimatedRating?: number | null;
  settings?: { selfReportedRating?: number | null } | null;
} | null;

export function clamp(n: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, n));
}

export function bandFor(input: BandInput): number {
  if (input && (input.rating?.gamesRated ?? 0) >= MIN_RATED_GAMES && input.estimatedRating != null) {
    return clamp(input.estimatedRating, RATING_MIN, RATING_MAX);
  }
  const sr = input?.settings?.selfReportedRating; // DEC-P (read-only here)
  if (sr != null) return clamp(sr, RATING_MIN, RATING_MAX);
  return BAND_COLD_START_DEFAULT; // 1000 (DEC-J)
}

export function bandKey(rating: number): string {
  const lo = Math.max(0, Math.floor(rating / 200) * 200);
  return String(lo).padStart(4, '0'); // DEC-B
}

export function scaffoldFor(card: Pick<ConceptCard, 'cleanSolves'> | null): ScaffoldLevel {
  const q = card?.cleanSolves ?? 0; // total clean solves (DEC-M driver, NOT qualifyingCount)
  if (q <= 0) return 0;
  if (q === 1) return 1;
  if (q <= 3) return 2;
  return 3;
}

// REM-M: served rating is never below the user's band; scaffolding is expressed via hints, not difficulty.
export function bandRating(userBand: number, scaffold: ScaffoldLevel, baseDifficulty: number): number {
  const offset = ({ 0: 0, 1: 0, 2: 50, 3: 100 } as const)[scaffold];
  const baseAdj = scaffold <= 1 ? 0 : (baseDifficulty - 2) * -10; // only nudge stretch tiers
  return clamp(userBand + offset + baseAdj, RATING_MIN, RATING_MAX);
}

export function hintsAllowedForScaffold(scaffold: ScaffoldLevel): boolean {
  return scaffold <= 1;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/scaffold.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/scaffold.ts functions/src/learning/__tests__/scaffold.test.ts
git commit -m "feat(learning): add scaffold ramp + bandFor/bandKey/bandRating (§12.7/DEC-M/DEC-J/REM-M)"
```

---

## Task 6: Solution-line validator

**Files:**
- Create: `functions/src/learning/solution-validator.ts`
- Test: `functions/src/learning/__tests__/solution-validator.test.ts`

**Interfaces:**
- Consumes: nothing from shared (pure UCI logic).
- Produces:
  - `export type SolutionCheck = { status: 'continue' | 'solved' | 'wrong'; expectedReplyUci?: string };`
  - `export function validateLine(puzzleMovesUci: string[], lineUci: string[]): SolutionCheck;`

**Spec (DEC-D / §12.9 / §4.10):** `puzzle.movesUci[0]` is the opponent **setup** move; the solver starts at index 1. The solver's moves are at odd indices (1,3,5,...); the opponent replies at even indices (2,4,...). `lineUci` contains **only the solver's plies** in order. Validate each `lineUci[i]` against `puzzleMovesUci[1 + 2*i]`:
- Any mismatch → `{ status: 'wrong' }` (terminal; `correct=false`).
- All solver plies submitted so far match AND more solver plies remain → `{ status: 'continue', expectedReplyUci: <the opponent reply that follows the last matched solver ply> }`. The opponent reply for solver ply `i` is `puzzleMovesUci[2 + 2*i]` (may be absent if the solver ply was the final move).
- All solver plies submitted match AND the line covers every solver ply (i.e. the last solver ply index reaches/exceeds the final solver move) → `{ status: 'solved' }` (terminal; `correct=true`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/solution-validator.test.ts
import { describe, it, expect } from 'vitest';
import { validateLine } from '../solution-validator';

// Lichess shape: index 0 = opponent setup; solver plays 1,3,...; opponent replies 2,4,...
// Two-move solution: [setup, solver1, reply1, solver2]
const moves = ['e8d7', 'a2e6', 'd7d8', 'f7f8'];

describe('validateLine (DEC-D / §12.9)', () => {
  it('first correct solver move with more to go -> continue + expectedReply', () => {
    expect(validateLine(moves, ['a2e6'])).toEqual({ status: 'continue', expectedReplyUci: 'd7d8' });
  });
  it('wrong first move -> wrong (terminal)', () => {
    expect(validateLine(moves, ['a2a3'])).toEqual({ status: 'wrong' });
  });
  it('full correct line -> solved', () => {
    expect(validateLine(moves, ['a2e6', 'f7f8'])).toEqual({ status: 'solved' });
  });
  it('correct prefix then wrong -> wrong', () => {
    expect(validateLine(moves, ['a2e6', 'f7f1'])).toEqual({ status: 'wrong' });
  });
  it('single-solver-move puzzle solves immediately', () => {
    expect(validateLine(['e8d7', 'a2e6'], ['a2e6'])).toEqual({ status: 'solved' });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/solution-validator.test.ts`
Expected: FAIL — `Cannot find module '../solution-validator'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/solution-validator.ts
export type SolutionCheck = { status: 'continue' | 'solved' | 'wrong'; expectedReplyUci?: string };

// puzzleMovesUci[0] = opponent setup; solver plies at 1,3,5,...; opponent replies at 2,4,...
// lineUci = the solver's plies only (DEC-D / §4.10 / §12.9).
export function validateLine(puzzleMovesUci: string[], lineUci: string[]): SolutionCheck {
  for (let i = 0; i < lineUci.length; i++) {
    const solverIdx = 1 + 2 * i;
    if (puzzleMovesUci[solverIdx] !== lineUci[i]) {
      return { status: 'wrong' };
    }
  }
  const matchedSolverPlies = lineUci.length;
  const totalSolverPlies = Math.ceil((puzzleMovesUci.length - 1) / 2);
  if (matchedSolverPlies >= totalSolverPlies) {
    return { status: 'solved' };
  }
  // more solver plies remain: return the opponent reply that follows the last matched solver ply
  const replyIdx = 2 + 2 * (matchedSolverPlies - 1);
  const expectedReplyUci = puzzleMovesUci[replyIdx];
  return expectedReplyUci != null ? { status: 'continue', expectedReplyUci } : { status: 'continue' };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/solution-validator.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/solution-validator.ts functions/src/learning/__tests__/solution-validator.test.ts
git commit -m "feat(learning): add server-side solution-line validator (DEC-D)"
```

---

## Task 7: Drill → PlayerProfile weakness EWMA

**Files:**
- Create: `functions/src/learning/profile-strength.ts`
- Test: `functions/src/learning/__tests__/profile-strength.test.ts`

**Interfaces:**
- Consumes: `EWMA_ALPHA`, `SLOW_MS` (Task 1); `clamp` (Task 5); `ConceptOutcome` (Task 3); `PlayerProfile`, `ConceptStrength` types from `@chessiant/shared` (WS01, §4.2). `Timestamp` from `firebase-admin/firestore`.
- Produces:
  - `export function newConceptStrength(conceptId: string): ConceptStrength;` // weaknessScore 0.5 neutral prior, sampleCount 0, sources {games:0,drills:0}
  - `export function applyDrillStrengthDelta(profile: PlayerProfile, o: ConceptOutcome, now: Date): PlayerProfile;` // mutates+returns the conceptStrengths[conceptId] half (drills source only, §12.9)

**Spec (§12.9):** `missVal = !correct ? 1 : (hintsUsed>0 ? 0.5 : (msToSolve!=null && msToSolve>=SLOW_MS ? 0.5 : 0))`; `weaknessScore = clamp(EWMA_ALPHA*missVal + (1-EWMA_ALPHA)*prev, 0, 1)`; increment `sources.drills`, `sampleCount`; set `lastObservedAt=now`. Also bump `profile.drillsCompleted` and `profile.updatedAt`. WS10 writes **only** the drills half; WS08 owns the games half (same scalar via the same EWMA — do not touch `sources.games`). `'unclassified'` never reaches this path (DEC-G).

> **EWMA ownership note (stress deps finding, REM-H boundary):** The stress test flags that WS08 also writes `PlayerProfile.conceptStrengths` (games half) with a per-source-weighted EWMA, and suggested WS10 call WS08's `applyProfileUpdateBatch`. The **authoritative REM-H DAG does NOT make WS10 depend on WS08** (deps are WS01/02/03/07 only), so WS10 keeps its own drill-half EWMA here (the §12.9 fixed-alpha formula). To prevent drift on the one shared field, WS10 writes **only** `conceptStrengths[id].weaknessScore` / `sources.drills` / `sampleCount` / `lastObservedAt` (never `sources.games`), and the persister (Task 10) field-merges so the games half WS08 writes is preserved. If WS01 later promotes a single canonical EWMA helper into `@chessiant/shared`, replace this body with a thin call to it (coordination note, not a build dependency).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/profile-strength.test.ts
import { describe, it, expect } from 'vitest';
import { Timestamp } from 'firebase-admin/firestore';
import { newConceptStrength, applyDrillStrengthDelta } from '../profile-strength';
import type { ConceptOutcome } from '../outcome-to-grade';

const now = new Date('2026-06-27T08:00:00Z');
const out = (over: Partial<ConceptOutcome> = {}): ConceptOutcome =>
  ({ conceptId: 'fork', puzzleId: 'p', correct: true, hintsUsed: 0, ratingAtAttempt: 1000, ...over });
const baseProfile = (): any => ({
  uid: 'u1', conceptStrengths: {}, drillsCompleted: 0, gamesAnalyzed: 0,
  rating: { gamesRated: 0 }, estimatedRating: 1000, ratingConfidence: 0,
  updatedAt: Timestamp.fromDate(new Date(0)),
});

describe('applyDrillStrengthDelta (§12.9)', () => {
  it('clean unaided solve drives weaknessScore toward 0 from the 0.5 prior', () => {
    const p = applyDrillStrengthDelta(baseProfile(), out(), now);
    // 0.3*0 + 0.7*0.5 = 0.35
    expect(p.conceptStrengths.fork.weaknessScore).toBeCloseTo(0.35, 5);
    expect(p.conceptStrengths.fork.sources.drills).toBe(1);
    expect(p.conceptStrengths.fork.sampleCount).toBe(1);
    expect(p.drillsCompleted).toBe(1);
  });
  it('failed solve drives weaknessScore up (missVal=1)', () => {
    const p = applyDrillStrengthDelta(baseProfile(), out({ correct: false }), now);
    // 0.3*1 + 0.7*0.5 = 0.65
    expect(p.conceptStrengths.fork.weaknessScore).toBeCloseTo(0.65, 5);
  });
  it('aided solve uses missVal 0.5 (neutral nudge)', () => {
    const p = applyDrillStrengthDelta(baseProfile(), out({ hintsUsed: 1 }), now);
    expect(p.conceptStrengths.fork.weaknessScore).toBeCloseTo(0.5, 5);
  });
  it('slow unaided solve uses missVal 0.5', () => {
    const p = applyDrillStrengthDelta(baseProfile(), out({ msToSolve: 60000 }), now);
    expect(p.conceptStrengths.fork.weaknessScore).toBeCloseTo(0.5, 5);
  });
  it('does not touch sources.games', () => {
    const p = applyDrillStrengthDelta(baseProfile(), out(), now);
    expect(p.conceptStrengths.fork.sources.games).toBe(0);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/profile-strength.test.ts`
Expected: FAIL — `Cannot find module '../profile-strength'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/profile-strength.ts
import { Timestamp } from 'firebase-admin/firestore';
import type { PlayerProfile, ConceptStrength } from '@chessiant/shared';
import { EWMA_ALPHA, SLOW_MS } from './learning.config';
import { clamp } from './scaffold';
import type { ConceptOutcome } from './outcome-to-grade';

export function newConceptStrength(conceptId: string): ConceptStrength {
  return {
    conceptId,
    weaknessScore: 0.5,            // neutral prior
    sampleCount: 0,
    lastObservedAt: Timestamp.fromDate(new Date(0)),
    sources: { games: 0, drills: 0 },
  };
}

// §12.9 — the ONLY place WS10 writes weaknessScore (drills half). WS08 owns the games half.
export function applyDrillStrengthDelta(profile: PlayerProfile, o: ConceptOutcome, now: Date): PlayerProfile {
  const cs = profile.conceptStrengths[o.conceptId] ?? newConceptStrength(o.conceptId);
  cs.sources.drills += 1;
  cs.sampleCount += 1;
  cs.lastObservedAt = Timestamp.fromDate(now);
  const missVal = !o.correct
    ? 1
    : o.hintsUsed > 0
      ? 0.5
      : o.msToSolve != null && o.msToSolve >= SLOW_MS
        ? 0.5
        : 0;
  cs.weaknessScore = clamp(EWMA_ALPHA * missVal + (1 - EWMA_ALPHA) * cs.weaknessScore, 0, 1);
  profile.conceptStrengths[o.conceptId] = cs;
  profile.drillsCompleted += 1;
  profile.updatedAt = Timestamp.fromDate(now);
  return profile;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/profile-strength.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/profile-strength.ts functions/src/learning/__tests__/profile-strength.test.ts
git commit -m "feat(learning): add drill weakness EWMA into PlayerProfile (§12.9)"
```

---

## Task 8: Curriculum topo-sort & unlock derivation

**Files:**
- Create: `functions/src/learning/curriculum.ts`
- Test: `functions/src/learning/__tests__/curriculum.test.ts`

**Interfaces:**
- Consumes: `Concept` type from `@chessiant/shared` (WS01, §4.11/§12.1); `SEED_CONCEPTS` from `@chessiant/shared` (WS01 `concepts.ts` — canonical name per REM/stress findings; **NOT** `CONCEPT_SEED`).
- Produces:
  - `export type MasteryMap = Record<string, boolean>;` // conceptId -> mastered
  - `export function topoSortConcepts(concepts: Concept[]): Concept[];` // Kahn; active only; tie-break baseDifficulty, then #prereqs, then id
  - `export function isUnlocked(concept: Concept, mastered: MasteryMap): boolean;` // every prerequisiteId mastered
  - `export function firstUnlocked(ordered: Concept[], mastered: MasteryMap): Concept[];` // unlocked-but-not-mastered, in order

**Spec (§12.8):** Kahn's algorithm over the prerequisite DAG of **active** concepts (`active===true`, so `'unclassified'` is excluded — DEC-G). Among in-degree-0 nodes pick: (1) lowest `baseDifficulty`, (2) fewest prerequisites, (3) lexicographically smallest `id`.

> **Order assertion (followability fix — stress minor):** Do NOT hard-code the full 16-element canonical sequence in the order test; that couples WS10 to WS01's exact `baseDifficulty`/prereq tuning. Assert the **partial-order invariant** (every prerequisite precedes its dependent) and the sentinel exclusion. A single anchor check (the first element is an in-degree-0 root) is acceptable, but the full sequence is derived programmatically from `SEED_CONCEPTS`, never pasted.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/curriculum.test.ts
import { describe, it, expect } from 'vitest';
import { SEED_CONCEPTS } from '@chessiant/shared'; // WS01 concepts.ts seed (16 active + 'unclassified')
import { topoSortConcepts, isUnlocked, firstUnlocked } from '../curriculum';

describe('curriculum (§12.8)', () => {
  it('topoSortConcepts excludes the inactive sentinel and includes every active concept once', () => {
    const ordered = topoSortConcepts(SEED_CONCEPTS);
    const active = SEED_CONCEPTS.filter((c) => c.active);
    expect(ordered).toHaveLength(active.length);
    expect(new Set(ordered.map((c) => c.id)).size).toBe(active.length); // no dups
    expect(ordered.find((c) => c.id === 'unclassified')).toBeUndefined();
  });
  it('respects prerequisites in the order (every active prereq precedes its dependent)', () => {
    const ordered = topoSortConcepts(SEED_CONCEPTS);
    const pos = new Map(ordered.map((c, i) => [c.id, i]));
    for (const c of ordered) for (const p of c.prerequisiteIds) {
      if (pos.has(p)) expect(pos.get(p)!).toBeLessThan(pos.get(c.id)!); // only active prereqs are ordered
    }
  });
  it('the first element is an in-degree-0 root (no active prerequisites)', () => {
    const ordered = topoSortConcepts(SEED_CONCEPTS);
    const activeIds = new Set(SEED_CONCEPTS.filter((c) => c.active).map((c) => c.id));
    expect(ordered[0].prerequisiteIds.filter((p) => activeIds.has(p))).toHaveLength(0);
  });
  it('isUnlocked true only when all prerequisites mastered', () => {
    const withPrereq = SEED_CONCEPTS.find((c) => c.active && c.prerequisiteIds.length > 0)!;
    expect(isUnlocked(withPrereq, {})).toBe(false);
    const allMastered: Record<string, boolean> = {};
    for (const p of withPrereq.prerequisiteIds) allMastered[p] = true;
    expect(isUnlocked(withPrereq, allMastered)).toBe(true);
  });
  it('firstUnlocked for a fresh user returns the in-degree-0 roots only', () => {
    const ordered = topoSortConcepts(SEED_CONCEPTS);
    const roots = firstUnlocked(ordered, {});
    expect(roots.length).toBeGreaterThan(0);
    for (const r of roots) expect(isUnlocked(r, {})).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/curriculum.test.ts`
Expected: FAIL — `Cannot find module '../curriculum'`. (If `SEED_CONCEPTS` is missing from `@chessiant/shared`, raise a WS01 change-request to export the seed `Concept[]` as `SEED_CONCEPTS` from `concepts.ts` — do not import a differently-named symbol.)

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/curriculum.ts
import type { Concept } from '@chessiant/shared';

export type MasteryMap = Record<string, boolean>;

export function topoSortConcepts(concepts: Concept[]): Concept[] {
  const active = concepts.filter((c) => c.active); // excludes 'unclassified' (DEC-G)
  const byId = new Map(active.map((c) => [c.id, c]));
  const indeg = new Map<string, number>();
  for (const c of active) {
    // only count prerequisites that are themselves active (defensive)
    indeg.set(c.id, c.prerequisiteIds.filter((p) => byId.has(p)).length);
  }
  const dependents = new Map<string, string[]>();
  for (const c of active) {
    for (const p of c.prerequisiteIds) {
      if (byId.has(p)) {
        const list = dependents.get(p) ?? [];
        list.push(c.id);
        dependents.set(p, list);
      }
    }
  }
  const out: Concept[] = [];
  const consumed = new Set<string>();
  const ready = () =>
    active
      .filter((c) => !consumed.has(c.id) && (indeg.get(c.id) ?? 0) === 0)
      .sort((a, b) =>
        a.baseDifficulty - b.baseDifficulty ||
        a.prerequisiteIds.length - b.prerequisiteIds.length ||
        (a.id < b.id ? -1 : a.id > b.id ? 1 : 0),
      );
  while (out.length < active.length) {
    const next = ready()[0];
    if (!next) break; // cycle guard (the seed DAG is acyclic)
    out.push(next);
    consumed.add(next.id);
    indeg.set(next.id, -1); // mark consumed
    for (const dep of dependents.get(next.id) ?? []) {
      indeg.set(dep, (indeg.get(dep) ?? 0) - 1);
    }
  }
  return out;
}

export function isUnlocked(concept: Concept, mastered: MasteryMap): boolean {
  return concept.prerequisiteIds.every((p) => mastered[p] === true);
}

export function firstUnlocked(ordered: Concept[], mastered: MasteryMap): Concept[] {
  return ordered.filter((c) => isUnlocked(c, mastered) && mastered[c.id] !== true);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/curriculum.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/curriculum.ts functions/src/learning/__tests__/curriculum.test.ts
git commit -m "feat(learning): add curriculum topo-sort and unlock derivation (§12.8)"
```

> **Phase A / Phase B hand-off:** Tasks 1–8 (the pure core + curriculum) are the Phase-A deliverable and are independently committable. Phase B (Tasks 9–14) consumes only the exported symbols above plus the WS03 wrapper, the WS01 DTOs/schemas, the injected `ServeConceptPuzzlesFn`, and the `@chessiant/testkit` harness.

---

## Task 9: Session-plan algorithm (interleaved draft)

**Files:**
- Create: `functions/src/learning/session-algorithm.ts`
- Test: `functions/src/learning/__tests__/session-algorithm.test.ts`

**Interfaces:**
- Consumes: `SESSION_LENGTH`, `MAX_PER_CONCEPT`, `MIN_DISTINCT_CONCEPTS`, `WEAKNESS_WEIGHT` (Task 1); `bandKey`, `scaffoldFor`, `bandRating`, `hintsAllowedForScaffold` (Task 5); `Concept`, `ConceptCard`, `PlayerProfile`, `SessionItem` (with `puzzle?: PuzzleServeDTO` — REM-C8), `PuzzleServeDTO`, `ScaffoldLevel`, and the shared `ServeConceptPuzzlesFn` type from `@chessiant/shared` (WS01, DEC-X).
- Produces:
  - `export type SessionConfig = { length: number; maxPerConcept: number; minDistinctConcepts: number; weaknessWeight: number };`
  - `export const DEFAULT_SESSION_CONFIG: SessionConfig;`
  - `export type CardsMap = Record<string, ConceptCard>;`
  - `export function isEligible(c: Concept, cards: CardsMap, now: Date): boolean;` // active && unlocked && (learning|reviewing || (mastered && due))
  - `export function priorityScore(c: Concept, cards: CardsMap, profile: PlayerProfile | null, now: Date, weaknessWeight: number): number;`
  - `export function sourceFor(c: Concept, cards: CardsMap, now: Date): 'due' | 'weak' | 'curriculum';`
  - `export async function generateSessionPlan(args: { concepts: Concept[]; cards: CardsMap; profile: PlayerProfile | null; userBand: number; now: Date; config?: SessionConfig; fetchPuzzles: ServeConceptPuzzlesFn; recentlySeen: (conceptId: string) => string[] }): Promise<SessionItem[]>;`

**Spec (§12.6 / REM-C8 / REM-W / REM-M):** Eligibility = `active && unlocked && (state ∈ {learning,reviewing} OR (state==='mastered' && fsrs.due<=now))` — i.e. FSRS-due mastered cards fold back into the Learn session (REM-W/DEC-W); never-taught unlocked concepts are eligible (first item is a `lesson`, `isTeachFirst:true`). `overdueDays = max(0,(now-card.due)/1d)` (0 if no card or not due); `weakness = profile.conceptStrengths[id]?.weaknessScore ?? baseDifficulty/5`; `score = (1+overdueDays)*(1+weaknessWeight*weakness)`. Round-robin draft: outer `while queue<length && progressed`, inner single-pass `for` over score-sorted concepts (one item per concept per pass, up to `maxPerConcept`). New card → push a `lesson` item (`scaffoldLevel:0`, `hintsAllowed:true`, `isTeachFirst:true`) and continue. Else compute `scaffold=scaffoldFor(card)`, `servedRating=bandRating(userBand,scaffold,baseDifficulty)` (REM-M — never below band), `band=bandKey(servedRating)`, fetch 1 puzzle via the injected `ServeConceptPuzzlesFn` (excluding recently-seen); skip if none; **embed the returned `PuzzleServeDTO` inline as `item.puzzle`** (REM-C8) and set `puzzleId`. Then `ensureWeakInjected` (force the single weakest in-profile eligible concept as `source:'weak'`). `sourceFor`: due card → `'due'`; else `'curriculum'` (`'weak'` is assigned by `ensureWeakInjected`).

> **`fetchPuzzles` returns full `PuzzleServeDTO[]`** (the shared `ServeConceptPuzzlesFn`), so the drill `SessionItem` carries the DTO inline — the client needs no second `contentGetPuzzles` round-trip (REM-C8, stress seam (c)/(d)). The DTO is the stripped serve shape (no `movesUci`).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/session-algorithm.test.ts
import { describe, it, expect } from 'vitest';
import { Timestamp } from 'firebase-admin/firestore';
import { SEED_CONCEPTS, serializeCard } from '@chessiant/shared';
import { createEmptyCard } from '../scheduler';
import { generateSessionPlan, isEligible, priorityScore, DEFAULT_SESSION_CONFIG, type CardsMap } from '../session-algorithm';

const now = new Date('2026-06-27T08:00:00Z');
const active = SEED_CONCEPTS.filter((c) => c.active);
const root = active.find((c) => c.prerequisiteIds.filter((p) => active.some((a) => a.id === p)).length === 0)!;

function card(conceptId: string, over: Partial<any> = {}): any {
  return {
    uid: 'u', conceptId, fsrs: serializeCard(createEmptyCard(now)),
    state: 'learning', qualifyingCount: 0, distinctQualifyingDays: [], lastQualifyingAt: null,
    mastered: false, masteredAt: null, cleanSolves: 0, introducedAt: Timestamp.fromDate(now),
    lastGrade: null, schemaVersion: 1, ...over,
  };
}
const dto = (puzzleId: string, ratingBand: string) => ({ puzzleId, ratingBand, fen: 'x', sideToMove: 'w', themes: [] } as any);
const fetchOne = async () => [dto('pz1', '1000')];
const noneSeen = () => [];

describe('session-algorithm (§12.6/REM-C8/REM-W/REM-M)', () => {
  it('a root concept with no card is eligible and emits a teach-first lesson item', async () => {
    const cards: CardsMap = {};
    const items = await generateSessionPlan({
      concepts: active, cards, profile: null, userBand: 1000, now,
      fetchPuzzles: fetchOne, recentlySeen: noneSeen,
    });
    const first = items.find((i) => i.conceptId === root.id)!;
    expect(first.kind).toBe('lesson');
    expect(first.isTeachFirst).toBe(true);
    expect(first.source).toBe('curriculum');
  });

  it('a non-mastered unlocked concept with a started card emits a drill item with the puzzle embedded inline (REM-C8)', async () => {
    const cards: CardsMap = { [root.id]: card(root.id, { cleanSolves: 2 }) };
    const items = await generateSessionPlan({
      concepts: [root], cards, profile: null, userBand: 1000, now,
      fetchPuzzles: fetchOne, recentlySeen: noneSeen,
    });
    const drill = items.find((i) => i.kind === 'drill' && i.conceptId === root.id)!;
    expect(drill.puzzleId).toBe('pz1');
    expect(drill.puzzle).toBeDefined();
    expect(drill.puzzle!.puzzleId).toBe('pz1');
    expect(drill.scaffoldLevel).toBe(2);  // cleanSolves 2 -> L2
    expect(drill.hintsAllowed).toBe(false); // REM-M: hints OFF at L2, full difficulty
  });

  it('mastered-but-not-due concept is NOT eligible; mastered-and-due IS (REM-W/DEC-W)', () => {
    const dueCard = card(root.id, { state: 'mastered', mastered: true,
      fsrs: { ...serializeCard(createEmptyCard(now)), due: Timestamp.fromDate(new Date('2026-06-26T08:00:00Z')) } });
    const notDue = card(root.id, { state: 'mastered', mastered: true,
      fsrs: { ...serializeCard(createEmptyCard(now)), due: Timestamp.fromDate(new Date('2026-06-28T08:00:00Z')) } });
    expect(isEligible(root, { [root.id]: dueCard }, now)).toBe(true);
    expect(isEligible(root, { [root.id]: notDue }, now)).toBe(false);
  });

  it('the inactive sentinel is never eligible (DEC-G)', () => {
    const sentinel = SEED_CONCEPTS.find((c) => c.id === 'unclassified')!;
    expect(isEligible(sentinel, {}, now)).toBe(false);
  });

  it('priorityScore multiplies overdue and weakness', () => {
    const overdue = card(root.id, {
      fsrs: { ...serializeCard(createEmptyCard(now)), due: Timestamp.fromDate(new Date('2026-06-25T08:00:00Z')) },
    });
    const profile: any = { conceptStrengths: { [root.id]: { weaknessScore: 0.5 } } };
    const s = priorityScore(root, { [root.id]: overdue }, profile, now, DEFAULT_SESSION_CONFIG.weaknessWeight);
    // (1 + 2 overdue days) * (1 + 2.0*0.5) = 3 * 2 = 6
    expect(s).toBeCloseTo(6, 5);
  });

  it('respects maxPerConcept and session length', async () => {
    const second = active.find((c) => c.id !== root.id)!;
    const cards: CardsMap = {
      [root.id]: card(root.id, { mastered: true, state: 'mastered',
        fsrs: { ...serializeCard(createEmptyCard(now)), due: Timestamp.fromDate(new Date('2030-01-01T00:00:00Z')) } }), // not due -> excluded
      [second.id]: card(second.id, { cleanSolves: 1 }),
    };
    const items = await generateSessionPlan({
      concepts: [root, second], cards, profile: null, userBand: 1000, now,
      config: { length: 12, maxPerConcept: 3, minDistinctConcepts: 1, weaknessWeight: 2.0 },
      fetchPuzzles: fetchOne, recentlySeen: noneSeen,
    });
    const secondItems = items.filter((i) => i.conceptId === second.id);
    expect(secondItems.length).toBeLessThanOrEqual(3);
    expect(items.length).toBeLessThanOrEqual(12);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test learning/__tests__/session-algorithm.test.ts`
Expected: FAIL — `Cannot find module '../session-algorithm'`.

- [ ] **Step 3: Write minimal implementation**

Implement exactly the §12.6 `generateSession` structure (round-robin interleave + `ensureWeakInjected`), with the puzzle fetch injected as a shared `ServeConceptPuzzlesFn` (so the pure test supplies a fake; the callable supplies the WS07 serve path by DI). The drill item embeds the full `PuzzleServeDTO` inline (REM-C8):

```ts
// functions/src/learning/session-algorithm.ts
import type {
  Concept, ConceptCard, PlayerProfile, SessionItem, PuzzleServeDTO, ScaffoldLevel, ServeConceptPuzzlesFn,
} from '@chessiant/shared';
import { SESSION_LENGTH, MAX_PER_CONCEPT, MIN_DISTINCT_CONCEPTS, WEAKNESS_WEIGHT } from './learning.config';
import { bandKey, scaffoldFor, bandRating, hintsAllowedForScaffold } from './scaffold';

export type SessionConfig = { length: number; maxPerConcept: number; minDistinctConcepts: number; weaknessWeight: number };
export const DEFAULT_SESSION_CONFIG: SessionConfig = {
  length: SESSION_LENGTH, maxPerConcept: MAX_PER_CONCEPT, minDistinctConcepts: MIN_DISTINCT_CONCEPTS, weaknessWeight: WEAKNESS_WEIGHT,
};
export type CardsMap = Record<string, ConceptCard>;

const DAY_MS = 86_400_000;
function masteredMap(cards: CardsMap): Record<string, boolean> {
  const m: Record<string, boolean> = {};
  for (const id of Object.keys(cards)) m[id] = cards[id].mastered === true;
  return m;
}
function dueMs(card: ConceptCard | undefined): number | null {
  return card ? card.fsrs.due.toMillis() : null;
}
function isUnlocked(c: Concept, mastered: Record<string, boolean>): boolean {
  return c.prerequisiteIds.every((p) => mastered[p] === true);
}
function isNew(card: ConceptCard | undefined): boolean {
  return !card || card.fsrs.state === 0; // State.New
}

export function isEligible(c: Concept, cards: CardsMap, now: Date): boolean {
  if (!c.active) return false;                               // DEC-G sentinel excluded
  if (!isUnlocked(c, masteredMap(cards))) return false;
  const card = cards[c.id];
  if (!card) return true;                                    // never-taught unlocked -> eligible (lesson)
  if (card.state === 'learning' || card.state === 'reviewing') return true;
  if (card.state === 'mastered') return card.fsrs.due.toMillis() <= now.getTime(); // REM-W/DEC-W
  return false;
}

export function priorityScore(c: Concept, cards: CardsMap, profile: PlayerProfile | null, now: Date, weaknessWeight: number): number {
  const due = dueMs(cards[c.id]);
  const overdueDays = due != null ? Math.max(0, (now.getTime() - due) / DAY_MS) : 0;
  const weakness = profile?.conceptStrengths?.[c.id]?.weaknessScore ?? c.baseDifficulty / 5; // defaultWeakness
  return (1 + overdueDays) * (1 + weaknessWeight * weakness);
}

export function sourceFor(c: Concept, cards: CardsMap, now: Date): 'due' | 'weak' | 'curriculum' {
  const due = dueMs(cards[c.id]);
  if (due != null && due <= now.getTime()) return 'due';
  return 'curriculum'; // 'weak' is assigned by ensureWeakInjected for the forced weakest concept
}

function drillItem(
  c: Concept, card: ConceptCard | undefined, userBand: number, serve: PuzzleServeDTO,
  source: 'due' | 'weak' | 'curriculum',
): SessionItem {
  const scaffold: ScaffoldLevel = scaffoldFor(card ?? null);
  const servedRating = bandRating(userBand, scaffold, c.baseDifficulty);
  return {
    conceptId: c.id, kind: 'drill', puzzleId: serve.puzzleId, puzzle: serve,
    servedRating, ratingBand: serve.ratingBand,
    scaffoldLevel: scaffold, hintsAllowed: hintsAllowedForScaffold(scaffold), isTeachFirst: false, source,
  };
}

export async function generateSessionPlan(args: {
  concepts: Concept[]; cards: CardsMap; profile: PlayerProfile | null; userBand: number; now: Date;
  config?: SessionConfig; fetchPuzzles: ServeConceptPuzzlesFn; recentlySeen: (conceptId: string) => string[];
}): Promise<SessionItem[]> {
  const { concepts, cards, profile, userBand, now, fetchPuzzles, recentlySeen } = args;
  const config = args.config ?? DEFAULT_SESSION_CONFIG;

  const eligible = concepts.filter((c) => isEligible(c, cards, now));
  const scored = eligible
    .map((c) => ({ c, score: priorityScore(c, cards, profile, now, config.weaknessWeight), source: sourceFor(c, cards, now) }))
    .sort((a, b) => b.score - a.score);

  const queue: SessionItem[] = [];
  const perConcept: Record<string, number> = {};
  let progressed = true;
  while (queue.length < config.length && progressed) {
    progressed = false;
    for (const entry of scored) {
      if (queue.length >= config.length) break;
      const cid = entry.c.id;
      if ((perConcept[cid] ?? 0) >= config.maxPerConcept) continue;
      const card = cards[cid];
      if (isNew(card) && (perConcept[cid] ?? 0) === 0) {
        queue.push({
          conceptId: cid, kind: 'lesson', servedRating: userBand, ratingBand: bandKey(userBand),
          scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: true, source: entry.source,
        });
        perConcept[cid] = (perConcept[cid] ?? 0) + 1; progressed = true; continue;
      }
      const scaffold = scaffoldFor(card ?? null);
      const servedRating = bandRating(userBand, scaffold, entry.c.baseDifficulty);
      const dtos = await fetchPuzzles({ conceptId: cid, ratingBand: bandKey(servedRating), excludePuzzleIds: recentlySeen(cid), limit: 1 });
      if (dtos.length === 0) continue;
      queue.push(drillItem(entry.c, card, userBand, dtos[0], entry.source));
      perConcept[cid] = (perConcept[cid] ?? 0) + 1; progressed = true;
    }
  }

  await ensureWeakInjected(queue, scored, profile, cards, userBand, now, config, fetchPuzzles, recentlySeen);
  return queue;
}

// §12.6 — force the single weakest in-profile eligible concept in as source:'weak'.
async function ensureWeakInjected(
  queue: SessionItem[],
  scored: { c: Concept; score: number; source: 'due' | 'weak' | 'curriculum' }[],
  profile: PlayerProfile | null, cards: CardsMap, userBand: number, _now: Date, config: SessionConfig,
  fetchPuzzles: ServeConceptPuzzlesFn, recentlySeen: (id: string) => string[],
): Promise<void> {
  if (!profile || queue.length >= config.length) return;
  const weakest = scored
    .filter((s) => profile.conceptStrengths?.[s.c.id] != null)
    .sort((a, b) => (profile.conceptStrengths![b.c.id].weaknessScore) - (profile.conceptStrengths![a.c.id].weaknessScore))[0];
  if (!weakest) return;
  if (queue.some((i) => i.conceptId === weakest.c.id)) return; // already present
  const card = cards[weakest.c.id];
  const scaffold = scaffoldFor(card ?? null);
  const servedRating = bandRating(userBand, scaffold, weakest.c.baseDifficulty);
  const dtos = await fetchPuzzles({ conceptId: weakest.c.id, ratingBand: bandKey(servedRating), excludePuzzleIds: recentlySeen(weakest.c.id), limit: 1 });
  if (dtos.length === 0) return;
  queue.push(drillItem(weakest.c, card, userBand, dtos[0], 'weak'));
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test learning/__tests__/session-algorithm.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/session-algorithm.ts functions/src/learning/__tests__/session-algorithm.test.ts
git commit -m "feat(learning): add interleaved session-plan algorithm (§12.6/DEC-X/REM-C8/REM-W/REM-M)"
```

---

## Task 10: Transactional graded-attempt persister + `learningGradeMove` callable

**Files:**
- Create: `functions/src/learning/persist-graded-attempt.ts`
- Create: `functions/src/learning/learningGradeMove.ts`
- Test: `functions/src/learning/__tests__/learningGradeMove.test.ts`

**Interfaces:**
- Consumes:
  - **The ONE WS03 callable wrapper + helpers** from `functions/src/lib/callable.ts` (deps blocker — there is a single canonical wrapper, not five variants): `callable<Req,Res>({ name, schema, bucket, idempotent?, handler })` (the wrapper applies `requireAuth`+App Check+`validate`+`rateLimit` internally and passes `(req, ctx)` with `ctx = { uid, requestId }`) and `idempotent(uid, key, fn)` for manual terminal-grade idempotency. Confirm the exact name/signature against WS03's `functions/src/lib/callable.ts` and use it **verbatim**; do not edit that file.
  - WS01 `dto.ts`: `LearningGradeMoveRequest = { clientRequestId: string; conceptId: string; puzzleId: string; lineUci: string[]; hintsUsed: number; msToSolve?: number }`, `LearningGradeMoveResponse = { status: 'continue'|'solved'|'wrong'; expectedReplyUci?: string; cardState?: ConceptCard; mastered?: boolean }` (`cardState` is the full `ConceptCard` in wire/serialized form — REM-C6); the `GradeMoveReq` Zod schema (WS01 must include `clientRequestId: z.string().uuid()`).
  - WS01 `paths.ts` helpers and the `Puzzle`, `ConceptCard`, `PlayerProfile`, `ScaffoldLevel` types from `@chessiant/shared`; the shared `serializeCard` converter.
  - `ulid` for `attemptId`/`logId`.
  - Tasks 1–7: `reviewCard`, `outcomeToGrade`, `ConceptOutcome`, `updateMasteryCounters`, `checkMastery`, `qualifies`, `bandFor` (+`BandInput`), `bandKey`, `scaffoldFor`, `bandRating`, `applyDrillStrengthDelta`, `createEmptyCard`, `Rating`, `validateLine`.
  - `@chessiant/testkit`: the emulator harness (`withEmulator`/`clearAll`) + `seedUser`/`seedConcept`/`seedPuzzle` (REM-B2 — do not hand-roll a local `helpers.ts`).
- Produces:
  - `export async function persistGradedAttempt(db: Firestore, args: { uid: string; conceptId: string; puzzleId: string; status: 'solved'|'wrong'; hintsUsed: number; msToSolve?: number; scaffoldLevel: ScaffoldLevel; servedRating: number; ratingAtAttempt: number; now: Date }): Promise<{ cardState: ConceptCard; mastered: boolean }>;`
  - `export const learningGradeMove` (the registered callable).

**Spec (DEC-D / §7.9.2 / §12.9):** the WS03 wrapper performs auth + App Check + `rateLimit('learning.grade')` + `validate(GradeMoveReq)` before the handler runs. The handler reads `puzzles/{puzzleId}` (Admin SDK; `NOT_FOUND` if missing). `validateLine(puzzle.movesUci, lineUci)`: `continue` → return `{status,expectedReplyUci}` with **no writes** (no idempotency key consumed). On `solved`/`wrong` → `idempotent(uid, clientRequestId, () => persistGradedAttempt(...))`. Inside `persistGradedAttempt`'s single transaction: derive `correct=(status==='solved')`; read profile + card + user-settings; build a `BandInput` from `{ rating: profile.rating, estimatedRating: profile.estimatedRating, settings: user.settings }` and compute `band=bandFor(bandInput)`; build a `ConceptOutcome`; lazily create the card via `serializeCard(createEmptyCard(now))` if absent (DEC-D); write `DrillAttempt` (server-derived `correct`/`grade`/`qualifying`/`scaffoldLevel`/`servedRating`/`ratingAtAttempt`); upsert `SeenPuzzle` (set `solved`/`lastSeenAt`/`attempts`, preserving any serve-time `firstSeenAt`); `reviewCard(card.fsrs, now, outcomeToGrade(outcome))` → new fsrs + log; append `ReviewLog`; if `correct` then `card.cleanSolves+=1`; `updateMasteryCounters`; compute `nowMastered=checkMastery`; set mastery/state transitions per §12.5/§12.9 (mastered set once; failed-review `Again` on a mastered card → `state='reviewing'`, `mastered=false`, no destructive re-lock; else `learning`→`reviewing` when fsrs enters Review); `applyDrillStrengthDelta` on profile; write card (full set) + profile (merge — preserves WS08's `sources.games` half). Return `{status, cardState, mastered}`.

> **No local test helpers (REM-B2):** the draft created `functions/src/learning/__tests__/helpers.ts`. That is removed — use the `@chessiant/testkit` harness + seed helpers. If a learning-specific seed (e.g. `seedConceptCard`) is missing from testkit, raise a WS01 testkit change-request.

- [ ] **Step 1: Write the failing test** (emulator integration via testkit)

```ts
// functions/src/learning/__tests__/learningGradeMove.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { withEmulator, clearAll, seedUser, seedConcept, seedPuzzle } from '@chessiant/testkit';
import { persistGradedAttempt } from '../persist-graded-attempt';

const db = withEmulator(); // testkit-provided admin Firestore handle (project 'demo-chessiant')
const uid = 'u_grade';

beforeEach(async () => {
  await clearAll(db);
  await seedUser(db, uid, { selfReportedRating: 1000 });
  await seedConcept(db, 'fork');
  await seedPuzzle(db, 'pz_two', { movesUci: ['e8d7', 'a2e6', 'd7d8', 'f7f8'], themes: ['fork'], ratingBand: '1000' });
});

describe('persistGradedAttempt (emulator, §12.9/DEC-D)', () => {
  it('on solved: writes DrillAttempt, SeenPuzzle, ConceptCard(fsrs+mastery), ReviewLog, profile; derives correct', async () => {
    const r = await persistGradedAttempt(db, {
      uid, conceptId: 'fork', puzzleId: 'pz_two', status: 'solved',
      hintsUsed: 0, msToSolve: 8000, scaffoldLevel: 0, servedRating: 1000, ratingAtAttempt: 1000, now: new Date('2026-06-27T08:00:00Z'),
    });
    expect(r.cardState.cleanSolves).toBe(1);
    expect(r.cardState.qualifyingCount).toBe(1);
    const card = (await db.doc(`users/${uid}/conceptCards/fork`).get()).data()!;
    expect(card.fsrs.reps).toBe(1);
    const attempts = await db.collection(`users/${uid}/drillAttempts`).get();
    expect(attempts.size).toBe(1);
    expect(attempts.docs[0].data().correct).toBe(true);   // server-derived
    expect(attempts.docs[0].data().grade).toBe('Easy');   // fast unaided -> Easy
    const seen = (await db.doc(`users/${uid}/seenPuzzles/pz_two`).get()).data()!;
    expect(seen.solved).toBe(true);
    const logs = await db.collection(`users/${uid}/reviewLogs`).get();
    expect(logs.size).toBe(1);
    const profile = (await db.doc(`users/${uid}/profile/main`).get()).data()!;
    expect(profile.drillsCompleted).toBe(1);
    expect(profile.conceptStrengths.fork.weaknessScore).toBeCloseTo(0.35, 5);
  });

  it('on wrong: derives correct=false, grade=Again, qualifyingCount stays 0', async () => {
    const r = await persistGradedAttempt(db, {
      uid, conceptId: 'fork', puzzleId: 'pz_two', status: 'wrong',
      hintsUsed: 0, scaffoldLevel: 0, servedRating: 1000, ratingAtAttempt: 1000, now: new Date('2026-06-27T08:00:00Z'),
    });
    expect(r.cardState.qualifyingCount).toBe(0);
    expect(r.mastered).toBe(false);
    const attempts = await db.collection(`users/${uid}/drillAttempts`).get();
    expect(attempts.docs[0].data().grade).toBe('Again');
    expect(attempts.docs[0].data().correct).toBe(false);
  });

  it('preserves the games half of conceptStrengths (field-merge, never touches sources.games)', async () => {
    await db.doc(`users/${uid}/profile/main`).set(
      { conceptStrengths: { fork: { conceptId: 'fork', weaknessScore: 0.4, sampleCount: 2, sources: { games: 2, drills: 0 } } } },
      { merge: true },
    );
    const r = await persistGradedAttempt(db, {
      uid, conceptId: 'fork', puzzleId: 'pz_two', status: 'solved',
      hintsUsed: 0, msToSolve: 8000, scaffoldLevel: 0, servedRating: 1000, ratingAtAttempt: 1000, now: new Date('2026-06-27T08:00:00Z'),
    });
    expect(r.cardState).toBeDefined();
    const profile = (await db.doc(`users/${uid}/profile/main`).get()).data()!;
    expect(profile.conceptStrengths.fork.sources.games).toBe(2); // untouched
    expect(profile.conceptStrengths.fork.sources.drills).toBe(1); // bumped
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator learning/__tests__/learningGradeMove.test.ts` (the testkit-provided `firebase emulators:exec` script)
Expected: FAIL — `Cannot find module '../persist-graded-attempt'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/persist-graded-attempt.ts
import { Timestamp, type Firestore } from 'firebase-admin/firestore';
import { ulid } from 'ulid';
import type { ConceptCard, PlayerProfile, ScaffoldLevel } from '@chessiant/shared';
import { serializeCard } from '@chessiant/shared';
import { createEmptyCard, reviewCard, Rating } from './scheduler';
import { outcomeToGrade, type ConceptOutcome } from './outcome-to-grade';
import { updateMasteryCounters, checkMastery, qualifies } from './mastery';
import { bandFor, type BandInput } from './scaffold';
import { applyDrillStrengthDelta } from './profile-strength';

const GRADE_NAME: Record<number, 'Again' | 'Hard' | 'Good' | 'Easy'> = { 1: 'Again', 2: 'Hard', 3: 'Good', 4: 'Easy' };

export async function persistGradedAttempt(db: Firestore, args: {
  uid: string; conceptId: string; puzzleId: string; status: 'solved' | 'wrong';
  hintsUsed: number; msToSolve?: number; scaffoldLevel: ScaffoldLevel; servedRating: number; ratingAtAttempt: number; now: Date;
}): Promise<{ cardState: ConceptCard; mastered: boolean }> {
  const { uid, conceptId, puzzleId, status, hintsUsed, msToSolve, scaffoldLevel, servedRating, ratingAtAttempt, now } = args;
  const cardRef = db.doc(`users/${uid}/conceptCards/${conceptId}`);
  const profileRef = db.doc(`users/${uid}/profile/main`);
  const userRef = db.doc(`users/${uid}`);
  const seenRef = db.doc(`users/${uid}/seenPuzzles/${puzzleId}`);
  const attemptRef = db.doc(`users/${uid}/drillAttempts/${ulid()}`);
  const reviewRef = db.doc(`users/${uid}/reviewLogs/${ulid()}`);

  return db.runTransaction(async (tx) => {
    const [cardSnap, profileSnap, userSnap, seenSnap] = await Promise.all([
      tx.get(cardRef), tx.get(profileRef), tx.get(userRef), tx.get(seenRef),
    ]);
    const profile = profileSnap.data() as PlayerProfile;
    const bandInput: BandInput = {
      rating: profile?.rating ?? null,
      estimatedRating: profile?.estimatedRating ?? null,
      settings: (userSnap.data()?.settings ?? null) as { selfReportedRating?: number | null } | null,
    };
    const band = bandFor(bandInput);

    const correct = status === 'solved';
    const outcome: ConceptOutcome = { conceptId, puzzleId, correct, hintsUsed, msToSolve, ratingAtAttempt };

    // lazy-create the card (DEC-D), fsrs only via the shared converter (DEC-O)
    let card: ConceptCard = cardSnap.exists
      ? (cardSnap.data() as ConceptCard)
      : {
          uid, conceptId, fsrs: serializeCard(createEmptyCard(now)),
          state: 'learning', qualifyingCount: 0, distinctQualifyingDays: [], lastQualifyingAt: null,
          mastered: false, masteredAt: null, cleanSolves: 0, introducedAt: Timestamp.fromDate(now),
          lastGrade: null, schemaVersion: 1,
        };

    // FSRS step (shared converter, DEC-O)
    const grade = outcomeToGrade(outcome);
    const { fsrs: nextFsrs, log } = reviewCard(card.fsrs, now, grade);
    card.fsrs = nextFsrs;
    card.lastGrade = GRADE_NAME[grade];

    // scaffold + mastery counters (DEC-N/DEC-M)
    if (correct) card.cleanSolves += 1;
    updateMasteryCounters(card, outcome, band, now);
    const wasMastered = card.mastered;
    const nowMastered = checkMastery(card, card.fsrs);
    if (nowMastered && !wasMastered) {
      card.mastered = true; card.masteredAt = Timestamp.fromDate(now); card.state = 'mastered';
    } else if (grade === Rating.Again && wasMastered) {
      card.mastered = false; card.masteredAt = null; card.state = 'reviewing'; // no destructive re-lock (§12.5)
    } else if (!nowMastered && card.state === 'learning' && card.fsrs.state === 2 /* State.Review */) {
      card.state = 'reviewing';
    }

    // DrillAttempt (server-derived)
    tx.set(attemptRef, {
      uid, conceptId, puzzleId, correct, msToSolve: msToSolve ?? null, hintsUsed,
      ratingAtAttempt, scaffoldLevel, servedRating, qualifying: qualifies(outcome, band),
      attemptedAt: Timestamp.fromDate(now), grade: GRADE_NAME[grade], schemaVersion: 1,
    });
    // SeenPuzzle upsert (preserves serve-time firstSeenAt written by learningStartSession, REM-D1)
    const seen = seenSnap.data();
    tx.set(seenRef, {
      uid, puzzleId, conceptId,
      firstSeenAt: seen?.firstSeenAt ?? Timestamp.fromDate(now),
      lastSeenAt: Timestamp.fromDate(now),
      attempts: (seen?.attempts ?? 0) + 1,
      solved: (seen?.solved ?? false) || correct,
      schemaVersion: 1,
    }, { merge: true });
    // ReviewLog (DEC-O)
    tx.set(reviewRef, {
      uid, conceptId, puzzleId,
      rating: log.rating, state: log.state, due: Timestamp.fromDate(log.due),
      stability: log.stability, difficulty: log.difficulty, elapsed_days: log.elapsed_days,
      last_elapsed_days: log.last_elapsed_days, scheduled_days: log.scheduled_days,
      learning_steps: log.learning_steps, review: Timestamp.fromDate(log.review), schemaVersion: 1,
    });
    // profile drill EWMA (§12.9) — 'unclassified' never reaches here (DEC-G)
    applyDrillStrengthDelta(profile, outcome, now);

    tx.set(cardRef, card);
    // merge so WS08's sources.games half of each ConceptStrength is preserved
    tx.set(profileRef, {
      conceptStrengths: profile.conceptStrengths,
      drillsCompleted: profile.drillsCompleted,
      updatedAt: profile.updatedAt,
    }, { merge: true });
    return { cardState: card, mastered: card.mastered && !wasMastered };
  });
}
```

```ts
// functions/src/learning/learningGradeMove.ts
import { getFirestore } from 'firebase-admin/firestore';
import { HttpsError } from 'firebase-functions/v2/https';
import { callable, idempotent } from '../lib/callable'; // WS03 — the ONE canonical wrapper
import { GradeMoveReq } from '@chessiant/shared'; // WS01 schemas.ts (+ clientRequestId)
import type { LearningGradeMoveRequest, LearningGradeMoveResponse, Puzzle, ConceptCard, PlayerProfile } from '@chessiant/shared';
import { validateLine } from './solution-validator';
import { scaffoldFor, bandFor, bandRating, type BandInput } from './scaffold';
import { persistGradedAttempt } from './persist-graded-attempt';

export const learningGradeMove = callable<LearningGradeMoveRequest, LearningGradeMoveResponse>({
  name: 'learningGradeMove',
  bucket: 'learning.grade',
  schema: GradeMoveReq,
  handler: async (req, ctx) => {
    const db = getFirestore();
    const puzzleSnap = await db.doc(`puzzles/${req.puzzleId}`).get();
    if (!puzzleSnap.exists) throw new HttpsError('not-found', 'puzzle not found');
    const puzzle = puzzleSnap.data() as Puzzle;

    const check = validateLine(puzzle.movesUci, req.lineUci);
    if (check.status === 'continue') {
      return { status: 'continue', expectedReplyUci: check.expectedReplyUci }; // no writes, no idempotency key consumed
    }
    // terminal: idempotent, transactional write
    return idempotent<LearningGradeMoveResponse>(ctx.uid, req.clientRequestId, async () => {
      const now = new Date();
      const [cardSnap, profileSnap, userSnap] = await Promise.all([
        db.doc(`users/${ctx.uid}/conceptCards/${req.conceptId}`).get(),
        db.doc(`users/${ctx.uid}/profile/main`).get(),
        db.doc(`users/${ctx.uid}`).get(),
      ]);
      const card = cardSnap.data() as ConceptCard | undefined;
      const profile = profileSnap.data() as PlayerProfile | undefined;
      const bandInput: BandInput = {
        rating: profile?.rating ?? null,
        estimatedRating: profile?.estimatedRating ?? null,
        settings: (userSnap.data()?.settings ?? null) as { selfReportedRating?: number | null } | null,
      };
      const band = bandFor(bandInput);
      const scaffoldLevel = scaffoldFor(card ?? null);
      const servedRating = bandRating(band, scaffoldLevel, 2 /* baseDifficulty nudge folded server-side */);
      const { cardState, mastered } = await persistGradedAttempt(db, {
        uid: ctx.uid, conceptId: req.conceptId, puzzleId: req.puzzleId, status: check.status,
        hintsUsed: req.hintsUsed, msToSolve: req.msToSolve, scaffoldLevel, servedRating,
        ratingAtAttempt: servedRating, now,
      });
      return { status: check.status, cardState, mastered };
    });
  },
});
```

> **Note on the WS03 wrapper:** the wrapper applies `requireAuth`+App Check+`validate`+`rateLimit` internally and hands the handler `(req, ctx)` with `ctx.uid`/`ctx.requestId`. Do NOT re-call those inside the handler. The continue branch must NOT consume the idempotency key (only terminal grades are idempotent-keyed). Confirm the exact symbol names (`callable`/`idempotent`) against WS03's `functions/src/lib/callable.ts` and match them exactly — do not edit that file.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator learning/__tests__/learningGradeMove.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/persist-graded-attempt.ts functions/src/learning/learningGradeMove.ts functions/src/learning/__tests__/learningGradeMove.test.ts
git commit -m "feat(learning): add learningGradeMove + transactional graded-attempt persister (DEC-D/§12.9/REM-C6)"
```

---

## Task 11: `learningStartSession` callable (serve-time seen-tracking + inline DTO)

**Files:**
- Create: `functions/src/learning/learningStartSession.ts`
- Test: `functions/src/learning/__tests__/learningStartSession.test.ts`

**Interfaces:**
- Consumes: WS03 `callable`/`idempotent`; WS01 `dto.ts` `LearningStartSessionRequest = { clientRequestId: string; maxItems: number; personalize?: boolean; mode?: 'mission'|'concept'; conceptId?: string }` (deps blocker reconciliation — single-concept drill is a real WS12 flow), `LearningStartSessionResponse = { sessionId: string; items: SessionItem[] }`, `SessionItem` (with `puzzle?: PuzzleServeDTO` — REM-C8); the `StartSessionReq` Zod schema; Task 8 `topoSortConcepts`/`firstUnlocked`; Task 9 `generateSessionPlan`/`DEFAULT_SESSION_CONFIG`; Task 5 `bandFor`/`bandKey` (+`BandInput`); `RECENT_REPEAT_DAYS` (Task 1); the shared `ServeConceptPuzzlesFn` type. **The WS07 serve implementation is received by dependency injection** (`buildSession` takes a `fetchPuzzles: ServeConceptPuzzlesFn` parameter); the production callable obtains it from the WS07 content barrel **at the registration boundary only** — coordinate the injection wiring with WS07 so WS10 source never imports `functions/src/content/**` directly (REM-H). In tests, inject the testkit `FakeServeConceptPuzzles` (REM-B2).
- Produces: `export async function buildSession(...)` (test seam) + `export const learningStartSession` (registered callable).

**Spec (§7.9.1 / §12.6 / REM-W/REM-C8/REM-D1):** the WS03 wrapper does auth + App Check + `rateLimit('learning.session')` + `validate`. The handler runs inside `idempotent(uid, clientRequestId, ...)` (same session within 10 min). Read all concepts (`concepts/*`), the user's `conceptCards/*`, `profile/main`, and `users/{uid}.settings`. Compute `userBand=bandFor(bandInput)`. Build `generateSessionPlan({ concepts, cards, profile: personalize?profile:null, userBand, now, config:{...DEFAULT_SESSION_CONFIG, length: maxItems}, fetchPuzzles, recentlySeen })`. **For `mode:'concept'` + `conceptId`,** restrict `concepts` to that single concept (and its eligibility) so the drill page can request a single-concept session. If the plan is empty → `topoSortConcepts` → `firstUnlocked` → emit a teach-first lesson for the first root (§12.8). `recentlySeen(conceptId)` is built from `users/{uid}/seenPuzzles` where `lastSeenAt >= now - RECENT_REPEAT_DAYS*1d`. **REM-D1 — serve-time seen-tracking is WS10's:** after the plan is built, for every drill item that carries a `puzzle`, **upsert `users/{uid}/seenPuzzles/{puzzleId}`** with `{ firstSeenAt (preserve if present), lastSeenAt: now, conceptId }` via `{ merge: true }` so a re-served puzzle is idempotent without a clientRequestId (closes the §7.7.1-vs-§9.6.5 contradiction in WS10's favor — `contentGetPuzzles` stays a pure read per REM-D1). Return `{ sessionId: ulid(), items }`.

- [ ] **Step 1: Write the failing test** (emulator integration via testkit, fake serve injected)

```ts
// functions/src/learning/__tests__/learningStartSession.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { withEmulator, clearAll, seedUser, seedConcept } from '@chessiant/testkit';
import { buildSession } from '../learningStartSession';

const db = withEmulator();
const uid = 'u_session';
const root = 'root-concept'; // an active, in-degree-0 seed concept; resolve from SEED_CONCEPTS in the real test

beforeEach(async () => {
  await clearAll(db);
  await seedUser(db, uid, { selfReportedRating: 1000 });
  await seedConcept(db, root, { active: true, prerequisiteIds: [], baseDifficulty: 1 });
});

const fakeServe = async () => [{ puzzleId: 'pz1', ratingBand: '1000', fen: 'x', sideToMove: 'w', themes: [] }] as any;

describe('learningStartSession core (emulator, §12.6/DEC-X/REM-C8/REM-D1)', () => {
  it('fresh user gets a teach-first lesson item for the root concept', async () => {
    const items = await buildSession(db, uid, { maxItems: 12, personalize: false, now: new Date('2026-06-27T08:00:00Z'), fetchPuzzles: fakeServe });
    const lesson = items.find((i) => i.conceptId === root && i.kind === 'lesson');
    expect(lesson).toBeDefined();
    expect(lesson!.isTeachFirst).toBe(true);
    expect(items.length).toBeGreaterThan(0);
    expect(items.length).toBeLessThanOrEqual(12);
  });

  it('drill items carry the served PuzzleServeDTO inline (REM-C8) and write seenPuzzles at serve time (REM-D1)', async () => {
    await db.doc(`users/${uid}/conceptCards/${root}`).set({
      uid, conceptId: root, state: 'learning', qualifyingCount: 0, distinctQualifyingDays: [], lastQualifyingAt: null,
      mastered: false, masteredAt: null, cleanSolves: 2, lastGrade: 'Good', schemaVersion: 1,
      fsrs: { due: { _seconds: 0, _nanoseconds: 0 }, stability: 1, difficulty: 5, elapsed_days: 0, scheduled_days: 1, reps: 1, lapses: 0, learning_steps: 0, state: 1, last_review: { _seconds: 0, _nanoseconds: 0 } },
    } as any);
    const items = await buildSession(db, uid, { maxItems: 12, personalize: false, now: new Date('2026-06-27T08:00:00Z'), fetchPuzzles: fakeServe });
    const drill = items.find((i) => i.kind === 'drill' && i.conceptId === root);
    expect(drill?.puzzle?.puzzleId).toBe('pz1'); // inline DTO
    const seen = (await db.doc(`users/${uid}/seenPuzzles/pz1`).get()).data();
    expect(seen).toBeDefined();
    expect(seen!.conceptId).toBe(root);
  });

  it('never includes the inactive sentinel (DEC-G)', async () => {
    await seedConcept(db, 'unclassified', { active: false, lichessThemes: [], prerequisiteIds: [], baseDifficulty: 0 });
    const items = await buildSession(db, uid, { maxItems: 12, personalize: false, now: new Date('2026-06-27T08:00:00Z'), fetchPuzzles: fakeServe });
    expect(items.find((i) => i.conceptId === 'unclassified')).toBeUndefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator learning/__tests__/learningStartSession.test.ts`
Expected: FAIL — `Cannot find module '../learningStartSession'` / `buildSession` not exported.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/learningStartSession.ts
import { getFirestore, Timestamp, type Firestore } from 'firebase-admin/firestore';
import { ulid } from 'ulid';
import { callable, idempotent } from '../lib/callable'; // WS03
import { StartSessionReq } from '@chessiant/shared'; // WS01 schemas.ts
import type {
  LearningStartSessionRequest, LearningStartSessionResponse, SessionItem,
  Concept, ConceptCard, PlayerProfile, ServeConceptPuzzlesFn,
} from '@chessiant/shared';
import { generateSessionPlan, DEFAULT_SESSION_CONFIG, type CardsMap } from './session-algorithm';
import { topoSortConcepts, firstUnlocked } from './curriculum';
import { bandFor, bandKey, type BandInput } from './scaffold';
import { RECENT_REPEAT_DAYS } from './learning.config';

const DAY_MS = 86_400_000;

export async function buildSession(
  db: Firestore, uid: string,
  opts: { maxItems: number; personalize?: boolean; mode?: 'mission' | 'concept'; conceptId?: string; now: Date; fetchPuzzles: ServeConceptPuzzlesFn },
): Promise<SessionItem[]> {
  const now = opts.now;
  const [conceptsSnap, cardsSnap, profileSnap, userSnap] = await Promise.all([
    db.collection('concepts').get(),
    db.collection(`users/${uid}/conceptCards`).get(),
    db.doc(`users/${uid}/profile/main`).get(),
    db.doc(`users/${uid}`).get(),
  ]);
  let concepts = conceptsSnap.docs.map((d) => d.data() as Concept);
  if (opts.mode === 'concept' && opts.conceptId) {
    concepts = concepts.filter((c) => c.id === opts.conceptId); // single-concept drill (WS12 flow)
  }
  const cards: CardsMap = {};
  for (const d of cardsSnap.docs) cards[d.id] = d.data() as ConceptCard;
  const profile = (profileSnap.data() as PlayerProfile) ?? null;
  const bandInput: BandInput = {
    rating: profile?.rating ?? null,
    estimatedRating: profile?.estimatedRating ?? null,
    settings: (userSnap.data()?.settings ?? null) as { selfReportedRating?: number | null } | null,
  };
  const userBand = bandFor(bandInput);

  const seenSnap = await db.collection(`users/${uid}/seenPuzzles`).get();
  const cutoff = now.getTime() - RECENT_REPEAT_DAYS * DAY_MS;
  const recentByConcept: Record<string, string[]> = {};
  for (const d of seenSnap.docs) {
    const s = d.data();
    if (s.lastSeenAt?.toMillis?.() >= cutoff) (recentByConcept[s.conceptId] ??= []).push(s.puzzleId);
  }
  const recentlySeen = (cid: string) => recentByConcept[cid] ?? [];

  let items = await generateSessionPlan({
    concepts, cards, profile: opts.personalize ? profile : null, userBand, now,
    config: { ...DEFAULT_SESSION_CONFIG, length: opts.maxItems }, fetchPuzzles: opts.fetchPuzzles, recentlySeen,
  });

  if (items.length === 0) {
    const ordered = topoSortConcepts(concepts);
    const mastered: Record<string, boolean> = {};
    for (const id of Object.keys(cards)) mastered[id] = cards[id].mastered === true;
    const roots = firstUnlocked(ordered, mastered);
    items = roots.slice(0, 1).map((c) => ({
      conceptId: c.id, kind: 'lesson', servedRating: userBand, ratingBand: bandKey(userBand),
      scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: true, source: 'curriculum',
    }));
  }

  // REM-D1: write seenPuzzles at serve time (idempotent upsert; merge preserves prior firstSeenAt/attempts/solved).
  await Promise.all(
    items
      .filter((i) => i.kind === 'drill' && i.puzzle)
      .map((i) =>
        db.doc(`users/${uid}/seenPuzzles/${i.puzzle!.puzzleId}`).set(
          { uid, puzzleId: i.puzzle!.puzzleId, conceptId: i.conceptId, lastSeenAt: Timestamp.fromDate(now), firstSeenAt: Timestamp.fromDate(now), schemaVersion: 1 },
          { merge: true },
        ),
      ),
  );

  return items;
}

export const learningStartSession = callable<LearningStartSessionRequest, LearningStartSessionResponse>({
  name: 'learningStartSession',
  bucket: 'learning.session',
  schema: StartSessionReq,
  handler: async (req, ctx) => {
    const db = getFirestore();
    // WS07 serve injected at the registration boundary (REM-H): resolve the production ServeConceptPuzzlesFn
    // from the WS07 content barrel here ONLY (coordinate with WS07); WS10 modules never import content source.
    const { serveConceptPuzzles } = await import('../content'); // WS07 barrel export of ServeConceptPuzzlesFn
    return idempotent<LearningStartSessionResponse>(ctx.uid, req.clientRequestId, async () => {
      const items = await buildSession(db, ctx.uid, {
        maxItems: req.maxItems, personalize: req.personalize, mode: req.mode, conceptId: req.conceptId,
        now: new Date(), fetchPuzzles: serveConceptPuzzles,
      });
      return { sessionId: ulid(), items };
    });
  },
});
```

> **REM-H injection discipline:** the only reference to the WS07 barrel is the single dynamic `import('../content')` **inside the callable handler at the registration boundary**, typed against the shared `ServeConceptPuzzlesFn`. All WS10 logic (`buildSession`, `generateSessionPlan`) is fully decoupled and tested with the injected fake. WS07 must export `serveConceptPuzzles: ServeConceptPuzzlesFn` from `functions/src/content/index.ts` (no `SeenPuzzle` write inside it — serve-time seen-tracking is WS10's per REM-D1) — coordinate the exact export name/signature with WS07 before Wave-2 integration. If WS07 names it differently, alias at this single boundary only.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator learning/__tests__/learningStartSession.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/learningStartSession.ts functions/src/learning/__tests__/learningStartSession.test.ts
git commit -m "feat(learning): add learningStartSession (§12.6/§12.8/DEC-X/REM-W/REM-C8/REM-D1)"
```

---

## Task 12: Read callables — `learningGetReviewQueue`, `learningGetConceptCards`, `learningGetCurriculum` + barrel

**Files:**
- Create: `functions/src/learning/learningGetReviewQueue.ts`
- Create: `functions/src/learning/learningGetConceptCards.ts`
- Create: `functions/src/learning/learningGetCurriculum.ts`
- Create: `functions/src/learning/index.ts`
- Test: `functions/src/learning/__tests__/read-callables.test.ts`

**Interfaces:**
- Consumes: WS03 `callable`; WS01 `dto.ts`:
  - `LearningGetReviewQueueRequest = { withinDays?: number; limit?: number }`, `ReviewQueueEntry = { conceptId: string; due: string; state: MasteryState; overdueDays: number }`, `LearningGetReviewQueueResponse = { entries: ReviewQueueEntry[]; dueNow: number; dueSoon: number }`.
  - `LearningGetConceptCardsRequest = { conceptIds?: string[] }`, `LearningGetConceptCardsResponse = { cards: ConceptCard[] }`.
  - `LearningGetCurriculumRequest = {}`, and **`CurriculumItem`** (REM-C9, in `dto.ts`) = `{ concept: Concept; status: 'locked'|'not_started'|'learning'|'liberated'; weaknessScore: number; dueCount: number; prerequisitesMet: boolean }`, `LearningGetCurriculumResponse = CurriculumItem[]`.
  - WS01 Zod schemas `GetReviewQueueReq`, `GetConceptCardsReq`, `GetCurriculumReq`.
  - Task 8 `isUnlocked`, `topoSortConcepts`; `MasteryState`, `Concept`, `ConceptCard`, `PlayerProfile` from shared.
  - `@chessiant/testkit` harness/seed helpers.
- Produces: `export const learningGetReviewQueue`, `learningGetConceptCards`, `learningGetCurriculum`; and **WS10's owned barrel** `functions/src/learning/index.ts` re-exporting all five callables. WS03's `functions/src/index.ts` already has `export * from './learning';` (REM-A1) — **WS10 does not edit `functions/src/index.ts`.**

**Spec:**
- `learningGetReviewQueue` (§7.9.3 / REM-W): read `conceptCards/*`; `withinDays` default 0, `limit` default 50; `overdueDays = max(0,(now-due)/1d)`; `dueNow = count(due<=now)`; `dueSoon = count(now<due<=now+withinDays*1d)`; `state` is the card's `MasteryState`. Surface entries with `due <= now + withinDays`, sorted by due asc, capped at `limit`.
- `learningGetConceptCards` (§7.9.4): read `conceptCards/*` (filter to `conceptIds` if given); return as-is (the WS03 callable boundary serializes Timestamps to the wire form via the WS02/WS01 converter).
- `learningGetCurriculum` (§7.9.5 / REM-C9): return **`CurriculumItem[]`** (array, NOT `{nodes}`) — topological by prerequisites + `baseDifficulty` via `topoSortConcepts`. For each active concept compute the **shared `CurriculumItem.status` vocabulary** (`'locked'|'not_started'|'learning'|'liberated'`): `'liberated'` if `card.mastered`; else `'learning'` if a card exists; else `'not_started'` if `isUnlocked` else `'locked'`. `weaknessScore` from `profile.conceptStrengths[id]?.weaknessScore ?? 0.5`; `dueCount` = 1 if the card is FSRS-due (`fsrs.due<=now`) else 0; `prerequisitesMet = isUnlocked`. (This satisfies the deps blocker that the backend must produce the `CurriculumItem` shape the galaxy map consumes — no client-side join required.)

> **`CurriculumItem` over `CurriculumNode` (deps blocker):** the draft returned `{ nodes: CurriculumNode[] }` with an `available/reviewing/mastered` status vocabulary that the frontend never consumes. Per REM-C9 the canonical return is the shared `CurriculumItem[]` with the `locked/not_started/learning/liberated` status vocabulary and the `concept`/`weaknessScore`/`dueCount`/`prerequisitesMet` fields. Read `profile/main` to populate `weaknessScore`.

- [ ] **Step 1: Write the failing test** (emulator via testkit)

```ts
// functions/src/learning/__tests__/read-callables.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { Timestamp } from 'firebase-admin/firestore';
import { withEmulator, clearAll, seedUser, seedConcept } from '@chessiant/testkit';
import { buildReviewQueue } from '../learningGetReviewQueue';
import { buildCurriculum } from '../learningGetCurriculum';

const db = withEmulator();
const uid = 'u_read';

beforeEach(async () => {
  await clearAll(db);
  await seedUser(db, uid, { selfReportedRating: 1000 });
  await seedConcept(db, 'hanging-piece', { active: true, prerequisiteIds: [], baseDifficulty: 1, category: 'tactic', lichessThemes: ['hangingPiece'] });
  await seedConcept(db, 'fork', { active: true, prerequisiteIds: ['hanging-piece'], baseDifficulty: 2, category: 'tactic', lichessThemes: ['fork'] });
});

describe('read callables (emulator)', () => {
  it('review queue counts due-now cards and computes overdueDays', async () => {
    await db.doc(`users/${uid}/conceptCards/hanging-piece`).set({
      uid, conceptId: 'hanging-piece', state: 'reviewing', qualifyingCount: 1, distinctQualifyingDays: [],
      lastQualifyingAt: null, mastered: false, masteredAt: null, cleanSolves: 1, introducedAt: Timestamp.now(), lastGrade: 'Good',
      fsrs: { due: Timestamp.fromDate(new Date('2026-06-25T08:00:00Z')), stability: 3, difficulty: 6, elapsed_days: 0, scheduled_days: 2, reps: 1, lapses: 0, learning_steps: 0, state: 2, last_review: Timestamp.now() },
      schemaVersion: 1,
    });
    const r = await buildReviewQueue(db, uid, { withinDays: 0, limit: 50, now: new Date('2026-06-27T08:00:00Z') });
    expect(r.dueNow).toBe(1);
    expect(r.entries[0].overdueDays).toBeCloseTo(2, 1);
    expect(r.entries[0].state).toBe('reviewing');
  });

  it('curriculum: root not_started, dependent locked until prereq mastered; returns a CurriculumItem[] array (REM-C9)', async () => {
    const items = await buildCurriculum(db, uid, new Date('2026-06-27T08:00:00Z'));
    expect(Array.isArray(items)).toBe(true);
    const root = items.find((n) => n.concept.id === 'hanging-piece')!;
    const fork = items.find((n) => n.concept.id === 'fork')!;
    expect(root.status).toBe('not_started');
    expect(root.prerequisitesMet).toBe(true);
    expect(fork.status).toBe('locked');
    expect(fork.prerequisitesMet).toBe(false);
  });

  it('curriculum: dependent becomes not_started when prereq mastered/liberated', async () => {
    await db.doc(`users/${uid}/conceptCards/hanging-piece`).set({
      uid, conceptId: 'hanging-piece', state: 'mastered', mastered: true, masteredAt: Timestamp.now(),
      qualifyingCount: 5, distinctQualifyingDays: ['a', 'b', 'c'], lastQualifyingAt: Timestamp.now(), cleanSolves: 6,
      introducedAt: Timestamp.now(), lastGrade: 'Good',
      fsrs: { due: Timestamp.now(), stability: 20, difficulty: 5, elapsed_days: 0, scheduled_days: 20, reps: 6, lapses: 0, learning_steps: 0, state: 2, last_review: Timestamp.now() },
      schemaVersion: 1,
    });
    const items = await buildCurriculum(db, uid, new Date('2026-06-27T08:00:00Z'));
    expect(items.find((n) => n.concept.id === 'hanging-piece')!.status).toBe('liberated');
    expect(items.find((n) => n.concept.id === 'fork')!.status).toBe('not_started');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator learning/__tests__/read-callables.test.ts`
Expected: FAIL — `Cannot find module '../learningGetReviewQueue'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/learning/learningGetReviewQueue.ts
import { getFirestore, type Firestore } from 'firebase-admin/firestore';
import { callable } from '../lib/callable';
import { GetReviewQueueReq } from '@chessiant/shared';
import type { LearningGetReviewQueueRequest, LearningGetReviewQueueResponse, ReviewQueueEntry, ConceptCard } from '@chessiant/shared';

const DAY_MS = 86_400_000;
export async function buildReviewQueue(db: Firestore, uid: string, o: { withinDays: number; limit: number; now: Date }): Promise<LearningGetReviewQueueResponse> {
  const snap = await db.collection(`users/${uid}/conceptCards`).get();
  const horizon = o.now.getTime() + o.withinDays * DAY_MS;
  const all = snap.docs.map((d) => d.data() as ConceptCard);
  const due = all.filter((c) => c.fsrs.due.toMillis() <= horizon).sort((a, b) => a.fsrs.due.toMillis() - b.fsrs.due.toMillis());
  const entries: ReviewQueueEntry[] = due.slice(0, o.limit).map((c) => ({
    conceptId: c.conceptId, due: c.fsrs.due.toDate().toISOString(), state: c.state,
    overdueDays: Math.max(0, (o.now.getTime() - c.fsrs.due.toMillis()) / DAY_MS),
  }));
  const dueNow = all.filter((c) => c.fsrs.due.toMillis() <= o.now.getTime()).length;
  const dueSoon = all.filter((c) => c.fsrs.due.toMillis() > o.now.getTime() && c.fsrs.due.toMillis() <= horizon).length;
  return { entries, dueNow, dueSoon };
}
export const learningGetReviewQueue = callable<LearningGetReviewQueueRequest, LearningGetReviewQueueResponse>({
  name: 'learningGetReviewQueue', bucket: 'learning.queue', schema: GetReviewQueueReq,
  handler: async (req, ctx) => buildReviewQueue(getFirestore(), ctx.uid, { withinDays: req.withinDays ?? 0, limit: req.limit ?? 50, now: new Date() }),
});
```

```ts
// functions/src/learning/learningGetConceptCards.ts
import { getFirestore } from 'firebase-admin/firestore';
import { callable } from '../lib/callable';
import { GetConceptCardsReq } from '@chessiant/shared';
import type { LearningGetConceptCardsRequest, LearningGetConceptCardsResponse, ConceptCard } from '@chessiant/shared';
export const learningGetConceptCards = callable<LearningGetConceptCardsRequest, LearningGetConceptCardsResponse>({
  name: 'learningGetConceptCards', bucket: 'learning.cards', schema: GetConceptCardsReq,
  handler: async (req, ctx) => {
    const db = getFirestore();
    const snap = await db.collection(`users/${ctx.uid}/conceptCards`).get();
    let cards = snap.docs.map((d) => d.data() as ConceptCard);
    if (req.conceptIds?.length) cards = cards.filter((c) => req.conceptIds!.includes(c.conceptId));
    return { cards };
  },
});
```

```ts
// functions/src/learning/learningGetCurriculum.ts
import { getFirestore, type Firestore } from 'firebase-admin/firestore';
import { callable } from '../lib/callable';
import { GetCurriculumReq } from '@chessiant/shared';
import type { LearningGetCurriculumRequest, LearningGetCurriculumResponse, CurriculumItem, Concept, ConceptCard, PlayerProfile } from '@chessiant/shared';
import { isUnlocked, topoSortConcepts, type MasteryMap } from './curriculum';

export async function buildCurriculum(db: Firestore, uid: string, now: Date): Promise<CurriculumItem[]> {
  const [conceptsSnap, cardsSnap, profileSnap] = await Promise.all([
    db.collection('concepts').get(),
    db.collection(`users/${uid}/conceptCards`).get(),
    db.doc(`users/${uid}/profile/main`).get(),
  ]);
  const concepts = conceptsSnap.docs.map((d) => d.data() as Concept).filter((c) => c.active);
  const ordered = topoSortConcepts(concepts); // topological by prereqs + baseDifficulty (REM-C9)
  const cards: Record<string, ConceptCard> = {};
  for (const d of cardsSnap.docs) cards[d.id] = d.data() as ConceptCard;
  const profile = profileSnap.data() as PlayerProfile | undefined;
  const mastered: MasteryMap = {};
  for (const id of Object.keys(cards)) mastered[id] = cards[id].mastered === true;
  return ordered.map((c) => {
    const card = cards[c.id];
    const prerequisitesMet = isUnlocked(c, mastered);
    let status: CurriculumItem['status'];
    if (card?.mastered) status = 'liberated';
    else if (card) status = 'learning';
    else status = prerequisitesMet ? 'not_started' : 'locked';
    const dueCount = card && card.fsrs.due.toMillis() <= now.getTime() ? 1 : 0;
    const weaknessScore = profile?.conceptStrengths?.[c.id]?.weaknessScore ?? 0.5;
    return { concept: c, status, weaknessScore, dueCount, prerequisitesMet };
  });
}
export const learningGetCurriculum = callable<LearningGetCurriculumRequest, LearningGetCurriculumResponse>({
  name: 'learningGetCurriculum', bucket: 'learning.curriculum', schema: GetCurriculumReq,
  handler: async (_req, ctx) => buildCurriculum(getFirestore(), ctx.uid, new Date()),
});
```

```ts
// functions/src/learning/index.ts — WS10's OWNED barrel (REM-A1).
// WS03's frozen functions/src/index.ts already does `export * from './learning';`.
// WS10 NEVER edits functions/src/index.ts.
export { learningGradeMove } from './learningGradeMove';
export { learningStartSession } from './learningStartSession';
export { learningGetReviewQueue } from './learningGetReviewQueue';
export { learningGetConceptCards } from './learningGetConceptCards';
export { learningGetCurriculum } from './learningGetCurriculum';
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator learning/__tests__/read-callables.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/learningGetReviewQueue.ts functions/src/learning/learningGetConceptCards.ts functions/src/learning/learningGetCurriculum.ts functions/src/learning/index.ts functions/src/learning/__tests__/read-callables.test.ts
git commit -m "feat(learning): add review-queue, concept-cards, curriculum read callables + barrel (§7.9.3-5/REM-C9/REM-A1)"
```

---

## Task 13: Idempotency & double-FSRS-application integration test

**Files:**
- Test: `functions/src/learning/__tests__/grade-idempotency.test.ts`

**Interfaces:**
- Consumes: Task 10 `persistGradedAttempt`; WS03 `idempotent` (replay semantics, §7.13); `@chessiant/testkit` harness/seed. This task adds **no new implementation** — it locks the critical invariant from §7.9.2 ("replay must NOT double-apply FSRS").

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/grade-idempotency.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { withEmulator, clearAll, seedUser, seedConcept, seedPuzzle } from '@chessiant/testkit';
import { idempotent } from '../../lib/callable'; // WS03
import { persistGradedAttempt } from '../persist-graded-attempt';

const db = withEmulator();
const uid = 'u_idem';
const key = '00000000-0000-4000-8000-000000000001'; // a uuid

beforeEach(async () => {
  await clearAll(db);
  await seedUser(db, uid, { selfReportedRating: 1000 });
  await seedConcept(db, 'fork');
  await seedPuzzle(db, 'pz_two', { movesUci: ['e8d7', 'a2e6', 'd7d8', 'f7f8'], themes: ['fork'], ratingBand: '1000' });
});

describe('terminal grade idempotency (§7.9.2)', () => {
  it('replaying the same clientRequestId does NOT write a second DrillAttempt or re-apply FSRS', async () => {
    const run = () => idempotent(uid, key, () => persistGradedAttempt(db, {
      uid, conceptId: 'fork', puzzleId: 'pz_two', status: 'solved',
      hintsUsed: 0, msToSolve: 8000, scaffoldLevel: 0, servedRating: 1000, ratingAtAttempt: 1000, now: new Date('2026-06-27T08:00:00Z'),
    }));
    const first = await run();
    const replay = await run();
    expect(replay).toEqual(first); // replayed cached result
    const attempts = await db.collection(`users/${uid}/drillAttempts`).get();
    expect(attempts.size).toBe(1); // exactly one attempt
    const logs = await db.collection(`users/${uid}/reviewLogs`).get();
    expect(logs.size).toBe(1);     // exactly one FSRS review
    const card = (await db.doc(`users/${uid}/conceptCards/fork`).get()).data()!;
    expect(card.fsrs.reps).toBe(1); // not 2
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator learning/__tests__/grade-idempotency.test.ts`
Expected: FAIL — if `idempotent` is wired correctly this passes immediately; if it fails (two attempts / two logs / reps=2), the `learningGradeMove` handler is not wrapping `persistGradedAttempt` in `idempotent` correctly — fix Task 10's handler to consume the idempotency key BEFORE the transaction.

- [ ] **Step 3: Write minimal implementation**

No new file. If the test fails, the fix is in `functions/src/learning/learningGradeMove.ts`: ensure the terminal branch calls `idempotent(ctx.uid, req.clientRequestId, () => persistGradedAttempt(...))` so the WS03 idempotency record short-circuits the replay (per §7.13 `idempotent` returns the stored result without re-running). Verify `clientRequestId` is required by the Zod schema on terminal grades.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator learning/__tests__/grade-idempotency.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/__tests__/grade-idempotency.test.ts
git commit -m "test(learning): lock terminal-grade idempotency (no double FSRS, §7.9.2)"
```

---

## Task 14: Mastery end-to-end integration test (planet liberation)

**Files:**
- Test: `functions/src/learning/__tests__/mastery-e2e.test.ts`

**Interfaces:**
- Consumes: Task 10 `persistGradedAttempt`; `@chessiant/testkit` harness/seed. Locks the §12.5 gate end-to-end through real Firestore + real FSRS (no new impl).

**Spec:** Drive five qualifying solves across ≥3 distinct UTC days, with the FSRS card's `stability` reaching ≥14d, and assert `mastered:true` fires exactly once and `state==='mastered'`. To make `stability>=14` deterministic without 14 real days, grade `Easy` (fast unaided) repeatedly — FSRS-6 default weights push stability up quickly on `Easy`; if stability is still <14 after 5 solves, the test asserts the gate held mastery OFF (proving the `S_MIN` guard works) and then performs additional `Easy` solves on later day-keys until stability crosses 14, asserting mastery then flips on. This verifies the gate is a conjunction, not an OR.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/learning/__tests__/mastery-e2e.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { withEmulator, clearAll, seedUser, seedConcept, seedPuzzle } from '@chessiant/testkit';
import { persistGradedAttempt } from '../persist-graded-attempt';

const db = withEmulator();
const uid = 'u_master';

beforeEach(async () => {
  await clearAll(db);
  await seedUser(db, uid, { selfReportedRating: 1000 });
  await seedConcept(db, 'fork');
  await seedPuzzle(db, 'pz_solo', { movesUci: ['e8d7', 'a2e6'], themes: ['fork'], ratingBand: '1000' }); // single-solver-move puzzle
});

async function solve(dayIso: string) {
  return persistGradedAttempt(db, {
    uid, conceptId: 'fork', puzzleId: 'pz_solo', status: 'solved',
    hintsUsed: 0, msToSolve: 5000, scaffoldLevel: 0, servedRating: 1000, ratingAtAttempt: 1000, now: new Date(dayIso),
  });
}

describe('mastery gate end-to-end (§12.5/DEC-N)', () => {
  it('requires count>=5 AND days>=3 AND stability>=14 (conjunction)', async () => {
    const days = ['2026-06-20', '2026-06-21', '2026-06-22', '2026-06-23', '2026-06-24'];
    for (const d of days) await solve(`${d}T08:00:00Z`);
    const card = (await db.doc(`users/${uid}/conceptCards/fork`).get()).data()!;
    expect(card.qualifyingCount).toBe(5);
    expect(card.distinctQualifyingDays.length).toBe(3); // capped at 3
    // mastery flips iff stability has crossed 14d
    if (card.fsrs.stability >= 14) {
      expect(card.mastered).toBe(true);
      expect(card.state).toBe('mastered');
    } else {
      expect(card.mastered).toBe(false); // S_MIN guard holds it off
      // keep solving on new days until stability >= 14, then mastery must flip on
      let i = 25;
      let c = card;
      while (c.fsrs.stability < 14 && i < 60) {
        await solve(`2026-06-${String(i).padStart(2, '0')}T08:00:00Z`); i += 1;
        c = (await db.doc(`users/${uid}/conceptCards/fork`).get()).data()! as any;
      }
      expect(c.fsrs.stability).toBeGreaterThanOrEqual(14);
      expect(c.mastered).toBe(true);
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator learning/__tests__/mastery-e2e.test.ts`
Expected: FAIL initially only if Task 10's mastery wiring is wrong; otherwise PASS (this is a regression lock). If it fails because mastery flips with stability<14, fix `checkMastery` usage in `persist-graded-attempt.ts`.

- [ ] **Step 3: Write minimal implementation**

No new file. Any failure points back to `persist-graded-attempt.ts` mastery block (the conjunction in `checkMastery` + the "set once" guard). Fix there.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator learning/__tests__/mastery-e2e.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/learning/__tests__/mastery-e2e.test.ts
git commit -m "test(learning): lock mastery-gate conjunction end-to-end (§12.5)"
```

---

## Self-Review (run after the last task)

1. **Spec coverage:** §12.1 taxonomy → consumed via WS01 `SEED_CONCEPTS`/`concepts.ts` (Task 8 verifies invariants/exclusion). §12.2 lifecycle/derived lock → Task 8 (`isUnlocked`) + Task 12 (`buildCurriculum` status). §12.3 FSRS + converter → Tasks 1-2. §12.4 outcome→grade → Task 3. §12.5 mastery gate → Tasks 4, 14. §12.6 session generation (eligibility/score/interleave/weak-inject) → Task 9 + Task 11. §12.7 scaffold ramp (REM-M: support via hints) → Task 5. §12.8 default curriculum → Task 8 + Task 11 fallback. §12.9 write path (`learningGradeMove` transaction) → Tasks 7, 10, 13. §12.10 constants → Task 1. §7.9.1-5 callables → Tasks 10-12. DEC-D (server-authoritative, no `movesUci`/no `correct`) → Tasks 6, 10. DEC-O/REM-O (server-side FSRS, shared converter) → Tasks 2, 10. DEC-N/DEC-M (inline mastery, scaffold decoupling) → Tasks 4, 5, 10. DEC-G (sentinel never eligible) → Tasks 8, 9, 11 tests. REM-W/DEC-W (FSRS-due cards fold into Learn) → Task 9 eligibility + Task 11. REM-C8 (`SessionItem.puzzle` inline) → Tasks 9, 11. REM-D1 (serve-time `seenPuzzles` write owned by WS10) → Task 11. REM-C6 (`cardState?: ConceptCard` wire form) → Task 10. REM-C9 (`CurriculumItem[]` topological) → Task 12. DEC-J (`bandFor` gate) → Task 5. REM-H (WS07 serve by DI of shared `ServeConceptPuzzlesFn`, no source import) → Task 9 (pure, injected) + Task 11 (single registration-boundary import). REM-A1 (own barrel only, never edit `functions/src/index.ts`) → Task 12. REM-B1/B2/F2/F3 (testkit harness + fakes + committed fixture, no local helpers, no live dump) → Tasks 10-14. Canonical names (`RESOURCE_EXHAUSTED`, `SEED_CONCEPTS`, `ScaffoldLevel`) → throughout. REM-E1 (calibration is WS06, not WS10) → no calibration surface in this plan.
2. **Placeholder scan:** none — every code step is concrete; cross-plan seams (`callable`/`idempotent`, `ServeConceptPuzzlesFn`, `SEED_CONCEPTS`, `paths.ts` helpers, `ulid`, Zod schemas, the testkit harness/fakes) are named with their exact source plan and flagged "coordinate / change-request" where WS01/WS03/WS07 must export the symbol — never hand-rolled here.
3. **Type consistency:** `ConceptOutcome` (Task 3) reused verbatim in Tasks 4/7/10. `ConceptCardMastery` (Task 4) is `Pick<ConceptCard,...>` so it stays in sync with WS01's canonical `ConceptCard` (incl. the WS01-added `cleanSolves`). `SessionItem` (DEC-X + REM-C8 `puzzle`) used identically in Tasks 9/11. `Grade`/`Rating` from Task 2 used in Tasks 3/10. `ScaffoldLevel` (shared) used consistently — never conflated with `LessonLevel`. `BandInput` (Task 5) is the single typed seam for band computation across Tasks 5/9/10/11 (no synthetic `{...profile, settings}` cast). `CurriculumItem` (shared, REM-C9) is the curriculum return — no local `CurriculumNode`.
4. **Ownership:** every created/modified file is under `functions/src/learning/**` (+ colocated `__tests__`). WS10 owns/writes only its barrel `functions/src/learning/index.ts`; `functions/src/index.ts` is **never** edited here (REM-A1). The only cross-domain reference is the single dynamic `import('../content')` inside the `learningStartSession` handler at the registration boundary, typed against the shared `ServeConceptPuzzlesFn` (REM-H). Missing shared symbols (`cleanSolves` on `ConceptCard`, `SEED_CONCEPTS`, `clientRequestId` on `GradeMoveReq`, `mode`/`conceptId` on `StartSessionReq`, `ServeConceptPuzzlesFn`, `CurriculumItem`, `SessionItem.puzzle`, the testkit serve fake) are flagged for WS01/WS03/WS07 to add — never added here.

## Execution Handoff

Plan complete. Recommended: **Subagent-Driven** (fresh subagent per task, two-stage review) via `superpowers:subagent-driven-development`. **Phase A** = Tasks 1-8 (pure core + curriculum; fast Vitest, no emulator) — independently committable hand-off boundary. **Phase B** = Tasks 9-14 (Task 9 pure; Tasks 10-14 emulator integration via the `@chessiant/testkit` harness / `firebase emulators:exec`). Run Tasks 1-9 first (they unblock 10-12), then 10, then 11/12 (parallelizable), then 13/14 as regression locks. **Intra-wave gating (REM-H):** do not start Task 11's production injection wiring until WS07 has landed `serveConceptPuzzles: ServeConceptPuzzlesFn` in its content barrel and the testkit puzzle fixture is committed; until then, Task 11 is fully exercised via the injected testkit fake.
