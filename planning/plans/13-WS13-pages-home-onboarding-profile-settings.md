# WS13 — Frontend Pages — Home, Onboarding, Profile, Settings Implementation Plan

> **For agentic workers:** Execute this plan with `superpowers:subagent-driven-development` (one fresh subagent per Task, review between Tasks). Every Task is TDD: write the failing test → run it (confirm it FAILS) → minimal implementation → run it (confirm it PASSES) → commit (Conventional Commits). Use `superpowers:test-driven-development` and `superpowers:verification-before-completion`. Never claim a step passed without running it.

**Depends on:** WS01 (`@chessiant/shared` — canonical types/DTOs/contracts, `DEFAULT_SETTINGS`, `EMPTY_PLAYER_PROFILE`, `SEED_CONCEPTS`, `villainForElo` + `Villain` roster, `ErrorEnvelope`/`ErrorCode` per PRD §7.2, `ConceptStrength`, `PlayerProfile`, `UserSettings`, `Game`, `Concept`, `PuzzleServeDTO`, `ConceptCard`, `CalibrationResult`, `LessonLevel`/`ScaffoldLevel`, `WeaknessReportRow`, `CurriculumItem`, the `profile*`/`learning*` request/response DTOs); WS01 `@chessiant/testkit` (`@chessiant/testkit` — MSW server + handler factory, fixture builders, the committed puzzle fixture, `FakeLLMProvider`/`FakeMoveProvider` re-exports — REM-B2); WS05 (frontend design system & shell — `src/ui/**` component library + barrel `@/ui`, the `ApiClient` class + **`ApiClientProvider`/`useApi()` at `@/api`**, `src/state/**` Zustand store, `src/app/**` router/providers, `Nova`/villain character components, gamify components, `ChessBoardView`, the shared `errorCopy(code)` map + `ErrorState`/`EmptyState`/`Skeleton`, the client App Check init, the `analytics.logEvent()` util — REM-E2/E3/G5); WS06 (auth, account & profile — `signInWithGoogle`/`signOut`/`auth` from `apps/web/src/features/auth/**`, `LoginScreen`, `requireAuthLoader`; backend `profileGet`/`profileUpdateSettings`/`profileDeleteAccount` callables — REM-E1); WS08 (`Game` shape + the rating/calibration seeding math invoked server-side — consumed only indirectly via shared DTOs for recent-games/debrief links); WS10 (`learningGradeMove`, `learningStartSession`, `learningGetCurriculum`, **`learningCompleteCalibration`** shapes via shared DTOs); WS07 (`contentGetPuzzles` shape via shared DTOs). All cross-plan dependencies are consumed **only** through `@chessiant/shared` symbols, `@chessiant/testkit` test infrastructure, and the WS05 `ApiClient`/`useApi()` interface — this plan never imports concrete implementation files from another plan's directory (REM-C2).

---

## Goal

Build the four authenticated "status & configuration" pages that frame the Chessiant experience, plus their onboarding/calibration flow:

- **`DashboardScreen` (`/`)** — home base: Stardust/Rank/comet streak, Nova's weakness intel, recent battles, Battle/Train CTAs (PRD §5.10.3).
- **`OnboardingScreen` (`/onboarding`)** — Nova-guided self-report + quick calibration drill that seeds the rating server-side (PRD §5.10.2, US-AUTH-1 tail / DEC-J calibration seeding).
- **`ProfileScreen` (`/profile`)** — cadet dossier: Rank, rating history, per-concept strength heatmap, badges, streak calendar (PRD §5.10.11).
- **`SettingsScreen` (`/settings`)** — `UserSettings` editor with playful controls, sign-out, delete-account, plus a **Licenses/About** sub-screen (PRD §5.10.12, DEC-P, US-AUTH-2/4/5, REM-G4).

All four are **presentational screens composed of WS05 UI components and TanStack Query hooks**. They consume server state via the WS05 `ApiClient` (obtained through `useApi()` from `@/api`; mocked in tests) and the canonical DTOs from `@chessiant/shared`. The **only** Firestore write any of these screens issues is the cosmetic-settings update through `ApiClient.updateSettings` (DEC-P) — everything else is read-only or a Function call (PRD §5.0.3, DEC-P).

### Auth screens scope note (read carefully)

The plan title once named "Auth screens", but per REM-E1 the auth UI (`LoginScreen`, `signInWithGoogle`, `requireAuthLoader`, `getRedirectResult` handling) and the `profile*` backend callables are **owned by WS06** ("Authentication, Account & Profile"); the shell/`NotFoundScreen`/`RootLayout` by WS05. **WS13 does not create or edit any file under `features/auth/**`, `src/app/**`, `src/ui/**`, `src/api/**`, `src/state/**`, or `functions/**`.** This plan delivers the **post-auth account-management surfaces** (Onboarding, Settings sign-out/delete + Licenses, Dashboard greeting) that complete the auth lifecycle from the user's perspective. Where this plan needs an auth primitive it imports it from WS06's barrel (`@/features/auth`); it never re-implements sign-in/out.

## Architecture

- **Two state owners, strict boundary** (PRD §5.0.1, §5.3): TanStack Query v5 owns all server state (`PlayerProfile`, `Concept[]`, recent `Game[]`, `PuzzleServeDTO[]`, `CurriculumItem[]`); the WS05 Zustand store owns ephemeral UI state (toast queue, modal stack). The onboarding calibration board state is screen-local (`useState` + a `chess.js` ref) and is never copied into Zustand. **Screens never copy server state into Zustand.**
- **Pure view-models** (PRD §5.11.3): every screen renders a view-model produced by a pure mapper in `features/<page>/viewmodels.ts`, never a raw DTO. Mappers are the unit-test core (deterministic, no React). Per-feature layout follows REM-G5: `features/<x>/{<X>Screen.tsx, use<X>Controller.ts (where applicable), components/, viewmodels.ts, __tests__/}`.
- **Screens are containers; presentation is WS05 components.** Each screen is a thin composition: Query hooks → view-model mapper → WS05 `ui`/`gamify`/`characters`/`board` components. WS13 creates **page-specific** sub-components (e.g. `WeaknessReportCard`, `StrengthHeatmap`, `SettingsToggleRow`) under its own feature dirs; it never adds to `src/ui/**`.
- **Server authority is absolute** (PRD §5.0.3, DEC-D/DEC-J): Onboarding calibration never computes a rating client-side — it submits self-report via `updateSettings` and drills via `gradeMove`, then calls **`learningCompleteCalibration`** (WS10, REM coverage fix) which **server-side** computes `Rperf`/seed and writes `PlayerProfile.rating` + `PlayerProfile.calibration.{selfReportedRating,puzzleRatingEstimate,completedAt}`. The screen only reads `calibration.completedAt` (via `getProfile`) to know it is done.
- **Calibration gate** (PRD §5.2): `requireAuthLoader` (WS06) redirects uncalibrated users to `/onboarding` and calibrated users away from it. WS13 screens assume the gate has run; Onboarding's completion is "the server set `calibration.completedAt`" — which is now actually written by `learningCompleteCalibration`, closing the stress-test blocker that previously trapped every new user on `/onboarding` forever.

## Tech Stack

Node 20; pnpm; TypeScript 5 **strict** (`noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`); React 18; Vite 5 (`@vitejs/plugin-react-swc`); Tailwind CSS v4 (`@theme` tokens from WS05); TanStack Query v5; Zustand v4 (WS05 store); Framer Motion (`motion`); `react-chessboard` v5 (MIT) via WS05 `ChessBoardView`; `chess.js` v1 (BSD-2); `lucide-react`; `zod` (shared schemas); `react-router-dom` v6 data router (WS05 owns the router; WS13 exports **default-exported** screen components consumed by it — see export-style note below). Tests: **Vitest + @testing-library/react + @testing-library/user-event + jsdom**, with a **mocked `ApiClient`** injected through `@/api`'s `ApiClientProvider` (no live Functions/LLM/engine in unit tests). Test infrastructure (fixture builders, MSW handlers) imported from **`@chessiant/testkit`** (REM-B2) — WS13 invents no fakes/fixtures/harness of its own. Firebase web SDK auth primitives imported from WS06 (`@/features/auth`).

## Global Constraints

**Stack pins (from CONTRACTS.md + REM-G2/G3/G4):** Node 20; pnpm; TypeScript 5 strict; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (motion); react-chessboard v5 (MIT); chess.js v1 (BSD-2); Vitest + Testing Library + Playwright; LLM key server-side only; avoid chessground (GPL), react-chessboard is MIT. Default stockfish path is single-threaded so **no COOP/COEP headers** are required (REM-G2; those headers + `firebase.json` are WS14/WS05, not WS13). The stockfish.js GPL-3.0 source-availability obligation is satisfied by the **Licenses/About** screen this plan builds, which links to the exact upstream source (REM-G4).

