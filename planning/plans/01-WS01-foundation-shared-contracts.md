# WS01 — Foundation & Shared Contracts Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** Wave −1 operator bootstrap (REM-F1) only — a human creates the Firebase project(s), enables Auth/Firestore/Functions/Hosting, sets Secret Manager secrets and App Check, per the orchestration checklist. **No agent plan depends on WS01's outputs being green before WS01 starts, and WS01 needs no real Firebase project or keys** (all WS01 work is pure-TS + Vitest, no emulator, no deploy). WS01 IS Wave 0 (serial, blocking): it establishes the pnpm workspace, the linchpin package `@chessiant/shared`, AND the shared test-infrastructure package `@chessiant/testkit` (REM-B2). No other plan (WS02–WS14) starts until `pnpm install && pnpm -r typecheck && pnpm -r test` is green here. Every downstream plan consumes types/DTOs/interfaces/paths/defaults from `@chessiant/shared` and fakes/fixtures/harness from `@chessiant/testkit`.

**Goal:** Stand up the Chessiant monorepo skeleton (pnpm workspaces, TypeScript 5 strict, ESLint/Prettier, a `firebase.json` skeleton) and author the two linchpin packages: `@chessiant/shared` — the canonical TypeScript types, request/response DTOs, provider interfaces, runtime config types, default factories, the seeded concept taxonomy, the villain roster contract, design tokens, Firestore path helpers, the FSRS serialization converter, the committed Lichess-theme vocabulary snapshot, and Zod request schemas — and `@chessiant/testkit` — the shared Firebase emulator harness, MSW server factory, `FakeLLMProvider`, and the committed canonical fixtures (deterministic puzzle set, sample `GameAnalysis`, sample `PlayerProfile`) — so that every other workstream builds and tests against one drift-free contract with one shared fake/fixture home.

**Architecture:** A pnpm-workspace monorepo with two workspace packages authored here (`packages/shared`, `packages/testkit`). The empty `packages/engine` placeholder is NOT created by WS01 — WS04 owns it (and exports `FakeMoveProvider`, which `@chessiant/testkit` re-exports per REM-B2). `@chessiant/shared` is a pure-TS library with **no runtime dependency on firebase or react** (it imports `ts-fsrs` for the `Card`/`State`/`Rating` types, `firebase-admin`/`firebase` only as a `peerDependency` type-side for `Timestamp`, and `zod` for request schemas). `@chessiant/testkit` depends on `@chessiant/shared`, `@firebase/rules-unit-testing`, `firebase-admin`, `msw`, and (peer) `@chessiant/engine` (for the re-exported `FakeMoveProvider`); it is test-infrastructure only and is never bundled into the web app. All canonical type names, endpoint names (DEC-Q), Firestore paths, and enums come VERBATIM from PRD §4 + §7 + Appendix A, reconciled by the authoritative REM-x decisions where the PRD conflicted with itself. Both packages are built with `tsc` to `dist/` and consumed by `apps/web` and `functions/` via the workspace aliases `@chessiant/shared` and `@chessiant/testkit`.

**Tech Stack:** Node 20 LTS, pnpm, TypeScript 5 (strict), ESLint + `@typescript-eslint`, Prettier, Vitest (unit tests for shared + testkit), zod v3, ts-fsrs (MIT), `@firebase/rules-unit-testing` + `firebase-admin` (testkit emulator harness), `msw` (testkit web mock server), Firebase Emulator Suite config skeleton.

## Global Constraints

These apply to **every** task in this plan and every downstream plan; reconciled with the authoritative REMEDIATIONS (REM-x **override** any conflicting PRD/CONTRACTS text).

- **Stack pins:** Node 20; pnpm; TypeScript 5 `strict`; React 18; Vite 5; Tailwind CSS v4; TanStack Query v5; Zustand v4; Framer Motion (`motion`); react-chessboard v5 (MIT); chess.js v1 (BSD-2); ts-fsrs (MIT); firebase-admin/firebase-functions (2nd gen); Anthropic SDK (`@anthropic-ai/sdk`); Vitest + Testing Library + Playwright; MSW for web tests; `@firebase/rules-unit-testing` for the emulator harness; Firebase Emulator Suite (Auth + Firestore + Functions) for tests. LLM upper tier `claude-opus-4-8`, cheap tier `claude-haiku-4-5` (swappable via server config). LLM key server-side only. License watch: avoid chessground (GPL); react-chessboard is MIT; stockfish.js (GPL-3.0, WS04) ships its notice + a Licenses/About source link (REM-G4).
- **`@chessiant/shared` has NO runtime deps on firebase or react.** It may import `ts-fsrs` (values + types) and `zod` (values), and `firebase-admin/firestore` / `firebase/firestore` `Timestamp` **as a type only** through a thin local type alias so the package compiles without pulling firebase into a non-firebase consumer. The FSRS converter is parameterized over a `TimestampLike` so both SDKs satisfy it. The villain roster lives here as **data only** (`Villain` type WITHOUT any React `portrait` field + `villainForElo`); WS05 maps `villainId → portrait component` in its react-bearing `assets/characters/manifest.ts` (REM-G3).
- **`@chessiant/testkit` is test-infrastructure only** and is the SINGLE owned home (REM-B2) for: the Firebase emulator harness (`startEmulator`/`seedConcepts`/`seedPuzzles`/`clearFirestore`/`withEmulator`), the MSW server + DEC-Q handler factory for web tests, `FakeLLMProvider` (deterministic, fixture-driven, implements `LLMProvider`), and the committed fixtures under `packages/testkit/fixtures/` (a ~120-puzzle deterministic set WITH `movesUci` and valid themes spanning the seeded concepts, a sample `GameAnalysis`, a sample `PlayerProfile`, sample `SessionItem[]`, sample FENs, and the seeded concepts re-exported from `@chessiant/shared`). `FakeMoveProvider` is owned by WS04 in `packages/engine` and **re-exported through `@chessiant/testkit`** so consumers import both fakes from one place. No other plan invents its own fakes, harness, or fixtures. CI, the emulator seed, and the Playwright e2e use the committed testkit puzzle fixture — **never** the live Lichess dump (REM-F2/REM-F3).
- **Conventions (REM-G5):** TDD — each task = write failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). One Claude Code agent executes this plan via `superpowers:subagent-driven-development`; branch `feat/ws01-foundation`; integrate to `main` after Wave 0. An agent NEVER edits files outside this plan's ownership row; needed shared symbols are ADDED here (WS01 is the single owner of `@chessiant/shared` and `@chessiant/testkit`). Per-feature web layout `features/<x>/{components,hooks,api,routes,__tests__}` and the `src/ui` component library are WS05's concern, not WS01's.
- **Canonical names are load-bearing:** type names, endpoint names (DEC-Q), enum literals, and Firestore paths must match the PRD EXACTLY as reconciled by REM-x. Do not rename. In particular: the rate-limit error code is **`RESOURCE_EXHAUSTED`** (NOT `RATE_LIMITED`); the per-mistake labeler endpoint/type is **`tutorLabelMistake`** (NOT `labelMistake`); `LessonLevel` is the **string** union `'beginner'|'intermediate'|'advanced'` (the numeric `0|1|2|3` is the separate `ScaffoldLevel`); the seed concept array export is **`SEED_CONCEPTS`** (NOT `CONCEPT_SEED`); the ops doc types are **`RateLimitDoc`/`IdempotencyDoc`** (NOT `RateLimitBucket`/`IdempotencyKey`); the `Game` primary-key field is **`gameId`** (NOT `id`); `WorkedExample.caption` is canonical (NOT `seedCaption`). DTO/provider interfaces are copied verbatim from PRD §4/§7/§8/§11 as reconciled by REM-C1..C9.
- **This plan's ownership row (no other plan edits these):** repo root config (`package.json`, `pnpm-workspace.yaml`, `tsconfig.base.json`, `.eslintrc.cjs`, `.prettierrc`, `.editorconfig`, `.gitignore`, `.nvmrc`), `packages/shared/**`, `packages/testkit/**`, the `firebase.json` skeleton, and `.firebaserc`. WS01 OWNS the full `firebase.json` file content; WS02 supplies the firestore-block VALUES (the `firestore.rules` / `firestore.indexes.json` filenames) for WS01 to reference, and WS14 supplies the `hosting.headers` VALUES (REM-G2: single-thread stockfish ⇒ no COOP/COEP; headers optional/off by default) — **only WS01 hand-edits `firebase.json`**, and WS14's CI `--check` enforces equality with its headers fragment. WS01 does **not** create `firestore.rules` or `firestore.indexes.json` (WS02), `functions/**` (WS02/03/06–10/14), `apps/web/**` (WS05/11–13), or `packages/engine/**` (WS04). WS01 does NOT own the Functions export registry — `functions/src/index.ts` and per-domain barrels are owned per REM-A1 by WS03 + the Wave-2 domains; WS01 only authors the `LabelMistakeFn` **type** that those barrels are typed against.
- **Definition of Done (whole app, stated for context):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green (via the `@chessiant/testkit` harness); `pnpm --filter web build` succeeds; hermetic Playwright happy-path e2e green (testkit puzzle fixture + `FakeLLMProvider` + `FakeMoveProvider`, REM-F3); `firebase deploy` config validated. **WS01's local DoD:** `pnpm install`, then for each of `@chessiant/shared` and `@chessiant/testkit`: `typecheck`, `lint`, `test`, and `build` all green; plus the root `verify:themes` script passes against the committed theme-vocabulary snapshot.

---

## File Structure

Every file WS01 creates (all within this plan's ownership):

```
chessiant/
  package.json                         # workspace root: scripts (dev/build/test/lint/typecheck/emulators/verify:themes/test:emulator), devDeps, packageManager
  pnpm-workspace.yaml                  # packages: ["packages/*", "apps/*", "functions"]
  tsconfig.base.json                   # shared strict compiler opts; path aliases @chessiant/shared, @chessiant/testkit
  .eslintrc.cjs                        # root ESLint (typescript-eslint, no-floating-promises etc.)
  .prettierrc                          # Prettier config
  .editorconfig
  .gitignore
  .nvmrc                               # 20
  firebase.json                        # emulators (auth/firestore/functions) + hosting + functions skeleton; references firestore.rules / firestore.indexes.json (WS02 values); hosting.headers reserved for WS14 values (REM-G2)
  .firebaserc                          # default project alias (chessiant-dev) placeholder

  packages/shared/
    package.json                       # name "@chessiant/shared", build/test/typecheck/lint scripts, deps: ts-fsrs, zod; peer: firebase-admin, firebase
    tsconfig.json                      # extends ../../tsconfig.base.json; composite build to dist/
    vitest.config.ts                   # Vitest unit config for shared
    src/
      index.ts                         # re-exports every module
      enums.ts                         # all canonical enums/string-literal unions (Classification, ConceptCategory, CoachTone, GameSource, AnalysisJobStatus, MasteryState, PreferredColor, ErrorCode w/ RESOURCE_EXHAUSTED, LessonLevel string union, ScaffoldLevel numeric, FsrsGrade, etc.)
      types.ts                         # User, UserSettings, PlayerProfile, RatingState, ConceptStrength, CalibrationResult, Concept, Puzzle, PuzzleServeDTO, Game (gameId pk), GameAnalysis, AnalyzedMove (+san), Mistake, ConceptCard (+cleanSolves), Lesson, LessonServeDTO, WorkedExample (caption), DrillAttempt, SeenPuzzle, AnalysisJob, ReviewLog, RateLimitDoc, IdempotencyDoc, LlmUsageDay, LlmUsageRecord, MetricsDay, DeletionJob, Villain
      fsrs.ts                          # FsrsSerialized type + TimestampLike + serializeCard/deserializeCard converter (DEC-O)
      dto.ts                           # every request/response DTO keyed to DEC-Q endpoint names + ErrorEnvelope + SessionItem (puzzle embed) + SSE LessonStreamFrame union + CurriculumItem/WeaknessReportRow/DrillSessionVM
      contracts.ts                     # MoveProvider + LLMProvider interfaces (§8/§11.2) + TierConfig/TierSpec + LabelMistakeFn (REM-C2) + AppConfig/LLMTierConfig/MoveProviderConfig/FeatureFlags runtime-config types (§13.2.2)
      defaults.ts                      # DEFAULT_SETTINGS + EMPTY_PLAYER_PROFILE factory (REM-B3)
      concepts.ts                      # seed Concept[] = SEED_CONCEPTS (§12.1 taxonomy + unclassified sentinel, DEC-G/DEC-V)
      lichessThemes.ts                 # committed Lichess theme-vocabulary snapshot (REM-F2); verify:themes asserts against THIS, never the live dump
      villains.ts                      # Villain roster data + villainForElo (react-free contract; portraits owned by WS05) (§5.4.5)
      paths.ts                         # Firestore path helpers for the Appendix-A canonical layout
      theme.ts                         # design tokens (PRD §5.4 cosmic palette, type scale, radii, motion) + contrastRatio
      schemas.ts                       # zod request schemas mirroring dto.ts request types (used by WS03 validate())
    test/
      exports.test.ts                  # index re-export surface sanity + enum value sets
      types.test.ts                    # canonical type field-set assertions (incl. gameId, AnalyzedMove.san, ConceptCard.cleanSolves)
      fsrs.test.ts                     # serialize/deserialize round-trip incl learning_steps (DEC-O)
      dto.test.ts                      # DTO surface incl SessionItem.puzzle, tutorCoachMistake union, tutorLabelMistake, SSE frames, CurriculumItem
      contracts.test.ts               # MoveProvider/LLMProvider/TierConfig/LabelMistakeFn/AppConfig surface
      defaults.test.ts                 # DEFAULT_SETTINGS key set + EMPTY_PLAYER_PROFILE cold-start shape
      concepts.test.ts                 # seed integrity: ids, sentinel, prereq DAG, theme-vocab, map-key regex
      lichessThemes.test.ts            # snapshot contains all SEEDED_LICHESS_THEMES (verify:themes basis)
      villains.test.ts                 # band→villain mapping correctness + react-free shape
      paths.test.ts                    # path helper correctness against Appendix-A
      theme.test.ts                    # token presence + WCAG contrast pairs (§5.4.1 table)
      schemas.test.ts                  # zod schemas accept valid / reject invalid sample payloads

  packages/testkit/
    package.json                       # name "@chessiant/testkit", build/test/typecheck/lint scripts; deps: @chessiant/shared, @firebase/rules-unit-testing, firebase-admin, msw; peer: @chessiant/engine (optional)
    tsconfig.json                      # extends ../../tsconfig.base.json
    vitest.config.ts                   # Vitest unit config for testkit
    fixtures/
      puzzles.sample.json              # ~120 deterministic Puzzle docs WITH movesUci, valid themes spanning SEED_CONCEPTS, ratingBand+rand (REM-B2/REM-F2)
      gameAnalysis.sample.json         # one canonical GameAnalysis (per-move + mistakes) for WS08/WS11 tests
      playerProfile.sample.json        # one canonical PlayerProfile (post-analysis) for WS11/WS13 tests
      sessionItems.sample.json         # canonical SessionItem[] (drill + lesson)
      fens.sample.json                 # named SAMPLE_FENS
    src/
      index.ts                         # re-exports harness, fakes, fixtures, MSW
      emulator.ts                      # startEmulator/withEmulator/clearFirestore/seedConcepts/seedPuzzles (ports from firebase.json)
      fakeLLMProvider.ts               # FakeLLMProvider implements LLMProvider (deterministic, fixture-driven)
      moveProvider.ts                  # re-export of FakeMoveProvider from @chessiant/engine (WS04)
      msw.ts                           # makeMswServer() + DEC-Q handler factory typed against @chessiant/shared DTOs
      fixtures.ts                      # typed loaders: SAMPLE_PUZZLES, SAMPLE_GAME_ANALYSIS, SAMPLE_PLAYER_PROFILE, SAMPLE_SESSION_ITEMS, SAMPLE_FENS, re-export SEED_CONCEPTS
    test/
      emulator.test.ts                 # harness seeds/clears against the Firestore emulator
      fakeLLMProvider.test.ts          # fake satisfies LLMProvider + deterministic output
      fixtures.test.ts                 # every SAMPLE_PUZZLES doc is a valid Puzzle w/ movesUci + theme in SEEDED_LICHESS_THEMES
      msw.test.ts                      # handler factory returns DTO-shaped responses
```

---

## Task 1: Workspace root scaffolding (pnpm + TS base + lint/format)

**Files:**
- Create: `package.json`
- Create: `pnpm-workspace.yaml`
- Create: `tsconfig.base.json`
- Create: `.eslintrc.cjs`
- Create: `.prettierrc`
- Create: `.editorconfig`
- Create: `.gitignore`
- Create: `.nvmrc`
- Test: (verification command only — no unit test file for pure config; the test is a successful `pnpm install` + `pnpm -r typecheck` no-op)

**Interfaces:**
- Consumes: nothing.
- Produces: the workspace aliases `@chessiant/shared` and `@chessiant/testkit` (resolved via `pnpm-workspace.yaml`), the strict `tsconfig.base.json` every package extends, and the root scripts `pnpm -r typecheck|lint|test|build` plus `verify:themes` and `test:emulator` (concrete definitions added here so WS14's CI gate has real hooks — addressing the followability finding that these root scripts were assumed-but-unowned) that later plans rely on.

- [ ] **Step 1: Write the failing verification**

There is no unit test for raw config; the failing condition is that `pnpm install` cannot resolve the workspace. Record the expected command and its current failure:

Run: `pnpm -v`
Expected before any files exist: a pnpm version prints (pnpm must be installed; if not, `corepack enable pnpm`). Then `pnpm install` in an empty dir errors `No package.json found`.

- [ ] **Step 2: Create the root config files**

`package.json`:
```json
{
  "name": "chessiant",
  "private": true,
  "version": "0.0.0",
  "packageManager": "pnpm@9.12.0",
  "engines": { "node": ">=20 <21" },
  "scripts": {
    "build": "pnpm -r build",
    "typecheck": "pnpm -r typecheck",
    "lint": "pnpm -r lint",
    "test": "pnpm -r test",
    "dev": "echo \"dev orchestration is added by WS05/WS14\" && exit 0",
    "emulators": "firebase emulators:start",
    "verify:themes": "pnpm --filter @chessiant/shared exec node --input-type=module -e \"import('./dist/index.js').then(s=>{const bad=[...new Set(s.SEED_CONCEPTS.filter(c=>c.active).flatMap(c=>c.lichessThemes))].filter(t=>!s.LICHESS_THEME_VOCAB.includes(t));if(bad.length){console.error('verify:themes FAIL — themes not in committed vocab:',bad);process.exit(1)}console.log('verify:themes OK')})\"",
    "test:emulator": "pnpm --filter @chessiant/testkit test"
  },
  "devDependencies": {
    "typescript": "^5.5.4",
    "eslint": "^8.57.0",
    "@typescript-eslint/parser": "^7.18.0",
    "@typescript-eslint/eslint-plugin": "^7.18.0",
    "prettier": "^3.3.3",
    "vitest": "^2.0.5"
  }
}
```

> **`verify:themes` (REM-F2):** This is the merge-blocking CI gate WS14 invokes (`pnpm run verify:themes`). It asserts every active seed concept's `lichessThemes` value exists in the **committed** `LICHESS_THEME_VOCAB` snapshot (`packages/shared/src/lichessThemes.ts`, Task 9) — NEVER the multi-GB live dump. It runs against the built `dist/`, so Task 12's build must precede it in CI. **`test:emulator` (REM-F3):** WS14's emulator-suite gate runs `@chessiant/testkit`'s harness tests; the per-domain emulator suites (WS02/03/06–10) also run via the testkit harness.

`pnpm-workspace.yaml`:
```yaml
packages:
  - "packages/*"
  - "apps/*"
  - "functions"
```

`tsconfig.base.json`:
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "lib": ["ES2022"],
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "noFallthroughCasesInSwitch": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true,
    "composite": true,
    "baseUrl": ".",
    "paths": {
      "@chessiant/shared": ["packages/shared/src/index.ts"],
      "@chessiant/shared/*": ["packages/shared/src/*"],
      "@chessiant/testkit": ["packages/testkit/src/index.ts"],
      "@chessiant/testkit/*": ["packages/testkit/src/*"]
    }
  }
}
```

`.eslintrc.cjs`:
```js
/* eslint root config for the monorepo */
module.exports = {
  root: true,
  parser: '@typescript-eslint/parser',
  parserOptions: { ecmaVersion: 2022, sourceType: 'module' },
  plugins: ['@typescript-eslint'],
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
  ],
  env: { node: true, es2022: true },
  ignorePatterns: ['dist/', 'node_modules/', '*.cjs'],
  rules: {
    '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
    '@typescript-eslint/consistent-type-imports': 'warn',
  },
};
```

`.prettierrc`:
```json
{
  "singleQuote": true,
  "semi": true,
  "printWidth": 100,
  "trailingComma": "all",
  "arrowParens": "always"
}
```

`.editorconfig`:
```ini
root = true

