# WS05 — Frontend Design System & App Shell Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 Foundation & Shared Contracts (provides **`@chessiant/shared`** — published name, at `packages/shared`, REM-B1: canonical types in `types.ts`, DTOs in `dto.ts` incl. the cross-boundary `CurriculumItem`/`CurriculumNode`/`WeaknessReportRow`/`DrillSessionVM`/`SessionItem`/`PuzzleServeDTO` and all `*Request`/`*Response` envelopes, the §7.2 `ErrorEnvelope`/`ErrorCode`, the `LessonLevel = 'beginner'|'intermediate'|'advanced'` string union and the distinct numeric `ScaffoldLevel = 0|1|2|3`, `MoveProvider`/`LLMProvider` interfaces in `contracts.ts`, `villainForElo`/`Villain` roster, seed `Concept[]` (`SEED_CONCEPTS`) in `concepts.ts`, design tokens in `theme.ts`, Firestore path helpers in `paths.ts`, `DEFAULT_SETTINGS`/`EMPTY_PLAYER_PROFILE` (REM-B3), and `index.ts` re-exports) **and `@chessiant/testkit`** (REM-B2: the single home for shared test infrastructure — the MSW server + handlers factory typed against `@chessiant/shared` DTOs, the in-memory fake `ApiClient`, the canonical fixtures `fixtureProfile`/`fixtureConcepts`/`fixturePuzzles`/`fixtureSessionItems`, the committed tiny puzzle fixture, and `FakeMoveProvider` re-exported from `@chessiant/engine`) **and `@chessiant/engine`** (REM-D2: the browser entry — default import — exposing the client `MoveProvider` facade with the chess-api.com adapter, the single-threaded stockfish.js WASM Web-Worker adapter, client failover, and deterministic blunder injection; WS05 consumes this, it does NOT re-implement the engine). Nothing in this plan runs until `pnpm -r typecheck` passes on the workspace and `@chessiant/shared`, `@chessiant/testkit`, `@chessiant/engine` resolve.