**Canonical shared symbols (authored by WS01, consumed verbatim — REM-B1/B2/C1..C9):**
- **Import path is always `@chessiant/shared`** (REM-B1). WS13 never re-declares a canonical entity. If WS05's `src/types/shared.ts` exists, it is a pure `export * from '@chessiant/shared'` plus client-only view-model types — WS13 still imports canonical entities from `@chessiant/shared` directly.
- **`ErrorEnvelope`/`ErrorCode` = PRD §7.2 verbatim** (REM-C1). The 10-value enum is `'UNAUTHENTICATED'|'PERMISSION_DENIED'|'INVALID_ARGUMENT'|'NOT_FOUND'|'ALREADY_EXISTS'|'FAILED_PRECONDITION'|'RESOURCE_EXHAUSTED'|'DEADLINE_EXCEEDED'|'UNAVAILABLE'|'INTERNAL'`. **There is no `RATE_LIMITED`** — the rate-limit code is `RESOURCE_EXHAUSTED`. Any WS13 `ErrorCode` literal/switch must use exactly this set (fixes the stress/critic ErrorCode-divergence findings). WS13 never hand-rolls error copy — it calls WS05's shared `errorCopy(code)` map.
- **`ConceptStrength` = `{ conceptId: string; weaknessScore: number; sampleCount: number; lastObservedAt: number; sources: { games: number; drills: number } }`** (canonical, REM stress fix). WS13 **imports it from `@chessiant/shared`** — it does **not** redefine it with a `updatedAt` field. All heatmap/weakness mappers read `lastObservedAt`, never `updatedAt`.
- **`LessonLevel = 'beginner' | 'intermediate' | 'advanced'`** (REM-C7) — the lesson cache key axis. The numeric `0|1|2|3` scaffold axis is a **separate** type `ScaffoldLevel` (REM-C7). WS13's weakness-row "suggested entry level" uses `ScaffoldLevel` (numeric 0–3), NOT `LessonLevel`; the two are never conflated.
- **`ConceptCard`** is the canonical card wire form (REM-C6); `learningGradeMove` returns `cardState?: ConceptCard` (no `ConceptCardState` string union — WS13 does not invent one).
- **`SessionItem` embeds `puzzle?: PuzzleServeDTO`** (REM-C8) — drill items carry their served puzzle inline.
- **`villainForElo(elo): Villain`** and the `Villain` type live in **`@chessiant/shared`** (REM coverage fix) — WS13 imports them from `@chessiant/shared`, not from a WS05 `lib/villains`.
- **`DEFAULT_SETTINGS: UserSettings`** and **`EMPTY_PLAYER_PROFILE(uid, now)`** live in `@chessiant/shared` (REM-B3) — WS13 tests use them via `@chessiant/testkit` builders rather than hand-rolled literals.

**ApiClient request/response shapes (DEC-Q, pinned in `@chessiant/shared`, consumed via `useApi()` — REM stress/critic fixes):**
```ts
// Obtained as: const api = useApi();  // from '@/api' (WS05) — hook name is `useApi`, NOT `useApiClient`
class ApiError extends Error { code: ErrorCode; status: number; reason?: string; retryAfterMs?: number; requestId: string; }
interface ApiClient {
  getProfile(): Promise<PlayerProfile>;
  getConcepts(): Promise<Concept[]>;
  getRecentGames(limit: number): Promise<Game[]>;          // owner-scoped recent battles read (REM stress fix)
  getCurriculum(): Promise<CurriculumItem[]>;
  getPuzzles(req: { conceptId: string; ratingBand: string; excludePuzzleIds: string[]; limit: number }): Promise<PuzzleServeDTO[]>;
  gradeMove(req: { conceptId: string; puzzleId: string; lineUci: string[]; hintsUsed: number; msToSolve?: number }):
    Promise<{ status: 'continue'|'solved'|'wrong'; expectedReplyUci?: string; cardState?: ConceptCard; mastered?: boolean }>;
  startSession(req: { clientRequestId: string; maxItems: number; mode?: 'mission'|'concept'; conceptId?: string; personalize?: boolean }):
    Promise<{ sessionId: string; items: SessionItem[] }>;   // SessionItem embeds puzzle (REM-C8)
  completeCalibration(req: { selfReportedRating: number | null }):
    Promise<{ calibration: CalibrationResult; rating: RatingState }>;   // learningCompleteCalibration (REM coverage fix)
  updateSettings(patch: Partial<UserSettings>): Promise<{ settings: UserSettings }>;  // sends { settings: patch } on the wire (REM fix)
  deleteAccount(req: { confirm: 'DELETE' }): Promise<ProfileDeleteAccountResponse>;   // { status: 'queued'|'in_progress'|'complete' } (REM fix)
}
```
> These signatures are **owned by WS05/WS01**; WS13 consumes them verbatim. The previous draft's `updateSettings(settings: UserSettings)` (full object), `deleteAccount()` (no arg), and absence of `getRecentGames`/`completeCalibration` are corrected here to match the canonical DTOs. If WS05's actual `ApiClient` differs, that is a WS05/WS01 reconciliation at integration — WS13 codes to the canonical shapes above and flags any seam.

**Conventions (from CONTRACTS.md + REM-G1/G5):**
- Executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between). Branch per plan: `feat/ws13-frontend-pages`; integrate to `main` after Wave 3.
- TDD: write failing test → run (fails) → minimal impl → run (passes) → commit. Conventional Commits.
- Frontend test layer = Vitest + Testing Library (units) with a **mocked `ApiClient`** injected via `@/api`'s `ApiClientProvider`; MSW handlers and fixtures come from `@chessiant/testkit` (REM-B2). Playwright e2e is WS14's hermetic emulator harness (REM-F3), not here. Never call live LLM/engine/Functions in unit tests.
- **Screen export style:** every WS13 route screen is a **default export** (`export default function DashboardScreen() {…}`) so WS05's `React.lazy(() => import('@/features/<area>/<Screen>'))` resolves without an adapter; the feature `index.ts` barrel additionally re-exports the named symbol for non-lazy consumers (fixes the export-style followability finding). Coordinate the barrel names with WS05's router at integration.
- An agent **NEVER edits files outside its ownership row**. Needed shared symbols are ADDED to `@chessiant/shared` by WS01 (this plan flags any gap as "add to shared in WS01"); needed UI primitives are added to `src/ui/**` by WS05; backend callables (`learningCompleteCalibration`, `getRecentGames` source, gamification fields) are added by WS10/WS08/WS01.
- Every backend interaction goes through the WS05 `ApiClient`. The **only** client write is settings through `ApiClient.updateSettings` (DEC-P). Endpoint names are exactly DEC-Q. Firestore paths obey Appendix-A ownership.
- **i18n deferred (REM-G1):** MVP is English-only. `locale` is stored/validated but no i18n machinery is built. The Settings screen presents the language control **disabled with a "coming soon" affordance** (it does not offer a working locale picker), and copy is authored in English. Default `locale = 'en'`.

**This plan's ownership row (from CONTRACTS.md + REM-E1):**

| Plan | Owns (creates/edits) |
|---|---|
| WS13 Pages: Home/Onboarding/Profile/Settings | `apps/web/src/features/home/**`, `apps/web/src/features/onboarding/**`, `apps/web/src/features/profile/**`, `apps/web/src/features/settings/**` |

WS13 creates/edits **only** files under those four directories. It does **not** touch `src/ui/**`, `src/api/**`, `src/app/**`, `src/state/**`, `src/assets/**`, `src/types/**`, `features/auth/**`, `features/play/**`, `features/analysis/**`, `features/learn/**`, `features/drill/**`, `features/review/**`, or any `packages/**` / `functions/**`. Shared test infrastructure is consumed from `@chessiant/testkit` (WS01-owned), never re-implemented.

**Definition of Done (whole app, from CONTRACTS.md):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; the hermetic Playwright happy-path e2e (REM-F3: sign in → play a game → see analysis → do a lesson+drill → see profile update, all against the Emulator Suite with `FakeLLMProvider`/`FakeMoveProvider` + testkit puzzle fixture) green; `firebase deploy` config validated. **WS13's local slice of DoD:** `pnpm --filter web typecheck && pnpm --filter web lint && pnpm --filter web test` green for all files under the four owned dirs; every screen renders loading/ready/empty/error states from a mocked `ApiClient`; Onboarding completes (self-report + calibration drills + `completeCalibration`) against the mocked client and routes to `/`; Settings round-trips a cosmetic edit through `updateSettings`, surfaces sign-out + delete-account confirm (`{confirm:'DELETE'}`), and exposes the Licenses/About screen.

---

## Consumed shared symbols (from `@chessiant/shared`, authored in WS01)

Imported via the `@chessiant/shared` package (REM-B1). Exact signatures this plan relies on (verbatim — WS13 redefines none of these):

