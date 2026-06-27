# WS07 — Puzzle Pipeline & Content API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (Foundation & Shared Contracts — provides `@chessiant/shared` types/DTOs/`contracts.ts`/`paths.ts` helpers, **and** the `@chessiant/testkit` package — Firebase emulator harness + the committed tiny puzzle fixture + the `concepts` seed re-export, per REM-B1/REM-B2 — **and** the committed Lichess theme-vocabulary snapshot `packages/shared/src/lichessThemes.ts`, per REM-F2), WS02 (Firestore Data Layer — provides the `puzzles` composite index `themes ARRAY_CONTAINS_ANY, ratingBand ASC, rand ASC` in `firestore.indexes.json`, the `firestore.rules` denial of client access to `puzzles/*` and `datasetMeta/*`, and the `concepts` emulator seed — all authored verbatim from PRD §4.13/§4.15 per REM-A2), WS03 (Backend Function Infra — provides the canonical callable wrapper, `requireAuth`, `validate`, `rateLimit`, `appError`, the `ErrorEnvelope`/`HttpsError` mapping using the §7.2 `ErrorCode` set per REM-C1, the App Check enforcement hook per REM-E2, the metrics/structured-logging interface per REM-E4, and the **frozen aggregator** `functions/src/index.ts` that re-exports this plan's `./content` barrel per REM-A1).

> **Intra-wave ordering (REM-H / Wave 2):** This plan (WS07) lands `contentGetPuzzles`, `contentGetConcepts`, the internal `serveConceptPuzzles` export, and the `getWorkedExamples` lesson-example builder **before** WS08/WS10 wire their consumers. WS10 (`learningStartSession`/`learningGradeMove`) consumes WS07's `serveConceptPuzzles` (by the type in `@chessiant/shared` + the WS07 `./content` barrel export — never by reaching into `functions/src/content/**` source); WS09 (`tutorGenerateLesson`) consumes WS07's `getWorkedExamples` the same way. The committed puzzle **fixture is owned by `@chessiant/testkit` (WS01)**, not by this plan — this plan **consumes** it for tests and never seeds the live dump in CI.

**Goal:** Build the Lichess puzzle ingestion pipeline (a standalone, out-of-band admin script — `npm run ingest` — that streams the dump into Firestore `puzzles/{puzzleId}`), the two Content Cloud Functions (`contentGetPuzzles`, `contentGetConcepts`) that serve stripped puzzle DTOs and the concept catalog without ever leaking puzzle solutions, an internal `serveConceptPuzzles` selection export consumed by WS10's session/grade path, a server-side `getWorkedExamples` lesson-example builder consumed by WS09's lesson generator, and a daily `contentIndexHealthCheck` scheduled function that verifies puzzle counts per theme/band against the manifest and alerts on drift.

**Architecture:** The ingestion job is a one-off Node admin script (`scripts/ingest-puzzles`, `npm run ingest`) using the Firebase Admin SDK and `BulkWriter` — it streams `lichess_db_puzzle.csv.zst`, filters by theme/rating/popularity, normalizes each row to the solver-perspective `Puzzle` doc (post-setup FEN, solution-only `movesUci`), and publishes `datasetMeta/current` last. **Per REM-F2 this full ingest runs ONLY as an out-of-band operator/admin step against a real project — never in CI, tests, or an agent's build pass.** The Content Functions are pure server-side readers: they query `puzzles` via the Admin SDK using the precomputed `themes ARRAY_CONTAINS_ANY + ratingBand == + rand >=` composite index (owned by WS02), fan out across adjacent rating bands when a band is sparse, and strip every solution field to a `PuzzleServeDTO` before returning. **Per REM-D1, `contentGetPuzzles` is a pure read: it does NOT write `seenPuzzles`. The `seenPuzzles` subcollection is written exclusively by WS10's `learningStartSession` (on serve) and `learningGradeMove` (on completion); `contentGetPuzzles` takes `excludePuzzleIds` from the caller.** The client can never read `puzzles/*` directly (WS02 rules deny it).

**Tech Stack:** Node 20, TypeScript 5 (strict), Firebase Admin SDK (`firebase-admin`), Firebase Functions 2nd gen (`firebase-functions/v2/https` for callables, `firebase-functions/v2/scheduler` for the health check), `fzstd` (zstd decompression), `csv-parse` (streaming CSV), `chess.js` v1 (FEN/side derivation), Zod (request validation), Vitest + the `@chessiant/testkit` Firebase Emulator harness (Firestore + Functions) for tests.

## Global Constraints

