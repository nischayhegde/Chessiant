# WS08 — Play & Analysis Backend Implementation Plan

**For agentic workers:** Execute this plan with `superpowers:subagent-driven-development` — one fresh subagent per Task, a review checkpoint between Tasks. Every Task is strict TDD: write the failing test, run it and SEE it fail, write the minimal implementation, run it and SEE it pass, then commit with a Conventional Commit. Never write implementation before its test. Never edit a file outside this plan's ownership row (see Global Constraints) — if you need a shared symbol that does not exist, STOP and have it added to `@chessiant/shared` in WS01 (REM-B1), or to `@chessiant/testkit` in WS01 (REM-B2); never inline it here and never edit another plan's source (REM-A1/REM-C2).

**Internal phasing (REM-F4 — splittable across two agents):** This plan is one plan but is explicitly phased and splittable along this boundary:
- **Phase 8a — Play / persist / lifecycle:** Tasks 1–2 (`functions/src/play/**`: `rederive`, `playPersistGame`).
- **Phase 8b — Analysis pipeline + profiling + rating:** Tasks 3–17 (`functions/src/analysis/**`: pure math, Stage A–D, pipeline, trigger, callables, scheduled sweep, calibration seeding, barrels). Phase 8b depends on Phase 8a only through the persisted `Game` doc (a Firestore contract, not a code import) and so can begin in parallel against the testkit `SAMPLE_GAME` fixture. The hand-off interface between phases is the `Game` document shape at `users/{uid}/games/{gameId}` and nothing else.

**Depends on:**
- **WS01** — `@chessiant/shared` (canonical types/DTOs, `paths.ts` helpers, enums, `ErrorEnvelope`/`ErrorCode` per §7.2 = REM-C1, the `LabelMistakeFn` function-type + `TutorLabelMistakeRequest`/`TutorLabelMistakeResponse` per REM-C2) **and** `@chessiant/testkit` (REM-B2: the Firebase emulator harness, `FakeMoveProvider` re-exported from `@chessiant/engine`, and the canonical fixtures `SAMPLE_FENS`/`SAMPLE_GAME`/`SAMPLE_GAME_ANALYSIS`/`SAMPLE_PLAYER_PROFILE`/`SEED_CONCEPTS`).
- **WS02** — Firestore data layer authored verbatim from PRD §4.13/§4.15 (`firestore.rules`, `firestore.indexes.json`, the concept emulator seed). The collection-group composite index `analysisJobs (status ASC, attempts ASC)` that Task 16 needs is **a WS02 change-request** (REM-A2) flagged at the wave boundary — WS08 never edits `firestore.indexes.json`.
- **WS03** — `functions/src/lib/**` (the canonical callable wrapper, `requireAuth`/`assertOwner`/`validate`/`rateLimit`/`idempotent`/`withRequestId`, App Check enforcement default-OFF in dev/emulator/test per REM-E2, `ErrorEnvelope` mapping, the `firebaseAdmin` app + `db`/`FieldValue`/`Timestamp` handles). WS03 also owns the **frozen aggregator** `functions/src/index.ts` and the Wave-1 stub barrels (REM-A1) — WS08 fills its own barrels only.
- **WS04** — `@chessiant/engine` (`MoveProvider`/`createEngine`). WS08 imports the **Node-safe entry `@chessiant/engine/node`** (REM-D2: chess-api.com REST adapter only, no DOM/WASM/worker). The browser/WASM path is WS11's concern, not WS08's.
- **WS09** — ships a **typed stub** of `tutorLabelMistake` at Wave-2 start (returns `{ conceptId: 'unclassified', confidence: 0, rationale: '' }`) so WS08 is unblocked (REM-C2 / Wave-2 intra-wave rule, REM-H). WS08 consumes the labeler **only** as the `LabelMistakeFn` type from `@chessiant/shared`, injected by dependency injection — never by importing `functions/src/tutor/**`.

This plan is **Wave 2** (REM-H): it builds against the WS02 data layer + WS03 infra, consumes the WS04 Node engine seam and the WS09 `tutorLabelMistake` seam (both injected as dependencies so they can be faked in tests with `@chessiant/testkit` fakes).

---

## Goal

Implement the server-side **Play** persistence path and the complete **Analysis & Profiling** pipeline for Chessiant:

1. `playPersistGame` — the only Play Cloud Function: re-derive ground truth from a client move list, re-validate every move's legality, write the finished `Game` doc, and thereby fire the analysis trigger (DEC-F / DEC-K).
2. `analysisOnGameFinalized` — the single Firestore trigger (DEC-E) that runs the four-stage pipeline **Analyze → Label → Profile(concepts) → Estimate-rating** and writes `GameAnalysis` + atomically updates `PlayerProfile` (rating + per-concept weakness).
3. `analysisRerun` / `analysisGet` — manual re-run and read of a battle debrief.
4. `analysisRetrySweep` — scheduled re-enqueue of failed jobs **and** recovery of jobs stuck in any non-terminal state past a threshold (DEC-E / §13.3.5 dead-letter monitor, reconciled below).
5. The pure, fully-unit-tested analysis algorithm modules (win%, classification bands DEC-H, mate handling DEC-I, mistake selection, EWMA weakness DEC-O/§10.5, Glicko rating DEC-J/§10.6) consumed by the trigger AND by the drill-profiling helper that WS10 invokes (`applyProfileUpdateBatch`, `drillDelta`).
6. The **calibration seeding math** (`seedFromSelfReport`/`seedFromPuzzles`, DEC-J/§10.6.3) and a `recomputeCalibration` helper, exported from the analysis barrel and **invoked by WS06's `profileUpdateSettings`** (REM-E1 — WS08 is the rating owner; WS06 owns the `profile*` callables).

This pipeline is "Nova's battle debrief" in the cartoon-alien skin; the skin is presentational only and never changes a field, path, enum, or algorithm.

## Architecture

- **Transport:** `playPersistGame`, `analysisRerun`, `analysisGet` are HTTPS Callables (`onCall`, 2nd gen) wrapped by the WS03 callable wrapper (auth + App Check + Zod validation + error envelope + rate limit + idempotency). `analysisOnGameFinalized` is a Firestore `onDocumentWritten` trigger on `users/{uid}/games/{gameId}`. `analysisRetrySweep` is a Pub/Sub scheduled function.
- **Engine seam (WS04, REM-D2):** the pipeline depends on a `MoveProvider` produced by `createEngine(cfg)` from the **Node-safe entry `@chessiant/engine/node`** (chess-api.com REST adapter only). It is **injected** into the pipeline via a deps parameter so tests pass the deterministic `@chessiant/testkit` `FakeMoveProvider`. Server analysis uses `analyze(fen, {depth:16, multiPv:1})` and reads only the canonical fields (`bestUci`, `evalCp?`, `mate?`, `pv`), tolerating DEC-U extras. **There is NO WASM fallback on the server path** (REM-D2 + the §8.7/§10.7 stress fix (a)): if the only Node adapter (chess-api) is unavailable, the job marks the remaining plies `'unclassified'` per §8.8 and the stage degrades gracefully rather than spawning a browser `Worker`.
- **Labeler seam (WS09, REM-C2):** Stage B calls the injected `LabelMistakeFn` (canonical `(req: TutorLabelMistakeRequest) => Promise<TutorLabelMistakeResponse>` from `@chessiant/shared`), once per selected mistake. It is **injected** so tests pass the deterministic `@chessiant/testkit` fake; production wiring (in `analysisOnGameFinalized.ts` only) imports the real `tutorLabelMistake` **through WS09's barrel `functions/src/tutor`** — never by reaching into `functions/src/tutor/**` source. A labeler failure (or below-threshold confidence) degrades gracefully to `conceptId:'unclassified'`. WS08 maps the canonical response field `rationale` → `Mistake.explanation`.
- **Persistence:** all Firestore access uses the Firebase Admin SDK `db` handle exported by WS03 and the `@chessiant/shared` path helpers (`gameDoc`, `gameAnalysisDoc`, `analysisJobDoc`, `profileDoc`, `conceptDoc`). Functions bypass Security Rules, so all integrity checks live in code (WS03 invariant). Stage C+D commit in one Firestore **transaction**.
- **Purity boundary:** every algorithm (win%, classification, selection, EWMA, Glicko, calibration seeding) is a **pure function** in its own module with zero Firestore/engine/LLM imports, exhaustively unit-tested without the emulator. The trigger orchestrates them and is integration-tested against the emulator with the engine + labeler faked via `@chessiant/testkit`.
- **conceptStrengths is single-owned by WS08 (deps fix):** the EWMA math (`applyDeltaToStrength`) and the atomic profile transaction (`applyProfileUpdateBatch`) live here and are the ONLY writers of `PlayerProfile.conceptStrengths`/`rating`. WS10's `learningGradeMove` folds its drill signal in by calling **WS08's** `applyProfileUpdateBatch({uid, deltas:[drillDelta(...)]})` inside its own transaction — WS10 does NOT re-implement an EWMA. WS08 exports `applyProfileUpdateBatch`, `drillDelta`, and the `ConceptStrengthDelta`/`ProfileUpdateBatch`/`RatingObservation` types through its barrel for WS10.

## Tech Stack

Node 20 LTS; TypeScript 5 (strict); Firebase Cloud Functions 2nd gen (`firebase-functions` v6 / `firebase-admin` v12); `chess.js` v1 (BSD-2) for move replay/legality/SAN↔UCI; Vitest + Firebase Emulator Suite (Auth + Firestore + Functions) for integration; Vitest (pure) for algorithm units. No live engine/LLM in any unit or integration test — both are faked via `@chessiant/testkit` (REM-B2/REM-F2/REM-F3). `@chessiant/shared`, `@chessiant/engine` (node entry), and `@chessiant/testkit` are workspace deps.

## Global Constraints

**Stack pins:** Node 20; pnpm; TypeScript 5 strict; Firebase Functions 2nd gen (`firebase-admin`/`firebase-functions`); `chess.js` v1 (BSD-2); Anthropic SDK server-side only (consumed via the WS09 `tutorLabelMistake` seam, never imported here); Vitest + Firebase Emulator Suite for tests. LLM upper tier `claude-opus-4-8`, cheap tier `claude-haiku-4-5` (this plan touches the LLM only through the injected `LabelMistakeFn` seam — `tutorLabelMistake` is CHEAP tier per WS09). LLM key server-side only. Engine runs via `@chessiant/engine/node` (chess-api REST adapter; no WASM in Functions, REM-D2).

