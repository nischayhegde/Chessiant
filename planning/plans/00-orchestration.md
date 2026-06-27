# Chessiant — Build Orchestration Plan (read this first)

> **For a team of Claude Code agents.** Entry point that coordinates the per-workstream
> plans (`01-…` … `14-…`) so the app is built in one coordinated pass.
> **Authoritative specs:** `planning/PRD.md` (+ its **Appendix A** decisions) and
> `planning/plans/REMEDIATIONS.md` (the **REM-x** build decisions — these win on any
> conflict). Each per-workstream plan is self-contained and TDD.

**Goal:** Stand up the complete Chessiant app — a cartoon-alien chess-education web app
(good-alien tutor "Nova"; evil-alien bot opponents) on React + Firebase — with a team of
agents working in parallel without collisions, integrating into one working build.

## How a team executes this

1. **One agent owns one plan**, executed via **`superpowers:subagent-driven-development`**
   (fresh subagent per task, review between). Branch `feat/wsNN-<slug>`; merge at the wave
   boundary.
2. **Stay inside your ownership row** (table below). Cross-plan needs go through
   **`@chessiant/shared`** (types/DTOs/interfaces) and **`@chessiant/testkit`** (fakes,
   fixtures, harness) — both owned solely by WS01. Backend functions are wired via
   **per-domain barrels** (REM-A1): your plan owns `functions/src/<domain>/index.ts`; you
   never edit the WS03-owned `functions/src/index.ts`.
3. **Respect the waves.** Don't start until your wave's prerequisites are green.
4. **The four large plans (WS05, WS08, WS09, WS10)** are internally phased and may be split
   across two agents along the boundary noted in each plan (REM-F4).

## Wave −1 — Operator bootstrap (one-time, human, NOT an agent plan) · REM-F1

Before Wave 0, an operator: creates the Firebase project `chessiant-dev` (staging/prod
later); enables **Auth (Google) · Firestore · Functions · Hosting**; sets Secret Manager
secrets **`ANTHROPIC_API_KEY_UPPER`**, **`ANTHROPIC_API_KEY_CHEAP`** (+ any engine key);
enables **App Check (reCAPTCHA Enterprise)** and records the site key; copies
`.env.example` → `.env` and fills values. Tools: **Node 20**, **pnpm**, **Firebase CLI**,
**Java 11+** (emulators). Full puzzle ingestion (the multi-GB Lichess dump → ~400k docs)
is run **out-of-band** by the operator via the WS07 script against a real project — **never
in CI, tests, or an agent build pass** (REM-F2).

## Monorepo layout (pnpm workspaces)

```
chessiant/
  packages/shared/    @chessiant/shared — canonical types, DTOs, provider interfaces, enums,
                      concept seed, theme tokens, path helpers, FSRS converter, zod schemas,
                      DEFAULT_SETTINGS, lichessThemes snapshot  (WS01)
  packages/testkit/   @chessiant/testkit — emulator harness, MSW setup, FakeLLMProvider,
                      re-exported FakeMoveProvider, committed fixtures (tiny puzzle set, FENs,
                      sample GameAnalysis/PlayerProfile)  (WS01)
  packages/engine/    @chessiant/engine — MoveProvider; node entry (chess-api.com REST) +
                      browser entry (stockfish.js WASM worker + blunder injection) + FakeMoveProvider  (WS04)
  apps/web/           React 18 + Vite + TS SPA  (WS05 base; WS06/11/12/13 features)
  functions/          Firebase Cloud Functions (Node 20, TS): lib, data, auth, content, play,
                      analysis, tutor, learning, ops — each domain owns its src/<domain>/index.ts barrel
  scripts/            puzzle ingestion (WS07)
  + root config, firebase.json, firestore.rules/indexes, .github/workflows, e2e/
```

## The build DAG (corrected · REM-H)

```
Wave -1 (operator):  Bootstrap (Firebase project, secrets, App Check, .env)   [REM-F1]
Wave 0  (serial):    WS01  Foundation — @chessiant/shared + @chessiant/testkit  (blocks all)
Wave 1  (parallel):  WS02 Data(rules+indexes verbatim) · WS03 Fn-Infra(+stub barrels+AppCheck) ·
                     WS04 Engine(node/browser entries+FakeMoveProvider) · WS05 Design-System+Shell(+AppCheck init+analytics util)
Wave 2  (parallel):  WS06 Auth/Account/Profile+Calibration · WS07 Puzzle+Content(pure-read) ·
                     WS08 Play+Analysis · WS09 Tutor(Nova) · WS10 Learning
                     intra-wave: WS09 lands tutorLabelMistake STUB + WS07 lands contentGetPuzzles+fixture
                     BEFORE WS08/WS10 wire consumers; WS08 consumes labeler by DI (type from shared).
Wave 3  (parallel):  WS11 Pages:Play/Analysis · WS12 Pages:Learn/Drill/Review · WS13 Pages:Home/Onboarding/Profile/Settings
Wave 4  (final):     WS14 CI/CD · hermetic Playwright e2e · deploy · observability · opsLogEvent
```

## Plan index

