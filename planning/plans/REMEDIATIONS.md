# Chessiant Plans — Remediation Decisions (v2, authoritative)

> Resolves the stress-test findings (`STRESS-TEST.md`) and the plan-authoring critics.
> These **override** any conflicting text in the orchestration plan, the per-workstream
> plans, or the contracts grounding. They are referenced as **REM-x**. Where a PRD
> Appendix-A **DEC-x** is cited, it still holds; REM-x adds the build-time resolution.

## A. Ownership collisions → per-domain barrels + frozen aggregators

**REM-A1 (Functions export registry).** The Firebase entrypoint `functions/src/index.ts`
(owned by WS03) does **not** import domain modules directly. Each backend domain plan
owns and exports a **barrel** in its own directory and is the ONLY writer of it:
`functions/src/auth/index.ts` (WS06), `functions/src/content/index.ts` (WS07),
`functions/src/play/index.ts` + `functions/src/analysis/index.ts` (WS08),
`functions/src/tutor/index.ts` (WS09), `functions/src/learning/index.ts` (WS10),
`functions/src/ops/index.ts` (WS14). WS03's `functions/src/index.ts` is authored in Wave 1
as a **frozen aggregator** that re-exports exactly those barrel paths
(`export * from './auth'; export * from './content'; …`). In Wave 1, WS03 also creates an
**empty stub barrel** for each path (each `export {}`) so `index.ts` typechecks at the
Wave-1 boundary; each Wave-2 domain agent then fills only its own barrel + modules. The
barrel path list is frozen here and copied into the orchestration plan.

**REM-A2 (Firestore rules & indexes).** WS02 authors `firestore.rules` and
`firestore.indexes.json` **verbatim from PRD §4.13 (rules) and §4.15 (index table)** in
Wave 1 — both are fully specified there, including the `puzzles` composite index
(`themes ARRAY_CONTAINS_ANY, ratingBand ASC, rand ASC`), the dotted-path `fsrs.due`
indexes, the `lessons` read denial, the ops-collection denials, and `validSettings()`
matching the **DEC-P** key set exactly. Any collection/field/index a later workstream
needs that is NOT already in §4.13/§4.15 is a **WS02 change-request** flagged at the wave
boundary — never an edit by the consuming workstream. WS02 freezes the exact field forms
(e.g. `fsrs.due` dotted path; `ratingBand` string buckets; `rand` float) so WS07/WS10
queries match the deployed index.

## B. Shared package, testkit & fixtures (single owners)

**REM-B1 (Shared package identity).** The linchpin package is **`packages/shared`**,
published name **`@chessiant/shared`**, owned solely by WS01. This supersedes any PRD
wording about a bare `shared/` workspace or `src/types/shared.ts`. All imports use
`@chessiant/shared`.

**REM-B2 (Test kit — new package, WS01-owned).** Create **`packages/testkit`**
(`@chessiant/testkit`), owned by WS01 (Wave 0), the single home for shared test
infrastructure every plan consumes: the Firebase **emulator harness** (start/seed/clear
helpers), the **MSW** server + handlers factory for web tests, **`FakeLLMProvider`**
(deterministic, fixture-driven, implements `LLMProvider`), and the **canonical fixtures**
under `packages/testkit/fixtures/`: sample FENs, a **tiny deterministic puzzle set
(~120 puzzles WITH `movesUci`, valid themes spanning the seeded concepts, assigned
`ratingBand`+`rand`)**, a sample `GameAnalysis`, sample `PlayerProfile`, and the seeded
`concepts` (re-exported from `@chessiant/shared`). **`FakeMoveProvider`** lives in
`packages/engine` (WS04, implements `MoveProvider` incl. the DEC-U superset) and is
re-exported through `@chessiant/testkit` so consumers import both fakes from one place.
Every backend/web test uses `@chessiant/testkit`; **no plan invents its own fakes,
harness, or fixtures.**