**Conventions:**
- One agent executes this plan via `superpowers:subagent-driven-development`. Branch: `feat/ws08-play-analysis`; integrate to `main` after Wave 2.
- TDD per task: failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits).
- Backend tests run against the Firebase Emulator Suite (Functions + Firestore); the engine and labeler are ALWAYS injected fakes from `@chessiant/testkit` — never call live chess-api.com or Anthropic in any test (REM-F2/REM-F3). Pure algorithm modules are tested with plain Vitest (no emulator). Tests/CI use the committed `@chessiant/testkit` fixtures, NOT any live dump (REM-F2). Operator bootstrap (Firebase projects, secrets, App Check key) is REM-F1 — NOT this plan's task.
- An agent NEVER edits files outside this plan's ownership row. A missing shared symbol is added to `@chessiant/shared` in WS01 (REM-B1); a missing test fake/harness/fixture is added to `@chessiant/testkit` in WS01 (REM-B2). Never invent your own fakes/fixtures/harness; never import another plan's source (REM-C2).
- Every callable uses the WS03 wrapper (auth + App Check + error envelope + rate limit + idempotency). Endpoint names are EXACTLY DEC-Q (`playPersistGame`, `analysisRerun`, `analysisGet`, `analysisOnGameFinalized`, `analysisRetrySweep`). Firestore writes obey the Appendix-A owner-rooted layout (Functions-only here).
- **`ErrorEnvelope`/`ErrorCode` are PRD §7.2 verbatim (REM-C1):** `ErrorCode = 'UNAUTHENTICATED'|'PERMISSION_DENIED'|'INVALID_ARGUMENT'|'NOT_FOUND'|'ALREADY_EXISTS'|'FAILED_PRECONDITION'|'RESOURCE_EXHAUSTED'|'DEADLINE_EXCEEDED'|'UNAVAILABLE'|'INTERNAL'` (rate-limit code is `RESOURCE_EXHAUSTED`, NOT `RATE_LIMITED`); the envelope carries `{ code, message, field?, reason?, retryable, retryAfterMs?, requestId }`. Throw via the WS03 `appError(code, message, extra?)` helper, which sets these fields.
- **Canonical primary-key field is `Game.id` (ULID), NOT `gameId`** (deps fix — WS01 kept `Game.id`; `AnalysisJob`/`GameAnalysis`/`Mistake` use `gameId` for the cross-reference). WS08 reads/writes `game.id`. WS08 does NOT add `createdAt`/`accuracyPct` to `Game` (those are WS11 frontend concerns derived elsewhere).
- **`AnalyzedMove` is persisted EXACTLY as the WS01 canonical shape** (deps fix): `{ ply, fenBefore, playedUci, bestUci, evalBeforeCp, evalAfterCp, mateBefore, mateAfter, winPctBefore, winPctAfter, classification }` — NO `san`, `winPctDrop`, or `phase` on the persisted record (those live only on the transient `MistakeCandidate`). WS11 derives SAN client-side from `fenBefore`+`playedUci`. Read DTO field is `GameAnalysis.analyzedAt` (NOT `createdAt`).
- Use the canonical type names, endpoint names (DEC-Q), and Firestore paths EXACTLY: `users/{uid}/games/{gameId}`, `users/{uid}/gameAnalyses/{gameId}`, `users/{uid}/analysisJobs/{gameId}`, `users/{uid}/profile/main`.

**This plan's ownership row (CONTRACTS.md):**

| Plan | Owns (creates/edits) |
|---|---|
| WS08 Play & Analysis Backend | `functions/src/play/**`, `functions/src/analysis/**` (incl. the two domain barrels `functions/src/play/index.ts` and `functions/src/analysis/index.ts`) |

**Export registry (REM-A1 — load-bearing):** WS08 **owns and is the only writer of** its two domain barrels `functions/src/play/index.ts` and `functions/src/analysis/index.ts`. The Firebase entrypoint `functions/src/index.ts` is a **frozen aggregator** owned by WS03 that already re-exports `export * from './play'; export * from './analysis';` (against the Wave-1 stub barrels). **WS08 NEVER edits `functions/src/index.ts`.** WS08 fills only its own barrels + modules; the DEC-Q function names (`playPersistGame`, `analysisOnGameFinalized`, `analysisRerun`, `analysisGet`, `analysisRetrySweep`) are fixed so the registry entry is unambiguous and no coordination edit is required.

**Definition of Done (whole app):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; hermetic Playwright happy-path e2e green (against the emulator + `@chessiant/testkit` fixtures + fakes, REM-F3); `firebase deploy` config validated. This plan's slice of DoD: all `functions/src/play/**` and `functions/src/analysis/**` unit + emulator tests green; `playPersistGame` round-trips a real game through the emulator and fires the trigger; the faked-engine + faked-labeler pipeline writes a correct `GameAnalysis` and atomically-updated `PlayerProfile`; `seedFromSelfReport`/`seedFromPuzzles`/`recomputeCalibration` exported for WS06; `applyProfileUpdateBatch`/`drillDelta` exported for WS10.

---

## File Structure

Files this plan creates (all within `functions/src/play/**` and `functions/src/analysis/**`). Test files colocate under `__tests__/`. **No local emulator harness or local fakes are created** — the emulator harness and `FakeMoveProvider` come from `@chessiant/testkit` (REM-B2); the labeler fake is the testkit `FakeLabelMistake`/`makeFakeLabeler` (also REM-B2). If a needed testkit symbol is absent, request it from WS01 — do not inline it.

```
functions/src/
  play/
    index.ts                          # barrel: export { playPersistGame } (WS03 aggregator re-exports './play')
    playPersistGame.ts                # the callable
    rederive.ts                       # pure: replay + re-validate move list -> result/termination/pgn
    __tests__/rederive.test.ts
    __tests__/playPersistGame.test.ts # emulator integration (testkit harness)
  analysis/
    index.ts                          # barrel: the 4 functions + cross-plan helpers (WS03 aggregator re-exports './analysis')
    constants.ts                      # all §10 constants
    winPct.ts                         # pure: win% from cp|mate (DEC-I), accuracy, cpLoss surrogate
    classify.ts                       # pure: bands (DEC-H), phase tag
    analyzeGame.ts                    # Stage A per-ply engine pass (injected MoveProvider)
    selectMistakes.ts                 # pure: Stage A.5 selection
    labelMistakes.ts                  # Stage B labeling (injected LabelMistakeFn)
    weakness.ts                       # pure: §10.5 EWMA + decay + drill signal
    rating.ts                         # pure: §10.6 Glicko update, RD inflation, seeding
    calibration.ts                    # pure: §10.6.3 calibration seeding + recompute (REM-E1)
    profileBatch.ts                   # applyProfileUpdateBatch (emulator TXN) + recomputeCalibration writer
    pipeline.ts                       # orchestrates A->D against the job doc (emulator)
    analysisOnGameFinalized.ts        # Firestore trigger
    analysisRerun.ts                  # callable
    analysisGet.ts                    # callable
    analysisRetrySweep.ts             # scheduled (failed + stuck-non-terminal recovery)
    __tests__/winPct.test.ts
    __tests__/classify.test.ts
    __tests__/analyzeGame.test.ts
    __tests__/selectMistakes.test.ts
    __tests__/labelMistakes.test.ts
    __tests__/weakness.test.ts
    __tests__/rating.test.ts
    __tests__/calibration.test.ts
    __tests__/profileBatch.test.ts
    __tests__/pipeline.test.ts
    __tests__/analysisOnGameFinalized.test.ts
    __tests__/analysisRerun.test.ts
    __tests__/analysisGet.test.ts
    __tests__/analysisRetrySweep.test.ts
    __tests__/index.test.ts           # barrel smoke test
```

> NOTE (REM-B2): The shared emulator test harness and all fakes live in `@chessiant/testkit` (WS01-owned). WS08 imports them; it does NOT create `__testhelpers__/emulator.ts`, `fakeEngine.ts`, or `fakeLabeler.ts`. Run emulator-backed tests via the WS03/WS02-provided script `pnpm --filter @chessiant/functions test:emulator <path>` (boots `firebase emulators:exec`).

---

## Interfaces consumed from upstream (copy these signatures)

From `@chessiant/shared` (WS01) — canonical types used verbatim:

```ts
// Game (§4.3) — PRIMARY KEY is `id` (ULID), not `gameId`
interface Game {
  id: string; uid: string; status: 'finished';
  pgn: string; movesUci: string[];
  result: 'white' | 'black' | 'draw';
  userColor: 'white' | 'black';
  botStrengthElo: number;
  startedAt: TimestampLike; endedAt: TimestampLike;
  termination: 'checkmate'|'resignation'|'stalemate'|'timeout'|'draw-agreed'|'insufficient-material'|'threefold'|'fifty-move'|'abandoned';
  hadTakeback?: boolean; strengthOverridden?: boolean;
  source: 'play'; schemaVersion: number;
}
// AnalyzedMove (§4.5, DEC-I) — persisted EXACTLY this shape (no san/winPctDrop/phase)
interface AnalyzedMove {
  ply: number; fenBefore: string; playedUci: string; bestUci: string;
  evalBeforeCp: number | null; evalAfterCp: number | null;
  mateBefore: number | null; mateAfter: number | null;
  winPctBefore: number; winPctAfter: number;
  classification: 'best'|'good'|'inaccuracy'|'mistake'|'blunder';
}
// Mistake (§4.5)
interface Mistake {
  gameId: string; ply: number; fenBefore: string; playedUci: string; bestUci: string;
  winPctDrop: number; conceptId: string; confidence: number; explanation: string;
}
// GameAnalysis (§4.5)
interface GameAnalysis {
  gameId: string; uid: string; perMove: AnalyzedMove[]; mistakes: Mistake[];
  acpl: number; accuracyPct: number; analyzedAt: TimestampLike;
  engineProvider: string; analysisDepth: number; schemaVersion: number;
}
// AnalysisJob (§4.4, DEC-E)
type AnalysisJobStatus = 'queued'|'analyzing'|'labeling'|'profiling'|'complete'|'failed';
interface AnalysisJob {
  gameId: string; uid: string; status: AnalysisJobStatus;
  error: string | null; attempts: number;
  createdAt: TimestampLike; updatedAt: TimestampLike; completedAt: TimestampLike | null;
  schemaVersion: number;
}
// PlayerProfile (§4.2, DEC-J)
interface RatingState { rating: number; rd: number; gamesRated: number; lastRatingPeriodAt: TimestampLike; seeded: boolean; }
interface ConceptStrength { conceptId: string; weaknessScore: number; sampleCount: number; lastObservedAt: TimestampLike; sources: { games: number; drills: number }; }
interface CalibrationResult { selfReportedRating: number | null; puzzleRatingEstimate: number | null; completedAt: TimestampLike; }
interface PlayerProfile {
  uid: string; rating: RatingState; estimatedRating: number; ratingConfidence: number;
  conceptStrengths: Record<string, ConceptStrength>;
  gamesAnalyzed: number; drillsCompleted: number;
  calibration: CalibrationResult | null; updatedAt: TimestampLike; schemaVersion: number;
}
// Concept (§4.11) — only id/category/active read by the labeler enum builder
interface Concept { id: string; name: string; category: 'tactic'|'strategy'|'endgame'|'opening'; lichessThemes: string[]; prerequisiteIds: string[]; baseDifficulty: number; active: boolean; description?: string; }
// Play DTOs (§7.5.1)
interface PlayPersistGameRequest {
  clientRequestId: string; movesUci: string[]; startFen?: string;
  userColor: 'white' | 'black'; result: 'white' | 'black' | 'draw';
  botStrengthElo: number; endedAt: string; hadTakeback?: boolean; strengthOverridden?: boolean;
}
interface PlayPersistGameResponse { gameId: string; status: 'finished'; movesPersisted: number; analysisQueued: boolean; }
// Analysis DTOs (§7.6)
interface AnalysisRerunRequest { gameId: string; }
interface AnalysisRerunResponse { gameId: string; status: AnalysisJobStatus; }
interface AnalysisGetRequest { gameId: string; }
interface AnalysisGetResponse { analysis: GameAnalysis | null; status: AnalysisJobStatus; }
// ErrorEnvelope codes (§7.2, REM-C1) — 10 codes; rate-limit = RESOURCE_EXHAUSTED
type ErrorCode = 'UNAUTHENTICATED'|'PERMISSION_DENIED'|'INVALID_ARGUMENT'|'NOT_FOUND'|'ALREADY_EXISTS'|'FAILED_PRECONDITION'|'RESOURCE_EXHAUSTED'|'DEADLINE_EXCEEDED'|'UNAVAILABLE'|'INTERNAL';
interface ErrorEnvelope { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string; }
// Labeler seam (§7.8.4, REM-C2) — canonical name + function-type, consumed by INJECTION
interface TutorLabelMistakeRequest {
  fenBefore: string; playedUci: string; bestUci: string;
  winPctDrop: number; candidateThemes?: string[];
}
interface TutorLabelMistakeResponse { conceptId: string; confidence: number; rationale: string; }
type LabelMistakeFn = (req: TutorLabelMistakeRequest) => Promise<TutorLabelMistakeResponse>;
```