[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
indent_style = space
indent_size = 2
trim_trailing_whitespace = true
```

`.gitignore`:
```gitignore
node_modules/
dist/
*.tsbuildinfo
coverage/
.firebase/
firebase-debug.log
firestore-debug.log
ui-debug.log
.env
.env.*
!.env.example
.DS_Store
```

`.nvmrc`:
```
20
```

- [ ] **Step 3: Run install + typecheck no-op to verify the workspace resolves**

Run: `pnpm install`
Expected: completes; creates `pnpm-lock.yaml` and `node_modules`. (No packages yet besides the root devDeps; `pnpm -r typecheck` is a no-op until Task 2.)

Run: `pnpm -r typecheck`
Expected: PASS with no package matched (exit 0). If it errors, fix the workspace config.

- [ ] **Step 4: Commit**

```bash
git add package.json pnpm-workspace.yaml tsconfig.base.json .eslintrc.cjs .prettierrc .editorconfig .gitignore .nvmrc pnpm-lock.yaml
git commit -m "chore: scaffold pnpm workspace with strict TS, eslint, prettier"
```

---


## Task 2: `@chessiant/shared` package skeleton + first export + Vitest

**Files:**
- Create: `packages/shared/package.json`
- Create: `packages/shared/tsconfig.json`
- Create: `packages/shared/vitest.config.ts`
- Create: `packages/shared/src/index.ts`
- Create: `packages/shared/src/enums.ts`
- Test: `packages/shared/test/exports.test.ts`

**Interfaces:**
- Consumes: `tsconfig.base.json` (Task 1).
- Produces: the package `@chessiant/shared` with build/typecheck/lint/test scripts, and the canonical enums/string-literal unions every later task and plan imports:
  - `export type Classification = 'best' | 'good' | 'inaccuracy' | 'mistake' | 'blunder';`
  - `export type ConceptCategory = 'tactic' | 'strategy' | 'endgame' | 'opening';`
  - `export type CoachTone = 'concise' | 'encouraging' | 'technical';`
  - `export type GameSource = 'play';`
  - `export type PreferredColor = 'white' | 'black' | 'random';`
  - `export type GameResult = 'white' | 'black' | 'draw';`
  - `export type PlayerColor = 'white' | 'black';`
  - `export type SideToMove = 'w' | 'b';`
  - `export type AnalysisJobStatus = 'queued' | 'analyzing' | 'labeling' | 'profiling' | 'complete' | 'failed';`
  - `export type MasteryState = 'learning' | 'reviewing' | 'mastered';`
  - `export type FsrsGrade = 'Again' | 'Hard' | 'Good' | 'Easy';`
  - `export type LessonLevel = 'beginner' | 'intermediate' | 'advanced';` **(REM-C7 — string union; the numeric axis is `ScaffoldLevel`, never conflate)**
  - `export type ScaffoldLevel = 0 | 1 | 2 | 3;`
  - `export type Termination = 'checkmate' | 'resignation' | 'stalemate' | 'timeout' | 'draw-agreed' | 'insufficient-material' | 'threefold' | 'fifty-move' | 'abandoned';`
  - `export type ErrorCode = 'UNAUTHENTICATED' | 'PERMISSION_DENIED' | 'INVALID_ARGUMENT' | 'NOT_FOUND' | 'ALREADY_EXISTS' | 'FAILED_PRECONDITION' | 'RESOURCE_EXHAUSTED' | 'DEADLINE_EXCEEDED' | 'UNAVAILABLE' | 'INTERNAL';` **(REM-C1 — §7.2 verbatim; uses `RESOURCE_EXHAUSTED`, NEVER `RATE_LIMITED`; this is the ONE canonical set every consumer imports — WS03 `ERROR_STATUS_MAP`, WS05 `errorCopy`, WS06 envelopes, WS13 all import THIS, never re-declare)**

- [ ] **Step 1: Write the failing test**

`packages/shared/test/exports.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import * as shared from '../src/index';

describe('@chessiant/shared enums', () => {
  it('re-exports the canonical enum value sets via const tuples', () => {
    expect(shared.CLASSIFICATIONS).toEqual([
      'best', 'good', 'inaccuracy', 'mistake', 'blunder',
    ]);
    expect(shared.ANALYSIS_JOB_STATUSES).toEqual([
      'queued', 'analyzing', 'labeling', 'profiling', 'complete', 'failed',
    ]);
    // REM-C1: RESOURCE_EXHAUSTED is the rate-limit code; RATE_LIMITED must NOT exist
    expect(shared.ERROR_CODES).toContain('RESOURCE_EXHAUSTED');
    expect(shared.ERROR_CODES).not.toContain('RATE_LIMITED');
    expect(shared.ERROR_CODES).toHaveLength(10);
    expect(shared.MASTERY_STATES).toEqual(['learning', 'reviewing', 'mastered']);
    expect(shared.COACH_TONES).toEqual(['concise', 'encouraging', 'technical']);
    expect(shared.LESSON_LEVELS).toEqual(['beginner', 'intermediate', 'advanced']);
    expect(shared.SCAFFOLD_LEVELS).toEqual([0, 1, 2, 3]);
    expect(shared.FSRS_GRADES).toEqual(['Again', 'Hard', 'Good', 'Easy']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test`
Expected: FAIL — `@chessiant/shared` not yet a package / `src/index` not found.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/package.json`:
```json
{
  "name": "@chessiant/shared",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "main": "./dist/index.js",
  "module": "./dist/index.js",
  "types": "./dist/index.d.ts",
  "exports": {
    ".": { "types": "./dist/index.d.ts", "import": "./dist/index.js" },
    "./*": { "types": "./dist/*.d.ts", "import": "./dist/*.js" }
  },
  "scripts": {
    "build": "tsc -p tsconfig.json",
    "typecheck": "tsc -p tsconfig.json --noEmit",
    "lint": "eslint \"src/**/*.ts\" \"test/**/*.ts\"",
    "test": "vitest run"
  },
  "dependencies": {
    "ts-fsrs": "^4.6.1",
    "zod": "^3.23.8"
  },
  "peerDependencies": {
    "firebase": "^10.13.0",
    "firebase-admin": "^12.5.0"
  },
  "peerDependenciesMeta": {
    "firebase": { "optional": true },
    "firebase-admin": { "optional": true }
  },
  "devDependencies": {
    "vitest": "^2.0.5"
  }
}
```

`packages/shared/tsconfig.json`:
```json
{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": {
    "outDir": "dist",
    "rootDir": "src",
    "tsBuildInfoFile": "dist/.tsbuildinfo"
  },
  "include": ["src/**/*.ts"],
  "exclude": ["dist", "node_modules", "test"]
}
```

`packages/shared/vitest.config.ts`:
```ts
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    include: ['test/**/*.test.ts'],
  },
});
```

`packages/shared/src/enums.ts` — the canonical literal-union types plus runtime const tuples (the tuples back zod schemas and the tests; types are derived from them so they cannot drift):
```ts
// Canonical enums / string-literal unions. Values copied VERBATIM from PRD §4/§7/§12,
// reconciled by REM-C1 (ErrorCode) and REM-C7 (LessonLevel vs ScaffoldLevel).
// Each is a `const` tuple plus a derived type so the runtime list and the type never drift.

export const CLASSIFICATIONS = ['best', 'good', 'inaccuracy', 'mistake', 'blunder'] as const;
export type Classification = (typeof CLASSIFICATIONS)[number];

export const CONCEPT_CATEGORIES = ['tactic', 'strategy', 'endgame', 'opening'] as const;
export type ConceptCategory = (typeof CONCEPT_CATEGORIES)[number];

export const COACH_TONES = ['concise', 'encouraging', 'technical'] as const;
export type CoachTone = (typeof COACH_TONES)[number];

export const GAME_SOURCES = ['play'] as const;
export type GameSource = (typeof GAME_SOURCES)[number];

export const PREFERRED_COLORS = ['white', 'black', 'random'] as const;
export type PreferredColor = (typeof PREFERRED_COLORS)[number];

export const GAME_RESULTS = ['white', 'black', 'draw'] as const;
export type GameResult = (typeof GAME_RESULTS)[number];

export const PLAYER_COLORS = ['white', 'black'] as const;
export type PlayerColor = (typeof PLAYER_COLORS)[number];

export const SIDES_TO_MOVE = ['w', 'b'] as const;
export type SideToMove = (typeof SIDES_TO_MOVE)[number];

export const ANALYSIS_JOB_STATUSES = [
  'queued', 'analyzing', 'labeling', 'profiling', 'complete', 'failed',
] as const;
export type AnalysisJobStatus = (typeof ANALYSIS_JOB_STATUSES)[number];

export const MASTERY_STATES = ['learning', 'reviewing', 'mastered'] as const;
export type MasteryState = (typeof MASTERY_STATES)[number];

export const FSRS_GRADES = ['Again', 'Hard', 'Good', 'Easy'] as const;
export type FsrsGrade = (typeof FSRS_GRADES)[number];

// REM-C7: LessonLevel is the STRING union (also the lessons/{conceptId__level} doc-id token).
export const LESSON_LEVELS = ['beginner', 'intermediate', 'advanced'] as const;
export type LessonLevel = (typeof LESSON_LEVELS)[number];

export const TERMINATIONS = [
  'checkmate', 'resignation', 'stalemate', 'timeout', 'draw-agreed',
  'insufficient-material', 'threefold', 'fifty-move', 'abandoned',
] as const;
export type Termination = (typeof TERMINATIONS)[number];

// ErrorCode (PRD §7.2, REM-C1). The ONE canonical 10-member set. Rate-limit code is
// RESOURCE_EXHAUSTED (NOT RATE_LIMITED). Every wrapper/client imports this; no re-declaration.
export const ERROR_CODES = [
  'UNAUTHENTICATED', 'PERMISSION_DENIED', 'INVALID_ARGUMENT', 'NOT_FOUND',
  'ALREADY_EXISTS', 'FAILED_PRECONDITION', 'RESOURCE_EXHAUSTED',
  'DEADLINE_EXCEEDED', 'UNAVAILABLE', 'INTERNAL',
] as const;
export type ErrorCode = (typeof ERROR_CODES)[number];

// REM-C7: ScaffoldLevel is the NUMERIC axis (DEC-M ladder), distinct from LessonLevel.
export const SCAFFOLD_LEVELS = [0, 1, 2, 3] as const;
export type ScaffoldLevel = (typeof SCAFFOLD_LEVELS)[number];

export const SESSION_ITEM_KINDS = ['lesson', 'drill'] as const;
export type SessionItemKind = (typeof SESSION_ITEM_KINDS)[number];

export const SESSION_ITEM_SOURCES = ['due', 'weak', 'curriculum'] as const;
export type SessionItemSource = (typeof SESSION_ITEM_SOURCES)[number];

export const GAME_STATUSES = ['finished'] as const;
export type GameStatus = (typeof GAME_STATUSES)[number];

// SessionItem mode (REM-C8 / deps finding): single-concept drill vs the due-mission session.
export const SESSION_MODES = ['mission', 'concept'] as const;
export type SessionMode = (typeof SESSION_MODES)[number];
```

`packages/shared/src/index.ts`:
```ts
export * from './enums';
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/shared test`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared pnpm-lock.yaml
git commit -m "feat(shared): scaffold @chessiant/shared package with canonical enums"
```

---

## Task 3: Canonical data types (`types.ts`)

**Files:**
- Create: `packages/shared/src/types.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './types';`)
- Test: `packages/shared/test/types.test.ts`

**Interfaces:**
- Consumes: all enums from Task 2; `FsrsSerialized` is forward-referenced and lands in Task 4 (`types.ts` imports it from `./fsrs`). To avoid a Task ordering hazard, `types.ts` declares a local `import type { FsrsSerialized } from './fsrs';` — Task 4 creates that file. Sequence Task 4 before this task's typecheck passes, OR temporarily inline `FsrsSerialized` here and remove in Task 4. **Chosen approach: do Task 4 first if executing strictly; if executing in number order, this task's `pnpm typecheck` will fail on the missing `./fsrs` import until Task 4 lands — so this task's Step 4 only runs `vitest` (which uses esbuild and tolerates the type-only import) and the full `typecheck` gate is asserted at the end of Task 4.** (The executor must run Task 4 immediately after Task 3.)
- Produces: every canonical entity type used across the app. Exact shapes below come VERBATIM from PRD §4, reconciled by REM-x and the deps/followability findings:
  - **`Game.gameId`** is the primary-key field (NOT `id`) — reconciles with `GameAnalysis.gameId`/`AnalysisJob.gameId`; WS08 reads/writes `game.gameId` (deps finding "WS01 Game.id ↔ WS05/WS11/WS13 Game.gameId").
  - **`AnalyzedMove.san`** is added so the analysis UI (WS11) renders SAN from persisted data (deps finding "WS11 AnalyzedMove (san…)"); WS08 populates it in `analyzeGame`.
  - **`ConceptCard.cleanSolves: number`** is added — the DEC-M scaffold-ladder driver WS10/WS05 read (`scaffoldFor`) and WS10 increments on a clean solve (deps/followability findings; §12.7).
  - **`LlmUsageRecord`** (§13.3.4) is added so WS03's wrapper and WS14's metrics lib share one shape (REM-E4 / deps finding "LlmUsageRecord both consume from WS01 that WS01 never exports").
  - Ops doc types are **`RateLimitDoc`/`IdempotencyDoc`** (NOT `RateLimitBucket`/`IdempotencyKey`) — WS02/WS03 import these names (deps + followability findings).

- [ ] **Step 1: Write the failing test**

`packages/shared/test/types.test.ts`:
```ts
import { describe, it, expect, expectTypeOf } from 'vitest';
import type {
  User, UserSettings, PlayerProfile, RatingState, ConceptStrength, CalibrationResult,
  Concept, Puzzle, PuzzleServeDTO, Game, GameAnalysis, AnalyzedMove, Mistake,
  ConceptCard, Lesson, LessonServeDTO, WorkedExample, DrillAttempt, SeenPuzzle,
  AnalysisJob, ReviewLog, RateLimitDoc, IdempotencyDoc, LlmUsageDay, LlmUsageRecord,
  MetricsDay, DeletionJob,
} from '../src/index';

describe('canonical types compile and have the documented fields', () => {
  it('UserSettings has exactly the DEC-P key set', () => {
    const s: UserSettings = {
      boardTheme: 'classic', pieceSet: 'cburnett', showCoordinates: true,
      showLegalMoveHints: true, soundEnabled: true, confirmMoveOnDrop: false,
      autoPromoteQueen: true, preferredColor: 'random', personalizeLearning: false,
      coachTone: 'encouraging', dailyReviewGoal: 10, selfReportedRating: null,
      locale: 'en', emailOptIn: false,
    };
    expect(Object.keys(s).sort()).toEqual([
      'autoPromoteQueen', 'boardTheme', 'coachTone', 'confirmMoveOnDrop',
      'dailyReviewGoal', 'emailOptIn', 'locale', 'personalizeLearning',
      'pieceSet', 'preferredColor', 'selfReportedRating', 'showCoordinates',
      'showLegalMoveHints', 'soundEnabled',
    ]);
  });

  it('Game uses gameId as its primary key (NOT id)', () => {
    expectTypeOf<Game>().toHaveProperty('gameId');
    // @ts-expect-error Game has no `id` field — reconciled to gameId
    expectTypeOf<Game>().toHaveProperty('id');
  });

  it('AnalyzedMove encodes mate per DEC-I (cp int|null + signed mate) and carries san', () => {
    const m: AnalyzedMove = {
      ply: 24, fenBefore: '8/8/8/8/8/8/8/8 w - - 0 1', playedUci: 'c4d5', bestUci: 'f3e5',
      san: 'cxd5', evalBeforeCp: 35, evalAfterCp: null, mateBefore: null, mateAfter: -3,
      winPctBefore: 53.2, winPctAfter: 0, classification: 'blunder',
    };
    expect(m.evalAfterCp).toBeNull();
    expect(m.mateAfter).toBe(-3);
    expect(m.san).toBe('cxd5');
  });

  it('ConceptCard carries cleanSolves (DEC-M scaffold driver) + mastery fields', () => {
    expectTypeOf<ConceptCard>().toHaveProperty('cleanSolves');
    expectTypeOf<ConceptCard>().toHaveProperty('qualifyingCount');
    expectTypeOf<ConceptCard>().toHaveProperty('mastered');
    expectTypeOf<ConceptCard>().toHaveProperty('fsrs');
  });

  it('PuzzleServeDTO carries no movesUci (DEC-C)', () => {
    const dto: PuzzleServeDTO = {
      puzzleId: '00sHx', fen: 'q3k1nr/8/8/8/8/8/8/5K2 b k - 0 17',
      sideToMove: 'b', ratingBand: '1200', themes: ['fork'],
    };
    // @ts-expect-error movesUci must NOT exist on the serve DTO
    dto.movesUci;
    expect(dto.puzzleId).toBe('00sHx');
  });

  it('RatingState is the canonical rating model (DEC-J)', () => {
    expectTypeOf<RatingState>().toHaveProperty('rating');
    expectTypeOf<RatingState>().toHaveProperty('rd');
    expectTypeOf<RatingState>().toHaveProperty('gamesRated');
    expectTypeOf<RatingState>().toHaveProperty('seeded');
  });

  it('LlmUsageRecord matches §13.3.4', () => {
    expectTypeOf<LlmUsageRecord>().toHaveProperty('estimatedUsd');
    expectTypeOf<LlmUsageRecord>().toHaveProperty('purpose');
    expectTypeOf<LlmUsageRecord>().toHaveProperty('tier');
  });

  it('exports the remaining entity + ops types', () => {
    // Type-only existence check; runtime no-op.
    type _Check = User | PlayerProfile | ConceptStrength | CalibrationResult |
      Concept | Puzzle | GameAnalysis | Mistake | Lesson | LessonServeDTO |
      WorkedExample | DrillAttempt | SeenPuzzle | AnalysisJob | ReviewLog |
      RateLimitDoc | IdempotencyDoc | LlmUsageDay | MetricsDay | DeletionJob;
    expect(true).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/types.test.ts`
Expected: FAIL — `types` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/types.ts` — copy these shapes verbatim from PRD §4.1–§4.12 (reconciled). All `Timestamp` fields are typed as the `TimestampLike` alias defined in Task 4's `fsrs.ts` (re-used here) so the package stays firebase-free; at the callable/JSON boundary these serialize to ISO strings (PRD §7.1) but the stored/in-memory canonical type is `TimestampLike`.

```ts
import type { FsrsSerialized, TimestampLike } from './fsrs';
import type {
  AnalysisJobStatus, Classification, CoachTone, ConceptCategory, FsrsGrade,
  GameResult, GameSource, GameStatus, LessonLevel, MasteryState, PlayerColor,
  PreferredColor, ScaffoldLevel, SideToMove, Termination,
} from './enums';

// ── §4.1 users/{uid} ──────────────────────────────────────────────────────────
export interface UserSettings {
  boardTheme: string;
  pieceSet: string;
  showCoordinates: boolean;
  showLegalMoveHints: boolean;
  soundEnabled: boolean;
  confirmMoveOnDrop: boolean;
  autoPromoteQueen: boolean;
  preferredColor: PreferredColor;
  personalizeLearning: boolean;
  coachTone: CoachTone;
  dailyReviewGoal: number;             // int 0..100
  selfReportedRating: number | null;   // int 400..2800 or null
  locale: string;                       // BCP-47; REM-G1: MVP is English-only, default 'en'
  emailOptIn: boolean;
}

export interface User {
  uid: string;
  email: string;
  displayName: string;
  photoURL: string | null;
  createdAt: TimestampLike;
  lastActiveAt: TimestampLike;
  settings: UserSettings;
  schemaVersion: number;
}

// ── §4.2 users/{uid}/profile/main ──────────────────────────────────────────────
export interface RatingState {
  rating: number;            // int, clamp [400,2800]
  rd: number;                // >= 0; cold-start 200
  gamesRated: number;        // int >= 0
  lastRatingPeriodAt: TimestampLike;
  seeded: boolean;
}

export interface ConceptStrength {
  conceptId: string;
  weaknessScore: number;     // 0..1, higher = weaker
  sampleCount: number;
  lastObservedAt: TimestampLike;
  sources: { games: number; drills: number };
}

export interface CalibrationResult {
  selfReportedRating: number | null;
  puzzleRatingEstimate: number | null;
  completedAt: TimestampLike;
}

export interface PlayerProfile {
  uid: string;
  rating: RatingState;
  estimatedRating: number | null;     // denormalized = rating.rating; null until gamesRated>=3 (DEC-J)
  ratingConfidence: number;           // denormalized = clamp(1 - rd/350, 0, 1)
  conceptStrengths: Record<string, ConceptStrength>;
  gamesAnalyzed: number;
  drillsCompleted: number;
  calibration: CalibrationResult | null;
  updatedAt: TimestampLike;
  schemaVersion: number;
}

// ── §4.3 users/{uid}/games/{gameId} ─────────────────────────────────────────────
// PK field is `gameId` (NOT `id`) — matches GameAnalysis.gameId / AnalysisJob.gameId.
export interface Game {
  gameId: string;                     // ULID
  uid: string;
  status: GameStatus;                 // 'finished' (MVP)
  pgn: string;
  movesUci: string[];
  result: GameResult;
  userColor: PlayerColor;
  botStrengthElo: number;             // int 400..3200
  startedAt: TimestampLike;
  endedAt: TimestampLike;
  termination: Termination;
  hadTakeback?: boolean;
  strengthOverridden?: boolean;
  source: GameSource;                 // 'play'
  schemaVersion: number;
}

// ── §4.4 users/{uid}/analysisJobs/{gameId} ──────────────────────────────────────
export interface AnalysisJob {
  gameId: string;
  uid: string;
  status: AnalysisJobStatus;
  error: string | null;
  attempts: number;
  createdAt: TimestampLike;
  updatedAt: TimestampLike;
  completedAt: TimestampLike | null;
  schemaVersion: number;
}

// ── §4.5 users/{uid}/gameAnalyses/{gameId} ──────────────────────────────────────
export interface AnalyzedMove {
  ply: number;
  fenBefore: string;
  playedUci: string;
  bestUci: string;
  san: string;                        // SAN of the played move (WS08 derives via chess.js); WS11 renders it
  evalBeforeCp: number | null;        // null on forced mate (DEC-I)
  evalAfterCp: number | null;
  mateBefore: number | null;          // signed
  mateAfter: number | null;
  winPctBefore: number;               // 0..100
  winPctAfter: number;
  classification: Classification;
}

export interface Mistake {
  gameId: string;
  ply: number;
  fenBefore: string;
  playedUci: string;
  bestUci: string;
  winPctDrop: number;                 // 0..100, >= 20 for a labeled mistake
  conceptId: string;                  // valid conceptId incl 'unclassified'
  confidence: number;                 // 0..1
  explanation: string;                // <= 1200 chars (canonical field; NOT 'rationale')
}

export interface GameAnalysis {
  gameId: string;
  uid: string;
  perMove: AnalyzedMove[];
  mistakes: Mistake[];
  acpl: number;
  accuracyPct: number;                // 0..100
  analyzedAt: TimestampLike;          // canonical (NOT 'createdAt'); WS11 reads analyzedAt
  engineProvider: string;             // e.g. 'chess-api' | 'stockfish-wasm'
  analysisDepth: number;
  schemaVersion: number;
}

// ── §4.6 users/{uid}/conceptCards/{conceptId} ──────────────────────────────────
export interface ConceptCard {
  uid: string;
  conceptId: string;
  fsrs: FsrsSerialized;
  state: MasteryState;
  qualifyingCount: number;            // band-gated qualifying solves (mastery)
  cleanSolves: number;                // total clean unaided solves (DEC-M scaffold driver, §12.7)
  distinctQualifyingDays: string[];   // 'YYYY-MM-DD', deduped, length <= 3
  lastQualifyingAt: TimestampLike | null;
  mastered: boolean;
  masteredAt: TimestampLike | null;
  introducedAt: TimestampLike;
  lastGrade: FsrsGrade | null;
  schemaVersion: number;
}

// ── §4.7 users/{uid}/drillAttempts/{attemptId} ─────────────────────────────────
export interface DrillAttempt {
  uid: string;
  conceptId: string;
  puzzleId: string;
  correct: boolean;                   // server-derived
  msToSolve: number;
  hintsUsed: number;
  ratingAtAttempt: number;            // int 400..3500
  scaffoldLevel: ScaffoldLevel;
  servedRating: number;
  qualifying: boolean;                // server-derived
  attemptedAt: TimestampLike;
  grade: FsrsGrade;
  schemaVersion: number;
}

// ── §4.8 users/{uid}/seenPuzzles/{puzzleId} ────────────────────────────────────
export interface SeenPuzzle {
  uid: string;
  puzzleId: string;
  conceptId: string;
  firstSeenAt: TimestampLike;
  lastSeenAt: TimestampLike;
  attempts: number;
  solved: boolean;
  schemaVersion: number;
}

// ── §4.9 users/{uid}/reviewLogs/{logId} ────────────────────────────────────────
export interface ReviewLog {
  uid: string;
  conceptId: string;
  puzzleId: string | null;
  rating: number;                     // ts-fsrs Rating 1..4
  state: number;                      // FSRS state 0..3
  due: TimestampLike;
  stability: number;
  difficulty: number;
  elapsed_days: number;
  last_elapsed_days: number;
  scheduled_days: number;
  learning_steps: number;
  review: TimestampLike;
  schemaVersion: number;
}

// ── §4.10 puzzles/{puzzleId} (global; solution-bearing) ────────────────────────
export interface Puzzle {
  puzzleId: string;
  fen: string;
  sideToMove: SideToMove;
  movesUci: string[];                 // solution; NEVER sent to client
  rating: number;
  ratingDeviation: number;
  ratingBand: string;                 // 4-digit zero-padded low edge, e.g. '1200'
  rand: number;                       // 0..1
  popularity: number;                 // -100..100
  nbPlays: number;
  themes: string[];
  openingTags: string[];
  gameUrl: string;
}

// Stripped serve DTO (DEC-C) — NO movesUci.
export interface PuzzleServeDTO {
  puzzleId: string;
  fen: string;
  sideToMove: SideToMove;
  ratingBand: string;
  themes: string[];
}

// ── §4.11.1 concepts/{conceptId} (global) ──────────────────────────────────────
export interface Concept {
  id: string;
  name: string;
  description?: string;               // <= 600 (omitted for the sentinel seed row)
  category: ConceptCategory;
  lichessThemes: string[];            // real Lichess themes (DEC-V); [] for sentinel
  prerequisiteIds: string[];
  baseDifficulty: number;             // int 0..10 (seed uses 0..5 per §12)
  active: boolean;
  schemaVersion?: number;             // current 1; omitted in seed file, stamped on write
}

// ── §4.11.2 lessons/{conceptId__level} (global; referenceAnswer-bearing) ────────
export interface WorkedExample {
  fen: string;
  movesUci: string[];
  caption: string;                    // <= 400 chars (canonical field; NOT 'seedCaption')
}

export interface Lesson {
  conceptId: string;
  level: LessonLevel;                 // string union (REM-C7); doc-id token in lessons/{conceptId__level}
  bodyMarkdown: string;               // <= 12000 chars
  examples: WorkedExample[];          // 0..5
  checkQuestion: string;              // <= 600 chars
  referenceAnswer: string;            // <= 1200; SERVER-ONLY, never sent to client
  generatedAt: TimestampLike;
  model: string;
  schemaVersion: number;
}

// Served form (DEC-R) — Lesson minus referenceAnswer.
export interface LessonServeDTO {
  conceptId: string;
  level: LessonLevel;
  bodyMarkdown: string;
  examples: WorkedExample[];
  checkQuestion: string;
}

// ── §4.12.1 Ops collections (Functions-only) ───────────────────────────────────
// Canonical names RateLimitDoc / IdempotencyDoc (WS02 opsRepo + WS03 rateLimit import THESE).
export interface RateLimitDoc {
  windowStart: TimestampLike;
  count: number;
}
export interface IdempotencyDoc {
  result: unknown;
  createdAt: TimestampLike;
  ttl: TimestampLike;
}
export interface LlmUsageDay {
  calls: number;
  inputTokens: number;
  outputTokens: number;
  updatedAt: TimestampLike;
}
// §13.3.4 per-call usage row (REM-E4): WS03 wrapper + WS14 metrics lib share this exact shape.
export interface LlmUsageRecord {
  reqId: string;
  uid: string;
  tier: 'upper' | 'cheap';
  modelId: string;
  purpose: 'lesson' | 'lessonStructure' | 'mistakeLabel' | 'comprehension' | 'coachMistake';
  inputTokens: number;
  outputTokens: number;
  cacheReadTokens: number;
  cacheWriteTokens: number;
  estimatedUsd: number;
  latencyMs: number;
  ttftMs?: number;                    // streaming only (tutorStreamLesson)
  createdAt: number;                  // epoch ms
}
export interface MetricsDay {
  llmSpendUsd: number;
  gamesAnalyzed: number;
  drillsGraded: number;
  updatedAt: TimestampLike;
}
export interface DeletionJob {
  uid: string;
  status: 'pending' | 'running' | 'done' | 'failed';
  requestedAt: TimestampLike;
  completedAt: TimestampLike | null;
  error: string | null;
}
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './enums';
export * from './fsrs';
export * from './types';
```

- [ ] **Step 4: Run test to verify it passes (vitest only — see Interfaces note)**

Run: `pnpm --filter @chessiant/shared test test/types.test.ts`
Expected: PASS (vitest's esbuild transform resolves `./fsrs` type-only import even before Task 4's `tsc` build). The full `typecheck` gate is run at the end of Task 4.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/types.ts packages/shared/src/index.ts packages/shared/test/types.test.ts
git commit -m "feat(shared): add canonical Firestore entity types (PRD §4; gameId pk, san, cleanSolves)"
```

---

## Task 4: FSRS serialization converter (`fsrs.ts`, DEC-O)

**Files:**
- Create: `packages/shared/src/fsrs.ts`
- Modify: `packages/shared/src/index.ts` (already re-exports `./fsrs` from Task 3)
- Test: `packages/shared/test/fsrs.test.ts`

**Interfaces:**
- Consumes: `ts-fsrs` `Card`, `State`, `Rating`.
- Produces:
  - `export interface TimestampLike { toDate(): Date; toMillis?(): number; }` — the firebase-free Timestamp surface (both `firebase-admin/firestore` and `firebase/firestore` `Timestamp` satisfy it).
  - `export interface TimestampCtor { fromDate(d: Date): TimestampLike; }`
  - `export interface FsrsSerialized { due: TimestampLike; stability: number; difficulty: number; elapsed_days: number; scheduled_days: number; reps: number; lapses: number; learning_steps: number; state: number; last_review: TimestampLike | null; }`
  - `export function serializeCard(c: Card, TS: TimestampCtor): FsrsSerialized;`
  - `export function deserializeCard(f: FsrsSerialized): Card;`
  - `export function outcomeToGrade(args: { correct: boolean; hintsUsed: number; msToSolve?: number }): FsrsGrade;`
  - `export const FSRS_PARAMS = { enable_short_term: true, request_retention: 0.9 } as const;`

> **Why `serializeCard` takes a `TimestampCtor` arg:** the PRD §4.12.2 sketch imports `Timestamp` directly from `firebase-admin/firestore`. To keep `@chessiant/shared` firebase-free (Global Constraints), the converter is parameterized: the **server** passes `firebase-admin`'s `Timestamp`, the **client** passes `firebase/firestore`'s `Timestamp`. Behaviorally identical to the PRD; only the dependency direction is inverted so shared has no firebase runtime dep.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/fsrs.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { createEmptyCard, State } from 'ts-fsrs';
import {
  serializeCard, deserializeCard, outcomeToGrade, FSRS_PARAMS,
  type TimestampLike, type TimestampCtor,
} from '../src/index';

// A minimal in-memory TimestampLike/TimestampCtor that mimics Firestore Timestamp.
class FakeTimestamp implements TimestampLike {
  constructor(private ms: number) {}
  toDate(): Date { return new Date(this.ms); }
  toMillis(): number { return this.ms; }
  static fromDate(d: Date): FakeTimestamp { return new FakeTimestamp(d.getTime()); }
}
const TS: TimestampCtor = { fromDate: (d) => FakeTimestamp.fromDate(d) };

describe('FSRS serialization (DEC-O)', () => {
  it('round-trips a Card losslessly including learning_steps', () => {
    const now = new Date('2026-06-27T08:00:00.000Z');
    const card = createEmptyCard(now);
    const wire = serializeCard(card, TS);
    expect(wire.learning_steps).toBe(card.learning_steps);
    expect(typeof wire.state).toBe('number');
    expect(wire.last_review).toBeNull();

    const back = deserializeCard(wire);
    expect(back.due.getTime()).toBe(card.due.getTime());
    expect(back.stability).toBe(card.stability);
    expect(back.difficulty).toBe(card.difficulty);
    expect(back.reps).toBe(card.reps);
    expect(back.lapses).toBe(card.lapses);
    expect(back.learning_steps).toBe(card.learning_steps);
    expect(back.state).toBe(card.state);
    expect(back.last_review).toBeUndefined();
  });

  it('serializes a non-null last_review and numeric state', () => {
    const now = new Date('2026-06-27T08:00:00.000Z');
    const card = { ...createEmptyCard(now), state: State.Review, last_review: now };
    const wire = serializeCard(card, TS);
    expect(wire.state).toBe(State.Review as number);
    expect(wire.last_review).not.toBeNull();
    expect(wire.last_review!.toDate().getTime()).toBe(now.getTime());
  });

  it('outcomeToGrade maps outcomes to FSRS grades', () => {
    expect(outcomeToGrade({ correct: false, hintsUsed: 0 })).toBe('Again');
    expect(outcomeToGrade({ correct: true, hintsUsed: 2 })).toBe('Hard');
    expect(outcomeToGrade({ correct: true, hintsUsed: 0, msToSolve: 30000 })).toBe('Good');
    expect(outcomeToGrade({ correct: true, hintsUsed: 0, msToSolve: 3000 })).toBe('Easy');
  });

  it('exposes the canonical ts-fsrs params (DEC-O)', () => {
    expect(FSRS_PARAMS.enable_short_term).toBe(true);
    expect(FSRS_PARAMS.request_retention).toBe(0.9);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/fsrs.test.ts`
Expected: FAIL — `serializeCard` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/fsrs.ts`:
```ts
import type { Card, State } from 'ts-fsrs';
import type { FsrsGrade } from './enums';

/** The Firestore Timestamp surface, firebase-free. Both firebase-admin's and the
 *  web SDK's Timestamp implement this. */
export interface TimestampLike {
  toDate(): Date;
  toMillis?(): number;
}

/** The Timestamp constructor surface (the static side). Server passes
 *  firebase-admin/firestore Timestamp; client passes firebase/firestore Timestamp. */
export interface TimestampCtor {
  fromDate(d: Date): TimestampLike;
}

/** On-wire ts-fsrs Card (DEC-O): Timestamps + numeric State. */
export interface FsrsSerialized {
  due: TimestampLike;
  stability: number;
  difficulty: number;
  elapsed_days: number;
  scheduled_days: number;
  reps: number;
  lapses: number;
  learning_steps: number;   // FSRS-6; canonical
  state: number;            // State enum (numeric 0..3)
  last_review: TimestampLike | null;
}

/** Canonical ts-fsrs config (DEC-O). */
export const FSRS_PARAMS = {
  enable_short_term: true,
  request_retention: 0.9,
} as const;

// in-memory ts-fsrs Card (Date, State enum) -> on-wire (Timestamp, numeric state)
export function serializeCard(c: Card, TS: TimestampCtor): FsrsSerialized {
  return {
    due: TS.fromDate(c.due),
    stability: c.stability,
    difficulty: c.difficulty,
    elapsed_days: c.elapsed_days,
    scheduled_days: c.scheduled_days,
    reps: c.reps,
    lapses: c.lapses,
    learning_steps: c.learning_steps,
    state: c.state as number,
    last_review: c.last_review ? TS.fromDate(c.last_review) : null,
  };
}

// on-wire -> in-memory ts-fsrs Card
export function deserializeCard(f: FsrsSerialized): Card {
  return {
    due: f.due.toDate(),
    stability: f.stability,
    difficulty: f.difficulty,
    elapsed_days: f.elapsed_days,
    scheduled_days: f.scheduled_days,
    reps: f.reps,
    lapses: f.lapses,
    learning_steps: f.learning_steps,
    state: f.state as State,
    last_review: f.last_review ? f.last_review.toDate() : undefined,
  } as Card;
}

/** Outcome -> FSRS Rating (DEC-O). Wrong => Again; correct-with-hints => Hard;
 *  clean+slow => Good; clean+fast (< 5s) => Easy. The exact thresholds are owned by
 *  WS10's grading; this is the canonical default used everywhere a quick grade is needed. */
export function outcomeToGrade(args: {
  correct: boolean;
  hintsUsed: number;
  msToSolve?: number;
}): FsrsGrade {
  if (!args.correct) return 'Again';
  if (args.hintsUsed > 0) return 'Hard';
  if (args.msToSolve !== undefined && args.msToSolve < 5000) return 'Easy';
  return 'Good';
}
```

- [ ] **Step 4: Run test to verify it passes + full typecheck gate (covers Task 3)**

Run: `pnpm --filter @chessiant/shared test test/fsrs.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS — now `types.ts`'s `import type { FsrsSerialized, TimestampLike } from './fsrs'` resolves, so the whole package typechecks.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/fsrs.ts packages/shared/test/fsrs.test.ts
git commit -m "feat(shared): add firebase-free FSRS serialize/deserialize converter (DEC-O)"
```

---

## Task 5: Request/Response DTOs + ErrorEnvelope + SSE frames + view-model DTOs (`dto.ts`, DEC-Q)

**Files:**
- Create: `packages/shared/src/dto.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './dto';`)
- Test: `packages/shared/test/dto.test.ts`

**Interfaces:**
- Consumes: enums (Task 2), entity types + `FsrsSerialized` (Tasks 3–4).
- Produces: every request/response DTO keyed to the canonical DEC-Q endpoint names, copied VERBATIM from PRD §7 and reconciled by REM-C1/C4/C5/C6/C8/C9 + the deps/followability findings. Specifically:
  - **`ErrorEnvelope` = §7.2 verbatim** (REM-C1): `{ code: ErrorCode; message: string; field?: string; reason?: string; retryable: boolean; retryAfterMs?: number; requestId: string }`.
  - **`tutorCoachMistake` is ONE contract (REM-C4):** request is a discriminated union `{ context: 'analysis'; gameId; ply } | { context: 'drill'; conceptId; puzzleId; attemptedUci; hintLevel; coachTone }`; response is `{ markdown: string; revealedBestMove?: string }`. Tier = upper for `analysis`, cheap for `drill` (the tier mapping lives in `contracts.ts` `tierFor.coachMistake='cheap'` for the drill default; the analysis variant is invoked at upper). This replaces the two incompatible §7.8.3/§11.5.2 shapes.
  - **`tutorLabelMistake` (REM-C2):** request/response from §7.8.4; the output field is the canonical **`explanation`** (NOT `rationale`) so it maps directly into `Mistake.explanation`; a `LabelMistakeFn` function-type is added in `contracts.ts` (Task 6) for the WS08↔WS09 DI seam.
  - **SSE frames (REM-C5):** `LessonStreamFrame = {event:'delta',data:{text}} | {event:'final',data:{lesson:LessonServeDTO}} | {event:'error',data:ErrorEnvelope}`. The error frame is the §7.2 envelope (supersedes the §11.5.1 thin variant); WS09 emits and WS05/WS12 parse THIS union.
  - **`SessionItem` embeds the served puzzle (REM-C8):** add `puzzle?: PuzzleServeDTO` so the client needs no second round-trip; `puzzleId` stays for reference.
  - **`LearningStartSessionRequest` (deps finding):** adds `mode?: SessionMode` and `conceptId?: string` (single-concept drill is a real WS12 flow) while keeping required `clientRequestId`/`maxItems`.
  - **`LearningGradeMoveResponse.cardState?: ConceptCard` (REM-C6):** the full card in wire/serialized form (Timestamps + `fsrs: FsrsSerialized` + mastery fields). One type name `ConceptCard`; there is NO `ConceptCardState` and the field is NOT bare `FsrsSerialized`.
  - **`ProfileDeleteAccountRequest = { confirm: 'DELETE' }` (deps finding):** the UI types the literal phrase `'DELETE'` (matches WS06's handler assertion); response `{ status: 'queued'|'in_progress'|'complete' }`.
  - **Wire view-model DTOs (REM-C9):** `CurriculumItem`, `WeaknessReportRow` (server-computed) live here so backends can produce them; presentation-only VMs (`DrillSessionVM`, `PlayControllerState`, `MoveListItemVM`) are documented as client-only (WS05). `learningGetCurriculum` returns `{ nodes: CurriculumNode[] }`; the WS05 ApiClient owns the `CurriculumNode → CurriculumItem` adapter (deps finding). Both `CurriculumNode` (wire) and `CurriculumItem` (the richer galaxy-map VM the client needs) are exported so the adapter is type-checked against shared on both ends.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/dto.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import type {
  ErrorEnvelope,
  PlayPersistGameRequest, PlayPersistGameResponse,
  AnalysisGetRequest, AnalysisGetResponse, AnalysisRerunRequest, AnalysisRerunResponse,
  ContentGetPuzzlesRequest, ContentGetPuzzlesResponse,
  ContentGetConceptsRequest, ContentGetConceptsResponse,
  TutorGenerateLessonRequest, TutorGenerateLessonResponse,
  TutorStreamLessonRequest, LessonStreamFrame,
  TutorCoachMistakeRequest, TutorCoachMistakeResponse,
  TutorLabelMistakeRequest, TutorLabelMistakeResponse,
  TutorGradeCheckRequest, TutorGradeCheckResponse,
  LearningStartSessionRequest, LearningStartSessionResponse, SessionItem,
  LearningGradeMoveRequest, LearningGradeMoveResponse,
  LearningGetReviewQueueRequest, LearningGetReviewQueueResponse, ReviewQueueEntry,
  LearningGetConceptCardsRequest, LearningGetConceptCardsResponse,
  LearningGetCurriculumRequest, LearningGetCurriculumResponse, CurriculumNode, CurriculumItem,
  WeaknessReportRow,
  ProfileGetRequest, ProfileGetResponse,
  ProfileUpdateSettingsRequest, ProfileUpdateSettingsResponse,
  ProfileDeleteAccountRequest, ProfileDeleteAccountResponse,
} from '../src/index';

describe('DTOs (DEC-Q / PRD §7, reconciled by REM-C1/C4/C5/C6/C8/C9)', () => {
  it('ErrorEnvelope has the §7.2 shape (REM-C1)', () => {
    const e: ErrorEnvelope = {
      code: 'RESOURCE_EXHAUSTED', message: 'slow down',
      retryable: true, retryAfterMs: 1200, requestId: 'req_1',
    };
    expect(e.code).toBe('RESOURCE_EXHAUSTED');
  });

  it('LearningGradeMoveRequest never includes a correct flag (DEC-D)', () => {
    const r: LearningGradeMoveRequest = {
      clientRequestId: 'x', conceptId: 'fork', puzzleId: '00sHx',
      lineUci: ['d5f6'], hintsUsed: 0,
    };
    // @ts-expect-error client must NOT send `correct`
    r.correct;
    expect(r.conceptId).toBe('fork');
  });

  it('LearningGradeMoveResponse.cardState is the full ConceptCard (REM-C6)', () => {
    const res: LearningGradeMoveResponse = { status: 'solved', mastered: false };
    // cardState, when present, is a ConceptCard (has mastery fields), not a bare fsrs block
    const withCard: LearningGradeMoveResponse = {
      status: 'solved', mastered: true,
      cardState: {
        uid: 'u1', conceptId: 'fork', state: 'mastered', qualifyingCount: 3, cleanSolves: 5,
        distinctQualifyingDays: ['2026-06-25', '2026-06-26', '2026-06-27'],
        lastQualifyingAt: null, mastered: true, masteredAt: null, introducedAt: null as never,
        lastGrade: 'Good', schemaVersion: 1,
        fsrs: {
          due: null as never, stability: 1, difficulty: 5, elapsed_days: 0, scheduled_days: 1,
          reps: 1, lapses: 0, learning_steps: 0, state: 2, last_review: null,
        },
      },
    };
    expect(res.status).toBe('solved');
    expect(withCard.cardState!.qualifyingCount).toBe(3);
  });

  it('SessionItem embeds the served puzzle (REM-C8)', () => {
    const s: SessionItem = {
      conceptId: 'fork', kind: 'drill', puzzleId: '00sHx', servedRating: 1240,
      ratingBand: '1200', scaffoldLevel: 1, hintsAllowed: true, isTeachFirst: false,
      source: 'weak',
      puzzle: { puzzleId: '00sHx', fen: '8/8/8/8/8/8/8/8 w - - 0 1', sideToMove: 'w',
                ratingBand: '1200', themes: ['fork'] },
    };
    expect(s.scaffoldLevel).toBe(1);
    expect(s.puzzle!.puzzleId).toBe('00sHx');
  });

  it('LearningStartSessionRequest carries optional mode/conceptId (deps reconcile)', () => {
    const r: LearningStartSessionRequest = {
      clientRequestId: 'u', maxItems: 8, mode: 'concept', conceptId: 'fork',
    };
    expect(r.mode).toBe('concept');
  });

  it('tutorCoachMistake is one discriminated-union contract (REM-C4)', () => {
    const a: TutorCoachMistakeRequest = { context: 'analysis', gameId: 'g1', ply: 12 };
    const d: TutorCoachMistakeRequest = {
      context: 'drill', conceptId: 'fork', puzzleId: '00sHx',
      attemptedUci: 'e2e4', hintLevel: 1, coachTone: 'encouraging',
    };
    const res: TutorCoachMistakeResponse = { markdown: 'Try the fork on c7.' };
    expect(a.context).toBe('analysis');
    expect(d.context).toBe('drill');
    expect(res.markdown).toContain('fork');
  });

  it('tutorLabelMistake output uses explanation (not rationale) (REM-C2)', () => {
    const res: TutorLabelMistakeResponse = {
      conceptId: 'fork', confidence: 0.82, explanation: 'missed the fork',
    };
    // @ts-expect-error there is no `rationale` field — canonical is `explanation`
    res.rationale;
    expect(res.conceptId).toBe('fork');
  });

  it('LessonStreamFrame error frame is the §7.2 envelope (REM-C5)', () => {
    const frames: LessonStreamFrame[] = [
      { event: 'delta', data: { text: 'hi' } },
      { event: 'error', data: { code: 'UNAVAILABLE', message: 'x', retryable: true, requestId: 'r' } },
    ];
    expect(frames[0].event).toBe('delta');
  });

  it('ContentGetPuzzlesRequest uses canonical excludePuzzleIds (DEC-C; pure read REM-D1)', () => {
    const r: ContentGetPuzzlesRequest = {
      conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: ['00sHx'], limit: 5,
    };
    expect(r.excludePuzzleIds).toEqual(['00sHx']);
  });

  it('ProfileDeleteAccountRequest types the literal phrase DELETE (deps reconcile)', () => {
    const r: ProfileDeleteAccountRequest = { confirm: 'DELETE' };
    // @ts-expect-error boolean true is not the canonical confirm value
    const bad: ProfileDeleteAccountRequest = { confirm: true };
    expect(r.confirm).toBe('DELETE');
    void bad;
  });

  it('type surface of remaining DTOs is exported', () => {
    type _Reqs = PlayPersistGameRequest | AnalysisGetRequest | AnalysisRerunRequest |
      ContentGetConceptsRequest | TutorGenerateLessonRequest | TutorStreamLessonRequest |
      TutorGradeCheckRequest | LearningGetReviewQueueRequest |
      LearningGetConceptCardsRequest | LearningGetCurriculumRequest | ProfileGetRequest |
      ProfileUpdateSettingsRequest;
    type _Res = PlayPersistGameResponse | AnalysisGetResponse | AnalysisRerunResponse |
      ContentGetPuzzlesResponse | ContentGetConceptsResponse | TutorGenerateLessonResponse |
      TutorGradeCheckResponse | LearningStartSessionResponse |
      LearningGetReviewQueueResponse | LearningGetConceptCardsResponse |
      LearningGetCurriculumResponse | ProfileGetResponse | ProfileUpdateSettingsResponse |
      ProfileDeleteAccountResponse;
    type _Extra = ReviewQueueEntry | CurriculumNode | CurriculumItem | WeaknessReportRow;
    expect(true).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/dto.test.ts`
Expected: FAIL — DTOs not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/dto.ts` — copied from PRD §7, reconciled by REM-x:
```ts
import type {
  AnalysisJobStatus, Classification, CoachTone, ErrorCode, LessonLevel,
  ConceptCategory, ScaffoldLevel, SessionItemKind, SessionItemSource, MasteryState,
  GameResult, PlayerColor, SessionMode,
} from './enums';
import type {
  Concept, ConceptCard, Game, GameAnalysis, PlayerProfile, PuzzleServeDTO,
  LessonServeDTO, UserSettings,
} from './types';
import type { FsrsSerialized } from './fsrs';

// ── §7.2 shared error envelope (REM-C1, verbatim) ──────────────────────────────
export interface ErrorEnvelope {
  code: ErrorCode;
  message: string;
  field?: string;             // for INVALID_ARGUMENT
  reason?: string;            // granular non-normative cause
  retryable: boolean;
  retryAfterMs?: number;      // RESOURCE_EXHAUSTED / UNAVAILABLE
  requestId: string;
}

// ── §7.5.1 playPersistGame ─────────────────────────────────────────────────────
export interface PlayPersistGameRequest {
  clientRequestId: string;
  movesUci: string[];
  startFen?: string;
  userColor: PlayerColor;
  result: GameResult;
  botStrengthElo: number;
  endedAt: string;            // ISO-8601
  hadTakeback?: boolean;
  strengthOverridden?: boolean;
}
export interface PlayPersistGameResponse {
  gameId: string;
  status: 'finished';
  movesPersisted: number;
  analysisQueued: boolean;
}

// ── §7.6.2/§7.6.3 analysis ─────────────────────────────────────────────────────
export interface AnalysisRerunRequest { gameId: string; }
export interface AnalysisRerunResponse { gameId: string; status: AnalysisJobStatus; }
export interface AnalysisGetRequest { gameId: string; }
export interface AnalysisGetResponse {
  analysis: GameAnalysis | null;
  status: AnalysisJobStatus;
}

// ── §7.7.1 contentGetPuzzles (DEC-C; PURE READ — REM-D1, no seenPuzzles write) ──
export interface ContentGetPuzzlesRequest {
  conceptId: string;
  ratingBand: string;
  excludePuzzleIds: string[];   // max 50; caller-supplied (REM-D1)
  limit: number;                // 1..20
}
export interface ContentGetPuzzlesResponse { puzzles: PuzzleServeDTO[]; }

// ── §7.7.2 contentGetConcepts ──────────────────────────────────────────────────
export interface ContentGetConceptsRequest {
  conceptIds?: string[];
  includeInactive?: boolean;
}
export interface ContentGetConceptsResponse { concepts: Concept[]; }

// ── §7.8.1 tutorGenerateLesson ─────────────────────────────────────────────────
export interface TutorGenerateLessonRequest {
  conceptId: string;
  level: LessonLevel;
  regenerate?: boolean;
  personalize?: boolean;
}
export interface TutorGenerateLessonResponse {
  lesson: LessonServeDTO;
  cached: boolean;
}

// ── §7.8.2 tutorStreamLesson (SSE; request body + frame union, REM-C5) ──────────
export interface TutorStreamLessonRequest {
  conceptId: string;
  level: LessonLevel;
  personalize?: boolean;
}
// One SSE frame union. error frame carries the §7.2 ErrorEnvelope (REM-C5).
export type LessonStreamFrame =
  | { event: 'delta'; data: { text: string } }
  | { event: 'final'; data: { lesson: LessonServeDTO } }
  | { event: 'error'; data: ErrorEnvelope };

// ── §7.8.3 tutorCoachMistake (ONE discriminated-union contract, REM-C4) ─────────
export type TutorCoachMistakeRequest =
  | { context: 'analysis'; gameId: string; ply: number }
  | {
      context: 'drill';
      conceptId: string;
      puzzleId: string;
      attemptedUci: string;
      hintLevel: number;        // 0..n escalating hint depth
      coachTone: CoachTone;
    };
export interface TutorCoachMistakeResponse {
  markdown: string;
  revealedBestMove?: string;    // populated by the drill variant at the final hint level
}

// ── §7.8.4 tutorLabelMistake (INTERNAL; output is `explanation`, REM-C2) ────────
export interface TutorLabelMistakeRequest {
  fenBefore: string;
  playedUci: string;
  bestUci: string;
  playedSan?: string;           // derived server-side via chess.js when available
  bestSan?: string;
  winPctBefore?: number;
  winPctAfter?: number;
  winPctDrop: number;
  classification?: 'mistake' | 'blunder';
  phase?: 'opening' | 'middlegame' | 'endgame';
  candidateConceptIds?: string[];
}
export interface TutorLabelMistakeResponse {
  conceptId: string;
  confidence: number;
  explanation: string;          // canonical (maps to Mistake.explanation); NOT `rationale`
}

// ── §7.8.5 tutorGradeCheck ─────────────────────────────────────────────────────
export interface TutorGradeCheckRequest {
  conceptId: string;
  level: LessonLevel;
  userAnswer: string;
}
export interface TutorGradeCheckResponse {
  verdict: 'correct' | 'partial' | 'incorrect';
  score: number;
  feedback: string;
  suggestedRating: 'Again' | 'Hard' | 'Good' | 'Easy';
}

// ── §7.9.1 learningStartSession (SessionItem = DEC-X + REM-C8 puzzle embed) ─────
export interface LearningStartSessionRequest {
  clientRequestId: string;
  maxItems: number;             // 1..20
  mode?: SessionMode;           // 'mission' (default) | 'concept' (single-concept drill)
  conceptId?: string;           // required when mode === 'concept'
  personalize?: boolean;
}
export interface SessionItem {
  conceptId: string;
  kind: SessionItemKind;        // 'lesson' | 'drill'
  puzzleId?: string;
  puzzle?: PuzzleServeDTO;      // REM-C8: inline served puzzle for drill items (no extra round-trip)
  servedRating: number;
  ratingBand: string;
  scaffoldLevel: ScaffoldLevel; // 0|1|2|3
  hintsAllowed: boolean;
  isTeachFirst: boolean;
  source: SessionItemSource;    // 'due'|'weak'|'curriculum'
}
export interface LearningStartSessionResponse {
  sessionId: string;
  items: SessionItem[];
}

// ── §7.9.2 learningGradeMove (DEC-D; cardState = ConceptCard, REM-C6) ───────────
export interface LearningGradeMoveRequest {
  clientRequestId: string;
  conceptId: string;
  puzzleId: string;
  lineUci: string[];
  hintsUsed: number;
  msToSolve?: number;
}
export interface LearningGradeMoveResponse {
  status: 'continue' | 'solved' | 'wrong';
  expectedReplyUci?: string;
  cardState?: ConceptCard;      // REM-C6: full card, wire form (fsrs: FsrsSerialized + counters)
  mastered?: boolean;
}

// ── §7.9.3 learningGetReviewQueue ──────────────────────────────────────────────
export interface LearningGetReviewQueueRequest {
  withinDays?: number;
  limit?: number;
}
export interface ReviewQueueEntry {
  conceptId: string;
  due: string;                  // ISO
  state: MasteryState;
  overdueDays: number;
}
export interface LearningGetReviewQueueResponse {
  entries: ReviewQueueEntry[];
  dueNow: number;
  dueSoon: number;
}

// ── §7.9.4 learningGetConceptCards ─────────────────────────────────────────────
export interface LearningGetConceptCardsRequest { conceptIds?: string[]; }
export interface LearningGetConceptCardsResponse { cards: ConceptCard[]; }

// ── §7.9.5 learningGetCurriculum (wire = nodes; client adapts to CurriculumItem) ─
export type LearningGetCurriculumRequest = Record<string, never>; // empty; uid from auth
export interface CurriculumNode {
  conceptId: string;
  name: string;
  category: ConceptCategory;
  prerequisiteIds: string[];
  state: 'locked' | 'available' | 'learning' | 'reviewing' | 'mastered';
  qualifyingCount: number;
}
export interface LearningGetCurriculumResponse { nodes: CurriculumNode[]; }

// Galaxy-map view-model the client renders. WS05's ApiClient owns the
// CurriculumNode -> CurriculumItem adapter ('available'->'not_started','mastered'->'liberated',
// joining weaknessScore/dueCount from the profile + cards). Exported here so both ends
// type-check against one shape (deps finding "getCurriculum").
export interface CurriculumItem {
  concept: Concept;
  status: 'locked' | 'not_started' | 'learning' | 'liberated';
  weaknessScore: number;
  dueCount: number;
  prerequisitesMet: boolean;
}

// Server-computed weakness report row (REM-C9; profile/analysis surface).
export interface WeaknessReportRow {
  conceptId: string;
  name: string;
  category: ConceptCategory;
  weaknessScore: number;
  sampleCount: number;
}

// ── §7.10 profile ──────────────────────────────────────────────────────────────
export type ProfileGetRequest = Record<string, never>;
export interface ProfileGetResponse { profile: PlayerProfile | null; }

// REM/deps: request key is `settings` and is a Partial; WS06 reads data.settings,
// WS05 ApiClient.updateSettings(patch) sends { settings: patch }.
export interface ProfileUpdateSettingsRequest { settings: Partial<UserSettings>; }
export interface ProfileUpdateSettingsResponse { settings: UserSettings; }

// deps reconcile: confirm is the literal phrase 'DELETE' (matches WS06 handler assertion).
export interface ProfileDeleteAccountRequest { confirm: 'DELETE'; }
export interface ProfileDeleteAccountResponse {
  status: 'queued' | 'in_progress' | 'complete';
}

// ── Client-only presentation view-models (documented home: WS05; NOT produced here) ──
// PlayControllerState, MoveListItemVM, DrillSessionVM stay in apps/web (WS05). They are
// listed here only to assert they are NOT in the wire surface; do not add them to dto.ts.

// Marker to silence unused imports that are only used by structural typing above.
export type _DtoRefs = FsrsSerialized | Classification | CoachTone | Game;
```

> **`DrillSessionVM` etc. (REM-C9 clarification):** REM-C9 lists `DrillSessionVM` among types to "add", but the deps/ambiguity findings classify it as a pure **presentation** view-model. Resolution: the **wire** DTOs that cross a Function boundary (`CurriculumItem`, `SessionItem`, `WeaknessReportRow`, the gradeMove result) live HERE in `@chessiant/shared/dto.ts`; `DrillSessionVM`/`PlayControllerState`/`MoveListItemVM` are client-only and owned by WS05. This file therefore exports `CurriculumItem` + `WeaknessReportRow` and intentionally does NOT export `DrillSessionVM`.

Add to `packages/shared/src/index.ts`:
```ts
export * from './dto';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/dto.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/dto.ts packages/shared/src/index.ts packages/shared/test/dto.test.ts
git commit -m "feat(shared): add request/response DTOs, SSE frames, coachMistake union (DEC-Q, REM-C)"
```

---

## Task 6: Provider contracts + runtime config + label seam (`contracts.ts`)

**Files:**
- Create: `packages/shared/src/contracts.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './contracts';`)
- Test: `packages/shared/test/contracts.test.ts`

**Interfaces:**
- Consumes: enums (Task 2), DTO label types (Task 5).
- Produces:
  - the `MoveProvider` interface (DEC-U superset, §8.2), `MoveResult`/`AnalyzeResult`/`ProviderCapabilities`, `ProviderError`/`ProviderErrorCode` (§8).
  - the `LLMProvider` interface + full `LLMCompleteParams` (§11.2, REM-C3: includes required `maxOutputTokens` + `requestId`, optional `temperatureHint`/`abortSignal`) and the `LLMResult` union (`LLMTextResult | LLMStructuredResult | LLMStreamResult`) with `usage`/`modelId`/`stopReason`/stream `textStream`+`finalMessage()`.
  - `TierConfig`/`TierSpec` + `DEFAULT_TIER_CONFIG` (§11.3). Per the tier-contradiction minor finding, the seeded default for `coachMistake` is **`'cheap'`** (the §13.3.4 spend-ceiling framing favors CHEAP; the analysis-debrief variant is invoked at upper by WS09 at the call site, swappable via Remote Config).
  - **`LabelMistakeFn` (REM-C2 / deps finding):** the canonical WS08↔WS09 DI seam type, batch form so the per-item shape never disagrees: `type LabelMistakeFn = (batch: LabelMistakeBatchInput) => Promise<TutorLabelMistakeResponse[]>`, with `LabelMistakeBatchInput = { items: TutorLabelMistakeRequest[] }`. WS09 exports a prod-wired `labelMistakeBatch` matching this type (deps captured internally); WS08 imports the TYPE from shared and receives the impl by dependency injection (never reaching into `functions/src/tutor/**`). The canonical symbol is `tutorLabelMistake` (single) / `labelMistakeBatch` (batch); `labelMistake` is dropped.
  - **Runtime config types (§13.2.2, deps finding):** `AppConfig`, `LLMTierConfig`, `MoveProviderConfig`, `FeatureFlags` (incl. `appCheckEnforced: boolean`, default-OFF in dev/emulator per REM-E2) so WS03's `config/loader.ts` imports them from shared instead of re-declaring.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/contracts.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import {
  ProviderError, DEFAULT_TIER_CONFIG,
  type MoveProvider, type MoveResult, type AnalyzeResult, type ProviderCapabilities,
  type GetMoveOpts, type AnalyzeOpts,
  type LLMProvider, type LLMCompleteParams, type LLMResult,
  type TierConfig, type TierSpec,
  type LabelMistakeFn, type LabelMistakeBatchInput,
  type AppConfig, type FeatureFlags,
} from '../src/index';
import type { TutorLabelMistakeResponse } from '../src/index';

describe('provider contracts', () => {
  it('MoveResult carries the DEC-U superset (provider/depth) plus canonical mins', () => {
    const r: MoveResult = { uci: 'e2e4', evalCp: 30, provider: 'chess-api', depth: 12 };
    expect(r.uci).toBe('e2e4');
  });

  it('ProviderError is throwable with code + retriable + provider', () => {
    const e = new ProviderError('TIMEOUT', 'too slow', 'chess-api', true, 408);
    expect(e.code).toBe('TIMEOUT');
    expect(e.retriable).toBe(true);
    expect(e.provider).toBe('chess-api');
  });

  it('a fake MoveProvider satisfies the interface', () => {
    const fake: MoveProvider = {
      capabilities(): ProviderCapabilities {
        return { supportsElo: true, supportsMultiPv: false, maxDepth: 18,
                 browserSafe: true, name: 'chess-api' };
      },
      async getMove(_fen: string, _o?: GetMoveOpts): Promise<MoveResult> {
        return { uci: 'e2e4', provider: 'chess-api' };
      },
      async analyze(_fen: string, _o?: AnalyzeOpts): Promise<AnalyzeResult> {
        return { bestUci: 'e2e4', pv: ['e2e4', 'e7e5'], provider: 'chess-api' };
      },
    };
    expect(fake.capabilities().name).toBe('chess-api');
  });

  it('a fake LLMProvider satisfies the interface (REM-C3)', () => {
    const fake: LLMProvider = {
      modelId: 'claude-opus-4-8',
      tier: 'upper',
      async complete(_p: LLMCompleteParams): Promise<LLMResult> {
        return { kind: 'text', text: 'hi', modelId: 'claude-opus-4-8',
          stopReason: 'end_turn',
          usage: { inputTokens: 1, outputTokens: 1, cacheReadInputTokens: 0,
                   cacheCreationInputTokens: 0, costUsd: 0 } };
      },
    };
    expect(fake.tier).toBe('upper');
  });

  it('LabelMistakeFn is the canonical batch DI seam (REM-C2)', () => {
    const fn: LabelMistakeFn = async (batch: LabelMistakeBatchInput) => {
      return batch.items.map<TutorLabelMistakeResponse>(() => ({
        conceptId: 'unclassified', confidence: 0, explanation: '',
      }));
    };
    expect(typeof fn).toBe('function');
  });

  it('DEFAULT_TIER_CONFIG keys coachMistake to cheap (tier reconcile)', () => {
    expect(DEFAULT_TIER_CONFIG.tierFor.coachMistake).toBe('cheap');
    expect(DEFAULT_TIER_CONFIG.tierFor.labelMistake).toBe('cheap');
    expect(DEFAULT_TIER_CONFIG.upperModelId).toBe('claude-opus-4-8');
    expect(DEFAULT_TIER_CONFIG.cheapModelId).toBe('claude-haiku-4-5');
  });

  it('TierConfig/TierSpec shape (§11.3)', () => {
    const spec: TierSpec = {
      provider: 'anthropic', modelId: 'claude-opus-4-8',
      apiKeyRef: 'projects/x/secrets/UPPER/versions/latest',
      defaultParams: { effort: 'medium', maxOutputTokens: 4000 },
      caching: { enabled: true, ttl: '1h' },
      pricePerMTokUsd: { input: 5, output: 25, cacheRead: 0.5, cacheWrite5m: 6.25, cacheWrite1h: 10 },
    };
    expect(spec.modelId).toBe('claude-opus-4-8');
  });

  it('AppConfig + FeatureFlags shape (§13.2.2); appCheckEnforced defaults off in dev', () => {
    const flags: FeatureFlags = {
      learnSurfaceEnabled: true, personalizedCurriculum: false, llmLessonStreaming: true,
      multiPvAnalysis: false, appCheckEnforced: false,
    };
    const cfg: AppConfig = {
      env: 'dev',
      llm: { upper: null as never, cheap: null as never, dailyUsdCeiling: 50 },
      engine: null as never, flags, rateLimits: {}, updatedAt: 0,
    };
    expect(cfg.flags.appCheckEnforced).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/contracts.test.ts`
Expected: FAIL — contracts not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/contracts.ts`:
```ts
import type { LessonLevel } from './enums';
import type { TutorLabelMistakeRequest, TutorLabelMistakeResponse } from './dto';

// ════════════════════════════════════════════════════════════════════════════
// MoveProvider (§8.2, DEC-U). All centipawn values normalized to WHITE POV.
// mate is signed: +N White mates in N, -N Black mates in N. When mate present,
// evalCp is undefined; when evalCp present, mate is undefined (§8.1).
// ════════════════════════════════════════════════════════════════════════════
export type ProviderName = 'chess-api' | 'stockfish-wasm';

export interface GetMoveOpts {
  targetElo?: number;        // 600..3190; clamped, never rejected
  skillLevel?: number;       // stockfish Skill Level 0..20; only when targetElo absent
  moveTimeMs?: number;
  depth?: number;
  gameId?: string;           // deterministic blunder seed (DEC-L)
  ply?: number;
  signal?: AbortSignal;
}

export interface MoveResult {
  uci: string;
  evalCp?: number;           // eval AFTER the move, White POV. Absent if mate present.
  mate?: number;             // signed mate distance after the move. Absent if no mate.
  ponderUci?: string;
  provider: ProviderName;
  depth?: number;
  blunderInjected?: boolean;
}

export interface AnalyzeOpts {
  depth?: number;            // default 16 for analysis
  multiPv?: number;          // default 1
  moveTimeMs?: number;
  signal?: AbortSignal;
}

export interface AnalyzeResult {
  bestUci: string;
  evalCp?: number;
  mate?: number;
  pv: string[];
  multiPvLines?: Array<{ uci: string; evalCp?: number; mate?: number; pv: string[] }>;
  provider: ProviderName;
  depth?: number;
}

export interface ProviderCapabilities {
  supportsElo: boolean;
  supportsMultiPv: boolean;
  maxDepth: number;
  browserSafe: boolean;
  name: ProviderName;
}

export interface MoveProvider {
  getMove(fen: string, opts?: GetMoveOpts): Promise<MoveResult>;
  analyze(fen: string, opts?: AnalyzeOpts): Promise<AnalyzeResult>;
  capabilities(): ProviderCapabilities;
}

export type ProviderErrorCode =
  | 'TIMEOUT' | 'RATE_LIMITED' | 'NETWORK' | 'BAD_RESPONSE'
  | 'ABORTED' | 'UNAVAILABLE' | 'ILLEGAL_INPUT';

export class ProviderError extends Error {
  constructor(
    public code: ProviderErrorCode,
    message: string,
    public provider: ProviderName,
    public retriable: boolean,
    public httpStatus?: number,
  ) {
    super(message);
    this.name = 'ProviderError';
  }
}

// ════════════════════════════════════════════════════════════════════════════
// LLMProvider (§11.2, REM-C3). schema XOR stream — passing both throws LLMConfigError.
// ════════════════════════════════════════════════════════════════════════════
export type LLMRole = 'system' | 'user' | 'assistant';
export interface LLMMessage { role: LLMRole; content: string; }
export type JSONSchema = Record<string, unknown>;

export interface LLMCompleteParams {
  system: string;
  messages: LLMMessage[];
  schema?: JSONSchema;
  stream?: boolean;
  cachePrefixId?: string;
  effort?: 'low' | 'medium' | 'high';
  maxOutputTokens: number;      // REM-C3: required
  temperatureHint?: number;
  requestId: string;            // REM-C3: required
  abortSignal?: AbortSignal;    // REM-C3 / DEC-R: abort billing on client disconnect
}

export interface LLMUsage {
  inputTokens: number;
  outputTokens: number;
  cacheReadInputTokens: number;
  cacheCreationInputTokens: number;
  costUsd: number;
}

export type LLMStopReason = 'end_turn' | 'max_tokens' | 'refusal' | 'error';

export interface LLMTextResult {
  kind: 'text';
  text: string;
  usage: LLMUsage;
  modelId: string;
  stopReason: LLMStopReason;
}
export interface LLMStructuredResult<T = unknown> {
  kind: 'structured';
  data: T;
  raw: string;
  usage: LLMUsage;
  modelId: string;
  stopReason: LLMStopReason;
}
export interface LLMStreamResult {
  kind: 'stream';
  textStream: AsyncIterable<string>;
  finalMessage: () => Promise<LLMTextResult>;
}
export type LLMResult = LLMTextResult | LLMStructuredResult | LLMStreamResult;

export interface LLMProvider {
  readonly modelId: string;
  readonly tier: 'upper' | 'cheap';
  complete(params: LLMCompleteParams): Promise<LLMResult>;
}

// ════════════════════════════════════════════════════════════════════════════
// Mistake-labeler DI seam (REM-C2). WS08 imports LabelMistakeFn (type) from shared
// and receives WS09's labelMistakeBatch impl by injection; NEVER imports tutor source.
// ════════════════════════════════════════════════════════════════════════════
export interface LabelMistakeBatchInput { items: TutorLabelMistakeRequest[]; }
export type LabelMistakeFn = (batch: LabelMistakeBatchInput) => Promise<TutorLabelMistakeResponse[]>;

// ════════════════════════════════════════════════════════════════════════════
// TierConfig (§11.3). Non-secret; lives in Remote Config. apiKeyRef names a
// Secret Manager resource, never a key value.
// ════════════════════════════════════════════════════════════════════════════
export interface TierSpec {
  provider: 'anthropic' | 'openai';
  modelId: string;
  apiKeyRef: string;
  baseUrl?: string;
  defaultParams: {
    effort?: 'low' | 'medium' | 'high';
    maxOutputTokens: number;
    temperatureHint?: number;
  };
  caching: { enabled: boolean; ttl: '5m' | '1h' };
  pricePerMTokUsd: {
    input: number;
    output: number;
    cacheRead: number;
    cacheWrite5m: number;
    cacheWrite1h: number;
  };
}

export type CallType =
  | 'generateLessonBody' | 'generateLessonStructured'
  | 'coachMistake' | 'labelMistake' | 'gradeCheck';

export interface TierConfig {
  version: number;
  upper: TierSpec;
  cheap: TierSpec;
  tierFor: Record<CallType, 'upper' | 'cheap'>;
  llmSpendCeilingUsd: number;
  perUserDailyCapUsd: number;
}

/** Seeded defaults (§11.3). coachMistake defaults CHEAP (tier reconcile); WS09 invokes the
 *  analysis-debrief coachMistake at upper at the call site (swappable via Remote Config). */
export const DEFAULT_TIER_CONFIG: Omit<TierConfig, 'upper' | 'cheap'> & {
  upperModelId: string;
  cheapModelId: string;
} = {
  version: 1,
  upperModelId: 'claude-opus-4-8',
  cheapModelId: 'claude-haiku-4-5',
  tierFor: {
    generateLessonBody: 'upper',
    generateLessonStructured: 'upper',
    coachMistake: 'cheap',
    labelMistake: 'cheap',
    gradeCheck: 'cheap',
  },
  llmSpendCeilingUsd: 50,
  perUserDailyCapUsd: 1,
};

// ════════════════════════════════════════════════════════════════════════════
// Runtime config (§13.2.2). Imported by WS03 config/loader.ts; not re-declared.
// ════════════════════════════════════════════════════════════════════════════
export interface LLMTierConfig {
  provider: 'anthropic';
  modelId: string;
  apiKeyRef: string;            // Secret Manager secret NAME, not the value
  baseUrl: string;
  maxOutputTokens: number;
  temperature: number;
  enablePromptCaching: boolean;
  thinking: 'off' | 'adaptive';
}

export interface MoveProviderConfig {
  primary: {
    adapter: 'chess-api';
    baseUrl: string;
    wsUrl: string;
    apiKeyRef?: string;
    defaultDepth: number;
    maxDepth: number;
    maxThinkingTimeMs: number;
    timeoutMs: number;
  };
  fallback: {
    adapter: 'stockfish-wasm';
    build: 'stockfish-18-single';
    allowMultiThread: boolean;  // false (single-thread; no COOP/COEP, REM-G2)
  };
  failoverPolicy: { maxPrimaryFailures: number; cooldownMs: number };
}

export interface FeatureFlags {
  learnSurfaceEnabled: boolean;
  personalizedCurriculum: boolean;
  llmLessonStreaming: boolean;
  multiPvAnalysis: boolean;
  appCheckEnforced: boolean;    // REM-E2: WS03 wrapper gates on this; default OFF in dev/emulator/test
}

export interface AppConfig {
  env: 'dev' | 'staging' | 'prod';
  llm: { upper: LLMTierConfig; cheap: LLMTierConfig; dailyUsdCeiling: number };
  engine: MoveProviderConfig;
  flags: FeatureFlags;
  rateLimits: Record<string, { perMin?: number; perDay?: number }>; // keyed by bucket (DEC-T)
  updatedAt: number;            // epoch ms
}

// silence unused import in environments where LessonLevel is only used downstream
export type _ContractRefs = LessonLevel;
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './contracts';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/contracts.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/contracts.ts packages/shared/src/index.ts packages/shared/test/contracts.test.ts
git commit -m "feat(shared): add MoveProvider/LLMProvider/TierConfig, LabelMistakeFn seam, AppConfig (§8/§11/§13.2.2)"
```

---

## Task 7: Default factories — `DEFAULT_SETTINGS` + `EMPTY_PLAYER_PROFILE` (`defaults.ts`, REM-B3)

**Files:**
- Create: `packages/shared/src/defaults.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './defaults';`)
- Test: `packages/shared/test/defaults.test.ts`

**Interfaces:**
- Consumes: `UserSettings`, `PlayerProfile`, `TimestampLike`, `TimestampCtor` (Tasks 3–4).
- Produces (REM-B3 — single home so WS02 rules' `validSettings`, WS06 `provisionUser`, WS08 profiling, and tests never drift):
  - `export const DEFAULT_SETTINGS: UserSettings;` — §6.7 values, with `locale: 'en'` (REM-G1 reconciles the `'en'` vs `'en-US'` drift to `'en'`).
  - `export function EMPTY_PLAYER_PROFILE(uid: string, now: TimestampLike): PlayerProfile;` — §6.4 cold-start (rating 1000, rd 200, gamesRated 0, seeded false, estimatedRating null, ratingConfidence 0, empty conceptStrengths, calibration null). It takes `now: TimestampLike` (already-constructed) so the factory stays firebase-free; callers pass their SDK's `Timestamp.now()`/`Timestamp.fromDate(...)`.

> **Why `locale: 'en'` (REM-G1):** MVP is English-only; `locale` is stored/validated but no i18n machinery is built and Nova generates English regardless of locale. The Settings UI (WS13) presents no language picker (or a disabled "coming soon" one). The `'en'` default is the single reconciled value used everywhere; WS02's `validSettings` and WS01's `userSettingsSchema` both accept the stored `locale` string.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/defaults.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { DEFAULT_SETTINGS, EMPTY_PLAYER_PROFILE } from '../src/index';
import type { TimestampLike } from '../src/index';

class FakeTimestamp implements TimestampLike {
  constructor(private ms: number) {}
  toDate(): Date { return new Date(this.ms); }
  toMillis(): number { return this.ms; }
}
const now = new FakeTimestamp(Date.parse('2026-06-27T00:00:00Z'));

describe('shared default factories (REM-B3)', () => {
  it('DEFAULT_SETTINGS has exactly the DEC-P key set and locale "en" (REM-G1)', () => {
    expect(Object.keys(DEFAULT_SETTINGS).sort()).toEqual([
      'autoPromoteQueen', 'boardTheme', 'coachTone', 'confirmMoveOnDrop',
      'dailyReviewGoal', 'emailOptIn', 'locale', 'personalizeLearning',
      'pieceSet', 'preferredColor', 'selfReportedRating', 'showCoordinates',
      'showLegalMoveHints', 'soundEnabled',
    ]);
    expect(DEFAULT_SETTINGS.locale).toBe('en');
    expect(DEFAULT_SETTINGS.personalizeLearning).toBe(false); // explicit opt-in
    expect(DEFAULT_SETTINGS.coachTone).toBe('encouraging');
    expect(DEFAULT_SETTINGS.selfReportedRating).toBeNull();
  });

  it('EMPTY_PLAYER_PROFILE is the DEC-J cold-start shape', () => {
    const p = EMPTY_PLAYER_PROFILE('u1', now);
    expect(p.uid).toBe('u1');
    expect(p.rating).toEqual(expect.objectContaining({
      rating: 1000, rd: 200, gamesRated: 0, seeded: false,
    }));
    expect(p.estimatedRating).toBeNull();
    expect(p.ratingConfidence).toBe(0);
    expect(p.conceptStrengths).toEqual({});
    expect(p.gamesAnalyzed).toBe(0);
    expect(p.drillsCompleted).toBe(0);
    expect(p.calibration).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/defaults.test.ts`
Expected: FAIL — `defaults` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/defaults.ts`:
```ts
import type { PlayerProfile, UserSettings } from './types';
import type { TimestampLike } from './fsrs';

/** §6.7 default settings (REM-B3 single home). locale reconciled to 'en' (REM-G1). */
export const DEFAULT_SETTINGS: UserSettings = {
  boardTheme: 'green',
  pieceSet: 'cburnett',
  showCoordinates: true,
  showLegalMoveHints: true,
  soundEnabled: true,
  confirmMoveOnDrop: false,
  autoPromoteQueen: true,
  preferredColor: 'random',
  personalizeLearning: false,     // explicit opt-in
  coachTone: 'encouraging',
  dailyReviewGoal: 0,
  selfReportedRating: null,
  locale: 'en',                   // REM-G1: MVP English-only
  emailOptIn: false,
};

/** §6.4 cold-start PlayerProfile (DEC-J). `now` is passed in (firebase-free). */
export function EMPTY_PLAYER_PROFILE(uid: string, now: TimestampLike): PlayerProfile {
  return {
    uid,
    rating: { rating: 1000, rd: 200, gamesRated: 0, lastRatingPeriodAt: now, seeded: false },
    estimatedRating: null,        // null until gamesRated>=3 (DEC-J)
    ratingConfidence: 0,          // clamp(1 - rd/350, 0, 1), written atomically by profiling Fn
    conceptStrengths: {},
    gamesAnalyzed: 0,
    drillsCompleted: 0,
    calibration: null,
    updatedAt: now,
    schemaVersion: 1,
  };
}
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './defaults';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/defaults.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/defaults.ts packages/shared/src/index.ts packages/shared/test/defaults.test.ts
git commit -m "feat(shared): add DEFAULT_SETTINGS + EMPTY_PLAYER_PROFILE factory (REM-B3)"
```

---

## Task 8: Firestore path helpers (`paths.ts`, Appendix-A)

**Files:**
- Create: `packages/shared/src/paths.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './paths';`)
- Test: `packages/shared/test/paths.test.ts`

**Interfaces:**
- Consumes: `LessonLevel` (Task 2).
- Produces: typed path helpers returning canonical owner-rooted paths from Appendix A. Exact signatures:
  - `userDoc(uid)`, `profileDoc(uid)`, `gameDoc(uid, gameId)`, `gameAnalysisDoc(uid, gameId)`, `analysisJobDoc(uid, gameId)`, `conceptCardDoc(uid, conceptId)`, `drillAttemptDoc(uid, attemptId)`, `seenPuzzleDoc(uid, puzzleId)`, `reviewLogDoc(uid, logId)` — all `(…): string`.
  - Collection helpers: `gamesCol(uid)`, `gameAnalysesCol(uid)`, `analysisJobsCol(uid)`, `conceptCardsCol(uid)`, `drillAttemptsCol(uid)`, `seenPuzzlesCol(uid)`, `reviewLogsCol(uid)`.
  - Global: `conceptDoc(conceptId)`, `conceptsCol()`, `puzzleDoc(puzzleId)`, `puzzlesCol()`, `lessonDoc(conceptId, level)`, `lessonsCol()`.
  - Ops: `rateLimitDoc(uid, bucket)`, `idempotencyKeyDoc(uid, key)`, `llmUsageDoc(yyyymmdd)`, `metricsDoc(yyyymmdd)`, `deletionJobDoc(uid)`, `configAppDoc()`.
  - Composite-id helpers: `lessonId(conceptId, level)` → `` `${conceptId}__${level}` ``; `rateLimitId(uid, bucket)` → `` `${uid}__${bucket}` ``; `idempotencyKeyId(uid, key)` → `` `${uid}__${key}` ``.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/paths.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import * as P from '../src/paths';

describe('Firestore path helpers (Appendix A)', () => {
  it('owner-rooted user docs', () => {
    expect(P.userDoc('u1')).toBe('users/u1');
    expect(P.profileDoc('u1')).toBe('users/u1/profile/main');
    expect(P.gameDoc('u1', 'g1')).toBe('users/u1/games/g1');
    expect(P.gameAnalysisDoc('u1', 'g1')).toBe('users/u1/gameAnalyses/g1');
    expect(P.analysisJobDoc('u1', 'g1')).toBe('users/u1/analysisJobs/g1');
    expect(P.conceptCardDoc('u1', 'fork')).toBe('users/u1/conceptCards/fork');
    expect(P.drillAttemptDoc('u1', 'a1')).toBe('users/u1/drillAttempts/a1');
    expect(P.seenPuzzleDoc('u1', '00sHx')).toBe('users/u1/seenPuzzles/00sHx');
    expect(P.reviewLogDoc('u1', 'l1')).toBe('users/u1/reviewLogs/l1');
  });

  it('collection helpers', () => {
    expect(P.gamesCol('u1')).toBe('users/u1/games');
    expect(P.conceptCardsCol('u1')).toBe('users/u1/conceptCards');
  });

  it('global docs', () => {
    expect(P.conceptDoc('fork')).toBe('concepts/fork');
    expect(P.puzzleDoc('00sHx')).toBe('puzzles/00sHx');
    expect(P.lessonId('fork', 'beginner')).toBe('fork__beginner');
    expect(P.lessonDoc('fork', 'beginner')).toBe('lessons/fork__beginner');
  });

  it('ops docs use the canonical composite-id format', () => {
    expect(P.rateLimitId('u1', 'play.persist')).toBe('u1__play.persist');
    expect(P.rateLimitDoc('u1', 'play.persist')).toBe('rateLimits/u1__play.persist');
    expect(P.idempotencyKeyId('u1', 'k1')).toBe('u1__k1');
    expect(P.idempotencyKeyDoc('u1', 'k1')).toBe('idempotencyKeys/u1__k1');
    expect(P.llmUsageDoc('20260627')).toBe('llmUsage/20260627');
    expect(P.metricsDoc('20260627')).toBe('metrics/20260627');
    expect(P.deletionJobDoc('u1')).toBe('deletionJobs/u1');
    expect(P.configAppDoc()).toBe('config/app');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/paths.test.ts`
Expected: FAIL — `paths` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/paths.ts`:
```ts
import type { LessonLevel } from './enums';

// ── owner-rooted user docs (§4 / Appendix A) ───────────────────────────────────
export const userDoc = (uid: string): string => `users/${uid}`;
export const profileDoc = (uid: string): string => `users/${uid}/profile/main`;

export const gamesCol = (uid: string): string => `users/${uid}/games`;
export const gameDoc = (uid: string, gameId: string): string => `${gamesCol(uid)}/${gameId}`;

export const gameAnalysesCol = (uid: string): string => `users/${uid}/gameAnalyses`;
export const gameAnalysisDoc = (uid: string, gameId: string): string =>
  `${gameAnalysesCol(uid)}/${gameId}`;

export const analysisJobsCol = (uid: string): string => `users/${uid}/analysisJobs`;
export const analysisJobDoc = (uid: string, gameId: string): string =>
  `${analysisJobsCol(uid)}/${gameId}`;

export const conceptCardsCol = (uid: string): string => `users/${uid}/conceptCards`;
export const conceptCardDoc = (uid: string, conceptId: string): string =>
  `${conceptCardsCol(uid)}/${conceptId}`;

export const drillAttemptsCol = (uid: string): string => `users/${uid}/drillAttempts`;
export const drillAttemptDoc = (uid: string, attemptId: string): string =>
  `${drillAttemptsCol(uid)}/${attemptId}`;

export const seenPuzzlesCol = (uid: string): string => `users/${uid}/seenPuzzles`;
export const seenPuzzleDoc = (uid: string, puzzleId: string): string =>
  `${seenPuzzlesCol(uid)}/${puzzleId}`;

export const reviewLogsCol = (uid: string): string => `users/${uid}/reviewLogs`;
export const reviewLogDoc = (uid: string, logId: string): string =>
  `${reviewLogsCol(uid)}/${logId}`;

// ── global ─────────────────────────────────────────────────────────────────────
export const conceptsCol = (): string => 'concepts';
export const conceptDoc = (conceptId: string): string => `concepts/${conceptId}`;

export const puzzlesCol = (): string => 'puzzles';
export const puzzleDoc = (puzzleId: string): string => `puzzles/${puzzleId}`;

export const lessonId = (conceptId: string, level: LessonLevel): string =>
  `${conceptId}__${level}`;
export const lessonsCol = (): string => 'lessons';
export const lessonDoc = (conceptId: string, level: LessonLevel): string =>
  `lessons/${lessonId(conceptId, level)}`;

// ── ops (Functions-only) ────────────────────────────────────────────────────────
export const rateLimitId = (uid: string, bucket: string): string => `${uid}__${bucket}`;
export const rateLimitDoc = (uid: string, bucket: string): string =>
  `rateLimits/${rateLimitId(uid, bucket)}`;

export const idempotencyKeyId = (uid: string, key: string): string => `${uid}__${key}`;
export const idempotencyKeyDoc = (uid: string, key: string): string =>
  `idempotencyKeys/${idempotencyKeyId(uid, key)}`;

export const llmUsageDoc = (yyyymmdd: string): string => `llmUsage/${yyyymmdd}`;
export const metricsDoc = (yyyymmdd: string): string => `metrics/${yyyymmdd}`;
export const deletionJobDoc = (uid: string): string => `deletionJobs/${uid}`;
export const configAppDoc = (): string => 'config/app';
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './paths';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/paths.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/paths.ts packages/shared/src/index.ts packages/shared/test/paths.test.ts
git commit -m "feat(shared): add canonical Firestore path helpers (Appendix A)"
```

---

## Task 9: Seed concept taxonomy (`concepts.ts`, §12.1 / DEC-G / DEC-V)

**Files:**
- Create: `packages/shared/src/concepts.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './concepts';`)
- Test: `packages/shared/test/concepts.test.ts`

**Interfaces:**
- Consumes: `Concept` (Task 3).
- Produces:
  - `export const SEED_CONCEPTS: Concept[];` — the 16 active concepts + the `unclassified` sentinel from §12.1, VERBATIM. **Canonical export name is `SEED_CONCEPTS`** (deps + followability findings) — WS02's `seed/concepts.ts`, WS07, WS10, WS12 ALL import `SEED_CONCEPTS` (NOT `CONCEPT_SEED`); WS02 must drop its `CONCEPT_SEED` hedge and import this exact name.
  - `export const UNCLASSIFIED_CONCEPT_ID = 'unclassified' as const;`
  - `export const SEEDED_LICHESS_THEMES: string[];` — the deduped union of all `lichessThemes` across active seed concepts (used by WS07 ingest filter, DEC-B; verified against the committed vocab in Task 10).
  - `export function conceptById(id: string): Concept | undefined;`

> **Canonical-id reconciliation (note for executor):** §12.1 is the authoritative concept-taxonomy owner and uses **kebab-case** ids (`hanging-piece`, `back-rank-mate`, `discovered-attack`, `double-check`, `mate-in-2`, `pawn-endgame`, `rook-endgame`, `knight-endgame`). Earlier §4 JSON *examples* used `fork`/`backRankMate`/`hangingPiece` illustratively; the **§12.1 table is canonical** and is what we seed. Because some ids contain hyphens, the §4.0 map-key note (`/^[a-zA-Z][a-zA-Z0-9]{0,40}$/`) is widened in WS02's rules to `/^[a-zA-Z][a-zA-Z0-9-]{0,40}$/` to admit the hyphen; WS01 records this only as a comment in `concepts.ts` — WS02 owns the actual rule. The sentinel id is exactly `'unclassified'` (DEC-G), which matches both regexes.

> **Topo-order note (followability minor finding):** WS10's curriculum order test must derive its expected order from `SEED_CONCEPTS` programmatically (or assert only the partial-order/DAG invariant), NOT hard-code a 16-element sequence, so tuning `baseDifficulty`/`prerequisiteIds` here cannot silently break WS10. This plan owns the seed; WS10 owns the topo sort.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/concepts.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import {
  SEED_CONCEPTS, UNCLASSIFIED_CONCEPT_ID, SEEDED_LICHESS_THEMES, conceptById,
} from '../src/index';

describe('seed concept taxonomy (§12.1, DEC-G/DEC-V)', () => {
  it('ships 16 active concepts + the unclassified sentinel = 17 docs', () => {
    expect(SEED_CONCEPTS).toHaveLength(17);
    const active = SEED_CONCEPTS.filter((c) => c.active);
    expect(active).toHaveLength(16);
  });

  it('has the sentinel concept with active:false and empty themes (DEC-G)', () => {
    const s = conceptById(UNCLASSIFIED_CONCEPT_ID);
    expect(s).toBeDefined();
    expect(s!.active).toBe(false);
    expect(s!.lichessThemes).toEqual([]);
    expect(s!.prerequisiteIds).toEqual([]);
  });

  it('uses the §12.1 kebab-case root and DAG', () => {
    const ids = SEED_CONCEPTS.map((c) => c.id);
    expect(ids).toContain('hanging-piece');
    expect(ids).toContain('back-rank-mate');
    expect(ids).toContain('mate-in-2');
    expect(ids).toContain('knight-endgame');
    // root has no prerequisites
    expect(conceptById('hanging-piece')!.prerequisiteIds).toEqual([]);
    // fork depends on hanging-piece
    expect(conceptById('fork')!.prerequisiteIds).toEqual(['hanging-piece']);
    // smothered-mate depends on fork + double-check
    expect(conceptById('smothered-mate')!.prerequisiteIds.slice().sort()).toEqual(
      ['double-check', 'fork'],
    );
  });

  it('every active concept has at least one lichess theme (DEC-V) and a valid DAG edge', () => {
    const ids = new Set(SEED_CONCEPTS.map((c) => c.id));
    for (const c of SEED_CONCEPTS) {
      if (c.active) expect(c.lichessThemes.length).toBeGreaterThan(0);
      for (const p of c.prerequisiteIds) expect(ids.has(p)).toBe(true); // no dangling prereqs
    }
  });

  it('SEEDED_LICHESS_THEMES is the deduped union of active themes (DEC-B ingest filter)', () => {
    expect(SEEDED_LICHESS_THEMES).toContain('fork');
    expect(SEEDED_LICHESS_THEMES).toContain('backRankMate');
    expect(SEEDED_LICHESS_THEMES).toContain('pawnEndgame');
    expect(SEEDED_LICHESS_THEMES).not.toContain('decoy'); // DEC-V: decoy is not a real theme
    // deduped
    expect(new Set(SEEDED_LICHESS_THEMES).size).toBe(SEEDED_LICHESS_THEMES.length);
  });

  it('all theme values look like real camelCase Lichess themes (no kebab) (DEC-V)', () => {
    for (const t of SEEDED_LICHESS_THEMES) expect(t).toMatch(/^[a-z][a-zA-Z0-9]+$/);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/concepts.test.ts`
Expected: FAIL — `concepts` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/concepts.ts` — the 16 active rows from §12.1 (kebab ids, camelCase Lichess themes per DEC-V) + the sentinel:
```ts
import type { Concept } from './types';

/** Canonical low-confidence sentinel concept id (DEC-G). */
export const UNCLASSIFIED_CONCEPT_ID = 'unclassified' as const;

/**
 * MVP seed concepts — the galaxy map (§12.1). 16 active + 1 sentinel.
 * Concept ids are kebab-case (§12.1 is the authoritative owner). Each
 * `lichessThemes` value is a REAL Lichess theme present in the dump (DEC-V);
 * `decoy` is NOT a theme (use `attraction`). WS07 ingest asserts theme validity
 * at build time against the committed LICHESS_THEME_VOCAB (Task 10); WS02 widens
 * the conceptId map-key regex to /^[a-zA-Z][a-zA-Z0-9-]{0,40}$/ to admit hyphens.
 * Canonical export name: SEED_CONCEPTS (WS02/WS07/WS10/WS12 import THIS name).
 */
export const SEED_CONCEPTS: Concept[] = [
  { id: 'hanging-piece', name: 'Hanging Pieces', category: 'tactic',
    lichessThemes: ['hangingPiece'], prerequisiteIds: [], baseDifficulty: 1, active: true },
  { id: 'fork', name: 'Forks', category: 'tactic',
    lichessThemes: ['fork'], prerequisiteIds: ['hanging-piece'], baseDifficulty: 2, active: true },
  { id: 'pin', name: 'Pins', category: 'tactic',
    lichessThemes: ['pin'], prerequisiteIds: ['hanging-piece'], baseDifficulty: 2, active: true },
  { id: 'skewer', name: 'Skewers', category: 'tactic',
    lichessThemes: ['skewer'], prerequisiteIds: ['pin'], baseDifficulty: 2, active: true },
  { id: 'discovered-attack', name: 'Discovered Attacks', category: 'tactic',
    lichessThemes: ['discoveredAttack'], prerequisiteIds: ['fork', 'pin'], baseDifficulty: 3, active: true },
  { id: 'double-check', name: 'Double Check', category: 'tactic',
    lichessThemes: ['doubleCheck'], prerequisiteIds: ['discovered-attack'], baseDifficulty: 4, active: true },
  { id: 'deflection', name: 'Deflection', category: 'tactic',
    lichessThemes: ['deflection'], prerequisiteIds: ['fork'], baseDifficulty: 3, active: true },
  { id: 'attraction', name: 'Attraction', category: 'tactic',
    lichessThemes: ['attraction'], prerequisiteIds: ['deflection'], baseDifficulty: 3, active: true },
  { id: 'interference', name: 'Interference', category: 'tactic',
    lichessThemes: ['interference'], prerequisiteIds: ['deflection'], baseDifficulty: 4, active: true },
  { id: 'sacrifice', name: 'Sacrifices', category: 'tactic',
    lichessThemes: ['sacrifice'], prerequisiteIds: ['fork', 'deflection'], baseDifficulty: 4, active: true },
  { id: 'back-rank-mate', name: 'Back-Rank Mate', category: 'tactic',
    lichessThemes: ['backRankMate'], prerequisiteIds: ['hanging-piece'], baseDifficulty: 2, active: true },
  { id: 'smothered-mate', name: 'Smothered Mate', category: 'tactic',
    lichessThemes: ['smotheredMate'], prerequisiteIds: ['fork', 'double-check'], baseDifficulty: 4, active: true },
  { id: 'mate-in-2', name: 'Mate in Two', category: 'tactic',
    lichessThemes: ['mateIn2'], prerequisiteIds: ['back-rank-mate'], baseDifficulty: 3, active: true },
  { id: 'pawn-endgame', name: 'Pawn Endgames', category: 'endgame',
    lichessThemes: ['pawnEndgame'], prerequisiteIds: ['hanging-piece'], baseDifficulty: 3, active: true },
  { id: 'rook-endgame', name: 'Rook Endgames', category: 'endgame',
    lichessThemes: ['rookEndgame'], prerequisiteIds: ['pawn-endgame'], baseDifficulty: 4, active: true },
  { id: 'knight-endgame', name: 'Knight Endgames', category: 'endgame',
    lichessThemes: ['knightEndgame'], prerequisiteIds: ['pawn-endgame'], baseDifficulty: 4, active: true },
  // Sentinel (DEC-G) — never on the galaxy map; FK target for low-confidence labels.
  { id: UNCLASSIFIED_CONCEPT_ID, name: 'Unclassified', category: 'tactic',
    lichessThemes: [], prerequisiteIds: [], baseDifficulty: 0, active: false },
];

/** Deduped union of all active concepts' lichessThemes (WS07 ingest filter, DEC-B). */
export const SEEDED_LICHESS_THEMES: string[] = [
  ...new Set(SEED_CONCEPTS.filter((c) => c.active).flatMap((c) => c.lichessThemes)),
];

export function conceptById(id: string): Concept | undefined {
  return SEED_CONCEPTS.find((c) => c.id === id);
}
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './concepts';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/concepts.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/concepts.ts packages/shared/src/index.ts packages/shared/test/concepts.test.ts
git commit -m "feat(shared): add seed concept taxonomy + sentinel (§12.1, DEC-G/DEC-V)"
```

---

## Task 10: Committed Lichess theme-vocabulary snapshot (`lichessThemes.ts`, REM-F2)

**Files:**
- Create: `packages/shared/src/lichessThemes.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './lichessThemes';`)
- Test: `packages/shared/test/lichessThemes.test.ts`

**Interfaces:**
- Consumes: `SEEDED_LICHESS_THEMES` (Task 9) for the integrity test.
- Produces (REM-F2): `export const LICHESS_THEME_VOCAB: readonly string[];` — the committed static list of valid Lichess puzzle-theme tokens (the ~70 canonical `puzzleTheme` tokens). The root `verify:themes` CI gate (Task 1) asserts every active seed concept's `lichessThemes` value exists in THIS list — **never** the multi-GB live dump (REM-F2 / build-feasibility findings). A separate, manually-run quarterly job (owned out-of-band by the WS07 ingest operator) refreshes this snapshot from a fresh dump.

> This decouples the merge-blocking `verify:themes` gate from any GB-scale download. The list is the canonical Lichess `puzzleTheme` vocabulary; it MUST be a superset of `SEEDED_LICHESS_THEMES` (the integrity test enforces this so the seed taxonomy can never reference a non-vocab theme).

- [ ] **Step 1: Write the failing test**

`packages/shared/test/lichessThemes.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { LICHESS_THEME_VOCAB, SEEDED_LICHESS_THEMES } from '../src/index';

describe('committed Lichess theme vocabulary (REM-F2)', () => {
  it('is a non-trivial deduped token list', () => {
    expect(LICHESS_THEME_VOCAB.length).toBeGreaterThan(50);
    expect(new Set(LICHESS_THEME_VOCAB).size).toBe(LICHESS_THEME_VOCAB.length);
  });

  it('contains every seeded theme (verify:themes basis — no live dump)', () => {
    const vocab = new Set(LICHESS_THEME_VOCAB);
    for (const t of SEEDED_LICHESS_THEMES) {
      expect(vocab.has(t)).toBe(true);
    }
  });

  it('every token is camelCase (matches Lichess puzzleTheme keys)', () => {
    for (const t of LICHESS_THEME_VOCAB) expect(t).toMatch(/^[a-z][a-zA-Z0-9]+$/);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/lichessThemes.test.ts`
Expected: FAIL — `LICHESS_THEME_VOCAB` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/lichessThemes.ts`:
```ts
/**
 * Committed Lichess puzzle-theme vocabulary snapshot (REM-F2). The merge-blocking
 * `verify:themes` CI gate asserts every active seed concept's lichessThemes value is in
 * THIS list — never the multi-GB live dump. Refreshed quarterly by a manual operator job.
 * Source: Lichess puzzle theme keys (https://github.com/lichess-org/lila puzzleTheme).
 */
export const LICHESS_THEME_VOCAB: readonly string[] = [
  'advancedPawn', 'advantage', 'anastasiaMate', 'arabianMate', 'attackingF2F7',
  'attraction', 'backRankMate', 'bishopEndgame', 'bodenMate', 'capturingDefender',
  'castling', 'clearance', 'crushing', 'defensiveMove', 'deflection', 'discoveredAttack',
  'doubleBishopMate', 'doubleCheck', 'dovetailMate', 'enPassant', 'endgame', 'equality',
  'exposedKing', 'fork', 'hangingPiece', 'hookMate', 'interference', 'intermezzo',
  'kingsideAttack', 'knightEndgame', 'long', 'master', 'masterVsMaster', 'mate',
  'mateIn1', 'mateIn2', 'mateIn3', 'mateIn4', 'mateIn5', 'middlegame', 'oneMove',
  'opening', 'pawnEndgame', 'pin', 'promotion', 'queenEndgame', 'queenRookEndgame',
  'queensideAttack', 'quietMove', 'rookEndgame', 'sacrifice', 'short', 'skewer',
  'smotheredMate', 'superGM', 'trappedPiece', 'underPromotion', 'veryLong', 'xRayAttack',
  'zugzwang',
];
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './lichessThemes';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/lichessThemes.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/lichessThemes.ts packages/shared/src/index.ts packages/shared/test/lichessThemes.test.ts
git commit -m "feat(shared): commit Lichess theme-vocab snapshot for verify:themes (REM-F2)"
```

---

## Task 11: Villain roster contract (`villains.ts`, §5.4.5 — react-free)

**Files:**
- Create: `packages/shared/src/villains.ts`
- Modify: `packages/shared/src/types.ts` (add the `Villain` type) and `packages/shared/src/index.ts` (add `export * from './villains';`)
- Test: `packages/shared/test/villains.test.ts`

**Interfaces:**
- Consumes: nothing.
- Produces (coverage finding "villainForElo / Villain roster": ONE home, chosen = `@chessiant/shared`, so WS11/WS13 import the Elo→villain contract from `@chessiant/shared` and WS05 deletes its local copy):
  - `export type VillainId = 'gloop' | 'zib' | 'kraxx' | 'vexa' | 'mordak' | 'xarr-voth';`
  - `export interface Villain { id: VillainId; name: string; menace: 1|2|3|4|5|6; taunt: string; bandLabel: string; minElo: number; maxElo: number; }` — **react-free** (NO `portrait` field; the original §5.4.5 `portrait: ReactComponent` would pull React into shared, violating Global Constraints). WS05 owns `assets/characters/manifest.ts` mapping `villainId → portrait component` (REM-G3 placeholder SVGs), keyed by this `id`.
  - `export const VILLAINS: readonly Villain[];` — the §5.4.5 roster (6 bands), aligned with the DEC-L blunder-injection probability table.
  - `export function villainForElo(elo: number): Villain;` — returns the band's villain; clamps below `< 700` to Gloop and `>= 1700` to Xarr'Voth.

> **Why the data (not the art) lives in shared:** the band↔Elo mapping is a cross-cutting contract consumed by WS11 (PlaySetupScreen "Match my Rank" / slider) and WS13 (dashboard/profile). Keeping it as react-free data in `@chessiant/shared` resolves the three-way ownership disagreement (coverage finding) without violating the no-react rule; WS05 keys its placeholder portrait components off `villain.id`.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/villains.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { VILLAINS, villainForElo, type Villain } from '../src/index';

describe('villain roster (§5.4.5, react-free contract)', () => {
  it('has 6 bands with monotonic menace and no React portrait field', () => {
    expect(VILLAINS).toHaveLength(6);
    expect(VILLAINS.map((v) => v.menace)).toEqual([1, 2, 3, 4, 5, 6]);
    // react-free: no `portrait`/JSX field on the shared contract
    expect('portrait' in (VILLAINS[0] as object)).toBe(false);
  });

  it('villainForElo maps each band to the §5.4.5 roster', () => {
    expect(villainForElo(500).id).toBe('gloop');
    expect(villainForElo(699).id).toBe('gloop');
    expect(villainForElo(800).id).toBe('zib');
    expect(villainForElo(1000).id).toBe('kraxx');
    expect(villainForElo(1200).id).toBe('vexa');
    expect(villainForElo(1500).id).toBe('mordak');
    expect(villainForElo(1700).id).toBe('xarr-voth');
    expect(villainForElo(3200).id).toBe('xarr-voth');
  });

  it('every villain band is contiguous and covers the Elo line', () => {
    const sorted = [...VILLAINS].sort((a, b) => a.minElo - b.minElo);
    for (let i = 1; i < sorted.length; i++) {
      expect(sorted[i].minElo).toBe(sorted[i - 1].maxElo + 1);
    }
    const all: Villain = villainForElo(-100);
    expect(all.id).toBe('gloop'); // clamps below
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/villains.test.ts`
Expected: FAIL — `VILLAINS`/`villainForElo` not exported.

- [ ] **Step 3: Write minimal implementation**

Add the `Villain`/`VillainId` types to `packages/shared/src/types.ts` (so they sit with the other entity types):
```ts
// ── §5.4.5 villain roster (data contract; react-free — portraits owned by WS05) ──
export type VillainId = 'gloop' | 'zib' | 'kraxx' | 'vexa' | 'mordak' | 'xarr-voth';
export interface Villain {
  id: VillainId;
  name: string;
  menace: 1 | 2 | 3 | 4 | 5 | 6;
  taunt: string;
  bandLabel: string;
  minElo: number;
  maxElo: number;
}
```

`packages/shared/src/villains.ts`:
```ts
import type { Villain } from './types';

/**
 * §5.4.5 evil-alien roster (data only; react-free). WS05's assets/characters/manifest.ts
 * maps villain.id -> portrait component (REM-G3 placeholder SVGs). Bands align with the
 * DEC-L blunder-injection probability table so the feel matches engine behavior.
 */
export const VILLAINS: readonly Villain[] = [
  { id: 'gloop',     name: 'Gloop, the Goo Minion',   menace: 1, bandLabel: '< 700',     minElo: 0,    maxElo: 699,
    taunt: 'Bleep… I drool more than I think!' },
  { id: 'zib',       name: 'Zib, the Pebble Pirate',  menace: 2, bandLabel: '700–899',   minElo: 700,  maxElo: 899,
    taunt: 'Yarr! Hand over yer pawns!' },
  { id: 'kraxx',     name: 'Kraxx, the Scrap Mechanic', menace: 3, bandLabel: '900–1099', minElo: 900,  maxElo: 1099,
    taunt: 'I built a trap just for you.' },
  { id: 'vexa',      name: 'Vexa, the Mind-Leech',    menace: 4, bandLabel: '1100–1319', minElo: 1100, maxElo: 1319,
    taunt: 'I can read your every move.' },
  { id: 'mordak',    name: 'Mordak, the Warlord',     menace: 5, bandLabel: '1320–1699', minElo: 1320, maxElo: 1699,
    taunt: 'My legions do not blunder.' },
  { id: 'xarr-voth', name: "Overlord Xarr'Voth",      menace: 6, bandLabel: '>= 1700',   minElo: 1700, maxElo: 100000,
    taunt: 'You amuse me, cadet. Briefly.' },
];

/** Map a botStrengthElo to its villain (§5.4.5). Clamps below 700 and at/above 1700. */
export function villainForElo(elo: number): Villain {
  for (const v of VILLAINS) {
    if (elo >= v.minElo && elo <= v.maxElo) return v;
  }
  // elo below the first band -> Gloop; above last -> Xarr'Voth (defensive; ranges cover the line)
  return elo < VILLAINS[0]!.minElo ? VILLAINS[0]! : VILLAINS[VILLAINS.length - 1]!;
}
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './villains';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/villains.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/villains.ts packages/shared/src/types.ts packages/shared/src/index.ts packages/shared/test/villains.test.ts
git commit -m "feat(shared): add react-free villain roster + villainForElo (§5.4.5)"
```

---

## Task 12: Design tokens (`theme.ts`, §5.4)

**Files:**
- Create: `packages/shared/src/theme.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './theme';`)
- Test: `packages/shared/test/theme.test.ts`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `export const COLORS` — the §5.4.1 cosmic palette as `{ name: hex }`.
  - `export const RADII` — `{ card: '20px', btn: '16px', pill: '9999px', input: '12px' }`.
  - `export const FONTS` — `{ display, body, mono }` font-family stacks.
  - `export const TYPE_SCALE` — the §5.4.2 scale rows.
  - `export const MOTION` — spring constants `{ pageSpring: { type: 'spring', stiffness: 260, damping: 24 }, ... }`.
  - `export const CONTRAST_PAIRS` — the §5.4.1 verified pairs `{ fg, bg, target, use }[]` for the WS05 contrast lint test.
  - `export function contrastRatio(hexA: string, hexB: string): number;` — WCAG relative-luminance ratio, used by the token test + WS05.

> WS05 owns `tokens.css`/Tailwind `@theme`; it **imports these constants** from `@chessiant/shared` to generate the CSS variables, guaranteeing the design system and the contract never diverge.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/theme.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { COLORS, RADII, FONTS, MOTION, CONTRAST_PAIRS, contrastRatio } from '../src/index';

describe('design tokens (§5.4)', () => {
  it('exposes the cosmic palette', () => {
    expect(COLORS.spaceBg).toBe('#14132B');
    expect(COLORS.primary).toBe('#38E1B0');
    expect(COLORS.accent).toBe('#FF6B9D');
    expect(COLORS.ink).toBe('#20203A');
    expect(COLORS.card).toBe('#FFFFFF');
  });

  it('exposes radii, fonts, motion', () => {
    expect(RADII.card).toBe('20px');
    expect(FONTS.display).toContain('Baloo 2');
    expect(MOTION.pageSpring).toEqual({ type: 'spring', stiffness: 260, damping: 24 });
  });

  it('contrastRatio computes WCAG ratio (ink on white ~14.9)', () => {
    const r = contrastRatio(COLORS.ink, COLORS.card);
    expect(r).toBeGreaterThan(14);
    expect(r).toBeLessThan(16);
  });

  it('every documented contrast pair meets its target (§5.4.1)', () => {
    for (const p of CONTRAST_PAIRS) {
      expect(contrastRatio(p.fg, p.bg)).toBeGreaterThanOrEqual(p.target);
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/theme.test.ts`
Expected: FAIL — `theme` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/theme.ts` — values from §5.4.1/§5.4.2/§5.4.6:
```ts
/** Cosmic-cartoon design tokens (§5.4). WS05 turns these into CSS variables + Tailwind @theme. */
export const COLORS = {
  spaceBg: '#14132B',
  spaceBg2: '#241F47',
  panelAlt: '#2A2752',
  surface: '#FBFAFF',
  card: '#FFFFFF',
  ink: '#20203A',
  onDark: '#F4F3FF',
  muted: '#6E6B8F',
  primary: '#38E1B0',     // alien-mint
  primary700: '#1FB98E',
  accent: '#FF6B9D',      // cosmic-magenta
  highlight: '#FFC857',   // star-gold
  info: '#5B8DEF',        // nebula-blue
  success: '#4CD471',
  danger: '#FF5C5C',
  sqLight: '#E8E6FF',
  sqDark: '#6C63B5',
  sqLastmove: '#FFE08A',
  sqCheck: '#FF6B9D',
  sqHint: '#38E1B0',
} as const;

export const RADII = {
  card: '20px',
  btn: '16px',
  pill: '9999px',
  input: '12px',
} as const;

export const FONTS = {
  display: '"Baloo 2", system-ui, sans-serif',
  body: '"Nunito", system-ui, sans-serif',
  mono: '"JetBrains Mono", ui-monospace, monospace',
} as const;

/** §5.4.2 type scale: [name, sizeRem-or-clamp, family, weight, lineHeight]. */
export const TYPE_SCALE = {
  displayXl: { size: 'clamp(2rem, 5vw, 2.75rem)', font: 'display', weight: 800, line: 1.05 },
  displayLg: { size: 'clamp(1.6rem, 4vw, 2.1rem)', font: 'display', weight: 800, line: 1.1 },
  h1: { size: '1.5rem', font: 'display', weight: 700, line: 1.15 },
  h2: { size: '1.25rem', font: 'display', weight: 700, line: 1.2 },
  h3: { size: '1.125rem', font: 'display', weight: 600, line: 1.25 },
  body: { size: '1rem', font: 'body', weight: 400, line: 1.5 },
  bodyStrong: { size: '1rem', font: 'body', weight: 700, line: 1.5 },
  caption: { size: '0.875rem', font: 'body', weight: 600, line: 1.4 },
  overline: { size: '0.75rem', font: 'body', weight: 700, line: 1.3 },
  mono: { size: '0.9375rem', font: 'mono', weight: 400, line: 1.45 },
} as const;

/** §5.4.6 motion constants (Framer Motion). */
export const MOTION = {
  pageSpring: { type: 'spring', stiffness: 260, damping: 24 } as const,
  reducedFadeMs: 120,
  pieceLandScale: [1, 1.08, 1] as const,
  buttonPressScale: 0.96,
} as const;

/** §5.4.1 verified contrast pairs (fg on bg >= target). Asserted in this test + WS05 lint. */
export const CONTRAST_PAIRS: ReadonlyArray<{ fg: string; bg: string; target: number; use: string }> = [
  { fg: COLORS.ink, bg: COLORS.card, target: 4.5, use: 'body on cards' },
  { fg: COLORS.ink, bg: COLORS.surface, target: 4.5, use: 'body on page surface' },
  { fg: COLORS.muted, bg: COLORS.card, target: 4.5, use: 'secondary text' },
  { fg: COLORS.onDark, bg: COLORS.spaceBg, target: 4.5, use: 'text on starfield' },
  { fg: COLORS.onDark, bg: COLORS.panelAlt, target: 4.5, use: 'text on dark hero' },
  { fg: COLORS.primary700, bg: COLORS.card, target: 3, use: 'mint link (large/UI)' },
  { fg: COLORS.ink, bg: COLORS.primary, target: 4.5, use: 'text on mint button' },
  { fg: COLORS.onDark, bg: COLORS.accent, target: 3, use: 'text on magenta (large/UI)' },
  { fg: COLORS.ink, bg: COLORS.highlight, target: 4.5, use: 'text on gold pill' },
];

// ── WCAG relative-luminance contrast ratio ─────────────────────────────────────
function hexToRgb(hex: string): [number, number, number] {
  const h = hex.replace('#', '');
  return [
    parseInt(h.slice(0, 2), 16),
    parseInt(h.slice(2, 4), 16),
    parseInt(h.slice(4, 6), 16),
  ];
}
function relLuminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  }) as [number, number, number];
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export function contrastRatio(hexA: string, hexB: string): number {
  const la = relLuminance(hexA);
  const lb = relLuminance(hexB);
  const [hi, lo] = la >= lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
}
```

Add to `packages/shared/src/index.ts`:
```ts
export * from './theme';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/theme.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/theme.ts packages/shared/src/index.ts packages/shared/test/theme.test.ts
git commit -m "feat(shared): add cosmic design tokens + WCAG contrast helper (§5.4)"
```

---

## Task 13: Zod request schemas (`schemas.ts`)

**Files:**
- Create: `packages/shared/src/schemas.ts`
- Modify: `packages/shared/src/index.ts` (add `export * from './schemas';`)
- Test: `packages/shared/test/schemas.test.ts`

**Interfaces:**
- Consumes: enums (Task 2), DTO types (Task 5) for `z.infer` parity assertions.
- Produces: a zod schema per request DTO, used by WS03's `validate(schema, data)` cross-cutting helper. Schemas are named `<endpoint>RequestSchema` (e.g. `playPersistGameRequestSchema`). Also exports `userSettingsSchema` (the DEC-P key set) and `partialUserSettingsSchema` used by `profileUpdateSettings`. Each schema's `z.infer` must structurally match the corresponding DTO interface. Reconciled changes: `profileDeleteAccountRequestSchema` validates `confirm: z.literal('DELETE')` (deps finding); `learningStartSessionRequestSchema` accepts optional `mode`/`conceptId`; `tutorCoachMistakeRequestSchema` validates the discriminated union (REM-C4).

- [ ] **Step 1: Write the failing test**

`packages/shared/test/schemas.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import {
  playPersistGameRequestSchema, contentGetPuzzlesRequestSchema,
  learningGradeMoveRequestSchema, learningStartSessionRequestSchema,
  userSettingsSchema, partialUserSettingsSchema,
  tutorGenerateLessonRequestSchema, tutorCoachMistakeRequestSchema,
  profileDeleteAccountRequestSchema,
} from '../src/index';

describe('zod request schemas', () => {
  it('accepts a valid playPersistGame request', () => {
    const ok = playPersistGameRequestSchema.safeParse({
      clientRequestId: 'uuid', movesUci: ['e2e4', 'c7c5'],
      userColor: 'white', result: 'white', botStrengthElo: 1400,
      endedAt: '2026-06-27T18:21:09Z',
    });
    expect(ok.success).toBe(true);
  });

  it('rejects illegal UCI and out-of-range Elo', () => {
    const bad = playPersistGameRequestSchema.safeParse({
      clientRequestId: 'u', movesUci: ['e2e9'], userColor: 'white',
      result: 'white', botStrengthElo: 99999, endedAt: 'x',
    });
    expect(bad.success).toBe(false);
  });

  it('contentGetPuzzles enforces limit 1..20 and excludePuzzleIds max 50', () => {
    expect(contentGetPuzzlesRequestSchema.safeParse({
      conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 5,
    }).success).toBe(true);
    expect(contentGetPuzzlesRequestSchema.safeParse({
      conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 0,
    }).success).toBe(false);
    expect(contentGetPuzzlesRequestSchema.safeParse({
      conceptId: 'fork', ratingBand: '1200',
      excludePuzzleIds: Array.from({ length: 51 }, (_, i) => `p${i}`), limit: 5,
    }).success).toBe(false);
  });

  it('learningGradeMove never accepts a correct flag (DEC-D)', () => {
    const parsed = learningGradeMoveRequestSchema.parse({
      clientRequestId: 'u', conceptId: 'fork', puzzleId: '00sHx',
      lineUci: ['d5f6'], hintsUsed: 0, correct: true,
    });
    expect('correct' in parsed).toBe(false); // stripped by the schema
  });

  it('learningStartSession accepts optional mode/conceptId (deps reconcile)', () => {
    expect(learningStartSessionRequestSchema.safeParse({
      clientRequestId: 'u', maxItems: 8,
    }).success).toBe(true);
    expect(learningStartSessionRequestSchema.safeParse({
      clientRequestId: 'u', maxItems: 8, mode: 'concept', conceptId: 'fork',
    }).success).toBe(true);
    expect(learningStartSessionRequestSchema.safeParse({
      clientRequestId: 'u', maxItems: 8, mode: 'bogus',
    }).success).toBe(false);
  });

  it('userSettings requires exactly the DEC-P key set', () => {
    const full = {
      boardTheme: 'classic', pieceSet: 'cburnett', showCoordinates: true,
      showLegalMoveHints: true, soundEnabled: true, confirmMoveOnDrop: false,
      autoPromoteQueen: true, preferredColor: 'random', personalizeLearning: false,
      coachTone: 'encouraging', dailyReviewGoal: 10, selfReportedRating: null,
      locale: 'en', emailOptIn: false,
    };
    expect(userSettingsSchema.safeParse(full).success).toBe(true);
    // extra key rejected
    expect(userSettingsSchema.safeParse({ ...full, hacker: 1 }).success).toBe(false);
    // selfReportedRating out of range rejected
    expect(userSettingsSchema.safeParse({ ...full, selfReportedRating: 99 }).success).toBe(false);
    // partial accepts a subset
    expect(partialUserSettingsSchema.safeParse({ coachTone: 'technical' }).success).toBe(true);
    expect(partialUserSettingsSchema.safeParse({ coachTone: 'bogus' }).success).toBe(false);
  });

  it('tutorGenerateLesson + tutorCoachMistake union + profileDeleteAccount schemas validate', () => {
    expect(tutorGenerateLessonRequestSchema.safeParse({
      conceptId: 'fork', level: 'beginner',
    }).success).toBe(true);
    // coachMistake discriminated union (REM-C4)
    expect(tutorCoachMistakeRequestSchema.safeParse({
      context: 'analysis', gameId: 'g1', ply: 12,
    }).success).toBe(true);
    expect(tutorCoachMistakeRequestSchema.safeParse({
      context: 'drill', conceptId: 'fork', puzzleId: '00sHx',
      attemptedUci: 'e2e4', hintLevel: 1, coachTone: 'encouraging',
    }).success).toBe(true);
    expect(tutorCoachMistakeRequestSchema.safeParse({ context: 'nope' }).success).toBe(false);
    // confirm literal 'DELETE' (deps reconcile)
    expect(profileDeleteAccountRequestSchema.safeParse({ confirm: 'DELETE' }).success).toBe(true);
    expect(profileDeleteAccountRequestSchema.safeParse({ confirm: true }).success).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/schemas.test.ts`
Expected: FAIL — `schemas` not exported.

- [ ] **Step 3: Write minimal implementation**

`packages/shared/src/schemas.ts`:
```ts
import { z } from 'zod';
import {
  COACH_TONES, GAME_RESULTS, LESSON_LEVELS, PLAYER_COLORS, PREFERRED_COLORS,
  SESSION_MODES,
} from './enums';

// Reusable primitives
const uci = z.string().regex(/^[a-h][1-8][a-h][1-8][qrbn]?$/, 'invalid UCI');
const ratingBand = z.string().regex(/^\d{4}$/, 'ratingBand must be a 4-digit band, e.g. "1200"');
const elo = z.number().int().min(400).max(3200);
const conceptId = z.string().min(1).max(64);

// ── §7.10.3 UserSettings (DEC-P) — EXACT key set, strict (no extra keys) ────────
export const userSettingsSchema = z
  .object({
    boardTheme: z.string().min(1),
    pieceSet: z.string().min(1),
    showCoordinates: z.boolean(),
    showLegalMoveHints: z.boolean(),
    soundEnabled: z.boolean(),
    confirmMoveOnDrop: z.boolean(),
    autoPromoteQueen: z.boolean(),
    preferredColor: z.enum(PREFERRED_COLORS),
    personalizeLearning: z.boolean(),
    coachTone: z.enum(COACH_TONES),
    dailyReviewGoal: z.number().int().min(0).max(100),
    selfReportedRating: z.union([z.null(), z.number().int().min(400).max(2800)]),
    locale: z.string().min(1),       // REM-G1: MVP English-only; stored but no i18n machinery
    emailOptIn: z.boolean(),
  })
  .strict();
export const partialUserSettingsSchema = userSettingsSchema.partial().strict();

// ── §7.5.1 playPersistGame ─────────────────────────────────────────────────────
export const playPersistGameRequestSchema = z
  .object({
    clientRequestId: z.string().min(1),
    movesUci: z.array(uci).max(600),
    startFen: z.string().optional(),
    userColor: z.enum(PLAYER_COLORS),
    result: z.enum(GAME_RESULTS),
    botStrengthElo: elo,
    endedAt: z.string().min(1),
    hadTakeback: z.boolean().optional(),
    strengthOverridden: z.boolean().optional(),
  })
  .strict();

// ── §7.6 analysis ──────────────────────────────────────────────────────────────
export const analysisRerunRequestSchema = z.object({ gameId: z.string().min(1) }).strict();
export const analysisGetRequestSchema = z.object({ gameId: z.string().min(1) }).strict();

// ── §7.7 content ───────────────────────────────────────────────────────────────
export const contentGetPuzzlesRequestSchema = z
  .object({
    conceptId,
    ratingBand,
    excludePuzzleIds: z.array(z.string()).max(50),
    limit: z.number().int().min(1).max(20),
  })
  .strict();
export const contentGetConceptsRequestSchema = z
  .object({
    conceptIds: z.array(conceptId).optional(),
    includeInactive: z.boolean().optional(),
  })
  .strict();

// ── §7.8 tutor ─────────────────────────────────────────────────────────────────
export const tutorGenerateLessonRequestSchema = z
  .object({
    conceptId,
    level: z.enum(LESSON_LEVELS),
    regenerate: z.boolean().optional(),
    personalize: z.boolean().optional(),
  })
  .strict();
export const tutorStreamLessonRequestSchema = z
  .object({
    conceptId,
    level: z.enum(LESSON_LEVELS),
    personalize: z.boolean().optional(),
  })
  .strict();
// REM-C4: tutorCoachMistake is a discriminated union (analysis | drill).
export const tutorCoachMistakeRequestSchema = z.discriminatedUnion('context', [
  z.object({ context: z.literal('analysis'), gameId: z.string().min(1), ply: z.number().int().min(1) }).strict(),
  z.object({
    context: z.literal('drill'),
    conceptId,
    puzzleId: z.string().min(1),
    attemptedUci: uci,
    hintLevel: z.number().int().min(0).max(5),
    coachTone: z.enum(COACH_TONES),
  }).strict(),
]);
export const tutorGradeCheckRequestSchema = z
  .object({
    conceptId,
    level: z.enum(LESSON_LEVELS),
    userAnswer: z.string().min(1).max(4000),
  })
  .strict();

// ── §7.9 learning ──────────────────────────────────────────────────────────────
export const learningStartSessionRequestSchema = z
  .object({
    clientRequestId: z.string().min(1),
    maxItems: z.number().int().min(1).max(20),
    mode: z.enum(SESSION_MODES).optional(),
    conceptId: conceptId.optional(),
    personalize: z.boolean().optional(),
  })
  .strict();
export const learningGradeMoveRequestSchema = z
  .object({
    clientRequestId: z.string().min(1),
    conceptId,
    puzzleId: z.string().min(1),
    lineUci: z.array(uci),
    hintsUsed: z.number().int().min(0),
    msToSolve: z.number().int().min(0).optional(),
  })
  .strip(); // unknown keys (e.g. a forged `correct`) are silently dropped (DEC-D)
export const learningGetReviewQueueRequestSchema = z
  .object({
    withinDays: z.number().int().min(0).optional(),
    limit: z.number().int().min(1).max(200).optional(),
  })
  .strict();
export const learningGetConceptCardsRequestSchema = z
  .object({ conceptIds: z.array(conceptId).optional() })
  .strict();
export const learningGetCurriculumRequestSchema = z.object({}).strict();

// ── §7.10 profile ──────────────────────────────────────────────────────────────
export const profileGetRequestSchema = z.object({}).strict();
export const profileUpdateSettingsRequestSchema = z
  .object({ settings: partialUserSettingsSchema })
  .strict();
// deps reconcile: confirm is the literal phrase 'DELETE' (matches WS06 handler).
export const profileDeleteAccountRequestSchema = z
  .object({ confirm: z.literal('DELETE') })
  .strict();
```

> **`.strict()` vs `.strip()` on `learningGradeMoveRequestSchema` (DEC-D):** the PRD requires the server to never accept a client-supplied `correct`. The test calls `.parse({...correct:true})` and asserts `'correct' in parsed === false`. With `.strict()` the call would THROW on the unknown key rather than strip it. **Decision: this one schema uses the default `.strip()` (omit `.strict()`)** so unknown keys are silently dropped and the assertion holds. All other request schemas use `.strict()` to reject unknown keys.

Add to `packages/shared/src/index.ts`:
```ts
export * from './schemas';
```

- [ ] **Step 4: Run test + typecheck**

Run: `pnpm --filter @chessiant/shared test test/schemas.test.ts`
Expected: PASS.

Run: `pnpm --filter @chessiant/shared typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/shared/src/schemas.ts packages/shared/src/index.ts packages/shared/test/schemas.test.ts
git commit -m "feat(shared): add zod request schemas mirroring §7 DTOs (REM-C4, DELETE confirm)"
```

---

## Task 14: `firebase.json` + `.firebaserc` skeleton (emulators + hosting + functions)

**Files:**
- Create: `firebase.json`
- Create: `.firebaserc`
- Test: `packages/shared/test/firebaseConfig.test.ts` (a JSON-shape unit test owned by shared, since shared is the package with a test runner; WS01 also owns `firebase.json`)

**Interfaces:**
- Consumes: nothing.
- Produces: the emulator + hosting + functions skeleton that WS02 (rules/indexes filenames), WS05 (built `public` dir), WS03 (functions source dir), and WS14 (deploy targets + `hosting.headers` values) build on. **Ownership reconciliation (firebase.json findings):** WS01 OWNS the full `firebase.json` file content and is the ONLY hand-editor. WS02 supplies the `firestore.rules`/`firestore.indexes.json` filenames as VALUES (already referenced here; WS02 drops the files in without touching this file). WS14 supplies `hosting.headers` VALUES for WS01 to paste, and WS14's CI `--check` asserts equality with its fragment. Per REM-G2 the default stockfish.js path is **single-threaded**, so **no COOP/COEP headers are needed**; `hosting.headers` is omitted from the skeleton (off by default) and only added if multi-threaded WASM is later enabled (documented, off).

> **Boundary note:** WS01 does **not** author `firestore.rules` or `firestore.indexes.json` (WS02 owns them). The emulator ports declared here (auth 9099, firestore 8080, functions 5001) are the canonical ports the `@chessiant/testkit` harness (Task 15) and every WS02/03/06–10 emulator suite connect to — one source of truth (resolves the "fixed emulator ports declared in firebase.json" ambiguity finding). The `functions.source` points at `functions` (created by WS02/WS03). The `hosting.public` points at `apps/web/dist` (built by WS05). These are forward references — valid in `firebase.json` even before the dirs exist.

- [ ] **Step 1: Write the failing test**

`packages/shared/test/firebaseConfig.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const root = resolve(__dirname, '../../..'); // packages/shared/test -> repo root

describe('firebase.json skeleton', () => {
  it('declares the auth/firestore/functions emulators on canonical ports', () => {
    const cfg = JSON.parse(readFileSync(resolve(root, 'firebase.json'), 'utf8'));
    expect(cfg.emulators.auth.port).toBe(9099);
    expect(cfg.emulators.firestore.port).toBe(8080);
    expect(cfg.emulators.functions.port).toBe(5001);
    expect(cfg.emulators.ui.enabled).toBe(true);
  });

  it('references the WS02-owned rules + indexes filenames', () => {
    const cfg = JSON.parse(readFileSync(resolve(root, 'firebase.json'), 'utf8'));
    expect(cfg.firestore.rules).toBe('firestore.rules');
    expect(cfg.firestore.indexes).toBe('firestore.indexes.json');
  });

  it('points functions.source at functions and hosting.public at apps/web/dist with SPA rewrite', () => {
    const cfg = JSON.parse(readFileSync(resolve(root, 'firebase.json'), 'utf8'));
    expect(cfg.functions.source).toBe('functions');
    expect(cfg.hosting.public).toBe('apps/web/dist');
    expect(cfg.hosting.rewrites).toContainEqual({ source: '**', destination: '/index.html' });
  });

  it('declares NO COOP/COEP headers by default (REM-G2: single-thread stockfish)', () => {
    const cfg = JSON.parse(readFileSync(resolve(root, 'firebase.json'), 'utf8'));
    // hosting.headers is reserved for WS14 to paste its fragment; the skeleton ships without it.
    expect(cfg.hosting.headers ?? []).toEqual([]);
  });

  it('.firebaserc has a default project alias', () => {
    const rc = JSON.parse(readFileSync(resolve(root, '.firebaserc'), 'utf8'));
    expect(rc.projects.default).toBeDefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/shared test test/firebaseConfig.test.ts`
Expected: FAIL — `firebase.json` does not exist.

- [ ] **Step 3: Write minimal implementation**

`firebase.json`:
```json
{
  "firestore": {
    "rules": "firestore.rules",
    "indexes": "firestore.indexes.json"
  },
  "functions": {
    "source": "functions",
    "runtime": "nodejs20",
    "predeploy": ["pnpm --filter ./functions build"]
  },
  "hosting": {
    "public": "apps/web/dist",
    "ignore": ["firebase.json", "**/.*", "**/node_modules/**"],
    "rewrites": [{ "source": "**", "destination": "/index.html" }]
  },
  "emulators": {
    "auth": { "port": 9099 },
    "firestore": { "port": 8080 },
    "functions": { "port": 5001 },
    "hosting": { "port": 5000 },
    "ui": { "enabled": true, "port": 4000 },
    "singleProjectMode": true
  }
}
```

> `hosting.headers` is intentionally absent (REM-G2). If multi-threaded WASM is ever enabled, WS14 supplies the COOP/COEP + CSP `hosting.headers` block for WS01 to paste, and WS14's CI `--check` enforces it; until then the single-thread stockfish path needs no cross-origin isolation.

`.firebaserc`:
```json
{
  "projects": {
    "default": "chessiant-dev"
  }
}
```

- [ ] **Step 4: Run test (no typecheck — JSON only)**

Run: `pnpm --filter @chessiant/shared test test/firebaseConfig.test.ts`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add firebase.json .firebaserc packages/shared/test/firebaseConfig.test.ts
git commit -m "chore: add firebase.json + .firebaserc skeleton (emulators/hosting/functions; no COOP/COEP per REM-G2)"
```

---

## Task 15: `@chessiant/testkit` — shared fakes, fixtures, emulator harness, MSW (REM-B2)

This task creates the SECOND WS01-owned package: `@chessiant/testkit`. It is the single home (REM-B2) for the Firebase emulator harness, the MSW server + DEC-Q handler factory, `FakeLLMProvider`, and the committed canonical fixtures. `FakeMoveProvider` is owned by WS04 in `packages/engine` and **re-exported** here. No other plan invents its own fakes/harness/fixtures (resolves the "no owner for fakes/fixtures/emulator setup/MSW" findings). The package is test-infrastructure only and is never bundled into the web app.

> **Phasing note (large but cohesive):** This task is internally phased — (15.1) package skeleton + fixtures + `FakeLLMProvider`, then (15.2) the emulator harness + MSW + `FakeMoveProvider` re-export. Both phases are independently committable.

**Files (15.1 — skeleton + fixtures + LLM fake):**
- Create: `packages/testkit/package.json`
- Create: `packages/testkit/tsconfig.json`
- Create: `packages/testkit/vitest.config.ts`
- Create: `packages/testkit/src/index.ts`
- Create: `packages/testkit/fixtures/puzzles.sample.json`
- Create: `packages/testkit/fixtures/gameAnalysis.sample.json`
- Create: `packages/testkit/fixtures/playerProfile.sample.json`
- Create: `packages/testkit/fixtures/sessionItems.sample.json`
- Create: `packages/testkit/fixtures/fens.sample.json`
- Create: `packages/testkit/src/fixtures.ts`
- Create: `packages/testkit/src/fakeLLMProvider.ts`
- Test: `packages/testkit/test/fixtures.test.ts`
- Test: `packages/testkit/test/fakeLLMProvider.test.ts`

**Interfaces (15.1):**
- Consumes: `@chessiant/shared` (`Puzzle`, `GameAnalysis`, `PlayerProfile`, `SessionItem`, `SEED_CONCEPTS`, `SEEDED_LICHESS_THEMES`, `LLMProvider`, `LLMCompleteParams`, `LLMResult`).
- Produces (REM-B2):
  - `export const SAMPLE_PUZZLES: Puzzle[];` — the ~120-puzzle deterministic set WITH `movesUci`, valid themes spanning `SEED_CONCEPTS`, assigned `ratingBand`+`rand`. Loaded from `fixtures/puzzles.sample.json` and typed. **Test-only — never bundled to web.**
  - `export const SAMPLE_GAME_ANALYSIS: GameAnalysis;`, `export const SAMPLE_PLAYER_PROFILE: PlayerProfile;`, `export const SAMPLE_SESSION_ITEMS: SessionItem[];`, `export const SAMPLE_FENS: string[];`.
  - re-export `SEED_CONCEPTS` from `@chessiant/shared` so tests pull concepts from one place.
  - `export class FakeLLMProvider implements LLMProvider` — deterministic, fixture-driven (the same `requestId`/system prompt yields the same output; `complete()` returns a text result, a structured result when `schema` is passed, or a stream when `stream:true`). Used by every backend tutor test and the hermetic e2e (REM-F3) so no live Anthropic key is ever needed.

- [ ] **Step 1 (15.1): Write the failing tests**

`packages/testkit/test/fixtures.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import {
  SAMPLE_PUZZLES, SAMPLE_GAME_ANALYSIS, SAMPLE_PLAYER_PROFILE, SAMPLE_SESSION_ITEMS,
  SAMPLE_FENS, SEED_CONCEPTS,
} from '../src/index';
import { SEEDED_LICHESS_THEMES } from '@chessiant/shared';

describe('@chessiant/testkit fixtures (REM-B2)', () => {
  it('ships a deterministic puzzle set with solutions spanning the seeded themes', () => {
    expect(SAMPLE_PUZZLES.length).toBeGreaterThanOrEqual(100);
    const seeded = new Set(SEEDED_LICHESS_THEMES);
    for (const p of SAMPLE_PUZZLES) {
      expect(p.movesUci.length).toBeGreaterThan(0);           // solution present
      expect(p.ratingBand).toMatch(/^\d{4}$/);
      expect(p.rand).toBeGreaterThanOrEqual(0);
      expect(p.rand).toBeLessThanOrEqual(1);
      expect(p.themes.some((t) => seeded.has(t))).toBe(true); // at least one seeded theme
    }
    // every active seeded theme is covered by at least one puzzle
    for (const t of SEEDED_LICHESS_THEMES) {
      expect(SAMPLE_PUZZLES.some((p) => p.themes.includes(t))).toBe(true);
    }
  });

  it('exposes a canonical GameAnalysis, PlayerProfile, SessionItem[], FENs and the seed concepts', () => {
    expect(SAMPLE_GAME_ANALYSIS.perMove.length).toBeGreaterThan(0);
    expect(SAMPLE_GAME_ANALYSIS.mistakes.length).toBeGreaterThan(0);
    expect(typeof SAMPLE_PLAYER_PROFILE.estimatedRating === 'number'
      || SAMPLE_PLAYER_PROFILE.estimatedRating === null).toBe(true);
    expect(SAMPLE_SESSION_ITEMS.some((s) => s.kind === 'drill')).toBe(true);
    expect(SAMPLE_FENS.length).toBeGreaterThan(0);
    expect(SEED_CONCEPTS).toHaveLength(17);
  });
});
```

`packages/testkit/test/fakeLLMProvider.test.ts`:
```ts
import { describe, it, expect } from 'vitest';
import { FakeLLMProvider } from '../src/index';
import type { LLMCompleteParams } from '@chessiant/shared';

const base: LLMCompleteParams = {
  system: 'You are Nova.', messages: [{ role: 'user', content: 'teach forks' }],
  maxOutputTokens: 1000, requestId: 'req-1',
};

describe('FakeLLMProvider (REM-B2; deterministic)', () => {
  it('implements LLMProvider and returns a deterministic text result', async () => {
    const llm = new FakeLLMProvider();
    const a = await llm.complete(base);
    const b = await llm.complete(base);
    expect(a.kind).toBe('text');
    if (a.kind === 'text' && b.kind === 'text') expect(a.text).toBe(b.text); // deterministic
    expect(llm.tier === 'upper' || llm.tier === 'cheap').toBe(true);
  });

  it('returns a structured result when a schema is supplied', async () => {
    const llm = new FakeLLMProvider();
    const r = await llm.complete({ ...base, schema: { type: 'object' } });
    expect(r.kind).toBe('structured');
  });

  it('returns a stream when stream:true', async () => {
    const llm = new FakeLLMProvider();
    const r = await llm.complete({ ...base, stream: true });
    expect(r.kind).toBe('stream');
    if (r.kind === 'stream') {
      let acc = '';
      for await (const chunk of r.textStream) acc += chunk;
      const final = await r.finalMessage();
      expect(final.text).toBe(acc);
    }
  });
});
```

- [ ] **Step 2 (15.1): Run tests to verify they fail**

Run: `pnpm --filter @chessiant/testkit test`
Expected: FAIL — `@chessiant/testkit` not yet a package.

- [ ] **Step 3 (15.1): Write minimal implementation**

`packages/testkit/package.json`:
```json
{
  "name": "@chessiant/testkit",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "main": "./dist/index.js",
  "module": "./dist/index.js",
  "types": "./dist/index.d.ts",
  "exports": {
    ".": { "types": "./dist/index.d.ts", "import": "./dist/index.js" },
    "./*": { "types": "./dist/*.d.ts", "import": "./dist/*.js" }
  },
  "scripts": {
    "build": "tsc -p tsconfig.json",
    "typecheck": "tsc -p tsconfig.json --noEmit",
    "lint": "eslint \"src/**/*.ts\" \"test/**/*.ts\"",
    "test": "vitest run"
  },
  "dependencies": {
    "@chessiant/shared": "workspace:*",
    "@firebase/rules-unit-testing": "^3.0.4",
    "firebase-admin": "^12.5.0",
    "msw": "^2.4.9"
  },
  "peerDependencies": {
    "@chessiant/engine": "workspace:*"
  },
  "peerDependenciesMeta": {
    "@chessiant/engine": { "optional": true }
  },
  "devDependencies": {
    "vitest": "^2.0.5"
  }
}
```

> `@chessiant/engine` is an OPTIONAL peer (WS04, Wave 1) so `@chessiant/testkit` builds in Wave 0 before the engine package exists. The `moveProvider.ts` re-export (Task 15.2) is written to tolerate the engine being absent at Wave-0 build time (see its note); WS04 then provides `FakeMoveProvider` in Wave 1 and the re-export resolves.

`packages/testkit/tsconfig.json`:
```json
{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": {
    "outDir": "dist",
    "rootDir": "src",
    "resolveJsonModule": true,
    "tsBuildInfoFile": "dist/.tsbuildinfo"
  },
  "include": ["src/**/*.ts"],
  "exclude": ["dist", "node_modules", "test"]
}
```

`packages/testkit/vitest.config.ts`:
```ts
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    include: ['test/**/*.test.ts'],
  },
});
```

`packages/testkit/fixtures/puzzles.sample.json` — a committed array of ~120 `Puzzle` objects. Each row MUST be a valid `Puzzle` (`puzzleId, fen, sideToMove, movesUci[], rating, ratingDeviation, ratingBand, rand, popularity, nbPlays, themes[], openingTags[], gameUrl`), with `themes` drawn from `SEEDED_LICHESS_THEMES` so the set spans every seeded concept across a couple of rating bands. **Authoring guidance:** generate the rows so that for every theme `t` in `SEEDED_LICHESS_THEMES` there are ≥ 6 puzzles whose `themes` include `t`, spread across `ratingBand` `'0800'`,`'1200'`,`'1600'`; `rand` evenly spaced in `[0,1)`; `movesUci` a short legal solution line for the FEN. Example shape (one row):
```json
[
  {
    "puzzleId": "TK0001",
    "fen": "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
    "sideToMove": "w",
    "movesUci": ["f3g5", "d7d5", "e4d5"],
    "rating": 820,
    "ratingDeviation": 80,
    "ratingBand": "0800",
    "rand": 0.0123,
    "popularity": 90,
    "nbPlays": 1200,
    "themes": ["fork", "short"],
    "openingTags": [],
    "gameUrl": "https://lichess.org/training/TK0001"
  }
]
```

`packages/testkit/fixtures/gameAnalysis.sample.json` — one `GameAnalysis` object (with `perMove: AnalyzedMove[]` incl. `san`, `mistakes: Mistake[]` referencing a seeded `conceptId`, plus a forced-mate move with `evalAfterCp:null, mateAfter:-3` to exercise DEC-I). `analyzedAt` is an ISO string placeholder the loader converts to a `TimestampLike` shim.

`packages/testkit/fixtures/playerProfile.sample.json` — one `PlayerProfile` post-analysis (gamesAnalyzed ≥ 3, estimatedRating a number, a couple of `conceptStrengths`).

`packages/testkit/fixtures/sessionItems.sample.json` — a `SessionItem[]` with at least one `kind:'drill'` (carrying an inline `puzzle: PuzzleServeDTO`, REM-C8) and one `kind:'lesson'`.

`packages/testkit/fixtures/fens.sample.json` — a `string[]` of canonical FENs (start position, a fork tactic, a back-rank mate, a pawn endgame).

`packages/testkit/src/fixtures.ts`:
```ts
import type {
  GameAnalysis, PlayerProfile, Puzzle, SessionItem, TimestampLike,
} from '@chessiant/shared';
import puzzlesJson from '../fixtures/puzzles.sample.json' assert { type: 'json' };
import gameAnalysisJson from '../fixtures/gameAnalysis.sample.json' assert { type: 'json' };
import playerProfileJson from '../fixtures/playerProfile.sample.json' assert { type: 'json' };
import sessionItemsJson from '../fixtures/sessionItems.sample.json' assert { type: 'json' };
import fensJson from '../fixtures/fens.sample.json' assert { type: 'json' };

export { SEED_CONCEPTS, SEEDED_LICHESS_THEMES } from '@chessiant/shared';

/** ISO-string timestamp fields in the JSON are shimmed to a TimestampLike for tests. */
function ts(iso: string): TimestampLike {
  const ms = Date.parse(iso);
  return { toDate: () => new Date(ms), toMillis: () => ms };
}

export const SAMPLE_PUZZLES: Puzzle[] = puzzlesJson as Puzzle[];
export const SAMPLE_FENS: string[] = fensJson as string[];
export const SAMPLE_SESSION_ITEMS: SessionItem[] = sessionItemsJson as SessionItem[];

export const SAMPLE_GAME_ANALYSIS: GameAnalysis = {
  ...(gameAnalysisJson as unknown as GameAnalysis),
  analyzedAt: ts((gameAnalysisJson as { analyzedAt: string }).analyzedAt),
};

export const SAMPLE_PLAYER_PROFILE: PlayerProfile = (() => {
  const raw = playerProfileJson as unknown as PlayerProfile & {
    updatedAt: string; rating: { lastRatingPeriodAt: string };
  };
  return {
    ...raw,
    updatedAt: ts(raw.updatedAt as unknown as string),
    rating: { ...raw.rating, lastRatingPeriodAt: ts(raw.rating.lastRatingPeriodAt as unknown as string) },
    calibration: null,
  } as PlayerProfile;
})();
```

`packages/testkit/src/fakeLLMProvider.ts`:
```ts
import type {
  LLMProvider, LLMCompleteParams, LLMResult, LLMTextResult, LLMUsage,
} from '@chessiant/shared';

const ZERO_USAGE: LLMUsage = {
  inputTokens: 0, outputTokens: 0, cacheReadInputTokens: 0,
  cacheCreationInputTokens: 0, costUsd: 0,
};

/** Deterministic, fixture-driven LLMProvider (REM-B2/REM-F3). No network, no key.
 *  Output is a pure function of (system + last user message + requestId). */
export class FakeLLMProvider implements LLMProvider {
  readonly modelId = 'fake-claude';
  readonly tier: 'upper' | 'cheap';
  constructor(tier: 'upper' | 'cheap' = 'upper') { this.tier = tier; }

  private render(p: LLMCompleteParams): string {
    const last = p.messages[p.messages.length - 1]?.content ?? '';
    return `NOVA[${this.tier}] ${p.system.slice(0, 16)} :: ${last.slice(0, 80)} #${p.requestId}`;
  }

  async complete(p: LLMCompleteParams): Promise<LLMResult> {
    if (p.schema && p.stream) {
      throw new Error('LLMConfigError: schema and stream are mutually exclusive');
    }
    const text = this.render(p);
    if (p.schema) {
      return {
        kind: 'structured', data: { ok: true, echo: text }, raw: JSON.stringify({ ok: true, echo: text }),
        usage: ZERO_USAGE, modelId: this.modelId, stopReason: 'end_turn',
      };
    }
    if (p.stream) {
      const chunks = text.match(/.{1,12}/g) ?? [text];
      const final: LLMTextResult = {
        kind: 'text', text, usage: ZERO_USAGE, modelId: this.modelId, stopReason: 'end_turn',
      };
      return {
        kind: 'stream',
        textStream: (async function* () { for (const c of chunks) yield c; })(),
        finalMessage: async () => final,
      };
    }
    return { kind: 'text', text, usage: ZERO_USAGE, modelId: this.modelId, stopReason: 'end_turn' };
  }
}
```

`packages/testkit/src/index.ts` (15.1 portion — extended in 15.2):
```ts
export * from './fixtures';
export * from './fakeLLMProvider';
```

- [ ] **Step 4 (15.1): Run tests + typecheck**

Run: `pnpm --filter @chessiant/testkit test`
Expected: PASS (`fixtures.test.ts`, `fakeLLMProvider.test.ts`).

Run: `pnpm --filter @chessiant/testkit typecheck`
Expected: PASS.

- [ ] **Step 5 (15.1): Commit**

```bash
git add packages/testkit/package.json packages/testkit/tsconfig.json packages/testkit/vitest.config.ts packages/testkit/fixtures packages/testkit/src/fixtures.ts packages/testkit/src/fakeLLMProvider.ts packages/testkit/src/index.ts packages/testkit/test/fixtures.test.ts packages/testkit/test/fakeLLMProvider.test.ts pnpm-lock.yaml
git commit -m "feat(testkit): scaffold @chessiant/testkit with fixtures + FakeLLMProvider (REM-B2)"
```

---

### Task 15.2: Emulator harness + MSW handler factory + FakeMoveProvider re-export

**Files (15.2):**
- Create: `packages/testkit/src/emulator.ts`
- Create: `packages/testkit/src/msw.ts`
- Create: `packages/testkit/src/moveProvider.ts`
- Modify: `packages/testkit/src/index.ts` (add the three re-exports)
- Test: `packages/testkit/test/emulator.test.ts`
- Test: `packages/testkit/test/msw.test.ts`

**Interfaces (15.2):**
- Consumes: `@chessiant/shared` paths/types, the fixtures from 15.1, `@firebase/rules-unit-testing`, `firebase-admin`, `msw`, and (optionally) `@chessiant/engine`'s `FakeMoveProvider`.
- Produces (REM-B2; resolves "every backend plan invents its own emulator connect/seed/teardown" + "each page plan writes its own MSW handlers"):
  - `export async function startEmulator(opts?): Promise<EmulatorHarness>` — connects to the Firestore emulator on the canonical port (8080 from `firebase.json`), returns `{ db, projectId, clearFirestore, seedConcepts, seedPuzzles, cleanup }`. Uses a fixed `RULES_TEST_PROJECT_ID` (`'chessiant-test'`) so every suite shares one project id (no flaky cross-suite drift).
  - `export async function withEmulator(fn: (h: EmulatorHarness) => Promise<void>): Promise<void>` — start → run → cleanup wrapper.
  - `seedConcepts(db)` writes `SEED_CONCEPTS` to `concepts/{id}`; `seedPuzzles(db, subset?)` writes `SAMPLE_PUZZLES` (or a subset) to `puzzles/{puzzleId}`. (Per REM-B2 the puzzle seed for emulator suites is the testkit fixture, never the live dump.)
  - `export function makeMswServer(overrides?)` — an MSW `setupServer` preloaded with one handler per DEC-Q callable + the SSE `tutorStreamLesson`, each returning a DTO-shaped response typed against `@chessiant/shared`. WS11–13 import this and override per-test (never redefine the base handlers).
  - `export { FakeMoveProvider } from './moveProvider';` — the WS04 fake, re-exported so consumers import both fakes from `@chessiant/testkit`.

> **Emulator-port single source of truth:** the harness reads the Firestore emulator host/port from `FIRESTORE_EMULATOR_HOST` (set by `firebase emulators:exec`) and falls back to `127.0.0.1:8080` — the canonical port declared in `firebase.json` (Task 14). Backend suites run under `firebase emulators:exec --only firestore` (or via the root `test:emulator` script) so the env var is present.

- [ ] **Step 1 (15.2): Write the failing tests**

`packages/testkit/test/emulator.test.ts`:
```ts
import { describe, it, expect, afterEach } from 'vitest';
import { withEmulator } from '../src/index';

// These run only when the Firestore emulator is reachable (CI sets FIRESTORE_EMULATOR_HOST
// via `firebase emulators:exec`). Locally without the emulator they are skipped.
const hasEmu = !!process.env.FIRESTORE_EMULATOR_HOST;
const maybe = hasEmu ? describe : describe.skip;

maybe('emulator harness (REM-B2)', () => {
  it('seeds concepts + puzzles then clears', async () => {
    await withEmulator(async (h) => {
      await h.seedConcepts(h.db);
      await h.seedPuzzles(h.db);
      const concepts = await h.db.collection('concepts').count().get();
      expect(concepts.data().count).toBe(17);
      const puzzles = await h.db.collection('puzzles').count().get();
      expect(puzzles.data().count).toBeGreaterThanOrEqual(100);
      await h.clearFirestore();
      const after = await h.db.collection('concepts').count().get();
      expect(after.data().count).toBe(0);
    });
  });
});
```

`packages/testkit/test/msw.test.ts`:
```ts
import { describe, it, expect, afterAll, beforeAll } from 'vitest';
import { makeMswServer } from '../src/index';

describe('MSW DEC-Q handler factory (REM-B2)', () => {
  const server = makeMswServer();
  beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
  afterAll(() => server.close());

  it('returns a DTO-shaped contentGetPuzzles response', async () => {
    // The factory registers handlers for the callable HTTP endpoints; exact base URL
    // matches the emulator functions origin used by the web ApiClient in tests.
    const res = await fetch(
      'http://127.0.0.1:5001/chessiant-test/us-central1/contentGetPuzzles',
      { method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ data: { conceptId: 'fork', ratingBand: '1200', excludePuzzleIds: [], limit: 3 } }) },
    );
    const body = await res.json();
    expect(Array.isArray(body.result.puzzles)).toBe(true);
  });
});
```

- [ ] **Step 2 (15.2): Run tests to verify they fail**

Run: `pnpm --filter @chessiant/testkit test`
Expected: FAIL — `emulator`/`msw` not exported (the emulator suite is skipped without the env var; the MSW suite fails until the factory exists).

- [ ] **Step 3 (15.2): Write minimal implementation**

`packages/testkit/src/emulator.ts`:
```ts
import { initializeTestEnvironment, type RulesTestEnvironment } from '@firebase/rules-unit-testing';
import type { Firestore } from 'firebase-admin/firestore';
import { conceptDoc, puzzleDoc } from '@chessiant/shared';
import type { Concept, Puzzle } from '@chessiant/shared';
import { SEED_CONCEPTS, SAMPLE_PUZZLES } from './fixtures';

const PROJECT_ID = 'chessiant-test';

export interface EmulatorHarness {
  env: RulesTestEnvironment;
  db: FirebaseFirestore.Firestore;
  projectId: string;
  clearFirestore(): Promise<void>;
  seedConcepts(db: FirebaseFirestore.Firestore, concepts?: Concept[]): Promise<void>;
  seedPuzzles(db: FirebaseFirestore.Firestore, puzzles?: Puzzle[]): Promise<void>;
  cleanup(): Promise<void>;
}

function emulatorHostPort(): { host: string; port: number } {
  const raw = process.env.FIRESTORE_EMULATOR_HOST ?? '127.0.0.1:8080';
  const [host, port] = raw.split(':');
  return { host: host || '127.0.0.1', port: Number(port) || 8080 };
}

export async function startEmulator(): Promise<EmulatorHarness> {
  const { host, port } = emulatorHostPort();
  const env = await initializeTestEnvironment({
    projectId: PROJECT_ID,
    firestore: { host, port },
  });
  // Admin-context Firestore that bypasses rules — for seeding/reads in backend tests.
  const ctx = env.unauthenticatedContext();
  const db = ctx.firestore() as unknown as FirebaseFirestore.Firestore;

  const seedConcepts = async (target: FirebaseFirestore.Firestore, concepts: Concept[] = SEED_CONCEPTS) => {
    const batch = target.batch();
    for (const c of concepts) batch.set(target.doc(conceptDoc(c.id)), { ...c, schemaVersion: 1 });
    await batch.commit();
  };
  const seedPuzzles = async (target: FirebaseFirestore.Firestore, puzzles: Puzzle[] = SAMPLE_PUZZLES) => {
    // chunk to stay within batch limits
    for (let i = 0; i < puzzles.length; i += 400) {
      const batch = target.batch();
      for (const p of puzzles.slice(i, i + 400)) batch.set(target.doc(puzzleDoc(p.puzzleId)), p);
      await batch.commit();
    }
  };

  return {
    env,
    db,
    projectId: PROJECT_ID,
    clearFirestore: () => env.clearFirestore(),
    seedConcepts,
    seedPuzzles,
    cleanup: () => env.cleanup(),
  };
}

export async function withEmulator(fn: (h: EmulatorHarness) => Promise<void>): Promise<void> {
  const h = await startEmulator();
  try {
    await h.clearFirestore();
    await fn(h);
  } finally {
    await h.cleanup();
  }
}
```

> **Note on the admin db cast:** `@firebase/rules-unit-testing` returns the web SDK Firestore; backend (functions) suites that need the admin SDK pass their own `admin.firestore()` to `seedConcepts/seedPuzzles` (both accept a `db` arg) while reusing this harness for lifecycle + `clearFirestore`. The cast keeps the helper usable from both the web and admin SDKs without pulling firebase-admin types into `@chessiant/shared`.

`packages/testkit/src/msw.ts`:
```ts
import { http, HttpResponse } from 'msw';
import { setupServer, type SetupServer } from 'msw/node';
import type {
  ContentGetPuzzlesResponse, ContentGetConceptsResponse, ProfileGetResponse,
} from '@chessiant/shared';
import { SAMPLE_PUZZLES, SAMPLE_PLAYER_PROFILE, SEED_CONCEPTS } from './fixtures';

const FN_BASE = 'http://127.0.0.1:5001/chessiant-test/us-central1';

/** One handler per DEC-Q callable, returning DTO-shaped { result } bodies (Firebase
 *  callable envelope). WS11-13 import this and pass `overrides` (extra msw handlers)
 *  per-test; they never redefine the base set. */
export function makeMswServer(overrides: Parameters<SetupServer['use']>[number][] = []): SetupServer {
  const toServe = SAMPLE_PUZZLES.slice(0, 3).map((p) => ({
    puzzleId: p.puzzleId, fen: p.fen, sideToMove: p.sideToMove,
    ratingBand: p.ratingBand, themes: p.themes,
  }));
  const handlers = [
    http.post(`${FN_BASE}/contentGetPuzzles`, () =>
      HttpResponse.json({ result: { puzzles: toServe } as ContentGetPuzzlesResponse })),
    http.post(`${FN_BASE}/contentGetConcepts`, () =>
      HttpResponse.json({ result: { concepts: SEED_CONCEPTS } as ContentGetConceptsResponse })),
    http.post(`${FN_BASE}/profileGet`, () =>
      HttpResponse.json({ result: { profile: SAMPLE_PLAYER_PROFILE } as ProfileGetResponse })),
    // ... handlers for the remaining DEC-Q callables (playPersistGame, analysisGet/Rerun,
    // tutorGenerateLesson/GradeCheck/CoachMistake, learningStartSession/GradeMove/
    // GetReviewQueue/GetConceptCards/GetCurriculum, profileUpdateSettings/DeleteAccount) and
    // a text/event-stream handler for tutorStreamLesson emitting delta/final frames.
  ];
  const server = setupServer(...handlers);
  if (overrides.length) server.use(...overrides);
  return server;
}
```

`packages/testkit/src/moveProvider.ts`:
```ts
// FakeMoveProvider is OWNED by WS04 (packages/engine; implements MoveProvider incl. the
// DEC-U superset) and re-exported here so consumers import both fakes from @chessiant/testkit
// (REM-B2). @chessiant/engine is an optional peer so this package builds in Wave 0; WS04
// (Wave 1) provides the implementation and this re-export resolves.
export { FakeMoveProvider } from '@chessiant/engine/testing';
```

> **Wave-0 build note:** because `@chessiant/engine` does not exist until Wave 1, leave `moveProvider.ts` and its `index.ts` re-export **commented out / behind a `// @ts-expect-error pending WS04`** during the WS01 build, OR ship a thin local placeholder that throws `new Error('FakeMoveProvider provided by WS04 (Wave 1)')` and is replaced by the real re-export the moment WS04 lands. WS01's DoD does NOT require the engine to exist; the testkit's `index.ts` re-export of `FakeMoveProvider` becomes live at the Wave-1 boundary. Document this single seam clearly so WS04 wires `@chessiant/engine/testing` → `FakeMoveProvider`.

Update `packages/testkit/src/index.ts`:
```ts
export * from './fixtures';
export * from './fakeLLMProvider';
export * from './emulator';
export * from './msw';
export * from './moveProvider'; // live once WS04 (Wave 1) provides @chessiant/engine/testing
```

- [ ] **Step 4 (15.2): Run tests + typecheck**

Run: `pnpm --filter @chessiant/testkit test`
Expected: PASS (`msw.test.ts`; `emulator.test.ts` runs green under `firebase emulators:exec --only firestore` in CI, skipped locally without the env var). For the WS01 local DoD, run the emulator suite once via: `firebase emulators:exec --only firestore "pnpm --filter @chessiant/testkit test"` and confirm green.

Run: `pnpm --filter @chessiant/testkit typecheck`
Expected: PASS (with the `moveProvider.ts` seam handled per the Wave-0 build note).

- [ ] **Step 5 (15.2): Commit**

```bash
git add packages/testkit/src/emulator.ts packages/testkit/src/msw.ts packages/testkit/src/moveProvider.ts packages/testkit/src/index.ts packages/testkit/test/emulator.test.ts packages/testkit/test/msw.test.ts pnpm-lock.yaml
git commit -m "feat(testkit): add emulator harness + MSW DEC-Q factory + FakeMoveProvider re-export seam (REM-B2)"
```

---

## Task 16: Build, full test sweep, and DoD gate

**Files:**
- Modify: `packages/shared/src/index.ts` (final review — ensure every module is re-exported, exactly once)
- Modify: `packages/testkit/src/index.ts` (final review — re-export surface)
- Test: all `packages/shared/test/*.test.ts` + `packages/testkit/test/*.test.ts` (full run)

**Interfaces:**
- Consumes: every prior task.
- Produces: built `packages/shared/dist/` + `packages/testkit/dist/` consumable by `apps/web` and `functions` via the workspace aliases, the green `verify:themes` gate, and a green WS01 Definition of Done that unblocks Wave 1.

- [ ] **Step 1: Verify the `@chessiant/shared` export surface is complete**

`packages/shared/src/index.ts` must read exactly:
```ts
export * from './enums';
export * from './fsrs';
export * from './types';
export * from './dto';
export * from './contracts';
export * from './defaults';
export * from './concepts';
export * from './lichessThemes';
export * from './villains';
export * from './paths';
export * from './theme';
export * from './schemas';
```

`packages/testkit/src/index.ts` must read exactly:
```ts
export * from './fixtures';
export * from './fakeLLMProvider';
export * from './emulator';
export * from './msw';
export * from './moveProvider'; // live once WS04 (Wave 1) provides @chessiant/engine/testing
```

- [ ] **Step 2: Run the full unit suites (expected PASS)**

Run: `pnpm --filter @chessiant/shared test`
Expected: PASS — `exports`, `types`, `fsrs`, `dto`, `contracts`, `defaults`, `concepts`, `lichessThemes`, `villains`, `paths`, `theme`, `schemas`, `firebaseConfig` all green.

Run: `pnpm --filter @chessiant/testkit test`
Expected: PASS — `fixtures`, `fakeLLMProvider`, `msw` green (the `emulator` suite is skipped without the env var; see Step 6 for the emulator-backed run).

- [ ] **Step 3: Run typecheck + lint (expected PASS)**

Run: `pnpm --filter @chessiant/shared typecheck && pnpm --filter @chessiant/testkit typecheck`
Expected: PASS (testkit's `moveProvider.ts` seam handled per the Task 15.2 Wave-0 build note).

Run: `pnpm --filter @chessiant/shared lint && pnpm --filter @chessiant/testkit lint`
Expected: PASS (no ESLint errors; fix any `no-unused-vars` by prefixing intentionally-unused with `_` or removing dead marker types).

- [ ] **Step 4: Build both packages (expected PASS) and confirm dist artifacts**

Run: `pnpm --filter @chessiant/shared build`
Expected: PASS — produces `packages/shared/dist/index.js` + `index.d.ts` and per-module `.d.ts` files.

Run: `pnpm --filter @chessiant/testkit build`
Expected: PASS — produces `packages/testkit/dist/index.js` (+ `.d.ts`). If the `@chessiant/engine` peer is absent at Wave-0 build time, the `moveProvider.ts` seam is the only thing that would not resolve — keep it behind the placeholder per Task 15.2 so the build is green; it goes live at Wave 1.

Run: `node --input-type=module -e "import('./packages/shared/dist/index.js').then(s=>{if(s.SEED_CONCEPTS.length!==17)process.exit(1);if(!s.ERROR_CODES.includes('RESOURCE_EXHAUSTED'))process.exit(1);if(s.DEFAULT_SETTINGS.locale!=='en')process.exit(1);console.log('dist OK:',s.SEED_CONCEPTS.length,'concepts')})"`
Expected: prints `dist OK: 17 concepts` (confirms the built ESM entry resolves runtime values incl. the REM-C1 error code and the REM-G1 locale default).

- [ ] **Step 5: Run the `verify:themes` gate (expected PASS)**

Run: `pnpm run verify:themes`
Expected: prints `verify:themes OK` — every active seed concept's `lichessThemes` value is in the committed `LICHESS_THEME_VOCAB` snapshot (REM-F2; no live dump). (Requires Step 4's `@chessiant/shared` build first.)

- [ ] **Step 6: Run the emulator-backed testkit suite once (expected PASS)**

Run: `firebase emulators:exec --only firestore "pnpm --filter @chessiant/testkit test"`
Expected: PASS — the `emulator.test.ts` suite (skipped in Step 2) now runs: it seeds 17 concepts + the puzzle fixture into the Firestore emulator and clears them. This proves the harness WS02/03/06–10 depend on works end-to-end. (No real project/keys — emulator only.)

- [ ] **Step 7: Run the root workspace gate (expected PASS)**

Run: `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test`
Expected: PASS across the workspace (`@chessiant/shared` + `@chessiant/testkit` match in Wave 0; this is the gate that unblocks Wave 1).

- [ ] **Step 8: Commit**

```bash
git add packages/shared/src/index.ts packages/testkit/src/index.ts
git commit -m "chore: finalize @chessiant/shared + @chessiant/testkit export surfaces; WS01 DoD green"
```

---

## Self-Review Notes (for the executor)

- **Spec coverage:** `enums.ts`/`types.ts` cover PRD §4.1–§4.12 entities (with `Game.gameId` pk, `AnalyzedMove.san`, `ConceptCard.cleanSolves`, `LlmUsageRecord`); `dto.ts` covers every DEC-Q endpoint request/response in §7 + `ErrorEnvelope` (§7.2, REM-C1) + `SessionItem` w/ `puzzle` embed (REM-C8) + the SSE `LessonStreamFrame` union (REM-C5) + the `tutorCoachMistake` discriminated union (REM-C4) + `tutorLabelMistake` w/ `explanation` (REM-C2) + `CurriculumItem`/`WeaknessReportRow` (REM-C9); `contracts.ts` covers `MoveProvider` (§8.2 DEC-U superset) + `LLMProvider`/`LLMCompleteParams` (§11.2 REM-C3) + `TierConfig` + the `LabelMistakeFn` DI seam (REM-C2) + `AppConfig`/`LLMTierConfig`/`MoveProviderConfig`/`FeatureFlags` (§13.2.2); `defaults.ts` covers `DEFAULT_SETTINGS`+`EMPTY_PLAYER_PROFILE` (REM-B3); `concepts.ts` covers the §12.1 seed + sentinel as `SEED_CONCEPTS` (DEC-G/DEC-V); `lichessThemes.ts` covers the committed `verify:themes` vocab (REM-F2); `villains.ts` covers the react-free §5.4.5 roster; `paths.ts` covers the Appendix-A layout; `fsrs.ts` covers the DEC-O converter; `theme.ts` covers §5.4 tokens; `schemas.ts` covers §7 request validation. `firebase.json` covers the emulator/hosting/functions skeleton (no COOP/COEP per REM-G2). `@chessiant/testkit` covers the shared harness + fakes + fixtures (REM-B2/F2/F3).
- **REM-x applied:** REM-B1 (`packages/shared`/`@chessiant/shared`), REM-B2 (new `@chessiant/testkit`: harness/MSW/`FakeLLMProvider`/fixtures; `FakeMoveProvider` re-exported from WS04), REM-B3 (`DEFAULT_SETTINGS`+`EMPTY_PLAYER_PROFILE`), REM-C1 (`ErrorEnvelope`/`ErrorCode` §7.2; `RESOURCE_EXHAUSTED` not `RATE_LIMITED`), REM-C2 (`tutorLabelMistake` + `LabelMistakeFn`; `explanation` not `rationale`), REM-C3 (`LLMProvider.complete` §11.2 full), REM-C4 (one `tutorCoachMistake` union, response `{markdown}`), REM-C5 (SSE error frame = §7.2 envelope; `delta`/`final`/`error`), REM-C6 (`cardState?: ConceptCard` wire form), REM-C7 (`LessonLevel` string union; `ScaffoldLevel` numeric distinct), REM-C8 (`SessionItem.puzzle?`), REM-C9 (`WorkedExample.caption`; `TutorStreamLesson*`, `CurriculumItem`, `WeaknessReportRow` in `dto.ts`), REM-D1 (`contentGetPuzzles` pure read — `excludePuzzleIds` from caller, no `seenPuzzles` write), REM-E2 (`appCheckEnforced` flag, default OFF in dev), REM-E4 (`LlmUsageRecord` in shared), REM-F2 (`LICHESS_THEME_VOCAB` snapshot; `verify:themes` against it), REM-F3 (testkit fixtures power the hermetic e2e), REM-G1 (i18n deferred, `locale:'en'`), REM-G2 (no COOP/COEP; single-thread), REM-G4/G5 (license/conventions noted), REM-A1/C2 (WS01 authors only the `LabelMistakeFn` **type**; never edits `functions/src/index.ts`).
- **Findings fixed (WS01-scoped):** ErrorCode unified to the §7.2 `RESOURCE_EXHAUSTED` superset (10 members) across all consumers; `LessonLevel` string vs numeric resolved (`ScaffoldLevel` separate); `tutorCoachMistake` two-shape conflict resolved to one union; `cardState` typed `ConceptCard` (no `ConceptCardState`/bare `FsrsSerialized`); `Game.gameId` pk; `AnalyzedMove.san` + `GameAnalysis.analyzedAt`; `ConceptCard.cleanSolves`; `RateLimitDoc`/`IdempotencyDoc` names (WS02 imports these); `SEED_CONCEPTS` export name (WS02 drops `CONCEPT_SEED`); `ProfileDeleteAccountRequest.confirm:'DELETE'`; `LearningStartSessionRequest.mode?/conceptId?`; `LlmUsageRecord`/`AppConfig`/config types exported; villain roster homed in shared (react-free); committed theme vocab + `verify:themes`/`test:emulator` root scripts (resolving the "assumed-but-unowned scripts" finding); shared fakes/fixtures/harness owned by `@chessiant/testkit`; emulator ports single-sourced in `firebase.json`; firebase.json single-owner (WS01) with WS02/WS14 supplying values.
- **Known reconciliations made explicit:** (1) `serializeCard` is parameterized over `TimestampCtor` so `@chessiant/shared` stays firebase-free, behaviorally identical to the PRD §4.12.2 sketch; (2) concept ids are §12.1 kebab-case (canonical owner) — WS02 widens the conceptId map-key regex to admit hyphens (recorded as a comment in `concepts.ts`); (3) `ErrorCode` ships the full §7.2 server superset; the client narrows it; (4) the villain `portrait` is NOT in shared (react-free) — WS05 keys placeholder portraits off `villain.id`; (5) `tutorCoachMistake` default tier is `cheap`, with the analysis-debrief variant invoked at upper at the WS09 call site (swappable via Remote Config).
- **Ownership respected:** WS01 does not create `firestore.rules`/`firestore.indexes.json` (WS02), any `functions/**` (WS02/03/06–10/14), `apps/web/**` (WS05/11–13), or `packages/engine/**` (WS04). It authors only the `LabelMistakeFn` **type** (not the impl) and never edits `functions/src/index.ts`. WS01 OWNS the full `firebase.json` (WS02/WS14 supply values to paste). `@chessiant/testkit` re-exports `FakeMoveProvider` from WS04's `@chessiant/engine/testing` — a Wave-0→Wave-1 seam documented in Task 15.2.
- **Task ordering hazard:** Task 3 (`types.ts`) imports from `./fsrs` (Task 4). Execute Task 4 immediately after Task 3; Task 3's gate is `vitest` only, and the full `typecheck` is asserted at the end of Task 4. `dto.ts` (Task 5) imports `ConceptCard`/`PuzzleServeDTO`/`UserSettings` from `./types` and is imported by `contracts.ts` (Task 6, for `LabelMistakeFn`) — execute in number order (3→4→5→6). `defaults.ts` (Task 7) imports `./types`+`./fsrs`. `villains.ts` (Task 11) adds the `Villain` type to `types.ts` first. `@chessiant/testkit` (Task 15) consumes the built `@chessiant/shared` surface, so run it after Tasks 2–13 are green; its `FakeMoveProvider` re-export only goes live at the Wave-1 boundary when WS04 lands `@chessiant/engine`.