**REM-B3 (Defaults).** `DEFAULT_SETTINGS: UserSettings` and `EMPTY_PLAYER_PROFILE`
factory live in `@chessiant/shared` (WS01) and are imported by WS06 (provisioning) and
tests. Single definition.

## C. Cross-plan interfaces pinned in `@chessiant/shared` (WS01 authors from the PRD)

All of the following are added to `@chessiant/shared` so no downstream plan invents them:

- **REM-C1 `ErrorEnvelope` / `ErrorCode`** = **PRD §7.2 verbatim** (supersedes the
  contracts-doc shape). One enum, one envelope, used by WS03 wrappers and the ApiClient.
- **REM-C2 `tutorLabelMistake`** — add `TutorLabelMistakeRequest`/`TutorLabelMistakeResponse`
  (from PRD §7.8.4) **and** an exported function-type `LabelMistakeFn = (req) => Promise<res>`
  to `contracts.ts`. Canonical name is **`tutorLabelMistake`** everywhere (drop `labelMistake`).
  WS09 implements + exports it via its barrel and lands a **typed stub at Wave-2 start**
  (returns `{ conceptId: 'unclassified', confidence: 0 }`) so WS08 is unblocked; WS08
  imports the **type** from shared and receives the impl by **dependency injection**
  (pass the fn into the analysis pipeline) — never by reaching into `functions/src/tutor/**`.
- **REM-C3 `LLMProvider.complete`** = **PRD §11.2 `LLMCompleteParams`** full signature
  (system/messages/schema?/stream?/cachePrefixId?/effort?/tier) + `TierConfig`/`TierSpec`.
- **REM-C4 `tutorCoachMistake`** — ONE contract: request is a discriminated union
  `{ context: 'analysis', game…, ply… } | { context: 'drill', puzzleId, attemptedUci, … }`;
  tier = upper for `analysis`, cheap for `drill`; response `{ markdown }`. Reconcile §7.8.3
  and §11.5.2 to this.
- **REM-C5 SSE error frame** = **PRD §7.8.2 / §7.2 envelope**: `event: error data: ErrorEnvelope`
  (supersedes the §11.5.1 variant). Frames: `delta {text}`, `final {lesson}`, `error {ErrorEnvelope}`.
- **REM-C6 `learningGradeMove` response** — `cardState?: ConceptCard` in **wire/serialized
  form** (Timestamps, `fsrsSerialized`, incl. mastery fields); one type name `ConceptCard`
  (drop `ConceptCardState`/bare `fsrsSerialized` variants).
- **REM-C7 Lesson level** = **`type LessonLevel = 'beginner' | 'intermediate' | 'advanced'`**
  (matches `Lesson.level` and the `lessons/{conceptId__level}` cache key). The numeric
  `0|1|2|3` is a **different** field, `scaffoldLevel` — do not conflate.
- **REM-C8 `SessionItem`** embeds the served puzzle for drill items:
  add `puzzle?: PuzzleServeDTO` (so the client needs no extra round-trip). `puzzleId`
  stays for reference. (DEC-X otherwise unchanged.)
- **REM-C9** `WorkedExample.caption` is the canonical field (drop `seedCaption`).
  Add `TutorStreamLesson*` and `CurriculumItem`, `WeaknessReportRow`, `DrillSessionVM`
  to `dto.ts` (not client-only).

## D. Read/write & engine-runtime corrections

- **REM-D1 `contentGetPuzzles` is a pure read** — it does NOT write `seenPuzzles`.
  `seenPuzzles` is written by **`learningStartSession`** when it serves an item and by
  **`learningGradeMove`** on completion. `contentGetPuzzles` takes `excludePuzzleIds` from
  the caller. (Reconciles §7.7.1 vs §9.6.5.)