Path helpers from `@chessiant/shared` `paths.ts` (WS01):
```ts
function profileDoc(uid: string): string;                       // users/{uid}/profile/main
function gameDoc(uid: string, gameId: string): string;          // users/{uid}/games/{gameId}
function gameAnalysisDoc(uid: string, gameId: string): string;  // users/{uid}/gameAnalyses/{gameId}
function analysisJobDoc(uid: string, gameId: string): string;   // users/{uid}/analysisJobs/{gameId}
function conceptDoc(conceptId: string): string;                 // concepts/{conceptId}
function gamesCol(uid: string): string;                         // users/{uid}/games
```
> If any helper is missing in WS01, add it to `@chessiant/shared` `paths.ts` in WS01 (single owner, REM-B1). Do not hand-build path strings.

From `functions/src/lib/**` (WS03) — the canonical wrapper + Admin handle (consume by import; do not modify). WS03 publishes **one** wrapper name and **one** handler signature (deps fix); WS08 writes handlers to exactly that signature:
```ts
// Canonical WS03 callable wrapper (single signature for ALL Wave-2 domains)
function callable<Req, Res>(spec: {
  name: string; schema: ZodSchema<Req>; bucket: string;
  idempotent?: boolean; region?: string; timeoutSeconds?: number; minInstances?: number;
  handler: (req: Req, ctx: { uid: string; requestId: string; email?: string; token?: import('firebase-admin/auth').DecodedIdToken; log: (m: string, x?: unknown) => void; }) => Promise<Res>;
}): CallableFunction;
function requireAuth(ctx: unknown): string;                       // -> uid, throws UNAUTHENTICATED
function assertOwner(uid: string, resourceUid: string): void;     // throws PERMISSION_DENIED
function appError(code: ErrorCode, message: string, extra?: { field?: string; reason?: string; retryAfterMs?: number }): Error; // sets §7.2 ErrorEnvelope
const db: FirebaseFirestore.Firestore;                            // Admin SDK Firestore handle
const FieldValue: typeof import('firebase-admin/firestore').FieldValue;
const Timestamp: typeof import('firebase-admin/firestore').Timestamp;
```
> WS03 owns the exact wrapper name/shape and pins it before Wave 2 (deps fix). If WS03's published name differs from `callable`, adapt the IMPORT NAME only — the handler body and `(req, ctx)` shape are fixed by WS03. App Check enforcement is inside the wrapper and defaults OFF in dev/emulator/test (REM-E2) so tests pass without a token.

From `@chessiant/engine/node` (WS04, REM-D2 — Node-safe entry, chess-api REST adapter only):
```ts
interface AnalyzeOpts { depth?: number; multiPv?: number; moveTimeMs?: number; signal?: AbortSignal; }
interface AnalyzeResult { bestUci: string; evalCp?: number; mate?: number; pv: string[]; provider: 'chess-api'|'stockfish-wasm'; depth?: number; multiPvLines?: Array<{uci:string;evalCp?:number;mate?:number;pv:string[]}>; }
interface ProviderCapabilities { supportsElo: boolean; supportsMultiPv: boolean; maxDepth: number; browserSafe: boolean; name: 'chess-api'|'stockfish-wasm'; }
interface MoveProvider { getMove(fen:string,opts?:unknown):Promise<unknown>; analyze(fen:string,opts?:AnalyzeOpts):Promise<AnalyzeResult>; capabilities():ProviderCapabilities; }
function createEngine(cfg?: { preferred:'chess-api'; allowFailover:boolean; chessApiCooldownMs:number; failoverThreshold:number }): MoveProvider; // node entry has NO stockfish-wasm option
```
> Eval normalization (§8.1): `analyze` returns `evalCp` in **White POV**, signed `mate` (`+N`=White mates). This plan's `winPct.ts`/`analyzeGame.ts` flip to mover POV when Black is to move (§10.2 step 4). The node entry never spawns a `Worker`; on chess-api outage `analyze` rejects and `analyzeGame` marks affected plies `'unclassified'` (§8.8).

From `@chessiant/testkit` (WS01, REM-B2) — the ONLY source of fakes/harness/fixtures:
```ts
// Emulator harness
function startEmulatorApp(): FirebaseFirestore.Firestore;      // Admin app bound to FIRESTORE_EMULATOR_HOST
async function clearFirestore(): Promise<void>;                // REST delete of the emulator project
async function callAs(uid: string, fn: CallableFunction, data: unknown): Promise<unknown>; // forge {auth:{uid}} ctx via firebase-functions-test
// Engine fake (re-exported from @chessiant/engine; implements MoveProvider incl. DEC-U superset)
function FakeMoveProvider(opts?: { scripted?: Map<string, AnalyzeResult>; defaultEval?: number; throwOnFen?: Set<string> }): MoveProvider; // logs called FENs on .calledFens
// Labeler fake (implements LabelMistakeFn)
function makeFakeLabeler(opts?: { scripted?: Map<string, TutorLabelMistakeResponse>; default?: TutorLabelMistakeResponse }): LabelMistakeFn; // keyed by fenBefore
const failingLabeler: LabelMistakeFn;                          // always rejects (graceful-degradation tests)
// Fixtures
const SAMPLE_FENS: Record<string, string>;
const SAMPLE_GAME: Game;                                       // a finished Game with valid movesUci
const SAMPLE_GAME_ANALYSIS: GameAnalysis;
const SAMPLE_PLAYER_PROFILE: PlayerProfile;                    // cold-start profile
const SEED_CONCEPTS: Concept[];                                // re-exported from @chessiant/shared (incl. 'unclassified', active:false)
```
> If a needed testkit symbol is missing or its shape differs, request it from WS01 (REM-B2). Never hand-roll an emulator helper, an engine fake, a labeler fake, or sample data in this plan.

From WS09's barrel `functions/src/tutor` — the real labeler (production wiring ONLY, in `analysisOnGameFinalized.ts`):
```ts
export const tutorLabelMistake: LabelMistakeFn; // CHEAP tier; WS09 lands a typed stub at Wave-2 start
```
> WS08 imports `tutorLabelMistake` from the WS09 **barrel** `functions/src/tutor` (the public path) only at the production deps boundary; it never imports from `functions/src/tutor/**` internals (REM-C2). Everywhere else WS08 depends on the `LabelMistakeFn` TYPE from `@chessiant/shared`.

---

## Constants (single source — `functions/src/analysis/constants.ts`, per PRD §10.2/§10.5/§10.6)

```ts
export const ANALYSIS_DEPTH = 16;
export const WIN_K = 0.00368208;
export const ACC_A = 103.1668, ACC_B = 0.04354, ACC_C = 3.1669;
export const MATE_SURROGATE_CP = 10000;     // transient, classification-only (DEC-I)
export const CP_CLAMP = 2000;               // ±, non-mate cp only
export const MISTAKE_TOP_N = 6;             // DEC-H
export const LABEL_MIN_CONFIDENCE = 0.55;   // DEC-G
// EWMA (§10.5)
export const NEUTRAL_PRIOR = 0.5, BASE_ALPHA = 0.30;
export const SOURCE_W = { games: 0.6, drills: 0.8 } as const;
export const DECAY_HALF_LIFE_DAYS = 90;
// Glicko (§10.6)
export const Q = Math.LN10 / 400;           // ≈ 0.0057565
export const RD_MIN = 30, RD_MAX = 350, RD_INFLATE_C = 48.3, BOT_RD = 30;
export const RATING_CLAMP = { lo: 400, hi: 2800 } as const;
export const RATING_PERIOD_MS = 7 * 24 * 60 * 60 * 1000;
// Cold start (§10.6.3)
export const COLD_START = { rating: 1000, rd: 200 } as const;
// Retry / dead-letter (§7.6.1 / §13.3.5)
export const RETRY_MAX_ATTEMPTS = 5;        // §7.11.2 failed-job cap
export const STUCK_JOB_MS = 10 * 60 * 1000; // §13.3.5 non-terminal stuck threshold (10 min)
```

---

## TDD Tasks

### Task 1 — Move-list re-derivation (pure) — Phase 8a

**Files:**
- create `functions/src/play/rederive.ts`
- create test `functions/src/play/__tests__/rederive.test.ts`

**Interfaces:**
- Consumes: `chess.js` `Chess`.
- Produces:
  ```ts
  interface RederiveInput { movesUci: string[]; startFen?: string; result: 'white'|'black'|'draw'; }
  interface RederiveOutput { movesUci: string[]; pgn: string; result: 'white'|'black'|'draw'; termination: Game['termination']; }
  class RederiveError extends Error { constructor(public field: 'movesUci'|'result', message: string); }
  export function rederiveGame(input: RederiveInput): RederiveOutput;
  ```