```ts
// types.ts (PRD §4 / DEC-P / DEC-J / DEC-G)
type UserSettings = {
  boardTheme: string; pieceSet: string; showCoordinates: boolean; showLegalMoveHints: boolean;
  soundEnabled: boolean; confirmMoveOnDrop: boolean; autoPromoteQueen: boolean;
  preferredColor: 'white' | 'black' | 'random'; personalizeLearning: boolean;
  coachTone: 'concise' | 'encouraging' | 'technical'; dailyReviewGoal: number;
  selfReportedRating: number | null; locale: string; emailOptIn: boolean;
};
declare const DEFAULT_SETTINGS: UserSettings;                       // REM-B3
interface RatingState { rating: number; rd: number; gamesRated: number; lastRatingPeriodAt: number; seeded: boolean; }
interface CalibrationResult { selfReportedRating: number | null; puzzleRatingEstimate: number | null; completedAt: number | null; }
interface ConceptStrength { conceptId: string; weaknessScore: number; sampleCount: number; lastObservedAt: number; sources: { games: number; drills: number }; }  // §10.5; higher = weaker, 0..1 — CANONICAL (REM fix)
interface PlayerProfile {
  uid: string; rating: RatingState; estimatedRating: number | null; ratingConfidence: number;
  calibration: CalibrationResult | null; conceptStrengths: Record<string, ConceptStrength>;
  gamesAnalyzed: number; drillsCompleted: number; updatedAt: number;
  // gamification read fields (REM stress fix — see note below): stardust, rank, streak, badges, ratingHistory
}
declare function EMPTY_PLAYER_PROFILE(uid: string, now: number): PlayerProfile;   // REM-B3
interface Concept { id: string; name: string; category: 'tactic'|'strategy'|'endgame'|'opening'; lichessThemes: string[]; prerequisiteIds: string[]; baseDifficulty: number; active: boolean; }
interface Game { gameId: string; status: 'finished'; result: 'white'|'black'|'draw'; userColor: 'white'|'black'; botStrengthElo: number; pgn: string; movesUci: string[]; createdAt: number; accuracyPct?: number; }
interface PuzzleServeDTO { puzzleId: string; fen: string; sideToMove: 'w'|'b'; ratingBand: string; themes: string[]; }
interface SessionItem { conceptId: string; puzzleId: string; puzzle?: PuzzleServeDTO; /* …DEC-X */ }   // embeds puzzle (REM-C8)
interface ConceptCard { conceptId: string; state: 'learning'|'reviewing'|'mastered'; qualifyingCount: number; mastered: boolean; fsrsSerialized: unknown; /* …DEC-N */ }  // REM-C6
type ErrorCode = 'UNAUTHENTICATED'|'PERMISSION_DENIED'|'INVALID_ARGUMENT'|'NOT_FOUND'|'ALREADY_EXISTS'|'FAILED_PRECONDITION'|'RESOURCE_EXHAUSTED'|'DEADLINE_EXCEEDED'|'UNAVAILABLE'|'INTERNAL';  // §7.2 verbatim (REM-C1)
interface ErrorEnvelope { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string; }
interface Villain { id: string; name: string; minElo: number; maxElo: number; mood?: string; }
declare function villainForElo(elo: number): Villain;               // REM coverage fix — lives in shared
type LessonLevel = 'beginner' | 'intermediate' | 'advanced';        // REM-C7
type ScaffoldLevel = 0 | 1 | 2 | 3;                                 // REM-C7 — separate numeric axis
interface WeaknessReportRow { conceptId: string; name: string; category: Concept['category']; weaknessScore: number; sampleCount: number; scaffoldLevel: ScaffoldLevel; }  // REM-C9 (server-classified shape; suggested entry uses numeric scaffold level)
interface CurriculumItem { concept: Concept; status: 'locked'|'not_started'|'learning'|'liberated'; weaknessScore: number | null; dueCount: number; prerequisitesMet: boolean; }  // REM-C9
interface ProfileDeleteAccountResponse { status: 'queued'|'in_progress'|'complete'; }
```

> **add to shared in WS01 (gamification read fields) — REM stress fix:** Dashboard/Profile gamification widgets read `profile.stardust: number`, `profile.rank: number`, `profile.streak: { current: number; longest: number; lastActiveDay: string /* yyyy-mm-dd */; activeDays: string[] }`, `profile.badges: { id: string; earnedAt: number }[]`, and `profile.ratingHistory: { at: number; estimatedRating: number; accuracyPct: number | null }[]`. **These MUST be added to the canonical `PlayerProfile` in `@chessiant/shared` (WS01) AND computed/written by a backend plan (WS08 profile transaction or WS10) — the stress test flagged that as written they are read but never produced.** WS13 reads them through narrow optional accessors (`profile.stardust ?? 0`, `profile.streak?.current ?? 0`, `profile.ratingHistory ?? []`, etc.) so the screens degrade gracefully to zeros/empty until the backend ships them; the unit tests cover both the present and absent paths. WS13 never adds these itself; the canonical home is `@chessiant/shared` and the producer is a backend plan — both are flagged at the Wave-3 seam list below.

> **WS05 components consumed (presentational, no fetching):** `Button`, `Card`, `Pill`, `Toggle`/`Switch`, `Slider`, `Modal`/`ConfirmDialog`, `Toast`/`useToast`, `ProgressBar`, `ProgressRing`, `Badge`, `Avatar`/`Mascot` (`who:'nova'|VillainId`, `mood`), `Chip`/`ConceptChip`, `Skeleton`, `EmptyState`, `ErrorState`, `StarBurst`, `CoachBubble`, `Nova`, `Tooltip`; gamify `StardustBar`, `RankBadge`, `StreakComet`, `DailyGoalRing`; board `ChessBoardView`. WS13 imports these from their WS05 barrels (`@/ui`, `@/components/gamify`, `@/components/characters`, `@/components/board`). The shared `errorCopy(code: ErrorCode): string` map and the `ApiClientProvider`/`useApi()` context live at `@/api` (WS05). The `analytics.logEvent(name, payload)` util (REM-E3) is at `@/lib/analytics` (WS05); WS13 calls it at named §14.5 events.

---

## File Structure (every file WS13 creates — all within owned dirs)

