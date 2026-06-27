# WS12 — Frontend Pages — Learn, Drill, Review Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (Foundation — `@chessiant/shared` exports ALL canonical wire types/DTOs/enums: `SessionItem` incl. embedded `puzzle?: PuzzleServeDTO` per REM-C8, `PuzzleServeDTO`, `CurriculumItem` (now in `dto.ts` per REM-C9), `Concept`, `ConceptCard` (wire form incl. `cleanSolves`, REM-C6), `Lesson`/`LessonServeDTO`, `WorkedExample` with `caption` (REM-C9), `PlayerProfile`, `UserSettings`, `LessonLevel = 'beginner'|'intermediate'|'advanced'` (REM-C7), `ScaffoldLevel = 0|1|2|3`, `ErrorEnvelope`/`ErrorCode` = §7.2 verbatim with `RESOURCE_EXHAUSTED` (REM-C1), the `LessonStreamFrame` SSE union with the §7.2 `ErrorEnvelope` error frame (REM-C5), `SEED_CONCEPTS`; **and `@chessiant/testkit`** — the shared MSW handler factory, the deterministic puzzle fixture (REM-B2/REM-F2), and web-test helpers this plan imports rather than re-inventing). WS05 (Frontend Design System & Shell — phase (a) build/config/tokens/shell/routing/`ApiClient`(+SSE parser)/App-Check-init/analytics util + phase (b) the `src/ui` component library with its `@/ui` barrel per REM-F4/REM-G5; owns `ApiClientProvider` + `useApi()`, the Zustand store, TanStack Query hooks scaffold, board/character/gamify components, viewmodels, the CurriculumNode→CurriculumItem and getReviewQueue adapters, and router registration). WS10 (Learning & Scheduler Backend — implements `learningStartSession`/`learningGradeMove`/`learningGetCurriculum`/`learningGetConceptCards`/`learningGetReviewQueue`; this plan mocks them through the ApiClient). WS09 (LLM Tutor — implements `tutorStreamLesson`/`tutorGenerateLesson`/`tutorGradeCheck`/`tutorCoachDrill`; this plan mocks them). WS07 (Content — implements `contentGetPuzzles` as a **pure read** per REM-D1 / `contentGetConcepts`; this plan mocks them). Pages develop against the **real WS05 `ApiClient`** in app code (there is NO Wave-4 app-code wiring step — MSW is TEST-ONLY per the stress-test finding); unit tests use the `@chessiant/testkit` MSW handlers + a typed fake injected through `ApiClientProvider`. Live emulator-backed integration is exercised by WS14's hermetic e2e (REM-F3).

**Goal:** Build the React SPA pages for the Train surface — the Galaxy Map skill tree (`/learn`), Nova's streaming Lesson (`/learn/:conceptId`), the server-graded Drill (`/drill/:conceptId`), and the interleaved Review/Mission session (`/review`, MVP-folded into Train per DEC-W) — each composing WS05 design-system components and consuming the WS05 `ApiClient` 1:1 against the §7 callables by their canonical DEC-Q names.

**Architecture:** Each route is a screen folder under `apps/web/src/features/{learn,drill,review}/` following the canonical per-feature layout (REM-G5): `<X>Screen.tsx` (route entry, **default export** so WS05's `React.lazy` router can mount it), `hooks/`, `components/`, `viewmodels/`, `__tests__/`. Screens are thin controllers: they own a TanStack Query hook (server state) + Zustand selectors (ephemeral board/drill UI state from WS05's store), compose **presentational** WS05 components imported from the `@/ui`, `@/components/board`, `@/components/characters`, and `@/components/gamify` barrels, and call `ApiClient` methods via WS05's `useApi()` accessor. **chess.js is the only client legality authority; the server is absolute for puzzles, grading, FSRS, and mastery** — the client never receives `movesUci`, never sends `correct`, never does local solution checking (DEC-C/DEC-D/DEC-O). Pure DTO→view-model mappers live in `viewmodels/` and are unit-tested in isolation. All network is through the WS05 `ApiClient` interface, mocked in tests via a typed fake plus the `@chessiant/testkit` MSW handlers.