- **Runtime/tooling pins:** Node 20 LTS; pnpm workspaces; TypeScript 5 **strict**; Firebase Cloud Functions **2nd gen** (`onCall` / `firebase-functions/v2`; scheduled functions via `firebase-functions/v2/scheduler.onSchedule`); `firebase-admin`; `chess.js` v1 (BSD-2); Vitest + Testing Library + Playwright; Firebase Emulator Suite (Auth + Firestore + Functions) for all backend tests, started/seeded/cleared via the **`@chessiant/testkit` emulator harness** (REM-B2) — this plan does **not** invent its own harness, fakes, or fixtures.
- **Region:** `us-central1` (single region, co-located with default Firestore).
- **No secrets to the browser:** N/A here (no LLM/keyed-engine calls in this plan), but the invariant holds — the ingest script runs with privileged Admin SDK credentials only; never bundle them into client code.
- **Serialization:** JSON only at the API boundary; timestamps are ISO-8601 UTC strings at the callable boundary (Firestore `Timestamp` internally).
- **Naming:** `camelCase` function names with domain prefix `content*` (`contentGetPuzzles`, `contentGetConcepts`, `contentIndexHealthCheck`), matching DEC-Q exactly.
- **Endpoint names are exactly DEC-Q:** `getPuzzles → contentGetPuzzles`, `getConcepts → contentGetConcepts`. The scheduled function is `contentIndexHealthCheck` (PRD §7.14 #23).
- **Canonical error contract (REM-C1):** all thrown errors use the `@chessiant/shared` `ErrorEnvelope`/`ErrorCode` authored verbatim from **PRD §7.2** — `ErrorCode = UNAUTHENTICATED | PERMISSION_DENIED | INVALID_ARGUMENT | NOT_FOUND | ALREADY_EXISTS | FAILED_PRECONDITION | RESOURCE_EXHAUSTED | DEADLINE_EXCEEDED | UNAVAILABLE | INTERNAL`. The rate-limit code is **`RESOURCE_EXHAUSTED`** (never `RATE_LIMITED`). This plan throws codes only via WS03's `appError(code, message, opts?)`; it never constructs envelopes by hand.
- **Canonical Firestore paths (Appendix A):** `puzzles/{puzzleId}` (global; NO client read/write — holds solution), `concepts/{conceptId}` (global; authed read; no client write), `datasetMeta/current` (Functions/admin-only). `users/{uid}/seenPuzzles/{puzzleId}` is **NOT written by this plan** (REM-D1 — WS10 owns it). Use WS01 `paths.ts` helpers where they exist; never hand-build these path strings if a helper exists.
- **Write-ownership:** the ingest script (Admin SDK) is the only writer of `puzzles/*` and `datasetMeta/*`; the Content callables are **pure reads** (REM-D1) — they write nothing. The `contentIndexHealthCheck` scheduled function reads `puzzles`/`datasetMeta` only and writes its drift signal via WS03's metrics/logging interface (REM-E4), not a new collection. The client never writes any of these.
- **Plan ownership (this plan owns, NO other plan edits these):** `scripts/ingest-puzzles/**`, `functions/src/content/**`. Cross-plan needs go through `@chessiant/shared` (WS01) — never edit files outside these two directories. Per **REM-A1**, this plan **owns and is the only writer of** `functions/src/content/index.ts` (the per-domain barrel). WS03's frozen aggregator `functions/src/index.ts` re-exports `export * from './content'`; **this plan does NOT edit `functions/src/index.ts`** (WS03 owns it) and does NOT edit `firestore.indexes.json`/`firestore.rules` (WS02), `packages/shared/**` (WS01), or `packages/testkit/**` (WS01).
- **Cross-domain consumption (REM-C2 pattern):** other plans consume this plan's functions by importing the **type** from `@chessiant/shared` and the **implementation** via the `./content` barrel (dependency injection / direct barrel import), never by reaching into `functions/src/content/**` internals. Specifically: WS10 consumes `serveConceptPuzzles` and WS09 consumes `getWorkedExamples` from `@chessiant/content`'s barrel re-export; this plan publishes their exact names/signatures (Tasks 11, 12, 15) so neither consumer guesses.
- **App Check (REM-E2):** enforcement is handled inside WS03's callable wrapper (gated on `flags.appCheckEnforced`, default OFF in dev/emulator/test). This plan adds no App Check code; it only relies on the wrapper. The scheduled `contentIndexHealthCheck` is not client-facing and is not App-Check-gated.
- **TDD:** every task = write failing test → run (fails) → minimal impl → run (passes) → commit. Conventional Commits. Branch: `feat/ws07-puzzle-content`.
- **Test isolation (REM-F2/REM-F3):** backend tests run against the Firebase Emulator Suite via the `@chessiant/testkit` harness, using the **committed testkit puzzle fixture** (~120 puzzles WITH `movesUci`, valid themes spanning the seeded concepts, assigned `ratingBand`+`rand`) and the testkit `concepts` seed. Never download the live dump in unit/integration/e2e tests. The DEC-V build-time assertion (`verify:themes`) runs against the **committed theme-vocabulary snapshot `packages/shared/src/lichessThemes.ts`** (WS01-owned), NOT the live dump.
- **Definition of Done (whole app):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green (hermetic, against the emulator + testkit fixture + fakes per REM-F3); `firebase deploy` config validated. For this plan specifically: the ingest script typechecks and its unit tests pass against the testkit fixture in the emulator; both Content callables, the `serveConceptPuzzles` export, the `getWorkedExamples` builder, and `contentIndexHealthCheck` pass emulator integration tests.

---

## Architecture Notes & Canonical Interfaces (read before Task 1)

**Canonical types consumed from `@chessiant/shared` (authored in WS01, copied here verbatim from PRD §4 / §7 / §9):**

```ts
// @chessiant/shared — Puzzle (PRD §4.10, exactly as stored)
interface Puzzle {
  puzzleId: string;            // == doc id, 5-char base62 (Lichess PuzzleId)
  fen: string;                 // post-setup FEN (the position the user is shown)
  sideToMove: 'w' | 'b';       // side the user plays
  movesUci: string[];          // SOLUTION line ONLY (setup move removed); never served
  setupFen: string;            // original pre-setup Lichess FEN (provenance)
  setupUci: string;            // opponent's setup move (provenance)
  rating: number;              // int
  ratingDeviation: number;     // int (stored for audit, NOT a filter)
  ratingBand: string;          // 200-pt bucket, zero-padded 4-char low edge, e.g. "1000"
  rand: number;                // uniform float in [0,1), precomputed at ingest
  popularity: number;          // int (-100..100)
  nbPlays: number;             // int >= 0
  themes: string[];            // Lichess themes (real, per DEC-V)
  openingTags: string[];       // may be empty []
  gameUrl: string;             // URL
  schemaVersion: number;       // == DatasetManifest.schemaVersion (currently 3)
}

// @chessiant/shared — PuzzleServeDTO (PRD §9.6.1 / §4.10.2, DEC-C: NO solution fields)
interface PuzzleServeDTO {
  puzzleId: string;
  fen: string;                 // post-setup position to display (== Puzzle.fen)
  sideToMove: 'w' | 'b';
  ratingBand: string;
  themes: string[];
  // NO movesUci, NO setupUci, NO setupFen, NO rating, NO gameUrl.
}

// @chessiant/shared/dto.ts — request/response DTOs (PRD §7.7, DEC-C / DEC-Q)
interface ContentGetPuzzlesRequest {
  conceptId: string;           // resolves to Concept.lichessThemes server-side
  ratingBand: string;          // single 200-pt equality band, e.g. "1000"
  excludePuzzleIds: string[];  // already-seen, to skip (max 50); canonical name; caller-supplied (REM-D1)
  limit: number;               // 1..20
}
interface ContentGetPuzzlesResponse { puzzles: PuzzleServeDTO[]; }

interface ContentGetConceptsRequest { conceptIds?: string[]; includeInactive?: boolean; } // omit = all active
interface ContentGetConceptsResponse { concepts: Concept[]; }

// @chessiant/shared — Concept (PRD §4.11.1)
interface Concept {
  id: string;                  // == doc id, slug (== Lichess theme where 1:1)
  name: string;                // 1..80
  description?: string;        // <= 600
  category: 'tactic' | 'strategy' | 'endgame' | 'opening';
  lichessThemes: string[];     // each a REAL Lichess theme (DEC-V); may be [] for sentinel
  prerequisiteIds: string[];   // each a valid conceptId
  baseDifficulty: number;      // int 0..10
  active: boolean;             // false hides from curriculum (e.g. 'unclassified' sentinel)
  schemaVersion: number;       // current: 1
}

// @chessiant/shared — WorkedExample (PRD §4.11.2 / §11.5.1; canonical field is `caption`, REM-C9)
interface WorkedExample {
  fen: string;                 // post-setup position (== Puzzle.fen)
  movesUci: string[];          // solution line (== Puzzle.movesUci) — server-side ground truth
  caption: string;             // canonical field (NOT seedCaption — REM-C9)
}

// @chessiant/shared — SeenPuzzle (PRD §4.8 / §9.6.5) — DEFINED here for reference ONLY.
// THIS PLAN NEVER WRITES IT (REM-D1). WS10's learningStartSession/learningGradeMove own all writes.
interface SeenPuzzle {
  uid: string;
  puzzleId: string;            // == doc id, Lichess PuzzleId
  conceptId: string;           // concept it was served for
  firstSeenAt: Timestamp;
  lastSeenAt: Timestamp;       // >= firstSeenAt
  attempts: number;            // int >= 0
  solved: boolean;
  schemaVersion: number;       // current: 1
}
```

> If any of the above symbols (especially `PuzzleServeDTO`, `WorkedExample`, `ContentGetPuzzlesRequest/Response`, `ContentGetConceptsRequest/Response`, `Puzzle.setupFen/setupUci/ratingBand/rand/schemaVersion`) is missing from `@chessiant/shared` when execution starts, **do not add it here** — request it be added to shared in WS01 (WS01 is the single owner of shared). This plan assumes WS01 has published them. Likewise `LessonLevel` is the **string enum** `'beginner' | 'intermediate' | 'advanced'` (REM-C7); the numeric `0|1|2|3` axis is a **different** field (`scaffoldLevel`) and is NOT used by this plan — `getWorkedExamples` keys on the string `LessonLevel`.

**Interfaces consumed from WS03 (Backend Function Infra) — used by every callable in this plan:**

```ts
// functions/src/lib (WS03) — the SINGLE canonical wrapper + helpers this plan calls.
// (REM-A1: WS03 publishes exactly ONE wrapper name + handler signature in functions/src/lib;
//  this plan imports THAT name and writes handlers to THAT signature. The names/shapes below are
//  the contract this plan needs; if WS03's exact export names differ, adapt the import — but do
//  NOT reimplement them inside functions/src/content/**.)
function defineCallable<TReq, TRes>(
  opts: { name: string; region?: string; bucket?: string; concurrency?: number; minInstances?: number },
  handler: (req: TReq, ctx: { uid: string; requestId: string }) => Promise<TRes>,
): CallableFunction; // the deployable handle; enforces App Check per flags.appCheckEnforced (REM-E2)

function requireAuth(rawCtx: unknown): string;            // -> uid; throws UNAUTHENTICATED
function validate<T>(schema: ZodSchema<T>, data: unknown): T; // throws INVALID_ARGUMENT (field set)
function rateLimit(uid: string, bucket: string): Promise<void>; // throws RESOURCE_EXHAUSTED (REM-C1)
function appError(code: ErrorCode, message: string, opts?: { field?: string; reason?: string }): never;

// functions/src/lib/logging.ts (WS03, REM-E4) — structured logging + metrics-write interface.
// contentIndexHealthCheck emits its drift signal via this, NOT a new collection.
interface MetricsLogger { warn(event: string, fields: Record<string, unknown>): void; info(event: string, fields: Record<string, unknown>): void; }
function getLogger(requestId?: string): MetricsLogger;
```

> WS03 owns the exact wrapper shape and the logging/metrics interface. The contract this plan needs is: a callable that injects `{uid, requestId}` and enforces App Check; a Zod `validate`; a `rateLimit(uid, bucket)`; a way to throw a canonical `ErrorEnvelope` error via `appError`; and a structured logger for the health check. Do not reimplement these inside `functions/src/content/**`. The scheduled `contentIndexHealthCheck` uses `firebase-functions/v2/scheduler.onSchedule` directly (WS03's callable wrapper is for `onCall`); it still imports `getLogger` from WS03's lib.

**Interfaces consumed from WS01 `paths.ts` (used by both the script and the functions):**

```ts
// @chessiant/shared/paths.ts (WS01)
function puzzleDoc(puzzleId: string): string;        // "puzzles/{puzzleId}"
function conceptDoc(conceptId: string): string;      // "concepts/{conceptId}"
const PUZZLES_COLLECTION = 'puzzles';
const CONCEPTS_COLLECTION = 'concepts';
const DATASET_META_DOC = 'datasetMeta/current';
// NOTE: seenPuzzleDoc exists in paths.ts but is NOT used by this plan (REM-D1 — WS10 owns seen writes).
```

> If a specific helper is absent in WS01, use the literal canonical path string from Appendix A (documented inline in each task) and note it for WS01 to add. Prefer the helper.

**Interfaces consumed from `@chessiant/shared` (band helpers + theme vocab) and `@chessiant/testkit` (fixtures/harness):**

```ts
// @chessiant/shared — rating-band helpers (REM-B1: shared owns cross-cutting band semantics).
// Both the ingest script (Task 5) and the functions (Tasks 11/12) import these from shared so the
// stored ratingBand matches the served query band byte-for-byte. WS01 owns the canonical copy.
function bandOf(rating: number): string;     // 200-pt bucket lower bound, zero-padded 4-char
function bandFanout(band: string): string[]; // [band, ±200, ±400, …] clamped to "0400".."2400"

// @chessiant/shared — committed Lichess theme-vocabulary snapshot (REM-F2). The DEC-V assertion
// (Task 6 / verify:themes) runs against THIS, never the live dump.
const LICHESS_THEME_VOCAB: ReadonlySet<string>; // ~70 canonical Lichess theme tokens

// @chessiant/testkit — emulator harness + committed fixtures (REM-B2). Consumed by every test below.
function withEmulator(fn: (db: Firestore) => Promise<void>): Promise<void>; // start/connect helper
function clearFirestore(db: Firestore): Promise<void>;                       // per-suite reset
function seedConcepts(db: Firestore): Promise<void>;                         // writes the seeded concepts
function seedTestkitPuzzles(db: Firestore): Promise<void>;                   // writes the ~120-puzzle fixture
const TESTKIT_PUZZLES: Puzzle[];                                             // the committed fixture, in-memory
const TESTKIT_CONCEPTS: Concept[];                                          // re-exported seeded concepts
```

> **REM-B1/REM-B2 hard rule:** `bandOf`/`bandFanout` and `LICHESS_THEME_VOCAB` are authored in `@chessiant/shared` by WS01; the harness, `withEmulator`, `seedTestkitPuzzles`, and `TESTKIT_PUZZLES`/`TESTKIT_CONCEPTS` are authored in `@chessiant/testkit` by WS01. This plan **imports** them. It does **not** define its own band helpers, its own emulator bootstrap, or its own puzzle fixture. If `@chessiant/shared` has not yet published `bandOf`/`bandFanout` when execution starts, request WS01 to add them (they are pure, no-dep) — do **not** fork a local copy into either ownership tree. The only band logic authored under WS07 ownership is the ingest script's *use* of the shared helpers.

## File Structure

This plan creates/modifies ONLY files under `scripts/ingest-puzzles/**` and `functions/src/content/**`.

```
scripts/ingest-puzzles/
  package.json              # script package: name @chessiant/ingest-puzzles, deps + "ingest" bin
  tsconfig.json            # extends repo tsconfig.base.json
  src/
    constants.ts           # LICHESS_PUZZLE_URL, RATING_MIN/MAX, MIN_POPULARITY, SCHEMA_VERSION, EXCLUDE_BUFFER
    types.ts               # LichessCsvRow, IngestionReport, DatasetManifest, IngestCounts
    uci.ts                 # uciToMoveObj(uci) -> { from, to, promotion? } for chess.js
    selectedThemes.ts      # loadSelectedThemes(concepts): union of seeded Concept.lichessThemes
    assertThemes.ts        # assertThemesExistInDump(selected, vocab): build-time DEC-V assertion
    filter.ts              # passesFilter(row, selectedThemes): boolean (§9.2.2)
    transform.ts           # rowToPuzzle(row): Puzzle (§9.2.3, solver-perspective normalization)
    ingest.ts              # ingest(deps): orchestrates stream -> filter -> transform -> BulkWriter -> manifest
    stream.ts              # parseCsvRows + openDumpStream(url): http -> zstd -> csv-parse rows
    main.ts                # CLI entry: wires real deps (admin SDK, real stream) and calls ingest()
  test/
    constants.test.ts
    uci.test.ts
    filter.test.ts
    transform.test.ts
    assertThemes.test.ts
    stream.test.ts
    ingest.emulator.test.ts # end-to-end against Firestore emulator (testkit harness) with fixture rows
    fixtures/
      sample-rows.ts        # hand-built LichessCsvRow[] fixtures (accepted + rejected CSV-row cases)

functions/src/content/
  index.ts                 # barrel: re-exports contentGetPuzzles, contentGetConcepts, contentIndexHealthCheck,
                           #         serveConceptPuzzles, getWorkedExamples (WS03 aggregator imports this barrel)
  schemas.ts               # Zod schemas: contentGetPuzzlesSchema, contentGetConceptsSchema
  toServeDTO.ts            # toServeDTO(p: Puzzle): PuzzleServeDTO (strips solution fields, §9.6.6)
  selectPuzzles.ts         # selectPuzzles(db, args): core band-fanout query (§9.6.4); pure-ish, injectable db
  serveConceptPuzzles.ts   # serveConceptPuzzles(db, args): concept->themes resolve + selectPuzzles + toServeDTO,
                           #   NO seen-write (REM-D1). Consumed by WS10. (§9.6.3/§9.6.6)
  getWorkedExamples.ts     # getWorkedExamples(db, conceptId, level): WorkedExample[] for WS09 lessons (§11.5.1)
  contentGetPuzzles.ts     # the contentGetPuzzles callable (§7.7.1) — pure read: query + exclude + DTO (REM-D1)
  contentGetConcepts.ts    # the contentGetConcepts callable (§7.7.2)
  contentIndexHealthCheck.ts # daily scheduled fn (§7.11.2 / §7.14 #23): per-theme/band drift vs manifest
  test/
    schemas.test.ts
    toServeDTO.test.ts
    selectPuzzles.emulator.test.ts
    serveConceptPuzzles.emulator.test.ts
    getWorkedExamples.emulator.test.ts
    contentGetPuzzles.emulator.test.ts
    contentGetConcepts.emulator.test.ts
    contentIndexHealthCheck.emulator.test.ts
    index.test.ts
```

> **Note (REM-B1/B2):** there is intentionally **no** `scripts/ingest-puzzles/src/bands.ts` and **no** `functions/src/content/bands.ts` — band helpers live in `@chessiant/shared`. There is **no** local puzzle-seed helper under `functions/src/content/test/helpers/` — tests use `@chessiant/testkit`'s `seedTestkitPuzzles`/`TESTKIT_PUZZLES`. There is **no** local emulator bootstrap — tests use `@chessiant/testkit`'s `withEmulator`/`clearFirestore`. This removes the duplicated-fixture and duplicated-harness divergence flagged by the stress test.

---

## Task 1: Ingest constants & shared script types

**Files:**
- Create: `scripts/ingest-puzzles/package.json`
- Create: `scripts/ingest-puzzles/tsconfig.json`
- Create: `scripts/ingest-puzzles/src/constants.ts`
- Create: `scripts/ingest-puzzles/src/types.ts`
- Test: `scripts/ingest-puzzles/test/constants.test.ts`

**Interfaces:**
- Consumes: nothing (leaf module). Repo `tsconfig.base.json` (WS01) for `extends`.
- Produces:
  - `LICHESS_PUZZLE_URL: string` = `'https://database.lichess.org/lichess_db_puzzle.csv.zst'`
  - `RATING_MIN = 400`, `RATING_MAX = 2400`, `MIN_POPULARITY = 70`, `SCHEMA_VERSION = 3`, `EXCLUDE_BUFFER = 10`
  - `interface LichessCsvRow { PuzzleId; FEN; Moves; Rating; RatingDeviation; Popularity; NbPlays; Themes; GameUrl; OpeningTags: string }` (all string — the 10 Lichess columns)
  - `interface IngestCounts { read: number; accepted: number; rejected: number; perTheme: Record<string,number>; perBand: Record<string,number> }`
  - `interface IngestionReport { datasetVersion: string; rowsRead: number; accepted: number; rejected: number; perThemeCount: Record<string,number>; perBandCount: Record<string,number>; startedAt: string; completedAt: string }`
  - `interface DatasetManifest { version: string; sourceFile: string; sourceSha256?: string; schemaVersion: number; selectedThemes: string[]; filter: { ratingMin: number; ratingMax: number; minPopularity: number }; puzzleCount: number; perThemeCount: Record<string,number>; perBandCount: Record<string,number>; startedAt: string; completedAt: string }`

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/constants.test.ts
import { describe, it, expect } from 'vitest';
import {
  LICHESS_PUZZLE_URL, RATING_MIN, RATING_MAX, MIN_POPULARITY, SCHEMA_VERSION, EXCLUDE_BUFFER,
} from '../src/constants';

describe('ingest constants', () => {
  it('pins the canonical ingest filter values (DEC-B / §9.2.2)', () => {
    expect(RATING_MIN).toBe(400);
    expect(RATING_MAX).toBe(2400);
    expect(MIN_POPULARITY).toBe(70);
  });
  it('pins schema version 3 and the Lichess dump URL', () => {
    expect(SCHEMA_VERSION).toBe(3);
    expect(LICHESS_PUZZLE_URL).toBe('https://database.lichess.org/lichess_db_puzzle.csv.zst');
    expect(EXCLUDE_BUFFER).toBe(10);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- constants`
Expected: FAIL — `Cannot find module '../src/constants'`.

- [ ] **Step 3: Write minimal implementation**

`scripts/ingest-puzzles/package.json`:
```json
{
  "name": "@chessiant/ingest-puzzles",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "bin": { "ingest": "./dist/main.js" },
  "scripts": {
    "ingest": "tsx src/main.ts",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "test:emulator": "firebase emulators:exec --only firestore \"vitest run\"",
    "lint": "eslint src test"
  },
  "dependencies": {
    "@chessiant/shared": "workspace:*",
    "chess.js": "^1.0.0",
    "csv-parse": "^5.5.0",
    "firebase-admin": "^12.0.0",
    "fzstd": "^0.1.1"
  },
  "devDependencies": {
    "@chessiant/testkit": "workspace:*",
    "tsx": "^4.0.0",
    "typescript": "^5.4.0",
    "vitest": "^1.6.0"
  }
}
```

`scripts/ingest-puzzles/tsconfig.json`:
```json
{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": { "outDir": "dist", "module": "ESNext", "moduleResolution": "Bundler" },
  "include": ["src", "test"]
}
```

`scripts/ingest-puzzles/src/constants.ts`:
```ts
export const LICHESS_PUZZLE_URL = 'https://database.lichess.org/lichess_db_puzzle.csv.zst';
export const RATING_MIN = 400;
export const RATING_MAX = 2400;
export const MIN_POPULARITY = 70;
export const SCHEMA_VERSION = 3; // == DatasetManifest.schemaVersion / Puzzle.schemaVersion (§9.2.3)
export const EXCLUDE_BUFFER = 10; // over-fetch buffer for in-memory exclusion (§9.6.4)
```

`scripts/ingest-puzzles/src/types.ts`:
```ts
// The 10 Lichess CSV columns, all strings (csv-parse columns:true).
export interface LichessCsvRow {
  PuzzleId: string;
  FEN: string;
  Moves: string;
  Rating: string;
  RatingDeviation: string;
  Popularity: string;
  NbPlays: string;
  Themes: string;
  GameUrl: string;
  OpeningTags: string;
}

export interface IngestCounts {
  read: number;
  accepted: number;
  rejected: number;
  perTheme: Record<string, number>;
  perBand: Record<string, number>;
}

export interface IngestionReport {
  datasetVersion: string;
  rowsRead: number;
  accepted: number;
  rejected: number;
  perThemeCount: Record<string, number>;
  perBandCount: Record<string, number>;
  startedAt: string;
  completedAt: string;
}

export interface DatasetManifest {
  version: string;            // ingestion run id, ISO timestamp
  sourceFile: string;         // "lichess_db_puzzle.csv.zst"
  sourceSha256?: string;
  schemaVersion: number;      // == Puzzle.schemaVersion (3)
  selectedThemes: string[];
  filter: { ratingMin: number; ratingMax: number; minPopularity: number };
  puzzleCount: number;
  perThemeCount: Record<string, number>;
  perBandCount: Record<string, number>;
  startedAt: string;
  completedAt: string;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- constants`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/package.json scripts/ingest-puzzles/tsconfig.json scripts/ingest-puzzles/src/constants.ts scripts/ingest-puzzles/src/types.ts scripts/ingest-puzzles/test/constants.test.ts
git commit -m "feat(ingest): add puzzle-ingest package scaffold, constants and types"
```

---

## Task 2: Verify shared rating-band helpers (`bandOf`/`bandFanout`)

**Files:**
- Test: `scripts/ingest-puzzles/test/constants.test.ts` (append a band-contract block — no new src file)

**Interfaces:**
- Consumes: `bandOf`, `bandFanout` from `@chessiant/shared` (REM-B1 — WS01 owns the canonical copy; this plan does NOT define a local `bands.ts`).
- Produces: nothing — this task is a **contract guard** that pins the exact band semantics the ingest transform (Task 5) and the serve query (Task 11) both rely on, so that the stored `ratingBand` and the query band match byte-for-byte. If `@chessiant/shared` has not published these helpers, request WS01 to add them and block until present; do NOT fork a copy.

> **Why a guard instead of an implementation (resolves the prior plan's duplicate-band note):** the earlier draft authored `bandOf`/`bandFanout` in both the script and the functions package and tried to reconcile them by "byte-identical copies" — that is exactly the divergence REM-B1 forbids. The single source of truth is `@chessiant/shared`. This task only asserts the shared helpers behave as the rest of WS07 assumes.

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/constants.test.ts  (append)
import { bandOf, bandFanout } from '@chessiant/shared';

describe('shared bandOf (§9.5) — contract guard for ingest + serve', () => {
  it('buckets ratings into zero-padded 4-char 200-pt bands', () => {
    expect(bandOf(1037)).toBe('1000');
    expect(bandOf(400)).toBe('0400');
    expect(bandOf(599)).toBe('0400');
    expect(bandOf(600)).toBe('0600');
    expect(bandOf(800)).toBe('0800');
    expect(bandOf(1241)).toBe('1200');
    expect(bandOf(2399)).toBe('2200');
    expect(bandOf(2400)).toBe('2400');
  });
});

describe('shared bandFanout (§9.6.4) — contract guard', () => {
  it('yields the requested band first, then nearest neighbors outward', () => {
    expect(bandFanout('1000')).toEqual(['1000', '1200', '0800', '1400', '0600', '1600', '0400', '1800', '2000', '2200', '2400']);
  });
  it('clamps to the ingest window [0400, 2400] with no duplicates', () => {
    const out = bandFanout('0400');
    expect(out[0]).toBe('0400');
    expect(out).not.toContain('0200');
    expect(new Set(out).size).toBe(out.length);
    expect(out).toContain('2400');
  });
  it('handles the top edge band', () => {
    const out = bandFanout('2400');
    expect(out[0]).toBe('2400');
    expect(out).not.toContain('2600');
    expect(out).toContain('0400');
  });
});
```

- [ ] **Step 2: Run test to verify it fails (or passes)**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- constants`
Expected: PASS if WS01 has published `bandOf`/`bandFanout` with these semantics. If it FAILS with `'bandOf' is not exported from '@chessiant/shared'`, **stop and file a WS01 change-request** to add `bandOf`/`bandFanout` to shared `paths.ts`/`bands.ts` with exactly these semantics — do not create a local copy.

- [ ] **Step 3: Implementation**

None in this plan — the helpers are WS01-owned. This task is satisfied once the shared helpers exist and the guard passes.

- [ ] **Step 4: Confirm green**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- constants`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/test/constants.test.ts
git commit -m "test(ingest): pin shared bandOf/bandFanout contract for ingest+serve parity"
```

---

## Task 3: UCI → chess.js move-object helper

**Files:**
- Create: `scripts/ingest-puzzles/src/uci.ts`
- Test: `scripts/ingest-puzzles/test/uci.test.ts`

**Interfaces:**
- Consumes: nothing.
- Produces: `function uciToMoveObj(uci: string): { from: string; to: string; promotion?: 'q'|'r'|'b'|'n' }` — parses a 4- or 5-char UCI string into the object form `chess.js` `.move()` accepts (PRD §9.2.3 references `uciToMoveObj`).

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/uci.test.ts
import { describe, it, expect } from 'vitest';
import { uciToMoveObj } from '../src/uci';

describe('uciToMoveObj', () => {
  it('parses a plain 4-char UCI move', () => {
    expect(uciToMoveObj('e2e4')).toEqual({ from: 'e2', to: 'e4' });
  });
  it('parses a 5-char promotion UCI move', () => {
    expect(uciToMoveObj('f7f8q')).toEqual({ from: 'f7', to: 'f8', promotion: 'q' });
    expect(uciToMoveObj('a2a1n')).toEqual({ from: 'a2', to: 'a1', promotion: 'n' });
  });
  it('throws on malformed UCI', () => {
    expect(() => uciToMoveObj('e2')).toThrow();
    expect(() => uciToMoveObj('z9z9')).toThrow();
    expect(() => uciToMoveObj('e2e4k')).toThrow(); // illegal promotion piece
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- uci`
Expected: FAIL — `Cannot find module '../src/uci'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// scripts/ingest-puzzles/src/uci.ts
const SQUARE = /^[a-h][1-8]$/;
const PROMO = new Set(['q', 'r', 'b', 'n']);

export function uciToMoveObj(uci: string): { from: string; to: string; promotion?: 'q' | 'r' | 'b' | 'n' } {
  if (uci.length !== 4 && uci.length !== 5) throw new Error(`bad UCI length: ${uci}`);
  const from = uci.slice(0, 2);
  const to = uci.slice(2, 4);
  if (!SQUARE.test(from) || !SQUARE.test(to)) throw new Error(`bad UCI squares: ${uci}`);
  if (uci.length === 5) {
    const p = uci[4];
    if (!PROMO.has(p)) throw new Error(`bad UCI promotion: ${uci}`);
    return { from, to, promotion: p as 'q' | 'r' | 'b' | 'n' };
  }
  return { from, to };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- uci`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/src/uci.ts scripts/ingest-puzzles/test/uci.test.ts
git commit -m "feat(ingest): add uciToMoveObj helper for chess.js move parsing"
```

---

## Task 4: Selection filter — `passesFilter`

**Files:**
- Create: `scripts/ingest-puzzles/src/filter.ts`
- Create: `scripts/ingest-puzzles/test/fixtures/sample-rows.ts`
- Test: `scripts/ingest-puzzles/test/filter.test.ts`

**Interfaces:**
- Consumes: `LichessCsvRow` (Task 1), `RATING_MIN`/`RATING_MAX`/`MIN_POPULARITY` (Task 1).
- Produces:
  - `function passesFilter(row: LichessCsvRow, selectedThemes: Set<string>): boolean` — the single authoritative ingest filter (PRD §9.2.2): accept iff `row.Themes ∩ selectedThemes ≥ 1` AND `400 ≤ Rating ≤ 2400` AND `Popularity ≥ 70`.
  - Fixtures `acceptedRow`, `rejectedByRating`, `rejectedByRatingHigh`, `rejectedByPopularity`, `rejectedByTheme`, `rejectedNoTheme` in `sample-rows.ts`. (These are raw **CSV-row** fixtures for unit-testing the ingest transform/filter only; they are NOT the testkit puzzle fixture — REM-B2's `TESTKIT_PUZZLES` is the canonical *served* fixture and is used by the functions/emulator tests.)

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/fixtures/sample-rows.ts
import type { LichessCsvRow } from '../../src/types';

// A real-shaped Lichess CSV row (the example from PRD §4.10): puzzle 00sHx, fork, rating 1241, pop 96.
export const acceptedRow: LichessCsvRow = {
  PuzzleId: '00sHx',
  FEN: 'q3k1nr/1pp1nQpp/3p4/1P2p3/4P3/B1PP1b2/B5PP/5K2 b k - 0 17',
  Moves: 'e8d7 a2e6 d7d8 f7f8',
  Rating: '1241',
  RatingDeviation: '74',
  Popularity: '96',
  NbPlays: '14203',
  Themes: 'fork middlegame short advantage',
  GameUrl: 'https://lichess.org/yyznGmXs/black#34',
  OpeningTags: '',
};

export const rejectedByRating: LichessCsvRow = { ...acceptedRow, PuzzleId: 'lowR', Rating: '350' };
export const rejectedByRatingHigh: LichessCsvRow = { ...acceptedRow, PuzzleId: 'hiR', Rating: '2500' };
export const rejectedByPopularity: LichessCsvRow = { ...acceptedRow, PuzzleId: 'lowP', Popularity: '69' };
export const rejectedByTheme: LichessCsvRow = { ...acceptedRow, PuzzleId: 'badT', Themes: 'rookEndgame long' };
export const rejectedNoTheme: LichessCsvRow = { ...acceptedRow, PuzzleId: 'noT', Themes: '' };
```

```ts
// scripts/ingest-puzzles/test/filter.test.ts
import { describe, it, expect } from 'vitest';
import { passesFilter } from '../src/filter';
import {
  acceptedRow, rejectedByRating, rejectedByRatingHigh, rejectedByPopularity, rejectedByTheme, rejectedNoTheme,
} from './fixtures/sample-rows';

const selected = new Set(['fork', 'pin', 'mateIn2']);

describe('passesFilter (§9.2.2, DEC-B)', () => {
  it('accepts a row meeting all three rules', () => {
    expect(passesFilter(acceptedRow, selected)).toBe(true);
  });
  it('rejects rating below 400 and above 2400', () => {
    expect(passesFilter(rejectedByRating, selected)).toBe(false);
    expect(passesFilter(rejectedByRatingHigh, selected)).toBe(false);
  });
  it('rejects popularity below 70', () => {
    expect(passesFilter(rejectedByPopularity, selected)).toBe(false);
  });
  it('rejects when no theme intersects the selected set (OR-semantics)', () => {
    expect(passesFilter(rejectedByTheme, selected)).toBe(false);
  });
  it('rejects an empty Themes column', () => {
    expect(passesFilter(rejectedNoTheme, selected)).toBe(false);
  });
  it('accepts the inclusive rating boundaries 400 and 2400', () => {
    expect(passesFilter({ ...acceptedRow, Rating: '400' }, selected)).toBe(true);
    expect(passesFilter({ ...acceptedRow, Rating: '2400' }, selected)).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- filter`
Expected: FAIL — `Cannot find module '../src/filter'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// scripts/ingest-puzzles/src/filter.ts
import { RATING_MIN, RATING_MAX, MIN_POPULARITY } from './constants';
import type { LichessCsvRow } from './types';

// §9.2.2 single authoritative ingest filter (DEC-B):
//   theme intersects SELECTED_THEMES (>=1) AND 400<=Rating<=2400 AND Popularity>=70.
export function passesFilter(row: LichessCsvRow, selectedThemes: Set<string>): boolean {
  const rating = parseInt(row.Rating, 10);
  if (!Number.isFinite(rating) || rating < RATING_MIN || rating > RATING_MAX) return false;

  const popularity = parseInt(row.Popularity, 10);
  if (!Number.isFinite(popularity) || popularity < MIN_POPULARITY) return false;

  const themes = row.Themes.trim();
  if (themes === '') return false;
  for (const t of themes.split(/\s+/)) {
    if (selectedThemes.has(t)) return true; // OR-semantics: any one match accepts
  }
  return false;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- filter`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/src/filter.ts scripts/ingest-puzzles/test/filter.test.ts scripts/ingest-puzzles/test/fixtures/sample-rows.ts
git commit -m "feat(ingest): add passesFilter selection criteria (theme/rating/popularity)"
```

---

## Task 5: Row → `Puzzle` transform (solver-perspective normalization)

**Files:**
- Create: `scripts/ingest-puzzles/src/transform.ts`
- Test: `scripts/ingest-puzzles/test/transform.test.ts`

**Interfaces:**
- Consumes: `LichessCsvRow` (Task 1), `SCHEMA_VERSION` (Task 1), `bandOf` from `@chessiant/shared` (REM-B1), `uciToMoveObj` (Task 3), `Chess` from `chess.js`, `Puzzle` from `@chessiant/shared`.
- Produces: `function rowToPuzzle(row: LichessCsvRow, rng?: () => number): Puzzle` — applies the setup move to derive the post-setup `fen`/`sideToMove`, drops the setup move so `movesUci` is the solution line, fills provenance + ingest-derived fields. Throws on illegal setup move/FEN (caller rejects the row). `rng` defaults to `Math.random` (injectable for deterministic tests of `rand`). (PRD §9.2.3 / §9.4.)

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/transform.test.ts
import { describe, it, expect } from 'vitest';
import { Chess } from 'chess.js';
import { rowToPuzzle } from '../src/transform';
import { acceptedRow } from './fixtures/sample-rows';

describe('rowToPuzzle (§9.2.3 / §9.4)', () => {
  it('advances past the setup move and stores the post-setup position as fen', () => {
    const p = rowToPuzzle(acceptedRow, () => 0.5);
    // Manually compute the expected post-setup fen: apply movesUci[0] = e8d7 to the source FEN.
    const c = new Chess(acceptedRow.FEN);
    c.move({ from: 'e8', to: 'd7' });
    expect(p.fen).toBe(c.fen());
    expect(p.setupFen).toBe(acceptedRow.FEN);
    expect(p.setupUci).toBe('e8d7');
  });

  it('stores movesUci as the SOLUTION line only (setup move removed)', () => {
    const p = rowToPuzzle(acceptedRow, () => 0.5);
    expect(p.movesUci).toEqual(['a2e6', 'd7d8', 'f7f8']); // original Moves[1..]
  });

  it('derives sideToMove from the post-setup position', () => {
    const p = rowToPuzzle(acceptedRow, () => 0.5);
    expect(p.sideToMove).toBe('w'); // after black plays e8d7, white is to move
  });

  it('fills canonical scalar + ingest-derived fields', () => {
    const p = rowToPuzzle(acceptedRow, () => 0.42);
    expect(p.puzzleId).toBe('00sHx');
    expect(p.rating).toBe(1241);
    expect(p.ratingDeviation).toBe(74);
    expect(p.popularity).toBe(96);
    expect(p.nbPlays).toBe(14203);
    expect(p.themes).toEqual(['fork', 'middlegame', 'short', 'advantage']);
    expect(p.openingTags).toEqual([]);
    expect(p.gameUrl).toBe('https://lichess.org/yyznGmXs/black#34');
    expect(p.ratingBand).toBe('1200');
    expect(p.rand).toBe(0.42);
    expect(p.schemaVersion).toBe(3);
  });

  it('throws when the setup move is illegal for the FEN', () => {
    const bad = { ...acceptedRow, Moves: 'a1a8 a2e6' }; // a1a8 not legal here
    expect(() => rowToPuzzle(bad, () => 0.5)).toThrow();
  });

  it('splits a non-empty OpeningTags column on whitespace', () => {
    const withTags = { ...acceptedRow, OpeningTags: 'Italian_Game Italian_Game_Other' };
    const p = rowToPuzzle(withTags, () => 0.5);
    expect(p.openingTags).toEqual(['Italian_Game', 'Italian_Game_Other']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- transform`
Expected: FAIL — `Cannot find module '../src/transform'`.

- [ ] **Step 3: Write minimal implementation**

Implement exactly per PRD §9.2.3:

```ts
// scripts/ingest-puzzles/src/transform.ts
import { Chess } from 'chess.js';
import { bandOf, type Puzzle } from '@chessiant/shared';
import type { LichessCsvRow } from './types';
import { SCHEMA_VERSION } from './constants';
import { uciToMoveObj } from './uci';

// Row -> Puzzle (§9.2.3). Lichess FEN is BEFORE the opponent's setup move (movesUci[0]);
// the position the USER faces is AFTER that setup move. Throws on illegal setup move/FEN.
export function rowToPuzzle(r: LichessCsvRow, rng: () => number = Math.random): Puzzle {
  const themes = r.Themes.trim() === '' ? [] : r.Themes.trim().split(/\s+/);
  const openingTags = r.OpeningTags.trim() === '' ? [] : r.OpeningTags.trim().split(/\s+/);
  const allMoves = r.Moves.trim().split(/\s+/); // e.g. ["e8d7","a2e6","d7d8","f7f8"]
  if (allMoves.length < 2) throw new Error(`too few moves: ${r.PuzzleId}`);

  const setupUci = allMoves[0];
  const chess = new Chess(r.FEN); // throws on invalid FEN
  const setupMove = chess.move(uciToMoveObj(setupUci)); // throws on illegal move
  if (!setupMove) throw new Error(`illegal setup move: ${r.PuzzleId}`);

  const fen = chess.fen();                 // CANONICAL served position (post-setup)
  const sideToMove = chess.turn() as 'w' | 'b';
  const rating = parseInt(r.Rating, 10);

  return {
    puzzleId: r.PuzzleId,
    fen,
    sideToMove,
    movesUci: allMoves.slice(1),           // SOLUTION line only (setup move dropped)
    setupFen: r.FEN,
    setupUci,
    rating,
    ratingDeviation: parseInt(r.RatingDeviation, 10),
    popularity: parseInt(r.Popularity, 10),
    nbPlays: parseInt(r.NbPlays, 10),
    themes,
    openingTags,
    gameUrl: r.GameUrl,
    ratingBand: bandOf(rating),            // shared helper (REM-B1) — matches the serve query band
    rand: rng(),
    schemaVersion: SCHEMA_VERSION,
  };
}
```

> Note: `chess.js` v1 `new Chess(fen)` and `.move()` throw on invalid input — the `try/catch` in the orchestrator (Task 8) converts these throws into a rejected-row count per §9.2.5.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- transform`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/src/transform.ts scripts/ingest-puzzles/test/transform.test.ts
git commit -m "feat(ingest): add rowToPuzzle solver-perspective normalization transform"
```

---

## Task 6: SELECTED_THEMES loader + dump-vocabulary assertion (DEC-V)

**Files:**
- Create: `scripts/ingest-puzzles/src/selectedThemes.ts`
- Create: `scripts/ingest-puzzles/src/assertThemes.ts`
- Test: `scripts/ingest-puzzles/test/assertThemes.test.ts`

**Interfaces:**
- Consumes: `Concept` from `@chessiant/shared`; the committed `LICHESS_THEME_VOCAB` from `@chessiant/shared` (REM-F2 — the vocabulary the assertion runs against is the **committed snapshot**, never the live dump).
- Produces:
  - `function loadSelectedThemes(concepts: Pick<Concept, 'lichessThemes'>[]): Set<string>` — unions `lichessThemes` over all seeded concepts (PRD §9.2.2). The `unclassified` sentinel contributes nothing (its `lichessThemes` is `[]`).
  - `function assertThemesExistInDump(selected: Set<string>, vocabulary: Set<string>): void` — throws (non-zero exit semantics) if any selected theme is absent from the supplied vocabulary (PRD §9.2.7, DEC-V). **In CI/`verify:themes` and in the orchestrator, `vocabulary` is `LICHESS_THEME_VOCAB` (the committed snapshot)** — REM-F2. The out-of-band live ingest may additionally cross-check against a fresh dump pass, but that path never runs in CI.

> **REM-F2 resolution of the prior `verify:themes`-needs-the-dump blocker:** the DEC-V assertion's input is the committed `packages/shared/src/lichessThemes.ts` snapshot (WS01-owned, ~70 tokens). No GB-scale download in the merge gate. A separate, manually-run job refreshes the committed snapshot from a fresh dump on the quarterly cadence; this plan does not own that job.

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/assertThemes.test.ts
import { describe, it, expect } from 'vitest';
import { LICHESS_THEME_VOCAB } from '@chessiant/shared';
import { loadSelectedThemes } from '../src/selectedThemes';
import { assertThemesExistInDump } from '../src/assertThemes';

describe('loadSelectedThemes (§9.2.2)', () => {
  it('unions lichessThemes across concepts and drops empties', () => {
    const set = loadSelectedThemes([
      { lichessThemes: ['fork', 'middlegame'] },
      { lichessThemes: ['pin', 'fork'] },
      { lichessThemes: [] }, // sentinel
    ]);
    expect([...set].sort()).toEqual(['fork', 'middlegame', 'pin']);
  });
});

describe('assertThemesExistInDump (§9.2.7, DEC-V) against the committed vocab snapshot (REM-F2)', () => {
  it('passes when every selected theme exists in the committed vocabulary', () => {
    expect(() =>
      assertThemesExistInDump(new Set(['fork', 'pin']), new Set(['fork', 'pin', 'skewer'])),
    ).not.toThrow();
  });
  it('throws loudly listing every missing theme (e.g. decoy is NOT a Lichess theme)', () => {
    expect(() =>
      assertThemesExistInDump(new Set(['fork', 'decoy']), new Set(['fork', 'attraction'])),
    ).toThrow(/decoy/);
  });
  it('the committed snapshot is a real, non-empty Lichess theme set', () => {
    // Guards REM-F2: the snapshot exists and contains canonical tokens, so verify:themes has an input.
    expect(LICHESS_THEME_VOCAB.has('fork')).toBe(true);
    expect(LICHESS_THEME_VOCAB.has('attraction')).toBe(true);
    expect(LICHESS_THEME_VOCAB.has('decoy')).toBe(false); // 'decoy' is NOT a Lichess theme
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- assertThemes`
Expected: FAIL — `Cannot find module '../src/selectedThemes'`. (If `LICHESS_THEME_VOCAB` is not exported by `@chessiant/shared`, file a WS01 change-request per REM-F2; do not author the snapshot here.)

- [ ] **Step 3: Write minimal implementation**

```ts
// scripts/ingest-puzzles/src/selectedThemes.ts
import type { Concept } from '@chessiant/shared';

// §9.2.2: SELECTED_THEMES = union of lichessThemes over all seeded concepts.
export function loadSelectedThemes(concepts: Pick<Concept, 'lichessThemes'>[]): Set<string> {
  const set = new Set<string>();
  for (const c of concepts) for (const t of c.lichessThemes) set.add(t);
  return set;
}
```

```ts
// scripts/ingest-puzzles/src/assertThemes.ts
// §9.2.7 DEC-V build-time assertion: every selected theme must exist in the supplied vocabulary,
// else the build fails loudly (no docs written). In CI/verify:themes the vocabulary is the committed
// LICHESS_THEME_VOCAB snapshot from @chessiant/shared (REM-F2), NEVER the live dump.
// Guards against e.g. 'decoy' (use 'attraction').
export function assertThemesExistInDump(selected: Set<string>, vocabulary: Set<string>): void {
  const missing = [...selected].filter((t) => !vocabulary.has(t)).sort();
  if (missing.length > 0) {
    throw new Error(
      `DEC-V assertion failed: ${missing.length} selected theme(s) absent from the Lichess theme vocabulary: ` +
        missing.join(', ') +
        '. Every Concept.lichessThemes value must be a real Lichess theme (e.g. use "attraction", not "decoy").',
    );
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- assertThemes`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/src/selectedThemes.ts scripts/ingest-puzzles/src/assertThemes.ts scripts/ingest-puzzles/test/assertThemes.test.ts
git commit -m "feat(ingest): add SELECTED_THEMES union loader and DEC-V assertion vs committed vocab snapshot"
```

---

## Task 7: Dump stream opener (http → zstd → CSV rows)

**Files:**
- Create: `scripts/ingest-puzzles/src/stream.ts`
- Test: `scripts/ingest-puzzles/test/stream.test.ts`

**Interfaces:**
- Consumes: `LICHESS_PUZZLE_URL` (Task 1); `fzstd` (decompress), `csv-parse` (parser), Node `stream`.
- Produces:
  - `function parseCsvRows(buf: Uint8Array): Promise<LichessCsvRow[]>` — decompresses a `.zst` buffer (or accepts already-decompressed CSV bytes) and parses the CSV with `columns:true` into typed rows. (Used by the unit test with a small in-memory plain-CSV fixture; no network, no real `.zst`.)
  - `async function* openDumpStream(url: string, fetchImpl?: typeof fetch): AsyncGenerator<LichessCsvRow>` — streams the live dump: fetch → zstd decompress stream → `csv-parse` stream → yields rows one at a time (PRD §9.2.1, never fully buffered). `fetchImpl` injectable. **This streaming path is exercised only by the out-of-band live `npm run ingest` smoke (REM-F2), never in unit tests.**

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/stream.test.ts
import { describe, it, expect } from 'vitest';
import { parseCsvRows } from '../src/stream';

const CSV = [
  'PuzzleId,FEN,Moves,Rating,RatingDeviation,Popularity,NbPlays,Themes,GameUrl,OpeningTags',
  '00sHx,q3k1nr/1pp1nQpp/3p4/1P2p3/4P3/B1PP1b2/B5PP/5K2 b k - 0 17,e8d7 a2e6 d7d8 f7f8,1241,74,96,14203,fork middlegame short advantage,https://lichess.org/yyznGmXs/black#34,',
].join('\n');

describe('parseCsvRows', () => {
  it('parses plain CSV bytes into typed LichessCsvRow records (columns:true)', async () => {
    const rows = await parseCsvRows(new TextEncoder().encode(CSV));
    expect(rows).toHaveLength(1);
    expect(rows[0].PuzzleId).toBe('00sHx');
    expect(rows[0].Themes).toBe('fork middlegame short advantage');
    expect(rows[0].OpeningTags).toBe('');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- stream`
Expected: FAIL — `Cannot find module '../src/stream'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// scripts/ingest-puzzles/src/stream.ts
import { parse } from 'csv-parse';
import { decompress } from 'fzstd';
import { Readable } from 'node:stream';
import { LICHESS_PUZZLE_URL } from './constants';
import type { LichessCsvRow } from './types';

const ZSTD_MAGIC = [0x28, 0xb5, 0x2f, 0xfd];

function isZstd(buf: Uint8Array): boolean {
  return buf.length >= 4 && ZSTD_MAGIC.every((b, i) => buf[i] === b);
}

// Parse a (possibly zstd-compressed) CSV buffer into typed rows. Used by tests with plain CSV;
// production uses openDumpStream for the multi-GB file (out-of-band only).
export async function parseCsvRows(buf: Uint8Array): Promise<LichessCsvRow[]> {
  const csvBytes = isZstd(buf) ? decompress(buf) : buf;
  const records: LichessCsvRow[] = [];
  const parser = Readable.from(Buffer.from(csvBytes)).pipe(parse({ columns: true, skip_empty_lines: true }));
  for await (const rec of parser) records.push(rec as LichessCsvRow);
  return records;
}

// Streaming production path (§9.2.1): fetch -> zstd decompress stream -> csv-parse stream -> rows.
// EXERCISED ONLY BY THE OUT-OF-BAND LIVE INGEST (REM-F2), never in CI/unit tests.
export async function* openDumpStream(
  url: string = LICHESS_PUZZLE_URL,
  fetchImpl: typeof fetch = fetch,
): AsyncGenerator<LichessCsvRow> {
  const res = await fetchImpl(url);
  if (!res.ok || !res.body) throw new Error(`dump fetch failed: ${res.status}`);
  const { Decompress } = await import('fzstd');
  const parser = parse({ columns: true, skip_empty_lines: true });
  const decoder = new Decompress((chunk: Uint8Array) => parser.write(Buffer.from(chunk)));

  const reader = res.body.getReader();
  const pump = (async () => {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      decoder.push(value as Uint8Array);
    }
    parser.end();
  })();

  for await (const rec of parser) yield rec as LichessCsvRow;
  await pump;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test -- stream`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/src/stream.ts scripts/ingest-puzzles/test/stream.test.ts
git commit -m "feat(ingest): add CSV/zstd stream parsing (parseCsvRows + openDumpStream)"
```

---

## Task 8: Ingest orchestrator (`ingest`) + emulator integration

**Files:**
- Create: `scripts/ingest-puzzles/src/ingest.ts`
- Create: `scripts/ingest-puzzles/src/main.ts`
- Test: `scripts/ingest-puzzles/test/ingest.emulator.test.ts`

**Interfaces:**
- Consumes: `passesFilter` (Task 4), `rowToPuzzle` (Task 5), `loadSelectedThemes`/`assertThemesExistInDump` (Task 6), constants (Task 1), `Puzzle`/`Concept`/`DatasetManifest` types; Firebase Admin `Firestore` + `BulkWriter`; `paths.ts` helpers (`puzzleDoc`, `DATASET_META_DOC`, `CONCEPTS_COLLECTION`); the `@chessiant/testkit` harness (`withEmulator`/`clearFirestore`/`seedConcepts`) for the emulator test.
- Produces: `function ingest(deps: { db: Firestore; rows: AsyncIterable<LichessCsvRow> | LichessCsvRow[]; dumpVocabulary: Set<string>; now?: () => Date; rng?: () => number }): Promise<IngestionReport>` — the orchestration of §9.2.5: load SELECTED_THEMES from `/concepts`, assert vocabulary, stream→filter→transform→BulkWriter.set, then publish `datasetMeta/current` LAST. `rows` is injectable (array in tests, `openDumpStream(...)` in production).

> **REM-B2/REM-F2:** the emulator test uses the `@chessiant/testkit` harness for start/connect/clear and `seedConcepts` to write the seeded `concepts`. The test passes a small array of raw CSV-row fixtures (Task 4 `sample-rows`) and a small explicit `dumpVocabulary` set — it does NOT use the live dump and does NOT use `TESTKIT_PUZZLES` (those are post-ingest `Puzzle` docs; this test exercises the row→doc pipeline). No bespoke emulator bootstrap is authored here.

- [ ] **Step 1: Write the failing test**

```ts
// scripts/ingest-puzzles/test/ingest.emulator.test.ts
import { describe, it, expect } from 'vitest';
import { withEmulator, clearFirestore } from '@chessiant/testkit';
import { ingest } from '../src/ingest';
import { acceptedRow, rejectedByPopularity, rejectedByTheme } from './fixtures/sample-rows';

describe('ingest (§9.2.5, emulator via @chessiant/testkit)', () => {
  it('writes only accepted rows as Puzzle docs and publishes the manifest last', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await db.doc('concepts/fork').set({
        id: 'fork', name: 'Fork', category: 'tactic', lichessThemes: ['fork'],
        prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1,
      });
      await db.doc('concepts/unclassified').set({
        id: 'unclassified', name: 'Unclassified', category: 'tactic', lichessThemes: [],
        prerequisiteIds: [], baseDifficulty: 0, active: false, schemaVersion: 1,
      });

      const report = await ingest({
        db,
        rows: [acceptedRow, rejectedByPopularity, rejectedByTheme],
        dumpVocabulary: new Set(['fork', 'middlegame', 'short', 'advantage', 'rookEndgame', 'long']),
        now: () => new Date('2026-06-27T00:00:00.000Z'),
        rng: () => 0.5,
      });

      expect(report.accepted).toBe(1);
      expect(report.rejected).toBe(2);

      const puzzle = (await db.doc('puzzles/00sHx').get()).data();
      expect(puzzle).toBeTruthy();
      expect(puzzle!.fen).not.toBe(acceptedRow.FEN); // post-setup
      expect(puzzle!.movesUci).toEqual(['a2e6', 'd7d8', 'f7f8']);
      expect(puzzle!.ratingBand).toBe('1200');

      const manifest = (await db.doc('datasetMeta/current').get()).data();
      expect(manifest!.puzzleCount).toBe(1);
      expect(manifest!.schemaVersion).toBe(3);
      expect(manifest!.selectedThemes).toEqual(['fork']);
      expect(manifest!.perBandCount['1200']).toBe(1);
      expect(manifest!.filter).toEqual({ ratingMin: 400, ratingMax: 2400, minPopularity: 70 });
    });
  });

  it('fails loudly (no docs written) when a selected theme is missing from the vocabulary', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await db.doc('concepts/fork').set({
        id: 'fork', name: 'Fork', category: 'tactic', lichessThemes: ['fork', 'decoy'],
        prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1,
      });
      await expect(
        ingest({ db, rows: [acceptedRow], dumpVocabulary: new Set(['fork', 'attraction']), rng: () => 0.5 }),
      ).rejects.toThrow(/decoy/);
      const snap = await db.collection('puzzles').get();
      expect(snap.empty).toBe(true); // assertion runs BEFORE any write
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/ingest-puzzles test:emulator -- ingest`
Expected: FAIL — `Cannot find module '../src/ingest'`.

- [ ] **Step 3: Write minimal implementation**

Implement exactly per the §9.2.5 pseudocode. Publish the manifest LAST.

```ts
// scripts/ingest-puzzles/src/ingest.ts
import type { Firestore } from 'firebase-admin/firestore';
import type { Concept } from '@chessiant/shared';
import type { LichessCsvRow, IngestionReport, IngestCounts, DatasetManifest } from './types';
import { RATING_MIN, RATING_MAX, MIN_POPULARITY, SCHEMA_VERSION } from './constants';
import { loadSelectedThemes } from './selectedThemes';
import { assertThemesExistInDump } from './assertThemes';
import { passesFilter } from './filter';
import { rowToPuzzle } from './transform';

export interface IngestDeps {
  db: Firestore;
  rows: AsyncIterable<LichessCsvRow> | LichessCsvRow[];
  dumpVocabulary: Set<string>;
  now?: () => Date;
  rng?: () => number;
}

export async function ingest(deps: IngestDeps): Promise<IngestionReport> {
  const now = deps.now ?? (() => new Date());
  const rng = deps.rng ?? Math.random;
  const startedAt = now().toISOString();

  // 1. SELECTED_THEMES := union(concept.lichessThemes)
  const conceptsSnap = await deps.db.collection('concepts').get();
  const concepts = conceptsSnap.docs.map((d) => d.data() as Concept);
  const selectedThemes = loadSelectedThemes(concepts);

  // 2. BUILD-TIME ASSERTION (DEC-V) — before any write.
  assertThemesExistInDump(selectedThemes, deps.dumpVocabulary);

  const counts: IngestCounts = { read: 0, accepted: 0, rejected: 0, perTheme: {}, perBand: {} };
  const writer = deps.db.bulkWriter();

  for await (const row of deps.rows as AsyncIterable<LichessCsvRow>) {
    counts.read++;
    if (!passesFilter(row, selectedThemes)) { counts.rejected++; continue; }
    let doc;
    try {
      doc = rowToPuzzle(row, rng);
    } catch {
      counts.rejected++; continue; // malformed row / illegal setup move -> skip
    }
    void writer.set(deps.db.doc(`puzzles/${doc.puzzleId}`), doc);
    counts.accepted++;
    for (const t of doc.themes) if (selectedThemes.has(t)) counts.perTheme[t] = (counts.perTheme[t] ?? 0) + 1;
    counts.perBand[doc.ratingBand] = (counts.perBand[doc.ratingBand] ?? 0) + 1;
  }

  await writer.close(); // flush + await all writes

  const completedAt = now().toISOString();
  const manifest: DatasetManifest = {
    version: startedAt,
    sourceFile: 'lichess_db_puzzle.csv.zst',
    schemaVersion: SCHEMA_VERSION,
    selectedThemes: [...selectedThemes].sort(),
    filter: { ratingMin: RATING_MIN, ratingMax: RATING_MAX, minPopularity: MIN_POPULARITY },
    puzzleCount: counts.accepted,
    perThemeCount: counts.perTheme,
    perBandCount: counts.perBand,
    startedAt,
    completedAt,
  };
  await deps.db.doc('datasetMeta/current').set(manifest); // publish atomically LAST

  return {
    datasetVersion: manifest.version,
    rowsRead: counts.read,
    accepted: counts.accepted,
    rejected: counts.rejected,
    perThemeCount: counts.perTheme,
    perBandCount: counts.perBand,
    startedAt,
    completedAt,
  };
}
```

```ts
// scripts/ingest-puzzles/src/main.ts — CLI entry: real deps (Admin SDK + live stream).
// OUT-OF-BAND OPERATOR/ADMIN STEP ONLY (REM-F2): never invoked in CI, tests, or an agent build pass.
import { initializeApp, applicationDefault } from 'firebase-admin/app';
import { getFirestore } from 'firebase-admin/firestore';
import { LICHESS_THEME_VOCAB } from '@chessiant/shared';
import { openDumpStream } from './stream';
import { ingest } from './ingest';
import { LICHESS_PUZZLE_URL } from './constants';

async function run() {
  initializeApp({ credential: applicationDefault() });
  const db = getFirestore();
  // The DEC-V assertion runs against the committed vocab snapshot (REM-F2); the live ingest uses it
  // as the authoritative vocabulary, avoiding a separate full-dump vocabulary pass.
  const dumpVocabulary = new Set<string>(LICHESS_THEME_VOCAB);
  const report = await ingest({ db, rows: openDumpStream(LICHESS_PUZZLE_URL), dumpVocabulary });
  // eslint-disable-next-line no-console
  console.log('Ingestion report:', JSON.stringify(report, null, 2));
}

run().catch((err) => {
  // eslint-disable-next-line no-console
  console.error('Ingestion failed:', err);
  process.exit(1);
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/ingest-puzzles test:emulator -- ingest`
Expected: PASS (1 accepted, 2 rejected; manifest published; DEC-V assertion blocks writes).

- [ ] **Step 5: Commit**

```bash
git add scripts/ingest-puzzles/src/ingest.ts scripts/ingest-puzzles/src/main.ts scripts/ingest-puzzles/test/ingest.emulator.test.ts
git commit -m "feat(ingest): add ingest orchestrator with BulkWriter + manifest-last publish"
```

---

## Task 9: Content Zod schemas

**Files:**
- Create: `functions/src/content/schemas.ts`
- Test: `functions/src/content/test/schemas.test.ts`

**Interfaces:**
- Consumes: `ContentGetPuzzlesRequest`, `ContentGetConceptsRequest` from `@chessiant/shared`; `zod`.
- Produces:
  - `const contentGetPuzzlesSchema: ZodType<ContentGetPuzzlesRequest>` — validates `conceptId` non-empty, `ratingBand` matches `/^[0-9]{4}$/`, `excludePuzzleIds` array of strings max length 50, `limit` int 1..20 (PRD §7.7.1 errors).
  - `const contentGetConceptsSchema: ZodType<ContentGetConceptsRequest>` — optional `conceptIds` string[], optional `includeInactive` boolean (PRD §7.7.2).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/schemas.test.ts
import { describe, it, expect } from 'vitest';
import { contentGetPuzzlesSchema, contentGetConceptsSchema } from '../schemas';

describe('contentGetPuzzlesSchema (§7.7.1)', () => {
  it('accepts a valid request', () => {
    const r = contentGetPuzzlesSchema.parse({ conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: ['00sHx'], limit: 5 });
    expect(r.limit).toBe(5);
  });
  it('rejects a malformed ratingBand', () => {
    expect(() => contentGetPuzzlesSchema.parse({ conceptId: 'fork', ratingBand: '1200x', excludePuzzleIds: [], limit: 5 })).toThrow();
    expect(() => contentGetPuzzlesSchema.parse({ conceptId: 'fork', ratingBand: '12', excludePuzzleIds: [], limit: 5 })).toThrow();
  });
  it('rejects limit out of 1..20', () => {
    expect(() => contentGetPuzzlesSchema.parse({ conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 0 })).toThrow();
    expect(() => contentGetPuzzlesSchema.parse({ conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 21 })).toThrow();
  });
  it('rejects an oversized excludePuzzleIds (>50)', () => {
    const ids = Array.from({ length: 51 }, (_, i) => `p${i}`);
    expect(() => contentGetPuzzlesSchema.parse({ conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: ids, limit: 5 })).toThrow();
  });
  it('rejects an empty conceptId', () => {
    expect(() => contentGetPuzzlesSchema.parse({ conceptId: '', ratingBand: '1200', excludePuzzleIds: [], limit: 5 })).toThrow();
  });
});

describe('contentGetConceptsSchema (§7.7.2)', () => {
  it('accepts an empty object (all active)', () => {
    expect(contentGetConceptsSchema.parse({})).toEqual({});
  });
  it('accepts conceptIds + includeInactive', () => {
    const r = contentGetConceptsSchema.parse({ conceptIds: ['fork'], includeInactive: true });
    expect(r.includeInactive).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test -- content/test/schemas`
Expected: FAIL — `Cannot find module '../schemas'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/schemas.ts
import { z } from 'zod';

export const contentGetPuzzlesSchema = z.object({
  conceptId: z.string().min(1),
  ratingBand: z.string().regex(/^[0-9]{4}$/, 'ratingBand must be a 4-digit band id, e.g. "1200"'),
  excludePuzzleIds: z.array(z.string()).max(50),
  limit: z.number().int().min(1).max(20),
});

export const contentGetConceptsSchema = z.object({
  conceptIds: z.array(z.string()).optional(),
  includeInactive: z.boolean().optional(),
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test -- content/test/schemas`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/schemas.ts functions/src/content/test/schemas.test.ts
git commit -m "feat(content): add Zod request schemas for contentGetPuzzles/contentGetConcepts"
```

---

## Task 10: `toServeDTO` — strip solution fields

**Files:**
- Create: `functions/src/content/toServeDTO.ts`
- Test: `functions/src/content/test/toServeDTO.test.ts`

**Interfaces:**
- Consumes: `Puzzle`, `PuzzleServeDTO` from `@chessiant/shared`.
- Produces: `function toServeDTO(p: Puzzle): PuzzleServeDTO` — returns exactly `{ puzzleId, fen, sideToMove, ratingBand, themes }`; never includes `movesUci`/`setupUci`/`setupFen`/`rating`/`popularity`/`nbPlays`/`gameUrl`/`rand` (PRD §9.6.6, DEC-C).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/toServeDTO.test.ts
import { describe, it, expect } from 'vitest';
import { toServeDTO } from '../toServeDTO';
import type { Puzzle } from '@chessiant/shared';

const puzzle: Puzzle = {
  puzzleId: '00sHx',
  fen: 'q3k1nr/1pp1nQpp/3p4/1P2p3/4P3/B1PP1b2/B5PP/5K2 w k - 1 18',
  sideToMove: 'w',
  movesUci: ['a2e6', 'd7d8', 'f7f8'],
  setupFen: 'q3k1nr/1pp1nQpp/3p4/1P2p3/4P3/B1PP1b2/B5PP/5K2 b k - 0 17',
  setupUci: 'e8d7',
  rating: 1241,
  ratingDeviation: 74,
  ratingBand: '1200',
  rand: 0.48213,
  popularity: 96,
  nbPlays: 14203,
  themes: ['fork', 'middlegame', 'short', 'advantage'],
  openingTags: [],
  gameUrl: 'https://lichess.org/yyznGmXs/black#34',
  schemaVersion: 3,
};

describe('toServeDTO (§9.6.6, DEC-C)', () => {
  it('returns exactly the five serve fields', () => {
    expect(toServeDTO(puzzle)).toEqual({
      puzzleId: '00sHx',
      fen: 'q3k1nr/1pp1nQpp/3p4/1P2p3/4P3/B1PP1b2/B5PP/5K2 w k - 1 18',
      sideToMove: 'w',
      ratingBand: '1200',
      themes: ['fork', 'middlegame', 'short', 'advantage'],
    });
  });
  it('never leaks any solution or provenance field', () => {
    const dto = toServeDTO(puzzle) as Record<string, unknown>;
    for (const k of ['movesUci', 'setupUci', 'setupFen', 'rating', 'popularity', 'nbPlays', 'gameUrl', 'rand']) {
      expect(k in dto).toBe(false);
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test -- content/test/toServeDTO`
Expected: FAIL — `Cannot find module '../toServeDTO'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/toServeDTO.ts
import type { Puzzle, PuzzleServeDTO } from '@chessiant/shared';

// §9.6.6 / DEC-C: strip every solution + provenance field. The DTO is EXACTLY these five fields.
export function toServeDTO(p: Puzzle): PuzzleServeDTO {
  return {
    puzzleId: p.puzzleId,
    fen: p.fen,
    sideToMove: p.sideToMove,
    ratingBand: p.ratingBand,
    themes: p.themes,
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test -- content/test/toServeDTO`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/toServeDTO.ts functions/src/content/test/toServeDTO.test.ts
git commit -m "feat(content): add toServeDTO that strips puzzle solution fields"
```

---

## Task 11: `selectPuzzles` — band-fanout random query (core selection)

**Files:**
- Create: `functions/src/content/selectPuzzles.ts`
- Test: `functions/src/content/test/selectPuzzles.emulator.test.ts`

**Interfaces:**
- Consumes: `Puzzle` from `@chessiant/shared`; `bandFanout` from `@chessiant/shared` (REM-B1 — NO local `bands.ts` fallback); `EXCLUDE_BUFFER` (define locally as `10` — do not import from the script package); Firebase Admin `Firestore`; the `@chessiant/testkit` harness (`withEmulator`/`clearFirestore`/`seedTestkitPuzzles`/`TESTKIT_PUZZLES`) for the emulator test.
- Produces:
  - `async function selectPuzzles(db: Firestore, args: { themes: string[]; ratingBand: string; excludePuzzleIds: Set<string>; limit: number; rng?: () => number }): Promise<Puzzle[]>` — runs the §9.6.4 canonical query: for each band in `bandFanout(ratingBand)`, `themes array-contains-any` + `ratingBand ==` + `rand >=` pivot (wrap-around with `rand <` pivot), drop excluded/duplicate ids, accumulate up to `limit` (PRD §9.6.3/§9.6.4). Returns full `Puzzle[]` (callers strip to DTO).

> **Composite index ownership (REM-A2):** the index `themes (ARRAY_CONTAINS_ANY) + ratingBand (ASC) + rand (ASC)` is authored by WS02 in `firestore.indexes.json` **verbatim from PRD §4.15** in Wave 1. This plan does NOT edit `firestore.indexes.json`. The emulator does not require the index to be declared to run the query; if a case errors with `FAILED_PRECONDITION`, that is a WS02 change-request (the field/order diverged from §4.15), flagged at the wave boundary — not an edit here.
>
> **Fixture (REM-B2):** the emulator test seeds via `@chessiant/testkit`'s `seedTestkitPuzzles`/`TESTKIT_PUZZLES` (the committed ~120-puzzle fixture) plus, where a precise `rand`/`band` arrangement is needed for a deterministic assertion, a few targeted `Puzzle` literals built inline from a `TESTKIT_PUZZLES[0]` spread. There is NO local `makePuzzle`/`seedPuzzles` helper (removed — it duplicated the testkit fixture).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/selectPuzzles.emulator.test.ts
import { describe, it, expect } from 'vitest';
import { withEmulator, clearFirestore, TESTKIT_PUZZLES } from '@chessiant/testkit';
import type { Puzzle } from '@chessiant/shared';
import { selectPuzzles } from '../selectPuzzles';

// Build deterministic Puzzle docs by spreading the committed fixture's shape (REM-B2) and overriding
// only the fields the band-fanout assertions key on. This avoids a local fixture factory.
const base = TESTKIT_PUZZLES[0];
const mk = (over: Pick<Puzzle, 'puzzleId' | 'ratingBand' | 'themes' | 'rand'>): Puzzle => ({
  ...base,
  rating: parseInt(over.ratingBand, 10) + 50,
  ...over,
});
const seed = async (db: import('firebase-admin/firestore').Firestore, ps: Puzzle[]) =>
  Promise.all(ps.map((p) => db.doc(`puzzles/${p.puzzleId}`).set(p)));

describe('selectPuzzles (§9.6.4, emulator via @chessiant/testkit)', () => {
  it('returns up to limit puzzles matching theme + band', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await seed(db, [
        mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.1 }),
        mk({ puzzleId: 'b', ratingBand: '1200', themes: ['fork'], rand: 0.5 }),
        mk({ puzzleId: 'c', ratingBand: '1200', themes: ['fork'], rand: 0.9 }),
      ]);
      const got = await selectPuzzles(db, { themes: ['fork'], ratingBand: '1200', excludePuzzleIds: new Set(), limit: 2, rng: () => 0 });
      expect(got).toHaveLength(2);
      expect(got.every((p) => p.themes.includes('fork'))).toBe(true);
    });
  });

  it('honors OR-semantics across themes (array-contains-any)', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await seed(db, [
        mk({ puzzleId: 'p', ratingBand: '1200', themes: ['pin'], rand: 0.2 }),
        mk({ puzzleId: 'f', ratingBand: '1200', themes: ['fork'], rand: 0.3 }),
      ]);
      const got = await selectPuzzles(db, { themes: ['fork', 'pin'], ratingBand: '1200', excludePuzzleIds: new Set(), limit: 10, rng: () => 0 });
      expect(got.map((p) => p.puzzleId).sort()).toEqual(['f', 'p']);
    });
  });

  it('excludes excludePuzzleIds', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await seed(db, [
        mk({ puzzleId: 'keep', ratingBand: '1200', themes: ['fork'], rand: 0.2 }),
        mk({ puzzleId: 'skip', ratingBand: '1200', themes: ['fork'], rand: 0.3 }),
      ]);
      const got = await selectPuzzles(db, { themes: ['fork'], ratingBand: '1200', excludePuzzleIds: new Set(['skip']), limit: 10, rng: () => 0 });
      expect(got.map((p) => p.puzzleId)).toEqual(['keep']);
    });
  });

  it('fans out to adjacent bands when the target band is short', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await seed(db, [
        mk({ puzzleId: 'inband', ratingBand: '1200', themes: ['fork'], rand: 0.2 }),
        mk({ puzzleId: 'neighbor', ratingBand: '1400', themes: ['fork'], rand: 0.4 }),
      ]);
      const got = await selectPuzzles(db, { themes: ['fork'], ratingBand: '1200', excludePuzzleIds: new Set(), limit: 5, rng: () => 0 });
      expect(got.map((p) => p.puzzleId).sort()).toEqual(['inband', 'neighbor']);
    });
  });

  it('wraps around with rand < pivot when the rand >= pivot slice is short', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await seed(db, [
        mk({ puzzleId: 'low', ratingBand: '1200', themes: ['fork'], rand: 0.1 }),
        mk({ puzzleId: 'high', ratingBand: '1200', themes: ['fork'], rand: 0.95 }),
      ]);
      // pivot 0.9 -> first slice yields only 'high'; wrap-around picks up 'low'.
      const got = await selectPuzzles(db, { themes: ['fork'], ratingBand: '1200', excludePuzzleIds: new Set(), limit: 5, rng: () => 0.9 });
      expect(got.map((p) => p.puzzleId).sort()).toEqual(['high', 'low']);
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator -- content/test/selectPuzzles`
Expected: FAIL — `Cannot find module '../selectPuzzles'`.

- [ ] **Step 3: Write minimal implementation**

Implement exactly per §9.6.4. Use `@chessiant/shared` `bandFanout` (REM-B1 — no local copy).

```ts
// functions/src/content/selectPuzzles.ts
import type { Firestore } from 'firebase-admin/firestore';
import { bandFanout, type Puzzle } from '@chessiant/shared';

const EXCLUDE_BUFFER = 10; // §9.6.4 over-fetch buffer (local const; not imported from the script package)

export interface SelectArgs {
  themes: string[];
  ratingBand: string;
  excludePuzzleIds: Set<string>;
  limit: number;
  rng?: () => number;
}

export async function selectPuzzles(db: Firestore, args: SelectArgs): Promise<Puzzle[]> {
  if (args.themes.length === 0) return []; // sentinel / no pool (§9.6.3 step 1)
  const rng = args.rng ?? Math.random;
  const out: Puzzle[] = [];
  const taken = new Set<string>();
  const coll = db.collection('puzzles');

  for (const band of bandFanout(args.ratingBand)) {
    if (out.length >= args.limit) break;
    const need = args.limit - out.length + args.excludePuzzleIds.size + EXCLUDE_BUFFER;
    const pivot = rng();

    const baseQ = coll
      .where('themes', 'array-contains-any', args.themes.slice(0, 30)) // <=30 values (Firestore cap)
      .where('ratingBand', '==', band);

    const rows: Puzzle[] = [];
    const first = await baseQ.where('rand', '>=', pivot).orderBy('rand').limit(need).get();
    for (const d of first.docs) rows.push(d.data() as Puzzle);
    if (rows.length < need) {
      const wrap = await baseQ.where('rand', '<', pivot).orderBy('rand').limit(need - rows.length).get();
      for (const d of wrap.docs) rows.push(d.data() as Puzzle);
    }

    for (const p of rows) {
      if (args.excludePuzzleIds.has(p.puzzleId) || taken.has(p.puzzleId)) continue;
      out.push(p);
      taken.add(p.puzzleId);
      if (out.length >= args.limit) break;
    }
  }

  return out.slice(0, args.limit);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator -- content/test/selectPuzzles`
Expected: PASS (all 5 cases). If a case errors with `FAILED_PRECONDITION`, that is a WS02 index change-request (REM-A2) — do not edit `firestore.indexes.json` here.

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/selectPuzzles.ts functions/src/content/test/selectPuzzles.emulator.test.ts
git commit -m "feat(content): add selectPuzzles band-fanout random query with exclusion"
```

---

## Task 12: `serveConceptPuzzles` — internal pure-read serve (consumed by WS10)

**Files:**
- Create: `functions/src/content/serveConceptPuzzles.ts`
- Test: `functions/src/content/test/serveConceptPuzzles.emulator.test.ts`

**Interfaces:**
- Consumes: `selectPuzzles` (Task 11); `toServeDTO` (Task 10); `Concept`, `PuzzleServeDTO` from `@chessiant/shared`; `conceptDoc` path helper; Firebase Admin `Firestore`; `@chessiant/testkit` harness.
- Produces: `async function serveConceptPuzzles(db: Firestore, args: { conceptId: string; ratingBand: string; excludePuzzleIds: string[]; limit: number; rng?: () => number }): Promise<PuzzleServeDTO[]>` — resolves `conceptId` → `concept.lichessThemes`, runs `selectPuzzles`, and maps to stripped DTOs. **It writes NOTHING (REM-D1):** no `seenPuzzles`. Returns `[]` for an unknown concept or a sentinel concept with empty `lichessThemes`. This is the **exact symbol/signature WS10's `learningStartSession`/`learningGradeMove` consume** (resolving the stress-test "WS10 imports serveConceptPuzzles … WS07 does not export it" deps blocker). WS10 imports the type from `@chessiant/shared` and the implementation from this plan's `./content` barrel (Task 18); it never reaches into `functions/src/content/**` source.

> **Why a distinct export from `contentGetPuzzles`:** the callable (`contentGetPuzzles`, Task 13) is the client-facing entry; `serveConceptPuzzles` is the in-process selection used by WS10 to avoid an HTTP hop when drafting a session. Both are **pure reads** (REM-D1). Keeping them separate gives WS10 a clean, side-effect-free selection function with no auth/rate-limit coupling.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/serveConceptPuzzles.emulator.test.ts
import { describe, it, expect } from 'vitest';
import { withEmulator, clearFirestore, TESTKIT_PUZZLES } from '@chessiant/testkit';
import type { Puzzle } from '@chessiant/shared';
import { serveConceptPuzzles } from '../serveConceptPuzzles';

const base = TESTKIT_PUZZLES[0];
const mk = (over: Pick<Puzzle, 'puzzleId' | 'ratingBand' | 'themes' | 'rand'>): Puzzle => ({
  ...base, rating: parseInt(over.ratingBand, 10) + 50, ...over,
});

async function seedFixture(db: import('firebase-admin/firestore').Firestore) {
  await clearFirestore(db);
  await db.doc('concepts/fork').set({
    id: 'fork', name: 'Fork', category: 'tactic', lichessThemes: ['fork'],
    prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1,
  });
  await db.doc('concepts/unclassified').set({
    id: 'unclassified', name: 'Unclassified', category: 'tactic', lichessThemes: [],
    prerequisiteIds: [], baseDifficulty: 0, active: false, schemaVersion: 1,
  });
  await Promise.all([
    db.doc('puzzles/a').set(mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.2 })),
    db.doc('puzzles/b').set(mk({ puzzleId: 'b', ratingBand: '1200', themes: ['fork'], rand: 0.4 })),
  ]);
}

describe('serveConceptPuzzles (§9.6.3/§9.6.6, pure read — REM-D1)', () => {
  it('returns stripped DTOs and writes NO seenPuzzles', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      const dtos = await serveConceptPuzzles(db, { conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 5, rng: () => 0 });
      expect(dtos.map((d) => d.puzzleId).sort()).toEqual(['a', 'b']);
      expect('movesUci' in dtos[0]).toBe(false);
      // REM-D1: NO seenPuzzles written by the serve path.
      const seen = await db.collection('users/u_x/seenPuzzles').get();
      expect(seen.empty).toBe(true);
    });
  });

  it('honors excludePuzzleIds', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      const dtos = await serveConceptPuzzles(db, { conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: ['a'], limit: 5, rng: () => 0 });
      expect(dtos.map((d) => d.puzzleId)).toEqual(['b']);
    });
  });

  it('returns [] for the sentinel (empty themes) and for an unknown concept', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      expect(await serveConceptPuzzles(db, { conceptId: 'unclassified', ratingBand: '1200', excludePuzzleIds: [], limit: 5, rng: () => 0 })).toEqual([]);
      expect(await serveConceptPuzzles(db, { conceptId: 'ghost', ratingBand: '1200', excludePuzzleIds: [], limit: 5, rng: () => 0 })).toEqual([]);
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator -- content/test/serveConceptPuzzles`
Expected: FAIL — `Cannot find module '../serveConceptPuzzles'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/serveConceptPuzzles.ts
import type { Firestore } from 'firebase-admin/firestore';
import type { Concept, PuzzleServeDTO } from '@chessiant/shared';
import { selectPuzzles } from './selectPuzzles';
import { toServeDTO } from './toServeDTO';

export interface ServeConceptArgs {
  conceptId: string;
  ratingBand: string;
  excludePuzzleIds: string[];
  limit: number;
  rng?: () => number;
}

// §9.6.3/§9.6.6 internal serve used by WS10 (REM-D1: pure read, NO seenPuzzles write).
// Unknown concept or sentinel (empty lichessThemes) -> [] (NOT an error; the caller decides).
export async function serveConceptPuzzles(db: Firestore, args: ServeConceptArgs): Promise<PuzzleServeDTO[]> {
  const snap = await db.doc(`concepts/${args.conceptId}`).get();
  if (!snap.exists) return [];
  const concept = snap.data() as Concept;
  if (concept.lichessThemes.length === 0) return [];

  const puzzles = await selectPuzzles(db, {
    themes: concept.lichessThemes,
    ratingBand: args.ratingBand,
    excludePuzzleIds: new Set(args.excludePuzzleIds),
    limit: args.limit,
    rng: args.rng,
  });
  return puzzles.map(toServeDTO);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator -- content/test/serveConceptPuzzles`
Expected: PASS (all 3 cases).

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/serveConceptPuzzles.ts functions/src/content/test/serveConceptPuzzles.emulator.test.ts
git commit -m "feat(content): add serveConceptPuzzles internal pure-read serve for WS10 (no seen write)"
```

---

## Task 13: `contentGetPuzzles` callable (pure-read serve)

**Files:**
- Create: `functions/src/content/contentGetPuzzles.ts`
- Test: `functions/src/content/test/contentGetPuzzles.emulator.test.ts`

**Interfaces:**
- Consumes: `defineCallable`, `validate`, `rateLimit` (WS03); `contentGetPuzzlesSchema` (Task 9); `serveConceptPuzzles` (Task 12); `ContentGetPuzzlesRequest`, `ContentGetPuzzlesResponse` from `@chessiant/shared`; Admin `getFirestore`; `@chessiant/testkit` harness.
- Produces: the deployable `contentGetPuzzles` callable (PRD §7.7.1). **Per REM-D1 this is a PURE READ — it writes NOTHING.** Behavior:
  1. (Inside `defineCallable`, WS03 supplies `uid` via `requireAuth` and enforces App Check.) `validate(contentGetPuzzlesSchema, req)`; `rateLimit(uid, 'content.puzzles')` (200/hr).
  2. Delegate to `serveConceptPuzzles(db, { conceptId, ratingBand, excludePuzzleIds, limit })` (which resolves the concept's `lichessThemes`, returns `[]` for unknown/sentinel concepts, and never writes `seenPuzzles`).
  3. Return `{ puzzles }`.

> **Resolved contradiction (§7.7.1 "pure read" vs §9.6.5 "writes SeenPuzzle"):** REM-D1 is authoritative — `contentGetPuzzles` does NOT write `seenPuzzles`. The serve-time `seenPuzzles` write moves to WS10's `learningStartSession`; `excludePuzzleIds` is caller-supplied. The earlier draft's SeenPuzzle-write step, `PuzzlesCtx.db`-coupled `firstSeenAt` merge, and `NOT_FOUND` throw are removed. (The function returns `[]` — not an error — for an unknown concept, matching `serveConceptPuzzles`; this keeps the read total and avoids leaking concept existence as an error channel.)

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/contentGetPuzzles.emulator.test.ts
import { describe, it, expect } from 'vitest';
import { withEmulator, clearFirestore, TESTKIT_PUZZLES } from '@chessiant/testkit';
import type { Puzzle } from '@chessiant/shared';
import { handleContentGetPuzzles } from '../contentGetPuzzles';

const base = TESTKIT_PUZZLES[0];
const mk = (over: Pick<Puzzle, 'puzzleId' | 'ratingBand' | 'themes' | 'rand'>): Puzzle => ({
  ...base, rating: parseInt(over.ratingBand, 10) + 50, ...over,
});
const UID = 'u_test';

async function seedFixture(db: import('firebase-admin/firestore').Firestore) {
  await clearFirestore(db);
  await db.doc('concepts/fork').set({
    id: 'fork', name: 'Fork', category: 'tactic', lichessThemes: ['fork'],
    prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1,
  });
  await db.doc('concepts/unclassified').set({
    id: 'unclassified', name: 'Unclassified', category: 'tactic', lichessThemes: [],
    prerequisiteIds: [], baseDifficulty: 0, active: false, schemaVersion: 1,
  });
}

describe('contentGetPuzzles handler (§7.7.1, pure read — REM-D1)', () => {
  it('returns stripped DTOs with no movesUci', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      await db.doc('puzzles/a').set(mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.2 }));
      const res = await handleContentGetPuzzles(
        { conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 5 },
        { uid: UID, requestId: 'req_1', db, rng: () => 0 },
      );
      expect(res.puzzles).toHaveLength(1);
      expect(res.puzzles[0]).toEqual({ puzzleId: 'a', fen: expect.any(String), sideToMove: 'w', ratingBand: '1200', themes: ['fork'] });
      expect('movesUci' in res.puzzles[0]).toBe(false);
    });
  });

  it('writes NO seenPuzzles (REM-D1 — WS10 owns seen-tracking)', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      await db.doc('puzzles/a').set(mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.2 }));
      await handleContentGetPuzzles(
        { conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 5 },
        { uid: UID, requestId: 'req_2', db, rng: () => 0 },
      );
      const seen = await db.collection(`users/${UID}/seenPuzzles`).get();
      expect(seen.empty).toBe(true);
    });
  });

  it('respects caller-supplied excludePuzzleIds', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      await Promise.all([
        db.doc('puzzles/a').set(mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.2 })),
        db.doc('puzzles/b').set(mk({ puzzleId: 'b', ratingBand: '1200', themes: ['fork'], rand: 0.4 })),
      ]);
      const res = await handleContentGetPuzzles(
        { conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: ['a'], limit: 5 },
        { uid: UID, requestId: 'req_3', db, rng: () => 0 },
      );
      expect(res.puzzles.map((p) => p.puzzleId)).toEqual(['b']);
    });
  });

  it('returns [] for the sentinel concept and for an unknown concept (no error)', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      const sentinel = await handleContentGetPuzzles(
        { conceptId: 'unclassified', ratingBand: '1200', excludePuzzleIds: [], limit: 5 },
        { uid: UID, requestId: 'req_4', db, rng: () => 0 },
      );
      expect(sentinel.puzzles).toEqual([]);
      const unknown = await handleContentGetPuzzles(
        { conceptId: 'ghost', ratingBand: '1200', excludePuzzleIds: [], limit: 5 },
        { uid: UID, requestId: 'req_5', db, rng: () => 0 },
      );
      expect(unknown.puzzles).toEqual([]);
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator -- content/test/contentGetPuzzles`
Expected: FAIL — `Cannot find module '../contentGetPuzzles'`.

- [ ] **Step 3: Write minimal implementation**

Split a pure `handleContentGetPuzzles(req, ctx)` (testable with injected `db`/`rng`) from the thin `defineCallable` wrapper that supplies the real `db` and calls WS03 helpers.

```ts
// functions/src/content/contentGetPuzzles.ts
import { getFirestore, type Firestore } from 'firebase-admin/firestore';
import type { ContentGetPuzzlesRequest, ContentGetPuzzlesResponse } from '@chessiant/shared';
import { defineCallable, validate, rateLimit } from '../lib'; // WS03 barrel (single canonical wrapper)
import { contentGetPuzzlesSchema } from './schemas';
import { serveConceptPuzzles } from './serveConceptPuzzles';

export interface PuzzlesCtx { uid: string; requestId: string; db: Firestore; rng?: () => number }

// Pure handler — injectable db/rng for emulator tests. PURE READ (REM-D1): writes nothing.
export async function handleContentGetPuzzles(
  req: ContentGetPuzzlesRequest,
  ctx: PuzzlesCtx,
): Promise<ContentGetPuzzlesResponse> {
  const puzzles = await serveConceptPuzzles(ctx.db, {
    conceptId: req.conceptId,
    ratingBand: req.ratingBand,
    excludePuzzleIds: req.excludePuzzleIds,
    limit: req.limit,
    rng: ctx.rng,
  });
  return { puzzles };
}

// Deployable callable (PRD §7.7.1). Region us-central1; rate-limit bucket content.puzzles (200/hr).
// App Check enforced by the WS03 wrapper per flags.appCheckEnforced (REM-E2). PURE READ — no writes.
export const contentGetPuzzles = defineCallable<ContentGetPuzzlesRequest, ContentGetPuzzlesResponse>(
  { name: 'contentGetPuzzles', region: 'us-central1', bucket: 'content.puzzles' },
  async (rawReq, { uid, requestId }) => {
    const req = validate(contentGetPuzzlesSchema, rawReq);
    await rateLimit(uid, 'content.puzzles');
    return handleContentGetPuzzles(req, { uid, requestId, db: getFirestore() });
  },
);
```

> WS03's `defineCallable` applies `requireAuth` (injecting `uid`) and App Check enforcement before the handler runs. If WS03's wrapper does not auto-`requireAuth`, call `const uid = requireAuth(rawCtx)` first — but do not reimplement auth here. The handler is a pure read: no `seenPuzzles`, no idempotency key, no transaction.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator -- content/test/contentGetPuzzles`
Expected: PASS (all 4 cases).

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/contentGetPuzzles.ts functions/src/content/test/contentGetPuzzles.emulator.test.ts
git commit -m "feat(content): add contentGetPuzzles callable (pure-read serve of stripped DTOs)"
```

---

## Task 14: `contentGetConcepts` callable (concept catalog)

**Files:**
- Create: `functions/src/content/contentGetConcepts.ts`
- Test: `functions/src/content/test/contentGetConcepts.emulator.test.ts`

**Interfaces:**
- Consumes: `defineCallable`, `validate`, `rateLimit` (WS03); `contentGetConceptsSchema` (Task 9); `Concept`, `ContentGetConceptsRequest`, `ContentGetConceptsResponse` from `@chessiant/shared`; Admin `getFirestore`; `@chessiant/testkit` harness.
- Produces: the deployable `contentGetConcepts` callable (PRD §7.7.2). Behavior:
  1. (WS03 wrapper supplies `uid` + App Check.) `validate(contentGetConceptsSchema, req)`; `rateLimit(uid, 'content.concepts')` (120/hr).
  2. If `conceptIds` provided, fetch exactly those docs (skip missing). Else read the whole `concepts` collection.
  3. Filter out `active === false` unless `includeInactive` is true (the `unclassified` sentinel is `active:false`).
  4. Return `{ concepts }`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/contentGetConcepts.emulator.test.ts
import { describe, it, expect } from 'vitest';
import { withEmulator, clearFirestore } from '@chessiant/testkit';
import { handleContentGetConcepts } from '../contentGetConcepts';

async function seedConceptDocs(db: import('firebase-admin/firestore').Firestore) {
  await clearFirestore(db);
  await db.doc('concepts/fork').set({ id: 'fork', name: 'Fork', category: 'tactic', lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 });
  await db.doc('concepts/pin').set({ id: 'pin', name: 'Pin', category: 'tactic', lichessThemes: ['pin'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 });
  await db.doc('concepts/unclassified').set({ id: 'unclassified', name: 'Unclassified', category: 'tactic', lichessThemes: [], prerequisiteIds: [], baseDifficulty: 0, active: false, schemaVersion: 1 });
}

describe('contentGetConcepts handler (§7.7.2)', () => {
  it('returns all active concepts by default (excludes the inactive sentinel)', async () => {
    await withEmulator(async (db) => {
      await seedConceptDocs(db);
      const res = await handleContentGetConcepts({}, { db });
      expect(res.concepts.map((c) => c.id).sort()).toEqual(['fork', 'pin']);
    });
  });
  it('includes inactive concepts when includeInactive is true', async () => {
    await withEmulator(async (db) => {
      await seedConceptDocs(db);
      const res = await handleContentGetConcepts({ includeInactive: true }, { db });
      expect(res.concepts.map((c) => c.id).sort()).toEqual(['fork', 'pin', 'unclassified']);
    });
  });
  it('returns only the requested ids when conceptIds is set (skips missing)', async () => {
    await withEmulator(async (db) => {
      await seedConceptDocs(db);
      const res = await handleContentGetConcepts({ conceptIds: ['fork', 'ghost'] }, { db });
      expect(res.concepts.map((c) => c.id)).toEqual(['fork']);
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator -- content/test/contentGetConcepts`
Expected: FAIL — `Cannot find module '../contentGetConcepts'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/contentGetConcepts.ts
import { getFirestore, type Firestore } from 'firebase-admin/firestore';
import type { Concept, ContentGetConceptsRequest, ContentGetConceptsResponse } from '@chessiant/shared';
import { defineCallable, validate, rateLimit } from '../lib'; // WS03 barrel
import { contentGetConceptsSchema } from './schemas';

export interface ConceptsCtx { db: Firestore }

export async function handleContentGetConcepts(
  req: ContentGetConceptsRequest,
  ctx: ConceptsCtx,
): Promise<ContentGetConceptsResponse> {
  let concepts: Concept[];
  if (req.conceptIds && req.conceptIds.length > 0) {
    const snaps = await Promise.all(req.conceptIds.map((id) => ctx.db.doc(`concepts/${id}`).get()));
    concepts = snaps.filter((s) => s.exists).map((s) => s.data() as Concept);
  } else {
    const snap = await ctx.db.collection('concepts').get();
    concepts = snap.docs.map((d) => d.data() as Concept);
  }
  if (!req.includeInactive) concepts = concepts.filter((c) => c.active);
  return { concepts };
}

export const contentGetConcepts = defineCallable<ContentGetConceptsRequest, ContentGetConceptsResponse>(
  { name: 'contentGetConcepts', region: 'us-central1', bucket: 'content.concepts' },
  async (rawReq, { uid }) => {
    const req = validate(contentGetConceptsSchema, rawReq);
    await rateLimit(uid, 'content.concepts');
    return handleContentGetConcepts(req, { db: getFirestore() });
  },
);
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator -- content/test/contentGetConcepts`
Expected: PASS (all 3 cases).

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/contentGetConcepts.ts functions/src/content/test/contentGetConcepts.emulator.test.ts
git commit -m "feat(content): add contentGetConcepts callable (catalog with active filter)"
```

---

## Task 15: `getWorkedExamples` — server-side lesson-example builder (consumed by WS09)

**Files:**
- Create: `functions/src/content/getWorkedExamples.ts`
- Test: `functions/src/content/test/getWorkedExamples.emulator.test.ts`

**Interfaces:**
- Consumes: `selectPuzzles` (Task 11); `Concept`, `WorkedExample`, `LessonLevel`, `Puzzle` from `@chessiant/shared`; Firebase Admin `Firestore`; `@chessiant/testkit` harness.
- Produces: `async function getWorkedExamples(db: Firestore, conceptId: string, level: LessonLevel, opts?: { count?: number; rng?: () => number }): Promise<WorkedExample[]>` — for a `(conceptId, level)`, resolves the concept's `lichessThemes`, picks the rating band for the lesson `level` (`beginner → '0800'`, `intermediate → '1400'`, `advanced → '2000'`), selects `count` (default 3) puzzles via `selectPuzzles`, and returns `WorkedExample[]` built from each puzzle's **post-setup `fen` + solution `movesUci`** (server-side ground truth) with a deterministic placeholder `caption` (the canonical field per REM-C9). Returns `[]` for an unknown/sentinel concept.

> **Resolves the stress-test "lesson worked-example provenance — no plan builds getWorkedExamples" coverage gap.** WS09's `tutorGenerateLesson`/`handleTutorStreamLesson` consume this builder (importing the **type** from `@chessiant/shared` and the **implementation** via this plan's `./content` barrel, REM-C2 pattern); WS09 drops its unbuilt "concept seed examples" fallback. The `WorkedExample.caption` field is canonical (REM-C9 — never `seedCaption`). The `level → band` mapping uses the **string** `LessonLevel` (REM-C7); the numeric scaffold axis is not used. WS09 may post-process/rewrite the placeholder `caption` via the LLM, but the engine-supplied `fen`/`movesUci` are the verified ground truth.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/getWorkedExamples.emulator.test.ts
import { describe, it, expect } from 'vitest';
import { withEmulator, clearFirestore, TESTKIT_PUZZLES } from '@chessiant/testkit';
import type { Puzzle } from '@chessiant/shared';
import { getWorkedExamples } from '../getWorkedExamples';

const base = TESTKIT_PUZZLES[0];
const mk = (over: Pick<Puzzle, 'puzzleId' | 'ratingBand' | 'themes' | 'rand'> & Partial<Pick<Puzzle, 'movesUci' | 'fen'>>): Puzzle => ({
  ...base, rating: parseInt(over.ratingBand, 10) + 50, ...over,
});

async function seedFixture(db: import('firebase-admin/firestore').Firestore) {
  await clearFirestore(db);
  await db.doc('concepts/fork').set({
    id: 'fork', name: 'Fork', category: 'tactic', lichessThemes: ['fork'],
    prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1,
  });
  await db.doc('concepts/unclassified').set({
    id: 'unclassified', name: 'Unclassified', category: 'tactic', lichessThemes: [],
    prerequisiteIds: [], baseDifficulty: 0, active: false, schemaVersion: 1,
  });
}

describe('getWorkedExamples (§11.5.1, REM-C9 caption)', () => {
  it('returns WorkedExample[] from puzzle fen + solution movesUci at the level band', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      // beginner -> band 0800
      await db.doc('puzzles/w1').set(mk({ puzzleId: 'w1', ratingBand: '0800', themes: ['fork'], rand: 0.1, fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 1', movesUci: ['c4f7', 'e8f7'] }));
      const ex = await getWorkedExamples(db, 'fork', 'beginner', { count: 3, rng: () => 0 });
      expect(ex).toHaveLength(1);
      expect(ex[0].fen).toContain('r1bqkbnr');
      expect(ex[0].movesUci).toEqual(['c4f7', 'e8f7']);
      expect(typeof ex[0].caption).toBe('string');
      expect(ex[0].caption.length).toBeGreaterThan(0);
      // REM-C9: the field is `caption`, never `seedCaption`.
      expect('seedCaption' in (ex[0] as Record<string, unknown>)).toBe(false);
    });
  });

  it('returns [] for the sentinel and for an unknown concept', async () => {
    await withEmulator(async (db) => {
      await seedFixture(db);
      expect(await getWorkedExamples(db, 'unclassified', 'beginner', { rng: () => 0 })).toEqual([]);
      expect(await getWorkedExamples(db, 'ghost', 'beginner', { rng: () => 0 })).toEqual([]);
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator -- content/test/getWorkedExamples`
Expected: FAIL — `Cannot find module '../getWorkedExamples'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/getWorkedExamples.ts
import type { Firestore } from 'firebase-admin/firestore';
import type { Concept, WorkedExample, LessonLevel } from '@chessiant/shared';
import { selectPuzzles } from './selectPuzzles';

// Lesson level -> representative rating band for example difficulty (string LessonLevel, REM-C7).
const LEVEL_BAND: Record<LessonLevel, string> = {
  beginner: '0800',
  intermediate: '1400',
  advanced: '2000',
};

export interface WorkedExamplesOpts { count?: number; rng?: () => number }

// §11.5.1 server-side lesson-example builder consumed by WS09 (REM-C2 pattern, REM-C9 `caption`).
// Engine-verified ground truth: each example carries the post-setup fen + solution movesUci.
export async function getWorkedExamples(
  db: Firestore,
  conceptId: string,
  level: LessonLevel,
  opts: WorkedExamplesOpts = {},
): Promise<WorkedExample[]> {
  const snap = await db.doc(`concepts/${conceptId}`).get();
  if (!snap.exists) return [];
  const concept = snap.data() as Concept;
  if (concept.lichessThemes.length === 0) return [];

  const count = opts.count ?? 3;
  const puzzles = await selectPuzzles(db, {
    themes: concept.lichessThemes,
    ratingBand: LEVEL_BAND[level],
    excludePuzzleIds: new Set(),
    limit: count,
    rng: opts.rng,
  });

  return puzzles.map((p) => ({
    fen: p.fen,
    movesUci: p.movesUci, // solution line (server-side ground truth)
    caption: `${concept.name}: find the best line for ${p.sideToMove === 'w' ? 'White' : 'Black'}.`,
  }));
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator -- content/test/getWorkedExamples`
Expected: PASS (both cases).

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/getWorkedExamples.ts functions/src/content/test/getWorkedExamples.emulator.test.ts
git commit -m "feat(content): add getWorkedExamples lesson-example builder for WS09 lessons"
```

---

## Task 16: `contentIndexHealthCheck` — daily scheduled drift check

**Files:**
- Create: `functions/src/content/contentIndexHealthCheck.ts`
- Test: `functions/src/content/test/contentIndexHealthCheck.emulator.test.ts`

**Interfaces:**
- Consumes: `getLogger` (WS03 `functions/src/lib/logging.ts`, REM-E4); `DatasetManifest` (Task 1 type, re-declared minimally inline OR imported from `@chessiant/shared` if WS01 publishes it); `firebase-functions/v2/scheduler.onSchedule`; Admin `getFirestore`; `@chessiant/testkit` harness.
- Produces:
  - `async function checkIndexHealth(db: Firestore, log: MetricsLogger): Promise<{ ok: boolean; drift: { band: string; manifest: number; live: number }[] }>` — reads `datasetMeta/current` (the manifest's `perBandCount`), counts live `puzzles` per band via aggregation queries, and reports any band whose live count diverges from the manifest by more than a tolerance (10%). Emits a `content.index.drift` `warn` via the logger for each drifting band; returns `{ ok, drift }`. Pure/injectable for the emulator test.
  - `export const contentIndexHealthCheck` — the deployable scheduled function (`onSchedule('0 4 * * *', …)`, `us-central1`, daily 04:00 UTC per PRD §7.11.2 / §7.14 #23) that wires the real `db` + logger into `checkIndexHealth`.

> **Resolves the stress-test "contentIndexHealthCheck built by no plan" coverage finding** — assigned to WS07 (owns content/puzzles). It writes no new collection; it reports drift through WS03's metrics/logging interface (REM-E4), and WS14 owns any dashboard/alert wiring on that signal. It does NOT edit `firestore.indexes.json`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/contentIndexHealthCheck.emulator.test.ts
import { describe, it, expect, vi } from 'vitest';
import { withEmulator, clearFirestore, TESTKIT_PUZZLES } from '@chessiant/testkit';
import type { Puzzle } from '@chessiant/shared';
import { checkIndexHealth } from '../contentIndexHealthCheck';

const base = TESTKIT_PUZZLES[0];
const mk = (over: Pick<Puzzle, 'puzzleId' | 'ratingBand' | 'themes' | 'rand'>): Puzzle => ({
  ...base, rating: parseInt(over.ratingBand, 10) + 50, ...over,
});
const fakeLog = () => ({ warn: vi.fn(), info: vi.fn() });

describe('checkIndexHealth (§7.11.2 / §7.14 #23)', () => {
  it('reports ok when live per-band counts match the manifest', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await Promise.all([
        db.doc('puzzles/a').set(mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.2 })),
        db.doc('puzzles/b').set(mk({ puzzleId: 'b', ratingBand: '1200', themes: ['fork'], rand: 0.4 })),
      ]);
      await db.doc('datasetMeta/current').set({ perBandCount: { '1200': 2 }, puzzleCount: 2, schemaVersion: 3 });
      const log = fakeLog();
      const res = await checkIndexHealth(db, log);
      expect(res.ok).toBe(true);
      expect(res.drift).toEqual([]);
      expect(log.warn).not.toHaveBeenCalled();
    });
  });

  it('reports drift and warns when live counts diverge from the manifest', async () => {
    await withEmulator(async (db) => {
      await clearFirestore(db);
      await db.doc('puzzles/a').set(mk({ puzzleId: 'a', ratingBand: '1200', themes: ['fork'], rand: 0.2 }));
      // Manifest claims 10 in band 1200 but only 1 is live -> drift.
      await db.doc('datasetMeta/current').set({ perBandCount: { '1200': 10 }, puzzleCount: 10, schemaVersion: 3 });
      const log = fakeLog();
      const res = await checkIndexHealth(db, log);
      expect(res.ok).toBe(false);
      expect(res.drift).toEqual([{ band: '1200', manifest: 10, live: 1 }]);
      expect(log.warn).toHaveBeenCalledWith('content.index.drift', expect.objectContaining({ band: '1200', manifest: 10, live: 1 }));
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test:emulator -- content/test/contentIndexHealthCheck`
Expected: FAIL — `Cannot find module '../contentIndexHealthCheck'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/contentIndexHealthCheck.ts
import { onSchedule } from 'firebase-functions/v2/scheduler';
import { getFirestore, type Firestore } from 'firebase-admin/firestore';
import { getLogger, type MetricsLogger } from '../lib'; // WS03 logging/metrics interface (REM-E4)

const DRIFT_TOLERANCE = 0.1; // 10%

interface ManifestBandCounts { perBandCount?: Record<string, number> }

export interface IndexHealthResult { ok: boolean; drift: { band: string; manifest: number; live: number }[] }

// §7.11.2 / §7.14 #23: compare live per-band puzzle counts to the manifest; warn on drift.
export async function checkIndexHealth(db: Firestore, log: MetricsLogger): Promise<IndexHealthResult> {
  const manifestSnap = await db.doc('datasetMeta/current').get();
  const manifest = (manifestSnap.data() as ManifestBandCounts | undefined) ?? {};
  const perBand = manifest.perBandCount ?? {};

  const drift: { band: string; manifest: number; live: number }[] = [];
  for (const [band, expected] of Object.entries(perBand)) {
    const agg = await db.collection('puzzles').where('ratingBand', '==', band).count().get();
    const live = agg.data().count;
    const delta = Math.abs(live - expected);
    if (expected === 0 ? live > 0 : delta / expected > DRIFT_TOLERANCE) {
      drift.push({ band, manifest: expected, live });
      log.warn('content.index.drift', { band, manifest: expected, live });
    }
  }
  return { ok: drift.length === 0, drift };
}

// Deployable scheduled function (daily 04:00 UTC, us-central1). PRD §7.11.2 / §7.14 #23.
export const contentIndexHealthCheck = onSchedule(
  { schedule: '0 4 * * *', timeZone: 'Etc/UTC', region: 'us-central1' },
  async () => {
    const db = getFirestore();
    const log = getLogger('contentIndexHealthCheck');
    const res = await checkIndexHealth(db, log);
    log.info('content.index.health', { ok: res.ok, driftCount: res.drift.length });
  },
);
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test:emulator -- content/test/contentIndexHealthCheck`
Expected: PASS (both cases). If the emulator does not support `count()` aggregation, fall back to a `.select()` doc-count read for the test path and note it; the production query uses `count()`.

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/contentIndexHealthCheck.ts functions/src/content/test/contentIndexHealthCheck.emulator.test.ts
git commit -m "feat(content): add contentIndexHealthCheck daily per-band drift scheduled function"
```

---

## Task 17: Content barrel export (REM-A1)

**Files:**
- Create: `functions/src/content/index.ts`
- Test: `functions/src/content/test/index.test.ts`

**Interfaces:**
- Consumes: `contentGetPuzzles` (Task 13), `contentGetConcepts` (Task 14), `contentIndexHealthCheck` (Task 16), `serveConceptPuzzles` (Task 12), `getWorkedExamples` (Task 15), `toServeDTO` (Task 10), `selectPuzzles` (Task 11), `handleContentGetPuzzles`/`handleContentGetConcepts`.
- Produces: `functions/src/content/index.ts` — the per-domain **barrel** that this plan **owns and is the only writer of** (REM-A1). It re-exports:
  - the three deployable handles (`contentGetPuzzles`, `contentGetConcepts`, `contentIndexHealthCheck`) — WS03's frozen aggregator `functions/src/index.ts` re-exports this barrel via `export * from './content'`. **This plan does NOT edit `functions/src/index.ts`** (WS03 owns it; the aggregator's `./content` line is fixed in REM-A1's frozen barrel-path list).
  - the internal cross-domain exports `serveConceptPuzzles` (consumed by WS10) and `getWorkedExamples` (consumed by WS09) — these are the REM-C2 dependency-injection seams; WS09/WS10 import them from `@chessiant/content` (this barrel), not from internal files.
  - `toServeDTO`/`selectPuzzles`/`handleContentGetPuzzles`/`handleContentGetConcepts` for testing/composition.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/content/test/index.test.ts
import { describe, it, expect } from 'vitest';
import * as content from '../index';

describe('content barrel (REM-A1)', () => {
  it('exports the three deployable content functions with canonical DEC-Q names', () => {
    expect(content.contentGetPuzzles).toBeDefined();
    expect(content.contentGetConcepts).toBeDefined();
    expect(content.contentIndexHealthCheck).toBeDefined();
  });
  it('exports the cross-domain seams consumed by WS09 (getWorkedExamples) and WS10 (serveConceptPuzzles)', () => {
    expect(typeof content.serveConceptPuzzles).toBe('function');
    expect(typeof content.getWorkedExamples).toBe('function');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions test -- content/test/index`
Expected: FAIL — `Cannot find module '../index'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/content/index.ts
// Per-domain barrel (REM-A1). WS07 is the ONLY writer of this file.
// WS03's frozen aggregator functions/src/index.ts re-exports it via `export * from './content'`.
export { contentGetPuzzles, handleContentGetPuzzles } from './contentGetPuzzles';
export { contentGetConcepts, handleContentGetConcepts } from './contentGetConcepts';
export { contentIndexHealthCheck, checkIndexHealth } from './contentIndexHealthCheck';
// Cross-domain seams (REM-C2): consumed by WS10 (serveConceptPuzzles) and WS09 (getWorkedExamples).
export { serveConceptPuzzles } from './serveConceptPuzzles';
export { getWorkedExamples } from './getWorkedExamples';
// Building blocks (testing/composition).
export { toServeDTO } from './toServeDTO';
export { selectPuzzles } from './selectPuzzles';
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions test -- content/test/index`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/content/index.ts functions/src/content/test/index.test.ts
git commit -m "feat(content): add content barrel re-exporting callables + cross-domain seams (REM-A1)"
```

---

## Task 18: Full typecheck, lint & test gate for this plan

**Files:**
- Modify: none (verification only). May Modify `scripts/ingest-puzzles/**` / `functions/src/content/**` ONLY to fix typecheck/lint errors surfaced here.

**Interfaces:**
- Consumes: every prior task. Produces: a green plan-local gate, the precondition for wave integration.

- [ ] **Step 1: Run the script package typecheck + tests**

Run: `pnpm --filter @chessiant/ingest-puzzles typecheck && pnpm --filter @chessiant/ingest-puzzles test:emulator`
Expected: typecheck clean; all ingest unit + emulator tests PASS (using the `@chessiant/testkit` harness; never the live dump).

- [ ] **Step 2: Run the functions content tests + typecheck**

Run: `pnpm --filter functions typecheck && pnpm --filter functions test:emulator -- content`
Expected: typecheck clean; all content unit + emulator tests PASS (`schemas`, `toServeDTO`, `selectPuzzles`, `serveConceptPuzzles`, `contentGetPuzzles`, `contentGetConcepts`, `getWorkedExamples`, `contentIndexHealthCheck`, `index`).

- [ ] **Step 3: Lint both ownership trees**

Run: `pnpm --filter @chessiant/ingest-puzzles lint && pnpm --filter functions lint`
Expected: no lint errors in `scripts/ingest-puzzles/**` or `functions/src/content/**`.

- [ ] **Step 4: Confirm no out-of-ownership edits**

Run: `git diff --name-only main...HEAD`
Expected: every path begins with `scripts/ingest-puzzles/` or `functions/src/content/`. If any other path appears (e.g. `functions/src/index.ts`, `firestore.indexes.json`, `firestore.rules`, `packages/shared/**`, `packages/testkit/**`), revert it and route the need through the owning plan (WS01/WS02/WS03) as a change-request instead (REM-A1/A2/B1/B2).

- [ ] **Step 5: Commit (only if fixes were needed)**

```bash
git add -A scripts/ingest-puzzles functions/src/content
git commit -m "chore(ws07): green typecheck/lint/test gate for puzzle pipeline & content API"
```

---

## Self-Review Notes (coverage map)

- **§9.2.2 selection filter** → Task 4. **§9.2.3/§9.4 transform** → Task 5 (uses shared `bandOf`, REM-B1). **§9.2.7/DEC-V assertion** → Task 6, run against the **committed `LICHESS_THEME_VOCAB` snapshot** (REM-F2), never the live dump. **§9.2.5 orchestrator + manifest-last + BulkWriter** → Task 8 (emulator via `@chessiant/testkit`, REM-B2). **§9.2.6 IngestionReport / §9.7.1 DatasetManifest** → Task 1 types + Task 8 production. **§9.5 bands** → consumed from `@chessiant/shared` (Task 2 contract guard; REM-B1). **§9.6.1 PuzzleServeDTO / §9.6.6 strip** → Task 10. **§9.6.2 composite index** → owned by WS02 verbatim from §4.15 (REM-A2; consumed/noted in Task 11). **§9.6.3/§9.6.4 selection + fanout + wrap-around** → Task 11. **§9.6.3 concept→themes serve** → Task 12 (`serveConceptPuzzles`). **§7.7.1 contentGetPuzzles** → Tasks 9/13, now a **pure read** (REM-D1 — no SeenPuzzle write; resolves the §7.7.1-vs-§9.6.5 contradiction). **§7.7.2 contentGetConcepts** → Tasks 9/14. **§11.5.1 lesson worked-examples** → Task 15 (`getWorkedExamples`, REM-C9 `caption`; resolves the unowned lesson-example builder). **§7.11.2 / §7.14 #23 contentIndexHealthCheck** → Task 16 (resolves the unbuilt scheduled health check). **DEC-Q names + barrel (REM-A1)** → Task 17. **§9.6.7 grading + §9.6.5 SeenPuzzle write** → explicitly out of scope (owned by WS10 `learningStartSession`/`learningGradeMove`, REM-D1); this plan guarantees `Puzzle.movesUci` exists as the post-setup solution line (Task 5) and is never served (Tasks 10/12/13).
- **Remediations applied:** REM-A1 (own/export `./content` barrel; never edit `functions/src/index.ts`) → Task 17 + ownership. REM-A2 (WS02 owns `firestore.indexes.json`/`firestore.rules` verbatim from §4.13/§4.15; this plan consumes, never edits) → Tasks 11/16. REM-B1 (`@chessiant/shared` is the single home for `bandOf`/`bandFanout` + types) → Tasks 2/5/11. REM-B2 (`@chessiant/testkit` harness + ~120-puzzle fixture + concepts seed; no invented fakes/harness/fixtures) → all emulator tests; removed the local `bands.ts`, `makePuzzle`/`seedPuzzles`, and bespoke emulator bootstrap. REM-C1 (ErrorEnvelope/ErrorCode = §7.2; `RESOURCE_EXHAUSTED` not `RATE_LIMITED`) → Global Constraints (all throws via WS03 `appError`). REM-C2 (cross-domain consumption by type-from-shared + DI/barrel, never reaching into another plan's source) → Tasks 12/15/17 (WS09/WS10 seams). REM-C7 (`LessonLevel` string enum) → Task 15. REM-C8 (`SessionItem.puzzle?: PuzzleServeDTO` embed) → WS10 owns the embed; this plan supplies the DTO via `serveConceptPuzzles`/`toServeDTO`. REM-C9 (`WorkedExample.caption`) → Task 15. REM-D1 (`contentGetPuzzles` pure read; no `seenPuzzles` write; `excludePuzzleIds` caller-supplied; WS10 owns seen writes) → Tasks 12/13. REM-E2 (App Check enforced in WS03 wrapper, default off in dev/test) → Global Constraints + Tasks 13/14. REM-E4 (metrics/logging interface owned by WS03) → Task 16. REM-F2 (full ingest out-of-band only; tests/CI use the testkit fixture + theme-vocab snapshot, never the live dump) → Tasks 6/7/8/main.ts + Global Constraints. REM-F3 (hermetic e2e) → tests consume the emulator harness + fixtures only. REM-F4 (large-plan phasing) → N/A (WS07 is single-agent-sized; 18 bite-sized tasks). REM-G1 (i18n deferred) → N/A here (no user-facing copy except the `getWorkedExamples` placeholder caption, authored in English). REM-G5 (conventions) → ownership trees only.
- **Stress/critic findings fixed:** "WS10 imports `serveConceptPuzzles` … WS07 does not export it" → Task 12 publishes the exact name/signature with NO seen-write. "contentGetPuzzles read-vs-write contradiction" → REM-D1 pure read (Task 13). "lesson worked-example builder unowned" → Task 15. "contentIndexHealthCheck built by no plan" → Task 16. "puzzle ingest in CI / no tiny fixture" → REM-F2/B2 (testkit fixture; out-of-band ingest). "verify:themes needs the dump" → Task 6 against committed `LICHESS_THEME_VOCAB`. "ErrorCode RATE_LIMITED vs RESOURCE_EXHAUSTED" → REM-C1. "duplicate band helpers / divergent fixtures / divergent emulator harness" → REM-B1/B2 (single shared/testkit sources; local copies removed). "SEED_CONCEPTS export name" → this plan consumes the testkit `concepts` seed and seeds inline literals in tests, avoiding the `CONCEPT_SEED` vs `SEED_CONCEPTS` name fork.
- **Cross-plan seams (none of these files edited here):** `@chessiant/shared` types + `bandOf`/`bandFanout` + `LICHESS_THEME_VOCAB` + DTOs (WS01); `@chessiant/testkit` harness + puzzle fixture + concepts seed (WS01); WS03 callable wrapper + `validate`/`rateLimit`/`appError` + App Check + `getLogger` metrics interface + frozen `functions/src/index.ts` aggregator; WS02 `firestore.indexes.json` composite index + `firestore.rules` denying client `puzzles`/`datasetMeta` access + concepts emulator seed. Consumers of this plan's exports: WS10 (`serveConceptPuzzles`), WS09 (`getWorkedExamples`) — both via `@chessiant/content` barrel + type-from-shared (REM-C2).