- **REM-D2 Engine runtime split.** `@chessiant/engine` (WS04) exposes a **Node-safe entry**
  (`@chessiant/engine/node` → chess-api.com REST adapter only, no DOM/WASM/worker imports)
  and a **browser entry** (default → adds the stockfish.js WASM Web-Worker adapter +
  client failover + blunder injection). WS08 (Cloud Functions, Node) imports
  `@chessiant/engine/node` for `analyze`; WS11 (browser) imports the default entry for
  `getMove`. The WASM/COOP-COEP path is browser-only.

## E. Coverage / ownership assignments

- **REM-E1 Profile + calibration.** WS06 is retitled **"Authentication, Account & Profile"**
  and owns the `profile*` callables (`profileGet`, `profileUpdateSettings`,
  `profileDeleteAccount`) and the calibration flow. The calibration **seeding math** (Glicko
  seed from `selfReportedRating` / calibration puzzles, DEC-J/§10.6.3) lives in WS08 (rating
  owner) as an exported function, **invoked by** WS06's `profileUpdateSettings` via the WS08
  barrel. `provisionUser` (Auth onCreate) stays in WS06.
- **REM-E2 App Check (required, §13.1.5).** WS03 enforces App Check in the callable/onRequest
  wrappers; WS05 initializes the client App Check provider (reCAPTCHA Enterprise). Site key +
  enablement come from the bootstrap pre-step (REM-F1).
- **REM-E3 Analytics (§14.5), MVP-light.** WS14 adds one `opsLogEvent` callable that writes
  the success-metric events to `metrics/{yyyymmdd}` (or an `events` subcollection); WS05 adds
  a thin `analytics.logEvent()` client util; the page plans (WS11–13) call it at the named
  events. No third-party analytics in MVP.
- **REM-E4 `metrics*` lib.** WS03 owns `functions/src/lib/logging.ts` + the metrics-write
  **interface**; WS14 owns the `ops/` sink, `opsLogEvent`, dashboards, and the LLM-cost
  ceiling wiring on `metrics/{yyyymmdd}` (DEC-T). No overlap on `functions/src/lib/**` files.

## F. Bootstrap, feasibility & "build in one go"

- **REM-F1 Bootstrap pre-step (Wave −1, operator, NOT an agent plan).** Before Wave 0 a human
  operator: creates the Firebase project(s) `chessiant-dev` (+ staging/prod later); enables
  Auth(Google)/Firestore/Functions/Hosting; sets Secret Manager secrets
  `ANTHROPIC_API_KEY_UPPER`, `ANTHROPIC_API_KEY_CHEAP` (and any engine key); enables **App
  Check** (reCAPTCHA Enterprise) and records the site key; fills `.env`/config from
  `.env.example` (owned by WS14). The orchestration plan documents this as a checklist.
- **REM-F2 Puzzle data.** Full ingestion (Lichess dump → ~400k docs) is an **out-of-band
  operator/admin step** run via the WS07 script against a real project — **never in CI, tests,
  or an agent's build pass.** All tests, the emulator seed, and the Playwright e2e use the
  **committed `@chessiant/testkit` puzzle fixture** (REM-B2). `verify:themes` runs against a
  **committed theme-vocabulary snapshot** (`packages/shared/src/lichessThemes.ts`, the static
  list of valid Lichess themes) — NOT the live dump.
- **REM-F3 Hermetic E2E.** The Playwright happy-path runs entirely against the **Emulator
  Suite** with: seeded `concepts` + the testkit puzzle fixture + **`FakeLLMProvider`** (Nova)
  + **`FakeMoveProvider`** (or a fixed shallow-depth local engine). No live LLM/engine/dump.
  WS14 owns this hermetic harness; the whole-app DoD e2e uses it.