**Tech Stack:** React 18 + Vite 5 + TypeScript 5 (strict, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`); TanStack Query v5; Zustand v4; `react-chessboard` v5; `chess.js` v1; Framer Motion (`motion`); `react-markdown` + `remark-gfm`; `canvas-confetti`; Vitest + `@testing-library/react` + `@testing-library/user-event` + `@testing-library/jest-dom`; `@chessiant/shared` for all wire types; `@chessiant/testkit` for all shared web-test infra (MSW handlers + fixtures).

## Global Constraints

- **Stack pins (verbatim from CONTRACTS.md):** Node 20; pnpm; TypeScript 5 strict; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (`motion`); react-chessboard v5 (MIT); chess.js v1 (BSD-2); Vitest + Testing Library + Playwright; Firebase Emulator Suite for backend tests. License watch: avoid chessground (GPL); react-chessboard is MIT. (Stockfish GPL-3.0 notice + Licenses/About screen are WS04/WS13 concerns per REM-G4 — not this plan.)
- **Ownership row (this plan):** WS12 owns **only** `apps/web/src/features/learn/**`, `apps/web/src/features/drill/**`, `apps/web/src/features/review/**`. NEVER edit files outside these directories. Canonical wire symbols are ADDED to `@chessiant/shared` by WS01 and consumed via `@chessiant/shared` (REM-B1) — never re-declared here, never imported from another plan's source (REM-C2). Shared web-test infra (MSW handlers, puzzle fixture, harness) is owned by WS01 in `@chessiant/testkit` and imported from there (REM-B2) — this plan does NOT invent its own fakes/fixtures/harness. Reusable UI/board/character/gamify components, the `ApiClient` (+SSE parser), `ApiClientProvider`/`useApi()`, the Zustand store, query hooks, viewmodels, App Check init, the analytics util, the `CurriculumNode→CurriculumItem`/`getReviewQueue` adapters, and router registration are owned by WS05 — consume them, do not edit them. Backend callables are owned by WS07/WS09/WS10 and consumed only through the WS05 `ApiClient`.
- **Conventions:** Executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between). This plan is **internally phased** and splittable across two agents at the phase boundary below (REM-F4). Branch: `feat/ws12-learn-drill-review`; integrate to `main` after Wave 3. TDD: write failing test → run (fails) → minimal impl → run (passes) → commit. Conventional Commits. Frontend tests = Vitest + RTL with the `@chessiant/testkit` MSW handlers and a **typed fake `ApiClient`** injected via `ApiClientProvider`; never call live LLM/engine/Functions in unit tests.
- **Internal phasing (REM-F4):** **Phase A — Learn (Tasks 1–9):** test infra wiring, galaxy view-model + data hook, Galaxy Map screen, lesson SSE + stepper + comprehension + Lesson screen. **Phase B — Drill + Review (Tasks 10–19):** drill view-model, drill controller, drill components + screen, session view-model + runner + Review screen, barrels + full-suite verification. Phase A and Phase B share only `@chessiant/shared`, `@chessiant/testkit`, and WS05; Phase B's drill controller is reused by Review. Each task is independently committable; the hand-off interface is the `@chessiant/testkit` MSW handler set + the `useApi()` accessor.
- **Contract invariants (DEC + REM):** ApiClient maps 1:1 to §7 endpoints by DEC-Q names. The client never receives `movesUci` (DEC-C), never sends `correct`, never writes `fsrs`/`ConceptCard`/`DrillAttempt`/`PlayerProfile`/`seenPuzzles`/`reviewLogs` (DEC-D/DEC-O). Drill grading is server-authoritative via `learningGradeMove`; its response carries `cardState?: ConceptCard` in **wire form** (Timestamps as ISO strings, `fsrsSerialized`, inline mastery fields incl. `cleanSolves`) — there is **no** `ConceptCardState` type and no `ConceptCard.state` mapped to FSRS state names; `ConceptCard.state` is the canonical `MasteryState = 'learning'|'reviewing'|'mastered'` (REM-C6, deps findings). FSRS-due cards fold into the Learn session; no standalone Review nav in MVP (DEC-W); `learningGetReviewQueue`/`getReviewQueue` is **Phase-2** and not on the MVP path (deps finding). The unified `learningStartSession` request is `{ clientRequestId, maxItems, mode?: 'mission'|'concept', conceptId? }` (deps finding — `clientRequestId` and `maxItems` required, `mode`/`conceptId` added for the single-concept drill flow). `SessionItem` shape is DEC-X **and embeds the served drill puzzle as `puzzle?: PuzzleServeDTO`** so the client needs no extra round-trip for session drills (REM-C8). The `'unclassified'` sentinel is never drilled and is excluded from weakness UI (DEC-G). Lesson body streams via SSE `tutorStreamLesson` with callable `tutorGenerateLesson` fallback; the SSE `error` frame is the §7.2 `ErrorEnvelope` (REM-C5); the SSE wire format (event-field discriminator vs inline `type`) and its parsing are **owned by the WS05 `ApiClient`** — this plan consumes `streamLesson(req, handlers)` with `onDelta`/`onFinal`/`onError` callbacks and never parses raw SSE; `referenceAnswer` is never sent to the client (DEC-R). **`LessonLevel` is the string union `'beginner'|'intermediate'|'advanced'`** (the `lessons/{conceptId__level}` cache-key token, REM-C7); the numeric `0|1|2|3` axis is the **separate** `ScaffoldLevel` — never conflate the two (the frontend sends the string union, never `level: 0`). Drill wrong-move coaching uses **`tutorCoachDrill`** (cheap tier, `{conceptId, puzzleId, lineUci, coachTone}` → `{message}`); the analysis-debrief `tutorCoachMistake({gameId, ply})` belongs to WS11, NOT this plan (stress-test split). `tutorGradeCheck` request field is **`userAnswer`** and the ApiClient maps the backend `verdict` (`correct`→`pass:true`) to `{pass, feedback}` (deps finding). `ErrorCode` uses `RESOURCE_EXHAUSTED` (not `RATE_LIMITED`) per §7.2 (REM-C1, followability finding). i18n is deferred — copy is English-only; `coachTone` is passed to the tutor, `locale` is not (REM-G1). Cosmic-alien theme (Nova, galaxy map, planets, liberating, Stardust, comet) is presentational only (DEC-THEME); character art is WS05 placeholder SVGs behind a stable component API (REM-G3).
- **Analytics (REM-E3):** at the named §14.5 events this plan emits via WS05's `analytics.logEvent()` thin util: `lesson_started` (LessonScreen mount), `lesson_completed` (comprehension pass → Begin training), `drill_graded` (each `learningGradeMove` result), `session_started` (ReviewSessionScreen mount with item count), `session_completed` (SessionSummary). No third-party analytics; the sink is WS14's `opsLogEvent`.
- **Definition of Done (whole app):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green (WS14, hermetic per REM-F3). For this plan specifically: every screen renders all documented states (loading/ready/empty/error) against the typed fake + testkit MSW handlers, and every drill/lesson/session flow obeys the server-authoritative invariants above.

---

## Architecture & Conventions for this plan

**Consumed from WS05 (do not redefine — import):**

```ts
// WS05 ApiClient (apps/web/src/api/apiClient.ts) — the subset this plan calls.
// Signatures are reconciled to the WS01 DTOs (REM-C*, stress-test deps findings):
//  - getCurriculum() returns CurriculumItem[] (WS05 ApiClient adapts the backend {nodes:CurriculumNode[]}
//    envelope → the shared CurriculumItem[] wire type; this plan consumes CurriculumItem only).
//  - getPuzzles() returns PuzzleServeDTO[] (ApiClient unwraps the {puzzles} envelope).
//  - startSession() takes the unified DEC-X request {clientRequestId, maxItems, mode?, conceptId?}.
//  - gradeMove() returns cardState?: ConceptCard (wire form) — there is NO ConceptCardState.
//  - getLesson()/streamLesson()/gradeComprehension() take level: LessonLevel (string union).
//  - gradeComprehension() returns {pass, feedback} (ApiClient maps the backend verdict→pass).
//  - getReviewQueue() is Phase-2 (not on the MVP path); the ApiClient adapts {entries,...}→SessionItem[].
import type {
  Concept, CurriculumItem, ConceptCard, SessionItem, PuzzleServeDTO,
  PlayerProfile, Lesson, LessonServeDTO, LessonLevel, UserSettings, ErrorCode,
  WorkedExample,
} from '@chessiant/shared';

interface ApiClient {
  getConcepts(): Promise<Concept[]>;                                  // -> contentGetConcepts
  getCurriculum(): Promise<CurriculumItem[]>;                         // -> learningGetCurriculum (ApiClient-adapted from {nodes})
  getConceptCards(): Promise<ConceptCard[]>;                          // -> learningGetConceptCards
  startSession(req: { clientRequestId: string; maxItems: number; mode?: 'mission'|'concept'; conceptId?: string }):
    Promise<SessionItem[]>;                                           // -> learningStartSession (SessionItem embeds puzzle, REM-C8)
  getReviewQueue(): Promise<SessionItem[]>;                           // -> learningGetReviewQueue (Phase-2; ApiClient-adapted)
  getProfile(): Promise<PlayerProfile>;                               // -> profileGet
  getPuzzles(req: { conceptId: string; ratingBand: string; excludePuzzleIds: string[]; limit: number }):
    Promise<PuzzleServeDTO[]>;                                        // -> contentGetPuzzles (pure read, NO movesUci, REM-D1)
  gradeMove(req: { conceptId: string; puzzleId: string; lineUci: string[]; hintsUsed: number; msToSolve?: number }):
    Promise<{ status: 'continue'|'solved'|'wrong'; expectedReplyUci?: string; cardState?: ConceptCard; mastered?: boolean }>;
  getLesson(req: { conceptId: string; level: LessonLevel }): Promise<LessonServeDTO>;   // sans referenceAnswer (DEC-R)
  streamLesson(req: { conceptId: string; level: LessonLevel; coachTone: UserSettings['coachTone'] },
               handlers: LessonStreamHandlers): { abort(): void };               // SSE (DEC-R; ApiClient parses frames)
  gradeComprehension(req: { conceptId: string; level: LessonLevel; userAnswer: string }):
    Promise<{ pass: boolean; feedback: string }>;                    // -> tutorGradeCheck (ApiClient maps verdict→pass)
  coachDrill(req: { conceptId: string; puzzleId: string; lineUci: string[]; coachTone: UserSettings['coachTone'] }):
    Promise<{ message: string }>;                                    // -> tutorCoachDrill (cheap-tier drill hint)
}
interface LessonStreamHandlers {
  onDelta(text: string): void;
  onFinal(lesson: { examples: WorkedExample[]; checkQuestion: string }): void;   // WorkedExample = {fen, movesUci, caption} (REM-C9)
  onError(e: ErrorEnvelope): void;                                               // §7.2 envelope (REM-C5)
}
class ApiError extends Error {
  constructor(public code: ErrorCode, public status: number, message: string,
              public requestId: string, public retryable: boolean,
              public field?: string, public reason?: string, public retryAfterMs?: number);
}
```

```ts
// WS01 @chessiant/shared canonical types this plan consumes (REM-B1; never re-declared here):
type LessonLevel = 'beginner' | 'intermediate' | 'advanced';   // REM-C7 (cache-key token)
type ScaffoldLevel = 0 | 1 | 2 | 3;                            // REM-C7 (separate axis)
type MasteryState = 'learning' | 'reviewing' | 'mastered';     // canonical ConceptCard.state (REM-C6; NOT ts-fsrs names)
type ErrorCode =
  | 'UNAUTHENTICATED' | 'PERMISSION_DENIED' | 'INVALID_ARGUMENT' | 'NOT_FOUND'
  | 'ALREADY_EXISTS' | 'FAILED_PRECONDITION' | 'RESOURCE_EXHAUSTED'
  | 'DEADLINE_EXCEEDED' | 'UNAVAILABLE' | 'INTERNAL';          // §7.2 verbatim, RESOURCE_EXHAUSTED (REM-C1)
interface ErrorEnvelope { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string; }
type SessionItem = {                                            // DEC-X + REM-C8
  conceptId: string; kind: 'lesson' | 'drill'; puzzleId?: string;
  puzzle?: PuzzleServeDTO;                                      // embedded served drill puzzle (REM-C8)
  servedRating: number; ratingBand: string; scaffoldLevel: ScaffoldLevel;
  hintsAllowed: boolean; isTeachFirst: boolean; source: 'due' | 'weak' | 'curriculum';
};
type PuzzleServeDTO = { puzzleId: string; fen: string; sideToMove: 'w' | 'b'; ratingBand: string; themes: string[] };  // NO movesUci (DEC-C)
type Concept = { id: string; name: string; category: 'tactic' | 'endgame' | 'strategy' | 'opening'; lichessThemes: string[]; prerequisiteIds: string[]; baseDifficulty: number; active: boolean };
type CurriculumItem = { concept: Concept; status: 'locked' | 'not_started' | 'learning' | 'liberated'; weaknessScore: number | null; dueCount: number; prerequisitesMet: boolean };  // REM-C9: now in @chessiant/shared dto.ts
type WorkedExample = { fen: string; movesUci: string[]; caption: string };   // REM-C9
type ConceptCard = { conceptId: string; state: MasteryState; qualifyingCount: number; distinctQualifyingDays: number; mastered: boolean; masteredAt?: string; fsrsSerialized: string; lastGrade?: number; cleanSolves: number };  // REM-C6 wire form (incl. cleanSolves)
type LessonServeDTO = { conceptId: string; level: LessonLevel; bodyMarkdown: string; examples: WorkedExample[]; checkQuestion: string };  // Lesson minus referenceAnswer (DEC-R)
```

**Consumed WS05 components (import from the WS05 barrels):** from `@/ui` — `Button`, `Card`, `ProgressRing`, `Skeleton`, `EmptyState`, `StarBurst`, `DailyGoalRing` (and `pushToast` via the store); from `@/components/board` — `ChessBoardView`, `HintCard`; from `@/components/characters` — `CoachBubble`, `Nova` (with `mood`); from `@/components/gamify` — `GalaxyMap`, `PlanetNode`, `ConceptChip`. **Consumed WS05 store:** `useStore` Zustand selectors — `position`, `orientation`, `resetBoard`, `setPosition`, `hintLevel`, `setHintLevel`, `stepperIndex`, `setStepperIndex`, `pushToast`. **Consumed WS05 lib:** `useApi()` + `ApiClientProvider` (`@/api`), `analytics.logEvent()` (`@/api/analytics`), `useProfileSettings()` (`@/api/useSettings`), `useProfile()` (`@/api/useProfile`).

> **WS05 accessor names are canonical (stress-test followability, deps finding):** the ApiClient accessor hook is **`useApi()`** and the provider is **`ApiClientProvider`**, both exported from **`@/api`** (NOT `useApiClient`/`@/lib/apiClientContext`). This plan imports those exact names. The screen export style is **default export** so WS05's `React.lazy(() => import('@/features/<area>/<Screen>'))` router mounts them directly.

**Test infra convention (used by every task, REM-B2):** shared web-test infrastructure comes from `@chessiant/testkit`: `makeMswServer(handlers?)` (MSW node server pre-wired with DEC-Q handlers typed against `@chessiant/shared`), the deterministic **puzzle fixture** (`SAMPLE_PUZZLES`, `puzzleServeFixture`), `SAMPLE_SESSION_ITEMS`, and `SAMPLE_CONCEPTS`. On top of that, this plan adds a thin **typed fake `ApiClient`** + a `renderWithProviders` helper (Task 1) that injects the fake through WS05's `ApiClientProvider`; tests that need network-level interception extend the testkit MSW handlers per-test. Each test wraps render in a fresh `QueryClient` with `retry:false`. The typed fake is created at `apps/web/src/features/learn/__tests__/fakeApiClient.ts` and imported by drill/review tests via relative path (it is a test double over WS05's `ApiClient` interface, not a reinvented harness — the harness/fixtures come from `@chessiant/testkit`).

## File Structure

Every file below is inside this plan's three owned directories.

```
apps/web/src/features/
  learn/
    GalaxyMapScreen.tsx              // /learn — galaxy skill tree + "Start today's mission" (default export)
    LessonScreen.tsx                 // /learn/:conceptId — Nova streaming lesson + check (default export)
    components/
      WorkedExampleStepper.tsx       // board steps through example movesUci with captions
      ComprehensionCheck.tsx         // checkQuestion + answer box -> gradeComprehension
      LessonBody.tsx                 // streamed markdown into CoachBubble
      DueMissionButton.tsx           // "Start today's mission (N due)" -> startSession
    hooks/
      useGalaxyData.ts               // composes getCurriculum + getConceptCards
      useLessonStream.ts             // SSE streamLesson with getLesson fallback (DEC-R)
    viewmodels/
      galaxyVM.ts                    // toPlanetNodes(curriculum, cards): PlanetNodeVM[]
    __tests__/
      fakeApiClient.ts               // typed ApiClient fake (test double; harness from @chessiant/testkit)
      renderWithProviders.tsx        // RTL helper: QueryClient + ApiClientProvider(injected fake)
      galaxyVM.test.ts
      useGalaxyData.test.tsx
      GalaxyMapScreen.test.tsx
      DueMissionButton.test.tsx
      useLessonStream.test.tsx
      WorkedExampleStepper.test.tsx
      ComprehensionCheck.test.tsx
      LessonScreen.test.tsx
    index.ts                         // barrel for WS05 router
  drill/
    DrillScreen.tsx                  // /drill/:conceptId — server-graded scaffolded drill (default export)
    components/
      DrillProgress.tsx              // solved/attempted + band + scaffold
      FeedbackPanel.tsx              // Nova cheer (correct) / coach (wrong via coachDrill)
      DrillHints.tsx                 // progressive hint reveal -> hintsUsed
      NextPuzzleButton.tsx
    hooks/
      useDrillController.ts          // owns puzzle loop + gradeMove; chess.js legality only
    viewmodels/
      drillVM.ts                     // scaffoldToHintPolicy, ratingBandFromServed helpers
    __tests__/
      drillVM.test.ts
      useDrillController.test.tsx
      DrillScreen.test.tsx
      DrillHints.test.tsx
      FeedbackPanel.test.tsx
    index.ts                         // barrel for WS05 router
  review/
    ReviewSessionScreen.tsx          // /review (Phase-2 route) + Mission runner (MVP-folded) (default export)
    hooks/
      useSessionRunner.ts            // walks SessionItem[]; routes lesson->drill; tallies
    components/
      SessionSummary.tsx             // end-of-session Stardust + planets liberated
      SessionItemBadge.tsx           // source: due/weak/curriculum chip
    viewmodels/
      sessionVM.ts                   // session progress + summary view-model
    __tests__/
      sessionVM.test.ts
      useSessionRunner.test.tsx
      ReviewSessionScreen.test.tsx
      SessionSummary.test.tsx
    index.ts                         // barrel for WS05 router
```

> **Router note:** the routes `/learn`, `/learn/:conceptId`, `/drill/:conceptId`, `/review` are registered in WS05's `router.tsx` (WS05 owns routing per §5.2). WS05 lazy-imports these screen components by path, relying on their **default exports** and the per-feature barrels in Task 19. This plan does **not** edit `router.tsx`; it only exports the screen components from the paths WS05 expects. (The four import paths match the File Structure above.)

---

## Task 1: Test infrastructure — typed fake ApiClient + render helper (over @chessiant/testkit)

**Files:**
- Create: `apps/web/src/features/learn/__tests__/fakeApiClient.ts`
- Create: `apps/web/src/features/learn/__tests__/renderWithProviders.tsx`
- Test: `apps/web/src/features/learn/__tests__/fakeApiClient.test.ts`

**Interfaces:**
- Consumes: WS05 `ApiClient` interface, `ApiError` (`@/api/apiClient`); WS05 `ApiClientProvider` + `useApi` (`@/api`); WS01 `@chessiant/shared` types; `@chessiant/testkit` (`SAMPLE_PUZZLES`/`puzzleServeFixture` available for tests that need realistic puzzle data — the fake's defaults stay minimal).
- Produces:
  - `makeFakeApiClient(overrides?: Partial<ApiClient>): ApiClient & { calls: Record<string, unknown[][]> }` — every method is a recorded stub returning a sensible default; `overrides` replaces any method. Defaults match the reconciled signatures (e.g. `getPuzzles` returns `[]`, `gradeMove` returns `{ status: 'solved' }`, `coachDrill` returns `{ message: 'try again' }`).
  - `renderWithProviders(ui: React.ReactElement, opts?: { client?: ApiClient; route?: string; path?: string }): RenderResult & { client: ApiClient }` — wraps in fresh `QueryClient({defaultOptions:{queries:{retry:false},mutations:{retry:false}}})`, WS05 `ApiClientProvider`, and a `MemoryRouter` at `route` matching `path`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/features/learn/__tests__/fakeApiClient.test.ts
import { describe, it, expect } from 'vitest';
import { makeFakeApiClient } from './fakeApiClient';

describe('makeFakeApiClient', () => {
  it('records calls and returns defaults', async () => {
    const client = makeFakeApiClient();
    const cards = await client.getConceptCards();
    expect(cards).toEqual([]);
    expect(client.calls.getConceptCards).toEqual([[]]);
  });

  it('honors overrides', async () => {
    const client = makeFakeApiClient({ getCurriculum: async () => [] });
    await client.getCurriculum();
    expect(client.calls.getCurriculum.length).toBe(1);
  });

  it('gradeMove default returns solved with no movesUci leak', async () => {
    const client = makeFakeApiClient();
    const res = await client.gradeMove({ conceptId: 'fork', puzzleId: 'p1', lineUci: ['e2e4'], hintsUsed: 0 });
    expect(res.status).toBe('solved');
    expect(res).not.toHaveProperty('movesUci');
  });

  it('coachDrill default returns a message', async () => {
    const client = makeFakeApiClient();
    const res = await client.coachDrill({ conceptId: 'fork', puzzleId: 'p1', lineUci: ['a2a3'], coachTone: 'concise' });
    expect(res.message).toBeTypeOf('string');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/fakeApiClient.test.ts`
Expected: FAIL with "Cannot find module './fakeApiClient'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/learn/__tests__/fakeApiClient.ts
import type { ApiClient } from '@/api/apiClient';
import type { PlayerProfile, LessonServeDTO } from '@chessiant/shared';

type Recorder = Record<string, unknown[][]>;

export function makeFakeApiClient(overrides: Partial<ApiClient> = {}): ApiClient & { calls: Recorder } {
  const calls: Recorder = {};
  const rec = <A extends unknown[], R>(name: string, fn: (...a: A) => R) =>
    (...args: A): R => { (calls[name] ??= []).push(args); return fn(...args); };

  const base: ApiClient = {
    getConcepts: rec('getConcepts', async () => []),
    getCurriculum: rec('getCurriculum', async () => []),
    getConceptCards: rec('getConceptCards', async () => []),
    startSession: rec('startSession', async () => []),
    getReviewQueue: rec('getReviewQueue', async () => []),
    getProfile: rec('getProfile', async () => ({}) as PlayerProfile),
    getPuzzles: rec('getPuzzles', async () => []),
    gradeMove: rec('gradeMove', async () => ({ status: 'solved' as const })),
    getLesson: rec('getLesson', async () => ({}) as LessonServeDTO),
    streamLesson: rec('streamLesson', () => ({ abort() {} })),
    gradeComprehension: rec('gradeComprehension', async () => ({ pass: true, feedback: 'ok' })),
    coachDrill: rec('coachDrill', async () => ({ message: 'try again' })),
  } as unknown as ApiClient;

  const wrapped: Partial<ApiClient> = {};
  for (const k of Object.keys(overrides) as (keyof ApiClient)[]) {
    const fn = overrides[k] as (...a: unknown[]) => unknown;
    (wrapped as Record<string, unknown>)[k] = rec(String(k), fn);
  }
  return Object.assign({}, base, wrapped, { calls });
}
```

```tsx
// apps/web/src/features/learn/__tests__/renderWithProviders.tsx
import { render, type RenderResult } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { ApiClientProvider } from '@/api';
import type { ApiClient } from '@/api/apiClient';
import { makeFakeApiClient } from './fakeApiClient';

export function renderWithProviders(
  ui: React.ReactElement,
  opts: { client?: ApiClient; route?: string; path?: string } = {},
): RenderResult & { client: ApiClient } {
  const client = opts.client ?? makeFakeApiClient();
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  const path = opts.path ?? '*';
  const result = render(
    <QueryClientProvider client={qc}>
      <ApiClientProvider client={client}>
        <MemoryRouter initialEntries={[opts.route ?? '/']}>
          <Routes><Route path={path} element={ui} /></Routes>
        </MemoryRouter>
      </ApiClientProvider>
    </QueryClientProvider>,
  );
  return Object.assign(result, { client });
}
```

> Note: WS05's `ApiClientProvider` accepts a `client` prop for test injection and exposes it through `useApi()` (canonical names per the deps finding — `useApi`/`ApiClientProvider` from `@/api`). If WS05's prop name differs at integration, adjust this one helper file only.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/fakeApiClient.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/__tests__/fakeApiClient.ts apps/web/src/features/learn/__tests__/renderWithProviders.tsx apps/web/src/features/learn/__tests__/fakeApiClient.test.ts
git commit -m "test(ws12): typed fake ApiClient + render-with-providers over @chessiant/testkit"
```

---

## Task 2: Galaxy view-model — `toPlanetNodes`

**Files:**
- Create: `apps/web/src/features/learn/viewmodels/galaxyVM.ts`
- Test: `apps/web/src/features/learn/__tests__/galaxyVM.test.ts`

**Interfaces:**
- Consumes: `CurriculumItem`, `Concept`, `ConceptCard` (all from `@chessiant/shared` — REM-C9 moved `CurriculumItem` into shared `dto.ts`).
- Produces:
  - `type PlanetNodeVM = { conceptId: string; name: string; category: Concept['category']; status: 'locked'|'unlocked'|'learning'|'liberated'; masteryRatio: number; isWeak: boolean; dueCount: number; prerequisiteIds: string[] }`
  - `function toPlanetNodes(curriculum: CurriculumItem[], cards: ConceptCard[]): PlanetNodeVM[]` — joins curriculum status to mastery ratio; maps `'not_started'`→`'unlocked'`; `'liberated'` from `CurriculumItem.status`; `isWeak = weaknessScore != null && weaknessScore >= 0.5` AND not `'unclassified'` (DEC-G); `masteryRatio = min(1, card.qualifyingCount/5)` (K=5, §12.5) or 0 if no card.
  - `function totalDueCount(curriculum: CurriculumItem[]): number` — sum of `dueCount`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/features/learn/__tests__/galaxyVM.test.ts
import { describe, it, expect } from 'vitest';
import { toPlanetNodes, totalDueCount } from '../viewmodels/galaxyVM';
import type { CurriculumItem, ConceptCard } from '@chessiant/shared';

const concept = (id: string, prereq: string[] = []) =>
  ({ id, name: id, category: 'tactic', lichessThemes: [id], prerequisiteIds: prereq, baseDifficulty: 1, active: true }) as const;

const ci = (over: Partial<CurriculumItem> & { conceptId: string }): CurriculumItem => ({
  concept: concept(over.conceptId, over.concept?.prerequisiteIds),
  status: over.status ?? 'not_started',
  weaknessScore: over.weaknessScore ?? null,
  dueCount: over.dueCount ?? 0,
  prerequisitesMet: over.prerequisitesMet ?? true,
});

const card = (conceptId: string, qualifyingCount: number): ConceptCard =>
  ({ conceptId, state: 'learning', qualifyingCount, distinctQualifyingDays: 0, mastered: false, fsrsSerialized: '{}', cleanSolves: qualifyingCount } as ConceptCard);

describe('toPlanetNodes', () => {
  it('maps not_started to unlocked and computes mastery ratio', () => {
    const nodes = toPlanetNodes([ci({ conceptId: 'fork', status: 'learning' })], [card('fork', 2)]);
    expect(nodes[0]!.status).toBe('learning');
    expect(nodes[0]!.masteryRatio).toBeCloseTo(0.4);
  });

  it('flags weak concepts but never the unclassified sentinel', () => {
    const nodes = toPlanetNodes(
      [
        ci({ conceptId: 'pin', status: 'not_started', weaknessScore: 0.8 }),
        ci({ conceptId: 'unclassified', weaknessScore: 0.9 }),
      ],
      [],
    );
    expect(nodes.find((n) => n.conceptId === 'pin')!.isWeak).toBe(true);
    expect(nodes.find((n) => n.conceptId === 'unclassified')!.isWeak).toBe(false);
  });

  it('maps liberated and locked statuses through', () => {
    const nodes = toPlanetNodes(
      [ci({ conceptId: 'a', status: 'liberated' }), ci({ conceptId: 'b', status: 'locked' })],
      [],
    );
    expect(nodes[0]!.status).toBe('liberated');
    expect(nodes[1]!.status).toBe('locked');
  });

  it('totalDueCount sums dueCount', () => {
    expect(totalDueCount([ci({ conceptId: 'a', dueCount: 2 }), ci({ conceptId: 'b', dueCount: 1 })])).toBe(3);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/galaxyVM.test.ts`
Expected: FAIL with "Cannot find module '../viewmodels/galaxyVM'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/learn/viewmodels/galaxyVM.ts
import type { CurriculumItem, Concept, ConceptCard } from '@chessiant/shared';

const K_MASTERY = 5; // §12.5 K
const WEAK_THRESHOLD = 0.5;
const SENTINEL = 'unclassified'; // DEC-G

export interface PlanetNodeVM {
  conceptId: string;
  name: string;
  category: Concept['category'];
  status: 'locked' | 'unlocked' | 'learning' | 'liberated';
  masteryRatio: number;
  isWeak: boolean;
  dueCount: number;
  prerequisiteIds: string[];
}

function statusOf(s: CurriculumItem['status']): PlanetNodeVM['status'] {
  return s === 'not_started' ? 'unlocked' : s; // 'locked'|'learning'|'liberated' pass through
}

export function toPlanetNodes(curriculum: CurriculumItem[], cards: ConceptCard[]): PlanetNodeVM[] {
  const byId = new Map(cards.map((c) => [c.conceptId, c]));
  return curriculum.map((item) => {
    const cardEntry = byId.get(item.concept.id);
    const qualifying = cardEntry?.qualifyingCount ?? 0;
    const isSentinel = item.concept.id === SENTINEL;
    return {
      conceptId: item.concept.id,
      name: item.concept.name,
      category: item.concept.category,
      status: statusOf(item.status),
      masteryRatio: Math.min(1, qualifying / K_MASTERY),
      isWeak: !isSentinel && item.weaknessScore != null && item.weaknessScore >= WEAK_THRESHOLD,
      dueCount: item.dueCount,
      prerequisiteIds: item.concept.prerequisiteIds,
    };
  });
}

export function totalDueCount(curriculum: CurriculumItem[]): number {
  return curriculum.reduce((sum, c) => sum + c.dueCount, 0);
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/galaxyVM.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/viewmodels/galaxyVM.ts apps/web/src/features/learn/__tests__/galaxyVM.test.ts
git commit -m "feat(ws12): galaxy planet view-model with weakness + mastery mapping"
```

---

## Task 3: `useGalaxyData` hook — compose curriculum + cards

**Files:**
- Create: `apps/web/src/features/learn/hooks/useGalaxyData.ts`
- Test: `apps/web/src/features/learn/__tests__/useGalaxyData.test.tsx`

**Interfaces:**
- Consumes: WS05 `useApi()` (`@/api`); TanStack `useQuery`; `toPlanetNodes`, `totalDueCount`, `PlanetNodeVM` (Task 2). The ApiClient's `getCurriculum()` already returns the shared `CurriculumItem[]` (it adapts the backend `{nodes}` envelope), so this hook consumes `CurriculumItem[]` directly — no envelope handling here (the adaptation is WS05's, per the deps finding).
- Produces:
  - `function useGalaxyData(): { nodes: PlanetNodeVM[]; dueCount: number; isLoading: boolean; isError: boolean; refetch(): void }` — issues query keys `['curriculum']` and `['cards']`, composes via `toPlanetNodes`. `isLoading` true until both resolve. `staleTime`: curriculum 5min (`300_000`), cards 60s (`60_000`) per §5.12.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/useGalaxyData.test.tsx
import { describe, it, expect } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientProvider } from '@/api';
import { makeFakeApiClient } from './fakeApiClient';
import { useGalaxyData } from '../hooks/useGalaxyData';
import type { CurriculumItem, ConceptCard } from '@chessiant/shared';

const wrap = (client: ReturnType<typeof makeFakeApiClient>) => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={qc}><ApiClientProvider client={client}>{children}</ApiClientProvider></QueryClientProvider>
  );
};

const curr: CurriculumItem[] = [
  { concept: { id: 'fork', name: 'Forks', category: 'tactic', lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 2, active: true },
    status: 'learning', weaknessScore: 0.6, dueCount: 2, prerequisitesMet: true },
];
const cards: ConceptCard[] = [
  { conceptId: 'fork', state: 'learning', qualifyingCount: 1, distinctQualifyingDays: 0, mastered: false, fsrsSerialized: '{}', cleanSolves: 1 } as ConceptCard,
];

describe('useGalaxyData', () => {
  it('composes nodes and sums due count', async () => {
    const client = makeFakeApiClient({ getCurriculum: async () => curr, getConceptCards: async () => cards });
    const { result } = renderHook(() => useGalaxyData(), { wrapper: wrap(client) });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.nodes).toHaveLength(1);
    expect(result.current.nodes[0]!.isWeak).toBe(true);
    expect(result.current.dueCount).toBe(2);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/useGalaxyData.test.tsx`
Expected: FAIL with "Cannot find module '../hooks/useGalaxyData'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/learn/hooks/useGalaxyData.ts
import { useQuery } from '@tanstack/react-query';
import { useApi } from '@/api';
import { toPlanetNodes, totalDueCount, type PlanetNodeVM } from '../viewmodels/galaxyVM';

export function useGalaxyData(): {
  nodes: PlanetNodeVM[]; dueCount: number; isLoading: boolean; isError: boolean; refetch: () => void;
} {
  const api = useApi();
  const curriculum = useQuery({ queryKey: ['curriculum'], queryFn: () => api.getCurriculum(), staleTime: 300_000 });
  const cards = useQuery({ queryKey: ['cards'], queryFn: () => api.getConceptCards(), staleTime: 60_000 });

  const isLoading = curriculum.isLoading || cards.isLoading;
  const isError = curriculum.isError || cards.isError;
  const nodes = (!isLoading && !isError && curriculum.data) ? toPlanetNodes(curriculum.data, cards.data ?? []) : [];
  const dueCount = curriculum.data ? totalDueCount(curriculum.data) : 0;

  return {
    nodes, dueCount, isLoading, isError,
    refetch: () => { void curriculum.refetch(); void cards.refetch(); },
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/useGalaxyData.test.tsx`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/hooks/useGalaxyData.ts apps/web/src/features/learn/__tests__/useGalaxyData.test.tsx
git commit -m "feat(ws12): useGalaxyData composes curriculum + concept cards"
```

---

## Task 4: `DueMissionButton` — "Start today's mission"

**Files:**
- Create: `apps/web/src/features/learn/components/DueMissionButton.tsx`
- Test: `apps/web/src/features/learn/__tests__/DueMissionButton.test.tsx`

**Interfaces:**
- Consumes: WS05 `Button` (`@/ui`); `useNavigate` (react-router); WS05 `useApi` (`@/api`); WS05 `useStore` (`@/store`) for `pushToast`; `useMutation` (TanStack); `crypto.randomUUID()` for `clientRequestId`.
- Produces: `function DueMissionButton(props: { dueCount: number }): JSX.Element` — renders `Button` labelled `Start today's mission ({dueCount} due)` (omits the count parenthetical when `dueCount === 0`, label `Start today's mission`); on click calls `api.startSession({ clientRequestId: crypto.randomUUID(), maxItems: 12, mode: 'mission' })` (the unified DEC-X request — `clientRequestId` + `maxItems` required per the deps finding), then navigates to `/review` (the MVP-folded Mission runner, DEC-W). Shows `loading` on the button while the mutation is in flight; on error pushes a danger `Toast` via `useStore.getState().pushToast`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/DueMissionButton.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from './renderWithProviders';
import { makeFakeApiClient } from './fakeApiClient';
import { DueMissionButton } from '../components/DueMissionButton';

const nav = vi.fn();
vi.mock('react-router-dom', async (orig) => ({ ...(await orig<typeof import('react-router-dom')>()), useNavigate: () => nav }));

describe('DueMissionButton', () => {
  it('shows due count and starts a mission session on click', async () => {
    const client = makeFakeApiClient({ startSession: async () => [] });
    renderWithProviders(<DueMissionButton dueCount={3} />, { client });
    expect(screen.getByRole('button', { name: /3 due/i })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button'));
    const req = client.calls.startSession[0]![0] as Record<string, unknown>;
    expect(req.mode).toBe('mission');
    expect(req.clientRequestId).toBeTypeOf('string');
    expect(req.maxItems).toBeTypeOf('number');
    expect(nav).toHaveBeenCalledWith('/review');
  });

  it('omits the count when zero', () => {
    renderWithProviders(<DueMissionButton dueCount={0} />);
    expect(screen.getByRole('button', { name: /^Start today's mission$/ })).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/DueMissionButton.test.tsx`
Expected: FAIL with "Cannot find module '../components/DueMissionButton'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/learn/components/DueMissionButton.tsx
import { useMutation } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/ui';
import { useApi } from '@/api';
import { useStore } from '@/store';

export function DueMissionButton({ dueCount }: { dueCount: number }): JSX.Element {
  const api = useApi();
  const navigate = useNavigate();
  const m = useMutation({
    mutationFn: () => api.startSession({ clientRequestId: crypto.randomUUID(), maxItems: 12, mode: 'mission' }),
    onSuccess: () => navigate('/review'),
    onError: () => useStore.getState().pushToast({ kind: 'danger', message: 'Nova could not start the mission. Try again.' }),
  });
  const label = dueCount > 0 ? `Start today's mission (${dueCount} due)` : `Start today's mission`;
  return <Button variant="primary" loading={m.isPending} onClick={() => m.mutate()}>{label}</Button>;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/DueMissionButton.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/components/DueMissionButton.tsx apps/web/src/features/learn/__tests__/DueMissionButton.test.tsx
git commit -m "feat(ws12): DueMissionButton starts a folded mission session (DEC-W/DEC-X)"
```

---

## Task 5: `GalaxyMapScreen` — `/learn`

**Files:**
- Create: `apps/web/src/features/learn/GalaxyMapScreen.tsx`
- Test: `apps/web/src/features/learn/__tests__/GalaxyMapScreen.test.tsx`

**Interfaces:**
- Consumes: `useGalaxyData` (Task 3); `DueMissionButton` (Task 4); WS05 `GalaxyMap`, `PlanetNode` (`@/components/gamify`), `Skeleton`, `EmptyState`, `Button` (`@/ui`); `useNavigate`.
- Produces: `function GalaxyMapScreen(): JSX.Element` — **default export** of the `/learn` route component. Renders: loading→planet `Skeleton`s; error→`EmptyState nova="oops"` + retry button (`onClick=refetch`); empty (no nodes)→`EmptyState nova="wave"` ("Your galaxy awaits — start with the glowing planet"); ready→`GalaxyMap` of `PlanetNode`s + `DueMissionButton`. Tapping a planet: if `status === 'unlocked'` (never started) → navigate `/learn/:conceptId` (lesson first, §5.10.7); else → `/drill/:conceptId`; `locked` planets are non-navigable.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/GalaxyMapScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from './renderWithProviders';
import { makeFakeApiClient } from './fakeApiClient';
import GalaxyMapScreen from '../GalaxyMapScreen';
import type { CurriculumItem } from '@chessiant/shared';

const nav = vi.fn();
vi.mock('react-router-dom', async (orig) => ({ ...(await orig<typeof import('react-router-dom')>()), useNavigate: () => nav }));

const item = (id: string, status: CurriculumItem['status']): CurriculumItem => ({
  concept: { id, name: id.toUpperCase(), category: 'tactic', lichessThemes: [id], prerequisiteIds: [], baseDifficulty: 1, active: true },
  status, weaknessScore: null, dueCount: 0, prerequisitesMet: true,
});

describe('GalaxyMapScreen', () => {
  it('shows empty state for a brand-new galaxy', async () => {
    renderWithProviders(<GalaxyMapScreen />, { client: makeFakeApiClient({ getCurriculum: async () => [] }) });
    expect(await screen.findByText(/Your galaxy awaits/i)).toBeInTheDocument();
  });

  it('routes a never-started planet to its lesson', async () => {
    const client = makeFakeApiClient({ getCurriculum: async () => [item('fork', 'not_started')] });
    renderWithProviders(<GalaxyMapScreen />, { client });
    const planet = await screen.findByRole('button', { name: /FORK/i });
    await userEvent.click(planet);
    expect(nav).toHaveBeenCalledWith('/learn/fork');
  });

  it('routes a learning planet straight to drill', async () => {
    const client = makeFakeApiClient({ getCurriculum: async () => [item('pin', 'learning')] });
    renderWithProviders(<GalaxyMapScreen />, { client });
    await userEvent.click(await screen.findByRole('button', { name: /PIN/i }));
    expect(nav).toHaveBeenCalledWith('/drill/pin');
  });

  it('shows an error state with retry', async () => {
    const client = makeFakeApiClient({ getCurriculum: async () => { throw new Error('boom'); } });
    renderWithProviders(<GalaxyMapScreen />, { client });
    expect(await screen.findByRole('button', { name: /retry/i })).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/GalaxyMapScreen.test.tsx`
Expected: FAIL with "Cannot find module '../GalaxyMapScreen'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/learn/GalaxyMapScreen.tsx
import { useNavigate } from 'react-router-dom';
import { useGalaxyData } from './hooks/useGalaxyData';
import { DueMissionButton } from './components/DueMissionButton';
import { GalaxyMap, PlanetNode } from '@/components/gamify';
import { Skeleton, EmptyState, Button } from '@/ui';
import type { PlanetNodeVM } from './viewmodels/galaxyVM';

export default function GalaxyMapScreen(): JSX.Element {
  const { nodes, dueCount, isLoading, isError, refetch } = useGalaxyData();
  const navigate = useNavigate();

  if (isLoading) return <div data-testid="galaxy-loading"><Skeleton shape="rect" /><Skeleton shape="circle" /></div>;
  if (isError) {
    return <EmptyState nova="oops" title="Lost signal" body="Nova could not reach the galaxy map."
      cta={<Button variant="secondary" onClick={refetch}>Retry</Button>} />;
  }
  if (nodes.length === 0) {
    return <EmptyState nova="wave" title="Your galaxy awaits"
      body="Your galaxy awaits — start with the glowing planet." />;
  }

  const onTap = (n: PlanetNodeVM) => {
    if (n.status === 'locked') return;
    navigate(n.status === 'unlocked' ? `/learn/${n.conceptId}` : `/drill/${n.conceptId}`);
  };

  return (
    <section aria-label="The Galaxy Map">
      <GalaxyMap>
        {nodes.map((n) => (
          <PlanetNode
            key={n.conceptId}
            name={n.name}
            status={n.status}
            masteryRatio={n.masteryRatio}
            isWeak={n.isWeak}
            dueCount={n.dueCount}
            disabled={n.status === 'locked'}
            onClick={() => onTap(n)}
          />
        ))}
      </GalaxyMap>
      <DueMissionButton dueCount={dueCount} />
    </section>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/GalaxyMapScreen.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/GalaxyMapScreen.tsx apps/web/src/features/learn/__tests__/GalaxyMapScreen.test.tsx
git commit -m "feat(ws12): GalaxyMapScreen route with lesson/drill routing + states"
```

---

## Task 6: `useLessonStream` — SSE with callable fallback (DEC-R)

**Files:**
- Create: `apps/web/src/features/learn/hooks/useLessonStream.ts`
- Test: `apps/web/src/features/learn/__tests__/useLessonStream.test.tsx`

**Interfaces:**
- Consumes: WS05 `useApi`; `ApiClient.streamLesson`/`getLesson`; `LessonLevel`, `UserSettings`, `WorkedExample`, `ErrorEnvelope` (`@chessiant/shared`). The SSE wire format and raw-frame parsing are owned by WS05's ApiClient (deps finding) — this hook consumes only the `onDelta`/`onFinal`/`onError` callbacks.
- Produces:
  - `type LessonStreamState = { phase: 'streaming'|'final'|'error'|'fallback-loading'; body: string; examples: WorkedExample[]; checkQuestion: string|null }`
  - `function useLessonStream(req: { conceptId: string; level: LessonLevel; coachTone: UserSettings['coachTone'] }): LessonStreamState` — opens `streamLesson` on mount, appends `onDelta` text to `body`, sets `examples`+`checkQuestion` on `onFinal` (phase→`'final'`). On `onError` (a §7.2 `ErrorEnvelope`) it switches to `'fallback-loading'` and calls `getLesson({conceptId,level})`; on success maps `LessonServeDTO.examples`/`.checkQuestion` and phase→`'final'`; if fallback throws, phase→`'error'`. Aborts the SSE on unmount (calls the returned `abort()`). `referenceAnswer` is never read (DEC-R).

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/useLessonStream.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientProvider } from '@/api';
import { makeFakeApiClient } from './fakeApiClient';
import { useLessonStream } from '../hooks/useLessonStream';
import type { LessonStreamHandlers } from '@/api/apiClient';
import type { LessonServeDTO } from '@chessiant/shared';

const wrap = (client: ReturnType<typeof makeFakeApiClient>) => ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
    <ApiClientProvider client={client}>{children}</ApiClientProvider>
  </QueryClientProvider>
);

describe('useLessonStream', () => {
  it('accumulates deltas and resolves on final', async () => {
    let handlers!: LessonStreamHandlers;
    const client = makeFakeApiClient({
      streamLesson: (_req, h) => { handlers = h; return { abort: vi.fn() }; },
    });
    const { result } = renderHook(() => useLessonStream({ conceptId: 'fork', level: 'beginner', coachTone: 'encouraging' }), { wrapper: wrap(client) });
    act(() => { handlers.onDelta('The fork '); handlers.onDelta('attacks two.'); });
    expect(result.current.body).toBe('The fork attacks two.');
    act(() => handlers.onFinal({ examples: [{ fen: '8/8/8/8/8/8/8/8 w - - 0 1', movesUci: ['e2e4'], caption: 'go' }], checkQuestion: 'Why?' }));
    expect(result.current.phase).toBe('final');
    expect(result.current.checkQuestion).toBe('Why?');
  });

  it('falls back to getLesson on stream error (ErrorEnvelope)', async () => {
    let handlers!: LessonStreamHandlers;
    const fallback: LessonServeDTO = { conceptId: 'pin', level: 'beginner', bodyMarkdown: 'b', examples: [{ fen: 'f', movesUci: ['a2a3'], caption: 'c' }], checkQuestion: 'Q' };
    const client = makeFakeApiClient({
      streamLesson: (_req, h) => { handlers = h; return { abort: vi.fn() }; },
      getLesson: async () => fallback,
    });
    const { result } = renderHook(() => useLessonStream({ conceptId: 'pin', level: 'beginner', coachTone: 'concise' }), { wrapper: wrap(client) });
    act(() => handlers.onError({ code: 'UNAVAILABLE', message: 'lost', retryable: true, requestId: 'r1' }));
    await waitFor(() => expect(result.current.phase).toBe('final'));
    expect(client.calls.getLesson.length).toBe(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/useLessonStream.test.tsx`
Expected: FAIL with "Cannot find module '../hooks/useLessonStream'".

- [ ] **Step 3: Write minimal implementation**

Per DEC-R: stream `bodyMarkdown` via SSE deltas; `final` frame carries `{examples, checkQuestion}` only (no `referenceAnswer`); the `error` frame is the §7.2 `ErrorEnvelope` (REM-C5); on a mid-stream `error` frame fall back to `tutorGenerateLesson` (`getLesson`). The SSE wire-frame parsing lives in WS05's `ApiClient.streamLesson` (deps finding) — this hook only sees the typed callbacks.

```ts
// apps/web/src/features/learn/hooks/useLessonStream.ts
import { useEffect, useRef, useState } from 'react';
import { useApi } from '@/api';
import type { LessonLevel, UserSettings, WorkedExample } from '@chessiant/shared';

export interface LessonStreamState {
  phase: 'streaming' | 'final' | 'error' | 'fallback-loading';
  body: string;
  examples: WorkedExample[];
  checkQuestion: string | null;
}

export function useLessonStream(req: { conceptId: string; level: LessonLevel; coachTone: UserSettings['coachTone'] }): LessonStreamState {
  const api = useApi();
  const [state, setState] = useState<LessonStreamState>({ phase: 'streaming', body: '', examples: [], checkQuestion: null });
  const reqRef = useRef(req);
  reqRef.current = req;

  useEffect(() => {
    let aborted = false;
    const handle = api.streamLesson(reqRef.current, {
      onDelta: (text) => { if (!aborted) setState((s) => ({ ...s, body: s.body + text })); },
      onFinal: (lesson) => { if (!aborted) setState((s) => ({ ...s, phase: 'final', examples: lesson.examples, checkQuestion: lesson.checkQuestion })); },
      onError: () => {
        if (aborted) return;
        setState((s) => ({ ...s, phase: 'fallback-loading' }));
        api.getLesson({ conceptId: reqRef.current.conceptId, level: reqRef.current.level })
          .then((l) => { if (!aborted) setState((s) => ({ ...s, phase: 'final', examples: l.examples, checkQuestion: l.checkQuestion })); })
          .catch(() => { if (!aborted) setState((s) => ({ ...s, phase: 'error' })); });
      },
    });
    return () => { aborted = true; handle.abort(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [req.conceptId, req.level]);

  return state;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/useLessonStream.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/hooks/useLessonStream.ts apps/web/src/features/learn/__tests__/useLessonStream.test.tsx
git commit -m "feat(ws12): useLessonStream SSE with tutorGenerateLesson fallback (DEC-R/REM-C5)"
```

---

## Task 7: `WorkedExampleStepper` — board steps through example movesUci

**Files:**
- Create: `apps/web/src/features/learn/components/WorkedExampleStepper.tsx`
- Test: `apps/web/src/features/learn/__tests__/WorkedExampleStepper.test.tsx`

**Interfaces:**
- Consumes: `chess.js` (`Chess`); WS05 `ChessBoardView` (`@/components/board`, `interactionMode="lesson"`), `Button` (`@/ui`); WS05 `useStore` (`stepperIndex`, `setStepperIndex`); `WorkedExample` (`@chessiant/shared`).
- Produces: `function WorkedExampleStepper(props: { examples: WorkedExample[] }): JSX.Element` — shows `examples[stepperIndex]`; the board plays through the example's `movesUci` from its `fen` using a local `Chess` instance advanced to a per-example ply index; prev/next buttons move between **examples** (resetting ply), and a "Play move" advances ply within the current example up to `movesUci.length`. Renders the example `caption` and `n/total` (e.g. `2/3`). These `movesUci` are engine-provided ground truth for the lesson (not a served puzzle), so replaying them client-side is allowed (DEC-R: examples carry FENs+movesUci+captions).

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/WorkedExampleStepper.test.tsx
import { describe, it, expect, beforeEach } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from './renderWithProviders';
import { WorkedExampleStepper } from '../components/WorkedExampleStepper';
import { useStore } from '@/store';
import type { WorkedExample } from '@chessiant/shared';

const examples: WorkedExample[] = [
  { fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', movesUci: ['e2e4'], caption: 'Open with e4' },
  { fen: '8/8/8/8/8/8/8/4K2R w K - 0 1', movesUci: ['e1g1'], caption: 'Castle short' },
];

describe('WorkedExampleStepper', () => {
  beforeEach(() => useStore.getState().setStepperIndex(0));

  it('shows the first example caption and 1/2', () => {
    renderWithProviders(<WorkedExampleStepper examples={examples} />);
    expect(screen.getByText('Open with e4')).toBeInTheDocument();
    expect(screen.getByText('1/2')).toBeInTheDocument();
  });

  it('advances to the next example on Next', async () => {
    renderWithProviders(<WorkedExampleStepper examples={examples} />);
    await userEvent.click(screen.getByRole('button', { name: /next/i }));
    expect(screen.getByText('Castle short')).toBeInTheDocument();
    expect(screen.getByText('2/2')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/WorkedExampleStepper.test.tsx`
Expected: FAIL with "Cannot find module '../components/WorkedExampleStepper'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/learn/components/WorkedExampleStepper.tsx
import { useMemo, useState } from 'react';
import { Chess } from 'chess.js';
import { ChessBoardView } from '@/components/board';
import { Button } from '@/ui';
import { useStore } from '@/store';
import type { WorkedExample } from '@chessiant/shared';

export function WorkedExampleStepper({ examples }: { examples: WorkedExample[] }): JSX.Element {
  const index = useStore((s) => s.stepperIndex);
  const setIndex = useStore((s) => s.setStepperIndex);
  const [ply, setPly] = useState(0);
  const safeIndex = Math.min(index, examples.length - 1);
  const ex = examples[safeIndex];

  const fen = useMemo(() => {
    if (!ex) return '8/8/8/8/8/8/8/8 w - - 0 1';
    const chess = new Chess(ex.fen);
    for (let i = 0; i < ply && i < ex.movesUci.length; i++) {
      const u = ex.movesUci[i]!;
      chess.move({ from: u.slice(0, 2), to: u.slice(2, 4), promotion: u.slice(4) || undefined });
    }
    return chess.fen();
  }, [ex, ply]);

  if (!ex) return <p>No examples.</p>;
  const orientation = ex.fen.split(' ')[1] === 'b' ? 'black' : 'white';

  return (
    <div aria-label="Worked example">
      <div className="flex items-center justify-between">
        <Button variant="ghost" disabled={safeIndex === 0} onClick={() => { setIndex(safeIndex - 1); setPly(0); }}>◀ Prev</Button>
        <span>{safeIndex + 1}/{examples.length}</span>
        <Button variant="ghost" disabled={safeIndex === examples.length - 1} onClick={() => { setIndex(safeIndex + 1); setPly(0); }}>Next ▶</Button>
      </div>
      <ChessBoardView position={fen} orientation={orientation as 'white' | 'black'} interactionMode="lesson"
        pieceSet="cosmic" boardTheme="cosmic" showCoordinates showLegalMoveHints={false}
        onPieceDrop={() => false} />
      <Button variant="secondary" disabled={ply >= ex.movesUci.length} onClick={() => setPly((p) => p + 1)}>Play move</Button>
      <p>{ex.caption}</p>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/WorkedExampleStepper.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/components/WorkedExampleStepper.tsx apps/web/src/features/learn/__tests__/WorkedExampleStepper.test.tsx
git commit -m "feat(ws12): WorkedExampleStepper plays lesson example lines"
```

---

## Task 8: `ComprehensionCheck` — answer → `gradeComprehension`

**Files:**
- Create: `apps/web/src/features/learn/components/ComprehensionCheck.tsx`
- Test: `apps/web/src/features/learn/__tests__/ComprehensionCheck.test.tsx`

**Interfaces:**
- Consumes: WS05 `useApi`, `Button` (`@/ui`), `CoachBubble`, `Nova` (`@/components/characters`); `useMutation`; `LessonLevel` (`@chessiant/shared`).
- Produces: `function ComprehensionCheck(props: { conceptId: string; level: LessonLevel; question: string; onPass(): void }): JSX.Element` — renders `question`, a textarea, a "Send to Nova" button. On submit calls `api.gradeComprehension({conceptId, level, userAnswer})` (field name `userAnswer`, reconciled to the WS01 `TutorGradeCheckRequest`; the ApiClient maps the backend `verdict`→`pass` per the deps finding); on `{pass:true}` shows Nova `cheer` + feedback and calls `onPass()`; on `{pass:false}` shows Nova `point` + feedback and keeps the textarea for retry. Button disabled when answer is blank or while pending.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/ComprehensionCheck.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from './renderWithProviders';
import { makeFakeApiClient } from './fakeApiClient';
import { ComprehensionCheck } from '../components/ComprehensionCheck';

describe('ComprehensionCheck', () => {
  it('passes and invokes onPass', async () => {
    const onPass = vi.fn();
    const client = makeFakeApiClient({ gradeComprehension: async () => ({ pass: true, feedback: 'Exactly!' }) });
    renderWithProviders(<ComprehensionCheck conceptId="fork" level="beginner" question="Why fork?" onPass={onPass} />, { client });
    await userEvent.type(screen.getByRole('textbox'), 'attacks two pieces');
    await userEvent.click(screen.getByRole('button', { name: /send to nova/i }));
    expect(await screen.findByText('Exactly!')).toBeInTheDocument();
    expect(onPass).toHaveBeenCalled();
    expect(client.calls.gradeComprehension[0]![0]).toEqual({ conceptId: 'fork', level: 'beginner', userAnswer: 'attacks two pieces' });
  });

  it('shows retry feedback on fail without calling onPass', async () => {
    const onPass = vi.fn();
    const client = makeFakeApiClient({ gradeComprehension: async () => ({ pass: false, feedback: 'Not quite.' }) });
    renderWithProviders(<ComprehensionCheck conceptId="pin" level="beginner" question="Why pin?" onPass={onPass} />, { client });
    await userEvent.type(screen.getByRole('textbox'), 'idk');
    await userEvent.click(screen.getByRole('button', { name: /send to nova/i }));
    expect(await screen.findByText('Not quite.')).toBeInTheDocument();
    expect(onPass).not.toHaveBeenCalled();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/ComprehensionCheck.test.tsx`
Expected: FAIL with "Cannot find module '../components/ComprehensionCheck'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/learn/components/ComprehensionCheck.tsx
import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useApi } from '@/api';
import { Button } from '@/ui';
import { CoachBubble, Nova } from '@/components/characters';
import type { LessonLevel } from '@chessiant/shared';

export function ComprehensionCheck(props: { conceptId: string; level: LessonLevel; question: string; onPass(): void }): JSX.Element {
  const api = useApi();
  const [answer, setAnswer] = useState('');
  const [result, setResult] = useState<{ pass: boolean; feedback: string } | null>(null);
  const m = useMutation({
    mutationFn: () => api.gradeComprehension({ conceptId: props.conceptId, level: props.level, userAnswer: answer }),
    onSuccess: (r) => { setResult(r); if (r.pass) props.onPass(); },
  });
  return (
    <div aria-label="Comprehension check">
      <p>{props.question}</p>
      <textarea aria-label="Your answer" value={answer} onChange={(e) => setAnswer(e.target.value)} />
      <Button variant="primary" disabled={!answer.trim() || m.isPending} onClick={() => m.mutate()}>Send to Nova</Button>
      {result && (
        <CoachBubble tone="encouraging">
          <Nova mood={result.pass ? 'cheer' : 'point'} size="sm" />
          {result.feedback}
        </CoachBubble>
      )}
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/ComprehensionCheck.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/components/ComprehensionCheck.tsx apps/web/src/features/learn/__tests__/ComprehensionCheck.test.tsx
git commit -m "feat(ws12): ComprehensionCheck grades via tutorGradeCheck (userAnswer field, verdict->pass)"
```

---

## Task 9: `LessonBody` + `LessonScreen` — `/learn/:conceptId`

**Files:**
- Create: `apps/web/src/features/learn/components/LessonBody.tsx`
- Create: `apps/web/src/features/learn/LessonScreen.tsx`
- Test: `apps/web/src/features/learn/__tests__/LessonScreen.test.tsx`

**Interfaces:**
- Consumes: `useLessonStream` (Task 6); `WorkedExampleStepper` (Task 7); `ComprehensionCheck` (Task 8); WS05 `CoachBubble`, `Nova` (`@/components/characters`), `Button`, `EmptyState` (`@/ui`); `react-markdown` + `remark-gfm`; `useParams`/`useNavigate`; WS05 `useProfileSettings()` accessor (returns `UserSettings`) from `@/api/useSettings` to read `coachTone`; WS05 `analytics.logEvent` (`@/api/analytics`); `LessonLevel` (`@chessiant/shared`).
- Produces:
  - `function LessonBody(props: { markdown: string; streaming: boolean }): JSX.Element` — renders markdown inside `CoachBubble streaming={streaming}` via `react-markdown` (`remarkPlugins=[remarkGfm]`, no `dangerouslySetInnerHTML`).
  - `function LessonScreen(): JSX.Element` (**default export**) — reads `:conceptId` from params; uses lesson `level: LessonLevel = 'beginner'` for the MVP entry transmission (§5.10.8 — the string-union lesson level, REM-C7; NOT the numeric scaffold level — the frontend never sends `level: 0`); calls `useLessonStream`. Emits `analytics.logEvent('lesson_started', { conceptId })` on mount. States: `streaming` (LessonBody streaming + Nova `think`), `final` (LessonBody static + `WorkedExampleStepper` + `ComprehensionCheck`), `fallback-loading` (Nova `think` skeleton), `error` (`EmptyState nova="oops"` + retry that remounts). On comprehension pass → emit `analytics.logEvent('lesson_completed', { conceptId })`, enable "Begin training" → navigate `/drill/:conceptId`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/learn/__tests__/LessonScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { renderWithProviders } from './renderWithProviders';
import { makeFakeApiClient } from './fakeApiClient';
import LessonScreen from '../LessonScreen';
import type { LessonStreamHandlers } from '@/api/apiClient';

const nav = vi.fn();
vi.mock('react-router-dom', async (orig) => ({
  ...(await orig<typeof import('react-router-dom')>()),
  useNavigate: () => nav,
  useParams: () => ({ conceptId: 'fork' }),
}));
vi.mock('@/api/useSettings', () => ({ useProfileSettings: () => ({ coachTone: 'encouraging' }) }));
vi.mock('@/api/analytics', () => ({ analytics: { logEvent: vi.fn() } }));

describe('LessonScreen', () => {
  it('streams body then shows examples, check, and a gated Begin training', async () => {
    let h!: LessonStreamHandlers;
    const client = makeFakeApiClient({
      streamLesson: (_r, handlers) => { h = handlers; return { abort: vi.fn() }; },
      gradeComprehension: async () => ({ pass: true, feedback: 'Great' }),
    });
    renderWithProviders(<LessonScreen />, { client });
    act(() => h.onDelta('Forks attack two pieces.'));
    expect(screen.getByText(/Forks attack two pieces/)).toBeInTheDocument();
    act(() => h.onFinal({ examples: [{ fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', movesUci: ['e2e4'], caption: 'c' }], checkQuestion: 'Why?' }));
    await userEvent.type(screen.getByRole('textbox'), 'two targets');
    await userEvent.click(screen.getByRole('button', { name: /send to nova/i }));
    const begin = await screen.findByRole('button', { name: /begin training/i });
    await userEvent.click(begin);
    expect(nav).toHaveBeenCalledWith('/drill/fork');
    // streamLesson was opened with the string-union lesson level
    expect((client.calls.streamLesson[0]![0] as { level: string }).level).toBe('beginner');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/LessonScreen.test.tsx`
Expected: FAIL with "Cannot find module '../LessonScreen'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/learn/components/LessonBody.tsx
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { CoachBubble } from '@/components/characters';

export function LessonBody({ markdown, streaming }: { markdown: string; streaming: boolean }): JSX.Element {
  return (
    <CoachBubble tone="encouraging" streaming={streaming}>
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{markdown}</ReactMarkdown>
    </CoachBubble>
  );
}
```

```tsx
// apps/web/src/features/learn/LessonScreen.tsx
import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useProfileSettings } from '@/api/useSettings';
import { analytics } from '@/api/analytics';
import { useLessonStream } from './hooks/useLessonStream';
import { LessonBody } from './components/LessonBody';
import { WorkedExampleStepper } from './components/WorkedExampleStepper';
import { ComprehensionCheck } from './components/ComprehensionCheck';
import { Nova } from '@/components/characters';
import { Button, EmptyState } from '@/ui';
import type { LessonLevel } from '@chessiant/shared';

export default function LessonScreen(): JSX.Element {
  const { conceptId = '' } = useParams();
  const navigate = useNavigate();
  const settings = useProfileSettings();
  const level: LessonLevel = 'beginner'; // entry lesson level (§5.10.8, REM-C7 string union — never numeric scaffold level)
  const [nonce, setNonce] = useState(0);
  const stream = useLessonStream({ conceptId, level, coachTone: settings.coachTone });
  const [passed, setPassed] = useState(false);

  useEffect(() => { analytics.logEvent('lesson_started', { conceptId }); }, [conceptId]);

  if (stream.phase === 'error') {
    return <EmptyState nova="oops" title="Transmission lost"
      body="Nova's signal dropped. Try again."
      cta={<Button variant="secondary" onClick={() => setNonce((n) => n + 1)}>Retry</Button>} />;
  }

  return (
    <section aria-label="Transmission from Nova" key={nonce}>
      <Nova mood={stream.phase === 'final' ? 'point' : 'think'} size="md" />
      <LessonBody markdown={stream.body} streaming={stream.phase === 'streaming'} />
      {stream.phase === 'final' && (
        <>
          <WorkedExampleStepper examples={stream.examples} />
          {stream.checkQuestion && (
            <ComprehensionCheck conceptId={conceptId} level={level} question={stream.checkQuestion}
              onPass={() => { analytics.logEvent('lesson_completed', { conceptId }); setPassed(true); }} />
          )}
          <Button variant="primary" disabled={!passed} onClick={() => navigate(`/drill/${conceptId}`)}>Begin training</Button>
        </>
      )}
    </section>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/learn/__tests__/LessonScreen.test.tsx`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/components/LessonBody.tsx apps/web/src/features/learn/LessonScreen.tsx apps/web/src/features/learn/__tests__/LessonScreen.test.tsx
git commit -m "feat(ws12): LessonScreen — streamed transmission, examples, gated check (DEC-R/REM-C7/REM-E3)"
```

> **Phase A complete (Learn).** Hand-off interface: the `@chessiant/testkit` MSW handler set + the `useApi()` accessor + the typed fake from Task 1. Phase B (Drill + Review) may begin in a second agent.

---

## Task 10: Drill view-model — scaffold → hint policy

**Files:**
- Create: `apps/web/src/features/drill/viewmodels/drillVM.ts`
- Test: `apps/web/src/features/drill/__tests__/drillVM.test.ts`

**Interfaces:**
- Consumes: `ScaffoldLevel`, `SessionItem`, `PuzzleServeDTO` (`@chessiant/shared`).
- Produces:
  - `type HintPolicy = { hintsAllowed: boolean; autoShow: boolean; maxHintLevel: ScaffoldLevel }`
  - `function scaffoldToHintPolicy(scaffoldLevel: ScaffoldLevel, hintsAllowed: boolean): HintPolicy` — per §12.6/§5.10.9 scaffold semantics: L0 → hints allowed + auto-shown; L1 → hints allowed, on-request; L2/L3 → no hints. `maxHintLevel` is 3 when hints allowed (progressive: piece→target→first-move per §5.10.9), else 0. Respects the `hintsAllowed` flag from the `SessionItem` (server is source of truth; `hintsAllowed = scaffoldLevel <= 1`).
  - `function ratingBandFromServed(servedRating: number): string` — 200-pt bucket key (`bandKey`, §12.7): `String(Math.max(0, Math.floor(r/200)*200)).padStart(4,'0')`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/features/drill/__tests__/drillVM.test.ts
import { describe, it, expect } from 'vitest';
import { scaffoldToHintPolicy, ratingBandFromServed } from '../viewmodels/drillVM';

describe('scaffoldToHintPolicy', () => {
  it('L0 auto-shows hints', () => {
    expect(scaffoldToHintPolicy(0, true)).toEqual({ hintsAllowed: true, autoShow: true, maxHintLevel: 3 });
  });
  it('L1 allows on-request hints', () => {
    expect(scaffoldToHintPolicy(1, true)).toEqual({ hintsAllowed: true, autoShow: false, maxHintLevel: 3 });
  });
  it('L2 forbids hints', () => {
    expect(scaffoldToHintPolicy(2, false)).toEqual({ hintsAllowed: false, autoShow: false, maxHintLevel: 0 });
  });
  it('L3 forbids hints', () => {
    expect(scaffoldToHintPolicy(3, false)).toEqual({ hintsAllowed: false, autoShow: false, maxHintLevel: 0 });
  });
});

describe('ratingBandFromServed', () => {
  it('buckets to 200-pt zero-padded key', () => {
    expect(ratingBandFromServed(1037)).toBe('1000');
    expect(ratingBandFromServed(800)).toBe('0800');
    expect(ratingBandFromServed(420)).toBe('0400');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/drillVM.test.ts`
Expected: FAIL with "Cannot find module '../viewmodels/drillVM'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/drill/viewmodels/drillVM.ts
import type { ScaffoldLevel } from '@chessiant/shared';

export interface HintPolicy { hintsAllowed: boolean; autoShow: boolean; maxHintLevel: ScaffoldLevel; }

// §12.6 / §5.10.9: support is via hints only at L0/L1; never below band (server already serves at-or-above band).
export function scaffoldToHintPolicy(scaffoldLevel: ScaffoldLevel, hintsAllowed: boolean): HintPolicy {
  if (scaffoldLevel === 0 && hintsAllowed) return { hintsAllowed: true, autoShow: true, maxHintLevel: 3 };
  if (scaffoldLevel === 1 && hintsAllowed) return { hintsAllowed: true, autoShow: false, maxHintLevel: 3 };
  return { hintsAllowed: false, autoShow: false, maxHintLevel: 0 };
}

// §12.7 bandKey
export function ratingBandFromServed(servedRating: number): string {
  const lo = Math.max(0, Math.floor(servedRating / 200) * 200);
  return String(lo).padStart(4, '0');
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/drillVM.test.ts`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/drill/viewmodels/drillVM.ts apps/web/src/features/drill/__tests__/drillVM.test.ts
git commit -m "feat(ws12): drill scaffold->hint policy + rating-band view-model"
```

---

## Task 11: `useDrillController` — server-authoritative solve loop (DEC-D)

**Files:**
- Create: `apps/web/src/features/drill/hooks/useDrillController.ts`
- Test: `apps/web/src/features/drill/__tests__/useDrillController.test.tsx`

**Interfaces:**
- Consumes: WS05 `useApi`; `chess.js` (`Chess`) for **legality only**; `scaffoldToHintPolicy` (Task 10); `PuzzleServeDTO`, `ScaffoldLevel`, `ConceptCard` (`@chessiant/shared`); WS05 `useStore` (`resetBoard`, `setPosition`, `hintLevel`, `setHintLevel`); WS05 `analytics.logEvent` (`@/api/analytics`).
- Produces:
  - `type DrillItemInput = { conceptId: string; puzzle: PuzzleServeDTO; scaffoldLevel: ScaffoldLevel; hintsAllowed: boolean; servedRating: number }`
  - `type DrillPhase = 'solving'|'grading'|'correct'|'wrong'|'mastered'`
  - `function useDrillController(item: DrillItemInput, onSolvedNext: () => void): { phase: DrillPhase; position: string; orientation: 'white'|'black'; hintLevel: ScaffoldLevel; revealHint(): void; onPieceDrop(from: string, to: string): boolean; lastFeedbackLine: string[]; cardState?: ConceptCard; mastered: boolean }`
  - Behavior: on mount/`item` change, `resetBoard(item.puzzle.fen, orientation)` where orientation = `item.puzzle.sideToMove === 'b' ? 'black' : 'white'`; starts `msToSolve` timer. `onPieceDrop` validates legality via a `Chess` ref (illegal → return `false`, snap back); on legal move it appends the UCI to `lineUci`, sets phase `grading`, calls `api.gradeMove({conceptId, puzzleId, lineUci, hintsUsed: hintLevel, msToSolve})`, and emits `analytics.logEvent('drill_graded', { conceptId, puzzleId, status })` with the result status (REM-E3). On `'continue'` it applies the user move + auto-plays `expectedReplyUci` (chess.js), stays `solving`. On `'wrong'` → phase `wrong` (terminal). On `'solved'` → phase `correct`, store `cardState` (typed `ConceptCard`, REM-C6 — never the bespoke `ConceptCardState`)/`mastered`; if `mastered` phase `mastered`. **Never** reads `movesUci`, **never** sends `correct`, **never** checks the solution locally. `revealHint()` increments `hintLevel` up to the policy `maxHintLevel`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/drill/__tests__/useDrillController.test.tsx
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientProvider } from '@/api';
import { makeFakeApiClient } from '../../learn/__tests__/fakeApiClient';
import { useDrillController, type DrillItemInput } from '../hooks/useDrillController';
import { useStore } from '@/store';

vi.mock('@/api/analytics', () => ({ analytics: { logEvent: vi.fn() } }));

const wrap = (client: ReturnType<typeof makeFakeApiClient>) => ({ children }: { children: React.ReactNode }) => (
  <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })}>
    <ApiClientProvider client={client}>{children}</ApiClientProvider>
  </QueryClientProvider>
);

// White to move from the start position: e2e4 is legal; e2e5 is illegal.
const item: DrillItemInput = {
  conceptId: 'fork', servedRating: 1000, scaffoldLevel: 0, hintsAllowed: true,
  puzzle: { puzzleId: 'p1', fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', sideToMove: 'w', ratingBand: '1000', themes: ['fork'] },
};

describe('useDrillController', () => {
  beforeEach(() => useStore.getState().setHintLevel(0));

  it('rejects illegal moves locally without calling gradeMove', async () => {
    const client = makeFakeApiClient();
    const { result } = renderHook(() => useDrillController(item, vi.fn()), { wrapper: wrap(client) });
    let accepted = true;
    act(() => { accepted = result.current.onPieceDrop('e2', 'e5'); });
    expect(accepted).toBe(false);
    expect(client.calls.gradeMove).toBeUndefined();
  });

  it('grades a legal move server-side and never sends correct or reads movesUci', async () => {
    const client = makeFakeApiClient({ gradeMove: async () => ({ status: 'solved', mastered: false }) });
    const { result } = renderHook(() => useDrillController(item, vi.fn()), { wrapper: wrap(client) });
    act(() => { result.current.onPieceDrop('e2', 'e4'); });
    await waitFor(() => expect(result.current.phase).toBe('correct'));
    const sent = client.calls.gradeMove[0]![0] as Record<string, unknown>;
    expect(sent).toEqual({ conceptId: 'fork', puzzleId: 'p1', lineUci: ['e2e4'], hintsUsed: 0, msToSolve: expect.any(Number) });
    expect(sent).not.toHaveProperty('correct');
  });

  it('auto-plays the server reply on continue', async () => {
    const client = makeFakeApiClient({ gradeMove: async () => ({ status: 'continue', expectedReplyUci: 'e7e5' }) });
    const { result } = renderHook(() => useDrillController(item, vi.fn()), { wrapper: wrap(client) });
    act(() => { result.current.onPieceDrop('e2', 'e4'); });
    await waitFor(() => expect(result.current.phase).toBe('solving'));
    expect(result.current.position).toContain(' w '); // back to user (white) to move after reply
  });

  it('reveals hints up to the policy max', () => {
    const { result } = renderHook(() => useDrillController(item, vi.fn()), { wrapper: wrap(makeFakeApiClient()) });
    act(() => { result.current.revealHint(); result.current.revealHint(); result.current.revealHint(); result.current.revealHint(); });
    expect(result.current.hintLevel).toBe(3);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/useDrillController.test.tsx`
Expected: FAIL with "Cannot find module '../hooks/useDrillController'".

- [ ] **Step 3: Write minimal implementation**

Per DEC-D/§5.10.9/§5.15: client validates legality with chess.js, submits `lineUci` to `learningGradeMove`, auto-plays the server's `expectedReplyUci` on `continue`, never sees `movesUci`, never sends `correct`. `cardState` is the full `ConceptCard` wire form (REM-C6).

```ts
// apps/web/src/features/drill/hooks/useDrillController.ts
import { useEffect, useMemo, useRef, useState } from 'react';
import { Chess } from 'chess.js';
import { useApi } from '@/api';
import { useStore } from '@/store';
import { analytics } from '@/api/analytics';
import { scaffoldToHintPolicy } from '../viewmodels/drillVM';
import type { PuzzleServeDTO, ScaffoldLevel, ConceptCard } from '@chessiant/shared';

export interface DrillItemInput {
  conceptId: string; puzzle: PuzzleServeDTO; scaffoldLevel: ScaffoldLevel; hintsAllowed: boolean; servedRating: number;
}
export type DrillPhase = 'solving' | 'grading' | 'correct' | 'wrong' | 'mastered';

function toUci(from: string, to: string, promo?: string): string { return `${from}${to}${promo ?? ''}`; }

export function useDrillController(item: DrillItemInput, onSolvedNext: () => void) {
  const api = useApi();
  const resetBoard = useStore((s) => s.resetBoard);
  const setPosition = useStore((s) => s.setPosition);
  const hintLevel = useStore((s) => s.hintLevel);
  const setHintLevel = useStore((s) => s.setHintLevel);

  const orientation: 'white' | 'black' = item.puzzle.sideToMove === 'b' ? 'black' : 'white';
  const policy = useMemo(() => scaffoldToHintPolicy(item.scaffoldLevel, item.hintsAllowed), [item.scaffoldLevel, item.hintsAllowed]);

  const gameRef = useRef(new Chess(item.puzzle.fen));
  const lineRef = useRef<string[]>([]);
  const startRef = useRef<number>(Date.now());
  const [phase, setPhase] = useState<DrillPhase>('solving');
  const [position, setPos] = useState(item.puzzle.fen);
  const [cardState, setCardState] = useState<ConceptCard | undefined>(undefined);
  const [mastered, setMastered] = useState(false);

  useEffect(() => {
    gameRef.current = new Chess(item.puzzle.fen);
    lineRef.current = [];
    startRef.current = Date.now();
    setPhase('solving'); setPos(item.puzzle.fen); setMastered(false); setCardState(undefined);
    setHintLevel(policy.autoShow ? 1 : 0);
    resetBoard(item.puzzle.fen, orientation);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item.puzzle.puzzleId]);

  function applyAndSync(uci: string) {
    gameRef.current.move({ from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci.slice(4) || undefined });
    const fen = gameRef.current.fen();
    setPos(fen); setPosition(fen);
  }

  function onPieceDrop(from: string, to: string): boolean {
    if (phase !== 'solving') return false;
    const trial = new Chess(gameRef.current.fen());
    const mv = trial.move({ from, to, promotion: 'q' });
    if (!mv) return false; // illegal — chess.js legality only
    const uci = toUci(from, to, mv.promotion);
    applyAndSync(uci);
    lineRef.current = [...lineRef.current, uci];
    setPhase('grading');
    void api.gradeMove({
      conceptId: item.conceptId, puzzleId: item.puzzle.puzzleId,
      lineUci: lineRef.current, hintsUsed: hintLevel, msToSolve: Date.now() - startRef.current,
    }).then((res) => {
      analytics.logEvent('drill_graded', { conceptId: item.conceptId, puzzleId: item.puzzle.puzzleId, status: res.status });
      if (res.status === 'continue') {
        if (res.expectedReplyUci) { applyAndSync(res.expectedReplyUci); lineRef.current = [...lineRef.current, res.expectedReplyUci]; }
        setPhase('solving');
      } else if (res.status === 'wrong') {
        setPhase('wrong');
      } else { // solved
        setCardState(res.cardState); setMastered(!!res.mastered);
        setPhase(res.mastered ? 'mastered' : 'correct');
        onSolvedNext();
      }
    });
    return true;
  }

  function revealHint() {
    if (!policy.hintsAllowed) return;
    setHintLevel(Math.min(policy.maxHintLevel, (hintLevel + 1)) as ScaffoldLevel);
  }

  return { phase, position, orientation, hintLevel: hintLevel as ScaffoldLevel, revealHint, onPieceDrop,
    lastFeedbackLine: lineRef.current, cardState, mastered };
}
```

> Note: `onSolvedNext` is invoked on a solved grade so the screen can advance progress; the screen still gates the actual "Next puzzle" navigation behind a button (Task 14). The test passes `vi.fn()`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/useDrillController.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/drill/hooks/useDrillController.ts apps/web/src/features/drill/__tests__/useDrillController.test.tsx
git commit -m "feat(ws12): useDrillController — server-authoritative grading, ConceptCard cardState, no movesUci (DEC-D/REM-C6)"
```

---

## Task 12: `DrillHints` — progressive hint reveal

**Files:**
- Create: `apps/web/src/features/drill/components/DrillHints.tsx`
- Test: `apps/web/src/features/drill/__tests__/DrillHints.test.tsx`

**Interfaces:**
- Consumes: WS05 `HintCard` (`@/components/board`), `Button` (`@/ui`); `HintPolicy` (Task 10); `ScaffoldLevel` (`@chessiant/shared`).
- Produces: `function DrillHints(props: { policy: HintPolicy; hintLevel: ScaffoldLevel; onReveal(): void }): JSX.Element | null` — returns `null` when `!policy.hintsAllowed`. Renders a "💡 Hint" `Button` (disabled at `maxHintLevel`) and, for each revealed level 1..hintLevel, a `HintCard level={n}` with copy per §5.10.9 (L1 "highlight the piece to move", L2 "the target square", L3 "the first move"). The actual board highlights are applied by the screen via store (Task 13); this component renders the textual hint cards.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/drill/__tests__/DrillHints.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { DrillHints } from '../components/DrillHints';

describe('DrillHints', () => {
  it('renders nothing when hints not allowed', () => {
    const { container } = render(<DrillHints policy={{ hintsAllowed: false, autoShow: false, maxHintLevel: 0 }} hintLevel={0} onReveal={vi.fn()} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('shows revealed hint cards and fires onReveal', async () => {
    const onReveal = vi.fn();
    render(<DrillHints policy={{ hintsAllowed: true, autoShow: false, maxHintLevel: 3 }} hintLevel={2} onReveal={onReveal} />);
    expect(screen.getAllByTestId('hint-card')).toHaveLength(2);
    await userEvent.click(screen.getByRole('button', { name: /hint/i }));
    expect(onReveal).toHaveBeenCalled();
  });

  it('disables the button at max hint level', () => {
    render(<DrillHints policy={{ hintsAllowed: true, autoShow: false, maxHintLevel: 3 }} hintLevel={3} onReveal={vi.fn()} />);
    expect(screen.getByRole('button', { name: /hint/i })).toBeDisabled();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/DrillHints.test.tsx`
Expected: FAIL with "Cannot find module '../components/DrillHints'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/drill/components/DrillHints.tsx
import { HintCard } from '@/components/board';
import { Button } from '@/ui';
import type { HintPolicy } from '../viewmodels/drillVM';
import type { ScaffoldLevel } from '@chessiant/shared';

const HINT_TEXT: Record<1 | 2 | 3, string> = {
  1: 'Look at the piece that should move.',
  2: 'Aim for the highlighted target square.',
  3: "Here's the first move.",
};

export function DrillHints({ policy, hintLevel, onReveal }: { policy: HintPolicy; hintLevel: ScaffoldLevel; onReveal(): void }): JSX.Element | null {
  if (!policy.hintsAllowed) return null;
  const levels = ([1, 2, 3] as const).filter((n) => n <= hintLevel);
  return (
    <div aria-label="Hints">
      <Button variant="ghost" disabled={hintLevel >= policy.maxHintLevel} onClick={onReveal}>💡 Hint</Button>
      {levels.map((n) => (
        <div data-testid="hint-card" key={n}><HintCard level={n} text={HINT_TEXT[n]} /></div>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/DrillHints.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/drill/components/DrillHints.tsx apps/web/src/features/drill/__tests__/DrillHints.test.tsx
git commit -m "feat(ws12): DrillHints progressive hint reveal (§5.10.9)"
```

---

## Task 13: `FeedbackPanel` + `DrillProgress` + `NextPuzzleButton`

**Files:**
- Create: `apps/web/src/features/drill/components/FeedbackPanel.tsx`
- Create: `apps/web/src/features/drill/components/DrillProgress.tsx`
- Create: `apps/web/src/features/drill/components/NextPuzzleButton.tsx`
- Test: `apps/web/src/features/drill/__tests__/FeedbackPanel.test.tsx`

**Interfaces:**
- Consumes: WS05 `CoachBubble`, `Nova` (`@/components/characters`), `StarBurst`, `Button` (`@/ui`); `useApi` (for `coachDrill`); `useMutation`; `UserSettings`, `ScaffoldLevel` (`@chessiant/shared`).
- Produces:
  - `function FeedbackPanel(props: { phase: 'solving'|'grading'|'correct'|'wrong'|'mastered'; conceptId: string; puzzleId: string; lineUci: string[]; coachTone: UserSettings['coachTone'] }): JSX.Element | null` — `null` while `solving`/`grading`; `correct`/`mastered` → `StarBurst` + Nova `cheer` ("Liberation incoming! ✦"; `mastered` adds "Planet liberated!"); `wrong` → Nova `point` + coaching fetched from `api.coachDrill({conceptId, puzzleId, lineUci, coachTone})` rendered in `CoachBubble` (drill-tier coaching, the `tutorCoachDrill` endpoint — NOT the analysis `tutorCoachMistake({gameId,ply})`, which is WS11's).
  - `function DrillProgress(props: { solved: number; attempted: number; ratingBand: string; scaffoldLevel: ScaffoldLevel }): JSX.Element` — shows `solved/attempted`, band, scaffold.
  - `function NextPuzzleButton(props: { onNext(): void; onFinish(): void }): JSX.Element` — two buttons "Next puzzle →" / "Finish session".

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/drill/__tests__/FeedbackPanel.test.tsx
import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithProviders } from '../../learn/__tests__/renderWithProviders';
import { makeFakeApiClient } from '../../learn/__tests__/fakeApiClient';
import { FeedbackPanel } from '../components/FeedbackPanel';
import { DrillProgress } from '../components/DrillProgress';

describe('FeedbackPanel', () => {
  it('shows celebration on correct', () => {
    renderWithProviders(<FeedbackPanel phase="correct" conceptId="fork" puzzleId="p1" lineUci={['e2e4']} coachTone="encouraging" />);
    expect(screen.getByText(/Liberation incoming/i)).toBeInTheDocument();
  });

  it('shows planet-liberated copy on mastered', () => {
    renderWithProviders(<FeedbackPanel phase="mastered" conceptId="fork" puzzleId="p1" lineUci={['e2e4']} coachTone="encouraging" />);
    expect(screen.getByText(/Planet liberated/i)).toBeInTheDocument();
  });

  it('fetches and shows Nova coaching on wrong via coachDrill', async () => {
    const client = makeFakeApiClient({ coachDrill: async () => ({ message: 'Watch the back rank.' }) });
    renderWithProviders(<FeedbackPanel phase="wrong" conceptId="fork" puzzleId="p1" lineUci={['a2a3']} coachTone="concise" />, { client });
    expect(await screen.findByText('Watch the back rank.')).toBeInTheDocument();
    expect(client.calls.coachDrill[0]![0]).toEqual({ conceptId: 'fork', puzzleId: 'p1', lineUci: ['a2a3'], coachTone: 'concise' });
  });

  it('renders nothing while solving', () => {
    const { container } = renderWithProviders(<FeedbackPanel phase="solving" conceptId="fork" puzzleId="p1" lineUci={[]} coachTone="concise" />);
    expect(container.querySelector('[aria-label="Drill feedback"]')).toBeNull();
  });
});

describe('DrillProgress', () => {
  it('shows solved/attempted and band', () => {
    renderWithProviders(<DrillProgress solved={3} attempted={4} ratingBand="1000" scaffoldLevel={1} />);
    expect(screen.getByText(/3\/4/)).toBeInTheDocument();
    expect(screen.getByText(/1000/)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/FeedbackPanel.test.tsx`
Expected: FAIL with "Cannot find module '../components/FeedbackPanel'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/drill/components/FeedbackPanel.tsx
import { useEffect } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useApi } from '@/api';
import { CoachBubble, Nova } from '@/components/characters';
import { StarBurst } from '@/ui';
import type { UserSettings } from '@chessiant/shared';

export function FeedbackPanel(props: {
  phase: 'solving' | 'grading' | 'correct' | 'wrong' | 'mastered';
  conceptId: string; puzzleId: string; lineUci: string[]; coachTone: UserSettings['coachTone'];
}): JSX.Element | null {
  const api = useApi();
  const coach = useMutation({ mutationFn: () => api.coachDrill({ conceptId: props.conceptId, puzzleId: props.puzzleId, lineUci: props.lineUci, coachTone: props.coachTone }) });

  useEffect(() => { if (props.phase === 'wrong') coach.mutate(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [props.phase, props.puzzleId]);

  if (props.phase === 'solving' || props.phase === 'grading') return null;

  if (props.phase === 'correct' || props.phase === 'mastered') {
    return (
      <div aria-label="Drill feedback">
        <StarBurst />
        <CoachBubble tone={props.coachTone}>
          <Nova mood="cheer" size="sm" />
          Liberation incoming! ✦{props.phase === 'mastered' ? ' Planet liberated!' : ''}
        </CoachBubble>
      </div>
    );
  }
  // wrong
  return (
    <div aria-label="Drill feedback">
      <CoachBubble tone={props.coachTone}>
        <Nova mood="point" size="sm" />
        {coach.data?.message ?? 'Let me show you what went wrong…'}
      </CoachBubble>
    </div>
  );
}
```

```tsx
// apps/web/src/features/drill/components/DrillProgress.tsx
import type { ScaffoldLevel } from '@chessiant/shared';
export function DrillProgress(props: { solved: number; attempted: number; ratingBand: string; scaffoldLevel: ScaffoldLevel }): JSX.Element {
  return (
    <div aria-label="Drill progress">
      <span>solved {props.solved}/{props.attempted}</span>
      <span> · band {props.ratingBand}</span>
      <span> · scaffold L{props.scaffoldLevel}</span>
    </div>
  );
}
```

```tsx
// apps/web/src/features/drill/components/NextPuzzleButton.tsx
import { Button } from '@/ui';
export function NextPuzzleButton({ onNext, onFinish }: { onNext(): void; onFinish(): void }): JSX.Element {
  return (
    <div>
      <Button variant="primary" onClick={onNext}>Next puzzle →</Button>
      <Button variant="ghost" onClick={onFinish}>Finish session</Button>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/FeedbackPanel.test.tsx`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/drill/components/FeedbackPanel.tsx apps/web/src/features/drill/components/DrillProgress.tsx apps/web/src/features/drill/components/NextPuzzleButton.tsx apps/web/src/features/drill/__tests__/FeedbackPanel.test.tsx
git commit -m "feat(ws12): drill feedback/progress/next components with tutorCoachDrill coaching"
```

---

## Task 14: `DrillScreen` — `/drill/:conceptId`

**Files:**
- Create: `apps/web/src/features/drill/DrillScreen.tsx`
- Test: `apps/web/src/features/drill/__tests__/DrillScreen.test.tsx`

**Interfaces:**
- Consumes: `useDrillController` (Task 11); `DrillHints` (Task 12); `FeedbackPanel`/`DrillProgress`/`NextPuzzleButton` (Task 13); `scaffoldToHintPolicy`/`ratingBandFromServed` (Task 10); WS05 `ChessBoardView` (`@/components/board`), `Skeleton`, `EmptyState`, `Button` (`@/ui`); `useApi`; `useQuery`; `useParams`/`useNavigate`; WS05 `useProfileSettings` (coachTone + board prefs) + `useProfile` (band); `crypto.randomUUID()`. Single-concept drill obtains its first item via `api.startSession({ clientRequestId: crypto.randomUUID(), maxItems: 1, mode: 'concept', conceptId })` (the unified DEC-X request, deps finding; returns `SessionItem[]` filtered to that concept). **Per REM-C8 the first drill `SessionItem` carries its served puzzle inline as `item.puzzle`, so the first puzzle needs NO `contentGetPuzzles` round-trip.** Only "Next puzzle" beyond the embedded one pulls a fresh puzzle via `api.getPuzzles({conceptId, ratingBand, excludePuzzleIds, limit:1})` (pure read, REM-D1), advancing `excludePuzzleIds` with seen ids.
- Produces: `function DrillScreen(): JSX.Element` (**default export**). States per §5.10.9: loading puzzle (board `Skeleton`) / solving / grading / correct (celebrate) / wrong (coach) / `'unclassified'` guard (EmptyState — sentinel is not drillable, DEC-G) / empty (no puzzle returned → `EmptyState nova="sleepy"`) / session-complete. Board `interactionMode="drill"`, oriented to solver via `sideToMove`. On a solved grade, increments local `solved`; "Next puzzle" pulls another puzzle and resets the controller; "Finish session" → `/learn`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/drill/__tests__/DrillScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '../../learn/__tests__/renderWithProviders';
import { makeFakeApiClient } from '../../learn/__tests__/fakeApiClient';
import DrillScreen from '../DrillScreen';
import type { SessionItem, PuzzleServeDTO } from '@chessiant/shared';

const nav = vi.fn();
let params: { conceptId: string } = { conceptId: 'fork' };
vi.mock('react-router-dom', async (orig) => ({
  ...(await orig<typeof import('react-router-dom')>()),
  useNavigate: () => nav, useParams: () => params,
}));
vi.mock('@/api/useSettings', () => ({ useProfileSettings: () => ({ coachTone: 'encouraging' }) }));
vi.mock('@/api/useProfile', () => ({ useProfile: () => ({ data: { estimatedRating: 1000, rating: { gamesRated: 5 } } }) }));
vi.mock('@/api/analytics', () => ({ analytics: { logEvent: vi.fn() } }));

const puzzle: PuzzleServeDTO = { puzzleId: 'p1', fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', sideToMove: 'w', ratingBand: '1000', themes: ['fork'] };
// REM-C8: the drill SessionItem embeds its served puzzle inline.
const sItem: SessionItem = { conceptId: 'fork', kind: 'drill', puzzleId: 'p1', puzzle, servedRating: 1000, ratingBand: '1000', scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: false, source: 'curriculum' };

describe('DrillScreen', () => {
  it('guards the unclassified sentinel', async () => {
    params = { conceptId: 'unclassified' };
    renderWithProviders(<DrillScreen />, { client: makeFakeApiClient() });
    expect(await screen.findByText(/not a planet you can drill/i)).toBeInTheDocument();
    params = { conceptId: 'fork' };
  });

  it('serves the embedded puzzle from startSession without a contentGetPuzzles round-trip', async () => {
    const client = makeFakeApiClient({
      startSession: async () => [sItem],
      gradeMove: async () => ({ status: 'solved', mastered: false }),
    });
    renderWithProviders(<DrillScreen />, { client });
    await waitFor(() => expect(screen.getByLabelText(/Drill progress/i)).toBeInTheDocument());
    const req = client.calls.startSession[0]![0] as Record<string, unknown>;
    expect(req).toMatchObject({ mode: 'concept', conceptId: 'fork', maxItems: 1 });
    expect(req.clientRequestId).toBeTypeOf('string');
    expect(client.calls.getPuzzles).toBeUndefined(); // embedded puzzle used; no extra fetch
  });

  it('shows empty state when no puzzle is available', async () => {
    const client = makeFakeApiClient({ startSession: async () => [], getPuzzles: async () => [] });
    renderWithProviders(<DrillScreen />, { client });
    expect(await screen.findByText(/All clear/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/DrillScreen.test.tsx`
Expected: FAIL with "Cannot find module '../DrillScreen'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/drill/DrillScreen.tsx
import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate, useParams } from 'react-router-dom';
import { useApi } from '@/api';
import { useProfileSettings } from '@/api/useSettings';
import { useProfile } from '@/api/useProfile';
import { useDrillController, type DrillItemInput } from './hooks/useDrillController';
import { DrillHints } from './components/DrillHints';
import { FeedbackPanel } from './components/FeedbackPanel';
import { DrillProgress } from './components/DrillProgress';
import { NextPuzzleButton } from './components/NextPuzzleButton';
import { scaffoldToHintPolicy, ratingBandFromServed } from './viewmodels/drillVM';
import { ChessBoardView } from '@/components/board';
import { Skeleton, EmptyState } from '@/ui';
import type { SessionItem, PuzzleServeDTO, ScaffoldLevel } from '@chessiant/shared';

const SENTINEL = 'unclassified';

function bandFor(profile: { estimatedRating?: number; rating?: { gamesRated?: number }; selfReportedRating?: number } | undefined): number {
  if (profile && (profile.rating?.gamesRated ?? 0) >= 3 && profile.estimatedRating != null) return Math.min(2800, Math.max(400, profile.estimatedRating));
  return 1000; // §12.7 cold-start default
}

export default function DrillScreen(): JSX.Element {
  const { conceptId = '' } = useParams();
  const navigate = useNavigate();
  const api = useApi();
  const settings = useProfileSettings();
  const profile = useProfile();
  const [excluded, setExcluded] = useState<string[]>([]);
  const [solved, setSolved] = useState(0);
  const [attempted, setAttempted] = useState(0);
  const [nonce, setNonce] = useState(0);

  const band = bandFor(profile.data as never);
  const ratingBand = ratingBandFromServed(band);

  const session = useQuery({
    queryKey: ['session', 'concept', conceptId],
    queryFn: () => api.startSession({ clientRequestId: crypto.randomUUID(), maxItems: 1, mode: 'concept', conceptId }),
    enabled: conceptId !== SENTINEL,
    staleTime: 0,
  });

  const firstItem: SessionItem | undefined = session.data?.find((i) => i.kind === 'drill');
  const embedded: PuzzleServeDTO | undefined = firstItem?.puzzle; // REM-C8

  // Only fetch a fresh puzzle when we've advanced past the embedded one (nonce > 0).
  const puzzleQ = useQuery({
    queryKey: ['puzzles', conceptId, ratingBand, nonce],
    queryFn: () => api.getPuzzles({ conceptId, ratingBand, excludePuzzleIds: excluded, limit: 1 }),
    enabled: conceptId !== SENTINEL && session.isSuccess && nonce > 0,
    staleTime: 0,
  });

  const puzzle: PuzzleServeDTO | undefined = nonce === 0 ? embedded : puzzleQ.data?.[0];
  const scaffoldLevel = (firstItem?.scaffoldLevel ?? 0) as ScaffoldLevel;
  const hintsAllowed = firstItem?.hintsAllowed ?? scaffoldLevel <= 1;
  const policy = useMemo(() => scaffoldToHintPolicy(scaffoldLevel, hintsAllowed), [scaffoldLevel, hintsAllowed]);

  const item: DrillItemInput | null = puzzle ? { conceptId, puzzle, scaffoldLevel, hintsAllowed, servedRating: firstItem?.servedRating ?? band } : null;
  const ctrl = useDrillController(
    item ?? { conceptId, puzzle: { puzzleId: '', fen: '8/8/8/8/8/8/8/8 w - - 0 1', sideToMove: 'w', ratingBand, themes: [] }, scaffoldLevel, hintsAllowed, servedRating: band },
    () => setSolved((s) => s + 1),
  );

  if (conceptId === SENTINEL) {
    return <EmptyState nova="oops" title="Calculation slip" body="That's not a planet you can drill — it's a calculation slip." />;
  }
  if (session.isLoading || (nonce > 0 && puzzleQ.isLoading)) return <div data-testid="drill-loading"><Skeleton shape="board" /></div>;
  if (!puzzle) return <EmptyState nova="sleepy" title="All clear" body="All clear — no puzzles right now. Come back soon, cadet." />;

  const goNext = () => { setExcluded((e) => [...e, puzzle.puzzleId]); setAttempted((a) => a + 1); setNonce((n) => n + 1); };

  return (
    <section aria-label={`Training: ${conceptId}`}>
      <DrillProgress solved={solved} attempted={attempted + (ctrl.phase === 'solving' ? 0 : 1)} ratingBand={puzzle.ratingBand} scaffoldLevel={scaffoldLevel} />
      <ChessBoardView position={ctrl.position} orientation={ctrl.orientation} interactionMode="drill"
        pieceSet={settings.pieceSet ?? 'cosmic'} boardTheme={settings.boardTheme ?? 'cosmic'}
        showCoordinates={settings.showCoordinates ?? true} showLegalMoveHints={settings.showLegalMoveHints ?? true}
        onPieceDrop={(from, to) => ctrl.onPieceDrop(from, to)} />
      <DrillHints policy={policy} hintLevel={ctrl.hintLevel} onReveal={ctrl.revealHint} />
      <FeedbackPanel phase={ctrl.phase} conceptId={conceptId} puzzleId={puzzle.puzzleId} lineUci={ctrl.lastFeedbackLine} coachTone={settings.coachTone} />
      {(ctrl.phase === 'correct' || ctrl.phase === 'wrong' || ctrl.phase === 'mastered') && (
        <NextPuzzleButton onNext={goNext} onFinish={() => navigate('/learn')} />
      )}
    </section>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/drill/__tests__/DrillScreen.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/drill/DrillScreen.tsx apps/web/src/features/drill/__tests__/DrillScreen.test.tsx
git commit -m "feat(ws12): DrillScreen — embedded-puzzle serve, server-graded drill, sentinel guard (DEC-D/DEC-G/REM-C8)"
```

---

## Task 15: Session view-model — progress + summary

**Files:**
- Create: `apps/web/src/features/review/viewmodels/sessionVM.ts`
- Test: `apps/web/src/features/review/__tests__/sessionVM.test.ts`

**Interfaces:**
- Consumes: `SessionItem` (`@chessiant/shared`).
- Produces:
  - `type SessionProgressVM = { index: number; total: number; ratio: number; currentSource: SessionItem['source'] | null }`
  - `function sessionProgress(items: SessionItem[], index: number): SessionProgressVM` — `ratio = total ? index/total : 0`; `currentSource = items[index]?.source ?? null`.
  - `type SessionSummaryVM = { itemsDone: number; planetsLiberated: number; stardust: number }`
  - `function summarize(outcomes: { mastered: boolean }[], stardustPerItem = 20): SessionSummaryVM` — `itemsDone = outcomes.length`; `planetsLiberated = count(mastered)`; `stardust = itemsDone * stardustPerItem`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/features/review/__tests__/sessionVM.test.ts
import { describe, it, expect } from 'vitest';
import { sessionProgress, summarize } from '../viewmodels/sessionVM';
import type { SessionItem } from '@chessiant/shared';

const item = (source: SessionItem['source']): SessionItem => ({
  conceptId: 'fork', kind: 'drill', puzzleId: 'p', servedRating: 1000, ratingBand: '1000',
  scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: false, source,
});

describe('sessionProgress', () => {
  it('computes ratio and current source', () => {
    const vm = sessionProgress([item('due'), item('weak'), item('curriculum')], 1);
    expect(vm.total).toBe(3);
    expect(vm.ratio).toBeCloseTo(1 / 3);
    expect(vm.currentSource).toBe('weak');
  });
  it('handles empty', () => {
    expect(sessionProgress([], 0)).toEqual({ index: 0, total: 0, ratio: 0, currentSource: null });
  });
});

describe('summarize', () => {
  it('counts liberated planets and stardust', () => {
    expect(summarize([{ mastered: true }, { mastered: false }, { mastered: true }])).toEqual({ itemsDone: 3, planetsLiberated: 2, stardust: 60 });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/review/__tests__/sessionVM.test.ts`
Expected: FAIL with "Cannot find module '../viewmodels/sessionVM'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/review/viewmodels/sessionVM.ts
import type { SessionItem } from '@chessiant/shared';

export interface SessionProgressVM { index: number; total: number; ratio: number; currentSource: SessionItem['source'] | null; }
export function sessionProgress(items: SessionItem[], index: number): SessionProgressVM {
  const total = items.length;
  return { index, total, ratio: total ? index / total : 0, currentSource: items[index]?.source ?? null };
}

export interface SessionSummaryVM { itemsDone: number; planetsLiberated: number; stardust: number; }
export function summarize(outcomes: { mastered: boolean }[], stardustPerItem = 20): SessionSummaryVM {
  return {
    itemsDone: outcomes.length,
    planetsLiberated: outcomes.filter((o) => o.mastered).length,
    stardust: outcomes.length * stardustPerItem,
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/review/__tests__/sessionVM.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/review/viewmodels/sessionVM.ts apps/web/src/features/review/__tests__/sessionVM.test.ts
git commit -m "feat(ws12): session progress + summary view-model"
```

---

## Task 16: `SessionSummary` + `SessionItemBadge`

**Files:**
- Create: `apps/web/src/features/review/components/SessionSummary.tsx`
- Create: `apps/web/src/features/review/components/SessionItemBadge.tsx`
- Test: `apps/web/src/features/review/__tests__/SessionSummary.test.tsx`

**Interfaces:**
- Consumes: WS05 `Nova` (`@/components/characters`), `Button`, `StarBurst` (`@/ui`); `SessionSummaryVM` (Task 15); `SessionItem['source']` (`@chessiant/shared`).
- Produces:
  - `function SessionSummary(props: { summary: SessionSummaryVM; onDone(): void }): JSX.Element` — Nova `cheer` + "Mission complete!" + `+{stardust} Stardust · {planetsLiberated} planet(s) liberated ✦` + a "Done" button → `onDone`.
  - `function SessionItemBadge(props: { source: SessionItem['source'] }): JSX.Element` — label/icon per source: `due`→"due ✦", `weak`→"weak ⚠", `curriculum`→"new 🪐".

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/review/__tests__/SessionSummary.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { SessionSummary } from '../components/SessionSummary';
import { SessionItemBadge } from '../components/SessionItemBadge';

describe('SessionSummary', () => {
  it('renders stardust + planets and fires onDone', async () => {
    const onDone = vi.fn();
    render(<SessionSummary summary={{ itemsDone: 6, planetsLiberated: 1, stardust: 120 }} onDone={onDone} />);
    expect(screen.getByText(/Mission complete/i)).toBeInTheDocument();
    expect(screen.getByText(/120 Stardust/)).toBeInTheDocument();
    expect(screen.getByText(/1 planet/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /done/i }));
    expect(onDone).toHaveBeenCalled();
  });
});

describe('SessionItemBadge', () => {
  it('labels each source', () => {
    const { rerender } = render(<SessionItemBadge source="due" />);
    expect(screen.getByText(/due/i)).toBeInTheDocument();
    rerender(<SessionItemBadge source="weak" />);
    expect(screen.getByText(/weak/i)).toBeInTheDocument();
    rerender(<SessionItemBadge source="curriculum" />);
    expect(screen.getByText(/new/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/review/__tests__/SessionSummary.test.tsx`
Expected: FAIL with "Cannot find module '../components/SessionSummary'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/review/components/SessionSummary.tsx
import { Nova } from '@/components/characters';
import { Button, StarBurst } from '@/ui';
import type { SessionSummaryVM } from '../viewmodels/sessionVM';

export function SessionSummary({ summary, onDone }: { summary: SessionSummaryVM; onDone(): void }): JSX.Element {
  const planets = `${summary.planetsLiberated} planet${summary.planetsLiberated === 1 ? '' : 's'} liberated ✦`;
  return (
    <div aria-label="Session summary">
      <StarBurst />
      <Nova mood="cheer" size="lg" />
      <h2>Mission complete!</h2>
      <p>+{summary.stardust} Stardust · {planets}</p>
      <Button variant="primary" onClick={onDone}>Done</Button>
    </div>
  );
}
```

```tsx
// apps/web/src/features/review/components/SessionItemBadge.tsx
import type { SessionItem } from '@chessiant/shared';
const LABEL: Record<SessionItem['source'], string> = { due: 'due ✦', weak: 'weak ⚠', curriculum: 'new 🪐' };
export function SessionItemBadge({ source }: { source: SessionItem['source'] }): JSX.Element {
  return <span aria-label="item source">{LABEL[source]}</span>;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/review/__tests__/SessionSummary.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/review/components/SessionSummary.tsx apps/web/src/features/review/components/SessionItemBadge.tsx apps/web/src/features/review/__tests__/SessionSummary.test.tsx
git commit -m "feat(ws12): SessionSummary + SessionItemBadge"
```

---

## Task 17: `useSessionRunner` — walk SessionItem[] routing lesson→drill

**Files:**
- Create: `apps/web/src/features/review/hooks/useSessionRunner.ts`
- Test: `apps/web/src/features/review/__tests__/useSessionRunner.test.tsx`

**Interfaces:**
- Consumes: `SessionItem` (`@chessiant/shared`); `summarize`, `sessionProgress`, `SessionProgressVM`, `SessionSummaryVM` (Task 15).
- Produces:
  - `type RunnerState = { current: SessionItem | null; progress: SessionProgressVM; done: boolean; summary: SessionSummaryVM | null }`
  - `function useSessionRunner(items: SessionItem[]): RunnerState & { advance(outcome: { mastered: boolean }): void }` — starts at index 0; `advance(outcome)` records the outcome and moves to the next item; when the last item is consumed, sets `done=true` and computes `summary` via `summarize`. `current` is `items[index] ?? null`. For an `isTeachFirst` lesson item, `current.kind === 'lesson'` so the screen routes to the lesson view before its drills (the runner itself does not branch — it just exposes `current`). Empty `items` → `done=true` immediately with a zero summary.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/review/__tests__/useSessionRunner.test.tsx
import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useSessionRunner } from '../hooks/useSessionRunner';
import type { SessionItem } from '@chessiant/shared';

const drill = (source: SessionItem['source']): SessionItem => ({
  conceptId: 'fork', kind: 'drill', puzzleId: 'p', servedRating: 1000, ratingBand: '1000',
  scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: false, source,
});
const lesson: SessionItem = { conceptId: 'pin', kind: 'lesson', servedRating: 1000, ratingBand: '1000', scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: true, source: 'curriculum' };

describe('useSessionRunner', () => {
  it('walks items and summarizes at the end', () => {
    const { result } = renderHook(() => useSessionRunner([lesson, drill('due')]));
    expect(result.current.current).toEqual(lesson);
    expect(result.current.progress.total).toBe(2);
    act(() => result.current.advance({ mastered: false }));
    expect(result.current.current).toEqual(drill('due'));
    act(() => result.current.advance({ mastered: true }));
    expect(result.current.done).toBe(true);
    expect(result.current.summary).toEqual({ itemsDone: 2, planetsLiberated: 1, stardust: 40 });
  });

  it('is immediately done for an empty session', () => {
    const { result } = renderHook(() => useSessionRunner([]));
    expect(result.current.done).toBe(true);
    expect(result.current.current).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/review/__tests__/useSessionRunner.test.tsx`
Expected: FAIL with "Cannot find module '../hooks/useSessionRunner'".

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/features/review/hooks/useSessionRunner.ts
import { useState } from 'react';
import { sessionProgress, summarize, type SessionProgressVM, type SessionSummaryVM } from '../viewmodels/sessionVM';
import type { SessionItem } from '@chessiant/shared';

export interface RunnerState { current: SessionItem | null; progress: SessionProgressVM; done: boolean; summary: SessionSummaryVM | null; }

export function useSessionRunner(items: SessionItem[]): RunnerState & { advance(outcome: { mastered: boolean }): void } {
  const [index, setIndex] = useState(0);
  const [outcomes, setOutcomes] = useState<{ mastered: boolean }[]>([]);
  const done = items.length === 0 || index >= items.length;
  const summary = done ? summarize(outcomes) : null;

  function advance(outcome: { mastered: boolean }) {
    setOutcomes((o) => [...o, outcome]);
    setIndex((i) => i + 1);
  }

  return {
    current: done ? null : (items[index] ?? null),
    progress: sessionProgress(items, index),
    done, summary, advance,
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/review/__tests__/useSessionRunner.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/review/hooks/useSessionRunner.ts apps/web/src/features/review/__tests__/useSessionRunner.test.tsx
git commit -m "feat(ws12): useSessionRunner walks SessionItem[] with summary"
```

---

## Task 18: `ReviewSessionScreen` — `/review` Mission runner (DEC-W folded)

**Files:**
- Create: `apps/web/src/features/review/ReviewSessionScreen.tsx`
- Test: `apps/web/src/features/review/__tests__/ReviewSessionScreen.test.tsx`

**Interfaces:**
- Consumes: `useSessionRunner` (Task 17); `SessionSummary`/`SessionItemBadge` (Task 16); WS05 `ProgressRing`, `EmptyState`, `Skeleton`, `Button` (`@/ui`), `Nova` (`@/components/characters`), `ChessBoardView` (`@/components/board`); `useApi`; `useQuery`; `useNavigate`; WS05 `analytics.logEvent` (`@/api/analytics`); `crypto.randomUUID()`. The session is loaded from the `['session', 'mission']` cache if present (set by `DueMissionButton.startSession`); if absent it calls `api.startSession({ clientRequestId: crypto.randomUUID(), maxItems: 12, mode: 'mission' })`. Emits `analytics.logEvent('session_started', { items })` on first successful load and `analytics.logEvent('session_completed', summary)` on completion. **Per REM-C8 each drill `SessionItem` carries its served puzzle inline as `current.puzzle`, so the runner needs NO `contentGetPuzzles` round-trip for session drills.** Per item: `kind:'lesson'` → render a "Begin transmission" prompt that navigates to `/learn/:conceptId`, plus an MVP "I've studied — drill it" button that advances; `kind:'drill'` → embed the drill loop by reusing `useDrillController` + board (import from `../drill/hooks/useDrillController`) over `current.puzzle`, and `advance({mastered})` when the controller reaches a terminal `correct`/`wrong`/`mastered` phase and the user taps "Next".
- Produces: `function ReviewSessionScreen(): JSX.Element` (**default export**). States per §5.10.10: loading / in-progress (per-item, with `ProgressRing` + `SessionItemBadge`) / complete (`SessionSummary` → `/learn`) / empty (Nova `sleepy` "All clear — your galaxy is safe.").

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/features/review/__tests__/ReviewSessionScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders } from '../../learn/__tests__/renderWithProviders';
import { makeFakeApiClient } from '../../learn/__tests__/fakeApiClient';
import ReviewSessionScreen from '../ReviewSessionScreen';
import type { SessionItem, PuzzleServeDTO } from '@chessiant/shared';

vi.mock('react-router-dom', async (orig) => ({ ...(await orig<typeof import('react-router-dom')>()), useNavigate: () => vi.fn() }));
vi.mock('@/api/useSettings', () => ({ useProfileSettings: () => ({ coachTone: 'encouraging' }) }));
vi.mock('@/api/analytics', () => ({ analytics: { logEvent: vi.fn() } }));

const puzzle: PuzzleServeDTO = { puzzleId: 'p1', fen: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', sideToMove: 'w', ratingBand: '1000', themes: ['fork'] };
const drill: SessionItem = { conceptId: 'fork', kind: 'drill', puzzleId: 'p1', puzzle, servedRating: 1000, ratingBand: '1000', scaffoldLevel: 0, hintsAllowed: true, isTeachFirst: false, source: 'due' };

describe('ReviewSessionScreen', () => {
  it('shows the empty state when the mission has no items', async () => {
    renderWithProviders(<ReviewSessionScreen />, { client: makeFakeApiClient({ startSession: async () => [] }) });
    expect(await screen.findByText(/All clear/i)).toBeInTheDocument();
  });

  it('renders the first item with its source badge using the embedded puzzle', async () => {
    const client = makeFakeApiClient({ startSession: async () => [drill] });
    renderWithProviders(<ReviewSessionScreen />, { client });
    await waitFor(() => expect(screen.getByLabelText('item source')).toHaveTextContent(/due/i));
    expect(client.calls.getPuzzles).toBeUndefined(); // embedded puzzle used (REM-C8)
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web vitest run src/features/review/__tests__/ReviewSessionScreen.test.tsx`
Expected: FAIL with "Cannot find module '../ReviewSessionScreen'".

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/features/review/ReviewSessionScreen.tsx
import { useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useApi } from '@/api';
import { useProfileSettings } from '@/api/useSettings';
import { analytics } from '@/api/analytics';
import { useSessionRunner } from './hooks/useSessionRunner';
import { SessionSummary } from './components/SessionSummary';
import { SessionItemBadge } from './components/SessionItemBadge';
import { useDrillController, type DrillItemInput } from '../drill/hooks/useDrillController';
import { ChessBoardView } from '@/components/board';
import { ProgressRing, EmptyState, Skeleton, Button } from '@/ui';
import { Nova } from '@/components/characters';
import type { PuzzleServeDTO } from '@chessiant/shared';

export default function ReviewSessionScreen(): JSX.Element {
  const api = useApi();
  const navigate = useNavigate();
  const settings = useProfileSettings();
  const sessionQ = useQuery({
    queryKey: ['session', 'mission'],
    queryFn: () => api.startSession({ clientRequestId: crypto.randomUUID(), maxItems: 12, mode: 'mission' }),
    staleTime: 0,
  });
  const items = sessionQ.data ?? [];
  const runner = useSessionRunner(items);
  const current = runner.current;

  const startedRef = useRef(false);
  useEffect(() => {
    if (sessionQ.isSuccess && !startedRef.current) { startedRef.current = true; analytics.logEvent('session_started', { items: items.length }); }
  }, [sessionQ.isSuccess, items.length]);

  const completedRef = useRef(false);
  useEffect(() => {
    if (runner.done && runner.summary && runner.summary.itemsDone > 0 && !completedRef.current) {
      completedRef.current = true; analytics.logEvent('session_completed', runner.summary);
    }
  }, [runner.done, runner.summary]);

  // REM-C8: drill puzzle is embedded on the SessionItem — no contentGetPuzzles round-trip.
  const puzzle: PuzzleServeDTO | undefined = current?.kind === 'drill' ? current.puzzle : undefined;
  const item: DrillItemInput | null = (current?.kind === 'drill' && puzzle)
    ? { conceptId: current.conceptId, puzzle, scaffoldLevel: current.scaffoldLevel, hintsAllowed: current.hintsAllowed, servedRating: current.servedRating }
    : null;
  const ctrl = useDrillController(
    item ?? { conceptId: current?.conceptId ?? '', puzzle: { puzzleId: '', fen: '8/8/8/8/8/8/8/8 w - - 0 1', sideToMove: 'w', ratingBand: '1000', themes: [] }, scaffoldLevel: 0, hintsAllowed: false, servedRating: 1000 },
    () => {},
  );

  if (sessionQ.isLoading) return <div data-testid="mission-loading"><Skeleton shape="board" /></div>;
  if (runner.done) {
    if (!runner.summary || runner.summary.itemsDone === 0) {
      return <EmptyState nova="sleepy" title="All clear" body="All clear — your galaxy is safe. Come back soon, cadet." />;
    }
    return <SessionSummary summary={runner.summary} onDone={() => navigate('/learn')} />;
  }
  if (!current) return <EmptyState nova="sleepy" title="All clear" body="All clear — your galaxy is safe." />;

  const terminal = ctrl.phase === 'correct' || ctrl.phase === 'wrong' || ctrl.phase === 'mastered';

  return (
    <section aria-label="Today's mission">
      <ProgressRing value={runner.progress.ratio} size={56} />
      <SessionItemBadge source={current.source} />
      {current.kind === 'lesson' ? (
        <div>
          <Nova mood="point" size="md" />
          <Button variant="primary" onClick={() => navigate(`/learn/${current.conceptId}`)}>Begin transmission</Button>
          <Button variant="ghost" onClick={() => runner.advance({ mastered: false })}>I've studied — drill it</Button>
        </div>
      ) : (
        <>
          {!puzzle ? <Skeleton shape="board" /> : (
            <ChessBoardView position={ctrl.position} orientation={ctrl.orientation} interactionMode="drill"
              pieceSet={settings.pieceSet ?? 'cosmic'} boardTheme={settings.boardTheme ?? 'cosmic'}
              showCoordinates={settings.showCoordinates ?? true} showLegalMoveHints={settings.showLegalMoveHints ?? true}
              onPieceDrop={(from, to) => ctrl.onPieceDrop(from, to)} />
          )}
          {terminal && <Button variant="primary" onClick={() => runner.advance({ mastered: ctrl.mastered })}>Next →</Button>}
        </>
      )}
    </section>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web vitest run src/features/review/__tests__/ReviewSessionScreen.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/review/ReviewSessionScreen.tsx apps/web/src/features/review/__tests__/ReviewSessionScreen.test.tsx
git commit -m "feat(ws12): ReviewSessionScreen mission runner with embedded puzzles + analytics (DEC-W/DEC-X/REM-C8/REM-E3)"
```

---

## Task 19: Full-suite verification + barrel exports for WS05 router

**Files:**
- Create: `apps/web/src/features/learn/index.ts`
- Create: `apps/web/src/features/drill/index.ts`
- Create: `apps/web/src/features/review/index.ts`
- Test: existing suite (no new test file).

**Interfaces:**
- Consumes: all screen default exports above.
- Produces: barrel re-exports so WS05's `router.tsx` imports stable paths and mounts default exports via `React.lazy`:
  - `learn/index.ts`: `export { default as GalaxyMapScreen } from './GalaxyMapScreen'; export { default as LessonScreen } from './LessonScreen';`
  - `drill/index.ts`: `export { default as DrillScreen } from './DrillScreen';`
  - `review/index.ts`: `export { default as ReviewSessionScreen } from './ReviewSessionScreen';`

> **Export-style note (stress-test followability):** every screen in this plan is a **default export**, so WS05's router can `React.lazy(() => import('@/features/learn/LessonScreen'))` directly, and the named re-exports in these barrels are convenience aliases for WS05's barrel-style imports. If WS05's router uses the named barrel form, it can `React.lazy(() => import('@/features/learn').then(m => ({ default: m.LessonScreen })))`. The deps finding flags that WS11 used named-only screen exports; this plan is unambiguously default-export and provides both the default export and the named barrel. Coordinate the exact form with WS05.

- [ ] **Step 1: Write the failing check (typecheck as the test)**

Run: `pnpm --filter web typecheck`
Expected: PASS already for prior tasks; this step adds the barrels and re-runs. (No RTL test; the verification is typecheck + full suite.)

- [ ] **Step 2: Create the barrels**

```ts
// apps/web/src/features/learn/index.ts
export { default as GalaxyMapScreen } from './GalaxyMapScreen';
export { default as LessonScreen } from './LessonScreen';
```

```ts
// apps/web/src/features/drill/index.ts
export { default as DrillScreen } from './DrillScreen';
```

```ts
// apps/web/src/features/review/index.ts
export { default as ReviewSessionScreen } from './ReviewSessionScreen';
```

- [ ] **Step 3: Run the full WS12 suite + typecheck + lint**

Run: `pnpm --filter web vitest run src/features/learn src/features/drill src/features/review`
Expected: PASS (all tasks' tests green).

Run: `pnpm --filter web typecheck && pnpm --filter web lint`
Expected: PASS (no type or lint errors in the three owned directories).

- [ ] **Step 4: Verify the build compiles the new screens**

Run: `pnpm --filter web build`
Expected: SUCCESS (Vite build completes; the new screens compile).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/learn/index.ts apps/web/src/features/drill/index.ts apps/web/src/features/review/index.ts
git commit -m "chore(ws12): barrel exports (default screens) for Learn/Drill/Review for WS05 router"
```

---

## Self-Review notes (coverage map)

- **Galaxy Map (§5.10.7):** Tasks 2–5 — planet states (locked/unlocked/learning/liberated), weak pulse (DEC-G excludes sentinel), due-count badge + "Start today's mission" (DEC-W) with the unified `{clientRequestId, maxItems, mode, conceptId}` start request (deps finding), lesson-first vs drill routing, all four screen states. `CurriculumItem` consumed from `@chessiant/shared` (REM-C9); the ApiClient adapts the backend `{nodes}` envelope (WS05's responsibility, deps finding).
- **Lesson (§5.10.8 / DEC-R):** Tasks 6–9 — SSE streaming with `tutorGenerateLesson` fallback (SSE frame parsing owned by WS05's ApiClient, deps finding), the §7.2 `ErrorEnvelope` error frame (REM-C5), `referenceAnswer` never received, worked-example stepper over engine `WorkedExample.caption` (REM-C9), comprehension check via `tutorGradeCheck` (`userAnswer` field, verdict→pass mapping in the ApiClient, deps finding), gated "Begin training", string-union `LessonLevel='beginner'` (REM-C7, NOT the numeric scaffold level — the frontend never sends `level: 0`), coachTone passthrough, `lesson_started`/`lesson_completed` analytics (REM-E3).
- **Drill (§5.10.9 / DEC-C/DEC-D/DEC-M/DEC-N/DEC-G + REM-C6/C8):** Tasks 10–14 — `PuzzleServeDTO` with no `movesUci`, drill puzzle served **inline on `SessionItem.puzzle`** (REM-C8, no extra round-trip), server-authoritative `learningGradeMove` (no local checking, never sends `correct`) returning `cardState?: ConceptCard` wire form (REM-C6, no bespoke `ConceptCardState`, `state` is canonical `MasteryState`), auto-play `expectedReplyUci`, scaffold→hint policy + `hintsUsed`, Nova drill coaching via **`tutorCoachDrill`** (the drill-tier endpoint, distinct from the analysis `tutorCoachMistake` owned by WS11), mastery celebration, sentinel guard, `drill_graded` analytics (REM-E3). `contentGetPuzzles` used only as a pure read for "Next puzzle" (REM-D1).
- **Review/Mission (§5.10.10 / DEC-W/DEC-X + REM-C8):** Tasks 15–18 — `SessionItem[]` walk (due/weak/curriculum) with embedded puzzles, lesson→drill routing, per-item progress + badges, end-of-session summary with Stardust + liberated planets, `session_started`/`session_completed` analytics (REM-E3). `learningGetReviewQueue`/`getReviewQueue` is Phase-2 and not on the MVP path (deps finding); the MVP runner uses `learningStartSession` exclusively.
- **Invariants:** drill never receives/uses `movesUci` (Task 11 test asserts no `movesUci`/no `correct`); chess.js used only for legality (Task 11 illegal-move test); all server calls via the typed fake injected through WS05's `ApiClientProvider`, with shared MSW handlers + fixtures from `@chessiant/testkit` (REM-B2); canonical wire types consumed from `@chessiant/shared` only (REM-B1), never re-declared, never imported from another plan's source (REM-C2); MSW is TEST-ONLY — app code uses the real WS05 ApiClient from day one, with no Wave-4 wiring step (stress-test finding); `ErrorCode` uses `RESOURCE_EXHAUSTED` per §7.2 (REM-C1, followability finding).
- **Ownership / conventions:** every file is under `features/learn|drill|review` with the canonical per-feature layout and default-export screens (REM-G5, deps/followability findings on screen export style + per-feature layout); WS05 components imported via the `@/ui`/`@/components/*` barrels; `useApi()`/`ApiClientProvider`/`analytics`/`useProfileSettings`/`useProfile` consumed from WS05 by their canonical names from `@/api` (deps finding — NOT `useApiClient`/`@/lib/apiClientContext`); router registration deferred to WS05 (barrels in Task 19); the `CurriculumNode→CurriculumItem` and `getReviewQueue` adapters, the SSE/ApiClient transport, App Check init, character art, and `errorCopy`/`ErrorState` ownership are WS05's (REM-E2/REM-G3, deps findings); i18n deferred — English-only copy, `coachTone` passed but not `locale` (REM-G1); plan internally phased A/B and splittable across two agents (REM-F4).