Per REM-G5 the per-feature layout is `features/<x>/{<X>Screen.tsx, use<X>Controller.ts, components/, viewmodels.ts, __tests__/}`. Shared WS13-local test helpers live under `home/test-utils/` (nested to stay strictly within WS13's owned `home/` dir; they re-export `@chessiant/testkit` builders and add only WS13-screen render glue — no fakes/fixtures invented).

```
apps/web/src/features/
  home/
    DashboardScreen.tsx                 // default export
    index.ts                            // re-export default + named DashboardScreen
    components/
      WeaknessReportCard.tsx            // "Nova's intel" rows
      RecentBattlesList.tsx
      DashboardHeader.tsx               // greeting + Nova + Stardust/Rank/comet/daily-goal
      NewCadetCard.tsx                  // empty-state Nova wave card
    viewmodels.ts                       // toDashboardVM(...) + selectWeaknessRows(...)
    test-utils/
      renderWithProviders.tsx           // wraps QueryClientProvider + ApiClientProvider(@/api) + MemoryRouter
      makeProfile.ts                    // thin wrapper over @chessiant/testkit profile builder
      makeConcepts.ts                   // thin wrapper over @chessiant/testkit concept fixture (SEED_CONCEPTS)
      mockApiClient.ts                  // typed vi.fn() ApiClient
      __tests__/
        harness.test.tsx
    __tests__/
      dashboard.vm.test.ts
      DashboardScreen.test.tsx
      WeaknessReportCard.test.tsx
      RecentBattlesList.test.tsx

  onboarding/
    OnboardingScreen.tsx                // default export
    index.ts
    useCalibration.ts                   // calibration controller hook (drill loop via ApiClient.gradeMove + completeCalibration)
    components/
      SelfReportStep.tsx                // power-meter Slider → selfReportedRating
      CalibrationDrillStep.tsx          // ChessBoardView drill + progress
      OnboardingDoneStep.tsx            // Nova cheer + "Rank assigned!"
    viewmodels.ts                       // step machine + progress mapping
    __tests__/
      onboarding.vm.test.ts
      useCalibration.test.tsx
      SelfReportStep.test.tsx
      OnboardingScreen.test.tsx

  profile/
    ProfileScreen.tsx                   // default export
    index.ts
    components/
      RatingHistoryChart.tsx            // inline SVG line chart, no external chart dep
      StrengthHeatmap.tsx               // per-concept weakness cells
      BadgeGrid.tsx
      StreakCalendar.tsx
    viewmodels.ts                       // toProfileVM(profile, concepts)
    __tests__/
      profile.vm.test.ts
      ProfileScreen.test.tsx
      StrengthHeatmap.test.tsx
      RatingHistoryChart.test.tsx

  settings/
    SettingsScreen.tsx                  // default export
    index.ts
    useSettingsForm.ts                  // optimistic settings form hook (debounced updateSettings)
    components/
      SettingsToggleRow.tsx
      BoardThemePicker.tsx              // live-preview board/piece-set picker (uses ChessBoardView)
      DangerZone.tsx                    // sign-out + delete-account confirm
      LicensesAbout.tsx                 // Licenses/About sub-screen (REM-G4)
    viewmodels.ts                       // settings field descriptors + validation/clamps mirror (DEC-P)
    __tests__/
      settings.vm.test.ts
      useSettingsForm.test.tsx
      DangerZone.test.tsx
      LicensesAbout.test.tsx
      SettingsScreen.test.tsx
```

> **Router wiring note:** WS05 owns `src/app/router.tsx` and lazy-imports these screens by their module path (`@/features/home/DashboardScreen`, etc.). WS13 only **exports** the screens (default export per the export-style convention above) and a barrel `index.ts`. WS13 does not edit the router. If WS05's router references differ, that is a WS05 edit, not WS13 — flagged at the seam list.

---

## Tasks

### Task 1 — Test harness & fixtures (mocked ApiClient + render helper, on top of `@chessiant/testkit`)

**Files:**
- create `apps/web/src/features/home/test-utils/mockApiClient.ts`
- create `apps/web/src/features/home/test-utils/makeProfile.ts`
- create `apps/web/src/features/home/test-utils/makeConcepts.ts`
- create `apps/web/src/features/home/test-utils/renderWithProviders.tsx`
- test `apps/web/src/features/home/test-utils/__tests__/harness.test.tsx`

**Interfaces:**
- **Consumes:** `ApiClient`, `PlayerProfile`, `Concept`, `Game`, `UserSettings`, `RatingState`, `CalibrationResult`, `ConceptStrength`, `CurriculumItem`, `SessionItem`, `ConceptCard`, `ProfileDeleteAccountResponse`, `DEFAULT_SETTINGS`, `EMPTY_PLAYER_PROFILE`, `SEED_CONCEPTS` from `@chessiant/shared`; the profile/concept fixture builders and MSW factory from **`@chessiant/testkit`** (REM-B2 — do not invent parallel builders); `QueryClient`/`QueryClientProvider` (TanStack); `MemoryRouter` (react-router-dom). The WS05 app exposes the `ApiClient` to screens via **`ApiClientProvider` + `useApi()` from `@/api`** (WS05 owns it; hook name is `useApi`, NOT `useApiClient` — corrected per the followability finding). WS13 tests inject a mock through that same provider — **import `ApiClientProvider` from `@/api`**; do not invent a parallel one.
- **Produces (for later WS13 tasks):**
  - `mockApiClient(overrides?: Partial<ApiClient>): { client: ApiClient; spies: { [K in keyof ApiClient]: ReturnType<typeof vi.fn> } }` — every method a `vi.fn()` resolving sensible defaults.
  - `makeProfile(overrides?: DeepPartial<PlayerProfile>): PlayerProfile` — thin wrapper over the `@chessiant/testkit` profile builder seeded from `EMPTY_PLAYER_PROFILE('u1', 0)` (cold-start: `rating:{rating:1000,rd:200,gamesRated:0,lastRatingPeriodAt:0,seeded:false}`, `estimatedRating:null`, `ratingConfidence:0`, `calibration:null`, `conceptStrengths:{}`, `gamesAnalyzed:0`, `drillsCompleted:0`), with deep-merge of overrides.
  - `makeConcepts(): Concept[]` — re-exports the `@chessiant/testkit`/`SEED_CONCEPTS` fixture; must include `forks`, `back-rank-mate`, `pins`, and the `unclassified` sentinel (`active:false`). (Uses the canonical export name `SEED_CONCEPTS`, NOT `CONCEPT_SEED` — corrected per the followability finding.)
  - `renderWithProviders(ui, { client?, route?, queryClient? })` — wraps `QueryClientProvider` + `ApiClientProvider` (from `@/api`) + `MemoryRouter initialEntries={[route ?? '/']}`; returns RTL result + the `client`/`spies`.

**Steps:**
- [ ] Write `harness.test.tsx`: render a throwaway component that calls `useApi().getProfile()` inside a `useEffect`; assert the injected mock's `getProfile` spy was called. Assert `makeProfile({ estimatedRating: 1200 }).estimatedRating === 1200` and `makeProfile().rating.rd === 200`. Assert `makeConcepts().some(c => c.id === 'unclassified' && c.active === false)`. Assert `mockApiClient().spies.deleteAccount` exists and that calling `client.deleteAccount({ confirm: 'DELETE' })` resolves `{ status: 'queued' }` by default.
- [ ] Run `pnpm --filter web test home/test-utils` → expect FAIL (modules missing).
- [ ] Implement the four helpers. `mockApiClient` builds spies with `vi.fn()`; defaults: `getProfile → makeProfile()`, `getConcepts → makeConcepts()`, `getRecentGames → []`, `getCurriculum → []`, `getPuzzles → []`, `gradeMove → { status:'solved' }`, `startSession → { sessionId:'s1', items: [] }`, `completeCalibration → ({ calibration:{ selfReportedRating:1200, puzzleRatingEstimate:1180, completedAt:1 }, rating: makeProfile().rating })`, `updateSettings → (patch) => ({ settings: { ...DEFAULT_SETTINGS, ...patch } })`, `deleteAccount → { status:'queued' }`. `renderWithProviders` creates a `QueryClient` with `retry:false`, `gcTime:Infinity`.
- [ ] Run the test → expect PASS.
- [ ] Commit: `test(ws13): mocked ApiClient + testkit-backed fixtures + render harness`.

---

### Task 2 — Dashboard view-model (`toDashboardVM`)

**Files:**
- create `apps/web/src/features/home/viewmodels.ts`
- test `apps/web/src/features/home/__tests__/dashboard.vm.test.ts`

**Interfaces:**
- **Consumes:** `PlayerProfile`, `Concept`, `Game`, `UserSettings`, `WeaknessReportRow`, `ScaffoldLevel`, `villainForElo` from `@chessiant/shared`. Pure function, no React.
- **Produces:**
```ts
export interface DashboardVM {
  greetingName: string;                 // displayName first word, or "Cadet"
  isNewCadet: boolean;                  // gamesAnalyzed===0 && drillsCompleted===0
  stardust: number; rank: number;
  stardustToNextRank: number;          // 0..1 progress fraction (read field; fallback 0)
  streakDays: number;
  dailyGoal: { done: number; target: number };  // target from UserSettings.dailyReviewGoal
  rankBadge: { estimatedRating: number | null; ratingConfidence: number; provisional: boolean }; // provisional = ratingConfidence < 0.4
  weaknessRows: WeaknessReportRow[];   // top-N by weaknessScore desc, EXCLUDING 'unclassified' (DEC-G), sampleCount>0
  recentGames: { gameId: string; villainName: string; result: 'white'|'black'|'draw'; userWon: boolean; createdAt: number }[]; // last 5
}
export function toDashboardVM(input: {
  profile: PlayerProfile; concepts: Concept[]; games: Game[];
  settings: UserSettings; dueSolvedToday: number; topN?: number;
}): DashboardVM;
export function selectWeaknessRows(profile: PlayerProfile, concepts: Concept[], topN: number): WeaknessReportRow[];
```
- `selectWeaknessRows` sorts `conceptStrengths` (values are canonical `ConceptStrength` keyed by `conceptId`) by `weaknessScore` desc, drops `unclassified` (DEC-G) and entries with `sampleCount===0`, joins `Concept.name`/`category`, and assigns the suggested-entry `scaffoldLevel: ScaffoldLevel` (`0` if `weaknessScore>=0.66`, `1` if `>=0.33`, else `2`). It reads `lastObservedAt` (canonical) where recency matters — never a non-existent `updatedAt`.

**Steps:**
- [ ] Write `dashboard.vm.test.ts`: (a) new cadet → `isNewCadet===true`, `weaknessRows.length===0`. (b) profile with `conceptStrengths:{ 'forks':{conceptId:'forks',weaknessScore:0.8,sampleCount:4,lastObservedAt:10,sources:{games:2,drills:2}}, 'pins':{conceptId:'pins',weaknessScore:0.4,sampleCount:2,lastObservedAt:5,sources:{games:1,drills:1}}, 'unclassified':{conceptId:'unclassified',weaknessScore:0.9,sampleCount:9,lastObservedAt:9,sources:{games:9,drills:0}} }` → `weaknessRows` is `['forks','pins']` in that order, each row's `scaffoldLevel` is the numeric 0/1/2 value, and the list **never** contains `unclassified`. (c) `ratingConfidence:0.3` → `rankBadge.provisional===true`; `0.5` → `false`. (d) `games` of length 7 → `recentGames.length===5`, newest first, `villainName` from `villainForElo(game.botStrengthElo).name`, `userWon` = (`result===userColor`). (e) `greetingName` from `displayName:'Maya Q'` → `'Maya'`; null displayName → `'Cadet'`. (f) gamification accessors: a profile lacking `stardust`/`streak`/`stardustToNextRank` → `stardust===0`, `streakDays===0`, `stardustToNextRank===0` (graceful degrade).
- [ ] Run → expect FAIL.
- [ ] Implement `toDashboardVM`/`selectWeaknessRows`. Per PRD §5.10.3: weakness rows exclude `'unclassified'` (DEC-G); recent games map via `villainForElo` (§5.4.5, imported from `@chessiant/shared`); provisional badge at `ratingConfidence < 0.4` (DEC-J). Read XP/streak via optional accessors (`profile.stardust ?? 0`, `profile.rank ?? 0`, `profile.streak?.current ?? 0`, `profile.ratingHistory ?? []`).
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): dashboard view-model with weakness/recent-games mapping`.

---

### Task 3 — Dashboard presentational sub-components

**Files:**
- create `apps/web/src/features/home/components/DashboardHeader.tsx`
- create `apps/web/src/features/home/components/WeaknessReportCard.tsx`
- create `apps/web/src/features/home/components/RecentBattlesList.tsx`
- create `apps/web/src/features/home/components/NewCadetCard.tsx`
- test `apps/web/src/features/home/__tests__/WeaknessReportCard.test.tsx`
- test `apps/web/src/features/home/__tests__/RecentBattlesList.test.tsx`

**Interfaces:**
- **Consumes:** `DashboardVM` (Task 2); WS05 `StardustBar`, `RankBadge`, `StreakComet`, `DailyGoalRing`, `Card`, `ConceptChip`, `ProgressBar`, `Button`, `Avatar`/`Nova`, `EmptyState` (from `@/components/gamify`, `@/ui`, `@/components/characters`); `Link`/`useNavigate` (react-router-dom).
- **Produces:**
```ts
export function DashboardHeader(props: { vm: DashboardVM }): JSX.Element;
export function WeaknessReportCard(props: { rows: DashboardVM['weaknessRows']; onTrain(id:string):void; onDrill(id:string):void; onBattle(id:string):void }): JSX.Element;
export function RecentBattlesList(props: { games: DashboardVM['recentGames']; onOpenDebrief(gameId:string):void }): JSX.Element;
export function NewCadetCard(props: { onBattle():void }): JSX.Element;
```

**Steps:**
- [ ] Write `WeaknessReportCard.test.tsx`: render with two rows; assert each row shows its concept name + a weakness meter (`ProgressBar` with `value` = `weaknessScore`) and three buttons; clicking "Drill" calls `onDrill('forks')`. Empty rows → renders nothing (parent shows `NewCadetCard`).
- [ ] Write `RecentBattlesList.test.tsx`: render 3 games; assert "vs {villainName}", a win/loss label (icon+label, color-independent per §5.4.7), and a "Nova's debrief" link calling `onOpenDebrief(gameId)`.
- [ ] Run both → expect FAIL.
- [ ] Implement all four. Per PRD §5.10.3 wireframe: header = greeting + `Nova mood="happy"` + `StardustBar`/`RankBadge`/`StreakComet`/`DailyGoalRing`; `WeaknessReportCard` rows = `ConceptChip` + weakness meter + Battle/Train/Drill CTAs; `RecentBattlesList` last 5 → debrief links; `NewCadetCard` = `Nova mood="wave"` + copy "Battle your first alien, then I'll spot your weak planets." Use icon+label for results (no color-only).
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): dashboard header, weakness report, recent battles, new-cadet card`.

