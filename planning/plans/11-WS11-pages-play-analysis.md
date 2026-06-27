# WS11 — Frontend Pages — Play & Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (Foundation — `@chessiant/shared` canonical types/DTOs incl. `ErrorEnvelope`/`ErrorCode` per REM-C1, `AnalyzedMove` with `san`, `Game.gameId`, `GameAnalysis.analyzedAt`, `PlayPersistGameRequest`/`PlayPersistGameResponse`, `AnalysisGetResponse`, `AnalysisRerunResponse`, the `Villain` type + `villainForElo` roster per REM coverage decision, `theme` tokens; **and `@chessiant/testkit`** — the single home for shared web test infra: MSW handler factory, `FakeMoveProvider` re-export, canonical fixtures, per REM-B2), WS05 (Frontend Design System & Shell — `@/ui` component-library barrel + `@/components/board`/`@/components/characters` barrels per REM-G5, `@/lib/apiClient` `ApiClient` + the `ApiClientProvider`/`useApi()` context, `@/lib/engine/moveProviderClient` browser move-provider client per REM-D2, Zustand `@/store`, `@/api/useProfile`, `@/lib/fenUtils`, `@/lib/analytics`, router, App Check init per REM-E2), WS08 (Play & Analysis Backend — `playPersistGame`, `analysisGet`, `analysisRerun` callables consumed through WS05's `ApiClient`), WS04 (Engine — `MoveProvider`/`FakeMoveProvider` consumed via WS05's browser `moveProviderClient` and via `@chessiant/testkit`). WS09 (`tutorCoachMistake`) is **not** a hard dependency: the Analysis screen's mistake explanations are read from the persisted `GameAnalysis.mistakes[].explanation` (assembled server-side by WS08 using WS09's labeler), so WS11 never calls a tutor endpoint directly.