| Plan file | Wave | Depends on | Owns |
|---|---|---|---|
| `01-WS01-foundation-shared-contracts.md` | 0 | — | root config, `packages/shared/**`, `packages/testkit/**`, firebase.json skeleton |
| `02-WS02-firestore-data-layer.md` | 1 | WS01 | `firestore.rules`, `firestore.indexes.json` (verbatim §4.13/§4.15), `functions/src/data/**` |
| `03-WS03-backend-function-infra.md` | 1 | WS01 | `functions/src/lib/**`, `functions/src/index.ts` (frozen aggregator) + stub barrels, App Check wrapper |
| `04-WS04-engine-moveprovider.md` | 1 | WS01 | `packages/engine/**` (node + browser entries, FakeMoveProvider) |
| `05-WS05-frontend-design-system-shell.md` | 1 | WS01 | `apps/web/**` base (`src/ui`, `src/app`, `src/api`, `src/state`, `src/assets`), App Check init, analytics util |
| `06-WS06-auth-accounts.md` | 2 | WS01-03,05,08 | `functions/src/auth/**` (+barrel), `apps/web/src/features/auth/**`, `profile*` callables + calibration |
| `07-WS07-puzzle-pipeline-content.md` | 2 | WS01-03 | `scripts/ingest-puzzles/**`, `functions/src/content/**` (+barrel) |
| `08-WS08-play-analysis-backend.md` | 2 | WS01-04,07,09 | `functions/src/play/**`, `functions/src/analysis/**` (+barrels) |
| `09-WS09-llm-tutor-nova.md` | 2 | WS01-03 | `functions/src/tutor/**` (+barrel; ships tutorLabelMistake) |
| `10-WS10-learning-scheduler-backend.md` | 2 | WS01-03,07 | `functions/src/learning/**` (+barrel) |
| `11-WS11-pages-play-analysis.md` | 3 | WS05,04,08 | `apps/web/src/features/play/**`, `.../analysis/**` |
| `12-WS12-pages-learn-drill-review.md` | 3 | WS05,07,09,10 | `apps/web/src/features/learn/**`, `.../drill/**`, `.../review/**` |
| `13-WS13-pages-home-onboarding-profile-settings.md` | 3 | WS05,06,08,10 | `apps/web/src/features/home/**`, `.../onboarding/**`, `.../profile/**`, `.../settings/**` (+ licenses screen) |
| `14-WS14-cicd-e2e-deploy-observability.md` | 4 | all | `.github/workflows/**`, `e2e/**`, deploy config, `functions/src/ops/**` (+barrel), `opsLogEvent`, COOP/COEP headers |

*(Decision log: `REMEDIATIONS.md`. Spec: `PRD.md` + Appendix A.)*

## Collision-avoidance contracts (REM-A)

- **Functions registry:** `functions/src/index.ts` (WS03) is a frozen aggregator that
  re-exports the per-domain barrels (`./auth`, `./content`, `./play`, `./analysis`, `./tutor`,
  `./learning`, `./ops`). WS03 stubs every barrel in Wave 1 so it typechecks; each domain
  agent fills only its own barrel + modules.
- **Firestore rules/indexes:** WS02 authors `firestore.rules`/`firestore.indexes.json`
  verbatim from PRD §4.13/§4.15 in Wave 1 (they fully specify the puzzles index, `fsrs.due`,
  `validSettings`, ops denials). Any later need is a WS02 change-request, not a cross-edit.
- **Cross-domain calls:** consume by **type from `@chessiant/shared` + dependency injection**
  (e.g. WS08 receives `tutorLabelMistake` as an injected fn), never by importing another
  plan's source.

## The linchpins (WS01)

`@chessiant/shared`: `types.ts`, `dto.ts` (DEC-Q endpoints + `ErrorEnvelope`/`ErrorCode`
per §7.2 + `PuzzleServeDTO` + `SessionItem` w/ embedded `puzzle` + `CurriculumItem`/
`WeaknessReportRow`), `contracts.ts` (`MoveProvider` + `LLMProvider` per §11.2 +
`LabelMistakeFn`), `concepts.ts` (seed + `unclassified`), `theme.ts`, `paths.ts`, `fsrs.ts`,
`schemas.ts` (zod), `lichessThemes.ts` (theme-vocab snapshot), `DEFAULT_SETTINGS`.
`@chessiant/testkit`: emulator harness, MSW, `FakeLLMProvider`, re-exported `FakeMoveProvider`,
and the committed fixtures (tiny puzzle set with `movesUci`, FENs, sample `GameAnalysis`/profile).
**WS01 typecheck must be green before Wave 1.**

## Conventions

- **TDD:** write failing test → run (FAIL) → minimal impl → run (PASS) → commit (Conventional Commits).
- **Test layers:** backend → Vitest on the **Firebase Emulator Suite** with **`@chessiant/testkit`**
  fakes/fixtures (never live LLM/engine/dump; gate live smoke tests behind an env flag).
  Frontend → Vitest + Testing Library + MSW. E2E → Playwright (WS14), **hermetic** against the
  emulator + testkit fixtures + fakes (REM-F3).
- **Endpoint names** per DEC-Q; every function uses the WS03 wrapper (auth + App Check + error
  envelope + rate limit + idempotency). **Firestore writes** obey Appendix-A ownership (client
  may write only `users/{uid}.settings`).
- **Per-feature layout:** `features/<x>/{components,hooks,api,routes,__tests__}`; import shared UI from `@/ui`.
- **No cross-ownership edits.** Add shared symbols to `@chessiant/shared` (WS01).

## Integration checkpoints (each wave boundary)

```bash
pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test && pnpm --filter web build
```
All green → merge the wave → start the next.

## Whole-app Definition of Done (the "one go" runbook)

1. `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` — all green (uses testkit fixtures + emulator; no live services).
2. `pnpm --filter web build` succeeds.
3. `pnpm e2e` (Playwright, hermetic) passes the happy path: **sign in → battle an evil alien →
   view Nova's debrief → do a lesson + drill → see the profile update.**
4. `firebase deploy` config validates (hosting + functions + rules + indexes).
5. (Operator, separate) `scripts/ingest-puzzles` has loaded the real puzzle subset into the project.

When 1–4 hold (and 5 for a live environment), Chessiant is built and runnable end-to-end.