---

### Task 4 — DashboardScreen (container, all states)

**Files:**
- create `apps/web/src/features/home/DashboardScreen.tsx`
- create `apps/web/src/features/home/index.ts`
- test `apps/web/src/features/home/__tests__/DashboardScreen.test.tsx`

**Interfaces:**
- **Consumes:** `useApi()` (`@/api`), TanStack `useQuery`/`useQueryClient`, Tasks 2–3 outputs, WS05 `Skeleton`/`EmptyState`/`ErrorState`/`Button`, the shared `errorCopy(code)` map (`@/api`), and `analytics.logEvent` (`@/lib/analytics`). Query keys per PRD §5.12: `['profile', uid]` (`getProfile`, staleTime 60s), `['recentGames', uid]` (`getRecentGames(5)` — the owner-scoped recent-battles read now exists on `ApiClient` per the REM stress fix, so no direct Firestore access from this layer), `['concepts']` (`getConcepts`, 24h staleTime), `['curriculum', uid]` (`getCurriculum`, prefetched for the Train CTA). Navigation: `useNavigate` to `/play`, `/learn`, `/learn/:id`, `/drill/:id`, `/analysis/:gameId`.
- **Produces:** `export default function DashboardScreen(): JSX.Element` and `index.ts` re-export (default + named). Consumed by WS05 router at `index: true` (lazy default import).

> **Recent-games source (resolved per REM stress fix):** Dashboard reads recent battles through **`useApi().getRecentGames(5)`** — WS05's `ApiClient` now exposes this owner-scoped read (added per the stress finding that previously left the list rendering empty). WS13 codes to that method; tests cover both the populated and empty paths. The earlier "render `[]` until WS05 adds it" hedge is removed.

**Steps:**
- [ ] Write `DashboardScreen.test.tsx` with `renderWithProviders`: (a) **loading** — `getProfile` pending → header/list skeletons present. (b) **ready** (mock returns a profile with weaknesses + `getRecentGames` returns 3 games) → greeting, `RankBadge`, weakness rows, recent battles render; clicking the "Battle" CTA navigates to `/play` (assert via a route-spy component). (c) **empty/new cadet** — `makeProfile()` (zero games, empty `getRecentGames`) → `NewCadetCard` shown, weakness card hidden. (d) **error** — `getProfile` rejects with `new ApiError('INTERNAL', 500, { requestId:'r1' })` → `ErrorState` rendering `errorCopy('INTERNAL')` + retry button; clicking retry re-invokes `getProfile`.
- [ ] Run → expect FAIL.
- [ ] Implement. Compose Query hooks → `toDashboardVM` → sub-components. Handle the four states per PRD §5.10.3 + §5.13 using WS05's `Skeleton`/`EmptyState`/`ErrorState` + `errorCopy`. Wire CTAs to navigation. Emit `analytics.logEvent('dashboard_viewed', {...})` on first ready render (REM-E3, §14.5). Export default + barrel.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): DashboardScreen container with loading/ready/empty/error states`.

---

### Task 5 — Onboarding view-model & step machine

**Files:**
- create `apps/web/src/features/onboarding/viewmodels.ts`
- test `apps/web/src/features/onboarding/__tests__/onboarding.vm.test.ts`

**Interfaces:**
- **Consumes:** `PlayerProfile`, `UserSettings`, `PuzzleServeDTO` from `@chessiant/shared`. Pure, no React.
- **Produces:**
```ts
export type OnboardingStep = 'intro' | 'selfReport' | 'drilling' | 'grading' | 'done';
export interface OnboardingVM {
  step: OnboardingStep;
  selfReportedRating: number;          // slider value, clamped [400,2400]
  totalPuzzles: number; solvedCount: number; currentIndex: number;
  progressDots: ('done'|'current'|'pending')[];
  isComplete: boolean;                 // profile.calibration?.completedAt != null
}
export function initialOnboardingVM(profile: PlayerProfile, settings: UserSettings): OnboardingVM;
export function clampSelfReport(n: number): number;          // [400,2400]
export function advanceAfterGrade(vm: OnboardingVM, graded: { status:'solved'|'wrong'|'continue' }): OnboardingVM;  // bumps index/solvedCount; moves to 'done' when index===totalPuzzles
export function deriveStepFromProfile(profile: PlayerProfile): OnboardingStep; // 'done' if completedAt set
```

**Steps:**
- [ ] Write `onboarding.vm.test.ts`: `clampSelfReport(100)===400`, `clampSelfReport(9000)===2400`, `clampSelfReport(1234)===1234`. `initialOnboardingVM` with `settings.selfReportedRating:null` → `selfReportedRating===1000`, `step==='intro'`. With `profile.calibration.completedAt: 123` → `deriveStepFromProfile()==='done'`, `isComplete===true`. `advanceAfterGrade` over a 4-puzzle VM: after 4 `'solved'` grades → `step==='done'`, `solvedCount===4`, `currentIndex===4`; a `'wrong'` still advances index but does not increment `solvedCount`; `'continue'` does not advance index.
- [ ] Run → expect FAIL.
- [ ] Implement per PRD §5.10.2: self-report seeds `selfReportedRating`; calibration is a fixed short set (default `totalPuzzles=4`, configurable). Server owns rating computation — VM only tracks UI progress and reads `calibration.completedAt` (DEC-J).
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): onboarding step-machine view-model`.

---

### Task 6 — Calibration controller hook (`useCalibration`)

**Files:**
- create `apps/web/src/features/onboarding/useCalibration.ts`
- test `apps/web/src/features/onboarding/__tests__/useCalibration.test.tsx`

**Interfaces:**
- **Consumes:** `useApi()` (`getPuzzles`, `gradeMove`, `updateSettings`, `completeCalibration`, `getProfile`); screen-local `useState` + a `Chess` ref for the live board (calibration board state is transient and screen-local, so local state avoids cross-store coupling); `chess.js`; `PuzzleServeDTO`, `CalibrationResult`. Per PRD §5.10.2 + DEC-D, grading is server-authoritative: each move → `gradeMove({ conceptId, puzzleId, lineUci, hintsUsed:0, msToSolve })`; `'continue'` auto-plays `expectedReplyUci`; on completion the hook calls **`completeCalibration({ selfReportedRating })`** (WS10's `learningCompleteCalibration`, the REM coverage fix that actually writes `PlayerProfile.calibration.completedAt` + the seed `rating`).
- **Produces:**
```ts
export interface CalibrationController {
  vm: OnboardingVM;
  currentPuzzle?: PuzzleServeDTO;
  position: string;                    // current FEN of the active calibration puzzle
  setSelfReport(n: number): void;
  submitSelfReport(): Promise<void>;   // ApiClient.updateSettings({ selfReportedRating }) then load puzzles
  onUserMove(from: string, to: string, promotion?: 'q'|'r'|'b'|'n'): Promise<boolean>; // chess.js validate → gradeMove
  finish(): Promise<void>;             // ApiClient.completeCalibration({ selfReportedRating }) then refetch getProfile so calibration.completedAt is read
  state: 'idle'|'loadingPuzzles'|'drilling'|'grading'|'completing'|'done'|'error';
}
export function useCalibration(): CalibrationController;
```
- **Calibration `conceptId` / puzzle source:** Per DEC-C `contentGetPuzzles` requires a `conceptId`. **MVP default for WS13:** `getPuzzles({ conceptId: 'fundamentals', ratingBand: bandFor(selfReportedRating), excludePuzzleIds: [], limit: 4 })` where `bandFor` maps the slider value to a 200-pt band string (DEC-B). The canonical calibration probe `conceptId` is an **integration seam with WS10/WS07** (flagged below); `'fundamentals'` is the documented placeholder. Completion's rating seed is **entirely server-side** in `completeCalibration` — the hook submits only `selfReportedRating` and the solved/wrong outcomes already recorded server-side via `gradeMove`.

**Steps:**
- [ ] Write `useCalibration.test.tsx` with `renderHook`/`renderWithProviders`: (a) `submitSelfReport()` calls `updateSettings` spy with `{ selfReportedRating: <slider value> }` (Partial patch — matches the corrected `updateSettings(patch)` signature), then `getPuzzles` spy. (b) `onUserMove` with an illegal move (mock chess position) → returns `false`, **no** `gradeMove` call. (c) legal move → `gradeMove` spy called with `lineUci:[uci]`, `hintsUsed:0`; on `{status:'solved'}` the VM advances; after the 4th solved, `state==='completing'` then `'done'`. (d) `'continue'` response → controller auto-applies `expectedReplyUci` and stays on same puzzle index. (e) `finish()` calls `completeCalibration` spy with `{ selfReportedRating }` then re-invokes `getProfile`.
- [ ] Run → expect FAIL.
- [ ] Implement. Hold a `Chess` instance in a ref; validate with `chess.js` before calling `gradeMove` (chess.js is the sole client legality authority, §5.0.2). Never compute correctness locally (DEC-D). On `'continue'`, apply `expectedReplyUci` to the board and await the next user move. On terminal solved/wrong, advance via `advanceAfterGrade`; when `index===totalPuzzles`, transition `state` to `'completing'`, call `completeCalibration`, then `'done'`.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): server-authoritative calibration controller (gradeMove + completeCalibration)`.