**Goal:** Build the `apps/web` foundation — Vite/Tailwind v4 build, the cosmic-cartoon design-system component library, the app shell (routing, providers, layout, auth-aware guards), the typed `ApiClient` (1:1 with §7 via DEC-Q, reconciled to the exact `@chessiant/shared` DTO shapes), the Zustand UI store, the client `MoveProvider` integration (consuming `@chessiant/engine`'s browser entry — chess-api.com + Stockfish WASM + blunder injection), the Firebase client module (init, App Check, sign-in surface, callable/SSE transport, analytics util), board/gamify/character components, and view-model mappers — so Wave-3 page plans (WS11/WS12/WS13) and Wave-2 auth/profile (WS06) can build pages against a stable surface.

**Architecture:** A React 18 + Vite 5 SPA. **Two state owners, strict boundary** (§5.0/§5.3): TanStack Query v5 owns ALL server state; Zustand v4 owns ephemeral UI/board state. `react-router-dom` v6 data router with `RootLayout` (cosmic shell) and an `AuthedLayout` guard loader. All server access goes through the typed `ApiClient` mapping 1:1 to §7 callables/SSE by canonical DEC-Q names, with the ApiClient owning any wire→view-model adaptation (envelope unwrap, `CurriculumNode[]`→`CurriculumItem[]`); the ONLY client Firestore write is `UPDATE users/{uid}.settings`. The Play move loop is client-direct via `@chessiant/engine`'s browser `MoveProvider` (chess-api.com default, Stockfish WASM fallback, deterministic client-side blunder injection — all owned by WS04, consumed here). Every component is presentational (no data fetching); screens (built in WS11/12/13) compose them with Query hooks.

**Internal phasing (REM-F4 — splittable across two agents):** This plan is one plan but is internally phased and explicitly splittable along the hand-off interface marked below:
- **Phase 5a — App scaffold, transport & shell:** Tasks 1–13 + 20–23 (build/Tailwind config, tokens, shared-type re-exports, Zustand store, Firebase client + App Check + analytics, QueryClient, ApiClient interface+impl+testkit seam+hooks, view-models, fenUtils, villains binding, engine integration, shell chrome, auth guard, router, providers/bootstrap). Depends only on `@chessiant/shared` + `@chessiant/testkit` + `@chessiant/engine`.
- **Phase 5b — `src/ui` component library:** Tasks 14–19 (primitives, overlays, display, characters, board family, gamify family). Depends only on Phase-5a's tokens (Task 2), motion variants (Task 14), `fenUtils` (Task 11), `villains` (Task 12), and shared view-model types (Task 3). Phase 5b can parallelize with the back half of 5a once Tasks 1–3, 11, 12 are green.

The hand-off interface between the phases is the `@/ui` barrel (`src/ui/index.ts`, finalized in Task 23) plus the view-model types in `@/app/types/shared` (Task 3) and `fenUtils`/`villains` (Tasks 11/12); both phases share the design tokens from Task 2. Each task is independently committable.

**Tech Stack:** TypeScript 5 (strict, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`); React 18; Vite 5 (`@vitejs/plugin-react-swc`); Tailwind CSS v4 (`@theme`); TanStack Query v5; Zustand v4; `motion` (Framer Motion); `react-chessboard` v5 (MIT); `chess.js` v1 (BSD-2); `firebase` v10 modular SDK (incl. `firebase/app-check`); `react-router-dom` v6; `lucide-react`; `@fontsource/baloo-2` + `@fontsource/nunito` + `@fontsource/jetbrains-mono`; `react-markdown` + `remark-gfm`; `canvas-confetti`; `zod`; `@chessiant/engine` (browser entry — provides the stockfish.js single-threaded WASM adapter + chess-api adapter + failover + blunder injection, REM-D2); Vitest + Testing Library + jsdom (units); `@chessiant/testkit` MSW handlers + fakes + fixtures (REM-B2) for mocked transport in tests. **No COOP/COEP** (single-threaded WASM, REM-G2); **no i18n machinery** (English-only MVP, REM-G1).

## Global Constraints

- **Stack pins (verbatim from CONTRACTS.md):** Node 20; pnpm; TypeScript 5 strict; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (`motion`); react-chessboard v5 (MIT); chess.js v1 (BSD-2); Vitest + Testing Library; Firebase web SDK v10. License watch: AVOID `chessground` (GPL); `react-chessboard` is MIT. The stockfish.js GPL-3.0 build is consumed via `@chessiant/engine` (WS04 ships its GPL-3.0 NOTICE, REM-G4); WS05 surfaces it through the WS13 Settings "Licenses/About" screen seam — WS05 itself does not vendor stockfish.
- **Ownership row (verbatim from CONTRACTS.md, reconciled to REMEDIATIONS):** WS05 owns `apps/web/**` base: Vite/Tailwind config, `src/ui/**` (component library + `src/ui/index.ts` barrel, REM-G5), `src/app/**` (shell, routing, providers, layout, lib, viewmodels, types, styles), `src/api/**` (ApiClient + `firebaseClient.ts` + analytics + hooks + provider), `src/state/**`, `src/assets/**` (Nova + villain placeholder SVGs + `assets/characters/manifest.ts`, REM-G3), fonts. **An agent NEVER edits files outside this row.** Needed shared types/contracts are ADDED to `@chessiant/shared` (single owner = WS01, REM-B1) — coordinate, never edit shared here; shared test infra/fakes/fixtures/MSW are ADDED to `@chessiant/testkit` (single owner = WS01, REM-B2) — never invent local fakes. This plan does NOT create `apps/web/src/features/**` (owned by WS06/WS11/WS12/WS13) and does NOT edit `firestore.rules`, `functions/**`, `packages/**`, **or `firebase.json` hosting headers/CSP (owned by WS14, REM-G2)**.
- **Engine ownership (REM-D2):** the chess-api.com adapter, the single-threaded stockfish.js WASM Web-Worker adapter, the client failover facade, and the deterministic blunder injection ALL live in `@chessiant/engine` (WS04) and are consumed via its **browser default entry**. WS05 does NOT re-implement them; WS05 owns only the thin store-wiring/provider seam and the view-layer integration. The `FakeMoveProvider` (also WS04, re-exported via `@chessiant/testkit`, REM-B2) is the test double — WS05 never writes its own engine fake.
- **`@chessiant/shared` is the single type home (REM-B1):** app code imports canonical entities ONLY as `import { X } from '@chessiant/shared'`. `apps/web/src/app/types/shared.ts` is a pure `export * from '@chessiant/shared'`-style re-export plus the **client-only presentation** view-model types (`PlayControllerState`, `MoveListItemVM`, `DrillSessionVM`, `Square`, `PieceCode`, `NovaMood`); it NEVER re-declares a canonical entity. Wire DTOs that cross a Function boundary — `CurriculumItem`, `CurriculumNode`, `WeaknessReportRow`, `SessionItem`, the `learningGradeMove` result, every `*Request`/`*Response` — live in `@chessiant/shared` and are re-exported, never redefined here (REM-C9). If a needed symbol is missing from shared, STOP and request it in WS01.
- **Folder-name reconciliation:** The §5 PRD prose uses `src/lib/`, `src/store/`, `src/components/ui/`, `src/screens/`, `src/api/`, `src/viewmodels/`, `src/types/`, `src/styles/`. CONTRACTS pins WS05's owned subtrees as `src/ui/**`, `src/app/**`, `src/api/**`, `src/state/**`, `src/assets/**`. **CONTRACTS wins.** Map: design-system + characters + board + gamify components → `src/ui/**` (with the `src/ui/index.ts` barrel + `src/ui/board/index.ts`, `src/ui/characters/index.ts`, `src/ui/gamify/index.ts` sub-barrels; page plans import via `@/ui`, REM-G5); shell/routing/providers/layout + lib (queryClient, fenUtils, villains binding, errorCopy, motionVariants) + viewmodels + styles + shared-type re-exports → `src/app/**`; TanStack Query hooks + `ApiClient` + `firebaseClient.ts` + `analytics.ts` + `ApiClientProvider` → `src/api/**`; Zustand store → `src/state/**`; placeholder art/fonts/manifest → `src/assets/**`. Every path below stays inside these five subtrees.
- **State boundary (the single most important client rule, §5.0/§5.3):** TanStack Query owns ALL server state (`PlayerProfile`, `Game`, `GameAnalysis`, `Concept[]`, `ConceptCard[]`, `Lesson`, `PuzzleServeDTO[]`, session, curriculum). Zustand owns ONLY ephemeral UI/board state. **Never copy server state into Zustand.** Visual prefs live in `UserSettings` (server, DEC-P), not Zustand.
- **Server-authority invariants (§5.0):** the client NEVER receives `movesUci` for a served puzzle, NEVER sends `correct`, and NEVER writes `fsrs`, `Game`, `ConceptCard`, `GameAnalysis`, `AnalysisJob`, `DrillAttempt`, `PlayerProfile`, `seenPuzzles`, or `reviewLogs`. **`contentGetPuzzles` is a pure read (REM-D1):** the client passes `excludePuzzleIds`; the server does NOT write `seenPuzzles` on serve (that write belongs to `learningStartSession`/`learningGradeMove`). The ONLY client Firestore write is `UPDATE users/{uid}.settings` validated to the exact `UserSettings` key set (DEC-P, matching `DEFAULT_SETTINGS` in `@chessiant/shared`). `chess.js` is the SOLE client-side legality authority and is NEVER the source of truth for grading/strength/analysis.
- **Canonical type pins (REM-C1..C9 — authoritative, override any drift):**
  - **`ErrorCode` = PRD §7.2 verbatim, 10 members (REM-C1):** `'UNAUTHENTICATED' | 'PERMISSION_DENIED' | 'INVALID_ARGUMENT' | 'NOT_FOUND' | 'ALREADY_EXISTS' | 'FAILED_PRECONDITION' | 'RESOURCE_EXHAUSTED' | 'DEADLINE_EXCEEDED' | 'UNAVAILABLE' | 'INTERNAL'`. There is NO `RATE_LIMITED` (the rate-limit code is `RESOURCE_EXHAUSTED`). `ErrorEnvelope = { code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string }`. WS05 imports both from `@chessiant/shared`; the client `ApiError` carries the same `code` union.
  - **`LessonLevel = 'beginner' | 'intermediate' | 'advanced'` (REM-C7):** string union (matches `Lesson.level` and the `lessons/{conceptId__level}` cache key). The numeric drill scaffold axis is the SEPARATE `ScaffoldLevel = 0 | 1 | 2 | 3` (from `@chessiant/shared`). **Never conflate them.** The ApiClient sends `level: LessonLevel` (string) to `tutorGenerateLesson`/`tutorStreamLesson`/`tutorGradeCheck`.
  - **`learningGradeMove` response (REM-C6):** `cardState?: ConceptCard` in wire/serialized form (Timestamps as ISO/`fsrsSerialized`, incl. mastery fields). One type name `ConceptCard`. **WS05 NEVER defines a bespoke `ConceptCardState` string union** — that type is deleted; use the canonical `ConceptCard` (and its `state: MasteryState` field) from `@chessiant/shared`.
  - **`tutorCoachMistake` = ONE discriminated-union contract (REM-C4):** request `{ context: 'analysis'; gameId: string; ply: number } | { context: 'drill'; conceptId: string; puzzleId: string; attemptedUci: string[]; coachTone: UserSettings['coachTone'] }`; response `{ markdown: string }`. Tier = upper for `analysis`, cheap for `drill` (server concern). The ApiClient `coachMistake(req)` takes this union and returns `{ markdown }`.
  - **SSE frames (REM-C5):** `delta { text }`, `final { lesson }` (lesson minus `referenceAnswer`), `error { ErrorEnvelope }`. The discriminator is the SSE **`event:` field** (`event: delta|final|error`), with `data:` carrying the bare JSON payload (no `type` key inside `data`). The client parser reads the `event:` line.
  - **`SessionItem` embeds the served puzzle (REM-C8):** `puzzle?: PuzzleServeDTO`; `puzzleId` remains for reference. WS12 reads `item.puzzle` directly — no second fetch.
  - **`WorkedExample.caption`** is canonical (REM-C9); no `seedCaption` on the client.
- **DEC-Q endpoint names are canonical and exact:** `getProfile→profileGet`, `persistGame→playPersistGame`, `getAnalysis→analysisGet`, `rerunAnalysis→analysisRerun`, `getLesson→tutorGenerateLesson`, `streamLesson→tutorStreamLesson`, `gradeComprehension→tutorGradeCheck`, `coachMistake→tutorCoachMistake`, `getPuzzles→contentGetPuzzles`, `gradeMove→learningGradeMove`, `startSession→learningStartSession`, `getReviewQueue→learningGetReviewQueue`, `getConceptCards→learningGetConceptCards`, `getConcepts→contentGetConcepts`, `getCurriculum→learningGetCurriculum`, `updateSettings→profileUpdateSettings`, `deleteAccount→profileDeleteAccount`. `provisionUser` = Auth onCreate trigger (NO client call). Each ApiClient method's request/response is reconciled below to the EXACT `@chessiant/shared` `*Request`/`*Response` it wraps (the ApiClient owns envelope unwrap + view-model mapping where they differ).
- **App Check (REM-E2, §13.1.5):** WS05 initializes the client App Check provider (`initializeAppCheck` with `ReCaptchaEnterpriseProvider`) in `firebaseClient.ts`, gated on `import.meta.env.VITE_RECAPTCHA_SITE_KEY` being present (absent in dev/emulator/test → skip init so the integration + e2e suites pass; WS03's wrapper defaults `appCheckEnforced:false` in dev). The site key is a public, per-env, non-secret `VITE_*` value supplied by the REM-F1 bootstrap (NOT WS05's task).
- **Analytics (REM-E3, §14.5):** WS05 ships a thin `src/api/analytics.ts` `logEvent(name, payload?)` util that calls the WS14 `opsLogEvent` callable via the ApiClient transport. WS05 emits the client-origin engine events it owns (`engine_call`, `engine_failover`, `engine_error`) at the engine-integration seam; the page plans (WS11–13) call `logEvent` at their named events. No third-party analytics in MVP.
- **i18n (REM-G1):** English-only MVP. `locale` defaults to `'en'` everywhere; no i18n framework, no language picker built. Copy is authored in English. `locale` is stored/validated only.
- **Accessibility (§5.4.7):** WCAG-AA contrast (the §5.4.1 pairs verified by a unit test); visible 2px mint focus ring + 2px offset; reduced-motion honored everywhere (`MotionConfig reducedMotion="user"`); hit targets ≥ 44×44px; color independence (icon + label, not color alone).
- **TDD & commits (CONTRACTS conventions):** each task = write failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). Frontend tests = Vitest + Testing Library (jsdom) using the `@chessiant/testkit` MSW handlers / fake `ApiClient` (REM-B2); never call live LLM/engine/chess-api in unit tests — use the testkit fakes. Branch per plan: `feat/ws05-frontend-shell`; integrate to `main` after the wave.
- **MSW is TEST-ONLY:** Wave-3 pages import the REAL WS05 `ApiClient` in app code from day one (it is real from Wave 1 — every method maps to a live callable/SSE). There is NO app-code "wiring" step in Wave 4; MSW (from `@chessiant/testkit`) only intercepts the network layer inside Vitest/RTL (and optionally Playwright). App code never imports MSW or the fake client.
- **Definition of Done (whole app, CONTRACTS):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; `pnpm --filter web build` succeeds. WS05's slice of DoD: `apps/web` typechecks, lints, all WS05 Vitest suites green, and `pnpm --filter web build` produces a bundle.

---

## File Structure

All paths are under `apps/web/` (WS05-owned). Five owned subtrees: `src/app/**`, `src/ui/**`, `src/api/**`, `src/state/**`, `src/assets/**`, plus root config files for the `web` package. (NOTE: `firebase.json` and its hosting headers/CSP are WS14-owned per REM-G2 and do NOT appear here.)

```
apps/web/
  package.json                      # web package manifest + scripts (dev/build/test/typecheck/lint)
  tsconfig.json                     # extends ../../tsconfig.base.json; vite + jsx + strict extras
  tsconfig.node.json                # for vite.config typechecking
  vite.config.ts                    # plugin-react-swc, vitest config, path alias @/ -> src
  index.html                        # SPA entry; #root mount
  vitest.setup.ts                   # @testing-library/jest-dom, @chessiant/testkit MSW lifecycle, matchMedia polyfill
  .env.example                      # VITE_FIREBASE_* + VITE_RECAPTCHA_SITE_KEY + VITE_FUNCTIONS_SSE_BASE + VITE_USE_EMULATORS (no secrets)
  src/
    main.tsx                        # mounts AppProviders > RouterProvider
    app/
      router.tsx                    # createBrowserRouter route table (§5.2)
      requireAuthLoader.ts          # auth + calibration guard loader (§5.2)
      waitForAuthInit.ts            # once-resolving onAuthStateChanged promise (§5.2)
      providers/
        AppProviders.tsx            # composes QueryClientProvider + MotionConfig + ApiClientProvider
      layout/
        RootLayout.tsx              # cosmic shell: Starfield + nav + portals + outlet (§5.10.13)
        AuthedLayout.tsx            # guarded layout (uses requireAuthLoader) (§5.2)
        Starfield.tsx               # layered radial-gradient starfield + parallax (§5.4.6)
        BottomTabNav.tsx            # mobile nav (Battle/Train/Profile/Settings) (§5.10.13/DEC-W)
        SideNav.tsx                 # desktop side-nav + Dashboard top (§5.10.13)
        RouteErrorBoundary.tsx      # Nova oops + mapped ApiError copy (§5.10.13/§5.13)
        OfflineIndicator.tsx        # navigator.onLine banner (§5.10.13)
        NotFoundScreen.tsx          # "Lost in space" 404 (§5.2) — shell-level, not a feature page
        ShellPlaceholder.tsx        # lazy-screen fallback (downstream plans replace) (Task 22)
      lib/
        queryClient.ts             # QueryClient with §5.1 defaults
        fenUtils.ts                # chess.js helpers; winPct (DEC-I); eval-bar math (§5.7/§5.8)
        villains.ts                # binds @chessiant/shared villainForElo/Villain to local portrait components (§5.4.5)
        errorCopy.ts               # ErrorCode -> user-facing copy map (§5.11.2/§5.13)
        motionVariants.ts          # useMotionVariants() reduced-motion variant sets (§5.4.6)
        engineClient.ts            # thin wrapper around @chessiant/engine browser entry: store wiring + analytics events (REM-D2/E3)
      viewmodels/
        weakness.ts                # toWeaknessRows(profile, concepts) (§5.11.3)
        curriculum.ts              # toCurriculumItems(...) + curriculumNodesToItems(...) ApiClient adapter helper (§5.11.3)
        moveList.ts                # toMoveListItems(...) (§5.11.3)
      types/
        shared.ts                  # re-exports canonical types from @chessiant/shared + client-only view-model types (§5.11.3)
      styles/
        tokens.css                 # CSS variables (§5.4.1)
        theme.css                  # Tailwind v4 @theme registration (§5.4.1)
        base.css                   # reset import + @fontsource imports + base element styles
        board.css                  # cosmic board square/overlay styles (§5.4.4)
        tokens.ts                  # TS mirror of contrast pairs + contrastRatio (Task 2)
    api/
      firebaseClient.ts            # app init, App Check, auth, firestore, sign-in surface, callable factory, authHeader (§5.1/§6.3)
      apiClient.ts                 # ApiClient impl + ApiError (§5.11.2), 1:1 DEC-Q, reconciled to shared DTOs
      apiClient.types.ts           # ApiClient interface + ApiError + LessonStreamHandlers (§5.11.2)
      analytics.ts                 # logEvent() -> opsLogEvent transport (REM-E3)
      queryKeys.ts                 # query-key factory (§5.12)
      ApiClientProvider.tsx        # context injection seam + useApi()/useApiClient() (Task 9)
      hooks/
        useProfile.ts usePersistGame.ts useAnalysis.ts useConcepts.ts
        useCurriculum.ts useConceptCards.ts useSession.ts useReviewQueue.ts
        useLesson.ts useStreamLesson.ts useGradeMove.ts usePuzzles.ts
        useSettings.ts useDeleteAccount.ts
      testing/
        withApi.tsx                # test-render helper wiring the @chessiant/testkit fake ApiClient (REM-B2)
    state/
      store.ts                     # Zustand root store (Board/Engine/DrillUi/Ui slices) (§5.3)
      slices/
        boardSlice.ts engineSlice.ts drillUiSlice.ts uiSlice.ts
      types.ts                     # Toast, BoardArrow, HighlightKind, store slice types (§5.3)
    ui/
      index.ts                     # barrel re-export of the component library (page plans import @/ui)
      primitives/
        Button.tsx IconButton.tsx Card.tsx Pill.tsx Toggle.tsx Slider.tsx
        Modal.tsx BottomSheet.tsx Toast.tsx ToastProvider.tsx Tooltip.tsx
        ProgressBar.tsx ProgressRing.tsx Badge.tsx Avatar.tsx Chip.tsx
        Skeleton.tsx EmptyState.tsx ErrorState.tsx StarBurst.tsx
      characters/
        index.ts                   # sub-barrel
        Nova.tsx                   # <Nova mood size/> moods (§5.4.5, placeholder SVG REM-G3)
        CoachBubble.tsx            # Nova speech bubble; coachTone + streaming (§5.6)
        villains/                  # one placeholder SVG component per villain portrait (§5.4.5/REM-G3)
          Gloop.tsx Zib.tsx Kraxx.tsx Vexa.tsx Mordak.tsx XarrVoth.tsx
      board/
        index.ts                   # sub-barrel
        ChessBoardView.tsx EvalBar.tsx MoveList.tsx PromotionDialog.tsx
        BoardArrows.tsx CapturedTray.tsx HintCard.tsx
      gamify/
        index.ts                   # sub-barrel
        StardustBar.tsx RankBadge.tsx StreakComet.tsx DailyGoalRing.tsx
        PlanetNode.tsx GalaxyMap.tsx
    assets/
      fonts/                       # (fonts come via @fontsource; this dir holds any local font fallbacks if needed)
      characters/
        manifest.ts                # documented placeholder-art manifest: Nova moods + villain ids -> components (REM-G3)
      art/                         # exported placeholder SVG sources / decorative assets referenced by components
```

> **Note on shared types (REM-B1/C7/C9):** `apps/web/src/app/types/shared.ts` ONLY re-exports canonical types (`User`, `UserSettings`, `PlayerProfile`, `RatingState`, `ConceptStrength`, `MasteryState`, `Concept`, `ConceptCard`, `Game`, `GameAnalysis`, `AnalyzedMove`, `Mistake`, `Lesson`, `WorkedExample`, `PuzzleServeDTO`, `SessionItem`, `AnalysisJob`, `CurriculumItem`, `CurriculumNode`, `WeaknessReportRow`, `LessonLevel`, `ScaffoldLevel`, `Villain`, every `*Request`/`*Response`, `ErrorEnvelope`, `ErrorCode`, enums) from `@chessiant/shared` and adds WS05-local **presentation-only** view-model types (`MoveListItemVM`, `PlayControllerState`, `DrillSessionVM`, `Square`, `PieceCode`, `NovaMood`). It NEVER redefines a canonical type and NEVER defines a `ConceptCardState`. If a needed symbol is missing from `@chessiant/shared`, STOP and request it in WS01 — do not define it here.

---

## Tasks

### Task 1: Web package scaffold + Vite + Vitest + smoke test

**Files:**
- Create: `apps/web/package.json`
- Create: `apps/web/tsconfig.json`
- Create: `apps/web/tsconfig.node.json`
- Create: `apps/web/vite.config.ts`
- Create: `apps/web/index.html`
- Create: `apps/web/vitest.setup.ts`
- Create: `apps/web/.env.example`
- Create: `apps/web/src/main.tsx`
- Test: `apps/web/src/app/smoke.test.tsx`

**Interfaces:**
- Consumes: `@chessiant/shared`, `@chessiant/testkit`, `@chessiant/engine` (workspace packages, must resolve in typecheck).
- Produces: a runnable `web` workspace package with scripts `dev`, `build`, `test`, `typecheck`, `lint`; Vite alias `@/` -> `apps/web/src`; Vitest jsdom env with `vitest.setup.ts`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/app/smoke.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';

function Hello() { return <h1>Chessiant</h1>; }

describe('vitest+RTL smoke', () => {
  it('renders a heading', () => {
    render(<Hello />);
    expect(screen.getByRole('heading', { name: 'Chessiant' })).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/smoke.test.tsx`
Expected: FAIL — package/scripts/test config not present yet (command or dependency-resolution error).

- [ ] **Step 3: Write minimal implementation**

`apps/web/package.json` — name `web`, `private: true`, `"type": "module"`. dependencies: `react`, `react-dom`, `react-router-dom`, `@tanstack/react-query`, `zustand`, `motion`, `react-chessboard`, `chess.js`, `firebase`, `lucide-react`, `react-markdown`, `remark-gfm`, `canvas-confetti`, `zod`, `@fontsource/baloo-2`, `@fontsource/nunito`, `@fontsource/jetbrains-mono`, `@chessiant/shared` (`workspace:*`), `@chessiant/engine` (`workspace:*`). devDependencies: `vite`, `@vitejs/plugin-react-swc`, `typescript`, `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `@testing-library/user-event`, `jsdom`, `@chessiant/testkit` (`workspace:*`), `tailwindcss` (v4), `@tailwindcss/vite`, `@types/react`, `@types/react-dom`, `@types/canvas-confetti`. (NOTE: the `stockfish` WASM dependency lives in `@chessiant/engine`, NOT here — REM-D2; MSW is a transitive dep of `@chessiant/testkit`, REM-B2.) Scripts:

```json
{
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "test": "vitest",
    "typecheck": "tsc -b --noEmit",
    "lint": "eslint src --max-warnings=0"
  }
}
```

`apps/web/tsconfig.json` extends `../../tsconfig.base.json`; set `"jsx": "react-jsx"`, `"moduleResolution": "Bundler"`, `"noUncheckedIndexedAccess": true`, `"exactOptionalPropertyTypes": true`, `"types": ["vitest/globals", "@testing-library/jest-dom"]`, `"paths": { "@/*": ["./src/*"] }`, `"include": ["src", "vitest.setup.ts"]`. `apps/web/tsconfig.node.json` includes only `vite.config.ts`.

`apps/web/vite.config.ts`:

```ts
import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react-swc';
import tailwind from '@tailwindcss/vite';
import { fileURLToPath, URL } from 'node:url';

export default defineConfig({
  plugins: [react(), tailwind()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  test: { environment: 'jsdom', globals: true, setupFiles: ['./vitest.setup.ts'], css: true },
});
```

`apps/web/vitest.setup.ts` — uses the `@chessiant/testkit` MSW server (REM-B2; do NOT spin up a local MSW server):

```ts
import '@testing-library/jest-dom/vitest';
import { afterEach, afterAll, beforeAll, vi } from 'vitest';
import { cleanup } from '@testing-library/react';
import { mswServer } from '@chessiant/testkit';

Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: (query: string) => ({
    matches: false, media: query, onchange: null,
    addListener: vi.fn(), removeListener: vi.fn(),
    addEventListener: vi.fn(), removeEventListener: vi.fn(), dispatchEvent: vi.fn(),
  }),
});
beforeAll(() => mswServer.listen({ onUnhandledRequest: 'error' }));
afterEach(() => { cleanup(); mswServer.resetHandlers(); });
afterAll(() => mswServer.close());
```

`apps/web/index.html` — `<div id="root"></div>` + `<script type="module" src="/src/main.tsx"></script>`. `apps/web/.env.example` — `VITE_FIREBASE_API_KEY=`, `VITE_FIREBASE_AUTH_DOMAIN=`, `VITE_FIREBASE_PROJECT_ID=`, `VITE_FIREBASE_APP_ID=`, `VITE_RECAPTCHA_SITE_KEY=`, `VITE_FUNCTIONS_SSE_BASE=`, `VITE_USE_EMULATORS=`. `apps/web/src/main.tsx` (temporary; replaced in Task 23):

```tsx
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
createRoot(document.getElementById('root')!).render(<StrictMode><h1>Chessiant</h1></StrictMode>);
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/smoke.test.tsx` then `pnpm --filter web typecheck`
Expected: PASS (1 test); typecheck clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web
git commit -m "chore(web): scaffold vite+vitest+rtl web package"
```

---

### Task 2: Design tokens + Tailwind v4 theme + contrast guard test

**Files:**
- Create: `apps/web/src/app/styles/tokens.css`
- Create: `apps/web/src/app/styles/theme.css`
- Create: `apps/web/src/app/styles/base.css`
- Create: `apps/web/src/app/styles/board.css`
- Create: `apps/web/src/app/styles/tokens.ts`
- Test: `apps/web/src/app/styles/tokens.contrast.test.ts`

**Interfaces:**
- Consumes: design-token values from `@chessiant/shared` `theme.ts` (canonical palette/type-scale/radii/motion constants). The hex values in `tokens.css`/`tokens.ts` MUST equal the shared `theme.ts` values.
- Produces: CSS custom properties (`--space-bg`, `--space-bg-2`, `--surface`, `--card`, `--ink`, `--on-dark`, `--muted`, `--primary`, `--primary-700`, `--accent`, `--highlight`, `--info`, `--success`, `--danger`, board `--sq-*`, radii `--r-*`, shadows `--shadow-soft`/`--shadow-cosmic`/`--press-shadow`) and Tailwind utilities (`bg-space-bg`, `text-ink`, `bg-mint`, `shadow-cosmic`, `font-display`/`font-body`/`font-mono`). Exports `CONTRAST_PAIRS`, `contrastRatio`, `COLORS`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/styles/tokens.contrast.test.ts
import { describe, it, expect } from 'vitest';
import { CONTRAST_PAIRS, contrastRatio } from './tokens';

describe('WCAG-AA contrast guard (§5.4.1)', () => {
  it.each(CONTRAST_PAIRS)('%s: %s on %s >= %f', (_n, fg, bg, target) => {
    expect(contrastRatio(fg, bg)).toBeGreaterThanOrEqual(target);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/styles/tokens.contrast.test.ts`
Expected: FAIL — `./tokens` (the `.ts`) does not exist.

- [ ] **Step 3: Write minimal implementation**

`tokens.css` — copy the §5.4.1 `:root` block verbatim (space backgrounds incl. `--space-bg`/`--space-bg-2`, content surfaces, text, brand/accents, board `--sq-*`, radii `--r-card:20px;--r-btn:16px;--r-pill:9999px;--r-input:12px`, shadows incl. `--press-shadow: 0 4px 0 0 var(--primary-700)`).

`theme.css` — copy the §5.4.1 `@import "tailwindcss"; @theme { ... }` block verbatim (all `--color-*`, `--radius-*`, `--font-display/body/mono`).

`base.css` — `@import` the @fontsource weights (baloo-2 600/700/800, nunito 400/600/700, jetbrains-mono 400/500); reset basics; global `:focus-visible{outline:2px solid var(--primary);outline-offset:2px}`.

`board.css` — cosmic square colors, gold last-move wash (`--sq-lastmove`), magenta check inset glow (`--sq-check`), mint legal-move dots/rings (`--sq-hint`), 16px rounded outer board corners via `overflow:hidden` wrapper (§5.4.4).

`tokens.ts`:

```ts
export const COLORS = {
  spaceBg: '#14132B', surface: '#FBFAFF', card: '#FFFFFF', panelAlt: '#2A2752',
  ink: '#20203A', onDark: '#F4F3FF', muted: '#6E6B8F',
  mint: '#38E1B0', mint700: '#1FB98E', magenta: '#FF6B9D', gold: '#FFC857',
} as const;
function srgbToLin(c: number): number { const s = c / 255; return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4); }
function relLum(hex: string): number {
  const n = parseInt(hex.slice(1), 16); const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  return 0.2126 * srgbToLin(r) + 0.7152 * srgbToLin(g) + 0.0722 * srgbToLin(b);
}
export function contrastRatio(fg: string, bg: string): number {
  const l1 = relLum(fg), l2 = relLum(bg); const [hi, lo] = l1 >= l2 ? [l1, l2] : [l2, l1];
  return (hi + 0.05) / (lo + 0.05);
}
export const CONTRAST_PAIRS: ReadonlyArray<[string, string, string, number]> = [
  ['ink-on-card', COLORS.ink, COLORS.card, 4.5],
  ['ink-on-surface', COLORS.ink, COLORS.surface, 4.5],
  ['muted-on-card', COLORS.muted, COLORS.card, 4.5],
  ['onDark-on-spaceBg', COLORS.onDark, COLORS.spaceBg, 4.5],
  ['onDark-on-panelAlt', COLORS.onDark, COLORS.panelAlt, 4.5],
  ['mint700-on-card', COLORS.mint700, COLORS.card, 3.0],
  ['ink-on-mint', COLORS.ink, COLORS.mint, 4.5],
  ['onDark-on-magenta', COLORS.onDark, COLORS.magenta, 3.0],
  ['ink-on-gold', COLORS.ink, COLORS.gold, 4.5],
];
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/styles/tokens.contrast.test.ts`
Expected: PASS (9 cases).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/styles
git commit -m "feat(web): cosmic design tokens + tailwind v4 theme + contrast guard"
```

---

### Task 3: Shared-type re-exports + view-model types

**Files:**
- Create: `apps/web/src/app/types/shared.ts`
- Test: `apps/web/src/app/types/shared.test.ts`

**Interfaces:**
- Consumes (from `@chessiant/shared`, REM-B1/C1/C6/C7/C9): `User`, `UserSettings`, `PlayerProfile`, `RatingState`, `ConceptStrength`, `MasteryState`, `Concept`, `ConceptCard`, `Game`, `GameAnalysis`, `AnalyzedMove`, `Mistake`, `Lesson`, `WorkedExample`, `PuzzleServeDTO`, `SessionItem`, `AnalysisJob`, `CurriculumItem`, `CurriculumNode`, `WeaknessReportRow`, `LessonLevel` (string union), `ScaffoldLevel` (numeric), `Villain`, `ErrorEnvelope`, `ErrorCode`, every `*Request`/`*Response` envelope, enums (`classification`, `category`, `coachTone`, `preferredColor`).
- Produces (WS05-local **presentation-only** view-model types used by later WS05 tasks + WS11/12/13): `MoveListItemVM`, `PlayControllerState`, `DrillSessionVM`, `Square`, `PieceCode`, `NovaMood` exactly per §5.11.3. **No `ConceptCardState` is defined (REM-C6).** `LessonLevel`/`CurriculumItem`/`WeaknessReportRow` are re-exported from shared, NOT redefined here (REM-C7/C9).

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/types/shared.test.ts
import { describe, it, expectTypeOf } from 'vitest';
import type {
  CurriculumItem, WeaknessReportRow, LessonLevel, ScaffoldLevel,
  Concept, PlayerProfile, MoveListItemVM, MasteryState,
} from './shared';

describe('shared re-exports + view-models', () => {
  it('exposes canonical + view-model types with the REM-C7 string LessonLevel', () => {
    expectTypeOf<LessonLevel>().toEqualTypeOf<'beginner' | 'intermediate' | 'advanced'>();
    expectTypeOf<ScaffoldLevel>().toEqualTypeOf<0 | 1 | 2 | 3>();
    expectTypeOf<MasteryState>().toEqualTypeOf<'learning' | 'reviewing' | 'mastered'>();
    expectTypeOf<WeaknessReportRow['weaknessScore']>().toEqualTypeOf<number>();
    expectTypeOf<MoveListItemVM['ply']>().toEqualTypeOf<number>();
    expectTypeOf<Concept>().not.toBeAny();
    expectTypeOf<PlayerProfile>().not.toBeAny();
    expectTypeOf<CurriculumItem>().not.toBeAny();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/types/shared.test.ts`
Expected: FAIL — `./shared` does not exist.

- [ ] **Step 3: Write minimal implementation**

`apps/web/src/app/types/shared.ts`:

```ts
// Canonical entities + wire DTOs are re-exported from @chessiant/shared (REM-B1). NEVER redefine.
export type {
  User, UserSettings, PlayerProfile, RatingState, ConceptStrength, MasteryState,
  Concept, ConceptCard, Game, GameAnalysis, AnalyzedMove, Mistake,
  Lesson, WorkedExample, PuzzleServeDTO, SessionItem, AnalysisJob,
  CurriculumItem, CurriculumNode, WeaknessReportRow, LessonLevel, ScaffoldLevel, Villain,
  ErrorEnvelope, ErrorCode,
  ProfileGetResponse, ProfileUpdateSettingsRequest, ProfileUpdateSettingsResponse,
  ProfileDeleteAccountRequest, ProfileDeleteAccountResponse,
  PlayPersistGameRequest, PlayPersistGameResponse,
  AnalysisGetResponse, AnalysisRerunRequest, AnalysisRerunResponse,
  ContentGetPuzzlesRequest, ContentGetPuzzlesResponse, ContentGetConceptsResponse,
  TutorGenerateLessonRequest, TutorGenerateLessonResponse,
  TutorStreamLessonRequest, LessonStreamFrame, LessonServeDTO,
  TutorGradeCheckRequest, TutorGradeCheckResponse,
  TutorCoachMistakeRequest, TutorCoachMistakeResponse,
  LearningGradeMoveRequest, LearningGradeMoveResponse,
  LearningStartSessionRequest, LearningStartSessionResponse,
  LearningGetReviewQueueResponse, LearningGetConceptCardsResponse, LearningGetCurriculumResponse,
} from '@chessiant/shared';

import type { AnalyzedMove, PuzzleServeDTO, ScaffoldLevel } from '@chessiant/shared';

// ---- Client-only PRESENTATION view-models (never cross a Function boundary) ----
export type Square = string;
export type PieceCode = string;
export type NovaMood = 'idle' | 'happy' | 'cheer' | 'think' | 'point' | 'oops' | 'wave' | 'sleepy';

export interface MoveListItemVM {
  ply: number; san: string; uci: string; fenAfter: string;
  classification?: AnalyzedMove['classification'];
}
export interface PlayControllerState {
  status: 'user_turn' | 'bot_thinking' | 'game_over';
  result?: 'white' | 'black' | 'draw';
  lastMove?: { from: Square; to: Square };
  villain: { id: string; name: string; menace: 1 | 2 | 3 | 4 | 5 | 6 };
}
export interface DrillSessionVM {
  conceptId: string; solved: number; attempted: number;
  current?: { puzzle: PuzzleServeDTO; scaffoldLevel: ScaffoldLevel; hintsAllowed: boolean; hintLevel: 0 | 1 | 2 | 3 };
}
```

(If any re-exported name is not exported by `@chessiant/shared`, STOP and request it in WS01 — do not redefine here. In particular, `CurriculumItem`, `CurriculumNode`, `WeaknessReportRow`, `LessonLevel`, `ScaffoldLevel`, `Villain`, `MasteryState`, and the `*Request`/`*Response` envelopes are WS01-owned wire types per REM-C7/C9 and the stress findings; do NOT shadow them.)

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/types/shared.test.ts` then `pnpm --filter web typecheck`
Expected: PASS; typecheck clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/types
git commit -m "feat(web): re-export canonical shared types + presentation view-model types"
```

---

### Task 4: Zustand UI store (Board/Engine/DrillUi/Ui slices)

**Files:**
- Create: `apps/web/src/state/types.ts`
- Create: `apps/web/src/state/slices/boardSlice.ts`
- Create: `apps/web/src/state/slices/engineSlice.ts`
- Create: `apps/web/src/state/slices/drillUiSlice.ts`
- Create: `apps/web/src/state/slices/uiSlice.ts`
- Create: `apps/web/src/state/store.ts`
- Test: `apps/web/src/state/store.test.ts`

**Interfaces:**
- Consumes: `Square` from `@/app/types/shared`.
- Produces: `useStore` (Zustand hook) typed `BoardSlice & EngineSlice & DrillUiSlice & UiSlice` exactly per §5.3; helper types `Toast`, `BoardArrow`, `HighlightKind` in `state/types.ts`.

```ts
// state/types.ts
import type { Square } from '@/app/types/shared';
export type HighlightKind = 'lastMove' | 'check' | 'selected' | 'legalTarget' | 'hint' | 'mistake' | 'best';
export interface BoardArrow { from: Square; to: Square; color: 'mint' | 'magenta' | 'nebula' | 'gold'; }
export interface Toast { id: string; kind: 'success' | 'info' | 'warn' | 'danger'; message: string; action?: { label: string; onClick(): void }; }
```

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/state/store.test.ts
import { describe, it, expect, beforeEach } from 'vitest';
import { act } from '@testing-library/react';
import { useStore } from './store';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('zustand UI store', () => {
  beforeEach(() => act(() => useStore.getState().resetBoard(START, 'white')));

  it('resetBoard sets position/orientation and clears transient board state', () => {
    act(() => { useStore.getState().selectSquare('e2'); useStore.getState().setLegalTargets(['e3', 'e4']); });
    act(() => useStore.getState().resetBoard(START, 'black'));
    const s = useStore.getState();
    expect(s.position).toBe(START);
    expect(s.orientation).toBe('black');
    expect(s.selectedSquare).toBeNull();
    expect(s.legalTargets).toEqual([]);
  });

  it('promotion request/resolve toggles promotionPending', () => {
    act(() => useStore.getState().requestPromotion('e7', 'e8'));
    expect(useStore.getState().promotionPending).toEqual({ from: 'e7', to: 'e8' });
    act(() => useStore.getState().resolvePromotion('q'));
    expect(useStore.getState().promotionPending).toBeNull();
  });

  it('toast queue push/dismiss assigns ids', () => {
    act(() => useStore.getState().pushToast({ kind: 'success', message: 'ok' }));
    const id = useStore.getState().toasts[0]!.id;
    expect(useStore.getState().toasts).toHaveLength(1);
    act(() => useStore.getState().dismissToast(id));
    expect(useStore.getState().toasts).toHaveLength(0);
  });

  it('engine slice tracks worker state + active provider', () => {
    act(() => { useStore.getState().setWorkerState('ready'); useStore.getState().setActiveProvider('wasm'); });
    expect(useStore.getState().workerState).toBe('ready');
    expect(useStore.getState().activeProvider).toBe('wasm');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/state/store.test.ts`
Expected: FAIL — `./store` does not exist.

- [ ] **Step 3: Write minimal implementation**

Implement each slice creator `(set, get) => ({...})` with shapes EXACTLY per §5.3:
- `boardSlice`: `position`, `orientation`, `selectedSquare`, `legalTargets`, `arrows`, `highlights`, `premove`, `promotionPending`; setters `setPosition`, `selectSquare`, `setLegalTargets`, `setArrows`, `setHighlights`, `setPremove`, `requestPromotion(from,to)` (sets `promotionPending`), `resolvePromotion(piece|null)` (clears it), `resetBoard(fen, orientation)` (sets position+orientation; clears `selectedSquare`→null, `legalTargets`→[], `arrows`→[], `highlights`→{}, `premove`→null, `promotionPending`→null).
- `engineSlice`: `workerState:'idle'`, `activeProvider:null`, `setWorkerState`, `setActiveProvider`. (`activeProvider` values: `'chess-api' | 'wasm' | null` — matching `@chessiant/engine`'s provider ids.)
- `drillUiSlice`: `hintLevel:0`, `stepperIndex:0`, `setHintLevel`, `setStepperIndex`.
- `uiSlice`: `reducedMotionOverride:null`, `toasts:[]`, `pushToast(t)` (assign `id = crypto.randomUUID()`, append), `dismissToast(id)` (filter out).

`store.ts`: `export const useStore = create<BoardSlice & EngineSlice & DrillUiSlice & UiSlice>()((set, get) => ({ ...boardSlice(set, get), ...engineSlice(set, get), ...drillUiSlice(set, get), ...uiSlice(set, get) }));`

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/state/store.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/state
git commit -m "feat(web): zustand UI store with board/engine/drill/ui slices"
```

---

### Task 5: Firebase client (init + App Check + sign-in surface + callable/SSE transport) + QueryClient

**Files:**
- Create: `apps/web/src/api/firebaseClient.ts`
- Create: `apps/web/src/app/lib/queryClient.ts`
- Test: `apps/web/src/api/firebaseClient.test.ts`
- Test: `apps/web/src/app/lib/queryClient.test.ts`

> **Module path & export surface are pinned here to resolve the stress finding "firebaseClient module path mismatch":** WS06 (auth) imports sign-in primitives from `@/api/firebaseClient` (canonical path `apps/web/src/api/firebaseClient.ts`). WS05 therefore builds the full §6.3 surface here — there is NO separate `src/app/lib/firebase.ts`. App Check init lives here (REM-E2).

**Interfaces:**
- Consumes: `import.meta.env.VITE_FIREBASE_*` (public config only), `import.meta.env.VITE_RECAPTCHA_SITE_KEY` (App Check, optional in dev), `import.meta.env.VITE_USE_EMULATORS`; `ApiError` from `@/api/apiClient.types` (Task 6).
- Produces:
  - `firebaseClient.ts`: `export const app`, `export const auth`, `export const db`, `export const googleProvider`; sign-in surface `export function signInWithGoogle(): Promise<void>`, `export function signInWithRedirectFlow(): Promise<void>`, `export function getRedirectResultOnce(): Promise<User | null>`, `export function signOut(): Promise<void>` (the exact §6.3 surface WS06 consumes); `export function callable<TReq, TRes>(name: string): (data: TReq) => Promise<TRes>` (typed `httpsCallable` factory); `export function authHeader(): Promise<Record<string,string>>` (returns `{ Authorization: 'Bearer <idToken>' }` for `onRequest`/SSE); `export function connectEmulatorsIfConfigured(): void`. App Check (`initializeAppCheck` with `ReCaptchaEnterpriseProvider`) initialized once at module load **only when `VITE_RECAPTCHA_SITE_KEY` is set** (REM-E2).
  - `queryClient.ts`: `export const queryClient: QueryClient` with the §5.1 defaults and a `retry` predicate referencing `ApiError`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/lib/queryClient.test.ts
import { describe, it, expect } from 'vitest';
import { queryClient } from './queryClient';

describe('queryClient defaults (§5.1)', () => {
  it('has the configured staleTime/gcTime and disables refetchOnWindowFocus', () => {
    const q = queryClient.getDefaultOptions().queries!;
    expect(q.staleTime).toBe(30_000);
    expect(q.gcTime).toBe(5 * 60_000);
    expect(q.refetchOnWindowFocus).toBe(false);
  });
  it('retry predicate stops on 4xx ApiError and caps at 2', async () => {
    const { ApiError } = await import('@/api/apiClient.types');
    const retry = queryClient.getDefaultOptions().queries!.retry as (c: number, e: unknown) => boolean;
    expect(retry(0, new ApiError('INVALID_ARGUMENT', 400, 'bad'))).toBe(false);
    expect(retry(0, new ApiError('INTERNAL', 500, 'boom'))).toBe(true);
    expect(retry(2, new ApiError('INTERNAL', 500, 'boom'))).toBe(false);
  });
});
```

```ts
// apps/web/src/api/firebaseClient.test.ts
import { describe, it, expect, vi } from 'vitest';

// firebase SDK is mocked so the module can load without real config in jsdom.
vi.mock('firebase/app', () => ({ initializeApp: () => ({}) }));
vi.mock('firebase/app-check', () => ({ initializeAppCheck: vi.fn(), ReCaptchaEnterpriseProvider: vi.fn() }));
vi.mock('firebase/auth', () => ({
  getAuth: () => ({ currentUser: null }),
  GoogleAuthProvider: class {},
  signInWithPopup: vi.fn(), signInWithRedirect: vi.fn(), getRedirectResult: vi.fn().mockResolvedValue(null),
  signOut: vi.fn(), connectAuthEmulator: vi.fn(),
}));
vi.mock('firebase/firestore', () => ({ getFirestore: () => ({}), connectFirestoreEmulator: vi.fn() }));
vi.mock('firebase/functions', () => ({
  getFunctions: () => ({}), connectFunctionsEmulator: vi.fn(),
  httpsCallable: () => async (d: unknown) => ({ data: { echoed: d } }),
}));

describe('firebaseClient surface (§6.3)', () => {
  it('exports the sign-in surface WS06 consumes + a typed callable factory', async () => {
    const m = await import('./firebaseClient');
    expect(typeof m.signInWithGoogle).toBe('function');
    expect(typeof m.signOut).toBe('function');
    expect(typeof m.getRedirectResultOnce).toBe('function');
    expect(typeof m.callable).toBe('function');
    const fn = m.callable<{ x: number }, { echoed: { x: number } }>('demo');
    await expect(fn({ x: 1 })).resolves.toEqual({ echoed: { x: 1 } });
  });
  it('authHeader returns {} when signed out', async () => {
    const m = await import('./firebaseClient');
    await expect(m.authHeader()).resolves.toEqual({});
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/lib/queryClient.test.ts src/api/firebaseClient.test.ts`
Expected: FAIL — `./queryClient` / `./firebaseClient` do not exist (and `@/api/apiClient.types` from Task 6).

> NOTE: Task 6 produces `ApiError`. If executing strictly in order, write `apiClient.types.ts`'s `ApiError` first (Task 6 Step 3) or run the `queryClient` test after Task 6. The `retry` predicate imports `ApiError` lazily via `@/api/apiClient.types`. Subagent-driven execution reviews between tasks; declare this cross-task `ApiError` dependency so the reviewer sequences Task 6 before Task 5's final green if needed.

- [ ] **Step 3: Write minimal implementation**

`firebaseClient.ts`:

```ts
import { initializeApp, type FirebaseApp } from 'firebase/app';
import { initializeAppCheck, ReCaptchaEnterpriseProvider } from 'firebase/app-check';
import {
  getAuth, GoogleAuthProvider, signInWithPopup, signInWithRedirect,
  getRedirectResult, signOut as fbSignOut, connectAuthEmulator, type User,
} from 'firebase/auth';
import { getFirestore, connectFirestoreEmulator } from 'firebase/firestore';
import { getFunctions, httpsCallable, connectFunctionsEmulator } from 'firebase/functions';

const cfg = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};
export const app: FirebaseApp = initializeApp(cfg);

// App Check (REM-E2). Init only when a site key is present; skipped in dev/emulator/test
// so the integration + e2e suites pass (WS03 wrapper defaults appCheckEnforced:false in dev).
const siteKey = import.meta.env.VITE_RECAPTCHA_SITE_KEY;
if (siteKey) {
  initializeAppCheck(app, {
    provider: new ReCaptchaEnterpriseProvider(siteKey),
    isTokenAutoRefreshEnabled: true,
  });
}

export const auth = getAuth(app);
export const db = getFirestore(app);
export const googleProvider = new GoogleAuthProvider();
const functions = getFunctions(app);

export async function signInWithGoogle(): Promise<void> { await signInWithPopup(auth, googleProvider); }
export async function signInWithRedirectFlow(): Promise<void> { await signInWithRedirect(auth, googleProvider); }
export async function getRedirectResultOnce(): Promise<User | null> {
  const res = await getRedirectResult(auth); return res?.user ?? null;
}
export async function signOut(): Promise<void> { await fbSignOut(auth); }

export function callable<TReq, TRes>(name: string): (data: TReq) => Promise<TRes> {
  const fn = httpsCallable<TReq, TRes>(functions, name);
  return async (data: TReq) => (await fn(data)).data;
}
export async function authHeader(): Promise<Record<string, string>> {
  const u = auth.currentUser;
  if (!u) return {};
  return { Authorization: `Bearer ${await u.getIdToken()}` };
}
export function connectEmulatorsIfConfigured(): void {
  if (import.meta.env.VITE_USE_EMULATORS !== 'true') return;
  connectAuthEmulator(auth, 'http://localhost:9099', { disableWarnings: true });
  connectFirestoreEmulator(db, 'localhost', 8080);
  connectFunctionsEmulator(functions, 'localhost', 5001);
}
```

`queryClient.ts`:

```ts
import { QueryClient } from '@tanstack/react-query';
import { ApiError } from '@/api/apiClient.types';

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      retry: (count: number, err: unknown) =>
        !(err instanceof ApiError && err.status < 500) && count < 2,
      refetchOnWindowFocus: false,
    },
    mutations: { retry: 0 },
  },
});
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/lib/queryClient.test.ts src/api/firebaseClient.test.ts`
Expected: PASS (2 + 2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/api/firebaseClient.ts apps/web/src/app/lib/queryClient.ts
git commit -m "feat(web): firebase client (init+appcheck+signin+transport) + queryClient defaults"
```

---

### Task 6: ApiClient interface + ApiError + ErrorCode copy map

**Files:**
- Create: `apps/web/src/api/apiClient.types.ts`
- Create: `apps/web/src/app/lib/errorCopy.ts`
- Test: `apps/web/src/app/lib/errorCopy.test.ts`

**Interfaces:**
- Consumes: canonical types + wire DTOs from `@/app/types/shared` (which re-exports `@chessiant/shared`): `PlayerProfile`, `Game`, `GameAnalysis`, `AnalysisJob`, `Concept`, `ConceptCard`, `PuzzleServeDTO`, `SessionItem`, `Lesson`, `UserSettings`, `CurriculumItem`, `LessonLevel` (string), `ErrorCode` (the §7.2 10-member union), and every `*Request`/`*Response`.
- Produces:
  - `ApiError` class + re-exported `ErrorCode` (from shared) + `LessonStreamHandlers` + the full `ApiClient` interface (§5.11.2, reconciled to the shared DTOs per the Global Constraints pins), consumed by Task 7 (impl), Task 8 (testkit transport seam), every Task-9 hook, and WS11/12/13.
  - `errorCopy.ts`: `export function errorCopy(e: ApiError): string` mapping each of the 10 `ErrorCode`s to user-facing Nova copy (never the raw server message); `RESOURCE_EXHAUSTED` interpolates `retryAfterMs`.

```ts
// apps/web/src/api/apiClient.types.ts (key shapes)
import type { ErrorCode } from '@chessiant/shared'; // REM-C1: 10-member §7.2 union (RESOURCE_EXHAUSTED, no RATE_LIMITED)
import type {
  PlayerProfile, Game, GameAnalysis, Concept, ConceptCard, PuzzleServeDTO,
  SessionItem, Lesson, UserSettings, CurriculumItem, LessonLevel,
  AnalysisGetResponse, PlayPersistGameResponse, AnalysisRerunResponse,
  TutorGradeCheckResponse, TutorCoachMistakeRequest, TutorCoachMistakeResponse,
  LearningGradeMoveResponse, LearningGetReviewQueueResponse,
  ProfileDeleteAccountResponse,
} from '@chessiant/shared';

export type { ErrorCode };

export class ApiError extends Error {
  constructor(
    public code: ErrorCode,
    public status: number,
    message: string,
    public reason?: string,
    public retryAfterMs?: number,
    public requestId?: string,
  ) { super(message); this.name = 'ApiError'; }
}

// SSE frames per REM-C5: discriminator is the SSE event: field; data carries the bare payload.
export interface LessonStreamHandlers {
  onDelta(text: string): void;
  onFinal(lesson: Lesson): void;           // lesson minus referenceAnswer (LessonServeDTO shape)
  onError(e: { code: ErrorCode; message: string; reason?: string; requestId?: string }): void;
}
```

The full `ApiClient` interface (reconciled to `@chessiant/shared` DTOs — the ApiClient owns envelope unwrap + view-model mapping, resolving the stress findings on persistGame/getPuzzles/getCurriculum/getReviewQueue/startSession/deleteAccount/gradeComprehension/coachMistake/gradeMove/cardState):

```ts
export interface ApiClient {
  // Reads
  getProfile(): Promise<PlayerProfile>;                                  // profileGet -> ProfileGetResponse.profile
  getAnalysis(gameId: string): Promise<AnalysisGetResponse>;             // analysisGet -> { status; analysis? }
  getConcepts(): Promise<Concept[]>;                                     // contentGetConcepts -> resp.concepts
  getCurriculum(): Promise<CurriculumItem[]>;                            // learningGetCurriculum -> {nodes} mapped to CurriculumItem[]
  getConceptCards(): Promise<ConceptCard[]>;                             // learningGetConceptCards -> resp.cards
  getReviewQueue(): Promise<LearningGetReviewQueueResponse>;             // learningGetReviewQueue -> { entries, dueNow, dueSoon } (NOT SessionItem[])
  getPuzzles(req: {
    conceptId: string; ratingBand: string; excludePuzzleIds: string[]; limit: number; // REM-D1: client supplies excludeList; pure read
  }): Promise<PuzzleServeDTO[]>;                                         // contentGetPuzzles -> resp.puzzles (envelope unwrapped)
  getLesson(req: { conceptId: string; level: LessonLevel }): Promise<Lesson>; // tutorGenerateLesson (REM-C7 string level)
  // Mutations / actions
  persistGame(req: {
    clientRequestId: string;                  // idempotency key (caller-generated)
    movesUci: string[];
    startFen?: string;
    userColor: 'white' | 'black';
    result: 'white' | 'black' | 'draw';
    botStrengthElo: number;
    endedAt: string;                          // ISO
    hadTakeback?: boolean;
    strengthOverridden?: boolean;
  }): Promise<PlayPersistGameResponse>;       // playPersistGame -> { gameId, status, movesPersisted, analysisQueued }
  rerunAnalysis(req: { gameId: string }): Promise<AnalysisRerunResponse>;
  gradeComprehension(req: {
    conceptId: string; level: LessonLevel; userAnswer: string;          // field is userAnswer (not answer)
  }): Promise<TutorGradeCheckResponse>;       // tutorGradeCheck -> { verdict, score, feedback, suggestedRating }
  coachMistake(req: TutorCoachMistakeRequest): Promise<TutorCoachMistakeResponse>; // REM-C4 union -> { markdown }
  gradeMove(req: {
    conceptId: string; puzzleId: string; lineUci: string[]; hintsUsed: number; msToSolve?: number;
  }): Promise<LearningGradeMoveResponse>;     // learningGradeMove -> { status, expectedReplyUci?, cardState?: ConceptCard, mastered? } (REM-C6)
  startSession(req: {
    clientRequestId: string; maxItems: number; mode?: 'mission' | 'concept'; conceptId?: string; personalize?: boolean;
  }): Promise<SessionItem[]>;                 // learningStartSession -> resp.items (each SessionItem may embed puzzle, REM-C8)
  updateSettings(patch: Partial<UserSettings>): Promise<UserSettings>;   // profileUpdateSettings -> sends { settings: patch }; returns resp.settings
  deleteAccount(req: { confirm: 'DELETE' }): Promise<ProfileDeleteAccountResponse>; // profileDeleteAccount -> { status }
  streamLesson(
    req: { conceptId: string; level: LessonLevel; coachTone: UserSettings['coachTone'] },
    handlers: LessonStreamHandlers,
  ): { abort(): void };                       // tutorStreamLesson (SSE, REM-C5)
}
```

> **Reconciliation notes (stress/critic findings, authoritative):** `getPuzzles` unwraps `ContentGetPuzzlesResponse.puzzles`; `getCurriculum` maps `LearningGetCurriculumResponse.nodes: CurriculumNode[]` → `CurriculumItem[]` via the Task-10 `curriculumNodesToItems` helper (status `'available'→'not_started'`, `'reviewing'→'learning'`, `'mastered'→'liberated'`, `'locked'→'locked'`; `weaknessScore`/`dueCount`/`prerequisitesMet`/`concept` joined from `getConcepts()` + `getProfile()` as needed); `getReviewQueue` returns the `{ entries, dueNow, dueSoon }` object verbatim (NOT `SessionItem[]`); `startSession` requires `clientRequestId`+`maxItems` and unwraps `resp.items`; `persistGame` sends the full request (with `clientRequestId`/`userColor`/`endedAt`, NO `pgn`) and returns `{ gameId, ... }`; `updateSettings(patch)` sends `{ settings: patch }`; `deleteAccount({confirm:'DELETE'})`; `gradeComprehension` uses `userAnswer`; `coachMistake` takes the REM-C4 union; `gradeMove.cardState` is the canonical `ConceptCard` (REM-C6 — there is NO `ConceptCardState`).

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/lib/errorCopy.test.ts
import { describe, it, expect } from 'vitest';
import { ApiError } from '@/api/apiClient.types';
import { errorCopy } from './errorCopy';

describe('errorCopy (§5.11.2 / §5.13, REM-C1 10-member union)', () => {
  it('maps RESOURCE_EXHAUSTED with retryAfter seconds', () => {
    const msg = errorCopy(new ApiError('RESOURCE_EXHAUSTED', 429, 'rate', undefined, 5000));
    expect(msg).toContain('Nova needs a breather');
    expect(msg).toContain('5');
  });
  it('maps UNAUTHENTICATED to a re-auth prompt', () => {
    expect(errorCopy(new ApiError('UNAUTHENTICATED', 401, 'x'))).toMatch(/sign in/i);
  });
  it('maps DEADLINE_EXCEEDED and UNAVAILABLE (REM-C1 members)', () => {
    expect(errorCopy(new ApiError('DEADLINE_EXCEEDED', 504, 'x'))).toMatch(/took too long|timed out/i);
    expect(errorCopy(new ApiError('UNAVAILABLE', 503, 'x'))).toMatch(/transmitter|try again/i);
  });
  it('never echoes the raw server message', () => {
    expect(errorCopy(new ApiError('INTERNAL', 500, 'stacktrace-leak'))).not.toContain('stacktrace-leak');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/lib/errorCopy.test.ts`
Expected: FAIL — `@/api/apiClient.types` / `./errorCopy` do not exist.

- [ ] **Step 3: Write minimal implementation**

Write `apiClient.types.ts` with `ApiError`, the re-exported `ErrorCode`, `LessonStreamHandlers`, and the full `ApiClient` interface VERBATIM per the Produces block (importing the canonical types/DTOs from `@chessiant/shared`).

`errorCopy.ts` — keyed by the §7.2 10-member union (REM-C1):

```ts
import { ApiError, type ErrorCode } from '@/api/apiClient.types';
const COPY: Record<ErrorCode, string> = {
  UNAUTHENTICATED: 'Lost signal — please sign in again, cadet.',
  PERMISSION_DENIED: "You can't reach that part of the galaxy.",
  INVALID_ARGUMENT: 'Nova could not read that request. Try again.',
  NOT_FOUND: 'Nova could not find that out in space.',
  ALREADY_EXISTS: 'Nova already logged that one.',
  FAILED_PRECONDITION: 'Not ready yet — finish the previous step first.',
  RESOURCE_EXHAUSTED: 'Nova needs a breather — try again in {n}s.',
  DEADLINE_EXCEEDED: 'That took too long out in deep space. Try again.',
  UNAVAILABLE: "Nova's transmitter is down. Try again shortly.",
  INTERNAL: 'Something glitched in deep space. Try again.',
};
export function errorCopy(e: ApiError): string {
  const base = COPY[e.code] ?? COPY.INTERNAL;
  if (e.code === 'RESOURCE_EXHAUSTED') {
    const secs = Math.max(1, Math.ceil((e.retryAfterMs ?? 1000) / 1000));
    return base.replace('{n}', String(secs));
  }
  return base;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/lib/errorCopy.test.ts` then `pnpm --filter web typecheck`
Expected: PASS (4 tests); typecheck clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/api/apiClient.types.ts apps/web/src/app/lib/errorCopy.ts
git commit -m "feat(web): ApiClient interface (reconciled to shared DTOs) + ApiError + error-copy map"
```

---

### Task 7: ApiClient implementation (callables + SSE), 1:1 DEC-Q

**Files:**
- Create: `apps/web/src/api/apiClient.ts`
- Test: `apps/web/src/api/apiClient.test.ts`

**Interfaces:**
- Consumes: `callable<TReq,TRes>`, `authHeader` from `@/api/firebaseClient`; `ApiClient`, `ApiError`, `ErrorCode`, `LessonStreamHandlers` from `@/api/apiClient.types`; the `curriculumNodesToItems` adapter from `@/app/viewmodels/curriculum` (Task 10); canonical DTOs from `@chessiant/shared`.
- Produces: `export const apiClient: ApiClient` mapping each method 1:1 to its DEC-Q endpoint and reconciling the request/response to the shared DTO (envelope unwrap, `CurriculumNode[]`→`CurriculumItem[]`, `{settings: patch}` wrapping); `export function mapCallableError(e: unknown): ApiError` (maps Firebase callable `FunctionsError.code` + `details` → `ApiError`, incl. the §7.2 `requestId`/`reason`/`retryAfterMs`); the SSE `streamLesson(req, handlers): { abort(): void }` (uses `fetch` with `Authorization: Bearer` + `AbortController`, parses frames by the SSE `event:` field per REM-C5).

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/api/apiClient.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';

const callableMock = vi.fn();
vi.mock('@/api/firebaseClient', () => ({
  callable: (name: string) => (data: unknown) => callableMock(name, data),
  authHeader: async () => ({ Authorization: 'Bearer test' }),
}));
// getCurriculum maps nodes->items via the Task-10 adapter; stub it to a pass-through identity for this unit.
vi.mock('@/app/viewmodels/curriculum', () => ({
  curriculumNodesToItems: (nodes: unknown[]) => nodes,
  toCurriculumItems: vi.fn(),
}));

beforeEach(() => callableMock.mockReset());

describe('apiClient DEC-Q mapping', () => {
  it('getProfile -> profileGet and unwraps resp.profile', async () => {
    callableMock.mockResolvedValueOnce({ profile: { uid: 'u1' } });
    const { apiClient } = await import('./apiClient');
    const res = await apiClient.getProfile();
    expect(callableMock).toHaveBeenCalledWith('profileGet', undefined);
    expect(res).toEqual({ uid: 'u1' });
  });

  it('getPuzzles -> contentGetPuzzles and unwraps resp.puzzles (REM-D1 pure read)', async () => {
    callableMock.mockResolvedValueOnce({ puzzles: [{ puzzleId: '00abc', fen: 'f' }] });
    const { apiClient } = await import('./apiClient');
    const res = await apiClient.getPuzzles({ conceptId: 'fork', ratingBand: '1000-1199', excludePuzzleIds: ['x'], limit: 5 });
    expect(callableMock).toHaveBeenCalledWith('contentGetPuzzles',
      { conceptId: 'fork', ratingBand: '1000-1199', excludePuzzleIds: ['x'], limit: 5 });
    expect(res).toEqual([{ puzzleId: '00abc', fen: 'f' }]);
    expect(res[0]).not.toHaveProperty('movesUci'); // server never serves the solution
  });

  it('gradeMove -> learningGradeMove; cardState is a ConceptCard wire object (REM-C6)', async () => {
    callableMock.mockResolvedValueOnce({ status: 'solved', cardState: { state: 'reviewing', mastered: false }, mastered: false });
    const { apiClient } = await import('./apiClient');
    const req = { conceptId: 'fork', puzzleId: '00abc', lineUci: ['e2e4'], hintsUsed: 0, msToSolve: 1200 };
    const res = await apiClient.gradeMove(req);
    expect(callableMock).toHaveBeenCalledWith('learningGradeMove', req);
    expect(res.cardState).toMatchObject({ state: 'reviewing' });
  });

  it('startSession -> learningStartSession with clientRequestId + maxItems + mode', async () => {
    callableMock.mockResolvedValueOnce({ items: [{ kind: 'drill', puzzleId: 'p', puzzle: { puzzleId: 'p', fen: 'f' } }] });
    const { apiClient } = await import('./apiClient');
    const res = await apiClient.startSession({ clientRequestId: 'r1', maxItems: 10, mode: 'concept', conceptId: 'fork' });
    expect(callableMock).toHaveBeenCalledWith('learningStartSession',
      expect.objectContaining({ clientRequestId: 'r1', maxItems: 10, mode: 'concept', conceptId: 'fork' }));
    expect(res[0]!.puzzle).toBeDefined(); // SessionItem embeds the puzzle (REM-C8)
  });

  it('persistGame -> playPersistGame (full request, no pgn) and returns {gameId,...}', async () => {
    callableMock.mockResolvedValueOnce({ gameId: 'g1', status: 'persisted', movesPersisted: 1, analysisQueued: true });
    const { apiClient } = await import('./apiClient');
    const res = await apiClient.persistGame({
      clientRequestId: 'c1', movesUci: ['e2e4'], userColor: 'white', result: 'white',
      botStrengthElo: 1000, endedAt: '2026-06-27T00:00:00.000Z',
    });
    const [, sent] = callableMock.mock.calls[0]!;
    expect(callableMock).toHaveBeenCalledWith('playPersistGame', expect.objectContaining({ clientRequestId: 'c1', userColor: 'white' }));
    expect(sent).not.toHaveProperty('pgn');
    expect(res).toMatchObject({ gameId: 'g1' });
  });

  it('updateSettings wraps the patch as { settings } and unwraps resp.settings', async () => {
    callableMock.mockResolvedValueOnce({ settings: { coachTone: 'encouraging', locale: 'en' } });
    const { apiClient } = await import('./apiClient');
    const res = await apiClient.updateSettings({ coachTone: 'encouraging' });
    expect(callableMock).toHaveBeenCalledWith('profileUpdateSettings', { settings: { coachTone: 'encouraging' } });
    expect(res).toMatchObject({ coachTone: 'encouraging' });
  });

  it('deleteAccount({confirm:"DELETE"}) -> profileDeleteAccount', async () => {
    callableMock.mockResolvedValueOnce({ status: 'queued' });
    const { apiClient } = await import('./apiClient');
    await expect(apiClient.deleteAccount({ confirm: 'DELETE' })).resolves.toEqual({ status: 'queued' });
    expect(callableMock).toHaveBeenCalledWith('profileDeleteAccount', { confirm: 'DELETE' });
  });

  it('wraps a Firebase callable error as ApiError with mapped code + retryAfterMs + requestId', async () => {
    const { ApiError } = await import('./apiClient.types');
    callableMock.mockRejectedValueOnce({
      code: 'functions/resource-exhausted', message: 'rate',
      details: { reason: 'rate_limit', retryAfterMs: 4000, requestId: 'rq1' },
    });
    const { apiClient } = await import('./apiClient');
    await expect(apiClient.getProfile()).rejects.toMatchObject({
      constructor: ApiError, code: 'RESOURCE_EXHAUSTED', retryAfterMs: 4000, requestId: 'rq1',
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/api/apiClient.test.ts`
Expected: FAIL — `./apiClient` does not exist.

- [ ] **Step 3: Write minimal implementation**

Implement `apiClient.ts`. Every callable method = `callable<Req,Res>('<endpoint>')(req)` wrapped in `try/catch` → `throw mapCallableError(e)`, then unwrap/adapt to the ApiClient return shape. The full method→endpoint map is DEC-Q (§5.11.1): `getProfile→profileGet` (no arg → pass `undefined`; unwrap `resp.profile`), `getAnalysis→analysisGet` (pass `gameId`), `getConcepts→contentGetConcepts` (unwrap `resp.concepts`), `getCurriculum→learningGetCurriculum` (await the callable, then `curriculumNodesToItems(resp.nodes, await this.getConcepts(), await this.getProfile())`), `getConceptCards→learningGetConceptCards` (unwrap `resp.cards`), `getReviewQueue→learningGetReviewQueue` (return the `{entries,dueNow,dueSoon}` object verbatim), `getPuzzles→contentGetPuzzles` (pass `{conceptId,ratingBand,excludePuzzleIds,limit}`; unwrap `resp.puzzles`), `getLesson→tutorGenerateLesson`, `persistGame→playPersistGame` (pass the full request object as-is — it already excludes `pgn`), `rerunAnalysis→analysisRerun`, `gradeComprehension→tutorGradeCheck`, `coachMistake→tutorCoachMistake` (pass the union), `gradeMove→learningGradeMove`, `startSession→learningStartSession` (pass `{clientRequestId,maxItems,mode?,conceptId?,personalize?}`; unwrap `resp.items`), `updateSettings→profileUpdateSettings` (send `{ settings: patch }`; unwrap `resp.settings`), `deleteAccount→profileDeleteAccount` (pass `{confirm:'DELETE'}`).

`mapCallableError`: Firebase `FunctionsError.code` (e.g. `'functions/resource-exhausted'`) → `ErrorCode` (`resource-exhausted→RESOURCE_EXHAUSTED`, `unauthenticated→UNAUTHENTICATED`, `permission-denied→PERMISSION_DENIED`, `invalid-argument→INVALID_ARGUMENT`, `not-found→NOT_FOUND`, `already-exists→ALREADY_EXISTS`, `failed-precondition→FAILED_PRECONDITION`, `deadline-exceeded→DEADLINE_EXCEEDED`, `unavailable→UNAVAILABLE`, default `INTERNAL`); pull `details.reason`, `details.retryAfterMs`, `details.requestId` (the §7.2 `ErrorEnvelope` fields, DEC-T) into the `ApiError`. HTTP status: synthesize (`401` UNAUTHENTICATED, `403` PERMISSION_DENIED, `400` INVALID_ARGUMENT, `404` NOT_FOUND, `409` ALREADY_EXISTS, `412` FAILED_PRECONDITION, `429` RESOURCE_EXHAUSTED, `504` DEADLINE_EXCEEDED, `503` UNAVAILABLE, `500` INTERNAL).

`streamLesson(req, handlers)` — SSE via `fetch` (DEC-R), discriminating on the SSE `event:` field (REM-C5):

```ts
streamLesson(req, handlers) {
  const ctrl = new AbortController();
  (async () => {
    try {
      const headers = { 'Content-Type': 'application/json', ...(await authHeader()) };
      const resp = await fetch(`${import.meta.env.VITE_FUNCTIONS_SSE_BASE}/tutorStreamLesson`,
        { method: 'POST', headers, body: JSON.stringify(req), signal: ctrl.signal });
      if (!resp.ok || !resp.body) throw new Error('sse-open-failed');
      const reader = resp.body.getReader();
      const dec = new TextDecoder(); let buf = '';
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const frames = buf.split('\n\n'); buf = frames.pop() ?? '';
        for (const f of frames) {
          // Each SSE frame: "event: <delta|final|error>\n data: <json>" (REM-C5)
          const eventLine = f.split('\n').find((l) => l.startsWith('event:'));
          const dataLine = f.split('\n').find((l) => l.startsWith('data:'));
          if (!eventLine || !dataLine) continue;
          const event = eventLine.slice('event:'.length).trim();
          const data = JSON.parse(dataLine.slice('data:'.length).trim());
          if (event === 'delta') handlers.onDelta(data.text);
          else if (event === 'final') handlers.onFinal(data.lesson ?? data); // final payload is the LessonServeDTO
          else if (event === 'error') handlers.onError({
            code: data.code, message: data.message, reason: data.reason, requestId: data.requestId,
          }); // data is the §7.2 ErrorEnvelope (REM-C5)
        }
      }
    } catch (e) {
      if (!ctrl.signal.aborted) handlers.onError({ code: 'UNAVAILABLE', message: 'stream failed' });
    }
  })();
  return { abort: () => ctrl.abort() };
}
```

(`VITE_FUNCTIONS_SSE_BASE` is already in `.env.example` from Task 1.) Per DEC-R, the `final` frame omits `referenceAnswer`; the client never receives it. On `error` frame the caller (Task 9 `useStreamLesson`) falls back to `getLesson`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/api/apiClient.test.ts`
Expected: PASS (8 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/api/apiClient.ts
git commit -m "feat(web): typed ApiClient (callables + SSE) 1:1 with DEC-Q, reconciled to shared DTOs"
```

---

### Task 8: Test transport seam — `@chessiant/testkit` fake ApiClient + fixtures (no local fakes)

**Files:**
- Create: `apps/web/src/api/testing/withApi.tsx` (test-render helper that injects the testkit fake)
- Test: `apps/web/src/api/testing/withApi.test.tsx`

> **REM-B2 (authoritative):** WS05 does NOT author its own mock ApiClient, fixtures, or MSW handlers. The in-memory fake `ApiClient` (`makeFakeApiClient(overrides?)`), the typed fixtures (`fixtureProfile`, `fixtureConcepts`, `fixturePuzzles`, `fixtureSessionItems`), the MSW server + handler factory, and `FakeMoveProvider` ALL live in `@chessiant/testkit` (WS01-owned). This task only adds a thin **test-render helper** that wires the testkit fake through WS05's `ApiClientProvider` (Task 9) — the canonical seam page plans reuse. App code never imports any of this.

**Interfaces:**
- Consumes: `makeFakeApiClient`, `fixtureProfile`, `fixtureConcepts`, `fixturePuzzles`, `fixtureSessionItems` from `@chessiant/testkit`; `ApiClientProvider` from `@/api/ApiClientProvider` (Task 9); `QueryClient`/`QueryClientProvider` from `@tanstack/react-query`.
- Produces: `export function renderWithApi(ui, opts?)` and `export function makeApiWrapper(api?)` — wrap a subtree in a fresh `QueryClient` (retry off) + `ApiClientProvider value={api ?? makeFakeApiClient()}`. WS11/12/13 import this exact helper for screen tests.

> **Sequencing note:** this task references `ApiClientProvider` from Task 9. Run Task 9 first (or stub `ApiClientProvider` in Task 9's scope). The cross-task dependency is declared here for the reviewer.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/api/testing/withApi.test.tsx
import { describe, it, expect } from 'vitest';
import { screen } from '@testing-library/react';
import { renderWithApi } from './withApi';
import { useApi } from '@/api/ApiClientProvider';
import { fixtureProfile } from '@chessiant/testkit';
import { useEffect, useState } from 'react';

function Probe() {
  const api = useApi();
  const [uid, setUid] = useState('');
  useEffect(() => { api.getProfile().then((p) => setUid((p as any).uid ?? 'ok')); }, [api]);
  return <div data-testid="uid">{uid}</div>;
}

describe('renderWithApi (REM-B2 testkit seam)', () => {
  it('injects the testkit fake ApiClient with default fixtures', async () => {
    renderWithApi(<Probe />);
    expect(await screen.findByText((fixtureProfile as any).uid)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/api/testing/withApi.test.tsx`
Expected: FAIL — `./withApi` does not exist.

- [ ] **Step 3: Write minimal implementation**

```tsx
// apps/web/src/api/testing/withApi.tsx
import { render } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientProvider } from '@/api/ApiClientProvider';
import { makeFakeApiClient } from '@chessiant/testkit';
import type { ApiClient } from '@/api/apiClient.types';
import type { ReactElement, ReactNode } from 'react';

export function makeApiWrapper(api: ApiClient = makeFakeApiClient()) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={qc}>
      <ApiClientProvider value={api}>{children}</ApiClientProvider>
    </QueryClientProvider>
  );
}
export function renderWithApi(ui: ReactElement, opts?: { api?: ApiClient }) {
  return render(ui, { wrapper: makeApiWrapper(opts?.api) });
}
```

(`makeFakeApiClient` is typed to the SAME `ApiClient` interface from `@/api/apiClient.types` re-exported through `@chessiant/shared`'s contract; if testkit's fake drifts from the interface, that is a WS01 testkit change-request, NOT a local re-implementation.)

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/api/testing/withApi.test.tsx`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/api/testing/withApi.tsx
git commit -m "test(web): render helper wiring the @chessiant/testkit fake ApiClient (REM-B2)"
```

---

### Task 9: Query keys + ApiClient provider seam + TanStack Query hooks

**Files:**
- Create: `apps/web/src/api/queryKeys.ts`
- Create: `apps/web/src/api/ApiClientProvider.tsx`
- Create: `apps/web/src/api/analytics.ts`
- Create: `apps/web/src/api/hooks/useProfile.ts`
- Create: `apps/web/src/api/hooks/useConcepts.ts`
- Create: `apps/web/src/api/hooks/useCurriculum.ts`
- Create: `apps/web/src/api/hooks/useConceptCards.ts`
- Create: `apps/web/src/api/hooks/useAnalysis.ts`
- Create: `apps/web/src/api/hooks/usePuzzles.ts`
- Create: `apps/web/src/api/hooks/useSession.ts`
- Create: `apps/web/src/api/hooks/useReviewQueue.ts`
- Create: `apps/web/src/api/hooks/useLesson.ts`
- Create: `apps/web/src/api/hooks/useStreamLesson.ts`
- Create: `apps/web/src/api/hooks/useGradeMove.ts`
- Create: `apps/web/src/api/hooks/usePersistGame.ts`
- Create: `apps/web/src/api/hooks/useSettings.ts`
- Create: `apps/web/src/api/hooks/useDeleteAccount.ts`
- Test: `apps/web/src/api/hooks/hooks.test.tsx`

**Interfaces:**
- Consumes: `apiClient` (real) from `@/api/apiClient`; `ApiClient` type from `@/api/apiClient.types`; `queryClient` from `@/app/lib/queryClient`; the testkit render helper `makeApiWrapper` from `@/api/testing/withApi`; canonical types/view-models from `@/app/types/shared`.
- Produces:
  - `queryKeys.ts`: `export const qk` factory with stable heads per §5.12: `qk.profile(uid)=['profile',uid]`, `qk.games(uid)=['games',uid]`, `qk.analysis(gameId)=['analysis',gameId]`, `qk.concepts()=['concepts']`, `qk.curriculum(uid)=['curriculum',uid]`, `qk.cards(uid)=['cards',uid]`, `qk.review(uid)=['review',uid]`, `qk.lesson(conceptId,level)=['lesson',conceptId,level]`, `qk.session(uid,mode)=['session',uid,mode]`, `qk.puzzles(conceptId,ratingBand,nonce)=['puzzles',conceptId,ratingBand,nonce]`.
  - `ApiClientProvider.tsx`: `export const ApiClientProvider` (context, defaults to the real `apiClient`) + `export function useApi(): ApiClient` **and `export const useApiClient = useApi`** (alias — resolves the stress finding that WS12/WS13 import `useApiClient`; canonical name is `useApi`, the alias keeps both call sites resolving). This is the injection seam: tests wrap via `makeApiWrapper()`.
  - `analytics.ts`: `export function logEvent(name: string, payload?: Record<string, unknown>): void` (REM-E3) — fire-and-forget call to the `opsLogEvent` callable via `callable` transport; swallows errors (telemetry must never break the UI). Page plans + the engine seam call it.
  - One hook per file (`useProfile`, `useConcepts`, `useCurriculum`, `useConceptCards`, `useAnalysis`, `usePuzzles`, `useSession`, `useReviewQueue`, `useLesson`, `useStreamLesson`, `useGradeMove`, `usePersistGame`, `useUpdateSettings` (in `useSettings.ts`), `useDeleteAccount`) with the §5.12 staleTime + invalidation wiring. WS11/12/13 consume these.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/api/hooks/hooks.test.tsx
import { describe, it, expect } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { makeApiWrapper } from '@/api/testing/withApi';
import { makeFakeApiClient, fixtureProfile } from '@chessiant/testkit';
import { useProfile } from './useProfile';
import { qk } from '@/api/queryKeys';
import { useApi, useApiClient } from '@/api/ApiClientProvider';

describe('query hooks', () => {
  it('queryKeys are stable arrays (§5.12)', () => {
    expect(qk.profile('u1')).toEqual(['profile', 'u1']);
    expect(qk.analysis('g1')).toEqual(['analysis', 'g1']);
    expect(qk.puzzles('fork', '1000-1199', 'nonce1')).toEqual(['puzzles', 'fork', '1000-1199', 'nonce1']);
  });

  it('useApi and useApiClient are the same hook (alias)', () => {
    expect(useApiClient).toBe(useApi);
  });

  it('useProfile fetches via the injected ApiClient', async () => {
    const { result } = renderHook(() => useProfile('u1'), { wrapper: makeApiWrapper(makeFakeApiClient()) });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual(fixtureProfile);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/api/hooks/hooks.test.tsx`
Expected: FAIL — `queryKeys`/`ApiClientProvider`/`useProfile` do not exist.

- [ ] **Step 3: Write minimal implementation**

`queryKeys.ts` — the `qk` factory above. `ApiClientProvider.tsx`:

```tsx
import { createContext, useContext } from 'react';
import { apiClient } from '@/api/apiClient';
import type { ApiClient } from '@/api/apiClient.types';
const Ctx = createContext<ApiClient>(apiClient);
export function ApiClientProvider({ value, children }: { value?: ApiClient; children: React.ReactNode }) {
  return <Ctx.Provider value={value ?? apiClient}>{children}</Ctx.Provider>;
}
export function useApi(): ApiClient { return useContext(Ctx); }
export const useApiClient = useApi; // alias for WS12/WS13 import sites (stress finding)
```

`analytics.ts`:

```ts
import { callable } from '@/api/firebaseClient';
const logEventCallable = callable<{ name: string; payload?: Record<string, unknown>; at: string }, void>('opsLogEvent');
export function logEvent(name: string, payload?: Record<string, unknown>): void {
  void logEventCallable({ name, payload, at: new Date().toISOString() }).catch(() => {}); // never throw on telemetry (REM-E3)
}
```

Hooks (queries) use `useApi()` + `useQuery({ queryKey: qk.X(...), queryFn: () => api.X(...), staleTime })` with §5.12 staleTimes: `useProfile` 60s; `useConcepts` 24h; `useCurriculum` 5min; `useConceptCards` 60s; `useReviewQueue` 60s; `useLesson` `Infinity`; `useSession` 0; `usePuzzles` 0 (key carries `sessionNonce`). `useAnalysis(gameId)` uses `refetchInterval: (q) => { const s = q.state.data?.status; return s === 'complete' || s === 'failed' ? false : 3000; }` and `staleTime: Infinity` once complete (DEC-E polling). Mutations: `usePersistGame` → on success `invalidateQueries(qk.games(uid))` + `qk.profile(uid)`; `useGradeMove` → on settle reconcile `qk.cards(uid)`, `qk.profile(uid)`, `qk.curriculum(uid)` from the server `cardState` (canonical `ConceptCard`, REM-C6) / `mastered` (NEVER optimistic mastery — DEC-D/§5.13); `useUpdateSettings` (in `useSettings.ts`) → calls `api.updateSettings(patch)` (sends `{settings:patch}` per Task 6) with optimistic patch of the settings slice in `qk.profile(uid)` and `onError` rollback snapshot (the ONLY optimistic write, DEC-P); `useDeleteAccount` → `api.deleteAccount({ confirm: 'DELETE' })`. `useStreamLesson` wraps `api.streamLesson(req, handlers)` and on the `onError` frame calls `api.getLesson(req)` as fallback (DEC-R), writing the final `Lesson` into `qk.lesson(conceptId, level)` (with the REM-C7 string `level`).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/api/hooks/hooks.test.tsx` then `pnpm --filter web typecheck`
Expected: PASS (3 tests); typecheck clean.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/api/queryKeys.ts apps/web/src/api/ApiClientProvider.tsx apps/web/src/api/analytics.ts apps/web/src/api/hooks
git commit -m "feat(web): query-key factory + ApiClient provider seam + analytics util + query/mutation hooks"
```

---

### Task 10: View-model mappers (pure) + CurriculumNode→CurriculumItem adapter

**Files:**
- Create: `apps/web/src/app/viewmodels/weakness.ts`
- Create: `apps/web/src/app/viewmodels/curriculum.ts`
- Create: `apps/web/src/app/viewmodels/moveList.ts`
- Test: `apps/web/src/app/viewmodels/weakness.test.ts`
- Test: `apps/web/src/app/viewmodels/curriculum.test.ts`
- Test: `apps/web/src/app/viewmodels/moveList.test.ts`

**Interfaces:**
- Consumes: `PlayerProfile`, `ConceptStrength`, `Concept`, `ConceptCard`, `GameAnalysis`, `AnalyzedMove`, `CurriculumItem`, `CurriculumNode`, `WeaknessReportRow` from `@/app/types/shared`; `MoveListItemVM`.
- Produces (pure functions; deterministic):
  - `toWeaknessRows(profile: PlayerProfile, concepts: Concept[]): WeaknessReportRow[]` — sorts `conceptStrengths` by descending `weaknessScore`, **excludes the `'unclassified'` sentinel** (DEC-G), joins `Concept.name`/`category`.
  - `curriculumNodesToItems(nodes: CurriculumNode[], concepts: Concept[], profile: PlayerProfile): CurriculumItem[]` — the **ApiClient adapter** (consumed by Task 7's `getCurriculum`): maps each `CurriculumNode` `{conceptId,name,category,prerequisiteIds,state,qualifyingCount}` → `CurriculumItem` `{concept, status, weaknessScore, dueCount, prerequisitesMet}` with `state→status` (`'locked'→'locked'`, `'available'→'not_started'`, `'learning'→'learning'`, `'reviewing'→'learning'`, `'mastered'→'liberated'`), `concept` joined from `concepts`, `weaknessScore` from `profile.conceptStrengths[id]?.weaknessScore ?? null` (excludes `'unclassified'`), `prerequisitesMet` from whether every `prerequisiteIds` node is mastered. Resolves the stress finding that the wire `{nodes}` shape is incompatible with the frontend `CurriculumItem[]`.
  - `toCurriculumItems(cards: ConceptCard[], concepts: Concept[], profile: PlayerProfile): CurriculumItem[]` — the **purely client-derived** variant (used where the galaxy map is built from cards rather than the server curriculum): `status` (`locked` if prereqs unmet, `liberated` if `card.mastered`, `learning` if a card exists, else `not_started`), `weaknessScore` (null if no data; excludes `'unclassified'`), `dueCount`, `prerequisitesMet`.
  - `toMoveListItems(analysis: GameAnalysis): MoveListItemVM[]` — maps `AnalyzedMove[]` to `{ ply, san, uci, fenAfter, classification }`. **SAN source:** the canonical persisted `AnalyzedMove` does NOT carry `san`/`uci`/`fenAfter` (stress finding); derive them with `chess.js` from `fenBefore`+`playedUci` (build a `Chess(m.fenBefore)`, play `m.playedUci`, read `move.san` and `chess.fen()` for `fenAfter`; `uci = m.playedUci`). Reconcile `GameAnalysis.analyzedAt` (canonical) — never read a non-existent `createdAt`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/viewmodels/weakness.test.ts
import { describe, it, expect } from 'vitest';
import { toWeaknessRows } from './weakness';
import type { PlayerProfile, Concept } from '@/app/types/shared';

const concepts = [
  { conceptId: 'fork', name: 'Knight forks', category: 'tactic', active: true, lichessThemes: ['fork'] },
  { conceptId: 'backRankMate', name: 'Back-rank mates', category: 'tactic', active: true, lichessThemes: ['backRankMate'] },
  { conceptId: 'unclassified', name: 'Unclassified', category: 'tactic', active: false, lichessThemes: [] },
] as unknown as Concept[];

const profile = {
  estimatedRating: 1100,
  rating: { gamesRated: 5 },
  conceptStrengths: {
    fork: { conceptId: 'fork', weaknessScore: 0.2, sampleCount: 10, sources: { games: 8, drills: 2 } },
    backRankMate: { conceptId: 'backRankMate', weaknessScore: 0.7, sampleCount: 9, sources: { games: 7, drills: 2 } },
    unclassified: { conceptId: 'unclassified', weaknessScore: 0.9, sampleCount: 3, sources: { games: 3, drills: 0 } },
  },
} as unknown as PlayerProfile;

describe('toWeaknessRows (DEC-G)', () => {
  it('sorts by descending weakness and excludes the unclassified sentinel', () => {
    const rows = toWeaknessRows(profile, concepts);
    expect(rows.map(r => r.conceptId)).toEqual(['backRankMate', 'fork']);
    expect(rows.find(r => r.conceptId === 'unclassified')).toBeUndefined();
    expect(rows[0]!.name).toBe('Back-rank mates');
  });
});
```

```ts
// apps/web/src/app/viewmodels/curriculum.test.ts
import { describe, it, expect } from 'vitest';
import { curriculumNodesToItems } from './curriculum';
import type { CurriculumNode, Concept, PlayerProfile } from '@/app/types/shared';

const concepts = [
  { conceptId: 'hangingPiece', name: 'Hanging pieces', category: 'tactic', active: true, lichessThemes: ['hangingPiece'] },
  { conceptId: 'fork', name: 'Knight forks', category: 'tactic', active: true, lichessThemes: ['fork'] },
] as unknown as Concept[];

const profile = {
  conceptStrengths: { fork: { conceptId: 'fork', weaknessScore: 0.6, sampleCount: 4, sources: { games: 4, drills: 0 } } },
} as unknown as PlayerProfile;

const nodes: CurriculumNode[] = [
  { conceptId: 'hangingPiece', name: 'Hanging pieces', category: 'tactic', prerequisiteIds: [], state: 'mastered', qualifyingCount: 3 } as any,
  { conceptId: 'fork', name: 'Knight forks', category: 'tactic', prerequisiteIds: ['hangingPiece'], state: 'reviewing', qualifyingCount: 1 } as any,
];

describe('curriculumNodesToItems (ApiClient adapter)', () => {
  it('maps state->status, joins concept, and computes prerequisitesMet', () => {
    const items = curriculumNodesToItems(nodes, concepts, profile);
    const fork = items.find(i => i.concept.conceptId === 'fork')!;
    expect(fork.status).toBe('learning');          // 'reviewing' -> 'learning'
    expect(fork.prerequisitesMet).toBe(true);      // hangingPiece is mastered
    expect(fork.weaknessScore).toBeCloseTo(0.6);
    const hp = items.find(i => i.concept.conceptId === 'hangingPiece')!;
    expect(hp.status).toBe('liberated');           // 'mastered' -> 'liberated'
    expect(hp.weaknessScore).toBeNull();           // no strength entry
  });
});
```

```ts
// apps/web/src/app/viewmodels/moveList.test.ts
import { describe, it, expect } from 'vitest';
import { toMoveListItems } from './moveList';
import type { GameAnalysis } from '@/app/types/shared';

// AnalyzedMove carries fenBefore + playedUci + classification; SAN is derived via chess.js.
const analysis = {
  moves: [
    { ply: 1, fenBefore: 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', playedUci: 'e2e4', classification: 'best' },
    { ply: 2, fenBefore: 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1', playedUci: 'd8h4', classification: 'blunder' },
  ],
} as unknown as GameAnalysis;

describe('toMoveListItems', () => {
  it('derives SAN from fenBefore+playedUci and preserves classification', () => {
    const vm = toMoveListItems(analysis);
    expect(vm).toHaveLength(2);
    expect(vm[0]).toMatchObject({ ply: 1, san: 'e4', uci: 'e2e4', classification: 'best' });
    expect(vm[1]).toMatchObject({ ply: 2, san: 'Qh4', uci: 'd8h4', classification: 'blunder' });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/viewmodels`
Expected: FAIL — mapper files do not exist.

- [ ] **Step 3: Write minimal implementation**

Implement the mappers per the Produces block. In `toWeaknessRows`: `Object.values(profile.conceptStrengths).filter(s => s.conceptId !== 'unclassified').sort((a,b) => b.weaknessScore - a.weaknessScore)`, join concept names via a `Map`. In `curriculum.ts`: implement BOTH `curriculumNodesToItems` (the wire adapter, with the explicit `state→status` table and `prerequisitesMet` derived from a mastered-node set) AND `toCurriculumItems` (client-card-derived). In `toMoveListItems`: `analysis.moves.map(m => { const c = new Chess(m.fenBefore); const mv = c.move({ from: m.playedUci.slice(0,2), to: m.playedUci.slice(2,4), promotion: m.playedUci[4] }); return { ply: m.ply, san: mv.san, uci: m.playedUci, fenAfter: c.fen(), classification: m.classification }; })`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/viewmodels`
Expected: PASS (all cases).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/viewmodels
git commit -m "feat(web): pure view-model mappers (weakness/curriculum adapter/moveList SAN-derive)"
```

---

### Task 11: fenUtils — winPct (DEC-I) + eval-bar math + UCI helpers

**Files:**
- Create: `apps/web/src/app/lib/fenUtils.ts`
- Test: `apps/web/src/app/lib/fenUtils.test.ts`

**Interfaces:**
- Consumes: `chess.js` (`Chess`, `Move`).
- Produces: `winPctFromCp(cp: number): number` (Lichess win% formula, `[0,100]`); `winPctFromMate(mate: number): number` (`mate>0→100`, `mate<0→0`, DEC-I); `evalBarFraction(args: { cp: number | null; mate: number | null }): number` (`[0,1]` for white; mate→1/0, DEC-I); `toUci(move: { from: string; to: string; promotion?: string }): string`; `sideToMoveFromFen(fen: string): 'w' | 'b'`; `legalTargets(fen: string, square: string): string[]`.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/lib/fenUtils.test.ts
import { describe, it, expect } from 'vitest';
import { winPctFromCp, winPctFromMate, evalBarFraction, toUci, sideToMoveFromFen, legalTargets } from './fenUtils';

describe('fenUtils', () => {
  it('winPctFromCp is 50 at cp 0 and monotonic', () => {
    expect(winPctFromCp(0)).toBeCloseTo(50, 1);
    expect(winPctFromCp(300)).toBeGreaterThan(winPctFromCp(100));
    expect(winPctFromCp(-300)).toBeLessThan(50);
  });
  it('winPctFromMate is 100 / 0 (DEC-I)', () => {
    expect(winPctFromMate(3)).toBe(100);
    expect(winPctFromMate(-2)).toBe(0);
  });
  it('evalBarFraction maps mate to a full/empty bar (DEC-I)', () => {
    expect(evalBarFraction({ cp: null, mate: 4 })).toBe(1);
    expect(evalBarFraction({ cp: null, mate: -1 })).toBe(0);
    expect(evalBarFraction({ cp: 0, mate: null })).toBeCloseTo(0.5, 1);
  });
  it('toUci and sideToMoveFromFen', () => {
    expect(toUci({ from: 'e7', to: 'e8', promotion: 'q' })).toBe('e7e8q');
    expect(sideToMoveFromFen('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1')).toBe('w');
  });
  it('legalTargets returns reachable squares from a square', () => {
    const t = legalTargets('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1', 'e2');
    expect(t).toEqual(expect.arrayContaining(['e3', 'e4']));
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/lib/fenUtils.test.ts`
Expected: FAIL — `./fenUtils` does not exist.

- [ ] **Step 3: Write minimal implementation**

Per PRD §5.7/§5.8 + DEC-I. Win% from cp uses the Lichess logistic: `winPctFromCp(cp) = 50 + 50 * (2 / (1 + Math.exp(-0.00368208 * cp)) - 1)` clamped to `[0,100]`. `winPctFromMate(mate) = mate > 0 ? 100 : 0`. `evalBarFraction({cp,mate})`: if `mate != null` → `mate > 0 ? 1 : 0`; else `winPctFromCp(cp ?? 0) / 100`. `toUci` concatenates `from+to+(promotion ?? '')`. `sideToMoveFromFen` splits FEN field 2. `legalTargets` builds a `Chess(fen)` and returns `chess.moves({ square, verbose: true }).map(m => m.to)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/lib/fenUtils.test.ts`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/lib/fenUtils.ts
git commit -m "feat(web): fenUtils winPct (DEC-I) + eval-bar + uci helpers"
```

---

### Task 12: Villain roster binding + portrait join (§5.4.5)

**Files:**
- Create: `apps/web/src/app/lib/villains.ts`
- Test: `apps/web/src/app/lib/villains.test.ts`

> **Ownership reconciliation (coverage finding "villainForElo / Villain roster"):** the cross-cutting `villainForElo(elo): Villain` band map and the `Villain` type live in **`@chessiant/shared`** (WS01) so WS11/WS13 import them from there. WS05 does NOT redefine the roster data or the band boundaries. WS05 owns only the **placeholder portrait SVG components** (Task 18, behind `assets/characters/manifest.ts`, REM-G3) and this thin binding that joins each shared `Villain` to its portrait component.

**Interfaces:**
- Consumes: `villainForElo`, `Villain` from `@chessiant/shared`; villain portrait components from `@/ui/characters/villains/*` (Task 18) via the `assets/characters/manifest.ts` map (Task 18 builds the SVGs + manifest).
- Produces: `export interface VillainView extends Villain { portrait: React.ComponentType<{ size?: number }>; }` and `export function villainViewForElo(elo: number): VillainView` — calls the shared `villainForElo(elo)` and attaches the portrait component from the manifest by villain `id`. Consumed by `PlaySetupScreen`/`PlayScreen` (WS11) and the `Avatar` component (Task 18).

> **Sequencing note:** the `portrait` field references the villain SVG components + manifest from Task 18. Sequence Task 18 before Task 12's final green (or stub the manifest's six portraits as `() => null` in Task 18's scope first). The band mapping is owned by `@chessiant/shared` and is fully testable without rendering the portrait; the test below asserts the shared mapping passthrough + portrait attachment.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/lib/villains.test.ts
import { describe, it, expect } from 'vitest';
import { villainViewForElo } from './villains';
import { villainForElo } from '@chessiant/shared';

describe('villainViewForElo (§5.4.5) binds shared roster to portraits', () => {
  it('delegates the band map to @chessiant/shared villainForElo', () => {
    for (const elo of [650, 800, 1000, 1200, 1500, 1800]) {
      const view = villainViewForElo(elo);
      const shared = villainForElo(elo);
      expect(view.id).toBe(shared.id);
      expect(view.name).toBe(shared.name);
      expect(view.menace).toBe(shared.menace);
    }
  });
  it('attaches a portrait component for the matched villain', () => {
    const view = villainViewForElo(650);
    expect(typeof view.portrait).toBe('function');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/lib/villains.test.ts`
Expected: FAIL — `./villains` does not exist.

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/app/lib/villains.ts
import { villainForElo, type Villain } from '@chessiant/shared';
import { VILLAIN_PORTRAITS } from '@/assets/characters/manifest'; // Task 18: id -> SVG component
import type { ComponentType } from 'react';

export interface VillainView extends Villain { portrait: ComponentType<{ size?: number }>; }

export function villainViewForElo(elo: number): VillainView {
  const v = villainForElo(elo);
  const portrait = VILLAIN_PORTRAITS[v.id] ?? VILLAIN_PORTRAITS.gloop;
  return { ...v, portrait };
}
```

(The band boundaries — `<700` Gloop menace 1, `700–899` Zib 2, `900–1099` Kraxx 3, `1100–1319` Vexa 4, `1320–1699` Mordak 5, `≥1700` Overlord Xarr'Voth 6, inclusive-low/exclusive-high — are encoded ONCE in `@chessiant/shared`'s `villainForElo`; WS05 must NOT re-encode them. If the shared roster is missing, STOP and request it in WS01 per the coverage finding.)

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/lib/villains.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/lib/villains.ts
git commit -m "feat(web): bind @chessiant/shared villain roster to placeholder portraits"
```

---

### Task 13: Engine client integration (consume `@chessiant/engine` browser entry) — store wiring + analytics

**Files:**
- Create: `apps/web/src/app/lib/engineClient.ts`
- Test: `apps/web/src/app/lib/engineClient.test.ts`

> **REM-D2 (authoritative):** the chess-api.com adapter, the single-threaded stockfish.js WASM Web-Worker adapter, the client failover facade, AND the deterministic blunder injection (DEC-L) ALL live in `@chessiant/engine` (WS04) and are imported via its **browser default entry**. WS05 does NOT build `moveProvider.ts`, `chessApiAdapter.ts`, `stockfishWorker.ts`, `blunderInjection.ts`, or `moveProviderClient.ts` (those were removed from this plan). WS05 owns ONLY this thin wrapper that (a) exposes the engine's `getMove`/`analyze` to the Play loop, (b) mirrors the active provider + worker lifecycle into the Zustand `EngineSlice`, and (c) emits the client-origin `engine_call`/`engine_failover`/`engine_error` analytics events (REM-E3). The `MoveProvider`/`GetMoveOpts`/`MoveResult`/`AnalyzeOpts`/`AnalyzeResult` types come from `@chessiant/engine` (re-exported through `@chessiant/shared`'s `contracts.ts`).

**Interfaces:**
- Consumes: `createBrowserMoveProvider` (the failover facade factory) + the `MoveProvider`/`GetMoveOpts`/`MoveResult` types from `@chessiant/engine`; `useStore` (`setActiveProvider`/`setWorkerState`) from `@/state/store`; `logEvent` from `@/api/analytics`.
- Produces: `export const engineClient: MoveProvider` — wraps `createBrowserMoveProvider()` so that `getMove(fen, opts)` reflects the engine's chosen provider into `setActiveProvider(...)` and emits `engine_call`/`engine_failover`/`engine_error`; `analyze` delegates to the engine; `capabilities()` delegates. The engine's own internal failover + blunder injection (DEC-L) are NOT re-implemented here.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/lib/engineClient.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';
import type { MoveResult } from '@chessiant/engine';

const getMove = vi.fn();
const analyze = vi.fn();
const onProvider = vi.fn(); // engine notifies which provider it used via the opts hook

const setActiveProvider = vi.fn();
const setWorkerState = vi.fn();
const logEvent = vi.fn();

// The browser engine facade is owned by @chessiant/engine (REM-D2). We mock it here.
vi.mock('@chessiant/engine', () => ({
  createBrowserMoveProvider: () => ({
    getMove, analyze,
    capabilities: () => ({ supportsElo: true, supportsMultiPv: true, maxDepth: 18 }),
  }),
}));
vi.mock('@/state/store', () => ({ useStore: { getState: () => ({ setActiveProvider, setWorkerState }) } }));
vi.mock('@/api/analytics', () => ({ logEvent }));

const FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';
beforeEach(() => { getMove.mockReset(); setActiveProvider.mockReset(); logEvent.mockReset(); });

describe('engineClient (REM-D2 — consumes @chessiant/engine)', () => {
  it('returns the engine move and reflects the active provider + emits engine_call', async () => {
    getMove.mockResolvedValueOnce({ uci: 'e2e4', provider: 'chess-api' } as MoveResult);
    const { engineClient } = await import('./engineClient');
    const r = await engineClient.getMove(FEN, { targetElo: 1500, gameId: 'G', ply: 1 });
    expect(r.uci).toBe('e2e4');
    expect(setActiveProvider).toHaveBeenCalledWith('chess-api');
    expect(logEvent).toHaveBeenCalledWith('engine_call', expect.objectContaining({ provider: 'chess-api' }));
  });
  it('emits engine_failover when the engine reports the wasm fallback', async () => {
    getMove.mockResolvedValueOnce({ uci: 'd2d4', provider: 'wasm', failedOver: true } as MoveResult);
    const { engineClient } = await import('./engineClient');
    await engineClient.getMove(FEN, { targetElo: 1500, gameId: 'G', ply: 1 });
    expect(setActiveProvider).toHaveBeenLastCalledWith('wasm');
    expect(logEvent).toHaveBeenCalledWith('engine_failover', expect.objectContaining({ provider: 'wasm' }));
  });
  it('emits engine_error and rethrows when the engine throws', async () => {
    getMove.mockRejectedValueOnce(new Error('both providers down'));
    const { engineClient } = await import('./engineClient');
    await expect(engineClient.getMove(FEN, { targetElo: 1500, gameId: 'G', ply: 1 })).rejects.toThrow();
    expect(logEvent).toHaveBeenCalledWith('engine_error', expect.any(Object));
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/lib/engineClient.test.ts`
Expected: FAIL — `./engineClient` does not exist.

- [ ] **Step 3: Write minimal implementation**

```ts
// apps/web/src/app/lib/engineClient.ts
import { createBrowserMoveProvider, type MoveProvider, type GetMoveOpts, type MoveResult } from '@chessiant/engine';
import { useStore } from '@/state/store';
import { logEvent } from '@/api/analytics';

const inner = createBrowserMoveProvider(); // chess-api default + wasm failover + DEC-L injection, all WS04-owned

export const engineClient: MoveProvider = {
  async getMove(fen: string, opts: GetMoveOpts): Promise<MoveResult> {
    const { setActiveProvider } = useStore.getState();
    try {
      const r = await inner.getMove(fen, opts);
      setActiveProvider(r.provider); // 'chess-api' | 'wasm'
      logEvent('engine_call', { provider: r.provider, targetElo: opts.targetElo });
      if (r.failedOver) logEvent('engine_failover', { provider: r.provider });
      return r;
    } catch (e) {
      logEvent('engine_error', { message: (e as Error).message });
      throw e;
    }
  },
  analyze: (fen, opts) => inner.analyze(fen, opts),
  capabilities: () => inner.capabilities(),
};
```

(The WASM worker lifecycle — handshake, `setWorkerState('ready'|'error')` — is owned by `@chessiant/engine`; if WS04 exposes a lifecycle callback, wire it to `useStore.getState().setWorkerState`. Do NOT instantiate a `Worker` or import `stockfish` here, REM-D2/G2.)

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/lib/engineClient.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/lib/engineClient.ts
git commit -m "feat(web): engineClient consuming @chessiant/engine browser entry + store/analytics wiring (REM-D2)"
```

---

### Task 14: Motion variants + core primitives (Button, IconButton, Card, Pill)

**Files:**
- Create: `apps/web/src/app/lib/motionVariants.ts`
- Create: `apps/web/src/ui/primitives/Button.tsx`
- Create: `apps/web/src/ui/primitives/IconButton.tsx`
- Create: `apps/web/src/ui/primitives/Card.tsx`
- Create: `apps/web/src/ui/primitives/Pill.tsx`
- Test: `apps/web/src/ui/primitives/Button.test.tsx`
- Test: `apps/web/src/ui/primitives/primitives.test.tsx`

> **Phase 5b begins here** (REM-F4): Tasks 14–19 are the `src/ui` component library and can be executed by a second agent in parallel once Tasks 1–3, 11, 12 are green. (Renumbered from the prior draft's Task 15 — the engine is now consumed in a single Task 13, freeing one slot.)

**Interfaces:**
- Consumes: `motion`, `useReducedMotion` from `motion/react`; `lucide-react` icons; `useStore` (`reducedMotionOverride`).
- Produces:
  - `motionVariants.ts`: `export function useMotionVariants()` returning full vs reduced variant sets per §5.4.6.
  - `Button` (props `variant:'primary'|'secondary'|'ghost'|'danger'`, `size:'sm'|'md'|'lg'`, `loading`, `disabled`, `iconLeft?`, `fullWidth?`); `IconButton` (`icon`, `label`(aria-required), `size`, `variant`); `Card` (`as?`, `padding`, `glow?`); `Pill`/`Tab` (`active`, `count?`). States per §5.6.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/ui/primitives/Button.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Button } from './Button';

describe('Button (§5.6)', () => {
  it('renders label and fires onClick', async () => {
    const onClick = vi.fn();
    render(<Button variant="primary" onClick={onClick}>Begin battle</Button>);
    await userEvent.click(screen.getByRole('button', { name: 'Begin battle' }));
    expect(onClick).toHaveBeenCalledOnce();
  });
  it('loading disables interaction and sets aria-busy', async () => {
    const onClick = vi.fn();
    render(<Button variant="primary" loading onClick={onClick}>Save</Button>);
    const btn = screen.getByRole('button');
    expect(btn).toBeDisabled();
    expect(btn).toHaveAttribute('aria-busy', 'true');
    await userEvent.click(btn);
    expect(onClick).not.toHaveBeenCalled();
  });
  it('disabled prevents click', async () => {
    const onClick = vi.fn();
    render(<Button variant="secondary" disabled onClick={onClick}>X</Button>);
    await userEvent.click(screen.getByRole('button'));
    expect(onClick).not.toHaveBeenCalled();
  });
});
```

```tsx
// apps/web/src/ui/primitives/primitives.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { IconButton } from './IconButton';
import { Card } from './Card';
import { Pill } from './Pill';
import { Star } from 'lucide-react';

describe('primitives', () => {
  it('IconButton requires and applies an aria-label', () => {
    render(<IconButton icon={<Star />} label="Favorite" />);
    expect(screen.getByRole('button', { name: 'Favorite' })).toBeInTheDocument();
  });
  it('Card renders children and applies glow when requested', () => {
    render(<Card glow><p>hi</p></Card>);
    expect(screen.getByText('hi')).toBeInTheDocument();
  });
  it('Pill exposes active state and a count', () => {
    render(<Pill active count={3}>Train</Pill>);
    expect(screen.getByText('Train')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/ui/primitives/Button.test.tsx src/ui/primitives/primitives.test.tsx`
Expected: FAIL — primitive files do not exist.

- [ ] **Step 3: Write minimal implementation**

`motionVariants.ts` — `useMotionVariants()` reads `useReducedMotion()` and `useStore(s => s.reducedMotionOverride)`; returns the §5.4.6 variant table (full: page warp spring `{type:'spring',stiffness:260,damping:24}`, piece pop, nova bounce-in, button squash `scale .96`, progress-ring `pathLength` tween; reduced: opacity fades / instant).

`Button.tsx` — Tailwind utility classes mapped from `variant` (primary = `bg-mint text-ink` + press-shadow; secondary = ghost-bordered; ghost = transparent; danger = `bg-danger`) and `size`. When `loading`: `disabled` + `aria-busy="true"` + spinner replaces label. `disabled` → 50% opacity, no shadow, `pointer-events-none`. Chunky press via `--press-shadow` compressing on `:active` (`active:translate-y-[2px]`). Wrap in `motion.button` using `buttonPress`.

`IconButton.tsx` — same press anim; requires `label`; applies `aria-label={label}`. `Card.tsx` — rounded `--radius-card`, `--shadow-soft`; `glow` adds `--shadow-cosmic`; `as` polymorphic; `padding` scale. `Pill.tsx` — active = mint fill + ink; inactive = ghost; optional `count` badge.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/ui/primitives/Button.test.tsx src/ui/primitives/primitives.test.tsx`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/lib/motionVariants.ts apps/web/src/ui/primitives/Button.tsx apps/web/src/ui/primitives/IconButton.tsx apps/web/src/ui/primitives/Card.tsx apps/web/src/ui/primitives/Pill.tsx
git commit -m "feat(web): motion variants + Button/IconButton/Card/Pill primitives"
```

---

### Task 15: Form & overlay primitives (Toggle, Slider, Modal, BottomSheet, Tooltip, Toast/ToastProvider)

**Files:**
- Create: `apps/web/src/ui/primitives/Toggle.tsx`
- Create: `apps/web/src/ui/primitives/Slider.tsx`
- Create: `apps/web/src/ui/primitives/Modal.tsx`
- Create: `apps/web/src/ui/primitives/BottomSheet.tsx`
- Create: `apps/web/src/ui/primitives/Tooltip.tsx`
- Create: `apps/web/src/ui/primitives/Toast.tsx`
- Create: `apps/web/src/ui/primitives/ToastProvider.tsx`
- Test: `apps/web/src/ui/primitives/overlays.test.tsx`

**Interfaces:**
- Consumes: `useStore` (`toasts`, `pushToast`, `dismissToast`) from `@/state/store`; `motion`, `AnimatePresence` from `motion/react`.
- Produces: `Toggle` (`checked`, `onChange`, `label`; `role="switch"`), `Slider` (`min`,`max`,`step`,`value`,`onChange`,`marks?`,`renderThumb?`; keyboard arrows), `Modal` (`open`,`onClose`,`title`,`dismissible`; focus-trapped, `aria-modal`), `BottomSheet` (`open`,`onClose`,`snapPoints?`), `Tooltip` (`content`,`side`), `Toast` + `ToastProvider` (renders the Zustand toast queue; auto-dismiss).

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/ui/primitives/overlays.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Toggle } from './Toggle';
import { Slider } from './Slider';
import { Modal } from './Modal';

describe('overlays + form primitives', () => {
  it('Toggle is a switch and toggles on click', async () => {
    const onChange = vi.fn();
    render(<Toggle checked={false} onChange={onChange} label="Sound" />);
    const sw = screen.getByRole('switch', { name: 'Sound' });
    expect(sw).toHaveAttribute('aria-checked', 'false');
    await userEvent.click(sw);
    expect(onChange).toHaveBeenCalledWith(true);
  });
  it('Slider supports keyboard arrow increment', async () => {
    const onChange = vi.fn();
    render(<Slider min={400} max={2400} step={50} value={1000} onChange={onChange} />);
    const slider = screen.getByRole('slider');
    slider.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(onChange).toHaveBeenCalledWith(1050);
  });
  it('Modal is focus-trapped, aria-modal, and closes on Escape when dismissible', async () => {
    const onClose = vi.fn();
    render(<Modal open title="Confirm" dismissible onClose={onClose}><button>inside</button></Modal>);
    expect(screen.getByRole('dialog')).toHaveAttribute('aria-modal', 'true');
    await userEvent.keyboard('{Escape}');
    expect(onClose).toHaveBeenCalledOnce();
  });
  it('Modal does not render when closed', () => {
    render(<Modal open={false} title="X" onClose={() => {}}>hi</Modal>);
    expect(screen.queryByRole('dialog')).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/ui/primitives/overlays.test.tsx`
Expected: FAIL — overlay/form files do not exist.

- [ ] **Step 3: Write minimal implementation**

`Toggle` — `role="switch"` + `aria-checked` + `aria-label={label}`; mint track when on; calls `onChange(!checked)`. `Slider` — `role="slider"` with `aria-valuemin/max/now`; ArrowRight/Up → `+step` clamped, ArrowLeft/Down → `-step`; optional `marks`, `renderThumb` (Play setup villain portrait). `Modal` — portal; returns `null` when `!open`; `role="dialog" aria-modal="true" aria-label={title}`; focus-trap (focus first focusable on open, restore on close); Escape calls `onClose` when `dismissible`; backdrop blur; warp-in via `motionVariants.page`. `BottomSheet` — mobile sheet with drag handle, same a11y as Modal. `Tooltip` — hover/focus popover (`side`); never sole info carrier. `Toast` — single toast view (kind color + optional action). `ToastProvider` — subscribes `useStore(s => s.toasts)`, renders an `AnimatePresence` stack, auto-dismiss each via `dismissToast(id)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/ui/primitives/overlays.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/ui/primitives/Toggle.tsx apps/web/src/ui/primitives/Slider.tsx apps/web/src/ui/primitives/Modal.tsx apps/web/src/ui/primitives/BottomSheet.tsx apps/web/src/ui/primitives/Tooltip.tsx apps/web/src/ui/primitives/Toast.tsx apps/web/src/ui/primitives/ToastProvider.tsx
git commit -m "feat(web): Toggle/Slider/Modal/BottomSheet/Tooltip/Toast primitives"
```

---

### Task 16: Display primitives (ProgressBar, ProgressRing, Badge, Chip, Skeleton, EmptyState, ErrorState, StarBurst) + ui barrel

**Files:**
- Create: `apps/web/src/ui/primitives/ProgressBar.tsx`
- Create: `apps/web/src/ui/primitives/ProgressRing.tsx`
- Create: `apps/web/src/ui/primitives/Badge.tsx`
- Create: `apps/web/src/ui/primitives/Chip.tsx`
- Create: `apps/web/src/ui/primitives/Skeleton.tsx`
- Create: `apps/web/src/ui/primitives/EmptyState.tsx`
- Create: `apps/web/src/ui/primitives/ErrorState.tsx`
- Create: `apps/web/src/ui/primitives/StarBurst.tsx`
- Create: `apps/web/src/ui/index.ts`
- Test: `apps/web/src/ui/primitives/display.test.tsx`

> **REM-G5:** the shared `EmptyState`/`ErrorState`/`Skeleton` + the loading/error/empty pattern live HERE in `src/ui`; WS11–13 import them via `@/ui` and MUST NOT invent their own. `ErrorState` consumes `errorCopy` so every page renders the SAME `ErrorCode`→copy mapping (resolves the "error/loading/empty conventions" finding).

**Interfaces:**
- Consumes: `canvas-confetti`; `Nova` from `@/ui/characters/Nova` (Task 17 — for `EmptyState`/`ErrorState`); `errorCopy` + `ApiError` from `@/app/lib/errorCopy` / `@/api/apiClient.types`; `useMotionVariants`.
- Produces: `ProgressBar` (`value 0..1`, `tone`), `ProgressRing` (`value 0..1`, `size`, `label?`; animated `pathLength`), `Badge` (`tone`, `icon?`, `label`), `Chip`/`ConceptChip` (`concept`, `tone`, `onClick?`), `Skeleton` (`shape:'text'|'rect'|'board'|'circle'`, `lines?`), `EmptyState` (`nova:NovaMood`, `title`, `body`, `cta?`), `ErrorState` (`error: unknown`, `onRetry?` — renders Nova `oops` + `errorCopy(error)` when `error instanceof ApiError`, else a generic mapped message; NEVER the raw message), `StarBurst` (imperative `fire()`; reduced-motion safe). `ui/index.ts` barrel re-exports the primitives (characters/board/gamify sub-barrels are wired in Task 23).

> **Sequencing note:** `EmptyState`/`ErrorState` import `Nova` (Task 17). Sequence Task 17 before Task 16's final green, or stub `Nova` first in Task 17's scope.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/ui/primitives/display.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { ProgressBar } from './ProgressBar';
import { ProgressRing } from './ProgressRing';
import { Badge } from './Badge';
import { Skeleton } from './Skeleton';
import { ErrorState } from './ErrorState';
import { ApiError } from '@/api/apiClient.types';

describe('display primitives', () => {
  it('ProgressBar exposes progressbar role with value', () => {
    render(<ProgressBar value={0.4} tone="mint" />);
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '40');
  });
  it('ProgressRing clamps value to [0,1] and shows a label', () => {
    render(<ProgressRing value={1.5} size={64} label="3/5" />);
    expect(screen.getByText('3/5')).toBeInTheDocument();
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100');
  });
  it('Badge renders icon+label (color independence §5.4.7)', () => {
    render(<Badge tone="warn" label="Provisional" />);
    expect(screen.getByText('Provisional')).toBeInTheDocument();
  });
  it('Skeleton renders a board shape variant', () => {
    const { container } = render(<Skeleton shape="board" />);
    expect(container.querySelector('[data-skeleton="board"]')).toBeTruthy();
  });
  it('ErrorState maps an ApiError via errorCopy and never shows the raw message', () => {
    render(<ErrorState error={new ApiError('UNAVAILABLE', 503, 'raw-trace-leak')} />);
    expect(screen.getByText(/transmitter|try again/i)).toBeInTheDocument();
    expect(screen.queryByText(/raw-trace-leak/)).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/ui/primitives/display.test.tsx`
Expected: FAIL — display primitive files do not exist.

- [ ] **Step 3: Write minimal implementation**

`ProgressBar` — `role="progressbar"` + `aria-valuemin=0 aria-valuemax=100 aria-valuenow={Math.round(clamp01(value)*100)}`; animated fill width. `ProgressRing` — SVG circle with animated `pathLength`; `aria-valuenow` from clamped value; center `label`. `Badge` — tone color fill + `--ink` text + optional `icon` (icon+label, never color-only). `Chip`/`ConceptChip` — concept name with category color; optional `onClick`. `Skeleton` — shimmer variants; `shape="board"` renders `data-skeleton="board"` static placeholder. `EmptyState` — `<Nova mood={nova}/>` + title/body + optional `cta`. `ErrorState` — `<Nova mood="oops"/>` + `errorCopy(error instanceof ApiError ? error : new ApiError('INTERNAL', 500, ''))` + optional retry button; NEVER renders the raw message. `StarBurst` — `forwardRef`/imperative `fire()` calling `canvas-confetti` star preset; under reduced motion, no-op. `ui/index.ts` re-exports all primitives (characters/board/gamify added as those tasks land; finalized Task 23).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/ui/primitives/display.test.tsx`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/ui/primitives/ProgressBar.tsx apps/web/src/ui/primitives/ProgressRing.tsx apps/web/src/ui/primitives/Badge.tsx apps/web/src/ui/primitives/Chip.tsx apps/web/src/ui/primitives/Skeleton.tsx apps/web/src/ui/primitives/EmptyState.tsx apps/web/src/ui/primitives/ErrorState.tsx apps/web/src/ui/primitives/StarBurst.tsx apps/web/src/ui/index.ts
git commit -m "feat(web): progress/badge/chip/skeleton/empty+error-state/starburst primitives + ui barrel"
```

---

### Task 17: Characters — Nova (moods), villain placeholder portraits, manifest, CoachBubble, Avatar

**Files:**
- Create: `apps/web/src/ui/characters/Nova.tsx`
- Create: `apps/web/src/ui/characters/villains/Gloop.tsx`
- Create: `apps/web/src/ui/characters/villains/Zib.tsx`
- Create: `apps/web/src/ui/characters/villains/Kraxx.tsx`
- Create: `apps/web/src/ui/characters/villains/Vexa.tsx`
- Create: `apps/web/src/ui/characters/villains/Mordak.tsx`
- Create: `apps/web/src/ui/characters/villains/XarrVoth.tsx`
- Create: `apps/web/src/assets/characters/manifest.ts`
- Create: `apps/web/src/ui/characters/CoachBubble.tsx`
- Create: `apps/web/src/ui/characters/index.ts`
- Create: `apps/web/src/ui/primitives/Avatar.tsx`
- Test: `apps/web/src/ui/characters/characters.test.tsx`

> **REM-G3 (authoritative):** WS05 ships **placeholder SVGs** for Nova (8 moods) + the 6-villain roster, kept behind a documented `assets/characters/manifest.ts` so bespoke art can be dropped in later WITHOUT touching consumers. Placeholders must be on-theme and acceptable for the build DoD; bespoke art is post-MVP polish. Invoke the `frontend-design:frontend-design` skill for the placeholder aesthetic. Each character stays behind a stable component API (`Nova` mood/size; villain by id) so art swaps never ripple to consumers.

**Interfaces:**
- Consumes: `react-markdown` + `remark-gfm`; `UserSettings['coachTone']` from `@/app/types/shared`; `NovaMood` from `@/app/types/shared`.
- Produces:
  - `Nova` — `export function Nova(props: { mood?: NovaMood; size?: number })` rendering an inline placeholder SVG per §5.4.5 (mint skin, gold-tipped antennae); `data-mood` for testability. (`NovaMood` is the canonical view-model type from `@/app/types/shared`, Task 3 — NOT redefined here.)
  - Six villain placeholder portrait components `(props: { size?: number })` returning inline SVG.
  - `assets/characters/manifest.ts` — `export const VILLAIN_PORTRAITS: Record<string, ComponentType<{ size?: number }>>` keyed by villain id (`gloop|zib|kraxx|vexa|mordak|xarrVoth`) and `export const NOVA_MOODS: NovaMood[]`; the single documented swap point (REM-G3) consumed by `@/app/lib/villains` (Task 12) and `Avatar`.
  - `CoachBubble` — `props: { tone: UserSettings['coachTone']; streaming?: boolean; children: ReactNode }`; renders markdown via `react-markdown`+`remark-gfm` (NO `dangerouslySetInnerHTML`); speech-tail; `streaming` shows a token caret; tone modulates styling (§5.6).
  - `Avatar`/`Mascot` — `props: { who: 'nova' | string; mood?: NovaMood; size?: number }`; renders Nova moods or a villain portrait via the manifest.
  - `characters/index.ts` sub-barrel re-exporting `Nova`, `CoachBubble`, and the villains.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/ui/characters/characters.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { Nova } from './Nova';
import { CoachBubble } from './CoachBubble';
import { Avatar } from '@/ui/primitives/Avatar';
import { VILLAIN_PORTRAITS } from '@/assets/characters/manifest';

describe('characters', () => {
  it('Nova renders the requested mood', () => {
    const { container } = render(<Nova mood="cheer" size={64} />);
    expect(container.querySelector('[data-mood="cheer"]')).toBeTruthy();
    expect(container.querySelector('svg')).toBeTruthy();
  });
  it('the manifest exposes all six villain ids (REM-G3 swap point)', () => {
    for (const id of ['gloop', 'zib', 'kraxx', 'vexa', 'mordak', 'xarrVoth']) {
      expect(typeof VILLAIN_PORTRAITS[id]).toBe('function');
    }
  });
  it('CoachBubble renders markdown safely (no raw html injection)', () => {
    render(<CoachBubble tone="encouraging">{'**Back-rank** mate'}</CoachBubble>);
    expect(screen.getByText('Back-rank')).toBeInTheDocument();
  });
  it('CoachBubble shows a streaming caret when streaming', () => {
    const { container } = render(<CoachBubble tone="concise" streaming>typing</CoachBubble>);
    expect(container.querySelector('[data-streaming="true"]')).toBeTruthy();
  });
  it('Avatar renders Nova for who="nova" and a villain portrait otherwise', () => {
    const { rerender, container } = render(<Avatar who="nova" mood="wave" />);
    expect(container.querySelector('[data-mood="wave"]')).toBeTruthy();
    rerender(<Avatar who="vexa" />);
    expect(container.querySelector('svg')).toBeTruthy();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/ui/characters/characters.test.tsx`
Expected: FAIL — character files do not exist.

- [ ] **Step 3: Write minimal implementation**

`Nova.tsx` — one inline `<svg data-mood={mood} width={size} height={size}>` per the §5.4.5 design (mint `--primary` skin, big dark eyes, two gold-tipped antennae, bold 3px outlines). Switch mouth/eye/prop shapes by `mood` (8 moods: `idle|happy|cheer|think|point|oops|wave|sleepy`). `villains/*.tsx` — six distinct on-theme placeholder SVG portraits matching the §5.4.5 vibes; accept `size`. `assets/characters/manifest.ts` — `export const VILLAIN_PORTRAITS = { gloop: Gloop, zib: Zib, kraxx: Kraxx, vexa: Vexa, mordak: Mordak, xarrVoth: XarrVoth }` and `export const NOVA_MOODS: NovaMood[] = ['idle','happy','cheer','think','point','oops','wave','sleepy']`, with a doc comment flagging this as the bespoke-art swap point (REM-G3). `CoachBubble.tsx` — `<div data-streaming={!!streaming}>` wrapping `<ReactMarkdown remarkPlugins={[remarkGfm]}>{children}</ReactMarkdown>`; speech-tail toward the avatar; `streaming` adds a blinking caret; `tone` adjusts spacing/mono usage. `Avatar.tsx` — `who === 'nova'` → `<Nova mood={mood} size={size}/>`; else `const P = VILLAIN_PORTRAITS[who] ?? VILLAIN_PORTRAITS.gloop; return <P size={size}/>`. `characters/index.ts` re-exports.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/ui/characters/characters.test.tsx`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/ui/characters apps/web/src/assets/characters/manifest.ts apps/web/src/ui/primitives/Avatar.tsx
git commit -m "feat(web): Nova moods + villain placeholder portraits + manifest + CoachBubble + Avatar (REM-G3)"
```

---

### Task 18: Board family — ChessBoardView, EvalBar, MoveList, PromotionDialog, BoardArrows, CapturedTray, HintCard

**Files:**
- Create: `apps/web/src/ui/board/ChessBoardView.tsx`
- Create: `apps/web/src/ui/board/EvalBar.tsx`
- Create: `apps/web/src/ui/board/MoveList.tsx`
- Create: `apps/web/src/ui/board/PromotionDialog.tsx`
- Create: `apps/web/src/ui/board/BoardArrows.tsx`
- Create: `apps/web/src/ui/board/CapturedTray.tsx`
- Create: `apps/web/src/ui/board/HintCard.tsx`
- Create: `apps/web/src/ui/board/index.ts`
- Test: `apps/web/src/ui/board/ChessBoardView.test.tsx`
- Test: `apps/web/src/ui/board/board.test.tsx`

> **Pinned for WS11/WS12 (followability findings):** `EvalBar`'s prop contract is `{ cp: number | null; mate: number | null }` per DEC-I (NOT `winPctBefore`). `ChessBoardView`'s root element carries `data-testid="chess-board-view"` so page tests have a stable selector.

**Interfaces:**
- Consumes: `react-chessboard` (`Chessboard`); `evalBarFraction` from `@/app/lib/fenUtils`; `MoveListItemVM`, `Square`, `PieceCode` from `@/app/types/shared`; `BoardArrow`, `HighlightKind` from `@/state/types`.
- Produces: `ChessBoardView` with the §5.8 props interface VERBATIM (`position`, `orientation`, `interactionMode:'play'|'drill'|'view'|'lesson'`, `pieceSet:'cosmic'|'classic'`, `boardTheme`, `showCoordinates`, `showLegalMoveHints`, `arrows?`, `highlightSquares?`, `allowPremove?`, `onPieceDrop`, `onSquareClick?`, `onPromotionSelect?`, `onPremoveSet?`, `onMoveCommitted?`) and root `data-testid="chess-board-view"`; `EvalBar` (`{cp,mate}` → win%, DEC-I); `MoveList` (SAN pairs, classification color, click-to-jump); `PromotionDialog` (cosmic Q/R/B/N); `BoardArrows`; `CapturedTray`; `HintCard` (`level:1|2|3`, `text?`); `board/index.ts` sub-barrel.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/ui/board/ChessBoardView.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render } from '@testing-library/react';

vi.mock('react-chessboard', () => ({
  Chessboard: (props: any) => (
    <div data-testid="rcb"
         data-position={props.position}
         data-orientation={props.boardOrientation}
         onClick={() => props.onPieceDrop?.('e2', 'e4', 'wP')} />
  ),
}));

import { ChessBoardView } from './ChessBoardView';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('ChessBoardView (§5.8)', () => {
  it('exposes a stable root testid and passes position + orientation through', () => {
    const { getByTestId } = render(
      <ChessBoardView position={START} orientation="black" interactionMode="play"
        pieceSet="cosmic" boardTheme="cosmic" showCoordinates showLegalMoveHints
        onPieceDrop={() => true} />,
    );
    expect(getByTestId('chess-board-view')).toBeInTheDocument();
    const rcb = getByTestId('rcb');
    expect(rcb).toHaveAttribute('data-position', START);
    expect(rcb).toHaveAttribute('data-orientation', 'black');
  });
  it('forwards drop attempts to onPieceDrop', () => {
    const onPieceDrop = vi.fn().mockReturnValue(false);
    const { getByTestId } = render(
      <ChessBoardView position={START} orientation="white" interactionMode="play"
        pieceSet="cosmic" boardTheme="cosmic" showCoordinates={false} showLegalMoveHints={false}
        onPieceDrop={onPieceDrop} />,
    );
    getByTestId('rcb').click();
    expect(onPieceDrop).toHaveBeenCalledWith('e2', 'e4', 'wP');
  });
});
```

```tsx
// apps/web/src/ui/board/board.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { EvalBar } from './EvalBar';
import { MoveList } from './MoveList';
import { PromotionDialog } from './PromotionDialog';
import type { MoveListItemVM } from '@/app/types/shared';

describe('board family', () => {
  it('EvalBar takes {cp,mate} and maps mate to a full bar for the mating side (DEC-I)', () => {
    render(<EvalBar cp={null} mate={3} />);
    expect(screen.getByRole('img', { name: /eval/i })).toHaveAttribute('aria-valuenow', '100');
  });
  it('MoveList renders SAN and jumps on click', async () => {
    const onJump = vi.fn();
    const moves: MoveListItemVM[] = [
      { ply: 1, san: 'e4', uci: 'e2e4', fenAfter: 'f1' },
      { ply: 2, san: 'e5', uci: 'e7e5', fenAfter: 'f2' },
    ];
    render(<MoveList moves={moves} onJump={onJump} />);
    await userEvent.click(screen.getByText('e5'));
    expect(onJump).toHaveBeenCalledWith(expect.objectContaining({ ply: 2, fenAfter: 'f2' }));
  });
  it('PromotionDialog calls onSelect with the chosen piece', async () => {
    const onSelect = vi.fn();
    render(<PromotionDialog color="w" onSelect={onSelect} />);
    await userEvent.click(screen.getByRole('button', { name: /queen/i }));
    expect(onSelect).toHaveBeenCalledWith('q');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/ui/board/ChessBoardView.test.tsx src/ui/board/board.test.tsx`
Expected: FAIL — board family files do not exist.

- [ ] **Step 3: Write minimal implementation**

`ChessBoardView.tsx` — root `<div data-testid="chess-board-view">` wrapping `react-chessboard`'s `Chessboard`; map props: `position`→`position`, `orientation`→`boardOrientation`, `onPieceDrop`→`onPieceDrop` (return its boolean for snap-back), `onSquareClick`→`onSquareClick`. Apply cosmic square styles from `board.css` (`customDarkSquareStyle`/`customLightSquareStyle`), `customPieces` switched by `pieceSet` (`cosmic` vs `classic`), coordinates per `showCoordinates`, legal-move dots only when `showLegalMoveHints`. Render `BoardArrows` overlay from `arrows`, highlight overlays from `highlightSquares` (lastMove gold / check magenta / selected+legalTarget mint / mistake magenta / best mint). Rounded 16px outer wrapper (`overflow:hidden`). `EvalBar.tsx` — props `{ cp: number | null; mate: number | null }`; `role="img" aria-label="eval"` + `aria-valuenow` from `Math.round(evalBarFraction({cp,mate})*100)`; vertical fill. `MoveList.tsx` — SAN pairs, scroll-follow, classification color when present, `onClick` → `onJump(item)`. `PromotionDialog.tsx` — four buttons (queen/rook/bishop/knight) labelled for a11y, cosmic-styled in mover color; `onSelect('q'|'r'|'b'|'n')`. `BoardArrows.tsx` — SVG arrow overlay (mint/magenta/nebula/gold). `CapturedTray.tsx` — captured-piece icons + material delta. `HintCard.tsx` — progressive hint UI (`level` 1/2/3 + optional `text`). `board/index.ts` re-exports.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/ui/board/ChessBoardView.test.tsx src/ui/board/board.test.tsx`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/ui/board
git commit -m "feat(web): board family (ChessBoardView+testid/EvalBar{cp,mate}/MoveList/PromotionDialog/...)"
```

---

### Task 19: Gamify family — StardustBar, RankBadge, StreakComet, DailyGoalRing, PlanetNode, GalaxyMap

**Files:**
- Create: `apps/web/src/ui/gamify/StardustBar.tsx`
- Create: `apps/web/src/ui/gamify/RankBadge.tsx`
- Create: `apps/web/src/ui/gamify/StreakComet.tsx`
- Create: `apps/web/src/ui/gamify/DailyGoalRing.tsx`
- Create: `apps/web/src/ui/gamify/PlanetNode.tsx`
- Create: `apps/web/src/ui/gamify/GalaxyMap.tsx`
- Create: `apps/web/src/ui/gamify/index.ts`
- Test: `apps/web/src/ui/gamify/gamify.test.tsx`

> **Gamification data note (stress finding "PlayerProfile has no stardust/rank/streak"):** these components are **presentational** — screens pass values in. `RankBadge` derives its tier purely from `estimatedRating`/`ratingConfidence` (fields that DO exist on the canonical `PlayerProfile`, DEC-J). `StardustBar`/`StreakComet`/`DailyGoalRing` take plain numeric props; WS13 supplies them from whatever the backend computes (if Stardust/streak are decorative-only for MVP, WS13 derives them client-side or scopes them out — WS05 does not assume `profile.stardust` exists).

**Interfaces:**
- Consumes: `ProgressBar`/`ProgressRing`/`Badge`/`Chip`/`StarBurst` from `@/ui/primitives`; `CurriculumItem`, `RatingState` from `@/app/types/shared`.
- Produces (presentational; data passed in by screens):
  - `StardustBar` (`{ value: number; max: number }`).
  - `RankBadge` (`{ rating: RatingState; estimatedRating: number; ratingConfidence: number }`) — Rank tier + `estimatedRating`; **"provisional" badge when `ratingConfidence < 0.4`** (DEC-J).
  - `StreakComet` (`{ days: number }`).
  - `DailyGoalRing` (`{ done: number; goal: number }`).
  - `PlanetNode` (`{ item: CurriculumItem; onSelect(): void }`) — states `locked|not_started|learning|liberated`; weak overlay magenta pulse; icon+label.
  - `GalaxyMap` (`{ items: CurriculumItem[]; onSelectConcept(conceptId: string): void }`).
  - `gamify/index.ts` sub-barrel.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/ui/gamify/gamify.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { RankBadge } from './RankBadge';
import { PlanetNode } from './PlanetNode';
import { GalaxyMap } from './GalaxyMap';
import type { CurriculumItem, RatingState } from '@/app/types/shared';

const rating = { rating: 1180, rd: 133, gamesRated: 6, seeded: true } as unknown as RatingState;
const item = (over: Partial<CurriculumItem> = {}): CurriculumItem => ({
  concept: { conceptId: 'fork', name: 'Knight forks', category: 'tactic', active: true, lichessThemes: ['fork'] } as any,
  status: 'not_started', weaknessScore: 0.3, dueCount: 0, prerequisitesMet: true, ...over,
});

describe('gamify family', () => {
  it('RankBadge shows provisional when ratingConfidence < 0.4 (DEC-J)', () => {
    render(<RankBadge rating={rating} estimatedRating={1180} ratingConfidence={0.3} />);
    expect(screen.getByText(/provisional/i)).toBeInTheDocument();
  });
  it('RankBadge hides provisional when confidence >= 0.4', () => {
    render(<RankBadge rating={rating} estimatedRating={1180} ratingConfidence={0.6} />);
    expect(screen.queryByText(/provisional/i)).toBeNull();
  });
  it('PlanetNode exposes status as a label and fires onSelect', async () => {
    const onSelect = vi.fn();
    render(<PlanetNode item={item({ status: 'liberated' })} onSelect={onSelect} />);
    expect(screen.getByText(/liberated/i)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button'));
    expect(onSelect).toHaveBeenCalledOnce();
  });
  it('GalaxyMap renders one node per item and routes selection by conceptId', async () => {
    const onSelectConcept = vi.fn();
    render(<GalaxyMap items={[item(), item({ concept: { conceptId: 'pin', name: 'Pins', category: 'tactic', active: true, lichessThemes: ['pin'] } as any })]} onSelectConcept={onSelectConcept} />);
    const buttons = screen.getAllByRole('button');
    expect(buttons.length).toBeGreaterThanOrEqual(2);
    await userEvent.click(buttons[0]!);
    expect(onSelectConcept).toHaveBeenCalledWith('fork');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/ui/gamify/gamify.test.tsx`
Expected: FAIL — gamify files do not exist.

- [ ] **Step 3: Write minimal implementation**

Build each per §5.9. `StardustBar` wraps `ProgressBar value={value/max}`. `RankBadge` derives a Rank tier label from `estimatedRating`, shows `estimatedRating` and a `Badge tone="warn" label="Provisional"` when `ratingConfidence < 0.4`. `StreakComet` shows the comet + day count (looping tail; reduced-motion static). `DailyGoalRing` wraps `ProgressRing value={done/goal}`; fires `StarBurst` at `done >= goal`. `PlanetNode` is a `<button>` rendering the planet visual per `item.status` (`locked` dim/chained, `not_started` glowing, `learning` partial mastery ring, `liberated` bright + flag) PLUS a text status label (icon+label, never color-only); magenta pulse overlay when `weaknessScore` is high; `onClick → onSelect`. `GalaxyMap` lays out `PlanetNode`s on a cosmic path with prerequisite "wormhole" links, pan/zoom container; each node's `onSelect` calls `onSelectConcept(item.concept.conceptId)`. `gamify/index.ts` re-exports.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/ui/gamify/gamify.test.tsx`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/ui/gamify
git commit -m "feat(web): gamify family (Stardust/Rank/StreakComet/DailyGoalRing/PlanetNode/GalaxyMap)"
```

---

### Task 20: Shell chrome — Starfield, BottomTabNav, SideNav, OfflineIndicator, RouteErrorBoundary, NotFoundScreen

**Files:**
- Create: `apps/web/src/app/layout/Starfield.tsx`
- Create: `apps/web/src/app/layout/BottomTabNav.tsx`
- Create: `apps/web/src/app/layout/SideNav.tsx`
- Create: `apps/web/src/app/layout/OfflineIndicator.tsx`
- Create: `apps/web/src/app/layout/RouteErrorBoundary.tsx`
- Create: `apps/web/src/app/layout/NotFoundScreen.tsx`
- Test: `apps/web/src/app/layout/nav.test.tsx`
- Test: `apps/web/src/app/layout/RouteErrorBoundary.test.tsx`

**Interfaces:**
- Consumes: `NavLink`/`useRouteError` from `react-router-dom`; `Nova` from `@/ui/characters/Nova`; `ErrorState` from `@/ui/primitives/ErrorState` (or `errorCopy` directly); `ApiError` from `@/api/apiClient.types`; `lucide-react` icons; `useMotionVariants`.
- Produces: `Starfield` (layered radial-gradient bg + parallax, reduced-motion static); `BottomTabNav` (mobile: Battle `/play`, Train `/learn`, Profile `/profile`, Settings `/settings` — DEC-W, NO Review); `SideNav` (desktop: Dashboard `/` + the four tabs); `OfflineIndicator`; `RouteErrorBoundary` (Nova `oops` + `errorCopy`-mapped copy via `ErrorState`, never raw); `NotFoundScreen`.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/app/layout/nav.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { BottomTabNav } from './BottomTabNav';

describe('BottomTabNav (DEC-W — no standalone Review)', () => {
  it('renders exactly Battle/Train/Profile/Settings tabs', () => {
    render(<MemoryRouter><BottomTabNav /></MemoryRouter>);
    expect(screen.getByRole('link', { name: /battle/i })).toHaveAttribute('href', '/play');
    expect(screen.getByRole('link', { name: /train/i })).toHaveAttribute('href', '/learn');
    expect(screen.getByRole('link', { name: /profile/i })).toHaveAttribute('href', '/profile');
    expect(screen.getByRole('link', { name: /settings/i })).toHaveAttribute('href', '/settings');
    expect(screen.queryByRole('link', { name: /review/i })).toBeNull();
  });
});
```

```tsx
// apps/web/src/app/layout/RouteErrorBoundary.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { RouteErrorBoundary } from './RouteErrorBoundary';
import { ApiError } from '@/api/apiClient.types';

function Boom(): never { throw new ApiError('INTERNAL', 500, 'leak-secret-trace'); }

describe('RouteErrorBoundary (§5.13)', () => {
  it('shows mapped Nova copy and never the raw server message', () => {
    const router = createMemoryRouter(
      [{ path: '/', element: <Boom />, errorElement: <RouteErrorBoundary /> }],
      { initialEntries: ['/'] },
    );
    render(<RouterProvider router={router} />);
    expect(screen.getByText(/glitched in deep space/i)).toBeInTheDocument();
    expect(screen.queryByText(/leak-secret-trace/)).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/layout/nav.test.tsx src/app/layout/RouteErrorBoundary.test.tsx`
Expected: FAIL — layout files do not exist.

- [ ] **Step 3: Write minimal implementation**

`Starfield.tsx` — fixed full-viewport layered `radial-gradient` star field on `--space-bg → --space-bg-2`; parallax `transform` from a throttled pointer listener, disabled under reduced motion. `BottomTabNav.tsx` — four `NavLink`s (`/play` Battle, `/learn` Train, `/profile` Profile, `/settings` Settings) with `lucide-react` icons; active styling; ≥44px hit targets; NO Review (DEC-W). `SideNav.tsx` — desktop nav: Dashboard (`/`) at top + the four tabs. `OfflineIndicator.tsx` — subscribe to `online`/`offline` events; banner "You're off-grid — Nova will reconnect." when offline. `RouteErrorBoundary.tsx` — `const err = useRouteError();` render `<ErrorState error={err} onRetry={...}/>` (which uses `<Nova mood="oops"/>` + `errorCopy`); NEVER render the raw error message. `NotFoundScreen.tsx` — Nova + "Lost in space" + link home.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/layout/nav.test.tsx src/app/layout/RouteErrorBoundary.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/layout/Starfield.tsx apps/web/src/app/layout/BottomTabNav.tsx apps/web/src/app/layout/SideNav.tsx apps/web/src/app/layout/OfflineIndicator.tsx apps/web/src/app/layout/RouteErrorBoundary.tsx apps/web/src/app/layout/NotFoundScreen.tsx
git commit -m "feat(web): shell chrome (starfield/nav/offline/error-boundary/404)"
```

---

### Task 21: Auth init + guard loader (waitForAuthInit, requireAuthLoader)

**Files:**
- Create: `apps/web/src/app/waitForAuthInit.ts`
- Create: `apps/web/src/app/requireAuthLoader.ts`
- Test: `apps/web/src/app/requireAuthLoader.test.ts`

**Interfaces:**
- Consumes: `auth`, `onAuthStateChanged` (via `@/api/firebaseClient`); `queryClient` from `@/app/lib/queryClient`; `apiClient.getProfile`; `redirect` from `react-router-dom`.
- Produces:
  - `waitForAuthInit(): Promise<User | null>` — wraps `onAuthStateChanged` in a once-resolving module-scoped promise (§5.2).
  - `requireAuthLoader: LoaderFunction` — unauthenticated → `redirect('/login?redirect=...')`; authenticated but `!profile.calibration?.completedAt` and not on `/onboarding` → `redirect('/onboarding')`; calibrated and on `/onboarding` → `redirect('/')` (§5.2).
  - `profileQuery(uid)` — a `{ queryKey: ['profile', uid], queryFn }` object used with `queryClient.ensureQueryData`.

> **Calibration-completion note (coverage finding):** `requireAuthLoader` gates on `profile.calibration?.completedAt`. The server side that WRITES `calibration.completedAt` is owned by WS06 (`profileUpdateSettings` enqueue) + WS10 (calibration recompute) per REM-E1 — NOT WS05. The loader only READS it. If `completedAt` is never set server-side a new user is trapped on `/onboarding`; that is a WS06/WS10 obligation flagged at the wave boundary, not a WS05 fix.

- [ ] **Step 1: Write the failing test**

```ts
// apps/web/src/app/requireAuthLoader.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';

const waitForAuthInit = vi.fn();
const ensureQueryData = vi.fn();
vi.mock('./waitForAuthInit', () => ({ waitForAuthInit }));
vi.mock('@/app/lib/queryClient', () => ({ queryClient: { ensureQueryData } }));
vi.mock('@/api/apiClient', () => ({ apiClient: { getProfile: vi.fn() } }));

function req(path: string) { return { request: new Request(`http://localhost${path}`) }; }
beforeEach(() => { waitForAuthInit.mockReset(); ensureQueryData.mockReset(); });

describe('requireAuthLoader (§5.2)', () => {
  it('redirects unauthenticated users to /login', async () => {
    waitForAuthInit.mockResolvedValueOnce(null);
    const { requireAuthLoader } = await import('./requireAuthLoader');
    const r = await requireAuthLoader(req('/profile') as any).catch((e: Response) => e);
    expect((r as Response).status).toBe(302);
    expect((r as Response).headers.get('Location')).toContain('/login?redirect=');
  });
  it('redirects uncalibrated users to /onboarding', async () => {
    waitForAuthInit.mockResolvedValueOnce({ uid: 'u1' });
    ensureQueryData.mockResolvedValueOnce({ calibration: null });
    const { requireAuthLoader } = await import('./requireAuthLoader');
    const r = await requireAuthLoader(req('/') as any).catch((e: Response) => e);
    expect((r as Response).headers.get('Location')).toBe('/onboarding');
  });
  it('allows a calibrated user through (returns null)', async () => {
    waitForAuthInit.mockResolvedValueOnce({ uid: 'u1' });
    ensureQueryData.mockResolvedValueOnce({ calibration: { completedAt: new Date() } });
    const { requireAuthLoader } = await import('./requireAuthLoader');
    await expect(requireAuthLoader(req('/') as any)).resolves.toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/requireAuthLoader.test.ts`
Expected: FAIL — `./requireAuthLoader`/`./waitForAuthInit` do not exist.

- [ ] **Step 3: Write minimal implementation**

`waitForAuthInit.ts`:

```ts
import { onAuthStateChanged, type User } from 'firebase/auth';
import { auth } from '@/api/firebaseClient';
let cached: Promise<User | null> | null = null;
export function waitForAuthInit(): Promise<User | null> {
  if (!cached) {
    cached = new Promise((resolve) => {
      const unsub = onAuthStateChanged(auth, (u) => { unsub(); resolve(u); });
    });
  }
  return cached;
}
```

`requireAuthLoader.ts` — copy the §5.2 loader: `const user = await waitForAuthInit();` → if `!user` `throw redirect('/login?redirect=' + encodeURIComponent(pathname+search))`; else `const profile = await queryClient.ensureQueryData(profileQuery(user.uid));`; `const onOnboarding = pathname === '/onboarding';` → `if (!profile.calibration?.completedAt && !onOnboarding) throw redirect('/onboarding');` `if (profile.calibration?.completedAt && onOnboarding) throw redirect('/');` `return null;`. `profileQuery(uid)` returns `{ queryKey: ['profile', uid], queryFn: () => apiClient.getProfile() }`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/requireAuthLoader.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/waitForAuthInit.ts apps/web/src/app/requireAuthLoader.ts
git commit -m "feat(web): auth-init promise + requireAuth/calibration guard loader (§5.2)"
```

---

### Task 22: Layouts + router table

**Files:**
- Create: `apps/web/src/app/layout/RootLayout.tsx`
- Create: `apps/web/src/app/layout/AuthedLayout.tsx`
- Create: `apps/web/src/app/layout/ShellPlaceholder.tsx`
- Create: `apps/web/src/app/router.tsx`
- Test: `apps/web/src/app/router.test.tsx`

**Interfaces:**
- Consumes: `createBrowserRouter`/`RouterProvider`/`Outlet` from `react-router-dom`; `RootLayout`, `AuthedLayout`, `RouteErrorBoundary`, `NotFoundScreen`, `Starfield`, nav, `ToastProvider`; `requireAuthLoader`. Screen components are owned by WS06/WS11/WS12/WS13 — referenced by lazy imports those plans satisfy (see note).
- Produces:
  - `RootLayout` (cosmic shell: `Starfield` + nav slots + `ToastProvider` + `OfflineIndicator` + `<Outlet/>`).
  - `AuthedLayout` (authed chrome around `<Outlet/>`; guard logic lives on the route via `requireAuthLoader`).
  - `router.tsx`: `export const router` = the §5.2 route table, AND `export const routes` (the plain route-object array) so screen plans can import + extend it and tests can build a `createMemoryRouter(routes)`.

> **Cross-plan screen ownership + export-style note (followability finding "router lazy-imports default vs named"):** `LoginScreen`/`OnboardingScreen`/`DashboardScreen`/`PlaySetupScreen`/`PlayScreen`/`AnalysisScreen`/`GalaxyMapScreen`/`LessonScreen`/`DrillScreen`/`ReviewSessionScreen`/`ProfileScreen`/`SettingsScreen` are owned by WS06/WS11/WS12/WS13 (`src/features/**`), NOT WS05. **Canonical convention pinned here:** each screen module exposes the named component AND a `default` export equal to it; the router lazy-loads via a resilient resolver `lazyScreen('@/features/<area>/<Screen>', '<Named>')` that does `import(path).then((m) => ({ default: m.default ?? m['<Named>'] ?? ShellPlaceholder }))`. This loads whether the page plan ships a default or named export, and falls back to the WS05-owned `ShellPlaceholder` (renders Nova + "Coming online…") if the module is absent — so `router.tsx` compiles now and downstream plans drop their real screen at the cited path with no WS05 edit. The path map is documented in `router.tsx` comments. Also: the §5.2 `/login` component is canonically `LoginScreen`; WS06 exports `LoginScreen` (the resolver also tolerates `SignInScreen` as a named fallback).

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/app/router.test.tsx
import { describe, it, expect } from 'vitest';
import { routes } from './router';

function paths(rs: any[], acc: string[] = []): string[] {
  for (const r of rs) {
    if (r.path) acc.push(r.path);
    if (r.index) acc.push('(index)');
    if (r.children) paths(r.children, acc);
  }
  return acc;
}

describe('router table (§5.2)', () => {
  it('declares every MVP route exactly once', () => {
    const p = paths(routes);
    for (const route of ['login', 'onboarding', '(index)', 'play', 'play/:gameId',
      'analysis/:gameId', 'learn', 'learn/:conceptId', 'drill/:conceptId',
      'review', 'profile', 'settings', '*']) {
      expect(p).toContain(route);
    }
  });
  it('attaches requireAuthLoader to the authed layout route', () => {
    const root = routes[0];
    const authed = root.children.find((c: any) => c.loader);
    expect(authed.loader).toBeTypeOf('function');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/router.test.tsx`
Expected: FAIL — `./router` does not exist.

- [ ] **Step 3: Write minimal implementation**

`RootLayout.tsx` — `<Starfield/>`, responsive nav (`SideNav` on `lg+`, `BottomTabNav` below), `<ToastProvider/>`, `<OfflineIndicator/>`, modal portal root, `<Outlet/>`. `AuthedLayout.tsx` — authed chrome wrapper around `<Outlet/>` (the guard is the route `loader`). `ShellPlaceholder.tsx` — Nova + "Coming online…". `router.tsx` — define the resilient resolver:

```tsx
import { lazy } from 'react';
import { ShellPlaceholder } from '@/app/layout/ShellPlaceholder';
function lazyScreen(path: string, named: string) {
  return lazy(() =>
    import(/* @vite-ignore */ path)
      .then((m: any) => ({ default: m.default ?? m[named] ?? ShellPlaceholder }))
      .catch(() => ({ default: ShellPlaceholder })),
  );
}
```

Build `routes` matching §5.2 exactly (RootLayout with `errorElement: <RouteErrorBoundary/>`; child `login` → `lazyScreen('@/features/auth/LoginScreen','LoginScreen')`; nested `AuthedLayout` route with `loader: requireAuthLoader` and children `onboarding`, index `DashboardScreen`, `play`, `play/:gameId`, `analysis/:gameId`, `learn`, `learn/:conceptId`, `drill/:conceptId`, `review` (Phase-2, unlinked), `profile`, `settings`; sibling `*` → `NotFoundScreen`). Each screen element is `<Suspense fallback={<ShellPlaceholder/>}><Screen/></Suspense>`. `export const routes` (array) and `export const router = createBrowserRouter(routes)`. Document the exact `@/features/<area>/<Screen>` path map in comments.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter web test -- --run src/app/router.test.tsx`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/layout/RootLayout.tsx apps/web/src/app/layout/AuthedLayout.tsx apps/web/src/app/layout/ShellPlaceholder.tsx apps/web/src/app/router.tsx
git commit -m "feat(web): RootLayout/AuthedLayout + router table (§5.2) with resilient lazy screens"
```

---

### Task 23: App providers + main.tsx bootstrap + final barrel + production build verification

**Files:**
- Create: `apps/web/src/app/providers/AppProviders.tsx`
- Modify: `apps/web/src/main.tsx`
- Modify: `apps/web/src/ui/index.ts` (extend the barrel + wire `characters`/`board`/`gamify` sub-barrels + `Avatar`)
- Test: `apps/web/src/app/providers/AppProviders.test.tsx`

**Interfaces:**
- Consumes: `QueryClientProvider` from `@tanstack/react-query`; `MotionConfig` from `motion/react`; `queryClient` from `@/app/lib/queryClient`; `ApiClientProvider` from `@/api/ApiClientProvider`; `connectEmulatorsIfConfigured` from `@/api/firebaseClient`; `router` from `@/app/router`.
- Produces: `AppProviders` (`{ children }`) composing `QueryClientProvider client={queryClient}` → `MotionConfig reducedMotion="user"` → `ApiClientProvider` (real client). `main.tsx` mounts `<AppProviders><RouterProvider router={router}/></AppProviders>` and calls `connectEmulatorsIfConfigured()` once. The `@/ui` barrel now re-exports the full library (primitives + characters + board + gamify + Avatar) so WS11–13 import via `@/ui` (REM-G5). The web app bootstraps end-to-end.

- [ ] **Step 1: Write the failing test**

```tsx
// apps/web/src/app/providers/AppProviders.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { useQueryClient } from '@tanstack/react-query';
import { AppProviders } from './AppProviders';
import { useApi } from '@/api/ApiClientProvider';