**Goal:** Build the two interactive game screens of Chessiant — the client-direct Play screen (Battle vs an evil alien) and the post-game Analysis screen (Nova's battle debrief) — plus their setup/controller/view-model glue, fully test-driven against the `@chessiant/testkit` MSW handlers / a mocked `ApiClient` and the `@chessiant/testkit` `FakeMoveProvider`.

**Architecture:** Both features live under `apps/web/src/features/{play,analysis}/**` and are pure consumers of WS05 building blocks. Per-feature layout follows REM-G5: `features/<x>/{components,hooks,api,routes,__tests__}` plus the route screen, controller hook and `viewmodels.ts` at the feature root. Play orchestrates a **client-direct** move loop (`chess.js` for legality + WS05 `moveProviderClient.getMove` for the alien's reply, with failover/blunder injection living entirely inside WS05/WS04 per DEC-K/DEC-L) and persists once at the end via `apiClient.persistGame` (DEC-K/DEC-F). Analysis reads `apiClient.getAnalysis(gameId)` with TanStack Query polling until the `analysisJobs` status is terminal (DEC-E), renders classification badges + a mistake navigator with Nova coaching, and offers `apiClient.rerunAnalysis` on failure. Server is authoritative for persistence, analysis, rating and FSRS; the client never writes `Game`/`GameAnalysis`/`AnalysisJob`/`PlayerProfile` and never computes a rating. The screens import the **real** WS05 `ApiClient` in app code from day one; MSW (from `@chessiant/testkit`) intercepts only in tests — there is no separate "Wave-4 wiring" step (stress remediation).

**Tech Stack:** React 18, Vite 5, TypeScript 5 (strict + `noUncheckedIndexedAccess` + `exactOptionalPropertyTypes`), TanStack Query v5, Zustand v4, Framer Motion (`motion`), react-chessboard v5 (MIT), chess.js v1 (BSD-2), react-router-dom v6, Vitest + @testing-library/react + @testing-library/user-event, `@chessiant/shared`, `@chessiant/testkit`. License watch: avoid chessground (GPL); react-chessboard is MIT.

## Global Constraints

- **Stack pins:** Node 20; pnpm; TypeScript 5 `strict` + `noUncheckedIndexedAccess` + `exactOptionalPropertyTypes`; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (`motion`); react-chessboard v5 (MIT); chess.js v1 (BSD-2); Firebase web SDK v10; Vitest + Testing Library.
- **Ownership (this plan's row):** WS11 owns ONLY `apps/web/src/features/play/**` and `apps/web/src/features/analysis/**`. It NEVER edits files outside these directories. In particular WS11 NEVER edits `apps/web/src/ui/**`, `apps/web/src/components/**`, `apps/web/src/lib/**`, `apps/web/src/api/**`, `apps/web/src/store/**`, the router, `firebase.json`, `packages/shared/**`, or `packages/testkit/**`. Anything missing from `@chessiant/shared` is a **WS01 change-request** (flagged at the wave boundary — see the upstream-additions list below); anything missing from `@chessiant/testkit` is a **WS01 change-request**; any missing UI primitive / board component / `ApiClient` method / Zustand slice / query hook / view-model helper is a **WS05 change-request** — WS11 only consumes them.
- **Upstream additions this plan depends on (already remediated; consume, do not author):**
  - `Villain` type + `villainForElo(elo)` roster live in **`@chessiant/shared`** (WS01), not in WS05. WS11 imports them from `@chessiant/shared` (coverage remediation).
  - Canonical `AnalyzedMove` includes **`san: string`** (and `winPctDrop`, `phase`), populated by WS08 in `analyzeGame`. WS11 reads `m.san` directly; it does NOT derive SAN client-side (deps remediation).
  - Canonical `Game` uses **`gameId`** (not `id`); it has `startedAt`/`endedAt` but **no `createdAt`** and **no `accuracyPct`** (those are not on `Game`; accuracy lives on `GameAnalysis`). WS11's types never re-declare `Game` and never read `Game.createdAt`/`Game.accuracyPct` (deps remediation).
  - Canonical `GameAnalysis` timestamp field is **`analyzedAt`** (not `createdAt`). WS11 reads `analyzedAt` (deps remediation).
  - `ErrorCode` is the **10-member §7.2 superset using `RESOURCE_EXHAUSTED`** (`UNAUTHENTICATED|PERMISSION_DENIED|INVALID_ARGUMENT|NOT_FOUND|ALREADY_EXISTS|FAILED_PRECONDITION|RESOURCE_EXHAUSTED|DEADLINE_EXCEEDED|UNAVAILABLE|INTERNAL`); `ErrorEnvelope` is the §7.2 verbatim shape `{ code, message, field?, reason?, retryable, retryAfterMs?, requestId }` (REM-C1). The `ApiError` class on the client maps from it.
- **State boundary (DEC, §5.0/§5.3):** TanStack Query owns all server state (`PlayerProfile`, `Game`, `GameAnalysis`); Zustand (WS05 `useStore`) owns ephemeral board/UI state. Never copy server state into Zustand.
- **chess.js is the sole client-side legality authority.** It is never the source of truth for grading, opponent strength, or analysis.
- **Server authority is absolute** for puzzles, grading, ratings, FSRS, and analysis. The client never writes `Game`, `GameAnalysis`, `AnalysisJob`, or `PlayerProfile`; the only client Firestore write anywhere is `UPDATE users/{uid}.settings` (not in this plan).
- **Play move loop is CLIENT-DIRECT (DEC-K):** bot moves computed in-browser via WS05 `moveProviderClient` (browser engine entry per REM-D2; failover + blunder injection are inside WS05/WS04, not WS11); no per-move server round-trip; persist once at end via `playPersistGame`. `<1500ms` move target.
- **Endpoint names are exactly DEC-Q:** `persistGame→playPersistGame`, `getAnalysis→analysisGet`, `rerunAnalysis→analysisRerun`, `getProfile→profileGet`. The ApiClient maps 1:1 to those callables. The `persistGame` request is the canonical **`PlayPersistGameRequest`** `{ clientRequestId, movesUci, startFen?, userColor, result, botStrengthElo, endedAt, hadTakeback?, strengthOverridden? }` (NO `pgn` — WS08 re-derives PGN server-side) and returns **`PlayPersistGameResponse`** `{ gameId, status, movesPersisted, analysisQueued }` (deps remediation).
- **Theme is presentational only (DEC-THEME):** evil-alien opponents (`villainForElo`), Nova's debrief, "battle"/"debrief" vocabulary — never alters a data contract or harms accessibility.
- **App Check (REM-E2):** the client App Check provider (reCAPTCHA Enterprise) is initialized by WS05 in `@/lib/firebase`; enforcement is in the WS03 callable wrappers (default OFF in dev/emulator/test). WS11 does nothing for App Check beyond calling the real `ApiClient`.
- **Analytics (REM-E3):** WS11 calls the thin WS05 client util `analytics.logEvent(name, payload)` at the named §14.5 events — `game_started` (PlayScreen first user move / battle entry), `game_finished` (on finalize). No third-party analytics in MVP.
- **i18n deferred (REM-G1):** MVP is English-only. All copy is authored in English; no i18n machinery, no language picker. `locale` defaults to `'en'` and is not handled here.
- **MSW is TEST-ONLY (stress remediation):** WS11 screens import the real WS05 `ApiClient` in app code. Tests use the `@chessiant/testkit` MSW handler factory and/or an injected mock `ApiClient`. No MSW or mock client ever ships in app code; there is no separate live-wiring step.
- **TDD:** each task = write failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). Frontend tests run under Vitest + RTL with the `@chessiant/testkit` MSW handlers / a mocked `ApiClient` and the `@chessiant/testkit` `FakeMoveProvider`; never call a live engine or backend in unit tests.
- **Definition of Done (whole app):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; `pnpm --filter web build` succeeds; the hermetic Playwright happy-path e2e (owned by WS14, run entirely against the Emulator Suite with the testkit puzzle fixture + `FakeLLMProvider` + `FakeMoveProvider` per REM-F3) is green. This plan's slice contributes the Play + Analysis screens to that path.

---

## Architecture: consumed surface from WS01 / WS05 / WS08 / testkit

WS11 consumes these **exact** signatures. They are produced by upstream plans; WS11 imports them and never redefines them.

**From `@chessiant/shared` (WS01) — canonical types (PRD §4 / §10.1, with REM remediations applied):**

```ts
// classification enum (DEC-H)
type Classification = 'best' | 'good' | 'inaccuracy' | 'mistake' | 'blunder';

interface AnalyzedMove {
  ply: number;
  fenBefore: string;
  playedUci: string;
  bestUci: string;
  san: string;                   // REM: populated server-side by WS08 analyzeGame
  evalBeforeCp: number | null;   // White POV, int|null (null on mate, DEC-I)
  evalAfterCp: number | null;
  mateBefore: number | null;     // signed mate count
  mateAfter: number | null;
  winPctBefore: number;          // mover POV 0..100
  winPctAfter: number;
  winPctDrop: number;
  classification: Classification;
  phase: 'opening' | 'middlegame' | 'endgame';
}

interface Mistake {
  ply: number;
  fenBefore: string;
  playedUci: string;
  bestUci: string;
  winPctDrop: number;
  conceptId: string;             // 'unclassified' sentinel allowed (DEC-G)
  confidence: number;
  explanation: string;           // Nova markdown, <=240 chars (assembled by WS08 via the labeler)
}

interface GameAnalysis {
  gameId: string;
  perMove: AnalyzedMove[];
  mistakes: Mistake[];           // top N=6, mistake|blunder only, deduped (DEC-H)
  acpl: number;
  accuracyPct: number;           // 1 dp
  analyzedAt: number;            // REM: canonical name (NOT createdAt)
}

type AnalysisJobStatus = 'queued' | 'analyzing' | 'labeling' | 'profiling' | 'complete' | 'failed';

interface Game {
  gameId: string;                // REM: canonical PK name (NOT id)
  uid: string;
  pgn: string;
  movesUci: string[];
  result: 'white' | 'black' | 'draw';
  userColor: 'white' | 'black';
  botStrengthElo: number;
  status: 'finished';            // MVP only (DEC-F)
  startedAt: number;
  endedAt: number;
  // NOTE: no createdAt, no accuracyPct on Game (accuracy lives on GameAnalysis)
}

interface PlayerProfile {
  rating: { rating: number; rd: number; gamesRated: number; lastRatingPeriodAt: number; seeded: boolean };
  estimatedRating: number;
  ratingConfidence: number;
  conceptStrengths: Record<string, { weaknessScore: number; sampleCount: number; lastObservedAt: number; sources?: { games: number; drills: number } }>;
  calibration?: { selfReportedRating: number | null; puzzleRatingEstimate: number | null; completedAt: number | null };
}

interface UserSettings { /* DEC-P; not read in this plan */ }

// Play persistence wire contract (DEC-Q / WS08 / REM)
interface PlayPersistGameRequest {
  clientRequestId: string;       // idempotency key — WS11 generates a stable UUID per game
  movesUci: string[];
  startFen?: string;
  userColor: 'white' | 'black';
  result: 'white' | 'black' | 'draw';
  botStrengthElo: number;
  endedAt: number;               // epoch ms
  hadTakeback?: boolean;
  strengthOverridden?: boolean;
}
interface PlayPersistGameResponse { gameId: string; status: 'finished'; movesPersisted: number; analysisQueued: boolean; }

// Analysis read wire contract (DEC-Q)
interface AnalysisGetResponse { status: AnalysisJobStatus; analysis?: GameAnalysis; }
interface AnalysisRerunResponse { status: AnalysisJobStatus; }
```

**From `@chessiant/shared` (WS01) — villain roster (PRD §5.4.5; OWNED BY WS01 per remediation):**

```ts
interface Villain { id: string; name: string; menace: 1|2|3|4|5|6; taunt: string; portrait: React.ComponentType<{ size?: number; mood?: string }>; bandLabel: string; }
function villainForElo(elo: number): Villain;
```

**From WS05 `src/lib/apiClient.ts` — `ApiClient` (subset this plan uses, DEC-Q; signatures match the WS01 DTOs verbatim per remediation):**

```ts
class ApiError extends Error {
  constructor(public code: ErrorCode, public status: number, message: string, public reason?: string, public retryAfterMs?: number, public requestId?: string);
}
type ErrorCode = 'UNAUTHENTICATED'|'PERMISSION_DENIED'|'INVALID_ARGUMENT'|'NOT_FOUND'|'ALREADY_EXISTS'|'FAILED_PRECONDITION'|'RESOURCE_EXHAUSTED'|'DEADLINE_EXCEEDED'|'UNAVAILABLE'|'INTERNAL';

interface ApiClient {
  getProfile(): Promise<PlayerProfile>;
  persistGame(req: PlayPersistGameRequest): Promise<PlayPersistGameResponse>;
  getAnalysis(gameId: string): Promise<AnalysisGetResponse>;
  rerunAnalysis(req: { gameId: string }): Promise<AnalysisRerunResponse>;
}
```

> WS11 obtains the live client inside screens via WS05's `useApi()` hook from `@/api/ApiClientProvider` (the real `ApiClient` is provided app-wide by `ApiClientProvider`). For unit tests the screens accept an injected `client?: ApiClient` prop so a mock can be passed without a provider.

**From WS05 `src/lib/engine/moveProviderClient.ts` (DEC-K/DEC-U; browser entry per REM-D2). WS05 re-exports the engine types from `@chessiant/engine` verbatim, so the shapes below are the canonical WS04 ones:**

```ts
interface GetMoveOpts { targetElo: number; moveTimeMs?: number; depth?: number; signal?: AbortSignal; gameId: string; ply: number; }
interface MoveResult { uci: string; evalCp?: number; mate?: number; ponderUci?: string; provider?: 'chess-api'|'wasm'|'stockfish-wasm'; depth?: number; blunderInjected?: boolean; }
const moveProviderClient: { getMove(fen: string, opts: GetMoveOpts): Promise<MoveResult>; };
```

**From WS05 `src/store/index.ts` — Zustand `useStore` (selectors used here):** `position`, `orientation`, `arrows`, `highlights`, `setPosition`, `setArrows`, `setHighlights`, `resetBoard`, `setActiveProvider`, `pushToast`. (PRD §5.3.)

**From WS05 `@/ui` (component-library barrel, REM-G5):** `Button`, `Card`, `Modal`, `Skeleton`, `Badge`, `Pill`, `Slider`, `Toggle`, `EmptyState`, `ErrorState`. **From WS05 `@/components/board`:** `ChessBoardView` (props per §5.8; its root carries `data-testid="chess-board-view"`), `EvalBar` (props `{ cp: number | null; mate: number | null }` per DEC-I), `MoveList`, `PromotionDialog`, `CapturedTray`, `BoardArrows`. **From WS05 `@/components/characters`:** `Nova` (`mood` prop), `CoachBubble`, `Avatar` (`who`, `mood`). **From WS05 `@/api/useProfile`:** `useProfile()` (wraps `['profile', uid]`). **From WS05 `@/lib/analytics`:** `analytics.logEvent(name, payload)`. WS11 adds its own feature-local query hooks for analysis (see Task 7).

**From WS05 `src/lib/fenUtils.ts`:** `winPctFromCpMate(cp: number|null, mate: number|null): number` (DEC-I), `uciToSquares(uci: string): { from: Square; to: Square }`, `materialDelta(fen: string): number`.

**From `@chessiant/testkit` (WS01, REM-B2) — shared web test infra (imported, never re-invented):**

```ts
// MSW server + handler factory typed against @chessiant/shared DTOs
import { makeMswServer, makeHandlers } from '@chessiant/testkit/msw';
// deterministic move provider (re-exported from @chessiant/engine's FakeMoveProvider)
import { FakeMoveProvider } from '@chessiant/testkit';
// canonical fixtures
import { SAMPLE_GAME_ANALYSIS, SAMPLE_PLAYER_PROFILE } from '@chessiant/testkit/fixtures';
```

---

## File Structure

Every file below is inside this plan's two owned directories. Per REM-G5 the per-feature layout is `features/<x>/{components,hooks,api,routes,__tests__}` plus the screen/controller/view-model files at the feature root. WS11 owns NO files under `features/__testutils__/`; all shared web test infrastructure (MSW, fakes, fixtures, render helper) comes from `@chessiant/testkit` (REM-B2), so this plan no longer authors a local mock-ApiClient / fake-MoveProvider / fixtures module. A thin **feature-local** RTL render helper that composes the providers WS11 needs is the only test utility this plan creates, and it lives inside the owned `play/` tree.

```
apps/web/src/features/play/
  types.ts                         # feature-local view-model types (PlayControllerState, GameOverInfo, novaLineFor)
  types.test.ts
  usePlayController.ts             # the client-direct move-loop controller hook
  usePlayController.test.ts
  PlaySetupScreen.tsx              # /play   (default export)
  PlaySetupScreen.test.tsx
  PlayScreen.tsx                   # /play/:gameId   (default export)
  PlayScreen.test.tsx
  index.ts                         # feature barrel (named + default re-exports for the WS05 router)
  index.test.ts
  components/
    VillainPicker.tsx              # strength slider -> villainForElo morph
    VillainPicker.test.tsx
    ColorPicker.tsx                # white/black/random
    ColorPicker.test.tsx
    GameControls.tsx               # Resign / New Game / Flip
    GameControls.test.tsx
    GameOverDialog.tsx             # result + Nova one-liner + debrief/rematch CTAs
    GameOverDialog.test.tsx
    OpponentHeader.tsx             # villain avatar + name + menace + thinking state
    OpponentHeader.test.tsx
  __tests__/
    renderWithProviders.tsx        # feature-local QueryClientProvider + MemoryRouter wrapper (composes testkit MSW where needed)

apps/web/src/features/analysis/
  types.ts                         # feature-local view-model types (MoveListItemVM, MistakeVM, AccuracySummaryVM)
  viewmodels.ts                    # pure dto->vm mappers (toMoveListVM, toMistakeVMs, toAccuracySummary)
  viewmodels.test.ts
  useAnalysis.ts                   # TanStack Query hook with polling until terminal (DEC-E)
  useAnalysis.test.ts
  AnalysisScreen.tsx               # /analysis/:gameId   (default export)
  AnalysisScreen.test.tsx
  index.ts                         # feature barrel (named + default re-exports for the WS05 router)
  index.test.ts
  components/
    ClassificationBadge.tsx        # icon+label+color per classification (DEC-H)
    ClassificationBadge.test.tsx
    AnalysisMoveList.tsx           # SAN pairs + badges; click -> jump board
    AnalysisMoveList.test.tsx
    MistakeNavigator.tsx           # prev/next over mistakes; arrows + CoachBubble
    MistakeNavigator.test.tsx
    AccuracySummary.tsx            # accuracy% / acpl / counts
    AccuracySummary.test.tsx
```

> The render helper at `features/play/__tests__/renderWithProviders.tsx` is the only test utility WS11 authors, and it lives unambiguously inside the owned `play/**` tree. Analysis tests import it via `../../play/__tests__/renderWithProviders`. The MSW server/handlers, the `FakeMoveProvider`, and all data fixtures come from `@chessiant/testkit` (REM-B2) — this plan never creates its own.

---

## Task 1: Feature-local render helper (provider wrapper; consumes testkit)

**Files:**
- Create: `apps/web/src/features/play/__tests__/renderWithProviders.tsx`
- Test: `apps/web/src/features/play/__tests__/renderWithProviders.test.tsx`

**Interfaces:**
- Consumes: `@testing-library/react` `render`, TanStack Query `QueryClient`/`QueryClientProvider`, `react-router-dom` `createMemoryRouter`/`RouterProvider`; the WS05 `ApiClientProvider` from `@/api/ApiClientProvider`; `@chessiant/testkit` fixtures (`SAMPLE_PLAYER_PROFILE`) only inside the helper's own test.
- Produces:
  - `renderWithProviders(ui: React.ReactElement, opts?: { route?: string; path?: string; queryClient?: QueryClient; client?: ApiClient }): RenderResult & { queryClient: QueryClient }` — wraps `ui` in a fresh `QueryClient` (retry off), a `createMemoryRouter` at `path`/`route`, and, when an `ApiClient` is supplied, the WS05 `ApiClientProvider`.

This replaces the previously-planned local `renderWithProviders.tsx` under `features/__testutils__/`; the helper is now feature-local and composes the WS05 provider so screens that use `useApi()` resolve the injected client.

- [ ] **Step 1: Write the failing test**

```tsx
// renderWithProviders.test.tsx
import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import { useParams } from 'react-router-dom';
import { renderWithProviders } from './renderWithProviders';

function Probe() {
  const { gameId } = useParams();
  return <div data-testid="probe">{gameId}</div>;
}

describe('renderWithProviders', () => {
  it('mounts the ui at the given route with router + query providers', () => {
    const { queryClient } = renderWithProviders(<Probe />, { path: '/play/:gameId', route: '/play/g7' });
    expect(screen.getByTestId('probe')).toHaveTextContent('g7');
    expect(queryClient).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/__tests__/renderWithProviders.test.tsx`
Expected: FAIL — `Cannot find module './renderWithProviders'`.

- [ ] **Step 3: Write minimal implementation**

```tsx
import React from 'react';
import { render, type RenderResult } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { ApiClientProvider } from '../../../api/ApiClientProvider';
import type { ApiClient } from '../../../lib/apiClient';

export function renderWithProviders(
  ui: React.ReactElement,
  opts: { route?: string; path?: string; queryClient?: QueryClient; client?: ApiClient } = {},
): RenderResult & { queryClient: QueryClient } {
  const queryClient = opts.queryClient ?? new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const path = opts.path ?? '/';
  const route = opts.route ?? '/';
  const router = createMemoryRouter([{ path, element: ui }], { initialEntries: [route] });
  const tree = opts.client
    ? <ApiClientProvider client={opts.client}><RouterProvider router={router} /></ApiClientProvider>
    : <RouterProvider router={router} />;
  const result = render(<QueryClientProvider client={queryClient}>{tree}</QueryClientProvider>);
  return { ...result, queryClient };
}
```

> If WS05's `ApiClientProvider` prop name for the injected client differs (e.g. `value` instead of `client`), adapt this call to WS05's actual prop — it is the only integration coupling here and is read from WS05's published signature at implementation time. Screens in this plan also accept an injected `client?` prop, so tests that prefer prop-injection over the provider can skip `opts.client`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/play/__tests__/renderWithProviders.test.tsx`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/__tests__/renderWithProviders.tsx apps/web/src/features/play/__tests__/renderWithProviders.test.tsx
git commit -m "test(web): add feature-local renderWithProviders wrapper (testkit-backed)"
```

---

## Task 2: Analysis view-model types + pure mappers

**Files:**
- Create: `apps/web/src/features/analysis/types.ts`
- Create: `apps/web/src/features/analysis/viewmodels.ts`
- Test: `apps/web/src/features/analysis/viewmodels.test.ts`

**Interfaces:**
- Consumes: `GameAnalysis`, `AnalyzedMove`, `Mistake`, `Classification` (`@chessiant/shared`); `uciToSquares` (WS05 `@/lib/fenUtils`); `SAMPLE_GAME_ANALYSIS` (`@chessiant/testkit/fixtures`) in tests.
- Produces:
  - `type Square = string`
  - `type MoveListItemVM = { ply: number; moveNo: number; side: 'white'|'black'; san: string; uci: string; fenBefore: string; classification: Classification }`
  - `type MistakeVM = { ply: number; index: number; total: number; conceptId: string; isUnclassified: boolean; explanation: string; winPctDrop: number; bestArrow: { from: Square; to: Square }; playedArrow: { from: Square; to: Square }; fenBefore: string }`
  - `type AccuracySummaryVM = { accuracyPct: number; acpl: number; mistakeCount: number; blunderCount: number; inaccuracyCount: number }`
  - `function toMoveListVM(analysis: GameAnalysis): MoveListItemVM[]` — reads `m.san` directly (canonical AnalyzedMove now carries `san`)
  - `function toMistakeVMs(analysis: GameAnalysis): MistakeVM[]`  // 'unclassified' shown but flagged not-drillable (DEC-G)
  - `function toAccuracySummary(analysis: GameAnalysis): AccuracySummaryVM`

> Tests use the testkit `SAMPLE_GAME_ANALYSIS` fixture (REM-B2 / ambiguity remediation: one owned `GameAnalysis` literal shared across WS08 + WS11 so the two suites cannot drift on field presence / mate encoding). The assertions below assume that fixture contains a first move `e4` classified `best` at `ply 0`, and one `blunder` `Qd2` at `ply 33` with `playedUci 'd1d2'`, `bestUci 'f1e1'`, `winPctDrop 33`, `conceptId 'backRankMate'`, `accuracyPct 78.0`, `acpl 64`. If the committed fixture differs, read its actual values and assert against them — never hand-roll a divergent literal.

- [ ] **Step 1: Write the failing test**

```ts
// viewmodels.test.ts
import { describe, it, expect } from 'vitest';
import { toMoveListVM, toMistakeVMs, toAccuracySummary } from './viewmodels';
import { SAMPLE_GAME_ANALYSIS } from '@chessiant/testkit/fixtures';

const A = SAMPLE_GAME_ANALYSIS;

describe('analysis viewmodels', () => {
  it('toMoveListVM derives move number and side from ply and reads san from the analyzed move', () => {
    const vm = toMoveListVM(A);
    expect(vm[0]).toMatchObject({ ply: 0, moveNo: 1, side: 'white', san: 'e4', classification: 'best' });
  });

  it('toMistakeVMs indexes, totals and builds arrows from uci', () => {
    const vm = toMistakeVMs(A);
    expect(vm.length).toBeGreaterThan(0);
    expect(vm[0]).toMatchObject({ index: 0, total: vm.length, conceptId: 'backRankMate', isUnclassified: false, winPctDrop: 33 });
    expect(vm[0].bestArrow).toEqual({ from: 'f1', to: 'e1' });
    expect(vm[0].playedArrow).toEqual({ from: 'd1', to: 'd2' });
  });

  it('toMistakeVMs flags the unclassified sentinel as not drillable (DEC-G)', () => {
    const withUnc: typeof A = { ...A, mistakes: [{ ...A.mistakes[0]!, conceptId: 'unclassified' }] };
    expect(toMistakeVMs(withUnc)[0]!.isUnclassified).toBe(true);
  });

  it('toAccuracySummary counts classifications and copies accuracy/acpl', () => {
    const s = toAccuracySummary(A);
    expect(s).toMatchObject({ accuracyPct: 78.0, acpl: 64, blunderCount: 1 });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/viewmodels.test.ts`
Expected: FAIL — `Cannot find module './viewmodels'`.

- [ ] **Step 3: Write minimal implementation**

`types.ts`:

```ts
import type { Classification } from '@chessiant/shared';
export type Square = string;
export interface MoveListItemVM { ply: number; moveNo: number; side: 'white'|'black'; san: string; uci: string; fenBefore: string; classification: Classification; }
export interface MistakeVM { ply: number; index: number; total: number; conceptId: string; isUnclassified: boolean; explanation: string; winPctDrop: number; bestArrow: { from: Square; to: Square }; playedArrow: { from: Square; to: Square }; fenBefore: string; }
export interface AccuracySummaryVM { accuracyPct: number; acpl: number; mistakeCount: number; blunderCount: number; inaccuracyCount: number; }
```

`viewmodels.ts` (per PRD §5.10.6 + §10.1):

```ts
import type { GameAnalysis } from '@chessiant/shared';
import { uciToSquares } from '../../lib/fenUtils';
import type { MoveListItemVM, MistakeVM, AccuracySummaryVM } from './types';

export function toMoveListVM(a: GameAnalysis): MoveListItemVM[] {
  return a.perMove.map((m) => ({
    ply: m.ply, moveNo: Math.floor(m.ply / 2) + 1, side: m.ply % 2 === 0 ? 'white' : 'black',
    san: m.san, uci: m.playedUci, fenBefore: m.fenBefore, classification: m.classification,
  }));
}

export function toMistakeVMs(a: GameAnalysis): MistakeVM[] {
  const total = a.mistakes.length;
  return a.mistakes.map((m, index) => ({
    ply: m.ply, index, total, conceptId: m.conceptId, isUnclassified: m.conceptId === 'unclassified',
    explanation: m.explanation, winPctDrop: m.winPctDrop,
    bestArrow: uciToSquares(m.bestUci), playedArrow: uciToSquares(m.playedUci), fenBefore: m.fenBefore,
  }));
}

export function toAccuracySummary(a: GameAnalysis): AccuracySummaryVM {
  let mistakeCount = 0, blunderCount = 0, inaccuracyCount = 0;
  for (const m of a.perMove) {
    if (m.classification === 'mistake') mistakeCount++;
    else if (m.classification === 'blunder') blunderCount++;
    else if (m.classification === 'inaccuracy') inaccuracyCount++;
  }
  return { accuracyPct: a.accuracyPct, acpl: a.acpl, mistakeCount, blunderCount, inaccuracyCount };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/viewmodels.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/types.ts apps/web/src/features/analysis/viewmodels.ts apps/web/src/features/analysis/viewmodels.test.ts
git commit -m "feat(web): add analysis view-model types and pure mappers (reads canonical AnalyzedMove.san)"
```

---

## Task 3: ClassificationBadge component (DEC-H)

**Files:**
- Create: `apps/web/src/features/analysis/components/ClassificationBadge.tsx`
- Test: `apps/web/src/features/analysis/components/ClassificationBadge.test.tsx`

**Interfaces:**
- Consumes: `Classification` (`@chessiant/shared`); WS05 `Badge` from `@/ui`.
- Produces: `function ClassificationBadge(props: { classification: Classification }): JSX.Element` — renders icon + label text + a stable `data-classification` attr; color via tone (magenta-scale for mistake/blunder, mint for best). Color is never the sole carrier (label + icon present, §5.4.7).

- [ ] **Step 1: Write the failing test**

```tsx
// ClassificationBadge.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ClassificationBadge } from './ClassificationBadge';

describe('ClassificationBadge', () => {
  it('renders a human label for blunder with the classification attr', () => {
    render(<ClassificationBadge classification="blunder" />);
    expect(screen.getByText(/blunder/i)).toBeInTheDocument();
    expect(screen.getByTestId('classification-badge')).toHaveAttribute('data-classification', 'blunder');
  });

  it('renders the best label distinctly', () => {
    render(<ClassificationBadge classification="best" />);
    expect(screen.getByText(/best/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/ClassificationBadge.test.tsx`
Expected: FAIL — `Cannot find module './ClassificationBadge'`.

- [ ] **Step 3: Write minimal implementation**

```tsx
import type { Classification } from '@chessiant/shared';
import { Badge } from '../../../ui';

const META: Record<Classification, { label: string; icon: string; tone: 'success'|'info'|'warn'|'danger' }> = {
  best:       { label: 'Best',       icon: '★', tone: 'success' },
  good:       { label: 'Good',       icon: '✓', tone: 'info' },
  inaccuracy: { label: 'Inaccuracy', icon: '?!', tone: 'warn' },
  mistake:    { label: 'Mistake',    icon: '?',  tone: 'danger' },
  blunder:    { label: 'Blunder',    icon: '??', tone: 'danger' },
};

export function ClassificationBadge({ classification }: { classification: Classification }) {
  const m = META[classification];
  return (
    <span data-testid="classification-badge" data-classification={classification}>
      <Badge tone={m.tone} icon={m.icon} label={m.label} />
    </span>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/ClassificationBadge.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/components/ClassificationBadge.tsx apps/web/src/features/analysis/components/ClassificationBadge.test.tsx
git commit -m "feat(web): add ClassificationBadge (DEC-H bands)"
```

---

## Task 4: AnalysisMoveList component

**Files:**
- Create: `apps/web/src/features/analysis/components/AnalysisMoveList.tsx`
- Test: `apps/web/src/features/analysis/components/AnalysisMoveList.test.tsx`

**Interfaces:**
- Consumes: `MoveListItemVM` (Task 2); `ClassificationBadge` (Task 3); `SAMPLE_GAME_ANALYSIS` (`@chessiant/testkit/fixtures`) + `toMoveListVM` in tests.
- Produces: `function AnalysisMoveList(props: { moves: MoveListItemVM[]; activePly: number | null; onSelectPly(ply: number): void }): JSX.Element` — SAN list grouped in move-number pairs; clicking a move calls `onSelectPly(ply)` (jumps board to `fenBefore`, §5.8/§5.10.6); active ply visually marked via `aria-current`.

- [ ] **Step 1: Write the failing test**

```tsx
// AnalysisMoveList.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AnalysisMoveList } from './AnalysisMoveList';
import { toMoveListVM } from '../viewmodels';
import { SAMPLE_GAME_ANALYSIS } from '@chessiant/testkit/fixtures';

const moves = toMoveListVM(SAMPLE_GAME_ANALYSIS);

describe('AnalysisMoveList', () => {
  it('renders SAN and a badge for a classified move', () => {
    render(<AnalysisMoveList moves={moves} activePly={null} onSelectPly={() => {}} />);
    expect(screen.getByText('e4')).toBeInTheDocument();
    expect(screen.getByText('Qd2')).toBeInTheDocument();
    expect(screen.getByText(/blunder/i)).toBeInTheDocument();
  });

  it('calls onSelectPly with the clicked move ply', async () => {
    const onSelect = vi.fn();
    render(<AnalysisMoveList moves={moves} activePly={null} onSelectPly={onSelect} />);
    await userEvent.click(screen.getByText('Qd2'));
    expect(onSelect).toHaveBeenCalledWith(33);
  });

  it('marks the active ply with aria-current', () => {
    render(<AnalysisMoveList moves={moves} activePly={33} onSelectPly={() => {}} />);
    expect(screen.getByText('Qd2').closest('[aria-current]')).toHaveAttribute('aria-current', 'true');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/AnalysisMoveList.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import type { MoveListItemVM } from '../types';
import { ClassificationBadge } from './ClassificationBadge';

export function AnalysisMoveList({ moves, activePly, onSelectPly }: {
  moves: MoveListItemVM[]; activePly: number | null; onSelectPly(ply: number): void;
}) {
  return (
    <ol data-testid="analysis-move-list">
      {moves.map((m) => (
        <li key={m.ply} aria-current={activePly === m.ply ? 'true' : undefined}>
          <button type="button" onClick={() => onSelectPly(m.ply)}>
            {m.side === 'white' ? <span>{m.moveNo}.</span> : null}
            <span>{m.san}</span>
            {(m.classification === 'mistake' || m.classification === 'blunder' || m.classification === 'inaccuracy' || m.classification === 'best')
              ? <ClassificationBadge classification={m.classification} /> : null}
          </button>
        </li>
      ))}
    </ol>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/AnalysisMoveList.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/components/AnalysisMoveList.tsx apps/web/src/features/analysis/components/AnalysisMoveList.test.tsx
git commit -m "feat(web): add AnalysisMoveList with classification badges and click-to-jump"
```

---

## Task 5: AccuracySummary component

**Files:**
- Create: `apps/web/src/features/analysis/components/AccuracySummary.tsx`
- Test: `apps/web/src/features/analysis/components/AccuracySummary.test.tsx`

**Interfaces:**
- Consumes: `AccuracySummaryVM` (Task 2); WS05 `Card` from `@/ui`.
- Produces: `function AccuracySummary(props: { summary: AccuracySummaryVM }): JSX.Element` — shows `accuracyPct`, `acpl`, mistake/blunder/inaccuracy counts (§5.10.6). Numbers use mono styling class; no mate clamping logic here (eval display lives in EvalBar).

- [ ] **Step 1: Write the failing test**

```tsx
// AccuracySummary.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AccuracySummary } from './AccuracySummary';

describe('AccuracySummary', () => {
  it('renders accuracy, acpl and counts', () => {
    render(<AccuracySummary summary={{ accuracyPct: 78, acpl: 64, mistakeCount: 2, blunderCount: 1, inaccuracyCount: 3 }} />);
    expect(screen.getByText(/78/)).toBeInTheDocument();
    expect(screen.getByText(/64/)).toBeInTheDocument();
    expect(screen.getByText(/1\s*blunder/i)).toBeInTheDocument();
    expect(screen.getByText(/2\s*mistake/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/AccuracySummary.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import type { AccuracySummaryVM } from '../types';
import { Card } from '../../../ui';

export function AccuracySummary({ summary }: { summary: AccuracySummaryVM }) {
  return (
    <Card>
      <div data-testid="accuracy-summary">
        <span>Accuracy <strong className="font-mono">{summary.accuracyPct}%</strong></span>
        <span> · ACPL <strong className="font-mono">{summary.acpl}</strong></span>
        <span> · {summary.mistakeCount} mistakes</span>
        <span> · {summary.blunderCount} blunders</span>
        <span> · {summary.inaccuracyCount} inaccuracies</span>
      </div>
    </Card>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/AccuracySummary.test.tsx`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/components/AccuracySummary.tsx apps/web/src/features/analysis/components/AccuracySummary.test.tsx
git commit -m "feat(web): add AccuracySummary panel"
```

---

## Task 6: MistakeNavigator component (Nova coaching + board arrows)

**Files:**
- Create: `apps/web/src/features/analysis/components/MistakeNavigator.tsx`
- Test: `apps/web/src/features/analysis/components/MistakeNavigator.test.tsx`

**Interfaces:**
- Consumes: `MistakeVM` (Task 2); WS05 `CoachBubble`, `Nova` from `@/components/characters`; `Button`, `Pill` from `@/ui`; `SAMPLE_GAME_ANALYSIS` (`@chessiant/testkit/fixtures`) + `toMistakeVMs` in tests.
- Produces: `function MistakeNavigator(props: { mistakes: MistakeVM[]; activeIndex: number; onPrev(): void; onNext(): void; onDrill(conceptId: string): void }): JSX.Element` — shows current mistake's `winPctDrop`, best (mint) vs played (magenta) labels, Nova explanation in a `CoachBubble`, prev/next controls (disabled at ends), and a "Drill this weakness" CTA that is hidden when `isUnclassified` (shown as "calculation slip", DEC-G).

- [ ] **Step 1: Write the failing test**

```tsx
// MistakeNavigator.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MistakeNavigator } from './MistakeNavigator';
import { toMistakeVMs } from '../viewmodels';
import { SAMPLE_GAME_ANALYSIS } from '@chessiant/testkit/fixtures';

const vms = toMistakeVMs(SAMPLE_GAME_ANALYSIS);

describe('MistakeNavigator', () => {
  it('shows the active mistake explanation and drop', () => {
    render(<MistakeNavigator mistakes={vms} activeIndex={0} onPrev={() => {}} onNext={() => {}} onDrill={() => {}} />);
    expect(screen.getByText(vms[0]!.explanation)).toBeInTheDocument();
    expect(screen.getByText(/33/)).toBeInTheDocument();
  });

  it('disables prev at the first mistake and (with one mistake) next at the last', () => {
    render(<MistakeNavigator mistakes={[vms[0]!]} activeIndex={0} onPrev={() => {}} onNext={() => {}} onDrill={() => {}} />);
    expect(screen.getByRole('button', { name: /prev/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /next/i })).toBeDisabled();
  });

  it('drill CTA fires onDrill with the conceptId', async () => {
    const onDrill = vi.fn();
    render(<MistakeNavigator mistakes={vms} activeIndex={0} onPrev={() => {}} onNext={() => {}} onDrill={onDrill} />);
    await userEvent.click(screen.getByRole('button', { name: /drill this weakness/i }));
    expect(onDrill).toHaveBeenCalledWith('backRankMate');
  });

  it('hides drill CTA and shows calculation slip for unclassified (DEC-G)', () => {
    const unc = [{ ...vms[0]!, conceptId: 'unclassified', isUnclassified: true }];
    render(<MistakeNavigator mistakes={unc} activeIndex={0} onPrev={() => {}} onNext={() => {}} onDrill={() => {}} />);
    expect(screen.queryByRole('button', { name: /drill this weakness/i })).not.toBeInTheDocument();
    expect(screen.getByText(/calculation slip/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/MistakeNavigator.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import type { MistakeVM } from '../types';
import { CoachBubble, Nova } from '../../../components/characters';
import { Button, Pill } from '../../../ui';

export function MistakeNavigator({ mistakes, activeIndex, onPrev, onNext, onDrill }: {
  mistakes: MistakeVM[]; activeIndex: number; onPrev(): void; onNext(): void; onDrill(conceptId: string): void;
}) {
  const m = mistakes[activeIndex];
  if (!m) return null;
  const atFirst = activeIndex <= 0;
  const atLast = activeIndex >= mistakes.length - 1;
  return (
    <div data-testid="mistake-navigator">
      <header>
        <span>Move {Math.floor(m.ply / 2) + 1}</span>
        <Pill active count={m.winPctDrop}>−{m.winPctDrop}% win</Pill>
      </header>
      <Nova mood="point" size={64} />
      <CoachBubble tone="encouraging">{m.explanation}</CoachBubble>
      <p><span>best:</span> <span data-tone="mint">{m.bestArrow.from}{m.bestArrow.to}</span>{' '}
         <span>played:</span> <span data-tone="magenta">{m.playedArrow.from}{m.playedArrow.to}</span></p>
      {m.isUnclassified
        ? <p>Just a calculation slip here — no concept to drill.</p>
        : <Button variant="primary" onClick={() => onDrill(m.conceptId)}>Drill this weakness</Button>}
      <nav>
        <Button variant="ghost" onClick={onPrev} disabled={atFirst} aria-label="Previous mistake">◀ prev</Button>
        <Button variant="ghost" onClick={onNext} disabled={atLast} aria-label="Next mistake">next ▶</Button>
      </nav>
    </div>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/components/MistakeNavigator.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/components/MistakeNavigator.tsx apps/web/src/features/analysis/components/MistakeNavigator.test.tsx
git commit -m "feat(web): add MistakeNavigator with Nova coaching and drill CTA (DEC-G)"
```

---

## Task 7: useAnalysis query hook (polling until terminal, DEC-E)

**Files:**
- Create: `apps/web/src/features/analysis/useAnalysis.ts`
- Test: `apps/web/src/features/analysis/useAnalysis.test.ts`

**Interfaces:**
- Consumes: `ApiClient.getAnalysis`, `ApiClient.rerunAnalysis` (WS05); `AnalysisJobStatus`, `GameAnalysis`, `AnalysisGetResponse` (`@chessiant/shared`); TanStack Query v5 `useQuery`/`useMutation`; `SAMPLE_GAME_ANALYSIS` (`@chessiant/testkit/fixtures`) in tests.
- Produces:
  - `function useAnalysis(gameId: string, client: ApiClient): { status: AnalysisJobStatus | undefined; analysis: GameAnalysis | undefined; isLoading: boolean; isError: boolean; error: unknown }` — query key `['analysis', gameId]`; `refetchInterval` returns `3000` until `status ∈ {complete, failed}` then `false`.
  - `function useRerunAnalysis(gameId: string, client: ApiClient): { rerun(): void; isPending: boolean }` — calls `client.rerunAnalysis({ gameId })` then invalidates `['analysis', gameId]`.

> The hook takes the `ApiClient` as an explicit parameter (injected by the screen, which obtains it from `useApi()` or its `client` prop). This keeps the hook testable with a mock client and avoids any module-level singleton import.

- [ ] **Step 1: Write the failing test**

```ts
// useAnalysis.test.ts
import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import React from 'react';
import { useAnalysis } from './useAnalysis';
import type { ApiClient } from '../../lib/apiClient';
import { SAMPLE_GAME_ANALYSIS } from '@chessiant/testkit/fixtures';

function wrapper(qc: QueryClient) {
  return ({ children }: { children: React.ReactNode }) =>
    React.createElement(QueryClientProvider, { client: qc }, children);
}
function fakeClient(over: Partial<ApiClient>): ApiClient {
  return { getProfile: vi.fn(), persistGame: vi.fn(), getAnalysis: vi.fn(), rerunAnalysis: vi.fn(), ...over } as unknown as ApiClient;
}

describe('useAnalysis', () => {
  it('returns complete analysis from getAnalysis', async () => {
    const client = fakeClient({ getAnalysis: vi.fn(async () => ({ status: 'complete' as const, analysis: SAMPLE_GAME_ANALYSIS })) });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { result } = renderHook(() => useAnalysis('game-1', client), { wrapper: wrapper(qc) });
    await waitFor(() => expect(result.current.status).toBe('complete'));
    expect(result.current.analysis?.accuracyPct).toBe(78);
  });

  it('exposes the queued status with no analysis', async () => {
    const client = fakeClient({ getAnalysis: vi.fn(async () => ({ status: 'queued' as const })) });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { result } = renderHook(() => useAnalysis('game-1', client), { wrapper: wrapper(qc) });
    await waitFor(() => expect(result.current.status).toBe('queued'));
    expect(result.current.analysis).toBeUndefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/useAnalysis.test.ts`
Expected: FAIL — `Cannot find module './useAnalysis'`.

- [ ] **Step 3: Write minimal implementation**

```ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import type { ApiClient } from '../../lib/apiClient';
import type { AnalysisJobStatus, GameAnalysis } from '@chessiant/shared';

const TERMINAL: AnalysisJobStatus[] = ['complete', 'failed'];

export function useAnalysis(gameId: string, client: ApiClient) {
  const q = useQuery({
    queryKey: ['analysis', gameId],
    queryFn: () => client.getAnalysis(gameId),
    refetchInterval: (query) => {
      const s = query.state.data?.status;
      return s && TERMINAL.includes(s) ? false : 3000; // DEC-E poll
    },
  });
  return {
    status: q.data?.status,
    analysis: q.data?.analysis as GameAnalysis | undefined,
    isLoading: q.isLoading,
    isError: q.isError,
    error: q.error,
  };
}

export function useRerunAnalysis(gameId: string, client: ApiClient) {
  const qc = useQueryClient();
  const m = useMutation({
    mutationFn: () => client.rerunAnalysis({ gameId }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['analysis', gameId] }); },
  });
  return { rerun: () => m.mutate(), isPending: m.isPending };
}
```

> Keep the `refetchInterval` callback exactly as written (it is the DEC-E polling contract: poll every 3000ms until the job status is terminal, then stop).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/useAnalysis.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/useAnalysis.ts apps/web/src/features/analysis/useAnalysis.test.ts
git commit -m "feat(web): add useAnalysis polling hook + useRerunAnalysis (DEC-E)"
```

---

## Task 8: AnalysisScreen (pending / ready / failed states)

**Files:**
- Create: `apps/web/src/features/analysis/AnalysisScreen.tsx`
- Test: `apps/web/src/features/analysis/AnalysisScreen.test.tsx`

**Interfaces:**
- Consumes: `useAnalysis`, `useRerunAnalysis` (Task 7); `toMoveListVM`, `toMistakeVMs`, `toAccuracySummary` (Task 2); `AnalysisMoveList` (Task 4), `AccuracySummary` (Task 5), `MistakeNavigator` (Task 6); WS05 `ChessBoardView`, `EvalBar` from `@/components/board`; `Nova` from `@/components/characters`; `Skeleton`, `Button` from `@/ui`; `react-router-dom` `useParams`/`useNavigate`; WS05 `useStore` (`setArrows`/`setPosition`); WS05 `useApi()` from `@/api/ApiClientProvider`. Accepts an injected `client?: ApiClient` prop (default = `useApi()`) so tests pass a mock without a provider.
- Produces: `export default function AnalysisScreen(props?: { client?: ApiClient }): JSX.Element` (**default export** for the WS05 router's `React.lazy`) — route element for `/analysis/:gameId`. Renders: pending (Nova `think` + skeleton, while status not terminal), ready (board view + EvalBar + AnalysisMoveList + MistakeNavigator + AccuracySummary), failed (Nova `oops` + "Re-run debrief" → `rerun()`). Selecting a mistake sets board to its `fenBefore` and draws best (mint) + played (magenta) arrows; "Drill this weakness" navigates to `/drill/:conceptId`. The active `EvalBar` receives the active `AnalyzedMove`'s `evalBeforeCp`/`mateBefore` as `cp`/`mate` (DEC-I; EvalBar's prop contract is `{ cp, mate }`).

- [ ] **Step 1: Write the failing test**

```tsx
// AnalysisScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AnalysisScreen from './AnalysisScreen';
import { renderWithProviders } from '../play/__tests__/renderWithProviders';
import type { ApiClient } from '../../lib/apiClient';
import { SAMPLE_GAME_ANALYSIS } from '@chessiant/testkit/fixtures';

function fakeClient(over: Partial<ApiClient>): ApiClient {
  return { getProfile: vi.fn(), persistGame: vi.fn(), getAnalysis: vi.fn(), rerunAnalysis: vi.fn(), ...over } as unknown as ApiClient;
}

describe('AnalysisScreen', () => {
  it('shows the pending state while analysis is not complete', async () => {
    const client = fakeClient({ getAnalysis: vi.fn(async () => ({ status: 'queued' as const })) });
    renderWithProviders(<AnalysisScreen client={client} />, { path: '/analysis/:gameId', route: '/analysis/game-1' });
    await waitFor(() => expect(screen.getByText(/reviewing your battle/i)).toBeInTheDocument());
  });

  it('renders the debrief when analysis is complete', async () => {
    const client = fakeClient({ getAnalysis: vi.fn(async () => ({ status: 'complete' as const, analysis: SAMPLE_GAME_ANALYSIS })) });
    renderWithProviders(<AnalysisScreen client={client} />, { path: '/analysis/:gameId', route: '/analysis/game-1' });
    await waitFor(() => expect(screen.getByText(SAMPLE_GAME_ANALYSIS.mistakes[0]!.explanation)).toBeInTheDocument());
    expect(screen.getByText(/78%/)).toBeInTheDocument();
    expect(screen.getByText('Qd2')).toBeInTheDocument();
  });

  it('shows the failed state with a re-run button that calls rerunAnalysis', async () => {
    const rerun = vi.fn(async () => ({ status: 'queued' as const }));
    const client = fakeClient({ getAnalysis: vi.fn(async () => ({ status: 'failed' as const })), rerunAnalysis: rerun });
    renderWithProviders(<AnalysisScreen client={client} />, { path: '/analysis/:gameId', route: '/analysis/game-1' });
    await waitFor(() => expect(screen.getByRole('button', { name: /re-run debrief/i })).toBeInTheDocument());
    await userEvent.click(screen.getByRole('button', { name: /re-run debrief/i }));
    expect(rerun).toHaveBeenCalledWith({ gameId: 'game-1' });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/analysis/AnalysisScreen.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import { useMemo, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useApi } from '../../api/ApiClientProvider';
import type { ApiClient } from '../../lib/apiClient';
import { useStore } from '../../store';
import { useAnalysis, useRerunAnalysis } from './useAnalysis';
import { toMoveListVM, toMistakeVMs, toAccuracySummary } from './viewmodels';
import { AnalysisMoveList } from './components/AnalysisMoveList';
import { MistakeNavigator } from './components/MistakeNavigator';
import { AccuracySummary } from './components/AccuracySummary';
import { ChessBoardView, EvalBar } from '../../components/board';
import { Nova } from '../../components/characters';
import { Button, Skeleton } from '../../ui';

export default function AnalysisScreen({ client: injected }: { client?: ApiClient } = {}) {
  const fallback = useApi();
  const client = injected ?? fallback;
  const { gameId = '' } = useParams();
  const navigate = useNavigate();
  const { status, analysis } = useAnalysis(gameId, client);
  const { rerun } = useRerunAnalysis(gameId, client);
  const setArrows = useStore((s) => s.setArrows);
  const setPosition = useStore((s) => s.setPosition);
  const [activeMistake, setActiveMistake] = useState(0);
  const [activePly, setActivePly] = useState<number | null>(null);

  const moves = useMemo(() => (analysis ? toMoveListVM(analysis) : []), [analysis]);
  const mistakes = useMemo(() => (analysis ? toMistakeVMs(analysis) : []), [analysis]);
  const summary = useMemo(() => (analysis ? toAccuracySummary(analysis) : null), [analysis]);

  if (status === 'failed') {
    return (
      <div>
        <Nova mood="oops" />
        <p>Nova lost the signal mid-debrief.</p>
        <Button variant="primary" onClick={rerun}>Re-run debrief</Button>
      </div>
    );
  }
  if (status !== 'complete' || !analysis || !summary) {
    return (
      <div>
        <Nova mood="think" />
        <p>Nova is reviewing your battle…</p>
        <Skeleton shape="board" />
      </div>
    );
  }

  const activeMove = analysis.perMove.find((m) => m.ply === activePly) ?? analysis.perMove[0];

  const focusMistake = (i: number) => {
    const m = mistakes[i];
    if (!m) return;
    setActiveMistake(i);
    setActivePly(m.ply);
    setPosition(m.fenBefore);
    setArrows([
      { from: m.bestArrow.from, to: m.bestArrow.to, color: 'mint' },
      { from: m.playedArrow.from, to: m.playedArrow.to, color: 'magenta' },
    ]);
  };

  return (
    <div data-testid="analysis-screen">
      <h1>Nova's battle debrief</h1>
      <div>
        <EvalBar cp={activeMove?.evalBeforeCp ?? null} mate={activeMove?.mateBefore ?? null} />
        <ChessBoardView
          position={activeMove?.fenBefore ?? 'start'}
          orientation="white"
          interactionMode="view"
          pieceSet="cosmic"
          boardTheme="cosmic"
          showCoordinates
          showLegalMoveHints={false}
          onPieceDrop={() => false}
        />
      </div>
      {mistakes.length > 0 && (
        <MistakeNavigator
          mistakes={mistakes}
          activeIndex={activeMistake}
          onPrev={() => focusMistake(activeMistake - 1)}
          onNext={() => focusMistake(activeMistake + 1)}
          onDrill={(conceptId) => navigate(`/drill/${conceptId}`)}
        />
      )}
      <AnalysisMoveList moves={moves} activePly={activePly} onSelectPly={(ply) => {
        setActivePly(ply);
        const mv = analysis.perMove.find((m) => m.ply === ply);
        if (mv) setPosition(mv.fenBefore);
      }} />
      <AccuracySummary summary={summary} />
    </div>
  );
}
```

> `EvalBar`'s prop contract is `{ cp: number | null; mate: number | null }` (WS05, DEC-I). This screen feeds it the active `AnalyzedMove`'s `evalBeforeCp`/`mateBefore`. Do not pass `winPctDrop` — the previous draft's `winPctBefore={...winPctDrop}` was wrong and would not compile. `ChessBoardView`'s root carries `data-testid="chess-board-view"` (WS05, pinned).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/analysis/AnalysisScreen.test.tsx`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/analysis/AnalysisScreen.tsx apps/web/src/features/analysis/AnalysisScreen.test.tsx
git commit -m "feat(web): add AnalysisScreen (pending/ready/failed) with mistake navigation"
```

---

## Task 9: Play feature view-model types

**Files:**
- Create: `apps/web/src/features/play/types.ts`
- Test: `apps/web/src/features/play/types.test.ts`

**Interfaces:**
- Consumes: `Villain` (`@chessiant/shared`).
- Produces:
  - `type PlayStatus = 'user_turn' | 'bot_thinking' | 'game_over'`
  - `interface GameOverInfo { result: 'white'|'black'|'draw'; reason: 'checkmate'|'stalemate'|'insufficient'|'threefold'|'fiftyMove'|'resign'; userWon: boolean; novaLine: string }`
  - `interface PlayControllerState { status: PlayStatus; orientation: 'white'|'black'; villain: Villain; botStrengthElo: number; userColor: 'white'|'black'; lastMove?: { from: string; to: string }; gameOver?: GameOverInfo; isPersisting: boolean; persistError?: unknown }`
  - `function novaLineFor(result: 'white'|'black'|'draw', userColor: 'white'|'black'): string` — themed one-liner for the game-over dialog (DEC-THEME, English-only per REM-G1).

- [ ] **Step 1: Write the failing test**

```ts
// types.test.ts
import { describe, it, expect } from 'vitest';
import { novaLineFor } from './types';

describe('novaLineFor', () => {
  it('congratulates the cadet on a win', () => {
    expect(novaLineFor('white', 'white')).toMatch(/victor|liberat|won/i);
  });
  it('encourages after a loss', () => {
    expect(novaLineFor('black', 'white')).toMatch(/debrief|next|learn/i);
  });
  it('handles a draw', () => {
    expect(novaLineFor('draw', 'white')).toMatch(/draw|stalemate|even/i);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/types.test.ts`
Expected: FAIL — `novaLineFor` not exported.

- [ ] **Step 3: Write minimal implementation**

```ts
import type { Villain } from '@chessiant/shared';

export type PlayStatus = 'user_turn' | 'bot_thinking' | 'game_over';

export interface GameOverInfo {
  result: 'white' | 'black' | 'draw';
  reason: 'checkmate' | 'stalemate' | 'insufficient' | 'threefold' | 'fiftyMove' | 'resign';
  userWon: boolean;
  novaLine: string;
}

export interface PlayControllerState {
  status: PlayStatus;
  orientation: 'white' | 'black';
  villain: Villain;
  botStrengthElo: number;
  userColor: 'white' | 'black';
  lastMove?: { from: string; to: string };
  gameOver?: GameOverInfo;
  isPersisting: boolean;
  persistError?: unknown;
}

export function novaLineFor(result: 'white' | 'black' | 'draw', userColor: 'white' | 'black'): string {
  if (result === 'draw') return 'An even battle, cadet — a stalemate across the stars.';
  const userWon = result === userColor;
  return userWon
    ? 'Victory! You liberated the sector, cadet. ✦'
    : "The alien held this time — let's run the debrief and learn from it.";
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/play/types.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/types.ts apps/web/src/features/play/types.test.ts
git commit -m "feat(web): add Play feature view-model types and novaLineFor"
```

---

## Task 10: VillainPicker, ColorPicker, GameControls, OpponentHeader presentational components

**Files:**
- Create: `apps/web/src/features/play/components/VillainPicker.tsx`
- Create: `apps/web/src/features/play/components/ColorPicker.tsx`
- Create: `apps/web/src/features/play/components/GameControls.tsx`
- Create: `apps/web/src/features/play/components/OpponentHeader.tsx`
- Test: `apps/web/src/features/play/components/VillainPicker.test.tsx`
- Test: `apps/web/src/features/play/components/ColorPicker.test.tsx`
- Test: `apps/web/src/features/play/components/GameControls.test.tsx`
- Test: `apps/web/src/features/play/components/OpponentHeader.test.tsx`

**Interfaces:**
- Consumes: `villainForElo`, `Villain` (`@chessiant/shared`); WS05 `Slider`, `Button`, `Badge` from `@/ui`; WS05 `Avatar` from `@/components/characters`.
- Produces:
  - `function VillainPicker(props: { elo: number; onEloChange(elo: number): void; min?: number; max?: number }): JSX.Element` — slider drives `villainForElo(elo)`; renders portrait, name, menace skull-comets, taunt.
  - `function ColorPicker(props: { value: 'white'|'black'|'random'; onChange(v: 'white'|'black'|'random'): void }): JSX.Element`.
  - `function GameControls(props: { onResign(): void; onNewGame(): void; onFlip(): void; disabled?: boolean }): JSX.Element`.
  - `function OpponentHeader(props: { villain: Villain; thinking: boolean }): JSX.Element`.

> The test asserts `villainForElo(650)` returns a villain whose name matches `/gloop/i` (the sub-700 band). This is an assertion against WS01's canonical roster — if WS01's lowest-band villain is named differently, read the actual roster and match it. Do not hard-code a roster in WS11.

- [ ] **Step 1: Write the failing test**

```tsx
// VillainPicker.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { VillainPicker } from './VillainPicker';
import { villainForElo } from '@chessiant/shared';

describe('VillainPicker', () => {
  it('shows the villain for the current elo', () => {
    render(<VillainPicker elo={650} onEloChange={() => {}} />);
    expect(screen.getByText(new RegExp(villainForElo(650).name, 'i'))).toBeInTheDocument();
  });
  it('emits a new elo when the slider changes', async () => {
    const onChange = vi.fn();
    render(<VillainPicker elo={1000} onEloChange={onChange} />);
    const slider = screen.getByRole('slider');
    slider.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(onChange).toHaveBeenCalled();
  });
});
```

```tsx
// ColorPicker.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ColorPicker } from './ColorPicker';

describe('ColorPicker', () => {
  it('selects black when chosen', async () => {
    const onChange = vi.fn();
    render(<ColorPicker value="white" onChange={onChange} />);
    await userEvent.click(screen.getByRole('button', { name: /black/i }));
    expect(onChange).toHaveBeenCalledWith('black');
  });
});
```

```tsx
// GameControls.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { GameControls } from './GameControls';

describe('GameControls', () => {
  it('fires resign/new/flip', async () => {
    const onResign = vi.fn(), onNewGame = vi.fn(), onFlip = vi.fn();
    render(<GameControls onResign={onResign} onNewGame={onNewGame} onFlip={onFlip} />);
    await userEvent.click(screen.getByRole('button', { name: /resign/i })); expect(onResign).toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: /new/i })); expect(onNewGame).toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: /flip/i })); expect(onFlip).toHaveBeenCalled();
  });
});
```

```tsx
// OpponentHeader.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { OpponentHeader } from './OpponentHeader';
import { villainForElo } from '@chessiant/shared';

describe('OpponentHeader', () => {
  it('shows villain name and a thinking indicator when thinking', () => {
    render(<OpponentHeader villain={villainForElo(1000)} thinking />);
    expect(screen.getByTestId('opponent-thinking')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pnpm --filter web exec vitest run src/features/play/components`
Expected: FAIL — modules not found.

- [ ] **Step 3: Write minimal implementations**

`VillainPicker.tsx`:

```tsx
import { villainForElo } from '@chessiant/shared';
import { Slider, Badge } from '../../../ui';
import { Avatar } from '../../../components/characters';

export function VillainPicker({ elo, onEloChange, min = 600, max = 2700 }: {
  elo: number; onEloChange(elo: number): void; min?: number; max?: number;
}) {
  const villain = villainForElo(elo);
  return (
    <div data-testid="villain-picker">
      <Avatar who={villain.id} size={120} />
      <h3>{villain.name}</h3>
      <Badge tone="danger" label={'☄'.repeat(villain.menace)} />
      <p>"{villain.taunt}"</p>
      <Slider min={min} max={max} step={25} value={elo} onChange={onEloChange} aria-label="Opponent strength" />
    </div>
  );
}
```

`ColorPicker.tsx`:

```tsx
import { Button } from '../../../ui';
type Color = 'white' | 'black' | 'random';
export function ColorPicker({ value, onChange }: { value: Color; onChange(v: Color): void }) {
  return (
    <div role="group" aria-label="Choose color">
      {(['white', 'black', 'random'] as Color[]).map((c) => (
        <Button key={c} variant={value === c ? 'primary' : 'ghost'} onClick={() => onChange(c)} aria-pressed={value === c}>
          {c}
        </Button>
      ))}
    </div>
  );
}
```

`GameControls.tsx`:

```tsx
import { Button } from '../../../ui';
export function GameControls({ onResign, onNewGame, onFlip, disabled }: {
  onResign(): void; onNewGame(): void; onFlip(): void; disabled?: boolean;
}) {
  return (
    <div data-testid="game-controls">
      <Button variant="danger" onClick={onResign} disabled={disabled}>Resign</Button>
      <Button variant="secondary" onClick={onNewGame}>New Game</Button>
      <Button variant="ghost" onClick={onFlip}>Flip</Button>
    </div>
  );
}
```

`OpponentHeader.tsx`:

```tsx
import type { Villain } from '@chessiant/shared';
import { Badge } from '../../../ui';
import { Avatar } from '../../../components/characters';
export function OpponentHeader({ villain, thinking }: { villain: Villain; thinking: boolean }) {
  return (
    <header data-testid="opponent-header">
      <Avatar who={villain.id} size={48} mood={thinking ? 'think' : 'idle'} />
      <span>{villain.name}</span>
      <Badge tone="danger" label={'☄'.repeat(villain.menace)} />
      {thinking && <span data-testid="opponent-thinking" aria-live="polite">thinking…</span>}
    </header>
  );
}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pnpm --filter web exec vitest run src/features/play/components`
Expected: PASS (all four files).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/components/VillainPicker.tsx apps/web/src/features/play/components/ColorPicker.tsx apps/web/src/features/play/components/GameControls.tsx apps/web/src/features/play/components/OpponentHeader.tsx apps/web/src/features/play/components/VillainPicker.test.tsx apps/web/src/features/play/components/ColorPicker.test.tsx apps/web/src/features/play/components/GameControls.test.tsx apps/web/src/features/play/components/OpponentHeader.test.tsx
git commit -m "feat(web): add Play setup/in-game presentational components"
```

---

## Task 11: GameOverDialog component

**Files:**
- Create: `apps/web/src/features/play/components/GameOverDialog.tsx`
- Test: `apps/web/src/features/play/components/GameOverDialog.test.tsx`

**Interfaces:**
- Consumes: `GameOverInfo` (Task 9); WS05 `Modal`, `Button` from `@/ui`; `Nova` from `@/components/characters`.
- Produces: `function GameOverDialog(props: { open: boolean; info: GameOverInfo; onSeeDebrief(): void; onRematch(): void; onClose(): void; persisting?: boolean }): JSX.Element` — shows result + Nova one-liner; "See Nova's debrief" CTA (disabled while `persisting`) + "Rematch". (§5.10.5.)

- [ ] **Step 1: Write the failing test**

```tsx
// GameOverDialog.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { GameOverDialog } from './GameOverDialog';

const info = { result: 'white' as const, reason: 'checkmate' as const, userWon: true, novaLine: 'Victory!' };

describe('GameOverDialog', () => {
  it('shows the nova line and fires debrief/rematch', async () => {
    const onSee = vi.fn(), onRematch = vi.fn();
    render(<GameOverDialog open info={info} onSeeDebrief={onSee} onRematch={onRematch} onClose={() => {}} />);
    expect(screen.getByText(/victory/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /debrief/i })); expect(onSee).toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: /rematch/i })); expect(onRematch).toHaveBeenCalled();
  });

  it('disables the debrief CTA while persisting', () => {
    render(<GameOverDialog open info={info} onSeeDebrief={() => {}} onRematch={() => {}} onClose={() => {}} persisting />);
    expect(screen.getByRole('button', { name: /debrief/i })).toBeDisabled();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/components/GameOverDialog.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import type { GameOverInfo } from '../types';
import { Modal, Button } from '../../../ui';
import { Nova } from '../../../components/characters';

export function GameOverDialog({ open, info, onSeeDebrief, onRematch, onClose, persisting }: {
  open: boolean; info: GameOverInfo; onSeeDebrief(): void; onRematch(): void; onClose(): void; persisting?: boolean;
}) {
  return (
    <Modal open={open} onClose={onClose} title={info.userWon ? 'Victory!' : info.result === 'draw' ? 'Draw' : 'Defeat'} dismissible>
      <Nova mood={info.userWon ? 'cheer' : info.result === 'draw' ? 'idle' : 'point'} />
      <p>{info.novaLine}</p>
      <Button variant="primary" onClick={onSeeDebrief} disabled={persisting} loading={persisting}>
        See Nova's debrief
      </Button>
      <Button variant="secondary" onClick={onRematch}>Rematch</Button>
    </Modal>
  );
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/play/components/GameOverDialog.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/components/GameOverDialog.tsx apps/web/src/features/play/components/GameOverDialog.test.tsx
git commit -m "feat(web): add GameOverDialog with debrief/rematch CTAs"
```

---

## Task 12: usePlayController — the client-direct move loop (DEC-K)

**Files:**
- Create: `apps/web/src/features/play/usePlayController.ts`
- Test: `apps/web/src/features/play/usePlayController.test.ts`

**Interfaces:**
- Consumes: `Chess` from `chess.js`; the WS05 `moveProviderClient.getMove` shape (re-exported `@chessiant/engine` types) — **injected** via `deps` for testability; `ApiClient['persistGame']` (WS05) — injected; `villainForElo` (`@chessiant/shared`); `PlayControllerState`, `GameOverInfo`, `novaLineFor` (Task 9); WS05 `analytics.logEvent` from `@/lib/analytics` (injected via `deps` so tests can assert/no-op).
- Produces:
  - `interface PlayControllerDeps { getMove(fen: string, opts: { targetElo: number; gameId: string; ply: number; moveTimeMs?: number; signal?: AbortSignal }): Promise<{ uci: string }>; persistGame: ApiClient['persistGame']; logEvent?(name: string, payload?: Record<string, unknown>): void; }`
  - `interface PlayControllerArgs { gameId: string; botStrengthElo: number; userColor: 'white'|'black'; deps: PlayControllerDeps; }`
  - `function usePlayController(args: PlayControllerArgs): { state: PlayControllerState; position: string; tryUserMove(from: string, to: string, promotion?: 'q'|'r'|'b'|'n'): boolean; resign(): void; flip(): void; }`
  - Behavior: validates user move via chess.js (illegal → returns `false`, no state change); on legal move pushes it, sets `status:'bot_thinking'`, calls `deps.getMove(fen, { targetElo: botStrengthElo, gameId, ply, moveTimeMs: 1500 })`, applies the returned uci via chess.js, returns to `user_turn`; on game over (chess.js `isGameOver`/`isCheckmate`/`isDraw`/resign) sets `status:'game_over'`, builds `GameOverInfo`, and calls `deps.persistGame(req)` **exactly once** where `req` is the canonical `PlayPersistGameRequest` — `{ clientRequestId, movesUci, userColor, result, botStrengthElo, endedAt }` (NO `pgn`). `clientRequestId` is generated once per game (stable across the controller's lifetime); `endedAt = Date.now()`. `result` derives from chess.js: checkmate → side that delivered it; draw variants → `'draw'`; resign → opponent of `userColor`. Emits `game_finished` analytics on finalize.

> The `clientRequestId` is the WS08 idempotency key (deps remediation). It MUST be generated once and reused, so a retried finalize (or a double-call) dedupes to one persisted `Game`. The controller never sends `pgn` (WS08 re-derives PGN from `movesUci` server-side).

- [ ] **Step 1: Write the failing test**

```ts
// usePlayController.test.ts
import { describe, it, expect, vi } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import { usePlayController } from './usePlayController';

function makeDeps(over: Partial<{ getMove: any; persistGame: any; logEvent: any }> = {}) {
  return {
    getMove: over.getMove ?? vi.fn(async () => ({ uci: 'e7e5' })),
    persistGame: over.persistGame ?? vi.fn(async () => ({ gameId: 'g1', status: 'finished' as const, movesPersisted: 1, analysisQueued: true })),
    logEvent: over.logEvent ?? vi.fn(),
  };
}

describe('usePlayController', () => {
  it('rejects an illegal user move and does not change turn', () => {
    const deps = makeDeps();
    const { result } = renderHook(() => usePlayController({ gameId: 'g1', botStrengthElo: 1000, userColor: 'white', deps }));
    let ok = true;
    act(() => { ok = result.current.tryUserMove('e2', 'e5'); }); // illegal
    expect(ok).toBe(false);
    expect(deps.getMove).not.toHaveBeenCalled();
    expect(result.current.state.status).toBe('user_turn');
  });

  it('accepts a legal user move then requests and applies the bot move', async () => {
    const deps = makeDeps({ getMove: vi.fn(async () => ({ uci: 'e7e5' })) });
    const { result } = renderHook(() => usePlayController({ gameId: 'g1', botStrengthElo: 1100, userColor: 'white', deps }));
    act(() => { result.current.tryUserMove('e2', 'e4'); });
    await waitFor(() => expect(deps.getMove).toHaveBeenCalledTimes(1));
    expect(deps.getMove.mock.calls[0][1]).toMatchObject({ targetElo: 1100, gameId: 'g1' });
    await waitFor(() => expect(result.current.state.status).toBe('user_turn'));
    expect(result.current.position).toContain(' w '); // white to move again after bot replied
  });

  it('persists exactly once with the canonical request when the user checkmates', async () => {
    const replies = ['f7f6', 'g7g5']; let i = 0;
    const persistGame = vi.fn(async () => ({ gameId: 'g1', status: 'finished' as const, movesPersisted: 5, analysisQueued: true }));
    const deps = makeDeps({ getMove: vi.fn(async () => ({ uci: replies[i++]! })), persistGame });
    const { result } = renderHook(() => usePlayController({ gameId: 'g1', botStrengthElo: 800, userColor: 'white', deps }));
    act(() => { result.current.tryUserMove('e2', 'e4'); });    // 1. e4 f6
    await waitFor(() => expect(result.current.state.status).toBe('user_turn'));
    act(() => { result.current.tryUserMove('f1', 'c4'); });    // 2. Bc4 g5
    await waitFor(() => expect(result.current.state.status).toBe('user_turn'));
    act(() => { result.current.tryUserMove('d1', 'h5'); });    // 3. Qh5#
    await waitFor(() => expect(result.current.state.status).toBe('game_over'));
    expect(result.current.state.gameOver?.result).toBe('white');
    expect(persistGame).toHaveBeenCalledTimes(1);
    const req = persistGame.mock.calls[0][0];
    expect(req).toMatchObject({ result: 'white', botStrengthElo: 800, userColor: 'white' });
    expect(typeof req.clientRequestId).toBe('string');
    expect(req.clientRequestId.length).toBeGreaterThan(0);
    expect(typeof req.endedAt).toBe('number');
    expect(Array.isArray(req.movesUci)).toBe(true);
    expect('pgn' in req).toBe(false); // WS08 re-derives PGN server-side
  });

  it('resign ends the game as a loss and persists once', async () => {
    const deps = makeDeps();
    const { result } = renderHook(() => usePlayController({ gameId: 'g1', botStrengthElo: 1000, userColor: 'white', deps }));
    act(() => { result.current.resign(); });
    await waitFor(() => expect(result.current.state.status).toBe('game_over'));
    expect(result.current.state.gameOver?.result).toBe('black'); // opponent of white wins
    expect(deps.persistGame).toHaveBeenCalledTimes(1);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/usePlayController.test.ts`
Expected: FAIL — `Cannot find module './usePlayController'`.

- [ ] **Step 3: Write minimal implementation**

Implements the §5.10.5 / §5.15 client-direct loop. Persist exactly once at game end via `playPersistGame` (DEC-K/DEC-F) with the canonical `PlayPersistGameRequest`; never write a `Game` doc directly.

```ts
import { useCallback, useMemo, useRef, useState } from 'react';
import { Chess } from 'chess.js';
import { villainForElo, type Villain } from '@chessiant/shared';
import type { ApiClient } from '../../lib/apiClient';
import type { PlayControllerState, GameOverInfo } from './types';
import { novaLineFor } from './types';

export interface PlayControllerDeps {
  getMove(fen: string, opts: { targetElo: number; gameId: string; ply: number; moveTimeMs?: number; signal?: AbortSignal }): Promise<{ uci: string }>;
  persistGame: ApiClient['persistGame'];
  logEvent?(name: string, payload?: Record<string, unknown>): void;
}
export interface PlayControllerArgs { gameId: string; botStrengthElo: number; userColor: 'white'|'black'; deps: PlayControllerDeps; }

function reasonFor(chess: Chess): GameOverInfo['reason'] {
  if (chess.isCheckmate()) return 'checkmate';
  if (chess.isStalemate()) return 'stalemate';
  if (chess.isInsufficientMaterial()) return 'insufficient';
  if (chess.isThreefoldRepetition()) return 'threefold';
  return 'fiftyMove';
}

export function usePlayController({ gameId, botStrengthElo, userColor, deps }: PlayControllerArgs) {
  const chessRef = useRef(new Chess());
  const clientRequestIdRef = useRef<string>(crypto.randomUUID()); // stable idempotency key per game (WS08)
  const villain: Villain = useMemo(() => villainForElo(botStrengthElo), [botStrengthElo]);
  const [position, setPositionState] = useState(chessRef.current.fen());
  const [state, setState] = useState<PlayControllerState>({
    status: 'user_turn', orientation: userColor, villain, botStrengthElo, userColor, isPersisting: false,
  });
  const persistedRef = useRef(false);

  const finalize = useCallback(async (result: 'white'|'black'|'draw', reason: GameOverInfo['reason']) => {
    if (persistedRef.current) return;
    persistedRef.current = true;
    const info: GameOverInfo = { result, reason, userWon: result === userColor, novaLine: novaLineFor(result, userColor) };
    setState((s) => ({ ...s, status: 'game_over', gameOver: info, isPersisting: true }));
    deps.logEvent?.('game_finished', { gameId, result, reason, botStrengthElo });
    try {
      await deps.persistGame({
        clientRequestId: clientRequestIdRef.current,
        movesUci: chessRef.current.history({ verbose: true }).map((m) => m.from + m.to + (m.promotion ?? '')),
        userColor,
        result,
        botStrengthElo,
        endedAt: Date.now(),
      });
      setState((s) => ({ ...s, isPersisting: false }));
    } catch (e) {
      setState((s) => ({ ...s, isPersisting: false, persistError: e }));
    }
  }, [deps, userColor, botStrengthElo, gameId]);

  const checkGameOver = useCallback((): boolean => {
    const c = chessRef.current;
    if (!c.isGameOver()) return false;
    let result: 'white'|'black'|'draw' = 'draw';
    if (c.isCheckmate()) result = c.turn() === 'w' ? 'black' : 'white'; // side to move is mated
    void finalize(result, reasonFor(c));
    return true;
  }, [finalize]);

  const runBotMove = useCallback(async () => {
    const c = chessRef.current;
    setState((s) => ({ ...s, status: 'bot_thinking' }));
    const ply = c.history().length;
    const { uci } = await deps.getMove(c.fen(), { targetElo: botStrengthElo, gameId, ply, moveTimeMs: 1500 });
    c.move({ from: uci.slice(0, 2), to: uci.slice(2, 4), promotion: uci.slice(4, 5) || undefined });
    setPositionState(c.fen());
    if (!checkGameOver()) setState((s) => ({ ...s, status: 'user_turn', lastMove: { from: uci.slice(0,2), to: uci.slice(2,4) } }));
  }, [deps, botStrengthElo, gameId, checkGameOver]);

  const tryUserMove = useCallback((from: string, to: string, promotion?: 'q'|'r'|'b'|'n'): boolean => {
    const c = chessRef.current;
    if (state.status !== 'user_turn') return false;
    let mv;
    try { mv = c.move({ from, to, promotion: promotion ?? 'q' }); } catch { mv = null; }
    if (!mv) return false;
    setPositionState(c.fen());
    if (checkGameOver()) return true;
    void runBotMove();
    return true;
  }, [state.status, checkGameOver, runBotMove]);

  const resign = useCallback(() => {
    void finalize(userColor === 'white' ? 'black' : 'white', 'resign');
  }, [finalize, userColor]);

  const flip = useCallback(() => {
    setState((s) => ({ ...s, orientation: s.orientation === 'white' ? 'black' : 'white' }));
  }, []);

  return { state, position, tryUserMove, resign, flip };
}
```

> Note for the implementer: chess.js v1 `move()` throws on an illegal move (caught above → `false`). If the installed chess.js returns `null` instead, the `try/catch` still yields `false`. Either behavior satisfies the test. `crypto.randomUUID()` is available in jsdom/Node 20.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/play/usePlayController.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/usePlayController.ts apps/web/src/features/play/usePlayController.test.ts
git commit -m "feat(web): add usePlayController client-direct move loop (DEC-K, persist-once, canonical PlayPersistGameRequest)"
```

---

## Task 13: PlaySetupScreen (/play)

**Files:**
- Create: `apps/web/src/features/play/PlaySetupScreen.tsx`
- Test: `apps/web/src/features/play/PlaySetupScreen.test.tsx`

**Interfaces:**
- Consumes: `VillainPicker`, `ColorPicker` (Task 10); `villainForElo` (`@chessiant/shared`); WS05 `useProfile()` from `@/api/useProfile` (reads `['profile', uid]` → `PlayerProfile`); `Button`, `Toggle` from `@/ui`; `Nova` from `@/components/characters`; `react-router-dom` `useNavigate`; WS05 `analytics.logEvent` from `@/lib/analytics`. To keep tests hermetic, this screen accepts an injected `profile?: PlayerProfile` prop overriding the hook.
- Produces: `export default function PlaySetupScreen(props?: { profile?: PlayerProfile }): JSX.Element` (**default export** for the WS05 router) — strength slider (VillainPicker), "Match my Rank" toggle, ColorPicker, "Begin battle" → generates a client `gameId` (`crypto.randomUUID()`), resolves concrete `userColor` (random → coin flip), emits `game_started` analytics, and navigates to `/play/:gameId` carrying `botStrengthElo` + `userColor` via router state. No server call here (DEC-F/DEC-K).
  - **Match my Rank (DEC-J + §10.6.4 whipsaw clamp):** the suggested Elo uses `estimatedRating` only when `rating.gamesRated >= 3`, else `calibration.selfReportedRating` or `1000`. Per §10.6.4 / DEC-J the suggestion is **clamped to within ±100 of the previous game's `botStrengthElo`** when a previous strength is known. The previous strength is read from `profile.calibration` is not the source; instead it is sourced from an injected `lastBotStrengthElo?: number` prop (the screen has no recent-games read of its own — WS13/WS05 own that path). When `lastBotStrengthElo` is undefined, no clamp is applied (first game). This prevents one result from swinging the opponent band by >100 Elo between duels (coverage remediation).

- [ ] **Step 1: Write the failing test**

```tsx
// PlaySetupScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import PlaySetupScreen from './PlaySetupScreen';
import { renderWithProviders } from './__tests__/renderWithProviders';
import { SAMPLE_PLAYER_PROFILE } from '@chessiant/testkit/fixtures';

const navigateMock = vi.fn();
vi.mock('react-router-dom', async (orig) => {
  const actual = await orig<typeof import('react-router-dom')>();
  return { ...actual, useNavigate: () => navigateMock };
});

// SAMPLE_PLAYER_PROFILE has rating.gamesRated >= 3 and estimatedRating 1180.
describe('PlaySetupScreen', () => {
  it('renders the villain picker and a begin button', () => {
    renderWithProviders(<PlaySetupScreen profile={SAMPLE_PLAYER_PROFILE} />, { path: '/play', route: '/play' });
    expect(screen.getByTestId('villain-picker')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /begin battle/i })).toBeInTheDocument();
  });

  it('navigates to /play/:gameId with bot elo + color on begin', async () => {
    navigateMock.mockClear();
    renderWithProviders(<PlaySetupScreen profile={SAMPLE_PLAYER_PROFILE} />, { path: '/play', route: '/play' });
    await userEvent.click(screen.getByRole('button', { name: /begin battle/i }));
    expect(navigateMock).toHaveBeenCalledTimes(1);
    const [to, opts] = navigateMock.mock.calls[0];
    expect(String(to)).toMatch(/^\/play\//);
    expect(opts.state).toMatchObject({ botStrengthElo: expect.any(Number), userColor: expect.stringMatching(/white|black/) });
  });

  it('Match my Rank uses estimatedRating when gamesRated >= 3', async () => {
    navigateMock.mockClear();
    renderWithProviders(<PlaySetupScreen profile={SAMPLE_PLAYER_PROFILE} />, { path: '/play', route: '/play' });
    await userEvent.click(screen.getByRole('button', { name: /match my rank/i }));
    await userEvent.click(screen.getByRole('button', { name: /begin battle/i }));
    expect(navigateMock.mock.calls[0][1].state.botStrengthElo).toBe(SAMPLE_PLAYER_PROFILE.estimatedRating);
  });

  it('Match my Rank clamps the suggestion to within ±100 of the previous game strength (§10.6.4)', async () => {
    navigateMock.mockClear();
    // estimatedRating 1180, previous game 1000 => clamp to 1100
    renderWithProviders(<PlaySetupScreen profile={SAMPLE_PLAYER_PROFILE} lastBotStrengthElo={1000} />, { path: '/play', route: '/play' });
    await userEvent.click(screen.getByRole('button', { name: /match my rank/i }));
    await userEvent.click(screen.getByRole('button', { name: /begin battle/i }));
    expect(navigateMock.mock.calls[0][1].state.botStrengthElo).toBe(1100);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/PlaySetupScreen.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { PlayerProfile } from '@chessiant/shared';
import { useProfile } from '../../api/useProfile';
import { analytics } from '../../lib/analytics';
import { VillainPicker } from './components/VillainPicker';
import { ColorPicker } from './components/ColorPicker';
import { Button, Toggle } from '../../ui';
import { Nova } from '../../components/characters';

function rankElo(p: PlayerProfile): number {
  if (p.rating.gamesRated >= 3) return p.estimatedRating;          // DEC-J gate
  const self = p.calibration?.selfReportedRating;
  return self ?? 1000;                                             // DEC-J default
}

// §10.6.4 / DEC-J: clamp the per-game change to ±100 of the previous game's chosen strength.
function clampWhipsaw(suggested: number, prev: number | undefined): number {
  if (prev === undefined) return suggested;
  return Math.max(prev - 100, Math.min(prev + 100, suggested));
}

export default function PlaySetupScreen({ profile: injected, lastBotStrengthElo }: { profile?: PlayerProfile; lastBotStrengthElo?: number } = {}) {
  const navigate = useNavigate();
  const hookProfile = useProfile();
  const profile = injected ?? hookProfile.data;
  const [elo, setElo] = useState(1000);
  const [matchRank, setMatchRank] = useState(false);
  const [color, setColor] = useState<'white'|'black'|'random'>('white');

  const effectiveElo = matchRank && profile ? clampWhipsaw(rankElo(profile), lastBotStrengthElo) : elo;

  const begin = () => {
    const gameId = crypto.randomUUID();
    const userColor = color === 'random' ? (Math.random() < 0.5 ? 'white' : 'black') : color;
    analytics.logEvent('game_started', { gameId, botStrengthElo: effectiveElo, userColor, matchRank });
    navigate(`/play/${gameId}`, { state: { botStrengthElo: effectiveElo, userColor } });
  };

  return (
    <div data-testid="play-setup">
      <Nova mood="point" />
      <h1>Choose your foe, cadet</h1>
      <VillainPicker elo={effectiveElo} onEloChange={(e) => { setMatchRank(false); setElo(e); }} />
      <Toggle checked={matchRank} onChange={setMatchRank} label="Match my Rank" aria-label="Match my Rank" />
      <ColorPicker value={color} onChange={setColor} />
      <Button variant="primary" onClick={begin}>Begin battle</Button>
    </div>
  );
}
```

> The "Match my Rank" control is a WS05 `Toggle` whose accessible name must be "Match my Rank" (the test clicks `name: /match my rank/i`). If WS05's `Toggle` renders the label as a sibling rather than as its accessible name, the explicit `aria-label="Match my Rank"` above keeps the role query working.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/play/PlaySetupScreen.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/PlaySetupScreen.tsx apps/web/src/features/play/PlaySetupScreen.test.tsx
git commit -m "feat(web): add PlaySetupScreen (villain + color, Match my Rank DEC-J + ±100 whipsaw clamp)"
```

---

## Task 14: PlayScreen (/play/:gameId)

**Files:**
- Create: `apps/web/src/features/play/PlayScreen.tsx`
- Test: `apps/web/src/features/play/PlayScreen.test.tsx`

**Interfaces:**
- Consumes: `usePlayController` (Task 12); `OpponentHeader`, `GameControls` (Task 10), `GameOverDialog` (Task 11); WS05 `ChessBoardView` (root `data-testid="chess-board-view"`), `MoveList`, `CapturedTray` from `@/components/board`; WS05 `moveProviderClient` from `@/lib/engine/moveProviderClient` (browser engine entry, REM-D2) and the `useApi()` client from `@/api/ApiClientProvider`; WS05 `analytics` from `@/lib/analytics`; `react-router-dom` `useParams`/`useLocation`/`useNavigate`. Router `location.state` carries `{ botStrengthElo, userColor }` from setup. `deps` are **injectable** via props for tests.
- Produces: `export default function PlayScreen(props?: { deps?: PlayControllerDeps }): JSX.Element` (**default export** for the WS05 router) — wires `ChessBoardView interactionMode="play"` to `controller.tryUserMove` via `onPieceDrop`; shows `OpponentHeader` with `thinking = state.status==='bot_thinking'`; on game over shows `GameOverDialog` whose "See Nova's debrief" navigates to `/analysis/:gameId` and "Rematch" navigates to `/play`. Default `deps` build from the real `moveProviderClient` + the `useApi()` client: `{ getMove: (fen, o) => moveProviderClient.getMove(fen, o).then(r => ({ uci: r.uci })), persistGame: client.persistGame.bind(client), logEvent: analytics.logEvent }`.

- [ ] **Step 1: Write the failing test**

```tsx
// PlayScreen.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import PlayScreen from './PlayScreen';
import { renderWithProviders } from './__tests__/renderWithProviders';

const navigateMock = vi.fn();
vi.mock('react-router-dom', async (orig) => {
  const actual = await orig<typeof import('react-router-dom')>();
  return {
    ...actual,
    useNavigate: () => navigateMock,
    useParams: () => ({ gameId: 'game-1' }),
    useLocation: () => ({ state: { botStrengthElo: 1000, userColor: 'white' }, pathname: '/play/game-1', search: '', hash: '', key: 'k' }),
  };
});

function deps() {
  return {
    getMove: vi.fn(async () => ({ uci: 'e7e5' })),
    persistGame: vi.fn(async () => ({ gameId: 'game-1', status: 'finished' as const, movesPersisted: 0, analysisQueued: true })),
    logEvent: vi.fn(),
  };
}

describe('PlayScreen', () => {
  it('renders the board and opponent header for the selected villain', () => {
    renderWithProviders(<PlayScreen deps={deps()} />, { path: '/play/:gameId', route: '/play/game-1' });
    expect(screen.getByTestId('opponent-header')).toBeInTheDocument();
    expect(screen.getByTestId('chess-board-view')).toBeInTheDocument(); // WS05 ChessBoardView root testid (pinned)
  });

  it('persists once and offers the debrief on resign', async () => {
    const d = deps();
    renderWithProviders(<PlayScreen deps={d} />, { path: '/play/:gameId', route: '/play/game-1' });
    await screen.findByTestId('opponent-header');
    (await screen.findByRole('button', { name: /resign/i })).click();
    await waitFor(() => expect(d.persistGame).toHaveBeenCalledTimes(1));
    const debrief = await screen.findByRole('button', { name: /debrief/i });
    debrief.click();
    expect(navigateMock).toHaveBeenCalledWith('/analysis/game-1');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/PlayScreen.test.tsx`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```tsx
import { useMemo } from 'react';
import { useNavigate, useParams, useLocation } from 'react-router-dom';
import { moveProviderClient } from '../../lib/engine/moveProviderClient';
import { useApi } from '../../api/ApiClientProvider';
import { analytics } from '../../lib/analytics';
import { usePlayController, type PlayControllerDeps } from './usePlayController';
import { OpponentHeader } from './components/OpponentHeader';
import { GameControls } from './components/GameControls';
import { GameOverDialog } from './components/GameOverDialog';
import { ChessBoardView, MoveList, CapturedTray } from '../../components/board';

export default function PlayScreen({ deps: injectedDeps }: { deps?: PlayControllerDeps } = {}) {
  const navigate = useNavigate();
  const { gameId = '' } = useParams();
  const location = useLocation();
  const client = useApi();
  const st = (location.state ?? {}) as { botStrengthElo?: number; userColor?: 'white'|'black' };
  const botStrengthElo = st.botStrengthElo ?? 1000;
  const userColor = st.userColor ?? 'white';

  const deps: PlayControllerDeps = useMemo(() => injectedDeps ?? {
    getMove: (fen, o) => moveProviderClient.getMove(fen, o).then((r) => ({ uci: r.uci })),
    persistGame: client.persistGame.bind(client),
    logEvent: analytics.logEvent,
  }, [injectedDeps, client]);

  const controller = usePlayController({ gameId, botStrengthElo, userColor, deps });
  const { state, position } = controller;

  return (
    <div data-testid="play-screen">
      <OpponentHeader villain={state.villain} thinking={state.status === 'bot_thinking'} />
      <ChessBoardView
        position={position}
        orientation={state.orientation}
        interactionMode="play"
        pieceSet="cosmic"
        boardTheme="cosmic"
        showCoordinates
        showLegalMoveHints
        onPieceDrop={(from, to) => controller.tryUserMove(from, to)}
      />
      <CapturedTray position={position} />
      <MoveList />
      <GameControls
        onResign={controller.resign}
        onNewGame={() => navigate('/play')}
        onFlip={controller.flip}
        disabled={state.status === 'bot_thinking'}
      />
      {state.gameOver && (
        <GameOverDialog
          open
          info={state.gameOver}
          persisting={state.isPersisting}
          onSeeDebrief={() => navigate(`/analysis/${gameId}`)}
          onRematch={() => navigate('/play')}
          onClose={() => {}}
        />
      )}
    </div>
  );
}
```

> `ChessBoardView` exposes `data-testid="chess-board-view"` on its root (WS05, pinned). The test asserts that exact testid; no "update if differs" fallback is needed.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web exec vitest run src/features/play/PlayScreen.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/PlayScreen.tsx apps/web/src/features/play/PlayScreen.test.tsx
git commit -m "feat(web): add PlayScreen wiring board + controller + game-over debrief CTA"
```

---

## Task 15: Feature barrels + full suite + typecheck/lint gate

**Files:**
- Create: `apps/web/src/features/play/index.ts`
- Create: `apps/web/src/features/play/index.test.ts`
- Create: `apps/web/src/features/analysis/index.ts`

**Interfaces:**
- Consumes: all task outputs above.
- Produces:
  - `apps/web/src/features/play/index.ts` re-exports `PlaySetupScreen`, `PlayScreen` (as **default re-exports** for the router AND as named exports for convenience), and `usePlayController`.
  - `apps/web/src/features/analysis/index.ts` re-exports `AnalysisScreen` (default + named) and `useAnalysis`/`useRerunAnalysis`.
  - These barrels are what WS05's router (`router.tsx`, owned by WS05) imports to mount `/play`, `/play/:gameId`, `/analysis/:gameId`. **Export-style contract (followability remediation):** the screen components are authored as **default exports** so WS05's `React.lazy(() => import('@/features/<area>/<Screen>'))` resolves a `default`. The barrels also surface named exports for direct import. WS05 wires the routes; WS11 only provides the components via these files.

- [ ] **Step 1: Write the failing test**

No new behavior test. Add a barrel-shape assertion to confirm the public surface (place in `apps/web/src/features/play/index.test.ts`):

```ts
// index.test.ts
import { describe, it, expect } from 'vitest';
import PlaySetupScreenDefault, { PlaySetupScreen, PlayScreen, usePlayController } from './index';
import AnalysisScreenDefault, { AnalysisScreen, useAnalysis, useRerunAnalysis } from '../analysis/index';

describe('feature barrels', () => {
  it('play barrel exports the screens (named + default) and controller', () => {
    expect(typeof PlaySetupScreen).toBe('function');
    expect(typeof PlayScreen).toBe('function');
    expect(typeof PlaySetupScreenDefault).toBe('function'); // default = PlaySetupScreen for router lazy-import
    expect(typeof usePlayController).toBe('function');
  });
  it('analysis barrel exports the screen (named + default) and hooks', () => {
    expect(typeof AnalysisScreen).toBe('function');
    expect(typeof AnalysisScreenDefault).toBe('function');
    expect(typeof useAnalysis).toBe('function');
    expect(typeof useRerunAnalysis).toBe('function');
  });
});
```

> The screen files themselves use `export default function …` (Tasks 8, 13, 14). The barrels both re-export the default (so direct `import Screen from '@/features/play/PlaySetupScreen'` works for the WS05 router's per-file lazy import) and surface named exports here. If WS05's router lazy-imports the screen FILE (not the barrel), the file's default export is what matters — Tasks 13/14/8 already default-export.

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web exec vitest run src/features/play/index.test.ts`
Expected: FAIL — `Cannot find module './index'`.

- [ ] **Step 3: Write minimal implementation**

`apps/web/src/features/play/index.ts`:

```ts
export { default as PlaySetupScreen } from './PlaySetupScreen';
export { default as PlayScreen } from './PlayScreen';
export { default } from './PlaySetupScreen'; // convenience default = setup screen
export { usePlayController } from './usePlayController';
export type { PlayControllerDeps, PlayControllerArgs } from './usePlayController';
```

`apps/web/src/features/analysis/index.ts`:

```ts
export { default as AnalysisScreen } from './AnalysisScreen';
export { default } from './AnalysisScreen';
export { useAnalysis, useRerunAnalysis } from './useAnalysis';
```

- [ ] **Step 4: Run the full slice + typecheck + lint**

Run: `pnpm --filter web exec vitest run src/features/play src/features/analysis`
Expected: PASS (all suites from Tasks 1–15).

Run: `pnpm --filter web typecheck`
Expected: PASS — no type errors in `features/play/**` or `features/analysis/**`.

Run: `pnpm --filter web lint`
Expected: PASS — no lint errors in the two owned dirs.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/features/play/index.ts apps/web/src/features/play/index.test.ts apps/web/src/features/analysis/index.ts
git commit -m "feat(web): export Play & Analysis feature barrels (default+named) for router wiring (WS05)"
```

---

## Self-Review notes (coverage map)

- **Play setup (§5.10.4):** Task 10 (VillainPicker/ColorPicker) + Task 13 (PlaySetupScreen, Match-my-Rank DEC-J gate + ±100/game whipsaw clamp §10.6.4, `game_started` analytics, no server call DEC-F/DEC-K). ✔
- **Play in-game (§5.10.5, §5.15):** Task 9 (types), Task 10 (OpponentHeader/GameControls), Task 11 (GameOverDialog), Task 12 (usePlayController client-direct loop, persist-once via `playPersistGame` with the canonical `PlayPersistGameRequest` incl. `clientRequestId`/`userColor`/`endedAt`, no `pgn`; `game_finished` analytics), Task 14 (PlayScreen wiring). ✔
- **Client-direct move loop + failover/injection (§5.7, DEC-K/DEC-L):** delegated to WS05 `moveProviderClient` (browser engine entry, REM-D2); WS11 consumes via injected `getMove`. No engine logic duplicated here — correct per ownership. ✔
- **Post-game Analysis (§5.10.6, §10):** Task 2 (viewmodels, reads canonical `AnalyzedMove.san`), Task 3 (ClassificationBadge DEC-H), Task 4 (AnalysisMoveList), Task 5 (AccuracySummary), Task 6 (MistakeNavigator DEC-G unclassified handling), Task 7 (useAnalysis polling DEC-E), Task 8 (AnalysisScreen pending/ready/failed + rerun DEC-E; EvalBar receives `{cp,mate}` per DEC-I). ✔
- **Status source DEC-E:** `useAnalysis` reads `analysisGet → { status, analysis? }`, polls 3000ms until terminal; no `Game.analysisStatus`. ✔
- **Eval/mate DEC-I:** view-models pass through `evalBeforeCp|null` + signed mate; EvalBar (WS05) renders `{cp,mate}`. WS11 never clamps a mate into cp, never passes `winPctDrop` to EvalBar. ✔
- **Canonical-type alignment (deps remediations):** reads `Game.gameId` / `GameAnalysis.analyzedAt` / `AnalyzedMove.san`; never reads `Game.createdAt`/`Game.accuracyPct`; uses the 10-member `ErrorCode` with `RESOURCE_EXHAUSTED`. ✔
- **Villain roster ownership:** imported from `@chessiant/shared` (WS01), not WS05. ✔
- **Test infra (REM-B2):** MSW handlers + `FakeMoveProvider` + fixtures come from `@chessiant/testkit`; the only WS11-authored test util is a feature-local `renderWithProviders` inside `play/__tests__/`. No invented fakes/fixtures. ✔
- **MSW test-only (stress remediation):** screens import the real WS05 `ApiClient` via `useApi()`/injected prop in app code; no mock/MSW in shipped code; no separate "Wave-4 wiring". ✔
- **Analytics (REM-E3):** `game_started` (Task 13) and `game_finished` (Task 12) emitted via WS05 `analytics.logEvent`. ✔
- **App Check (REM-E2):** owned by WS05/WS03; WS11 only calls the real client. ✔
- **i18n deferred (REM-G1):** all copy English-only; no language machinery. ✔
- **Router export style (followability remediation):** all three screens are default exports; barrels re-export default + named. ✔
- **EvalBar / ChessBoardView seams pinned (followability remediation):** EvalBar `{cp,mate}`; ChessBoardView root `data-testid="chess-board-view"` — no "update if differs" placeholders. ✔
- **Per-feature layout (REM-G5):** `features/<x>/{components,__tests__}` + screen/controller/viewmodels at root; imports via `@/ui`, `@/components/board`, `@/components/characters`, `@/lib/*`, `@/api/*`, `@/store`. ✔
- **Server authority:** WS11 never writes Game/GameAnalysis/AnalysisJob/Profile; only calls `persistGame`, `getAnalysis`, `rerunAnalysis`, `getProfile`. ✔
- **Ownership:** every created file is under `features/play/**` or `features/analysis/**`. Missing primitives are consumed from WS05/WS01/testkit, never edited. ✔
- **Placeholders:** none — all steps carry real test + impl code; remaining inline notes are integration adaptations (WS05 prop spellings), not TBDs. ✔

**Plan complete.** Recommended execution: subagent-driven (fresh subagent per task, review between).