---

### Task 7 — Onboarding step components

**Files:**
- create `apps/web/src/features/onboarding/components/SelfReportStep.tsx`
- create `apps/web/src/features/onboarding/components/CalibrationDrillStep.tsx`
- create `apps/web/src/features/onboarding/components/OnboardingDoneStep.tsx`
- test `apps/web/src/features/onboarding/__tests__/SelfReportStep.test.tsx`

**Interfaces:**
- **Consumes:** WS05 `Slider`, `Button`, `Nova`/`CoachBubble`, `ProgressRing`, `ChessBoardView`, `StarBurst`; `OnboardingVM`, `CalibrationController` (Task 5/6); `PuzzleServeDTO`.
- **Produces:**
```ts
export function SelfReportStep(props: { value: number; onChange(n:number):void; onContinue():void; onSkip():void }): JSX.Element;
export function CalibrationDrillStep(props: { vm: OnboardingVM; puzzle?: PuzzleServeDTO; position: string; onUserMove: CalibrationController['onUserMove'] }): JSX.Element;
export function OnboardingDoneStep(props: { onEnter():void }): JSX.Element;
```

**Steps:**
- [ ] Write `SelfReportStep.test.tsx`: slider rendered as a "power meter" with min 400 / max 2400; moving it calls `onChange`; "Continue" calls `onContinue`; "Skip — I'm not sure" calls `onSkip`. Nova `mood="point"` present with the §5.10.2 copy.
- [ ] Run → expect FAIL.
- [ ] Implement per PRD §5.10.2 wireframe: `SelfReportStep` = Nova point + `CoachBubble` "Let's measure your power level, cadet." + power-meter `Slider` + Continue/Skip. `CalibrationDrillStep` = `ChessBoardView interactionMode="drill"` oriented to `puzzle.sideToMove`, with `ProgressRing`/dots showing `vm.progressDots`, wiring `onPieceDrop`→`onUserMove`. `OnboardingDoneStep` = Nova `cheer` + "Rank assigned!" + `StarBurst` + Enter button.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): onboarding self-report, calibration-drill, done steps`.

---

### Task 8 — OnboardingScreen (container + completion routing)

**Files:**
- create `apps/web/src/features/onboarding/OnboardingScreen.tsx`
- create `apps/web/src/features/onboarding/index.ts`
- test `apps/web/src/features/onboarding/__tests__/OnboardingScreen.test.tsx`

**Interfaces:**
- **Consumes:** `useCalibration` (Task 6), `useNavigate` (react-router-dom), `useQueryClient` (to invalidate `['profile', uid]` on finish so the WS06 `requireAuthLoader` calibration gate re-resolves), WS05 `Skeleton`/`EmptyState`/`ErrorState` + `errorCopy`, `analytics.logEvent`. Per PRD §5.10.2 + the REM coverage fix: completion sets `calibration.completedAt` **server-side via `completeCalibration`**; the screen invalidates `['profile']` and navigates to `/` (the loader then permits `/`).
- **Produces:** `export default function OnboardingScreen(): JSX.Element` + barrel. Consumed by WS05 router at `/onboarding` (lazy default import).

**Steps:**
- [ ] Write `OnboardingScreen.test.tsx` with `renderWithProviders` at `route:'/onboarding'`: (a) renders `SelfReportStep` first. (b) submitting self-report → `updateSettings` called with the `{selfReportedRating}` patch, then `CalibrationDrillStep` shown. (c) simulate solving all calibration puzzles (mock `gradeMove → {status:'solved'}`; mock `completeCalibration → { calibration:{ completedAt:1, selfReportedRating:1200, puzzleRatingEstimate:1180 }, rating:{…} }`; mock `getProfile` to return `calibration.completedAt` set after finish) → `OnboardingDoneStep` shown; clicking Enter calls `navigate('/')` and `queryClient.invalidateQueries({ queryKey:['profile'] })` (assert via spies), and `completeCalibration` was called. (d) `getPuzzles` error → `ErrorState` (with `errorCopy`) + retry.
- [ ] Run → expect FAIL.
- [ ] Implement the step orchestration from `useCalibration().vm.step`; on `'done'` Enter → invalidate `['profile']` + navigate `/`. Emit `analytics.logEvent('onboarding_completed', {...})` on finish (REM-E3, §14.5). Export default + barrel.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): OnboardingScreen container with server-seeded calibration + routing`.

---

### Task 9 — Profile view-model (`toProfileVM`)

**Files:**
- create `apps/web/src/features/profile/viewmodels.ts`
- test `apps/web/src/features/profile/__tests__/profile.vm.test.ts`

**Interfaces:**
- **Consumes:** `PlayerProfile`, `Concept`, `ConceptStrength` from `@chessiant/shared`. The tiny `unclassified`-exclusion rule is kept self-contained here (small, deterministic — avoids cross-feature import coupling). Pure, no React.
- **Produces:**
```ts
export interface HeatmapCell { conceptId: string; name: string; category: Concept['category']; weaknessScore: number | null; sampleCount: number; hasData: boolean; }
export interface RatingPoint { at: number; estimatedRating: number; accuracyPct: number | null; }
export interface ProfileVM {
  rank: number;
  rankBadge: { estimatedRating: number | null; ratingConfidence: number; provisional: boolean };
  ratingHistory: RatingPoint[];          // from profile.ratingHistory (optional read field); [] if absent
  heatmap: HeatmapCell[];                // ALL active concepts; cells with no data → hasData:false; EXCLUDES 'unclassified' (DEC-G)
  badges: { id: string; earnedAt: number }[];
  streak: { current: number; longest: number; activeDays: string[] };
  isSparse: boolean;                     // gamesAnalyzed===0 && drillsCompleted===0
}
export function toProfileVM(profile: PlayerProfile, concepts: Concept[]): ProfileVM;
```
- Heatmap cells read the canonical `ConceptStrength` shape (`weaknessScore`, `sampleCount`, `lastObservedAt`, `sources`) — never a non-existent `updatedAt`. A concept absent from `conceptStrengths` → `hasData:false`, `weaknessScore:null`.

**Steps:**
- [ ] Write `profile.vm.test.ts`: (a) heatmap lists one cell per **active** concept; the `unclassified` (`active:false`) concept is excluded; a concept absent from `conceptStrengths` → `hasData:false`, `weaknessScore:null`; a present concept carries its `weaknessScore` and `sampleCount` from the canonical `ConceptStrength`. (b) `provisional` toggles at `ratingConfidence<0.4`. (c) `isSparse` true for a fresh profile. (d) `ratingHistory` falls back to `[]` when the read field is absent; `streak` falls back to `{current:0,longest:0,activeDays:[]}`; `badges` to `[]`.
- [ ] Run → expect FAIL.
- [ ] Implement per PRD §5.10.11: heatmap from `conceptStrengths` joined to active concepts (exclude `unclassified`, DEC-G); rank badge from `RatingState`/`estimatedRating`/`ratingConfidence` (DEC-J); rating history/badges/streak via optional read fields (`profile.ratingHistory ?? []`, etc. — flagged to WS01/backend per the "add to shared" note).
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): profile view-model with strength heatmap + rating history`.

---

### Task 10 — Profile presentational sub-components

**Files:**
- create `apps/web/src/features/profile/components/StrengthHeatmap.tsx`
- create `apps/web/src/features/profile/components/RatingHistoryChart.tsx`
- create `apps/web/src/features/profile/components/BadgeGrid.tsx`
- create `apps/web/src/features/profile/components/StreakCalendar.tsx`
- test `apps/web/src/features/profile/__tests__/StrengthHeatmap.test.tsx`
- test `apps/web/src/features/profile/__tests__/RatingHistoryChart.test.tsx`

**Interfaces:**
- **Consumes:** `ProfileVM` parts (Task 9); WS05 `Card`, `ConceptChip`, `Badge`, `Avatar`/`Nova`, `Tooltip`. `RatingHistoryChart` is an **inline SVG** (no external chart library — none is in the stack pins). Cells use icon+label, not color alone (§5.4.7).
- **Produces:**
```ts
export function StrengthHeatmap(props: { cells: HeatmapCell[]; onDrill(conceptId:string):void }): JSX.Element;
export function RatingHistoryChart(props: { points: RatingPoint[] }): JSX.Element;   // empty → "no data yet" placeholder
export function BadgeGrid(props: { badges: ProfileVM['badges'] }): JSX.Element;
export function StreakCalendar(props: { streak: ProfileVM['streak'] }): JSX.Element;
```

**Steps:**
- [ ] Write `StrengthHeatmap.test.tsx`: cells with data show the weakness intensity (a `data-weakness` attribute or width) + concept name; a weak cell (`weaknessScore>=0.5`) clicking it calls `onDrill(conceptId)` (→ `/drill/:id` per §5.10.11). `hasData:false` cells render "no data yet" and are not clickable.
- [ ] Write `RatingHistoryChart.test.tsx`: with 3 points renders an `<svg>` with a `<polyline>`/`<path>` whose point count matches; with `[]` renders the placeholder text and no polyline.
- [ ] Run both → expect FAIL.
- [ ] Implement per PRD §5.10.11 wireframe (Rank + (rating ± band) + provisional; rating-history line; strength heatmap; badges; streak calendar). SVG chart maps points to a viewBox (rating is already numeric — no mate-encoding handling needed here). Cells use icon+label.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): profile heatmap, rating chart, badge grid, streak calendar`.