function Probe() {
  const qc = useQueryClient();
  const api = useApi();
  return <div data-ok={Boolean(qc) && typeof api.getProfile === 'function'}>probe</div>;
}

describe('AppProviders', () => {
  it('provides QueryClient + ApiClient + MotionConfig to the tree', () => {
    render(<AppProviders><Probe /></AppProviders>);
    expect(screen.getByText('probe')).toHaveAttribute('data-ok', 'true');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter web test -- --run src/app/providers/AppProviders.test.tsx`
Expected: FAIL — `./AppProviders` does not exist.

- [ ] **Step 3: Write minimal implementation**

`AppProviders.tsx`:

```tsx
import { QueryClientProvider } from '@tanstack/react-query';
import { MotionConfig } from 'motion/react';
import { queryClient } from '@/app/lib/queryClient';
import { ApiClientProvider } from '@/api/ApiClientProvider';

export function AppProviders({ children }: { children: React.ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <MotionConfig reducedMotion="user">
        <ApiClientProvider>{children}</ApiClientProvider>
      </MotionConfig>
    </QueryClientProvider>
  );
}
```

`main.tsx`:

```tsx
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router-dom';
import { AppProviders } from '@/app/providers/AppProviders';
import { router } from '@/app/router';
import { connectEmulatorsIfConfigured } from '@/api/firebaseClient';
import '@/app/styles/tokens.css';
import '@/app/styles/theme.css';
import '@/app/styles/base.css';
import '@/app/styles/board.css';

connectEmulatorsIfConfigured();
createRoot(document.getElementById('root')!).render(
  <StrictMode><AppProviders><RouterProvider router={router} /></AppProviders></StrictMode>,
);
```

Extend `ui/index.ts` to also re-export `./characters` (sub-barrel), `./board` (sub-barrel), `./gamify` (sub-barrel), and `./primitives/Avatar`. WS11–13 import every component via `@/ui` (REM-G5).

- [ ] **Step 4: Run test to verify it passes + full WS05 gates**

Run: `pnpm --filter web test -- --run src/app/providers/AppProviders.test.tsx` → PASS (1 test).
Then: `pnpm --filter web typecheck` → clean.
Then: `pnpm --filter web test -- --run` → all WS05 suites green.
Then: `pnpm --filter web lint` → no warnings.
Then: `pnpm --filter web build` → bundle produced (Vite emits `dist/`).
Expected: all five succeed.

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/app/providers/AppProviders.tsx apps/web/src/main.tsx apps/web/src/ui/index.ts
git commit -m "feat(web): app providers + main bootstrap + full @/ui barrel; web builds end-to-end"
```

---

## Self-Review (author checklist — completed)

**Spec coverage (§5.1–§5.15):** §5.1 build/bootstrap → Tasks 1,5,23; §5.2 routing+guard → Tasks 21,22; §5.3 state → Task 4; §5.4 design system (tokens/typography/shape/board/characters/motion/a11y) → Tasks 2,14,17,18; §5.5 folder structure → File Structure map (reconciled to owned subtrees + `@/ui` barrel REM-G5); §5.6 component library → Tasks 14,15,16,17; §5.7 client engine (chess-api + WASM + blunder injection) → CONSUMED from `@chessiant/engine` browser entry via Task 13 (REM-D2 — not re-implemented), with `fenUtils` (Task 11) win%/eval math; §5.8 board family → Task 18; §5.9 gamify → Task 19; §5.10 page specs → consumed by WS11/12/13 (this plan provides every component + ApiClient + router + placeholders; shell-level NotFound/error/offline live here); §5.11 ApiClient+view-models → Tasks 6,7,8,9,10 (reconciled to `@chessiant/shared` DTO shapes); §5.12 query keys/cache → Task 9; §5.13 loading/error/empty/optimistic → Tasks 15,16,20,9 (EmptyState/ErrorState shared per REM-G5, Toast, errorCopy, optimistic settings + non-optimistic gradeMove); §5.14 responsive nav → Tasks 20,22; §5.15 sequence flows → encoded in hooks (Task 9) + engineClient (Task 13) + streamLesson (Tasks 7,9).

**REM application (every WS05-touching decision):** REM-A1 N/A (frontend, no functions barrel). REM-B1 `@chessiant/shared` is the sole type home; `types/shared.ts` is pure re-export + presentation VMs (Global Constraints, Task 3). REM-B2 fakes/fixtures/MSW/harness all from `@chessiant/testkit` — Task 8 is a thin render-helper, vitest.setup uses testkit MSW (Tasks 1,8,9). REM-C1 ErrorCode = §7.2 10-member (RESOURCE_EXHAUSTED, no RATE_LIMITED) — Task 6 + errorCopy. REM-C4 `tutorCoachMistake` discriminated union → `{markdown}` — Task 6 interface. REM-C5 SSE frames by `event:` field with ErrorEnvelope error frame — Task 7 parser. REM-C6 `gradeMove.cardState: ConceptCard` (no `ConceptCardState`) — Tasks 3,6,9. REM-C7 `LessonLevel` string union + distinct numeric `ScaffoldLevel` — Tasks 3,6,9. REM-C8 `SessionItem.puzzle` embed — Tasks 6,7. REM-C9 `WorkedExample.caption` + curriculum/weakness/drill VMs sourced from shared — Tasks 3,10. REM-D1 `contentGetPuzzles` pure read (client supplies `excludePuzzleIds`) — Tasks 6,7 + Global Constraints. REM-D2 engine consumed from `@chessiant/engine` browser entry — Task 13 (replaced the old build-it-here Tasks 13/14). REM-E1 calibration owner is WS06/WS10 (loader only reads) — Task 21 note. REM-E2 App Check client init — Task 5. REM-E3 analytics `logEvent` util + engine events — Tasks 9,13. REM-E4 metrics lib N/A (server). REM-F1 bootstrap not my task — noted (App Check key supplied externally). REM-F2 testkit puzzle fixture + theme-vocab snapshot for tests — via testkit (Tasks 1,8). REM-F3 hermetic e2e is WS14. REM-F4 internal phasing 5a/5b + splittable hand-off — stated up front + Task 14 marker. REM-G1 i18n deferred, locale='en' — Global Constraints. REM-G2 COOP/COEP + firebase.json headers are WS14 — excluded from File Structure; single-threaded WASM. REM-G3 placeholder SVGs behind `assets/characters/manifest.ts` — Task 17. REM-G4 stockfish GPL notice via WS04 + WS13 Licenses screen — noted (not vendored here). REM-G5 `src/ui` barrel + sub-barrels, pages import `@/ui` — Tasks 16,17,18,19,23.

**Stress/critic findings fixed (WS05-located):** ErrorCode 10-member union (RESOURCE_EXHAUSTED); LessonLevel string vs numeric scaffold; ApiClient↔DTO reconciliation for persistGame (full req, no pgn, `{gameId}` resp), getPuzzles (`{puzzles}` unwrap), getCurriculum (`{nodes}`→`CurriculumItem[]` adapter, Task 10), getReviewQueue (`{entries,...}` object), startSession (`clientRequestId`+`maxItems`+`mode?`), deleteAccount (`{confirm:'DELETE'}`), gradeComprehension (`userAnswer`), coachMistake (union→`{markdown}`), updateSettings (`{settings:patch}`), gradeMove cardState (`ConceptCard`); deleted bespoke `ConceptCardState`; `Game.gameId` via shared types; AnalyzedMove SAN derived client-side from `fenBefore`+`playedUci` (Task 10); `firebaseClient.ts` canonical path + full §6.3 sign-in surface (Task 5); villain roster sourced from `@chessiant/shared` with local portrait binding (Task 12); `useApi` + `useApiClient` alias (Task 9); EvalBar `{cp,mate}` + `ChessBoardView` `data-testid="chess-board-view"` (Task 18); router resilient default/named lazy resolver + `LoginScreen` name (Task 22); MSW test-only / real ApiClient from day one (Global Constraints); App Check unowned → owned by WS05 client init (Task 5); analytics ingest seam via `logEvent`→`opsLogEvent` (Task 9); error/empty conventions owned in `src/ui` (Task 16, REM-G5); engine server-vs-browser split honored (Task 13, REM-D2); COOP/COEP/CSP ownership deferred to WS14 (REM-G2).

**Placeholder scan:** no "TBD"/"similar to Task N"/"add error handling" left; every code step shows real code or an exact §-/REM-cited spec.

**Type consistency:** all canonical entities + wire DTOs flow from `@chessiant/shared` (Task 3 re-export); `ApiClient`/`ApiError`/`ErrorCode` defined once (Task 6) and consumed by Tasks 7/8/9; engine types from `@chessiant/engine` (Task 13); presentation VMs defined once (Task 3) and consumed by Tasks 10/18/19; `useStore` slice shapes once (Task 4) consumed by Tasks 13/15/16; `qk` keys (Task 9) match §5.12; `NovaMood` from shared (Task 3) consumed by Tasks 16/17.

**Ownership audit:** every created path is under `apps/web/src/{app,ui,api,state,assets}/**` or `apps/web/` root config — all within the WS05 ownership row. No `src/features/**`, no `functions/**`, no `packages/**`, no `firestore.rules`, no `firebase.json` headers (WS14). Cross-plan screen wiring uses the resilient lazy resolver + WS05-owned `ShellPlaceholder` so downstream plans add files without WS05 edits. Shared types/testkit/engine gaps are WS01/WS04 change-requests, never edited here.

**Cross-task sequencing (declared inline):** Task 6 (`ApiError`) before Task 5's final green; Task 9 (`ApiClientProvider`) before Task 8's final green; Task 17 (`Nova`, manifest portraits) before Tasks 12/16's final green. Subagent-driven execution reviews between tasks and can honor this ordering; the dependencies are noted at each task.

## Execution Handoff

Plan complete. Recommended: **Subagent-Driven** execution (`superpowers:subagent-driven-development`) — fresh subagent per task with two-stage review between tasks, honoring the declared cross-task sequencing and the Phase 5a/5b split (REM-F4: a second agent can take Tasks 14–19 once Tasks 1–3, 11, 12 are green). Integrate `feat/ws05-frontend-shell` to `main` after the wave-1 boundary checkpoint (`pnpm -r typecheck && pnpm -r lint && pnpm -r test` + `pnpm --filter web build`).