Steps:
- [ ] Write the failing test. Cases: (a) legal Ruy Lopez prefix `["e2e4","e7e5","g1f3","b8c6","f1b5"]` with `result:'draw'`, non-terminal → returns same `movesUci`, non-empty `pgn`, `termination ∈ {'draw-agreed','abandoned'}`; (b) scholar's-mate checkmate line `["e2e4","e7e5","f1c4","b8c6","d1h5","g8f6","h5f7"]` `result:'white'` → `termination:'checkmate'` accepted; (c) checkmate line but `result:'draw'` → throws `RederiveError` `field:'result'`; (d) illegal move `["e2e4","e7e5","e1e3"]` → throws `RederiveError` `field:'movesUci'`; (e) stalemate line `result:'draw'` → `termination:'stalemate'`; (f) custom legal `startFen` + legal follow-up → succeeds.
- [ ] Run: `pnpm --filter @chessiant/functions test src/play/__tests__/rederive.test.ts` — expect FAIL (module missing).
- [ ] Implement `rederiveGame` per §7.5.1 step 2 / §4.3: `new Chess(startFen ?? undefined)`; per uci call `chess.move({from:slice(0,2),to:slice(2,4),promotion:slice(4)||undefined})` — null/throw ⇒ `RederiveError('movesUci',…)`. After replay: `isCheckmate()`⇒winner=side that just moved; `isStalemate()`/`isInsufficientMaterial()`/`isThreefoldRepetition()`/`isDraw()`⇒draw. Validate claimed `result` consistency (checkmate⇒winner equals result; forced-draw terminal⇒result==='draw'; non-terminal⇒accept claimed). Map `termination`: checkmate→`'checkmate'`, stalemate→`'stalemate'`, insufficient→`'insufficient-material'`, threefold→`'threefold'`, non-terminal draw→`'draw-agreed'`, non-terminal decisive→`'resignation'`, fallback `'abandoned'`. `pgn = chess.pgn()` (≤20000). Return.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(play): pure move-list re-derivation with legality + result validation`.

---

### Task 2 — `playPersistGame` callable (emulator integration) — Phase 8a

**Files:**
- create `functions/src/play/playPersistGame.ts`
- create `functions/src/play/index.ts`
- create test `functions/src/play/__tests__/playPersistGame.test.ts`

**Interfaces:**
- Consumes: `rederiveGame` (T1); WS01 `PlayPersistGameRequest`/`PlayPersistGameResponse`/`Game`/`gameDoc`; WS03 `callable`/`requireAuth`/`db`/`Timestamp`/`appError`; `@chessiant/testkit` `startEmulatorApp`/`clearFirestore`/`callAs`. A sortable game id: `@chessiant/shared` `newGameId()` (ULID) — if absent, request it in WS01 (do not edit `functions/package.json`, owned by WS03).
- Produces:
  ```ts
  export const playPersistGame: CallableFunction;  // name 'playPersistGame' (DEC-Q), bucket 'play.persist', idempotent:true
  ```

Steps:
- [ ] Write the failing test (Firestore emulator via `@chessiant/testkit` harness; invoke through `callAs`). Cases: (1) valid scholar's-mate `movesUci`, `result:'white'`, `userColor:'white'`, `botStrengthElo:1200`, `endedAt` ISO → response `{status:'finished',movesPersisted:7,analysisQueued:true}` and `gameDoc(uid,gameId)` exists with `status:'finished'`, `source:'play'`, `id===gameId`, validated `movesUci`, `botStrengthElo:1200`, NO `analysisStatus` field; (2) illegal list → `INVALID_ARGUMENT` `field:'movesUci'`; (3) result mismatch (checkmate line, `result:'draw'`) → `INVALID_ARGUMENT` `field:'result'`; (4) idempotency: same `clientRequestId` twice → same `gameId`, exactly one doc; (5) `botStrengthElo:5000` → `INVALID_ARGUMENT` `field:'botStrengthElo'`; (6) missing auth → `UNAUTHENTICATED`.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/play/__tests__/playPersistGame.test.ts` — expect FAIL.
- [ ] Implement per §7.5.1 using the WS03 `callable` wrapper: Zod schema (uci regex `^[a-h][1-8][a-h][1-8][qrbn]?$`, `botStrengthElo` int `400..3200`, enums for `userColor`/`result`, `endedAt` ISO datetime via `z.string().datetime()`, `clientRequestId` non-empty, `startFen` optional, `hadTakeback`/`strengthOverridden` optional booleans). `callable({ name:'playPersistGame', schema, bucket:'play.persist', idempotent:true, region:'us-central1', handler })`. Handler `(req, ctx)`: `rederiveGame({movesUci:req.movesUci,startFen:req.startFen,result:req.result})` (catch `RederiveError`→`appError('INVALID_ARGUMENT',e.message,{field:e.field})`); `const gameId = newGameId()`; build `Game` (all §4.3 fields, `id:gameId`, `uid:ctx.uid`, `status:'finished'`, derived `pgn`/`movesUci`/`termination`, `endedAt=Timestamp.fromDate(new Date(req.endedAt))`, `startedAt` fallback = `endedAt`, `source:'play'`, `schemaVersion:1`); `await db.doc(gameDoc(ctx.uid,gameId)).create(doc)`; return `{gameId,status:'finished',movesPersisted:req.movesUci.length,analysisQueued:true}`. The WS03 wrapper handles auth + App Check + rate limit + idempotency keyed on `clientRequestId`. Export `playPersistGame` from `play/index.ts`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(play): playPersistGame callable persists finished game and fires analysis`.

---

### Task 3 — Win% / accuracy / cp-loss (pure, DEC-I) — Phase 8b

**Files:**
- create `functions/src/analysis/constants.ts`
- create `functions/src/analysis/winPct.ts`
- create test `functions/src/analysis/__tests__/winPct.test.ts`

**Interfaces:**
- Consumes: constants.
- Produces (consumed by `analyzeGame.ts`):
  ```ts
  // inputs are MOVER-POV cp with signed mate (mate>0 ⇒ mover mates)
  export function winPctFromEval(cp: number | null, mate: number | null): number; // 0..100 (DEC-I §10.2 step 6)
  export function accuracyForDrop(winPctDrop: number): number;                    // 0..100 (§10.2 step 10)
  export function cpLossScalar(cp: number | null, mate: number | null): number;   // surrogate (§10.2 step 7)
  export function clampCp(cp: number): number;                                    // ±CP_CLAMP
  ```

Steps:
- [ ] Write the failing test. Cases: (a) `winPctFromEval(0,null)===50`; (b) `winPctFromEval(null,1)===100`, `winPctFromEval(null,-1)===0` (mate direct, no clamp); (c) `winPctFromEval(200,null)` ≈ `50+50*(2/(1+Math.exp(-WIN_K*200))-1)` within 1e-6; (d) `clampCp(5000)===2000`, `clampCp(-5000)===-2000`, `clampCp(150)===150`; (e) `accuracyForDrop(0)`≈`ACC_A-ACC_C` clamped ≤100, `accuracyForDrop(100)`∈[0,100]; (f) `cpLossScalar(null,1)===MATE_SURROGATE_CP-1`, `cpLossScalar(null,-2)===-(MATE_SURROGATE_CP-2)`, `cpLossScalar(120,null)===120`.
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/winPct.test.ts` — expect FAIL.
- [ ] Implement per §10.2: `winPctFromEval` — mate!=null ⇒ `mate>=0?100:0`; else `50+50*(2/(1+Math.exp(-WIN_K*cp!))-1)`. `accuracyForDrop` — `clamp(ACC_A*Math.exp(-ACC_B*drop)-ACC_C,0,100)`. `cpLossScalar` — `mate!=null?Math.sign(mate)*(MATE_SURROGATE_CP-Math.abs(mate)):cp!`. `clampCp` — `Math.max(-CP_CLAMP,Math.min(CP_CLAMP,cp))`. Never persist a surrogate.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): pure win%/accuracy/cp-loss with DEC-I mate handling`.

---

### Task 4 — Classification bands + phase (pure, DEC-H) — Phase 8b

**Files:**
- create `functions/src/analysis/classify.ts`
- create test `functions/src/analysis/__tests__/classify.test.ts`

**Interfaces:**
- Consumes: `chess.js`, constants.
- Produces:
  ```ts
  export function classify(winPctDrop: number, bestMovePlayed: boolean): AnalyzedMove['classification']; // §10.2 step 8
  export function phaseOf(fenBefore: string, ply: number): 'opening'|'middlegame'|'endgame';            // §10.2 step 9 (ply 0-indexed)
  ```

Steps:
- [ ] Write the failing test. Classification: `classify(5,true)==='best'`; `classify(5,false)==='good'`; `classify(9.999,false)==='good'`; `classify(10,true)==='inaccuracy'`; `classify(19.999,false)==='inaccuracy'`; `classify(20,true)==='mistake'`; `classify(29.999,false)==='mistake'`; `classify(30,true)==='blunder'`; `classify(95,false)==='blunder'`. Phase (use `SAMPLE_FENS` from `@chessiant/testkit` where helpful): start FEN at ply 0, both queens → `'opening'`; ply 0 with a queen captured → not `'opening'`; FEN with only kings + one rook each (≤6 non-pawn material) → `'endgame'`; typical middlegame FEN at ply 30 → `'middlegame'`.
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/classify.test.ts` — expect FAIL.
- [ ] Implement per §10.2 steps 8–9. `classify`: `drop>=30`→`'blunder'`; `>=20`→`'mistake'`; `>=10`→`'inaccuracy'`; else `bestMovePlayed?'best':'good'`. `phaseOf`: parse with `new Chess(fenBefore)`; count non-pawn/non-king material `{n:3,b:3,r:5,q:9}` both colors; `'endgame'` if total ≤6; else `'opening'` iff `ply<20` AND both queens still on board (white queen count===1 AND black queen count===1); else `'middlegame'`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): pure classification bands (DEC-H) + phase tagging`.

---

### Task 5 — Stage A engine pass (`analyzeGame`, injected MoveProvider) — Phase 8b

**Files:**
- create `functions/src/analysis/analyzeGame.ts`
- create test `functions/src/analysis/__tests__/analyzeGame.test.ts`

**Interfaces:**
- Consumes: `chess.js`; WS04 `MoveProvider`/`AnalyzeResult` (injected, from `@chessiant/engine/node` in prod); `winPct.ts`, `classify.ts`, constants; `AnalyzedMove` (shared); `@chessiant/testkit` `FakeMoveProvider`.
- Produces (consumed by `pipeline.ts`):
  ```ts
  interface MistakeCandidate {
    ply: number; fenBefore: string; playedUci: string; bestUci: string;
    evalBeforeCp: number|null; evalAfterCp: number|null; mateBefore: number|null; mateAfter: number|null;
    winPctBefore: number; winPctAfter: number; winPctDrop: number;
    classification: 'mistake'|'blunder'; phase: 'opening'|'middlegame'|'endgame';
  }
  interface StageAResult { perMove: AnalyzedMove[]; acpl: number; accuracyPct: number; candidates: MistakeCandidate[]; engineProvider: string; analysisDepth: number; }
  export async function analyzeGame(args: { movesUci: string[]; startFen?: string; userColor: 'white'|'black'; engine: MoveProvider; depth?: number; }): Promise<StageAResult>;
  ```

Steps:
- [ ] Write the failing test using the `@chessiant/testkit` `FakeMoveProvider` (scripted `Map<fen,AnalyzeResult>`, default `{bestUci:<first legal move>,evalCp:0,pv:[],provider:'chess-api',depth:16}`; `.calledFens` log; `capabilities()`→`{supportsElo:false,supportsMultiPv:true,maxDepth:18,browserSafe:false,name:'chess-api'}`). Game `["e2e4","e7e5","g1f3","b8c6"]`, `userColor:'white'`. Assertions: (1) `perMove.length===4`; (2) each move has `evalBeforeCp` int|null XOR `mateBefore` int|null; (3) a scripted user-ply blunder appears in `candidates` `classification:'blunder'`, `winPctDrop>=30`; (4) opponent plies never in `candidates`; (5) `acpl` non-negative integer; (6) `accuracyPct`∈[0,100] 1dp; (7) mover-POV: Black-to-move position with White-POV `evalCp=+100` → stored `evalBeforeCp=-100`; (8) terminal checkmate by user → final user ply `winPctAfter===100` and `analyze` NOT called on post-mate FEN (check `.calledFens`); (9) scripted `{mate:2}` (White POV, White to move) → `mateBefore=2`, `evalBeforeCp=null`, `winPctBefore===100`; (10) engine `throwOnFen` containing a mid-game FEN → that ply's `classification` is left unscored/`'unclassified'`-equivalent (not in candidates) and `analyzeGame` does not throw (§8.8 graceful degradation).
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/analyzeGame.test.ts` — expect FAIL.
- [ ] Implement per §10.2 steps 1–11 / §8.8: replay capturing `fenBefore[p]` (0-indexed). Per ply `await engine.analyze(fenBefore[p],{depth,multiPv:1})` (catch reject ⇒ skip scoring that ply, leave it out of candidates, continue — §8.8). Normalize to mover POV: if Black to move, negate `evalCp` and `mate`. DEC-I capture: mate⇒`mateBefore=mate,evalBeforeCp=null`; else `evalBeforeCp=clampCp(evalCp),mateBefore=null`. `evalAfter`: non-final non-terminal ⇒ `-evalBefore[p+1]` (carry mate negation, §10.2 step 5); final ply ⇒ one extra `analyze` on post-move FEN, negated; terminal (chess.js on post-move): user checkmate ⇒ `winPctAfter=100`, no engine call; stalemate/insufficient ⇒ `evalAfterCp=0,mateAfter=null,winPctAfter=50`. Win% via `winPctFromEval`. Classify ONLY user plies (side-to-move===userColor): `winPctDrop=Math.max(0,before-after)`, `classify(drop, playedUci===bestUci)`; `phaseOf(fenBefore[p],p)`. `cpLoss` (user plies, scored only) via `cpLossScalar`; `acpl=Math.round(mean)`; `accuracyPct=round(mean(accuracyForDrop(drop)),1)`. Persisted `AnalyzedMove.ply` = `p+1`; persisted record carries ONLY the canonical 11 fields (no san/winPctDrop/phase). `candidates` = user plies `∈{mistake,blunder}` (transient, carry winPctDrop/phase). `engineProvider`=first scored result's provider (default `'chess-api'`); `analysisDepth=depth??ANALYSIS_DEPTH` (capped to `engine.capabilities().maxDepth`).
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): Stage A per-ply engine pass (DEC-H/DEC-I) with injected node MoveProvider`.

---

### Task 6 — Stage A.5 mistake selection (pure) — Phase 8b

**Files:**
- create `functions/src/analysis/selectMistakes.ts`
- create test `functions/src/analysis/__tests__/selectMistakes.test.ts`

**Interfaces:**
- Consumes: `MistakeCandidate` (T5), `chess.js`, constants.
- Produces:
  ```ts
  export function selectMistakes(candidates: MistakeCandidate[]): MistakeCandidate[]; // §10.3, top N=6
  ```

Steps:
- [ ] Write the failing test. Cases: (1) 10 distinct-drop candidates → exactly 6, sorted by drop desc; (2) tie-break: equal drop, blunder vs mistake → blunder first; equal drop+class → lower ply first; (3) consequence dedupe (§10.3 rule 1): blunder at ply p, later user ply p+2 with `winPctBefore<25` → later dropped; (4) forced/recapture dedupe (rule 2): candidate whose `fenBefore` has exactly one legal move → dropped; (5) <6 candidates → returns all (after dedupe).
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/selectMistakes.test.ts` — expect FAIL.
- [ ] Implement per §10.3: (1) for each blunder at ply p, drop any later candidate at p+2 with `winPctBefore<25`; (2) load `fenBefore` in `new Chess(fenBefore)`; drop when `chess.moves().length===1` (conservative forced check — the full within-30cp check needs engine evals unavailable in this pure module; document this); (3) sort survivors by `winPctDrop` desc, then class severity (blunder>mistake), then ply asc; (4) `slice(0,MISTAKE_TOP_N)`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): Stage A.5 deterministic mistake selection (top N=6, dedupe)`.

---

### Task 7 — Stage B labeling (`labelMistakes`, injected LabelMistakeFn) — Phase 8b

**Files:**
- create `functions/src/analysis/labelMistakes.ts`
- create test `functions/src/analysis/__tests__/labelMistakes.test.ts`

**Interfaces:**
- Consumes: `MistakeCandidate` (T5); `chess.js` (UCI→SAN); WS01 `TutorLabelMistakeRequest`/`TutorLabelMistakeResponse`/`LabelMistakeFn` (injected); `Mistake` (shared); constants; `@chessiant/testkit` `makeFakeLabeler`/`failingLabeler`.
- Produces (consumed by `pipeline.ts` and `profileBatch.ts`):
  ```ts
  interface ConceptStrengthDelta { conceptId: string; signal: number; weight: number; source: 'games'|'drills'; observedAt: number; }
  interface LabelStageResult { mistakes: Mistake[]; deltas: ConceptStrengthDelta[]; }
  export async function labelMistakes(args: { gameId: string; candidates: MistakeCandidate[]; legalConceptIds: string[]; labeler: LabelMistakeFn; }): Promise<LabelStageResult>;
  ```

Steps:
- [ ] Write the failing test using `@chessiant/testkit` `makeFakeLabeler` (scripted `Map` keyed by `fenBefore`, default `{conceptId:'unclassified',confidence:0,rationale:'(fake)'}`) and `failingLabeler`. Cases: (1) two candidates labeled `{conceptId:'fork',confidence:0.82,rationale:'...'}`/`{conceptId:'pin',confidence:0.9,rationale:'...'}` → 2 `mistakes` with right `conceptId` + copied GT (`gameId,ply,fenBefore,playedUci,bestUci,winPctDrop`) + `explanation` = the response `rationale` (REM-C2 mapping); 2 `deltas` `source:'games'`, `signal=clamp(winPctDrop/30,0,1)`, `weight=confidence*0.6`; (2) confidence gate (DEC-G) `{conceptId:'fork',confidence:0.4}` → `Mistake.conceptId='unclassified'`, NO delta; (3) labeler returns `'unclassified'` → recorded, no delta; (4) returns id NOT in `legalConceptIds` → coerced `'unclassified'`, no delta; (5) `rationale`>1200 chars → `explanation` truncated ≤1200; (6) graceful degradation: `failingLabeler` → every candidate becomes `Mistake` `conceptId:'unclassified'`,`confidence:0`,`explanation` a fixed fallback, no deltas, no throw; (7) request mapping: each `TutorLabelMistakeRequest` carries `{fenBefore, playedUci, bestUci, winPctDrop, candidateThemes:legalConceptIds}` (REM-C2 canonical shape — the labeler derives SAN/phase itself; WS08 sends the canonical fields, NOT a `playedSan`/`classification`/`phase` superset).
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/labelMistakes.test.ts` — expect FAIL.
- [ ] Implement per §10.4 / REM-C2: for each candidate build `TutorLabelMistakeRequest = {fenBefore, playedUci, bestUci, winPctDrop, candidateThemes:legalConceptIds}`. Call `await labeler(req)` per item, each in its own try/catch — on reject synthesize `{conceptId:'unclassified',confidence:0,rationale:'(auto) Nova could not classify this slip.'}`. Per result: validate `conceptId∈legalConceptIds` (else `'unclassified'`); gate `confidence<LABEL_MIN_CONFIDENCE ⇒ 'unclassified'`; `explanation = res.rationale.slice(0,1200)`; build `Mistake` (copy GT + `conceptId` + `confidence` + `explanation`). Emit `ConceptStrengthDelta` ONLY when final `conceptId!=='unclassified'`: `signal=clamp(winPctDrop/30,0,1)`, `weight=confidence*SOURCE_W.games`, `source:'games'`, `observedAt=Date.now()`. (Calls may run with bounded concurrency, but correctness must not depend on order.)
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): Stage B mistake labeling via injected tutorLabelMistake, confidence gate (DEC-G), graceful degradation`.

---

### Task 8 — EWMA weakness math (pure, §10.5) — Phase 8b

**Files:**
- create `functions/src/analysis/weakness.ts`
- create test `functions/src/analysis/__tests__/weakness.test.ts`

**Interfaces:**
- Consumes: `ConceptStrength` (shared), `ConceptStrengthDelta` (T7), constants.
- Produces (consumed by `profileBatch.ts`; `drillDelta` consumed by WS10 via the barrel):
  ```ts
  export function applyDeltaToStrength(prev: ConceptStrength | undefined, delta: ConceptStrengthDelta, nowMs: number): ConceptStrength; // §10.5.2
  export function effectiveWeakness(s: ConceptStrength, nowMs: number): number;        // §10.5.3 decay-on-read
  export function decayStrength(s: ConceptStrength, nowMs: number): ConceptStrength;    // §10.5.3 write-back
  export function drillDelta(args: { conceptId: string; correct: boolean; hintsUsed: number; msToSolve?: number; ratingAtAttempt: number; servedRating: number; observedAt: number; }): ConceptStrengthDelta; // §10.5.1
  ```

> **Single-owner note (deps fix):** This is the ONLY EWMA over `conceptStrengths`. WS10 does NOT re-implement it; it imports `drillDelta` + `applyProfileUpdateBatch` from `functions/src/analysis` (the WS08 barrel) so game-sourced and drill-sourced weakness share one formula/decay/clamp.

Steps:
- [ ] Write the failing test. Cases: (1) first obs `prev=undefined`, `{signal:1,weight:0.6}` → `weaknessScore=round(0.5+clamp(0.30*0.6,0.02,0.5)*0.5,4)=0.59`, `sampleCount:1`, `sources.games:1`; (2) 20× `signal:1` → `>0.9`; (3) 20× `signal:0` → `<0.1`; (4) alpha clamp: weight giving `0.30*weight>0.5` → step uses 0.5; tiny weight → floored 0.02; (5) `effectiveWeakness` last-obs 90d ago `0.9` → `0.5+(0.9-0.5)*0.5=0.7`; (6) `decayStrength` decays both `weaknessScore` (toward 0.5) and `sampleCount` (×decay); (7) `drillDelta`: wrong→`{signal:1.0,weight:0.8}`; correct+`hintsUsed:1`→`signal=0.4*Math.min(1,0.5)=0.2`; fast clean (`hintsUsed:0,msToSolve:9000`)→`signal:0.0`; rating gap>300→`weight=0.8*0.7=0.56`.
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/weakness.test.ts` — expect FAIL.
- [ ] Implement per §10.5.1–§10.5.3: `applyDeltaToStrength` — `s0=prev?.weaknessScore??NEUTRAL_PRIOR`, `n0=prev?.sampleCount??0`; `alpha=BASE_ALPHA*delta.weight`; `alpha_eff=clamp(alpha,0.02,0.5)`; `s1=s0+alpha_eff*(delta.signal-s0)`; `weaknessScore=round(s1,4)`, `sampleCount=n0+1`, `conceptId=delta.conceptId`, `lastObservedAt` from `Timestamp` of nowMs, increment `sources[delta.source]` (carry the other source from prev). `effectiveWeakness` — `days=(nowMs-lastObsMs)/86400000`, `decay=0.5**(days/DECAY_HALF_LIFE_DAYS)`, `0.5+(weaknessScore-0.5)*decay`. `decayStrength` — same decay applied to `weaknessScore` + `sampleCount`. `drillDelta` — §10.5.1 drill branch (wrong→1.0; correct+hints→`0.4*Math.min(1,hintsUsed/2)`; fast clean (correct, hintsUsed===0, msToSolve!=null && <12000)→0.0; weight `SOURCE_W.drills`, ×0.7 if `Math.abs(ratingAtAttempt-servedRating)>300`; `source:'drills'`).
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): pure EWMA weakness math + decay + drill signal (§10.5)`.

---

### Task 9 — Glicko rating math (pure, §10.6) — Phase 8b

**Files:**
- create `functions/src/analysis/rating.ts`
- create test `functions/src/analysis/__tests__/rating.test.ts`

**Interfaces:**
- Consumes: `RatingState` (shared), constants, WS03 `Timestamp`.
- Produces (consumed by `profileBatch.ts` and `calibration.ts`):
  ```ts
  interface RatingObservation { opponentRating: number; opponentRd: number; score: 0|0.5|1; }
  export function inflateRd(state: RatingState, nowMs: number): number;                          // §10.6.2
  export function updateRating(state: RatingState, obs: RatingObservation, nowMs: number): RatingState; // §10.6.1
  export function denormReads(state: RatingState): { estimatedRating: number; ratingConfidence: number }; // §4.2
  export function coldStart(nowMs: number): RatingState;                                          // §10.6.3 default
  ```

Steps:
- [ ] Write the failing test. Cases: (1) `coldStart`→`{rating:1000,rd:200,gamesRated:0,seeded:false}`; (2) win vs equal bot (`{opponentRating:1000,opponentRd:30,score:1}`) → rating up, RD down, `gamesRated:1`, `seeded:true`; (3) loss (`score:0`) → rating down; (4) clamps: r' would exceed 2800 → 2800; RD'∈[30,350]; (5) inflation: `inflateRd` after ~52 weekly periods from rd:30 → ∈[340,350]; 0 periods → unchanged; (6) `denormReads`: rd:30→`ratingConfidence≈0.914`, rd:350→0; `estimatedRating===Math.round(rating.rating)`.
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/rating.test.ts` — expect FAIL.
- [ ] Implement per §10.6.1 steps 1–7: `inflateRd` — `periodsElapsed=Math.floor((nowMs-lastMs)/RATING_PERIOD_MS)`, `Math.min(RD_MAX,Math.sqrt(rd**2+RD_INFLATE_C**2*periodsElapsed))`. `updateRating` — start with inflated RD; `g=1/Math.sqrt(1+3*Q**2*RDj**2/Math.PI**2)`; `E=1/(1+10**(-g*(r-rj)/400))`; `dSq=1/(Q**2*g**2*E*(1-E))`; `r'=r+(Q/(1/RD**2+1/dSq))*g*(s-E)`; `RD'=Math.sqrt(1/(1/RD**2+1/dSq))`; clamp r' to `[RATING_CLAMP.lo,RATING_CLAMP.hi]`, RD' to `[RD_MIN,RD_MAX]`; return new state `gamesRated+1`, `lastRatingPeriodAt=Timestamp` of now, `seeded:true`. `denormReads` — `{estimatedRating:Math.round(rating),ratingConfidence:clamp(1-rd/350,0,1)}`. `coldStart` — `{rating:COLD_START.rating,rd:COLD_START.rd,gamesRated:0,lastRatingPeriodAt:Timestamp of now,seeded:false}`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): pure Glicko rating update, RD inflation, denorm reads (DEC-J)`.

---

### Task 10 — Calibration seeding (pure, §10.6.3, REM-E1) — Phase 8b

**Files:**
- create `functions/src/analysis/calibration.ts`
- create test `functions/src/analysis/__tests__/calibration.test.ts`

**Interfaces:**
- Consumes: `RatingState`/`CalibrationResult` (shared), `rating.ts` (`denormReads`), constants, WS03 `Timestamp`.
- Produces (the calibration math, exported via the barrel for **WS06's `profileUpdateSettings`** to invoke — REM-E1):
  ```ts
  export function seedFromSelfReport(selfReportedRating: number, nowMs: number): RatingState;                       // §10.6.3 path 1 -> {rating:clamp,rd:200,seeded:true,gamesRated:0}
  export function seedFromPuzzles(meanSolvedPuzzleRating: number, solveRate: number, nowMs: number): RatingState;   // §10.6.3 path 2 -> {rating:Rperf,rd:150,...}
  export function buildCalibrationResult(args: { selfReportedRating: number | null; puzzleRatingEstimate: number | null; nowMs: number; }): CalibrationResult; // §4.2
  ```

> Ownership seam (REM-E1): WS08 is the rating owner and exports these pure functions; WS06's `profileUpdateSettings` calls them through the WS08 analysis barrel (and the `recomputeCalibration` writer in Task 11). WS08 does NOT own any `profile*` callable.

Steps:
- [ ] Write the failing test. Cases: (1) `seedFromSelfReport(1500,now)`→`{rating:1500,rd:200,gamesRated:0,seeded:true}`; (2) `seedFromSelfReport(5000,now)`→`rating:2800` (clamped); `seedFromSelfReport(100,now)`→`rating:400`; (3) `seedFromPuzzles(1300,0.75,now)`→`Rperf=1300+200*(0.75-0.5)*2=1400`, `rd:150`, `seeded:true`; (4) `seedFromPuzzles(2900,0.5,now)`→`rating:2800` (clamped at 2800); (5) `buildCalibrationResult({selfReportedRating:1500,puzzleRatingEstimate:1400,nowMs:now})`→ all three fields set, `completedAt` a `Timestamp`.
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/calibration.test.ts` — expect FAIL.
- [ ] Implement per §10.6.3: `seedFromSelfReport` — `{rating:clamp(selfReportedRating,RATING_CLAMP.lo,RATING_CLAMP.hi),rd:200,gamesRated:0,lastRatingPeriodAt:Timestamp of now,seeded:true}`. `seedFromPuzzles` — `Rperf=clamp(meanSolvedPuzzleRating+200*(solveRate-0.5)*2,RATING_CLAMP.lo,RATING_CLAMP.hi)`; `{rating:Rperf,rd:150,gamesRated:0,lastRatingPeriodAt:Timestamp of now,seeded:true}`. `buildCalibrationResult` — `{selfReportedRating,puzzleRatingEstimate,completedAt:Timestamp of nowMs}`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): pure calibration seeding (DEC-J/§10.6.3) for WS06 profile flow`.

---

### Task 11 — Profile transaction + calibration writer (`applyProfileUpdateBatch` / `recomputeCalibration`, emulator) — Phase 8b

**Files:**
- create `functions/src/analysis/profileBatch.ts`
- create test `functions/src/analysis/__tests__/profileBatch.test.ts`

**Interfaces:**
- Consumes: `weakness.ts` (`applyDeltaToStrength`), `rating.ts` (`updateRating`/`denormReads`/`coldStart`), `calibration.ts` (`seedFromSelfReport`/`seedFromPuzzles`/`buildCalibrationResult`); WS01 `PlayerProfile`/`profileDoc`; WS03 `db`/`Timestamp`; `@chessiant/testkit` `startEmulatorApp`/`clearFirestore`/`SAMPLE_PLAYER_PROFILE`.
- Produces (consumed by `pipeline.ts`, by **WS10's `learningGradeMove`**, and by **WS06's `profileUpdateSettings`**):
  ```ts
  interface ProfileUpdateBatch { uid: string; deltas: ConceptStrengthDelta[]; ratingObservation?: RatingObservation; }
  export async function applyProfileUpdateBatch(batch: ProfileUpdateBatch, nowMs?: number): Promise<PlayerProfile>; // one TXN (§10.7)
  export async function recomputeCalibration(args: { uid: string; selfReportedRating?: number | null; puzzleCalibration?: { meanSolvedPuzzleRating: number; solveRate: number } | null; nowMs?: number; }): Promise<PlayerProfile>; // REM-E1, one TXN
  ```

Steps:
- [ ] Write the failing test (emulator via `@chessiant/testkit` harness). Seed `profileDoc(uid)` from `SAMPLE_PLAYER_PROFILE` (cold-start). Cases: (1) batch `{deltas:[{conceptId:'fork',signal:1,weight:0.6,source:'games',observedAt:now}],ratingObservation:{opponentRating:1000,opponentRd:30,score:1}}` → `conceptStrengths.fork.weaknessScore` matches `applyDeltaToStrength`, `rating.gamesRated:1`, `estimatedRating===Math.round(rating.rating)`, `ratingConfidence===clamp(1-rd/350,0,1)`, `gamesAnalyzed` incremented (rating obs present); (2) delta `conceptId:'unclassified'` IGNORED (no map entry); (3) atomicity: two concurrent `applyProfileUpdateBatch` via `Promise.all` → final `gamesRated:2`, both deltas applied (txn retried, no lost update); (4) drill-only batch (no `ratingObservation`, `source:'drills'`) → rating untouched, `drillsCompleted` incremented, weakness updated; (5) `recomputeCalibration({uid,selfReportedRating:1500})` → `rating` = `seedFromSelfReport(1500)`, `calibration.selfReportedRating===1500`, `calibration.completedAt` set, `estimatedRating`/`ratingConfidence` denormalized; (6) `recomputeCalibration({uid,puzzleCalibration:{meanSolvedPuzzleRating:1300,solveRate:0.75}})` → `rating` = `seedFromPuzzles(1300,0.75)`, `calibration.puzzleRatingEstimate===1400`.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/analysis/__tests__/profileBatch.test.ts` — expect FAIL.
- [ ] Implement per §10.7 Stage C+D: `applyProfileUpdateBatch` — `db.runTransaction` → read `profileDoc(uid)` (if absent create from `coldStart(now)` with empty `conceptStrengths`, `gamesAnalyzed:0`, `drillsCompleted:0`, `calibration:null`, `schemaVersion:1`); for each delta with `conceptId!=='unclassified'`, `next.conceptStrengths[id]=applyDeltaToStrength(prev.conceptStrengths[id],delta,now)`; if `ratingObservation` present, `next.rating=updateRating(prev.rating,obs,now)`, apply `denormReads`, increment `gamesAnalyzed`; else increment `drillsCompleted`. `updatedAt=Timestamp` of now. `tx.set(db.doc(profileDoc(uid)),next)`. Return `next`. `recomputeCalibration` — `db.runTransaction`: read/create profile; if `selfReportedRating!=null` set `next.rating=seedFromSelfReport(selfReportedRating,now)`; else if `puzzleCalibration!=null` set `next.rating=seedFromPuzzles(...,now)`; apply `denormReads`; `next.calibration=buildCalibrationResult({selfReportedRating:selfReportedRating??prev.calibration?.selfReportedRating??null,puzzleRatingEstimate:puzzleCalibration?Math.round(...) :prev.calibration?.puzzleRatingEstimate??null,nowMs:now})`; `updatedAt`; `tx.set`. Return `next`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): atomic profile update transaction + calibration recompute (EWMA + Glicko, DEC-J/REM-E1)`.

---

### Task 12 — Pipeline orchestration (`runAnalysisPipeline`, emulator) — Phase 8b

**Files:**
- create `functions/src/analysis/pipeline.ts`
- create test `functions/src/analysis/__tests__/pipeline.test.ts`

**Interfaces:**
- Consumes: `analyzeGame` (T5), `selectMistakes` (T6), `labelMistakes` (T7), `applyProfileUpdateBatch` (T11); WS01 `Game`/`GameAnalysis`/`AnalysisJob`/`Concept`/`LabelMistakeFn` + path helpers + `conceptDoc`; WS03 `db`/`Timestamp`; injected `engine`/`labeler`; WS04 `MoveProvider`; `@chessiant/testkit` harness + `FakeMoveProvider` + `makeFakeLabeler` + `failingLabeler` + `SEED_CONCEPTS`.
- Produces:
  ```ts
  interface PipelineDeps { engine: MoveProvider; labeler: LabelMistakeFn; }
  export async function runAnalysisPipeline(uid: string, gameId: string, deps: PipelineDeps): Promise<void>; // idempotent
  export async function buildLegalConceptIds(): Promise<string[]>; // category∈{tactic,strategy,endgame}+'unclassified' (§10.4)
  ```

Steps:
- [ ] Write the failing test (emulator + `FakeMoveProvider` + `makeFakeLabeler`). Seed `concepts/*` from `SEED_CONCEPTS` (incl. `fork` tactic active, `unclassified` active:false, one `opening`-category concept to EXCLUDE), a finished `Game` (use `SAMPLE_GAME` or build one consistent with the fake engine script), cold-start `PlayerProfile`. Cases: (1) happy path → `analysisJobDoc` ends `status:'complete'`, `attempts>=1`, `completedAt` set, `error===null`; `gameAnalysisDoc` has `perMove.length===plies`, matching `mistakes` (each `explanation` = labeler `rationale`), `acpl`/`accuracyPct`, `engineProvider`, `analysisDepth:16`, `gameId===game.id`; `profileDoc` updated (`gamesAnalyzed:1`); (2) idempotency: job already `complete` → no-op (no extra `gamesAnalyzed`); job `∈{analyzing,labeling,profiling}` → exit without double-running; (3) status progression observable: stages set `analyzing→labeling→profiling→complete`; (4) graceful labeler failure (`failingLabeler`) → still `complete`, `GameAnalysis` written, all mistakes `'unclassified'`, rating still updated; (5) `buildLegalConceptIds()` excludes the `opening`-category concept, includes `fork`+`unclassified`.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/analysis/__tests__/pipeline.test.ts` — expect FAIL.
- [ ] Implement per §10.7 / §7.6.1: transactionally upsert `analysisJobDoc` — if `status∈{analyzing,labeling,profiling,complete}` return (idempotent); else set `{gameId,uid,status:'queued',error:null,attempts:prev?.attempts??0,createdAt:prev?.createdAt??now,updatedAt:now,completedAt:null,schemaVersion:1}`. Read `Game` (NOT_FOUND ⇒ mark `failed` and return). Wrap stages in try/catch (on error: set `status:'failed'`, `error:String(e)`, increment `attempts`, swallow so the sweep retries; if Stage A had succeeded, still write a partial `GameAnalysis`). Stage A: set `status:'analyzing'`; `analyzeGame({movesUci:game.movesUci,startFen:game.startFen,userColor:game.userColor,engine:deps.engine,depth:ANALYSIS_DEPTH})`. Stage B: set `status:'labeling'`; `const selected=selectMistakes(stageA.candidates)`; `const legalConceptIds=await buildLegalConceptIds()`; `const labelResult=await labelMistakes({gameId,candidates:selected,legalConceptIds,labeler:deps.labeler})`. Build + write `gameAnalysisDoc` (`gameId`,`uid`,`perMove:stageA.perMove`,`mistakes:labelResult.mistakes`,`acpl`,`accuracyPct`,`analyzedAt:now`,`engineProvider`,`analysisDepth`,`schemaVersion:1`). Stage C+D: set `status:'profiling'`; `await applyProfileUpdateBatch({uid,deltas:labelResult.deltas,ratingObservation:makeObs(game)})` where `makeObs` maps `result` vs `userColor`→`score` (win=1/draw=0.5/loss=0), `{opponentRating:game.botStrengthElo,opponentRd:BOT_RD,score}`. Set `status:'complete'`,`completedAt:now`,`error:null`. `buildLegalConceptIds`: `db.collection('concepts').where('category','in',['tactic','strategy','endgame']).get()`, collect ids, append `'unclassified'` (dedupe).
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): four-stage analysis pipeline with idempotent job state machine (DEC-E)`.

---

### Task 13 — `analysisOnGameFinalized` trigger (emulator) — Phase 8b

**Files:**
- create `functions/src/analysis/analysisOnGameFinalized.ts`
- create `functions/src/analysis/index.ts`
- create test `functions/src/analysis/__tests__/analysisOnGameFinalized.test.ts`

**Interfaces:**
- Consumes: `runAnalysisPipeline` (T12); WS04 `createEngine` from `@chessiant/engine/node`; WS09 `tutorLabelMistake` from the `functions/src/tutor` barrel (production only); `firebase-functions/v2/firestore` `onDocumentWritten`; `@chessiant/testkit` harness + fakes.
- Produces:
  ```ts
  export const analysisOnGameFinalized: CloudFunction; // onDocumentWritten 'users/{uid}/games/{gameId}'
  export function __setPipelineDepsForTest(deps: PipelineDeps): void;
  export function __resetPipelineDepsForTest(): void;
  ```

Steps:
- [ ] Write the failing test (emulator). Inject `FakeMoveProvider` + `makeFakeLabeler` via `__setPipelineDepsForTest` (so the real `@chessiant/engine/node` + `tutorLabelMistake` are never touched in tests). Drive the trigger via `firebase-functions-test` `wrap` (from the testkit harness) on a `Game` write. Cases: (1) NEW `Game` `status:'finished'` → `analysisJobDoc` created and reaches `complete`, `gameAnalysisDoc` written; (2) fires only on finished transition: an update that does NOT set status to `'finished'` (a field update on an already-finished game) → no re-run (`attempts` unchanged, job stays `complete`); (3) `uid`/`gameId` correctly extracted from wildcard params and passed to the pipeline; (4) delete event → no-op.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/analysis/__tests__/analysisOnGameFinalized.test.ts` — expect FAIL.
- [ ] Implement per §7.6.1 / §8.8: `onDocumentWritten({document:'users/{uid}/games/{gameId}',region:'us-central1',timeoutSeconds:540,concurrency:1,memory:'1GiB'}, handler)`. `const before=event.data?.before?.data()`, `const after=event.data?.after?.data()`; if no after (delete) return; fire only when `after.status==='finished' && before?.status!=='finished'`. `const uid=event.params.uid`, `const gameId=event.params.gameId`. `getPipelineDeps()` → prod `{engine:createEngine({preferred:'chess-api',allowFailover:true,chessApiCooldownMs:60000,failoverThreshold:1}),labeler:tutorLabelMistake}` (note: no `serverMode`/`stockfish-wasm` — the node entry is chess-api only, REM-D2; test override via `__setPipelineDepsForTest`). `await runAnalysisPipeline(uid,gameId,getPipelineDeps())`. Export `analysisOnGameFinalized` from `analysis/index.ts`.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): analysisOnGameFinalized Firestore trigger wires the pipeline (DEC-E)`.

---

### Task 14 — `analysisRerun` callable (emulator) — Phase 8b

**Files:**
- create `functions/src/analysis/analysisRerun.ts`
- modify `functions/src/analysis/index.ts` (add export)
- create test `functions/src/analysis/__tests__/analysisRerun.test.ts`

**Interfaces:**
- Consumes: `runAnalysisPipeline` + deps resolver (T12/T13); WS01 `AnalysisRerunRequest`/`AnalysisRerunResponse`/`AnalysisJobStatus`/`gameDoc`/`analysisJobDoc`; WS03 `callable`/`requireAuth`/`assertOwner`/`appError`/`db`/`Timestamp`; `@chessiant/testkit` harness + fakes.
- Produces:
  ```ts
  export const analysisRerun: CallableFunction; // name 'analysisRerun' (DEC-Q), bucket 'analysis.rerun'
  ```

Steps:
- [ ] Write the failing test (emulator). Inject fake deps via `__setPipelineDepsForTest`. Cases: (1) owner, finished game, job `failed` → resets to `queued`/runs pipeline, returns `{gameId,status}`, `attempts` reset to 0; (2) coalesce: job already `analyzing` → returns current status WITHOUT reset; (3) game not found → `NOT_FOUND`; (4) game `status!=='finished'` → `FAILED_PRECONDITION`; (5) another user's game → `PERMISSION_DENIED`; (6) unauthenticated → `UNAUTHENTICATED`.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/analysis/__tests__/analysisRerun.test.ts` — expect FAIL.
- [ ] Implement per §7.6.2 using `callable`: Zod `{gameId: z.string().min(1)}`. `callable({name:'analysisRerun',schema,bucket:'analysis.rerun',region:'us-central1',handler})`. Handler `(req,ctx)`: read `db.doc(gameDoc(ctx.uid,req.gameId))` → `NOT_FOUND` (`appError`) if absent; `assertOwner(ctx.uid,game.uid)`; require `game.status==='finished'` else `appError('FAILED_PRECONDITION',…)`. Read `analysisJobDoc`: if `status∈{queued,analyzing,labeling,profiling}` return `{gameId:req.gameId,status}` (coalesce). Else reset `{attempts:0,status:'queued',error:null,updatedAt:Timestamp.now()}` and `await runAnalysisPipeline(ctx.uid,req.gameId,getPipelineDeps())`. Re-read job, return `{gameId:req.gameId,status:job.status}`. Export.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): analysisRerun callable re-runs the pipeline (DEC-E)`.

---

### Task 15 — `analysisGet` callable (emulator) — Phase 8b

**Files:**
- create `functions/src/analysis/analysisGet.ts`
- modify `functions/src/analysis/index.ts` (add export)
- create test `functions/src/analysis/__tests__/analysisGet.test.ts`

**Interfaces:**
- Consumes: WS01 `AnalysisGetRequest`/`AnalysisGetResponse`/`GameAnalysis`/`AnalysisJobStatus` + `gameDoc`/`gameAnalysisDoc`/`analysisJobDoc`; WS03 `callable`/`requireAuth`/`assertOwner`/`appError`/`db`; `@chessiant/testkit` harness + `SAMPLE_GAME_ANALYSIS`.
- Produces:
  ```ts
  export const analysisGet: CallableFunction; // name 'analysisGet' (DEC-Q), bucket 'analysis.get'
  ```

Steps:
- [ ] Write the failing test (emulator). Seed using `SAMPLE_GAME_ANALYSIS` where useful. Cases: (1) completed game → `{analysis:<GameAnalysis>,status:'complete'}`; (2) job `analyzing`, no analysis doc → `{analysis:null,status:'analyzing'}`; (3) game exists but no job → `{analysis:null,status:'queued'}`; game absent → `NOT_FOUND`; (4) another user's game → `PERMISSION_DENIED`; (5) unauthenticated → `UNAUTHENTICATED`.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/analysis/__tests__/analysisGet.test.ts` — expect FAIL.
- [ ] Implement per §7.6.3 using `callable`: Zod `{gameId: z.string().min(1)}`. Handler `(req,ctx)`: read `gameDoc(ctx.uid,req.gameId)` → `NOT_FOUND` if game absent; `assertOwner(ctx.uid,game.uid)`. Read `analysisJobDoc` → `status` (default `'queued'` if absent). Read `gameAnalysisDoc` → `analysis` (null if absent). Return `{analysis: status==='complete'?analysis:null, status}` (analysis non-null only when `status==='complete'`). Export.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): analysisGet callable returns unified {analysis,status}`.

---

### Task 16 — `analysisRetrySweep` scheduled function: failed + stuck-non-terminal recovery (emulator) — Phase 8b

**Files:**
- create `functions/src/analysis/analysisRetrySweep.ts`
- modify `functions/src/analysis/index.ts` (add export)
- create test `functions/src/analysis/__tests__/analysisRetrySweep.test.ts`

**Reconciled scope (deps fix §13.3.5 vs §7.11.2):** WS08 builds ONE sweep that handles both the `failed`-job retry (§7.11.2, `attempts<RETRY_MAX_ATTEMPTS=5`) AND the dead-letter recovery of jobs stuck in any **non-terminal** state (`queued|analyzing|labeling|profiling`) for `> STUCK_JOB_MS` (10 min, §13.3.5). Cadence: every 5 minutes (the tighter §13.3.5 value, which also satisfies §7.11.2). Stuck jobs past the attempt cap are marked `failed` with an `error` reason rather than re-run.

**Index dependency (REM-A2 — WS02 change-request):** `runRetrySweepOnce` runs `db.collectionGroup('analysisJobs').where('status','==','failed').where('attempts','<',RETRY_MAX_ATTEMPTS)`, which needs a **COLLECTION_GROUP composite index `analysisJobs (status ASC, attempts ASC)`**. This index is NOT yet in PRD §4.15. Per REM-A2, WS08 files a **WS02 change-request at the Wave-2 boundary** for WS02 to add it to `firestore.indexes.json` — WS08 NEVER edits `firestore.indexes.json`. The emulator does not enforce composite indexes, so tests pass without it, but production deploy/query would FAILED_PRECONDITION without WS02's addition. Document the exact query (equality on `status`, inequality on `attempts`, collection-group scope) in the change-request so the field order matches.

**Interfaces:**
- Consumes: `runAnalysisPipeline` + deps resolver (T12/T13); `firebase-functions/v2/scheduler` `onSchedule`; constants `RETRY_MAX_ATTEMPTS`/`STUCK_JOB_MS`; WS03 `db`/`Timestamp`; `@chessiant/testkit` harness + fakes.
- Produces:
  ```ts
  export const analysisRetrySweep: CloudFunction;                              // every 5 min (§13.3.5/§7.11.2)
  export async function runRetrySweepOnce(deps: PipelineDeps, nowMs?: number): Promise<{ reenqueued: number; deadLettered: number }>; // testable core
  ```

Steps:
- [ ] Write the failing test (emulator). Seed: a `failed` job `attempts:2` (+ finished game), a `failed` job `attempts:5` (at cap), a `complete` job, a `analyzing` job whose `updatedAt` is 11 min ago `attempts:0` (stuck), a `analyzing` job whose `updatedAt` is 1 min ago (fresh). Call `runRetrySweepOnce({engine:FakeMoveProvider(),labeler:makeFakeLabeler()})`. Cases: (1) `failed attempts:2` job re-run, reaches `complete` (or `failed attempts:3`); (2) `failed attempts:5` untouched; (3) `complete` untouched; (4) stuck `analyzing` (11 min) re-run; (5) fresh `analyzing` (1 min) untouched; (6) returns `{reenqueued: >=2, deadLettered: >=0}`; (7) a stuck job already at the attempt cap is marked `failed` (deadLettered) with an `error` reason, not re-run.
- [ ] Run: `pnpm --filter @chessiant/functions test:emulator src/analysis/__tests__/analysisRetrySweep.test.ts` — expect FAIL.
- [ ] Implement per §7.6.1/§7.11.2/§13.3.5: `runRetrySweepOnce(deps,nowMs=Date.now())` — Query A: `db.collectionGroup('analysisJobs').where('status','==','failed').where('attempts','<',RETRY_MAX_ATTEMPTS).limit(50)`. Query B (stuck): for each non-terminal status, `db.collectionGroup('analysisJobs').where('status','==',s).where('updatedAt','<',Timestamp.fromMillis(nowMs-STUCK_JOB_MS)).limit(50)` (or one collection-group scan filtered in memory if a multi-status index is unavailable — document the chosen approach in the WS02 change-request). For each candidate derive `uid`/`gameId` from the doc path (`ref.parent.parent.id` = uid) and the doc's `gameId` field; if `attempts>=RETRY_MAX_ATTEMPTS` mark `{status:'failed',error:'dead-lettered: max attempts',updatedAt}` (deadLettered++); else `await runAnalysisPipeline(uid,gameId,deps)` (reenqueued++). Return counts. `analysisRetrySweep=onSchedule({schedule:'every 5 minutes',region:'us-central1',timeoutSeconds:540},()=>runRetrySweepOnce(getPipelineDeps()))`. Export.
- [ ] Run — expect PASS.
- [ ] Commit: `feat(analysis): analysisRetrySweep re-enqueues failed + recovers stuck non-terminal jobs (§13.3.5)`.

---

### Task 17 — Domain barrels + cross-plan exports + full-suite green — Phase 8b

**Files:**
- modify `functions/src/play/index.ts` (ensure `export { playPersistGame }`)
- modify `functions/src/analysis/index.ts` (ensure all 4 functions + cross-plan helpers re-exported)
- create test `functions/src/analysis/__tests__/index.test.ts`

**Interfaces:**
- Produces (the public WS08 surface that WS03's frozen aggregator re-exports, and that WS06/WS10 consume):
  ```ts
  // play/index.ts
  export { playPersistGame } from './playPersistGame';
  // analysis/index.ts — deployable functions (WS03 aggregator re-exports './analysis')
  export { analysisOnGameFinalized } from './analysisOnGameFinalized';
  export { analysisRerun } from './analysisRerun';
  export { analysisGet } from './analysisGet';
  export { analysisRetrySweep } from './analysisRetrySweep';
  // cross-plan helpers (NOT Cloud Functions — imported by path by WS06/WS10)
  export { applyProfileUpdateBatch, recomputeCalibration } from './profileBatch'; // WS10 (profiling) + WS06 (calibration) consume
  export { drillDelta } from './weakness';                                        // WS10 builds drill ConceptStrengthDelta with this
  export { seedFromSelfReport, seedFromPuzzles, buildCalibrationResult } from './calibration'; // WS06 calibration seeding (REM-E1)
  export type { ConceptStrengthDelta } from './labelMistakes';
  export type { ProfileUpdateBatch, RatingObservation } from './profileBatch';
  ```

Steps:
- [ ] Write the failing test: `import * as analysis from '../index'`; assert all four deployable function names are present and `typeof analysis.applyProfileUpdateBatch === 'function'`, `typeof analysis.drillDelta === 'function'`, `typeof analysis.recomputeCalibration === 'function'`, `typeof analysis.seedFromSelfReport === 'function'`.
- [ ] Run: `pnpm --filter @chessiant/functions test src/analysis/__tests__/index.test.ts` — expect FAIL (missing re-exports).
- [ ] Implement the barrels (REM-A1). Add a header comment in each `index.ts`: `// WS08 owns this barrel (REM-A1). WS03's frozen functions/src/index.ts re-exports it via 'export * from ./play' / './analysis'. NEVER edit functions/src/index.ts. WS06 imports {seedFromSelfReport, seedFromPuzzles, recomputeCalibration} and WS10 imports {applyProfileUpdateBatch, drillDelta, ConceptStrengthDelta} from 'functions/src/analysis' by explicit path.` Do NOT touch `functions/src/index.ts` — it already re-exports `./play` and `./analysis` (WS03 Wave-1 stub barrels, REM-A1).
- [ ] Run the FULL plan suite: `pnpm --filter @chessiant/functions test src/play src/analysis` (pure) + `pnpm --filter @chessiant/functions test:emulator src/play src/analysis` (emulator) + `pnpm -r typecheck` + `pnpm -r lint` — expect PASS.
- [ ] Commit: `feat(analysis): public barrels + cross-plan profile/calibration exports for WS06 + WS10`.

---

## Cross-plan seam summary (what WS08 produces for / consumes from others)

- **WS11 (Play/Analysis pages)** consumes `playPersistGame`, `analysisGet`, `analysisRerun` via the WS05 `ApiClient` (DEC-Q methods) and subscribes directly to `users/{uid}/analysisJobs/{gameId}` + `users/{uid}/gameAnalyses/{gameId}` (owner reads). WS11 derives SAN client-side from `AnalyzedMove.fenBefore`+`playedUci` (the persisted `AnalyzedMove` carries no `san`/`winPctDrop`/`phase`).
- **WS10 (Learning)** consumes `applyProfileUpdateBatch(batch)` and `drillDelta(...)` + the `ConceptStrengthDelta`/`ProfileUpdateBatch`/`RatingObservation` types (exported from `functions/src/analysis`) so `learningGradeMove` folds drill results into the SAME EWMA/profile transaction (deps fix — WS10 must NOT re-implement an EWMA). WS10 builds a `ProfileUpdateBatch` with `source:'drills'` deltas and NO `ratingObservation`.
- **WS06 (Auth & Account/Profile, REM-E1)** consumes `seedFromSelfReport`/`seedFromPuzzles`/`buildCalibrationResult`/`recomputeCalibration` from `functions/src/analysis`: `profileUpdateSettings`, on a `selfReportedRating` change, calls `recomputeCalibration({uid, selfReportedRating})`; the onboarding calibration-puzzle path calls `recomputeCalibration({uid, puzzleCalibration})`. WS08 owns the rating math; WS06 owns the callable that invokes it.
- **WS09 (Tutor)** provides `tutorLabelMistake` (the internal CHEAP-tier `LabelMistakeFn` seam) — landed as a typed stub at Wave-2 start (REM-C2). WS08 consumes it as the `LabelMistakeFn` TYPE from `@chessiant/shared` (injected) and imports the impl from the `functions/src/tutor` barrel only in production wiring.
- **WS04 (Engine)** provides `createEngine` from `@chessiant/engine/node` (chess-api REST only, REM-D2) consumed by the trigger/sweep deps resolver; WS08 reads only canonical `AnalyzeResult` fields and tolerates DEC-U extras; no WASM/Worker on the server path.
- **WS02 (Data layer, REM-A2)** receives a Wave-2-boundary change-request for the `analysisJobs (status ASC, attempts ASC)` COLLECTION_GROUP composite index that Task 16 needs; WS08 never edits `firestore.indexes.json`.
- **WS03** owns the frozen `functions/src/index.ts` aggregator that re-exports WS08's `./play` and `./analysis` barrels (REM-A1); WS08 never edits it.
- **`@chessiant/testkit` (WS01, REM-B2)** is the sole source of the emulator harness, `FakeMoveProvider`, `makeFakeLabeler`/`failingLabeler`, and all fixtures (`SAMPLE_FENS`/`SAMPLE_GAME`/`SAMPLE_GAME_ANALYSIS`/`SAMPLE_PLAYER_PROFILE`/`SEED_CONCEPTS`) used by every WS08 test; WS08 invents no fakes/fixtures/harness of its own.