---

### Task 11 — ProfileScreen (container, all states)

**Files:**
- create `apps/web/src/features/profile/ProfileScreen.tsx`
- create `apps/web/src/features/profile/index.ts`
- test `apps/web/src/features/profile/__tests__/ProfileScreen.test.tsx`

**Interfaces:**
- **Consumes:** `useApi()` (`getProfile`, `getConcepts`), `useQuery` (`['profile',uid]`, `['concepts']`), `toProfileVM` (Task 9), Task 10 components, `RankBadge` (gamify), `useNavigate` (`/drill/:id`), WS05 `Skeleton`/`EmptyState`/`ErrorState` + `errorCopy`, `analytics.logEvent`.
- **Produces:** `export default function ProfileScreen(): JSX.Element` + barrel. Consumed by WS05 router at `/profile` (lazy default import).

**Steps:**
- [ ] Write `ProfileScreen.test.tsx`: (a) loading → skeletons. (b) ready (profile with weaknesses + concepts) → `RankBadge`, heatmap cells, chart render; clicking a weak heatmap cell navigates to `/drill/forks`. (c) sparse (fresh profile) → "no data yet" cells + Nova `point` nudge. (d) error → `ErrorState` (with `errorCopy`) + retry.
- [ ] Run → expect FAIL.
- [ ] Implement: compose `getProfile`+`getConcepts` → `toProfileVM` → sub-components; four states per §5.13. Emit `analytics.logEvent('profile_viewed', {...})` on first ready render (REM-E3). Export default + barrel.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): ProfileScreen container with dossier + sparse/error states`.

---

### Task 12 — Settings view-model (field descriptors + clamps mirror)

**Files:**
- create `apps/web/src/features/settings/viewmodels.ts`
- test `apps/web/src/features/settings/__tests__/settings.vm.test.ts`

**Interfaces:**
- **Consumes:** `UserSettings`, `DEFAULT_SETTINGS` from `@chessiant/shared` (DEC-P exact key set). Pure, no React.
- **Produces:** a typed, exhaustive descriptor list that drives the form and a **client-side clamp/validate mirror** of the server rules (PRD §6.7): `selfReportedRating ∈ [400,2800] ∪ {null}`, `dailyReviewGoal ∈ [0,100]`, enum membership for `preferredColor` (`white|black|random`) and `coachTone` (`concise|encouraging|technical`). The server remains authoritative; this is for instant UI feedback only. Per REM-G1 the `locale` descriptor is marked `disabled: true` ("coming soon") — no working language picker in MVP.
```ts
export type SettingsFieldKind = 'toggle' | 'slider' | 'enum' | 'boardTheme' | 'pieceSet' | 'localeDisabled';
export interface SettingsFieldDescriptor { key: keyof UserSettings; label: string; kind: SettingsFieldKind; min?: number; max?: number; options?: string[]; disabled?: boolean; viaCallable: boolean; } // viaCallable=true for personalizeLearning/selfReportedRating/dailyReviewGoal (§6.7)
export const SETTINGS_FIELDS: SettingsFieldDescriptor[];   // exactly the 14 DEC-P keys, no more/fewer
export function clampSettings(patch: Partial<UserSettings>): Partial<UserSettings>;  // applies §6.7 clamps/enum guards
export function mergeSettings(current: UserSettings, patch: Partial<UserSettings>): UserSettings;  // full merged DEC-P object
```

**Steps:**
- [ ] Write `settings.vm.test.ts`: `SETTINGS_FIELDS` length is exactly 14 and the set of `key`s equals the DEC-P key set (assert against `Object.keys(DEFAULT_SETTINGS)` so it fails if a key is added/removed). The `locale` descriptor has `disabled:true` and `kind:'localeDisabled'` (REM-G1). `clampSettings({ selfReportedRating: 5000 }).selfReportedRating===2800`; `{ selfReportedRating: 100 }→400`; `{ selfReportedRating: null }→null`; `{ dailyReviewGoal: 999 }→100`; `{ preferredColor: 'green' as any }` → omitted/rejected. `mergeSettings(DEFAULT_SETTINGS, { coachTone:'technical' })` returns a full object with all 14 keys and `coachTone:'technical'`. `personalizeLearning`/`selfReportedRating`/`dailyReviewGoal` descriptors have `viaCallable:true`; cosmetic ones `false` (§6.7).
- [ ] Run → expect FAIL.
- [ ] Implement per PRD §5.10.12 + §6.7. Enumerate exactly the 14 keys (DEC-P), seeded from `DEFAULT_SETTINGS`. `clampSettings` mirrors §6.7 server clamps. `mergeSettings` always returns a full `UserSettings`.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): settings field descriptors + client clamp/merge mirror (DEC-P)`.

---

### Task 13 — Settings form hook (`useSettingsForm`, optimistic + debounced)

**Files:**
- create `apps/web/src/features/settings/useSettingsForm.ts`
- test `apps/web/src/features/settings/__tests__/useSettingsForm.test.tsx`

**Interfaces:**
- **Consumes:** `useApi()` (`updateSettings`), `useQueryClient` (optimistic patch of the `['profile', uid]` settings slice with rollback on error, per PRD §5.13), `useMutation`, `mergeSettings`/`clampSettings` (Task 12), WS05 `useToast`. Per PRD §5.10.12: local change optimistically patches the cache and **debounces** an `updateSettings` mutation; on error, rollback + `Toast danger`; on success a subtle "Saved ✦" toast. This is the **only** optimistic write in the app (DEC-P). The mutation sends a **`Partial<UserSettings>` patch** to `updateSettings` (the corrected signature `updateSettings(patch)` wraps it as `{ settings: patch }` on the wire).
- **Produces:**
```ts
export interface SettingsForm {
  settings: UserSettings;
  set<K extends keyof UserSettings>(key: K, value: UserSettings[K]): void;  // optimistic + debounced persist
  saveState: 'idle'|'saving'|'saved'|'error';
}
export function useSettingsForm(initial: UserSettings): SettingsForm;
```

**Steps:**
- [ ] Write `useSettingsForm.test.tsx` (use `vi.useFakeTimers()` for debounce): (a) `set('coachTone','technical')` immediately reflects in `settings.coachTone` (optimistic) and, after the debounce window, calls `updateSettings` spy **once** with a `Partial` patch containing `{ coachTone:'technical' }`. (b) batching two quick `set` calls → a single `updateSettings` call with both changed keys in the patch. (c) `updateSettings` rejects → `saveState==='error'`, settings rolled back to the prior value, danger toast pushed (assert `useToast` spy). (d) `set('selfReportedRating', 9000)` → persisted patch value clamped to 2800 (via `clampSettings`).
- [ ] Run → expect FAIL.
- [ ] Implement. Maintain local optimistic state; `set` applies `clampSettings` then schedules a debounced `updateSettings(<accumulated clamped patch>)`; on settle update `['profile']` cache / rollback. Surface toasts. Emit `analytics.logEvent('settings_changed', { keys })` on successful save (REM-E3).
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): optimistic debounced settings form hook with rollback`.

---

### Task 14 — Settings presentational components (rows, theme picker, danger zone, licenses)

**Files:**
- create `apps/web/src/features/settings/components/SettingsToggleRow.tsx`
- create `apps/web/src/features/settings/components/BoardThemePicker.tsx`
- create `apps/web/src/features/settings/components/DangerZone.tsx`
- create `apps/web/src/features/settings/components/LicensesAbout.tsx`
- test `apps/web/src/features/settings/__tests__/DangerZone.test.tsx`
- test `apps/web/src/features/settings/__tests__/LicensesAbout.test.tsx`

**Interfaces:**
- **Consumes:** WS05 `Toggle`/`Switch`, `Slider`, `Pill`, `Button` (incl. `variant="danger"`), `Modal`/`ConfirmDialog`, `Nova`, `ChessBoardView` (for live preview); `SettingsFieldDescriptor` (Task 12); `signOut` from `@/features/auth` (WS06); `useApi().deleteAccount`.
- **Produces:**
```ts
export function SettingsToggleRow(props: { label: string; checked: boolean; disabled?: boolean; onChange(v:boolean):void }): JSX.Element;
export function BoardThemePicker(props: { boardTheme: string; pieceSet: string; onBoardTheme(v:string):void; onPieceSet(v:string):void }): JSX.Element;  // live ChessBoardView preview
export function DangerZone(props: { onSignOut():void; onDeleteConfirmed():Promise<void> }): JSX.Element;  // delete behind a typed-confirm ConfirmDialog
export function LicensesAbout(props: {}): JSX.Element;  // GPL-3.0 notice + link to stockfish.js source (REM-G4)
```

**Steps:**
- [ ] Write `DangerZone.test.tsx`: "Sign out" button calls `onSignOut`. "Delete account" opens a `ConfirmDialog` with Nova `oops` copy ("This wipes your whole galaxy — sure, cadet?"); the confirm action is disabled until the user types the confirmation phrase `DELETE`; on confirm it calls `onDeleteConfirmed`. (Per §6.8 the literal guard is `confirm:"DELETE"`, surfaced as the typed confirmation phrase — and `ApiClient.deleteAccount({ confirm: 'DELETE' })` carries it on the wire.)
- [ ] Write `LicensesAbout.test.tsx`: renders the third-party notices section; asserts the stockfish.js entry shows the GPL-3.0 text/notice **and** an anchor whose `href` points to the exact upstream stockfish.js source/commit (satisfying the GPL conveyed-binary source-availability obligation, REM-G4); asserts the react-chessboard (MIT) and chess.js (BSD-2) notices are listed.
- [ ] Run both → expect FAIL.
- [ ] Implement per PRD §5.10.12 + §6.8 + REM-G4: `SettingsToggleRow` = label + WS05 `Toggle` (honors `disabled` for the locale "coming soon" row); `BoardThemePicker` = board-theme dropdown + piece-set radios with a live `ChessBoardView interactionMode="view"` preview (Cosmic vs Classic); `DangerZone` = sign-out + delete-account behind a focus-trapped `ConfirmDialog` requiring the typed `DELETE` phrase; `LicensesAbout` = a static notices panel with the GPL-3.0 stockfish.js notice + source link and the MIT/BSD-2 entries.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): settings rows, board-theme preview, danger zone, licenses/about`.