- **REM-F4 Large plans.** WS05, WS08, WS09, WS10 stay as single plans but are **internally
  phased** and explicitly **splittable across two agents** along these boundaries:
  WS05 = (a) build/config/tokens/shell/routing/ApiClient/MSW · (b) the `src/ui` component
  library; WS08 = (a) Play/persist/lifecycle · (b) Analysis pipeline + profiling + rating;
  WS09 = (a) LLMProvider + lessons/coach/grade + SSE · (b) `tutorLabelMistake` + eval harness
  + cost guard; WS10 = (a) FSRS + cards + mastery · (b) session generation + `learningGradeMove`.
  Each phase is independently committable; the plan marks the hand-off interface.

## G. Day-one / minor pins

- **REM-G1 i18n deferred.** MVP is English-only. `locale` is stored/validated but no i18n
  machinery is built; copy is authored in English. Marked post-MVP. Default `locale = 'en'`
  everywhere (reconcile the `'en'` vs `'en-US'` drift to `'en'`).
- **REM-G2 COOP/COEP.** WS14 owns the Firebase Hosting headers in `firebase.json`; the
  default stockfish.js path is **single-threaded** (no COOP/COEP needed) per DEC-K, so headers
  are optional and only added if multi-threaded WASM is later enabled (documented, off by default).
- **REM-G3 Art.** **Superseded (2026-06-27): bespoke art now ships at MVP, not placeholders.**
  Nova's 8 moods + a **50-alien** evil-alien roster are pre-rendered transparent **PNG** assets
  (OpenAI `gpt-image-1.5`); masters + `roster.json` + `scripts/generate_characters.py` live in
  repo-root `assets/characters/`, web-optimized `.webp` in `apps/web/public/characters/`. WS05
  Task 12 (pure-data roster, `villainForElo`/`villainForGame`) + Task 18 (`<Nova mood>` and
  `Avatar`/`Villain.portraitSrc`) wire them behind stable component APIs, so art is swappable
  without touching consumers. (Closes STRESS-TEST M47.) The **Cosmic chess piece set** (6 glyphs,
  §5.4.4) is the only character art still hand-authored — placeholder-acceptable per M47.
- **REM-G4 Licensing.** WS04 ships the stockfish.js GPL-3.0 notice; WS13's Settings page
  includes a **Licenses/About** screen that links to the stockfish.js corresponding source
  (satisfying the GPL offer). react-chessboard (MIT) is used; chessground (GPL) is not.
- **REM-G5 Conventions.** Per-feature layout is `features/<x>/{components,hooks,api,routes,__tests__}`
  (WS05 states it once; WS06/11/12/13 follow). Shared `EmptyState`/`ErrorState`/`Skeleton` +
  the loading/error/empty pattern live in WS05's `src/ui`. WS05's component library lives at
  `apps/web/src/ui/**` with a barrel `src/ui/index.ts`; page plans import from `@/ui`.

## H. Corrected dependency DAG (supersedes the orchestration DAG)

- Wave −1 (operator): **REM-F1 bootstrap**.
- Wave 0: **WS01** (now also creates `@chessiant/shared` + `@chessiant/testkit`).
- Wave 1: **WS02, WS03** (incl. stub barrels REM-A1 + App Check wrapper hook),
  **WS04** (incl. `FakeMoveProvider` + node/browser entries), **WS05** (incl. App Check init,
  analytics util, `src/ui` barrel).
- Wave 2: **WS06** (auth+account+profile+calibration), **WS07** (content; pure-read puzzles),
  **WS08** (play+analysis; consumes WS04/node + WS09 stub + WS07 for serve context),
  **WS09** (tutor; ships `tutorLabelMistake` stub first), **WS10** (learning; depends WS07).
  Intra-wave rule: WS09 lands its `tutorLabelMistake` stub and WS07 lands `contentGetPuzzles`
  + the puzzle fixture **before** WS08/WS10 wire their consumers.
- Wave 3: **WS11, WS12, WS13** (pages; real ApiClient, MSW only in dev).
- Wave 4: **WS14** (CI, hermetic e2e, deploy, observability, `opsLogEvent`).