---

### Task 15 — SettingsScreen (container) + barrel

**Files:**
- create `apps/web/src/features/settings/SettingsScreen.tsx`
- create `apps/web/src/features/settings/index.ts`
- test `apps/web/src/features/settings/__tests__/SettingsScreen.test.tsx`

**Interfaces:**
- **Consumes:** `useApi()` (`getProfile`, `deleteAccount`), `useQuery` (`['profile',uid]` → `profile`-adjacent `settings` slice; settings are read from the profile read or a dedicated settings field exposed by `getProfile`), `useSettingsForm` (Task 13), `SETTINGS_FIELDS` (Task 12), Task 14 components, `signOut` from `@/features/auth` (WS06), `useNavigate` (`/login` after sign-out / delete), WS05 `Skeleton`/`ErrorState` + `errorCopy`, `analytics.logEvent`. Per PRD §5.10.12: sign-out → Firebase `signOut` (WS06) → `/login`; delete → `ApiClient.deleteAccount({ confirm:'DELETE' })` → `signOut` → `/login`. The Licenses/About panel is reachable from this screen (in-page section or a `/settings/licenses` sub-route rendered by this screen's component — WS13 renders it; routing remains WS05's).
- **Produces:** `export default function SettingsScreen(): JSX.Element` + barrel. Consumed by WS05 router at `/settings` (lazy default import).

> **MVP note (PRD §2.6 boundary 3):** settings editing UI is Phase 2 (US-AUTH-4) and delete/export is Phase 3 (US-AUTH-5). This plan **builds the full SettingsScreen** because the page is in WS13's scope and the contracts (`profileUpdateSettings`, `profileDeleteAccount`, DEC-P) are fully specified; it is shipped behind the same nav but its Phase-2/3 stories are validated by these unit tests, not the MVP e2e happy-path. The MVP-critical path through WS13 is Dashboard + Onboarding.

**Steps:**
- [ ] Write `SettingsScreen.test.tsx`: (a) loading → skeleton. (b) ready → renders a control row for **each** of the 14 DEC-P fields (assert by `SETTINGS_FIELDS.length` rows present), with the `locale` row disabled (REM-G1); toggling "Sound" calls the form's `set('soundEnabled', false)` and (after debounce) `updateSettings` with the `{ soundEnabled:false }` patch. (c) "Sign out" → `signOut` spy called, then `navigate('/login')`. (d) delete flow → typed `DELETE` → `deleteAccount` spy called with `{ confirm:'DELETE' }` → `signOut` → `navigate('/login')`. (e) save error → danger toast (covered by Task 13; here assert the toast surface renders). (f) the Licenses/About section renders and shows the stockfish.js source link.
- [ ] Run → expect FAIL.
- [ ] Implement. Read settings from `['profile']`, drive `useSettingsForm`, render rows from `SETTINGS_FIELDS` (cosmetic vs `viaCallable` both flow through `updateSettings(patch)` per the corrected signature), wire `DangerZone` + `LicensesAbout`. Emit `analytics.logEvent('account_deleted', {...})` on successful delete enqueue (REM-E3). Export default + barrel.
- [ ] Run → expect PASS.
- [ ] Commit: `feat(ws13): SettingsScreen container (full DEC-P editor + sign-out + delete + licenses)`.

---

### Task 16 — Cross-screen integration & a11y sweep

**Files:**
- test `apps/web/src/features/home/__tests__/DashboardScreen.test.tsx` (extend)
- test `apps/web/src/features/settings/__tests__/SettingsScreen.test.tsx` (extend)
- test `apps/web/src/features/profile/__tests__/ProfileScreen.test.tsx` (extend)
- (no new source files — verification + small fixes within owned dirs only)

**Interfaces:**
- **Consumes:** all prior tasks. No new produced symbols.

**Steps:**
- [ ] Add a11y assertions per PRD §5.4.7: every interactive control has an accessible name (`getByRole('button', { name })` / `role="switch"` toggles); the delete `ConfirmDialog` is `aria-modal` and focus-trapped; result/status indicators use icon+label (queryable text), never color alone. Add reduced-motion smoke: render with `MotionConfig reducedMotion="always"` context (from WS05) and assert celebratory `StarBurst` does not throw / renders static.
- [ ] Add a navigation contract test: from Dashboard, the nav-relevant CTAs route to `/play`, `/learn`, `/learn/:id`, `/drill/:id`, `/analysis/:gameId` exactly (route-spy assertions). From Profile, a weak cell routes to `/drill/:id`.
- [ ] Add an ErrorCode-conformance assertion: build an `ApiError` for `RESOURCE_EXHAUSTED` and assert the screen surfaces `errorCopy('RESOURCE_EXHAUSTED')` (proving WS13 uses the canonical §7.2 enum with no `RATE_LIMITED`).
- [ ] Run `pnpm --filter web test features/home features/onboarding features/profile features/settings` → expect PASS for the full WS13 suite.
- [ ] Run `pnpm --filter web typecheck && pnpm --filter web lint` → expect clean (fix any issues **only within owned dirs**).
- [ ] Commit: `test(ws13): cross-screen navigation + a11y/reduced-motion + ErrorCode sweep`.

---

## Integration seams to confirm at Wave-3 merge (flagged, not edited here)

1. **Barrel/lazy export names + style** (`DashboardScreen`/`OnboardingScreen`/`ProfileScreen`/`SettingsScreen`) must match WS05's `src/app/router.tsx` lazy imports (PRD §5.2). All WS13 screens are **default exports** so `React.lazy(() => import(...))` resolves directly. If WS05's router references differ, WS05 edits the router — not WS13.
2. **`ApiClientProvider` / `useApi()`** location (`@/api`) and signature owned by WS05; the hook is named **`useApi`** (not `useApiClient`). WS13 consumes it. Confirm it exists before Task 1.
3. **`PlayerProfile` gamification read fields** (`stardust`, `rank`, `streak`, `badges`, `ratingHistory`) — MUST be added to `@chessiant/shared` by WS01 **and produced by a backend plan (WS08 profile transaction or WS10)**; the stress test flagged that as written they are read but never written. Until then WS13 reads them via optional accessors and tests cover the `undefined` fallback.
4. **`ApiClient.getRecentGames(limit)`** — the owner-scoped recent-battles read must exist on WS05's `ApiClient` (added per the stress fix). WS13 codes to it; confirm the method + return type (`Promise<Game[]>` with `Game.gameId`) at integration.
5. **`ApiClient.completeCalibration` / `learningCompleteCalibration`** — the calibration-completion callable (WS10) that actually writes `PlayerProfile.calibration.completedAt` + the seed `rating` (REM coverage fix). Confirm the request `{ selfReportedRating }` / response `{ calibration, rating }` shapes with WS10/WS01 before Task 6.
6. **Calibration `conceptId`** for `getPuzzles`/`gradeMove` in onboarding — confirm the canonical calibration probe id with WS10/WS07 (`'fundamentals'` placeholder used until then).
7. **`updateSettings(patch)` / `deleteAccount({confirm:'DELETE'})`** signatures — must match WS05's `ApiClient` and WS01's `ProfileUpdateSettingsRequest` (`{ settings: Partial<UserSettings> }`) / `ProfileDeleteAccountRequest` (`{ confirm: 'DELETE' }`). WS13 codes to the corrected signatures; the previous full-object / no-arg forms were the source of a four-way mismatch and are fixed here.
8. **`villainForElo` + `Villain`** imported from **`@chessiant/shared`** (REM coverage fix) — confirm WS01 hosts the roster (not WS05's local `lib/villains`).
9. **Canonical `ConceptStrength`, `ErrorCode` (§7.2, no `RATE_LIMITED`), `LessonLevel`/`ScaffoldLevel`, `ConceptCard`, `SessionItem.puzzle`** — all imported verbatim from `@chessiant/shared`; WS13 redefines none. Confirm WS01 ships them before Task 1.
10. **`signOut` / `signInWithGoogle`** imported from `@/features/auth` (WS06). `LoginScreen` and `requireAuthLoader` are WS06; WS13 only relies on the calibration redirect behavior they implement.
11. **`errorCopy(code)` map + `ErrorState`/`EmptyState`/`Skeleton`** and the `analytics.logEvent` util (REM-E3) are WS05-owned at `@/api` / `@/lib/analytics`; WS13 consumes them and emits the named §14.5 events (`dashboard_viewed`, `onboarding_completed`, `profile_viewed`, `settings_changed`, `account_deleted`).
12. **`@chessiant/testkit` fixtures** (profile/concept builders, `SEED_CONCEPTS`, MSW handlers) are WS01-owned (REM-B2); WS13's `home/test-utils/**` only wraps them and adds render glue — confirm the testkit export surface before Task 1.
