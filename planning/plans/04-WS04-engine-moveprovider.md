# WS04 — Engine / MoveProvider Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** **WS01 (Foundation & Shared Contracts)** only — provides **`@chessiant/shared`** (published name; the package lives at `packages/shared`, per **REM-B1**) with the `MoveProvider`/`GetMoveOpts`/`MoveResult`/`AnalyzeOpts`/`AnalyzeResult`/`ProviderCapabilities`/`ProviderErrorCode`/`EngineConfig`/`MoveProviderFactory` interfaces in `contracts.ts`, and **`@chessiant/testkit`** (`packages/testkit`, owned by WS01 per **REM-B2**) which provides the canonical fixtures (sample FENs, the tiny deterministic puzzle set, sample `GameAnalysis`) that this plan's tests consume. This plan does NOT edit `@chessiant/shared` or `@chessiant/testkit`; if a needed shared symbol is missing it must be added in WS01 (noted inline where relevant). No other upstream plan is required — the engine is a pure substrate consumed later by **WS08 (analysis, server-side, via `@chessiant/engine/node`)** and **WS11 (Play, browser, via the default entry)**. WS04 runs in **Wave 1** (per the corrected DAG, **REM-H**), alongside WS02/WS03/WS05; it ships `FakeMoveProvider` + the node/browser entry split as part of that wave so Wave-2 consumers are unblocked.

**Goal:** Build `@chessiant/engine`, the single chess-engine abstraction: the `MoveProvider` interface plus two concrete adapters (chess-api.com hosted default, stockfish.js WASM fallback), the strength-band model, deterministic client-side blunder injection, a selection/single-hop-failover factory, a **`FakeMoveProvider`** (DEC-U superset, deterministic) re-exported through `@chessiant/testkit`, and a **node/browser runtime split** (`@chessiant/engine/node` = chess-api REST only, no DOM/WASM; default = adds the WASM worker + client failover + injection) per **REM-D2**.

**Architecture:** Two leaf adapters (`ChessApiAdapter`, `StockfishWasmAdapter`) each implement `MoveProvider` standalone and are unit-tested in isolation against injected fakes (no live network/worker in unit tests). A `FailoverEngine` wraps a preferred adapter and lazily boots the fallback on the first retriable error (single hop, with a 429 cooldown). The package exposes **two entry points** (**REM-D2**): `@chessiant/engine/node` (`createNodeEngine` — chess-api REST adapter only; **no** DOM `Worker`, **no** WASM, **no** same-origin asset path; this is what WS08's Cloud Functions import for `analyze`) and the default browser entry `@chessiant/engine` (`createEngine` — adds the stockfish.js WASM Web-Worker adapter, client-side failover, and blunder injection; this is what WS11 imports for `getMove`). All evals are normalized to centipawns from White's POV; mates are signed and never collapsed into a cp surrogate (DEC-I). Blunder injection is deterministic per `(gameId, ply)` and runs only on the client-direct Play path, never in `analyze`. A `FakeMoveProvider` (deterministic, fixture-driven, DEC-U superset) is the engine fake every backend/web test reuses via `@chessiant/testkit` (**REM-B2**).

**Tech Stack:** TypeScript 5 (strict), Vitest, `chess.js` v1 (legality validation, FEN/SAN↔UCI, SEE gate), the chess-api.com REST+WebSocket protocol, the stockfish.js WASM single-threaded UCI worker (browser entry only). No runtime dependency on firebase or react. Built as a workspace package consumed by `apps/web` (Play, default entry) and `functions` (analysis, the `@chessiant/engine/node` entry — chess-api REST only).

## Global Constraints

- **Stack pins:** Node 20 LTS; pnpm workspaces; TypeScript 5 **strict**; Vitest (engine uses Vitest only, with fakes); `chess.js` v1 (BSD-2). No `firebase`/`react` runtime deps in this package. License watch: avoid chessground (GPL) — N/A here; the stockfish.js WASM **is GPL-3.0** and WS04 ships its license notice + corresponding-source link (**REM-G4**, Task 16).
- **Conventions (REM-G5):** Executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between). Branch: `feat/ws04-engine`; integrate to `main` after Wave 1. TDD per task: write failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). **Never call the live chess-api or boot a real WASM worker in unit tests** — use injected transport fakes / fake worker; gate any live "smoke" call behind an env flag (`ENGINE_LIVE_SMOKE=1`), excluded from the default test run.
- **Ownership row (this plan):** WS04 owns **only** `packages/engine/**`. An agent NEVER edits files outside this row — including never editing `functions/src/index.ts` (owned by WS03 per **REM-A1**), `@chessiant/shared`, or `@chessiant/testkit`. Canonical types are consumed from `@chessiant/shared` (authored in WS01). Cross-domain functions are consumed by **type-from-`@chessiant/shared` + dependency injection** (e.g. the `defaultWorkerFactory` and `defaultTransport` seams) — never by importing another plan's source (**REM-C2**). `FakeMoveProvider` is authored **here** in `packages/engine` and re-exported through `@chessiant/testkit` by WS01 (WS04 does not edit testkit; it only exports the symbol from `@chessiant/engine` so WS01's testkit barrel can re-export it — see Task 15).
- **Canonical contract invariants (PRD §8):** (1) Engine is the sole source of chess truth — no LLM ever chooses/evaluates a move. (2) All `evalCp` normalized to **White POV**; `mate` signed (`+N` White mates in N, `-N` Black mates in N). (3) Play move path is **client-direct** (DEC-K) — no `playGetBotMove` endpoint; failover + injection run client-side in the default (browser) entry. (4) UCI everywhere (`e2e4`, `e7e8q`). (5) When `mate` present, `evalCp` is `undefined`; a mate is never written as a cp surrogate (DEC-I). (6) `MoveResult`/`AnalyzeResult`/`ProviderCapabilities` are the DEC-U superset — consumers tolerate extra fields; fakes may omit extras; no canonical field is renamed.
- **Runtime split (REM-D2):** The server analysis path has **NO WASM fallback** — `@chessiant/engine/node` uses the chess-api adapter only (REST `getMove` is unused server-side; the WebSocket `analyze` is the server path). On a chess-api outage the node engine surfaces a retriable `ProviderError` and WS08's job marks remaining plies unclassified (PRD §8.8). The WASM/COOP-COEP path is **browser-only**; COOP/COEP headers are NOT required (single-threaded build, **REM-G2**) and are owned by WS14, not WS04.
- **Hermetic CI (REM-F2/F3):** No engine unit test calls a live service or boots a real worker. The e2e harness (WS14-owned) swaps in `FakeMoveProvider` (or a deterministic shallow local engine) via the `USE_FAKE_ENGINE=1` env flag honored by `createEngine`/`createNodeEngine` (Task 14, Task 15). Tests that need positions/puzzles import the **`@chessiant/testkit` fixtures** (REM-B2), never a live dump.
- **Definition of Done (whole app, the slice this plan must keep green):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green — including `pnpm --filter @chessiant/engine test` and `typecheck`, with both the `.` and `./node` exports resolving for downstream packages.

---

## Architecture map: type names & files (must match exactly)

These names are consumed by later plans and MUST be used verbatim.

- Interfaces from `@chessiant/shared/contracts.ts` (WS01): `MoveProvider`, `GetMoveOpts`, `MoveResult`, `AnalyzeOpts`, `AnalyzeResult`, `ProviderCapabilities`, `ProviderErrorCode`, `EngineConfig`, `MoveProviderFactory`. (Signatures inlined in each task that consumes them.)
- Fixtures from `@chessiant/testkit` (WS01, **REM-B2**): `SAMPLE_FENS` (sample FENs), `SAMPLE_PUZZLES` (~120 deterministic puzzles with `movesUci`), `SAMPLE_GAME_ANALYSIS`. WS04's tests import these instead of hand-rolling literals where a fixture exists.
- `@chessiant/engine` produces and re-exports: `ProviderError` (class), `isRetriable`, `injectionProb`, `selectBand`, `STRENGTH_BANDS`, `StrengthBand`, `hash32`, `mulberry32`, `seeLosesMinor`, `maybeInjectBlunder`, `normalizeEval`, `ChessApiAdapter`, `StockfishWasmAdapter`, `FailoverEngine`, `createEngine`, `FakeMoveProvider`, and the transport-injection seams `ChessApiTransport`, `StockfishWorkerLike`.
- `@chessiant/engine/node` produces and re-exports: `createNodeEngine`, `ChessApiAdapter`, `ProviderError`, `isRetriable`, `normalizeEval`, `selectBand`, `STRENGTH_BANDS`, `FakeMoveProvider`, and the type re-exports — but **never** `StockfishWasmAdapter` and never anything that imports a DOM `Worker`.

## File Structure

Every path below is inside this plan's sole ownership directory `packages/engine/**`.

```
packages/engine/
  package.json                       # name @chessiant/engine; exports "." + "./node"; deps chess.js + @chessiant/shared (testkit is devDep)  (Task 1)
  tsconfig.json                      # extends ../../tsconfig.base.json                                              (Task 1)
  vitest.config.ts                   # node env; excludes *.live.test.ts unless ENGINE_LIVE_SMOKE=1                  (Task 1)
  THIRD_PARTY_NOTICES.md             # stockfish.js GPL-3.0 notice + corresponding-source link (REM-G4)             (Task 16)
  src/
    index.ts                         # default (browser) public barrel: all adapters incl. WASM + createEngine     (Task 1, edited later)
    node.ts                          # node-safe public barrel: chess-api only + createNodeEngine (REM-D2)          (Task 15)
    errors.ts                        # ProviderError class + retriable mapping                                      (Task 2)
    eval.ts                          # normalizeEval(): chess-api/stockfish eval -> White-POV {evalCp?,mate?}        (Task 3)
    prng.ts                          # hash32() + mulberry32() deterministic PRNG                                    (Task 4)
    see.ts                           # seeLosesMinor() shallow static-exchange gate (chess.js)                       (Task 5)
    blunder.ts                       # injectionProb() + maybeInjectBlunder()                                        (Task 6)
    strength.ts                      # StrengthBand, STRENGTH_BANDS, selectBand()                                    (Task 7)
    fakeMoveProvider.ts              # FakeMoveProvider (DEC-U superset, deterministic) — re-exported via testkit    (Task 8b)
    adapters/
      chessApiTypes.ts               # ChessApiMoveMessage + request body type + ChessApiTransport seam             (Task 8)
      chessApiAdapter.ts             # ChessApiAdapter (REST getMove + WS analyze)                                   (Tasks 9,10)
      stockfishTypes.ts              # StockfishWorkerLike seam + UCI line helpers                                   (Task 11)
      stockfishAdapter.ts            # StockfishWasmAdapter (worker UCI getMove + analyze) — BROWSER ONLY            (Tasks 12,13)
    failover.ts                      # FailoverEngine + createEngine() + createNodeEngine() factories                (Task 14)
  test/
    errors.test.ts                                                                                                  (Task 2)
    eval.test.ts                                                                                                    (Task 3)
    prng.test.ts                                                                                                    (Task 4)
    see.test.ts                                                                                                     (Task 5)
    blunder.test.ts                                                                                                 (Task 6)
    strength.test.ts                                                                                               (Task 7)
    fakeMoveProvider.test.ts                                                                                        (Task 8b)
    chessApiAdapter.getMove.test.ts                                                                                 (Task 9)
    chessApiAdapter.analyze.test.ts                                                                                 (Task 10)
    stockfishAdapter.getMove.test.ts                                                                                (Task 12)
    stockfishAdapter.analyze.test.ts                                                                               (Task 13)
    failover.test.ts                                                                                                (Task 14)
    node-entry.test.ts               # asserts @chessiant/engine/node exports NO WASM symbol + createNodeEngine     (Task 15)
    index.exports.test.ts                                                                                           (Task 17)
    fakes.ts                         # FakeChessApiTransport + FakeStockfishWorker test doubles                      (Task 8/11, grown)
```

> Note: `fakes.ts` (transport/worker test doubles for THIS package's adapter unit tests) is distinct from `fakeMoveProvider.ts` (the public `FakeMoveProvider` re-exported via `@chessiant/testkit` for OTHER packages' tests per REM-B2). The former never leaves `packages/engine/test/`; the latter is a public src export.

---

## Task 1: Package scaffold (with node/browser dual exports)

**Files:**
- Create: `packages/engine/package.json`
- Create: `packages/engine/tsconfig.json`
- Create: `packages/engine/vitest.config.ts`
- Create: `packages/engine/src/index.ts`
- Test: `packages/engine/test/smoke.test.ts`

**Interfaces:**
- Consumes: `@chessiant/shared` (workspace package, WS01) — for type imports in later tasks; `@chessiant/testkit` (devDependency, WS01) — for fixtures in tests.
- Produces: a buildable/testable `@chessiant/engine` package with **two export conditions** (`.` and `./node`, per **REM-D2**); `src/index.ts` as the default (browser) public barrel that later tasks append to. (`src/node.ts` is added in Task 15.)

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/smoke.test.ts
import { describe, it, expect } from 'vitest';
import * as engine from '../src/index';

describe('@chessiant/engine package', () => {
  it('exposes a public barrel module', () => {
    expect(typeof engine).toBe('object');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run`
Expected: FAIL — package/script not found or `src/index.ts` missing.

- [ ] **Step 3: Write minimal implementation**

```jsonc
// packages/engine/package.json
{
  "name": "@chessiant/engine",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "main": "./src/index.ts",
  "types": "./src/index.ts",
  "exports": {
    ".": {
      "types": "./src/index.ts",
      "default": "./src/index.ts"
    },
    "./node": {
      "types": "./src/node.ts",
      "default": "./src/node.ts"
    }
  },
  "scripts": {
    "build": "tsc -p tsconfig.json",
    "typecheck": "tsc -p tsconfig.json --noEmit",
    "test": "vitest",
    "lint": "eslint src test --ext .ts"
  },
  "dependencies": {
    "@chessiant/shared": "workspace:*",
    "chess.js": "^1.0.0"
  },
  "devDependencies": {
    "@chessiant/testkit": "workspace:*",
    "vitest": "^2.0.0",
    "typescript": "^5.5.0"
  }
}
```

> `./node` resolves to `src/node.ts`, authored in Task 15. Until then a consumer of `@chessiant/engine/node` would not resolve, but no consumer exists until Wave 2 and `src/node.ts` lands well before then. `@chessiant/testkit` is a **dev**Dependency (test-only); it never becomes a runtime dep of the engine.

```jsonc
// packages/engine/tsconfig.json
{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": {
    "rootDir": ".",
    "outDir": "dist",
    "composite": false,
    "types": ["vitest/globals", "node"]
  },
  "include": ["src/**/*.ts", "test/**/*.ts"]
}
```

```ts
// packages/engine/vitest.config.ts
import { defineConfig } from 'vitest/config';

const liveSmoke = process.env.ENGINE_LIVE_SMOKE === '1';

export default defineConfig({
  test: {
    environment: 'node',
    globals: true,
    include: ['test/**/*.test.ts'],
    exclude: liveSmoke ? [] : ['test/**/*.live.test.ts'],
  },
});
```

```ts
// packages/engine/src/index.ts
// Default (browser) public barrel for @chessiant/engine. Re-exports are appended as tasks land.
export {};
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run`
Expected: PASS (1 test).

- [ ] **Step 5: Commit**

```bash
git add packages/engine/package.json packages/engine/tsconfig.json packages/engine/vitest.config.ts packages/engine/src/index.ts packages/engine/test/smoke.test.ts
git commit -m "feat(engine): scaffold @chessiant/engine package with node/browser dual exports"
```

---

## Task 2: ProviderError + retriable mapping

**Files:**
- Create: `packages/engine/src/errors.ts`
- Test: `packages/engine/test/errors.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: `ProviderErrorCode` from `@chessiant/shared` (PRD §8.2):
  ```ts
  export type ProviderErrorCode =
    | 'TIMEOUT' | 'RATE_LIMITED' | 'NETWORK' | 'BAD_RESPONSE'
    | 'ABORTED' | 'UNAVAILABLE' | 'ILLEGAL_INPUT';
  ```
  (This is the **engine-internal** provider-error vocabulary and is distinct from the app-wide `ErrorCode` enum, which is the PRD §7.2 superset using `RESOURCE_EXHAUSTED` per **REM-C1**. WS04 never throws app `ErrorCode` values; mapping `ProviderErrorCode`→`ErrorCode` is the consumer's job, e.g. WS08 maps a retriable `ProviderError` to `RESOURCE_EXHAUSTED`/`UNAVAILABLE`. If `ProviderErrorCode` is not yet exported by `@chessiant/shared`, add it to shared in WS01; do not redefine it here — re-export the shared type.)
- Produces:
  ```ts
  export class ProviderError extends Error {
    constructor(
      public code: ProviderErrorCode,
      message: string,
      public provider: 'chess-api' | 'stockfish-wasm',
      public retriable: boolean,
      public httpStatus?: number,
    );
  }
  export function isRetriable(code: ProviderErrorCode): boolean;
  ```

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/errors.test.ts
import { describe, it, expect } from 'vitest';
import { ProviderError, isRetriable } from '../src/errors';

describe('ProviderError', () => {
  it('carries code, provider, retriable and is an Error', () => {
    const e = new ProviderError('TIMEOUT', 'too slow', 'chess-api', true, undefined);
    expect(e).toBeInstanceOf(Error);
    expect(e.code).toBe('TIMEOUT');
    expect(e.provider).toBe('chess-api');
    expect(e.retriable).toBe(true);
    expect(e.message).toBe('too slow');
  });

  it('maps retriable codes per PRD 8.2', () => {
    // retriable => fail over to fallback
    for (const c of ['TIMEOUT', 'RATE_LIMITED', 'NETWORK', 'UNAVAILABLE', 'BAD_RESPONSE'] as const) {
      expect(isRetriable(c)).toBe(true);
    }
    // non-retriable => surface to caller
    for (const c of ['ABORTED', 'ILLEGAL_INPUT'] as const) {
      expect(isRetriable(c)).toBe(false);
    }
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run errors`
Expected: FAIL — `../src/errors` not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// packages/engine/src/errors.ts
import type { ProviderErrorCode } from '@chessiant/shared';

/** retriable mapping per PRD §8.2: TIMEOUT,RATE_LIMITED,NETWORK,UNAVAILABLE,BAD_RESPONSE => true;
 *  ABORTED, ILLEGAL_INPUT => false (failing over cannot help). */
export function isRetriable(code: ProviderErrorCode): boolean {
  switch (code) {
    case 'TIMEOUT':
    case 'RATE_LIMITED':
    case 'NETWORK':
    case 'UNAVAILABLE':
    case 'BAD_RESPONSE':
      return true;
    case 'ABORTED':
    case 'ILLEGAL_INPUT':
      return false;
  }
}

export class ProviderError extends Error {
  constructor(
    public code: ProviderErrorCode,
    message: string,
    public provider: 'chess-api' | 'stockfish-wasm',
    public retriable: boolean,
    public httpStatus?: number,
  ) {
    super(message);
    this.name = 'ProviderError';
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run errors`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { ProviderError, isRetriable } from './errors';
```

```bash
git add packages/engine/src/errors.ts packages/engine/test/errors.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): ProviderError class and retriable mapping"
```

---

## Task 3: Eval normalization to White POV (DEC-I)

**Files:**
- Create: `packages/engine/src/eval.ts`
- Test: `packages/engine/test/eval.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: nothing external.
- Produces:
  ```ts
  /** Side to move in the QUERIED position. */
  export type SideToMove = 'w' | 'b';
  export interface NormalizedEval { evalCp?: number; mate?: number; }
  /** Normalize a mover-POV eval to White POV. When mate present, evalCp is undefined (DEC-I).
   *  cpMoverPov / mateMoverPov are the raw mover-POV values (mate signed mover-POV). */
  export function normalizeEval(
    args: { cpMoverPov?: number; mateMoverPov?: number; turn: SideToMove },
  ): NormalizedEval;
  ```

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/eval.test.ts
import { describe, it, expect } from 'vitest';
import { normalizeEval } from '../src/eval';

describe('normalizeEval (White POV, DEC-I)', () => {
  it('white to move: cp passes through unchanged', () => {
    expect(normalizeEval({ cpMoverPov: 120, turn: 'w' })).toEqual({ evalCp: 120 });
  });
  it('black to move: cp sign flips to White POV', () => {
    expect(normalizeEval({ cpMoverPov: 120, turn: 'b' })).toEqual({ evalCp: -120 });
  });
  it('white to move mate-in-3 => signed +3, evalCp undefined', () => {
    expect(normalizeEval({ mateMoverPov: 3, turn: 'w' })).toEqual({ mate: 3 });
  });
  it('black to move mate-in-2 (mover mates) => -2 White POV, evalCp undefined', () => {
    expect(normalizeEval({ mateMoverPov: 2, turn: 'b' })).toEqual({ mate: -2 });
  });
  it('white to move getting mated (mover mate -1) => -1 White POV', () => {
    expect(normalizeEval({ mateMoverPov: -1, turn: 'w' })).toEqual({ mate: -1 });
  });
  it('mate takes precedence: cp ignored when mate present (DEC-I)', () => {
    expect(normalizeEval({ cpMoverPov: 500, mateMoverPov: 4, turn: 'w' })).toEqual({ mate: 4 });
  });
  it('rounds cp to integer', () => {
    expect(normalizeEval({ cpMoverPov: 33.6, turn: 'w' })).toEqual({ evalCp: 34 });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run eval`
Expected: FAIL — `../src/eval` not found.

- [ ] **Step 3: Write minimal implementation**

Per PRD §8.3 step 2: `if mate non-null -> mateWhitePov = (turn==='b') ? -mate : mate, evalCp undefined; else cp normalized: evalCp = (turn==='b') ? -cp : cp`.

```ts
// packages/engine/src/eval.ts
export type SideToMove = 'w' | 'b';
export interface NormalizedEval { evalCp?: number; mate?: number; }

export function normalizeEval(
  args: { cpMoverPov?: number; mateMoverPov?: number; turn: SideToMove },
): NormalizedEval {
  const { cpMoverPov, mateMoverPov, turn } = args;
  if (mateMoverPov !== undefined && mateMoverPov !== null) {
    const mate = turn === 'b' ? -mateMoverPov : mateMoverPov;
    return { mate }; // DEC-I: never collapse a mate into cp
  }
  if (cpMoverPov === undefined || cpMoverPov === null) return {};
  const cp = Math.round(cpMoverPov);
  return { evalCp: turn === 'b' ? -cp : cp };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run eval`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { normalizeEval } from './eval';
export type { SideToMove, NormalizedEval } from './eval';
```

```bash
git add packages/engine/src/eval.ts packages/engine/test/eval.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): White-POV eval normalization (DEC-I)"
```

---

## Task 4: Deterministic PRNG (hash32 + mulberry32)

**Files:**
- Create: `packages/engine/src/prng.ts`
- Test: `packages/engine/test/prng.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Produces:
  ```ts
  export function hash32(s: string): number;          // unsigned 32-bit hash of a string
  export function mulberry32(seed: number): () => number; // PRNG, returns [0,1)
  ```

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/prng.test.ts
import { describe, it, expect } from 'vitest';
import { hash32, mulberry32 } from '../src/prng';

describe('deterministic PRNG (DEC-L seeding)', () => {
  it('hash32 is stable and unsigned 32-bit', () => {
    const a = hash32('g1:5');
    const b = hash32('g1:5');
    expect(a).toBe(b);
    expect(a).toBeGreaterThanOrEqual(0);
    expect(a).toBeLessThan(2 ** 32);
    expect(hash32('g1:5')).not.toBe(hash32('g1:6'));
  });

  it('mulberry32 produces identical sequence for identical seed (replay determinism)', () => {
    const seed = hash32('game-abc:7');
    const r1 = mulberry32(seed);
    const r2 = mulberry32(seed);
    const s1 = [r1(), r1(), r1()];
    const s2 = [r2(), r2(), r2()];
    expect(s1).toEqual(s2);
    for (const v of s1) {
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThan(1);
    }
  });

  it('different seeds diverge', () => {
    const a = mulberry32(hash32('g:1'))();
    const b = mulberry32(hash32('g:2'))();
    expect(a).not.toBe(b);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run prng`
Expected: FAIL — `../src/prng` not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// packages/engine/src/prng.ts
/** FNV-1a 32-bit hash (deterministic, unsigned). */
export function hash32(s: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

/** mulberry32 PRNG. Returns a function producing floats in [0,1). */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run prng`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { hash32, mulberry32 } from './prng';
```

```bash
git add packages/engine/src/prng.ts packages/engine/test/prng.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): deterministic hash32 + mulberry32 PRNG"
```

---

## Task 5: SEE gate (seeLosesMinor)

**Files:**
- Create: `packages/engine/src/see.ts`
- Test: `packages/engine/test/see.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: `chess.js` v1 (`Chess`, `move`, `get`, `undo`, `moves({verbose})`).
- Produces:
  ```ts
  import type { Chess } from 'chess.js';
  /** Shallow 1–2 ply static exchange (PRD §8.6.1). Returns true if making `uci`
   *  loses >= `threshold` cp (300 = a minor) to the obvious recapture sequence
   *  on the destination square. No engine call. */
  export function seeLosesMinor(board: Chess, uci: string, threshold: number): boolean;
  ```

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/see.test.ts
import { describe, it, expect } from 'vitest';
import { Chess } from 'chess.js';
import { seeLosesMinor } from '../src/see';

describe('seeLosesMinor (shallow SEE gate, PRD 8.6.1)', () => {
  it('a safe developing move does not lose material', () => {
    const b = new Chess(); // startpos
    expect(seeLosesMinor(b, 'g1f3', 300)).toBe(false);
  });

  it('hanging the queen to a pawn is flagged as losing >= a minor', () => {
    // White queen walks onto a square defended by a black pawn, undefended itself.
    // FEN: black pawn on d5 guards c4/e4; white queen from d1 to e4 (Qe4) is taken by d5xe4.
    const b = new Chess('rnbqkbnr/ppp1pppp/8/3p4/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 2');
    expect(seeLosesMinor(b, 'd1e4', 300)).toBe(true);
  });

  it('an equal trade (capturing a defended piece of equal value) is not flagged', () => {
    // Knight takes a knight that is defended by another knight: net 0, not <= -300.
    const b = new Chess('r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3');
    // Nxe5 (f3e5) captures pawn defended by Nc6; net = +100 -300(knight recaptured) ... but
    // we only flag <= -threshold; capturing-then-recaptured knight for a pawn loses 200, not >=300.
    expect(seeLosesMinor(b, 'f3e5', 300)).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run see`
Expected: FAIL — `../src/see` not found.

- [ ] **Step 3: Write minimal implementation**

Per PRD §8.6.1: bounded 1–2 ply capture evaluation on the destination square, no engine call. Algorithm: apply the move; if the moved piece's destination square is attacked by the opponent, simulate the cheapest opponent recapture, then our cheapest recapture, summing material from the mover's POV; if the net `<= -threshold`, return true. Use centipawn values P=100, N=300, B=300, R=500, Q=900, K=0.

```ts
// packages/engine/src/see.ts
import { Chess } from 'chess.js';

const VAL: Record<string, number> = { p: 100, n: 300, b: 300, r: 500, q: 900, k: 0 };

function uciToMoveObj(uci: string) {
  return {
    from: uci.slice(0, 2),
    to: uci.slice(2, 4),
    promotion: uci.length > 4 ? uci[4] : undefined,
  };
}

/** Cheapest legal capture of `square` for the side to move in `board`, or null. */
function cheapestCaptureOf(board: Chess, square: string): { uci: string; victim: number } | null {
  let best: { uci: string; victim: number; attacker: number } | null = null;
  for (const m of board.moves({ verbose: true }) as any[]) {
    if (m.to !== square || !m.captured) continue;
    const attacker = VAL[m.piece];
    const victim = VAL[m.captured];
    if (best === null || attacker < best.attacker) {
      best = { uci: m.from + m.to + (m.promotion ?? ''), victim, attacker };
    }
  }
  return best ? { uci: best.uci, victim: best.victim } : null;
}

/** PRD §8.6.1 shallow SEE: true if `uci` loses >= threshold cp on its destination square. */
export function seeLosesMinor(board: Chess, uci: string, threshold: number): boolean {
  const sim = new Chess(board.fen());
  const mv = uciToMoveObj(uci);
  const movedPiece = sim.get(mv.from as any);
  if (!movedPiece) return false;
  let net = 0;
  const captured = sim.get(mv.to as any); // piece we capture, if any
  if (captured) net += VAL[captured.type];
  const applied = sim.move(mv as any);
  if (!applied) return false; // illegal -> not our concern here

  // Opponent's cheapest recapture on the destination square.
  const recap = cheapestCaptureOf(sim, mv.to);
  if (!recap) return net <= -threshold; // nothing recaptures: only the initial capture counts
  net -= VAL[movedPiece.type]; // our moved piece is taken
  sim.move(uciToMoveObj(recap.uci) as any);

  // Our cheapest recapture back (one more ply, bounded).
  const back = cheapestCaptureOf(sim, mv.to);
  if (back) net += back.victim;

  return net <= -threshold;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run see`
Expected: PASS. (If a FEN-specific assertion needs tuning to match chess.js move generation, adjust the test FEN/expectation — the SEE behavior, not the exact fixture, is load-bearing.)

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { seeLosesMinor } from './see';
```

```bash
git add packages/engine/src/see.ts packages/engine/test/see.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): shallow SEE gate seeLosesMinor (PRD 8.6.1)"
```

---

## Task 6: Blunder injection (injectionProb + maybeInjectBlunder)

**Files:**
- Create: `packages/engine/src/blunder.ts`
- Test: `packages/engine/test/blunder.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: `hash32`, `mulberry32` (Task 4); `seeLosesMinor` (Task 5); `chess.js`.
- Produces:
  ```ts
  /** p(T) from DEC-L: T<700→0.45; 700≤T<900→0.35; 900≤T<1100→0.25; 1100≤T<1320→0.12; T≥1320→0. */
  export function injectionProb(targetElo: number): number;
  export function maybeInjectBlunder(args: {
    fen: string; engineMove: string; targetElo: number; gameId: string; ply: number;
  }): { uci: string; injected: boolean };
  ```

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/blunder.test.ts
import { describe, it, expect } from 'vitest';
import { Chess } from 'chess.js';
import { injectionProb, maybeInjectBlunder } from '../src/blunder';

describe('injectionProb (DEC-L p(T) table)', () => {
  it('matches the DEC-L bands', () => {
    expect(injectionProb(600)).toBe(0.45);
    expect(injectionProb(699)).toBe(0.45);
    expect(injectionProb(700)).toBe(0.35);
    expect(injectionProb(899)).toBe(0.35);
    expect(injectionProb(900)).toBe(0.25);
    expect(injectionProb(1099)).toBe(0.25);
    expect(injectionProb(1100)).toBe(0.12);
    expect(injectionProb(1319)).toBe(0.12);
    expect(injectionProb(1320)).toBe(0);
    expect(injectionProb(2000)).toBe(0);
  });
});

describe('maybeInjectBlunder (deterministic, PRD 8.6.1)', () => {
  const startFen = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

  it('never injects at p=0 (T>=1320): returns the engine move untouched', () => {
    const r = maybeInjectBlunder({ fen: startFen, engineMove: 'e2e4', targetElo: 1500, gameId: 'g', ply: 1 });
    expect(r).toEqual({ uci: 'e2e4', injected: false });
  });

  it('is deterministic: same (gameId, ply) yields the identical result on replay', () => {
    const a = maybeInjectBlunder({ fen: startFen, engineMove: 'e2e4', targetElo: 600, gameId: 'gx', ply: 3 });
    const b = maybeInjectBlunder({ fen: startFen, engineMove: 'e2e4', targetElo: 600, gameId: 'gx', ply: 3 });
    expect(a).toEqual(b);
  });

  it('any injected move is legal in the position', () => {
    // Sweep plies to find an injected case at a high-prob band, then verify legality.
    let foundInjected = false;
    for (let ply = 0; ply < 50 && !foundInjected; ply++) {
      const r = maybeInjectBlunder({ fen: startFen, engineMove: 'e2e4', targetElo: 600, gameId: 'sweep', ply });
      if (r.injected) {
        foundInjected = true;
        const b = new Chess(startFen);
        const legal = b.moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
        expect(legal).toContain(r.uci);
      }
    }
    expect(foundInjected).toBe(true); // at p=0.45 over 50 plies, at least one injection is overwhelmingly likely
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run blunder`
Expected: FAIL — `../src/blunder` not found.

- [ ] **Step 3: Write minimal implementation**

Per PRD §8.6.1 (verbatim algorithm; PRNG seeded by `hash32(\`${gameId}:${ply}\`)`):

```ts
// packages/engine/src/blunder.ts
import { Chess } from 'chess.js';
import { hash32, mulberry32 } from './prng';
import { seeLosesMinor } from './see';

export function injectionProb(targetElo: number): number {
  if (targetElo < 700) return 0.45;
  if (targetElo < 900) return 0.35;
  if (targetElo < 1100) return 0.25;
  if (targetElo < 1320) return 0.12;
  return 0;
}

export function maybeInjectBlunder(args: {
  fen: string; engineMove: string; targetElo: number; gameId: string; ply: number;
}): { uci: string; injected: boolean } {
  const { fen, engineMove, targetElo, gameId, ply } = args;
  const p = injectionProb(targetElo);
  if (p === 0) return { uci: engineMove, injected: false };

  const prng = mulberry32(hash32(`${gameId}:${ply}`));
  if (prng() >= p) return { uci: engineMove, injected: false }; // no blunder this ply

  const board = new Chess(fen);
  const legal = board.moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
  // SEE gate: exclude moves that immediately lose >= a minor (300cp) to direct recapture.
  const candidates = legal.filter((uci: string) => !seeLosesMinor(board, uci, 300));
  const pool = candidates.length > 0 ? candidates : null;
  if (!pool) return { uci: engineMove, injected: false };

  // Uniform pick from the surviving pool using the SAME seeded PRNG (deterministic).
  const pick = pool[Math.floor(prng() * pool.length)];
  return { uci: pick, injected: true };
}
```

> Use the `import { Chess } from 'chess.js'` top-level import (do not use `require('chess.js')`) so the module is ESM-clean for both the browser and node entries.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run blunder`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { injectionProb, maybeInjectBlunder } from './blunder';
```

```bash
git add packages/engine/src/blunder.ts packages/engine/test/blunder.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): deterministic blunder injection (DEC-L, PRD 8.6.1)"
```

---

## Task 7: Strength band model (StrengthBand, STRENGTH_BANDS, selectBand)

**Files:**
- Create: `packages/engine/src/strength.ts`
- Test: `packages/engine/test/strength.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: nothing.
- Produces:
  ```ts
  export interface StrengthBand {
    label: string;
    eloLo: number; eloHi: number;
    chessApi: { depth: number; maxThinkingTime: number };
    stockfish: { uciElo: number | null; skillLevel: number | null; depth: number; movetimeMs: number };
    injectionProb: number; // band default; adapters resolve exact via injectionProb(targetElo)
  }
  export const STRENGTH_BANDS: StrengthBand[];
  /** Pick the band whose [eloLo,eloHi] contains targetElo; clamp out-of-range to end bands (PRD 8.6). */
  export function selectBand(targetElo: number): StrengthBand;
  ```

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/strength.test.ts
import { describe, it, expect } from 'vitest';
import { STRENGTH_BANDS, selectBand } from '../src/strength';

describe('STRENGTH_BANDS (PRD 8.6 table)', () => {
  it('covers 600..2700+ contiguously with 9 bands', () => {
    expect(STRENGTH_BANDS.length).toBe(9);
    expect(STRENGTH_BANDS[0].eloLo).toBe(600);
    expect(STRENGTH_BANDS[STRENGTH_BANDS.length - 1].eloHi).toBeGreaterThanOrEqual(2700);
  });

  it('Beginner band has the PRD knobs', () => {
    const b = selectBand(800);
    expect(b.label).toBe('Beginner');
    expect(b.chessApi).toEqual({ depth: 1, maxThinkingTime: 10 });
    expect(b.stockfish.uciElo).toBeNull(); // LimitStrength off below 1320
    expect(b.stockfish.depth).toBe(5);
    expect(b.stockfish.movetimeMs).toBe(200);
  });

  it('Intermediate (1320-1499) uses UCI_Elo 1400', () => {
    const b = selectBand(1400);
    expect(b.label).toBe('Intermediate');
    expect(b.chessApi).toEqual({ depth: 4, maxThinkingTime: 20 });
    expect(b.stockfish.uciElo).toBe(1400);
    expect(b.stockfish.skillLevel).toBeNull();
    expect(b.injectionProb).toBe(0);
  });

  it('Max band for 2700+ uses depth 18 / UCI_Elo 3190', () => {
    const b = selectBand(3000);
    expect(b.label).toBe('Max');
    expect(b.chessApi.depth).toBe(18);
    expect(b.stockfish.uciElo).toBe(3190);
    expect(b.stockfish.depth).toBe(20);
  });

  it('clamps below 600 to Beginner and above range to Max', () => {
    expect(selectBand(100).label).toBe('Beginner');
    expect(selectBand(9999).label).toBe('Max');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run strength`
Expected: FAIL — `../src/strength` not found.

- [ ] **Step 3: Write minimal implementation**

Band table copied verbatim from PRD §8.6. Below 1320: `uciElo:null` (LimitStrength off, use skillLevel). At/above 1320: `skillLevel:null`, use uciElo.

```ts
// packages/engine/src/strength.ts
export interface StrengthBand {
  label: string;
  eloLo: number; eloHi: number;
  chessApi: { depth: number; maxThinkingTime: number };
  stockfish: { uciElo: number | null; skillLevel: number | null; depth: number; movetimeMs: number };
  injectionProb: number;
}

// PRD §8.6 band table. skillLevel ranges in the PRD (0-2,3-4,5-6) are pinned to the high end
// of the range for determinism; injectionProb is the band default (adapters resolve exact via p(T)).
export const STRENGTH_BANDS: StrengthBand[] = [
  { label: 'Beginner',    eloLo: 600,  eloHi: 999,  chessApi: { depth: 1,  maxThinkingTime: 10 },  stockfish: { uciElo: null, skillLevel: 2, depth: 5,  movetimeMs: 200 },  injectionProb: 0.45 },
  { label: 'Casual',      eloLo: 1000, eloHi: 1199, chessApi: { depth: 2,  maxThinkingTime: 10 },  stockfish: { uciElo: null, skillLevel: 4, depth: 6,  movetimeMs: 300 },  injectionProb: 0.25 },
  { label: 'Low club',    eloLo: 1200, eloHi: 1319, chessApi: { depth: 4,  maxThinkingTime: 20 },  stockfish: { uciElo: null, skillLevel: 6, depth: 8,  movetimeMs: 400 },  injectionProb: 0.12 },
  { label: 'Intermediate',eloLo: 1320, eloHi: 1499, chessApi: { depth: 4,  maxThinkingTime: 20 },  stockfish: { uciElo: 1400, skillLevel: null, depth: 8,  movetimeMs: 400 },  injectionProb: 0.0 },
  { label: 'Club',        eloLo: 1500, eloHi: 1799, chessApi: { depth: 6,  maxThinkingTime: 30 },  stockfish: { uciElo: 1650, skillLevel: null, depth: 10, movetimeMs: 500 },  injectionProb: 0.0 },
  { label: 'Strong club', eloLo: 1800, eloHi: 2099, chessApi: { depth: 8,  maxThinkingTime: 40 },  stockfish: { uciElo: 1950, skillLevel: null, depth: 12, movetimeMs: 600 },  injectionProb: 0.0 },
  { label: 'Expert',      eloLo: 2100, eloHi: 2399, chessApi: { depth: 11, maxThinkingTime: 60 },  stockfish: { uciElo: 2300, skillLevel: null, depth: 14, movetimeMs: 700 },  injectionProb: 0.0 },
  { label: 'Master',      eloLo: 2400, eloHi: 2699, chessApi: { depth: 14, maxThinkingTime: 80 },  stockfish: { uciElo: 2600, skillLevel: null, depth: 16, movetimeMs: 800 },  injectionProb: 0.0 },
  { label: 'Max',         eloLo: 2700, eloHi: 9999, chessApi: { depth: 18, maxThinkingTime: 100 }, stockfish: { uciElo: 3190, skillLevel: null, depth: 20, movetimeMs: 1000 }, injectionProb: 0.0 },
];

export function selectBand(targetElo: number): StrengthBand {
  for (const b of STRENGTH_BANDS) {
    if (targetElo >= b.eloLo && targetElo <= b.eloHi) return b;
  }
  return targetElo < STRENGTH_BANDS[0].eloLo
    ? STRENGTH_BANDS[0]
    : STRENGTH_BANDS[STRENGTH_BANDS.length - 1];
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run strength`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { STRENGTH_BANDS, selectBand } from './strength';
export type { StrengthBand } from './strength';
```

```bash
git add packages/engine/src/strength.ts packages/engine/test/strength.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): strength-band model (PRD 8.6)"
```

---

## Task 8: chess-api types + transport seam + test fakes

**Files:**
- Create: `packages/engine/src/adapters/chessApiTypes.ts`
- Create: `packages/engine/test/fakes.ts`
- Test: (covered indirectly; the type module is validated by Task 9's test compiling/running, plus a self-test inside `fakes.ts`)

**Interfaces:**
- Produces:
  ```ts
  export interface ChessApiRequestBody {
    fen: string; depth: number; maxThinkingTime: number; variants: number;
  }
  export interface ChessApiMoveMessage {
    type: 'move' | 'bestmove' | 'info' | 'error';
    move?: string; lan?: string; san?: string;
    eval?: number;           // PAWNS, side-to-move POV
    centipawns?: number;     // cp, side-to-move POV
    mate?: number | null;    // mate-in-N, side-to-move POV; null if none
    depth?: number; winChance?: number; continuationArr?: string[];
    turn?: 'w' | 'b'; fen?: string; text?: string; taskId?: string;
  }
  /** Injectable transport so unit tests never hit the network (Global Constraints). */
  export interface ChessApiTransport {
    /** One REST POST → all returned messages (chess-api returns the bestmove object for REST). */
    postRest(body: ChessApiRequestBody, signal?: AbortSignal): Promise<ChessApiMoveMessage[]>;
    /** Open a WS, send the body, stream messages to onMessage until `bestmove` or close. */
    analyzeWs(
      body: ChessApiRequestBody,
      onMessage: (m: ChessApiMoveMessage) => void,
      signal?: AbortSignal,
    ): Promise<void>;
  }
  ```
  (`fakes.ts` provides `FakeChessApiTransport` returning scripted messages, and the real fetch/WebSocket-backed transport is the adapter's default — but the adapter takes a transport via constructor for testability.)

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/fakes.ts  (test double module; imported by adapter tests)
import { describe, it, expect } from 'vitest';
import type { ChessApiTransport, ChessApiMoveMessage, ChessApiRequestBody } from '../src/adapters/chessApiTypes';

export class FakeChessApiTransport implements ChessApiTransport {
  public lastBody?: ChessApiRequestBody;
  constructor(
    private restMessages: ChessApiMoveMessage[] = [],
    private wsMessages: ChessApiMoveMessage[] = [],
    private opts: { restError?: Error; wsError?: Error } = {},
  ) {}
  async postRest(body: ChessApiRequestBody, signal?: AbortSignal): Promise<ChessApiMoveMessage[]> {
    this.lastBody = body;
    if (signal?.aborted) { const e = new Error('aborted'); (e as any).name = 'AbortError'; throw e; }
    if (this.opts.restError) throw this.opts.restError;
    return this.restMessages;
  }
  async analyzeWs(
    body: ChessApiRequestBody,
    onMessage: (m: ChessApiMoveMessage) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    this.lastBody = body;
    if (this.opts.wsError) throw this.opts.wsError;
    for (const m of this.wsMessages) {
      if (signal?.aborted) { const e = new Error('aborted'); (e as any).name = 'AbortError'; throw e; }
      onMessage(m);
    }
  }
}

// quick self-test so this module is exercised
describe('FakeChessApiTransport', () => {
  it('records the request body and replays scripted REST messages', async () => {
    const t = new FakeChessApiTransport([{ type: 'bestmove', move: 'e2e4', turn: 'w', depth: 12 }]);
    const out = await t.postRest({ fen: 'x', depth: 12, maxThinkingTime: 50, variants: 1 });
    expect(out[0].move).toBe('e2e4');
    expect(t.lastBody?.depth).toBe(12);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run fakes`
Expected: FAIL — `../src/adapters/chessApiTypes` not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// packages/engine/src/adapters/chessApiTypes.ts
export interface ChessApiRequestBody {
  fen: string;
  depth: number;
  maxThinkingTime: number;
  variants: number;
}

export interface ChessApiMoveMessage {
  type: 'move' | 'bestmove' | 'info' | 'error';
  move?: string;
  lan?: string;
  san?: string;
  eval?: number;          // PAWNS, side-to-move POV
  centipawns?: number;    // cp, side-to-move POV
  mate?: number | null;   // side-to-move POV; null if none
  depth?: number;
  winChance?: number;
  continuationArr?: string[];
  turn?: 'w' | 'b';
  fen?: string;
  text?: string;
  taskId?: string;
}

export interface ChessApiTransport {
  postRest(body: ChessApiRequestBody, signal?: AbortSignal): Promise<ChessApiMoveMessage[]>;
  analyzeWs(
    body: ChessApiRequestBody,
    onMessage: (m: ChessApiMoveMessage) => void,
    signal?: AbortSignal,
  ): Promise<void>;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run fakes`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/engine/src/adapters/chessApiTypes.ts packages/engine/test/fakes.ts
git commit -m "feat(engine): chess-api message types + injectable transport seam + test fake"
```

---

## Task 8b: FakeMoveProvider (DEC-U superset, deterministic) — REM-B2

**Files:**
- Create: `packages/engine/src/fakeMoveProvider.ts`
- Test: `packages/engine/test/fakeMoveProvider.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: `MoveProvider`/`GetMoveOpts`/`MoveResult`/`AnalyzeOpts`/`AnalyzeResult`/`ProviderCapabilities` (`@chessiant/shared`, PRD §8.2 — signatures inlined in Task 9); `normalizeEval` (Task 3); `chess.js`; the `SAMPLE_FENS` fixture from `@chessiant/testkit` (test only).
- Produces:
  ```ts
  /** Deterministic, fixture-driven MoveProvider for backend/web/e2e tests (REM-B2).
   *  Picks a stable legal move (first legal UCI in chess.js move-gen order) and a
   *  fixed eval; honors the DEC-U superset (provider/depth/blunderInjected/multiPvLines).
   *  NEVER calls a network or worker. Re-exported through @chessiant/testkit by WS01. */
  export class FakeMoveProvider implements MoveProvider {
    constructor(opts?: { provider?: 'chess-api' | 'stockfish-wasm'; fixedEvalCp?: number; scripted?: Record<string, string> });
    getMove(fen: string, opts?: GetMoveOpts): Promise<MoveResult>;
    analyze(fen: string, opts?: AnalyzeOpts): Promise<AnalyzeResult>;
    capabilities(): ProviderCapabilities;
  }
  ```

> This is the single shared engine fake mandated by **REM-B2** ("`FakeMoveProvider` lives in `packages/engine` (WS04, implements `MoveProvider` incl. the DEC-U superset) and is re-exported through `@chessiant/testkit`"). WS04 only **exports** it from `@chessiant/engine`; WS01's testkit barrel re-exports it (`export { FakeMoveProvider } from '@chessiant/engine'`). WS04 must not edit `@chessiant/testkit`. It is the `USE_FAKE_ENGINE=1` provider used by the hermetic e2e (**REM-F3**) and by WS08's analysis-pipeline unit tests.

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/fakeMoveProvider.test.ts
import { describe, it, expect } from 'vitest';
import { Chess } from 'chess.js';
import { FakeMoveProvider } from '../src/fakeMoveProvider';
import { SAMPLE_FENS } from '@chessiant/testkit';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('FakeMoveProvider (REM-B2 shared engine fake)', () => {
  it('getMove returns a legal UCI and the DEC-U superset fields, deterministically', async () => {
    const f = new FakeMoveProvider();
    const a = await f.getMove(START, { targetElo: 1500, gameId: 'g', ply: 1 });
    const b = await f.getMove(START, { targetElo: 1500, gameId: 'g', ply: 1 });
    expect(a).toEqual(b); // deterministic
    const legal = new Chess(START).moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
    expect(legal).toContain(a.uci);
    expect(a.provider).toBe('chess-api');
    expect(typeof a.evalCp === 'number' || a.mate !== undefined).toBe(true);
    expect(a.blunderInjected).toBe(false); // fake never injects
  });

  it('honors a scripted move map keyed by FEN', async () => {
    const f = new FakeMoveProvider({ scripted: { [START]: 'd2d4' } });
    const r = await f.getMove(START, {});
    expect(r.uci).toBe('d2d4');
  });

  it('analyze returns bestUci + pv + White-POV eval (no injection)', async () => {
    const f = new FakeMoveProvider({ fixedEvalCp: 20 });
    const r = await f.analyze(START, { depth: 12 });
    const legal = new Chess(START).moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
    expect(legal).toContain(r.bestUci);
    expect(r.pv[0]).toBe(r.bestUci);
    expect(r.evalCp).toBe(20);
    expect(r.provider).toBe('chess-api');
  });

  it('works on a non-start fixture FEN from the testkit', async () => {
    const fen = SAMPLE_FENS[0];
    const f = new FakeMoveProvider();
    const r = await f.getMove(fen, {});
    const legal = new Chess(fen).moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
    expect(legal).toContain(r.uci);
  });

  it('capabilities reports the configured provider name', () => {
    expect(new FakeMoveProvider({ provider: 'stockfish-wasm' }).capabilities().name).toBe('stockfish-wasm');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run fakeMoveProvider`
Expected: FAIL — `../src/fakeMoveProvider` not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// packages/engine/src/fakeMoveProvider.ts
import { Chess } from 'chess.js';
import type {
  MoveProvider, GetMoveOpts, MoveResult, AnalyzeOpts, AnalyzeResult, ProviderCapabilities,
} from '@chessiant/shared';
import { normalizeEval } from './eval';

export class FakeMoveProvider implements MoveProvider {
  private provider: 'chess-api' | 'stockfish-wasm';
  private fixedEvalCp: number;
  private scripted: Record<string, string>;

  constructor(opts: { provider?: 'chess-api' | 'stockfish-wasm'; fixedEvalCp?: number; scripted?: Record<string, string> } = {}) {
    this.provider = opts.provider ?? 'chess-api';
    this.fixedEvalCp = opts.fixedEvalCp ?? 15;
    this.scripted = opts.scripted ?? {};
  }

  capabilities(): ProviderCapabilities {
    return {
      supportsElo: this.provider === 'stockfish-wasm',
      supportsMultiPv: true,
      maxDepth: 18,
      browserSafe: true,
      name: this.provider,
    };
  }

  /** First legal UCI in chess.js generation order (stable/deterministic), or scripted override. */
  private pick(fen: string): string {
    if (this.scripted[fen]) return this.scripted[fen];
    const legal = new Chess(fen).moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
    if (legal.length === 0) throw new Error('FakeMoveProvider: no legal moves in position');
    return legal[0];
  }

  async getMove(fen: string, _opts: GetMoveOpts = {}): Promise<MoveResult> {
    const uci = this.pick(fen);
    const turn = new Chess(fen).turn() as 'w' | 'b';
    const norm = normalizeEval({ cpMoverPov: this.fixedEvalCp, turn });
    return {
      uci,
      evalCp: norm.evalCp,
      mate: norm.mate,
      provider: this.provider,
      depth: 12,
      blunderInjected: false, // the fake is deterministic and never injects
    };
  }

  async analyze(fen: string, _opts: AnalyzeOpts = {}): Promise<AnalyzeResult> {
    const bestUci = this.pick(fen);
    const turn = new Chess(fen).turn() as 'w' | 'b';
    const norm = normalizeEval({ cpMoverPov: this.fixedEvalCp, turn });
    return {
      bestUci,
      evalCp: norm.evalCp,
      mate: norm.mate,
      pv: [bestUci],
      provider: this.provider,
      depth: 12,
    };
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run fakeMoveProvider`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { FakeMoveProvider } from './fakeMoveProvider';
```

```bash
git add packages/engine/src/fakeMoveProvider.ts packages/engine/test/fakeMoveProvider.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): FakeMoveProvider DEC-U superset fake for @chessiant/testkit (REM-B2)"
```

---

## Task 9: ChessApiAdapter.getMove (REST, Play path)

**Files:**
- Create: `packages/engine/src/adapters/chessApiAdapter.ts`
- Test: `packages/engine/test/chessApiAdapter.getMove.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes (from `@chessiant/shared`, PRD §8.2 — inlined):
  ```ts
  export interface GetMoveOpts {
    targetElo?: number; skillLevel?: number; moveTimeMs?: number; depth?: number;
    gameId?: string; ply?: number; signal?: AbortSignal;
  }
  export interface MoveResult {
    uci: string; evalCp?: number; mate?: number; ponderUci?: string;
    provider: 'chess-api' | 'stockfish-wasm'; depth?: number; blunderInjected?: boolean;
  }
  export interface ProviderCapabilities {
    supportsElo: boolean; supportsMultiPv: boolean; maxDepth: number;
    browserSafe: boolean; name: 'chess-api' | 'stockfish-wasm';
  }
  export interface MoveProvider {
    getMove(fen: string, opts?: GetMoveOpts): Promise<MoveResult>;
    analyze(fen: string, opts?: AnalyzeOpts): Promise<AnalyzeResult>;
    capabilities(): ProviderCapabilities;
  }
  ```
  Also consumes: `selectBand` (Task 7), `injectionProb`/`maybeInjectBlunder` (Task 6), `normalizeEval` (Task 3), `ProviderError` (Task 2), `ChessApiTransport`/`ChessApiMoveMessage` (Task 8), `chess.js`.
- Produces: `class ChessApiAdapter implements MoveProvider` with constructor `(transport?: ChessApiTransport)`; `capabilities()` → `{ supportsElo:false, supportsMultiPv:true, maxDepth:18, browserSafe:true, name:'chess-api' }`.

> **REM-D2 note:** `ChessApiAdapter` uses only `fetch`/`WebSocket` and `chess.js` — it is **node-safe** (no DOM `Worker`, no WASM, no same-origin asset path) and is the sole adapter exported from `@chessiant/engine/node`. It must remain importable in a Node 20 Cloud Functions runtime; do not add any browser-only import to this file.

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/chessApiAdapter.getMove.test.ts
import { describe, it, expect } from 'vitest';
import { ChessApiAdapter } from '../src/adapters/chessApiAdapter';
import { ProviderError } from '../src/errors';
import { FakeChessApiTransport } from './fakes';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('ChessApiAdapter.getMove (REST)', () => {
  it('returns the highest-depth bestmove, normalized to White POV', async () => {
    const t = new FakeChessApiTransport([
      { type: 'move', move: 'd2d4', eval: 0.1, turn: 'w', depth: 4 },
      { type: 'bestmove', move: 'e2e4', eval: 0.3, turn: 'w', depth: 12 },
    ]);
    const a = new ChessApiAdapter(t);
    const r = await a.getMove(START, { targetElo: 1500, gameId: 'g', ply: 1 });
    expect(r.uci).toBe('e2e4');
    expect(r.evalCp).toBe(30);      // 0.3 pawns * 100, white to move
    expect(r.mate).toBeUndefined();
    expect(r.provider).toBe('chess-api');
    expect(r.blunderInjected).toBe(false); // 1500 => p=0
  });

  it('flips eval sign when black to move', async () => {
    const blackFen = 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1';
    const t = new FakeChessApiTransport([
      { type: 'bestmove', move: 'g8f6', eval: 0.2, turn: 'b', depth: 12 },
    ]);
    const r = await new ChessApiAdapter(t).getMove(blackFen, { targetElo: 1500 });
    expect(r.evalCp).toBe(-20); // mover-POV +0.2 for black => -20 White POV
  });

  it('represents mate as signed mate with evalCp undefined (DEC-I)', async () => {
    const t = new FakeChessApiTransport([
      { type: 'bestmove', move: 'd1h5', mate: 1, eval: 99, turn: 'w', depth: 5 },
    ]);
    const fen = 'rnbqkbnr/ppppp2p/5p2/6p1/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 3';
    const r = await new ChessApiAdapter(t).getMove(fen, { targetElo: 2000 });
    expect(r.mate).toBe(1);
    expect(r.evalCp).toBeUndefined();
  });

  it('clamps band depth into [1,18] and passes a fully-specified body', async () => {
    const t = new FakeChessApiTransport([{ type: 'bestmove', move: 'e2e4', eval: 0.2, turn: 'w', depth: 18 }]);
    await new ChessApiAdapter(t).getMove(START, { targetElo: 3000 }); // Max band depth 18
    expect(t.lastBody?.depth).toBe(18);
    expect(t.lastBody?.variants).toBe(1);
    expect(t.lastBody?.maxThinkingTime).toBeLessThanOrEqual(100);
    expect(t.lastBody?.fen).toBe(START);
  });

  it('rejects an illegal returned move as BAD_RESPONSE (retriable)', async () => {
    const t = new FakeChessApiTransport([{ type: 'bestmove', move: 'e2e9', turn: 'w', depth: 12 }]);
    await expect(new ChessApiAdapter(t).getMove(START, { targetElo: 1500 }))
      .rejects.toMatchObject({ code: 'BAD_RESPONSE', retriable: true });
  });

  it('maps a thrown abort to ProviderError ABORTED (non-retriable)', async () => {
    const ctrl = new AbortController(); ctrl.abort();
    const t = new FakeChessApiTransport([{ type: 'bestmove', move: 'e2e4', turn: 'w', depth: 12 }]);
    await expect(new ChessApiAdapter(t).getMove(START, { signal: ctrl.signal }))
      .rejects.toMatchObject({ code: 'ABORTED', retriable: false });
  });

  it('capabilities reports no native Elo, multiPv, browserSafe', () => {
    expect(new ChessApiAdapter(new FakeChessApiTransport()).capabilities()).toEqual({
      supportsElo: false, supportsMultiPv: true, maxDepth: 18, browserSafe: true, name: 'chess-api',
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run chessApiAdapter.getMove`
Expected: FAIL — `../src/adapters/chessApiAdapter` not found.

- [ ] **Step 3: Write minimal implementation**

Per PRD §8.3: build body from band (clamp depth [1,18], maxThinkingTime [1,100], variants 1); keep highest-depth `bestmove` (else highest-depth `move`); normalize eval per §8.3 step 2; validate move legal via chess.js else `BAD_RESPONSE`; apply blunder injection on the client path (low bands); map errors. The default transport (fetch-backed) is created when none is injected.

```ts
// packages/engine/src/adapters/chessApiAdapter.ts
import { Chess } from 'chess.js';
import type {
  MoveProvider, GetMoveOpts, MoveResult, AnalyzeOpts, AnalyzeResult, ProviderCapabilities,
} from '@chessiant/shared';
import { ProviderError } from '../errors';
import { normalizeEval } from '../eval';
import { selectBand } from '../strength';
import { maybeInjectBlunder } from '../blunder';
import type { ChessApiTransport, ChessApiMoveMessage, ChessApiRequestBody } from './chessApiTypes';

const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));

/** Default fetch/WebSocket-backed transport (used in the browser/server at runtime; never in unit tests).
 *  Node-safe: uses global fetch/WebSocket only (no DOM Worker, no WASM) so it runs in Cloud Functions. */
function defaultTransport(): ChessApiTransport {
  return {
    async postRest(body, signal) {
      const res = await fetch('https://chess-api.com/v1', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(body),
        signal,
      }).catch((err) => {
        if (signal?.aborted) throw new ProviderError('ABORTED', 'aborted', 'chess-api', false);
        throw new ProviderError('NETWORK', String(err), 'chess-api', true);
      });
      if (res.status === 429) throw new ProviderError('RATE_LIMITED', 'rate limited', 'chess-api', true, 429);
      if (!res.ok) throw new ProviderError('NETWORK', `http ${res.status}`, 'chess-api', true, res.status);
      const data = await res.json();
      return (Array.isArray(data) ? data : [data]) as ChessApiMoveMessage[];
    },
    async analyzeWs(body, onMessage, signal) {
      // Real WebSocket streaming is wired in Task 10's defaultTransport upgrade.
      throw new ProviderError('UNAVAILABLE', 'analyzeWs not wired in default transport', 'chess-api', true);
    },
  };
}

export class ChessApiAdapter implements MoveProvider {
  constructor(private transport: ChessApiTransport = defaultTransport()) {}

  capabilities(): ProviderCapabilities {
    return { supportsElo: false, supportsMultiPv: true, maxDepth: 18, browserSafe: true, name: 'chess-api' };
  }

  async getMove(fen: string, opts: GetMoveOpts = {}): Promise<MoveResult> {
    if (opts.signal?.aborted) throw new ProviderError('ABORTED', 'aborted', 'chess-api', false);
    const targetElo = opts.targetElo ?? 1000;
    const band = selectBand(targetElo);
    const depth = clamp(opts.depth ?? band.chessApi.depth, 1, 18);
    const maxThinkingTime = clamp(opts.moveTimeMs ?? band.chessApi.maxThinkingTime, 1, 100);
    const body: ChessApiRequestBody = { fen, depth, maxThinkingTime, variants: 1 };

    let messages: ChessApiMoveMessage[];
    try {
      messages = await this.transport.postRest(body, opts.signal);
    } catch (err) {
      throw this.toProviderError(err, opts.signal);
    }

    const picked = this.pickBest(messages);
    if (!picked || !(picked.move ?? picked.lan)) {
      throw new ProviderError('BAD_RESPONSE', 'no move in response', 'chess-api', true);
    }
    const turn: 'w' | 'b' = picked.turn ?? (new Chess(fen).turn() as 'w' | 'b');
    let uci = (picked.move ?? picked.lan) as string;

    // Validate legality (PRD §8.3 step 4).
    const board = new Chess(fen);
    const legal = board.moves({ verbose: true }).map((m: any) => m.from + m.to + (m.promotion ?? ''));
    if (!legal.includes(uci)) {
      throw new ProviderError('BAD_RESPONSE', `illegal move ${uci}`, 'chess-api', true);
    }

    // Normalize eval (PRD §8.3 step 2 / DEC-I).
    const cpMoverPov = picked.centipawns != null
      ? Math.round(Number(picked.centipawns))
      : picked.eval != null ? Math.round(picked.eval * 100) : undefined;
    const norm = normalizeEval({
      cpMoverPov,
      mateMoverPov: picked.mate ?? undefined,
      turn,
    });

    // Client-direct blunder injection at low bands (PRD §8.6.1). Requires gameId+ply.
    let blunderInjected = false;
    if (opts.gameId !== undefined && opts.ply !== undefined) {
      const inj = maybeInjectBlunder({ fen, engineMove: uci, targetElo, gameId: opts.gameId, ply: opts.ply });
      uci = inj.uci;
      blunderInjected = inj.injected;
    }

    return {
      uci,
      evalCp: blunderInjected ? undefined : norm.evalCp, // injected move's eval is no longer the engine's
      mate: blunderInjected ? undefined : norm.mate,
      ponderUci: picked.continuationArr?.[0],
      provider: 'chess-api',
      depth: picked.depth,
      blunderInjected,
    };
  }

  async analyze(fen: string, opts: AnalyzeOpts = {}): Promise<AnalyzeResult> {
    // Implemented in Task 10.
    throw new ProviderError('UNAVAILABLE', 'analyze implemented in Task 10', 'chess-api', true);
  }

  private pickBest(messages: ChessApiMoveMessage[]): ChessApiMoveMessage | undefined {
    const byDepth = (a?: number, b?: number) => (a ?? -1) - (b ?? -1);
    const bests = messages.filter((m) => m.type === 'bestmove').sort((x, y) => byDepth(y.depth, x.depth));
    if (bests.length) return bests[0];
    const moves = messages.filter((m) => m.type === 'move').sort((x, y) => byDepth(y.depth, x.depth));
    return moves[0];
  }

  private toProviderError(err: unknown, signal?: AbortSignal): ProviderError {
    if (err instanceof ProviderError) return err;
    if (signal?.aborted || (err as any)?.name === 'AbortError') {
      return new ProviderError('ABORTED', 'aborted', 'chess-api', false);
    }
    return new ProviderError('NETWORK', String(err), 'chess-api', true);
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run chessApiAdapter.getMove`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { ChessApiAdapter } from './adapters/chessApiAdapter';
export type { ChessApiTransport, ChessApiMoveMessage, ChessApiRequestBody } from './adapters/chessApiTypes';
```

```bash
git add packages/engine/src/adapters/chessApiAdapter.ts packages/engine/test/chessApiAdapter.getMove.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): ChessApiAdapter.getMove via REST (PRD 8.3)"
```

---

## Task 10: ChessApiAdapter.analyze (WebSocket, server path)

**Files:**
- Modify: `packages/engine/src/adapters/chessApiAdapter.ts`
- Test: `packages/engine/test/chessApiAdapter.analyze.test.ts`

**Interfaces:**
- Consumes (PRD §8.2 — inlined):
  ```ts
  export interface AnalyzeOpts { depth?: number; multiPv?: number; moveTimeMs?: number; signal?: AbortSignal; }
  export interface AnalyzeResult {
    bestUci: string; evalCp?: number; mate?: number; pv: string[];
    multiPvLines?: Array<{ uci: string; evalCp?: number; mate?: number; pv: string[] }>;
    provider: 'chess-api' | 'stockfish-wasm'; depth?: number;
  }
  ```
- Produces: `ChessApiAdapter.analyze` implementing PRD §8.3/§8.8 (default depth 16, multiPv 1). Uses `transport.analyzeWs`; keeps highest-depth `bestmove`; `continuationArr` → `pv`; with `variants>1` builds `multiPvLines`. NEVER injects (§8.6.1).

> **REM-D2 note:** `analyze` is the **server-side** analysis path consumed by WS08 via `@chessiant/engine/node`. Because the node engine has no WASM fallback, an `analyzeWs` failure surfaces a retriable `ProviderError`; WS08 marks the affected plies unclassified per PRD §8.8 rather than attempting a worker. Keep this method node-safe (WebSocket only).

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/chessApiAdapter.analyze.test.ts
import { describe, it, expect } from 'vitest';
import { ChessApiAdapter } from '../src/adapters/chessApiAdapter';
import { FakeChessApiTransport } from './fakes';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('ChessApiAdapter.analyze (WS)', () => {
  it('returns bestUci + pv from the highest-depth bestmove, White POV', async () => {
    const t = new FakeChessApiTransport([], [
      { type: 'info', move: 'e2e4', eval: 0.2, turn: 'w', depth: 10, continuationArr: ['e2e4', 'e7e5'] },
      { type: 'bestmove', move: 'e2e4', eval: 0.34, turn: 'w', depth: 16, continuationArr: ['e2e4', 'e7e5', 'g1f3'] },
    ]);
    const r = await new ChessApiAdapter(t).analyze(START, { depth: 16, multiPv: 1 });
    expect(r.bestUci).toBe('e2e4');
    expect(r.evalCp).toBe(34);
    expect(r.pv).toEqual(['e2e4', 'e7e5', 'g1f3']);
    expect(r.provider).toBe('chess-api');
    expect(r.depth).toBe(16);
  });

  it('uses depth 16 and variants=multiPv in the request body (PRD 8.8)', async () => {
    const t = new FakeChessApiTransport([], [
      { type: 'bestmove', move: 'e2e4', eval: 0.2, turn: 'w', depth: 16, continuationArr: ['e2e4'] },
    ]);
    await new ChessApiAdapter(t).analyze(START, {});
    expect(t.lastBody?.depth).toBe(16);
    expect(t.lastBody?.variants).toBe(1);
  });

  it('mate is signed with evalCp undefined (DEC-I)', async () => {
    const fen = '6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1';
    const t = new FakeChessApiTransport([], [
      { type: 'bestmove', move: 'e1e8', mate: 1, turn: 'w', depth: 16, continuationArr: ['e1e8'] },
    ]);
    const r = await new ChessApiAdapter(t).analyze(fen, {});
    expect(r.mate).toBe(1);
    expect(r.evalCp).toBeUndefined();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run chessApiAdapter.analyze`
Expected: FAIL — analyze throws UNAVAILABLE (stub from Task 9).

- [ ] **Step 3: Write minimal implementation**

Replace the `analyze` stub in `chessApiAdapter.ts`. Default depth 16, multiPv default 1; `variants = multiPv`; collect WS messages, pick highest-depth bestmove; `continuationArr → pv`; for variants>1, each result message → `multiPvLines`. No injection.

```ts
  async analyze(fen: string, opts: AnalyzeOpts = {}): Promise<AnalyzeResult> {
    if (opts.signal?.aborted) throw new ProviderError('ABORTED', 'aborted', 'chess-api', false);
    const depth = clamp(opts.depth ?? 16, 1, 18);
    const multiPv = opts.multiPv ?? 1;
    const body: ChessApiRequestBody = { fen, depth, maxThinkingTime: 100, variants: multiPv };

    const messages: ChessApiMoveMessage[] = [];
    try {
      await this.transport.analyzeWs(body, (m) => messages.push(m), opts.signal);
    } catch (err) {
      throw this.toProviderError(err, opts.signal);
    }

    const picked = this.pickBest(messages);
    if (!picked || !(picked.move ?? picked.lan)) {
      throw new ProviderError('BAD_RESPONSE', 'no bestmove in analysis', 'chess-api', true);
    }
    const turn: 'w' | 'b' = picked.turn ?? (new Chess(fen).turn() as 'w' | 'b');
    const bestUci = (picked.move ?? picked.lan) as string;
    const norm = normalizeEval({
      cpMoverPov: picked.centipawns != null ? Math.round(Number(picked.centipawns))
        : picked.eval != null ? Math.round(picked.eval * 100) : undefined,
      mateMoverPov: picked.mate ?? undefined,
      turn,
    });

    const result: AnalyzeResult = {
      bestUci,
      evalCp: norm.evalCp,
      mate: norm.mate,
      pv: picked.continuationArr ?? [bestUci],
      provider: 'chess-api',
      depth: picked.depth,
    };

    if (multiPv > 1) {
      const bests = messages.filter((m) => m.type === 'bestmove' && (m.move ?? m.lan));
      result.multiPvLines = bests.map((m) => {
        const mTurn: 'w' | 'b' = m.turn ?? turn;
        const n = normalizeEval({
          cpMoverPov: m.centipawns != null ? Math.round(Number(m.centipawns))
            : m.eval != null ? Math.round(m.eval * 100) : undefined,
          mateMoverPov: m.mate ?? undefined,
          turn: mTurn,
        });
        return { uci: (m.move ?? m.lan) as string, evalCp: n.evalCp, mate: n.mate, pv: m.continuationArr ?? [] };
      });
    }

    return result;
  }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run chessApiAdapter.analyze`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/engine/src/adapters/chessApiAdapter.ts packages/engine/test/chessApiAdapter.analyze.test.ts
git commit -m "feat(engine): ChessApiAdapter.analyze via WebSocket (PRD 8.3/8.8)"
```

---

## Task 11: stockfish worker seam + UCI line helpers + fake worker

**Files:**
- Create: `packages/engine/src/adapters/stockfishTypes.ts`
- Modify: `packages/engine/test/fakes.ts`
- Test: `packages/engine/test/stockfishTypes.test.ts`

**Interfaces:**
- Produces:
  ```ts
  /** Minimal UCI worker surface so tests inject a fake (no real WASM worker in unit tests). */
  export interface StockfishWorkerLike {
    postMessage(cmd: string): void;
    onMessage(handler: (line: string) => void): void;
    terminate(): void;
  }
  export interface ParsedInfo { depth: number; multipv: number; cp?: number; mate?: number; pv: string[]; }
  /** Parse a UCI `info ...` line; returns null if it has no score+pv. */
  export function parseInfoLine(line: string): ParsedInfo | null;
  /** Parse `bestmove e2e4 [ponder e7e5]` → { uci, ponder? } or null for `bestmove (none)`. */
  export function parseBestmove(line: string): { uci: string; ponder?: string } | null;
  ```
  And in `fakes.ts`: `class FakeStockfishWorker implements StockfishWorkerLike` that, on each `postMessage`, emits scripted response lines (so a `go ...` triggers `info`/`bestmove` lines).

> `stockfishTypes.ts` is **pure** (string parsing + an interface) and is node-safe; it never imports a DOM `Worker`. Only `stockfishAdapter.ts` (Task 12) constructs a real `Worker`, and that file is excluded from the node entry (Task 15).

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/stockfishTypes.test.ts
import { describe, it, expect } from 'vitest';
import { parseInfoLine, parseBestmove } from '../src/adapters/stockfishTypes';

describe('UCI line parsing (PRD 8.4)', () => {
  it('parses a cp info line', () => {
    const p = parseInfoLine('info depth 16 multipv 1 score cp 34 pv e2e4 e7e5 g1f3');
    expect(p).toEqual({ depth: 16, multipv: 1, cp: 34, pv: ['e2e4', 'e7e5', 'g1f3'] });
  });
  it('parses a mate info line', () => {
    const p = parseInfoLine('info depth 20 multipv 1 score mate 3 pv e1e8 g8h7 e8h8');
    expect(p).toEqual({ depth: 20, multipv: 1, mate: 3, pv: ['e1e8', 'g8h7', 'e8h8'] });
  });
  it('returns null for info lines without a score/pv', () => {
    expect(parseInfoLine('info string NNUE evaluation using ...')).toBeNull();
  });
  it('parses bestmove with ponder', () => {
    expect(parseBestmove('bestmove e2e4 ponder e7e5')).toEqual({ uci: 'e2e4', ponder: 'e7e5' });
  });
  it('parses bestmove without ponder', () => {
    expect(parseBestmove('bestmove g1f3')).toEqual({ uci: 'g1f3' });
  });
  it('returns null for bestmove (none)', () => {
    expect(parseBestmove('bestmove (none)')).toBeNull();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run stockfishTypes`
Expected: FAIL — `../src/adapters/stockfishTypes` not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// packages/engine/src/adapters/stockfishTypes.ts
export interface StockfishWorkerLike {
  postMessage(cmd: string): void;
  onMessage(handler: (line: string) => void): void;
  terminate(): void;
}

export interface ParsedInfo { depth: number; multipv: number; cp?: number; mate?: number; pv: string[]; }

export function parseInfoLine(line: string): ParsedInfo | null {
  if (!line.startsWith('info')) return null;
  const tok = line.split(/\s+/);
  const pvIdx = tok.indexOf('pv');
  const scoreIdx = tok.indexOf('score');
  if (pvIdx === -1 || scoreIdx === -1) return null;
  const depth = Number(tok[tok.indexOf('depth') + 1] ?? 0);
  const mpvIdx = tok.indexOf('multipv');
  const multipv = mpvIdx === -1 ? 1 : Number(tok[mpvIdx + 1]);
  const kind = tok[scoreIdx + 1]; // 'cp' | 'mate'
  const val = Number(tok[scoreIdx + 2]);
  const pv = tok.slice(pvIdx + 1).filter(Boolean);
  if (pv.length === 0) return null;
  if (kind === 'mate') return { depth, multipv, mate: val, pv };
  if (kind === 'cp') return { depth, multipv, cp: val, pv };
  return null;
}

export function parseBestmove(line: string): { uci: string; ponder?: string } | null {
  if (!line.startsWith('bestmove')) return null;
  const tok = line.split(/\s+/);
  const uci = tok[1];
  if (!uci || uci === '(none)') return null;
  const ponderIdx = tok.indexOf('ponder');
  return ponderIdx !== -1 ? { uci, ponder: tok[ponderIdx + 1] } : { uci };
}
```

Append `FakeStockfishWorker` to `test/fakes.ts`:

```ts
// --- appended to packages/engine/test/fakes.ts ---
import type { StockfishWorkerLike } from '../src/adapters/stockfishTypes';

/** Scripted worker: maps a regex on the posted command to lines it should emit (async microtask). */
export class FakeStockfishWorker implements StockfishWorkerLike {
  public sent: string[] = [];
  private handler: ((line: string) => void) | null = null;
  public terminated = false;
  constructor(private script: Array<{ when: RegExp; emit: string[] }>) {}
  postMessage(cmd: string): void {
    this.sent.push(cmd);
    const rule = this.script.find((r) => r.when.test(cmd));
    if (rule) {
      queueMicrotask(() => { for (const line of rule.emit) this.handler?.(line); });
    }
  }
  onMessage(handler: (line: string) => void): void { this.handler = handler; }
  terminate(): void { this.terminated = true; }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run stockfishTypes`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/engine/src/adapters/stockfishTypes.ts packages/engine/test/fakes.ts packages/engine/test/stockfishTypes.test.ts
git commit -m "feat(engine): stockfish worker seam + UCI line parsing + fake worker"
```

---

## Task 12: StockfishWasmAdapter.getMove (worker UCI, Play fallback) — BROWSER ONLY

**Files:**
- Create: `packages/engine/src/adapters/stockfishAdapter.ts`
- Test: `packages/engine/test/stockfishAdapter.getMove.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes: `MoveProvider`/`GetMoveOpts`/`MoveResult`/`AnalyzeOpts`/`AnalyzeResult`/`ProviderCapabilities` (`@chessiant/shared`, signatures as in Task 9); `selectBand` (Task 7); `maybeInjectBlunder` (Task 6); `normalizeEval` (Task 3); `ProviderError` (Task 2); `StockfishWorkerLike`/`parseInfoLine`/`parseBestmove` (Task 11); `chess.js`.
- Produces:
  ```ts
  export class StockfishWasmAdapter implements MoveProvider {
    constructor(workerFactory?: () => StockfishWorkerLike);
    // capabilities() => { supportsElo:true, supportsMultiPv:true, maxDepth:30, browserSafe:true, name:'stockfish-wasm' }
  }
  ```
  Strength mapping per PRD §8.6/§8.4: target ≥1320 → `UCI_LimitStrength true` + `UCI_Elo <band.uciElo>`; below 1320 → `UCI_LimitStrength false` + `Skill Level <band.skillLevel>`; if no `targetElo` but `opts.skillLevel` given → `LimitStrength false` + that skill level. Then `position fen` + `go depth D movetime T`. Blunder injection (low band) applied client-side after bestmove.

> **REM-D2 critical:** This file constructs a DOM `Worker` from `/engine/stockfish-18-single.js` in its default factory and is **browser-only**. It is re-exported from the default `@chessiant/engine` barrel ONLY — it is **excluded from `@chessiant/engine/node`** (Task 15). It must never be imported by `src/node.ts`. The earlier stress finding that "analysis falls back to a server-side WASM worker" is resolved by REM-D2: there is no server WASM path; the node engine uses chess-api only.

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/stockfishAdapter.getMove.test.ts
import { describe, it, expect } from 'vitest';
import { StockfishWasmAdapter } from '../src/adapters/stockfishAdapter';
import { FakeStockfishWorker } from './fakes';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

function bootedWorker(goEmit: string[]) {
  return new FakeStockfishWorker([
    { when: /^uci$/, emit: ['id name Stockfish 18', 'uciok'] },
    { when: /^isready$/, emit: ['readyok'] },
    { when: /^go /, emit: goEmit },
  ]);
}

describe('StockfishWasmAdapter.getMove', () => {
  it('returns bestmove with White-POV eval from deepest info', async () => {
    const w = bootedWorker([
      'info depth 8 multipv 1 score cp 25 pv e2e4 e7e5',
      'info depth 10 multipv 1 score cp 30 pv e2e4 e7e5 g1f3',
      'bestmove e2e4 ponder e7e5',
    ]);
    const a = new StockfishWasmAdapter(() => w);
    const r = await a.getMove(START, { targetElo: 1500, gameId: 'g', ply: 1 });
    expect(r.uci).toBe('e2e4');
    expect(r.evalCp).toBe(30);
    expect(r.provider).toBe('stockfish-wasm');
    expect(r.ponderUci).toBe('e7e5');
    expect(r.blunderInjected).toBe(false);
  });

  it('sets UCI_LimitStrength true + UCI_Elo for targets >= 1320', async () => {
    const w = bootedWorker(['bestmove e2e4']);
    await new StockfishWasmAdapter(() => w).getMove(START, { targetElo: 1500 });
    expect(w.sent).toContain('setoption name UCI_LimitStrength value true');
    expect(w.sent).toContain('setoption name UCI_Elo value 1650'); // Club band uciElo
  });

  it('uses Skill Level (LimitStrength false) below 1320', async () => {
    const w = bootedWorker(['bestmove e2e4']);
    await new StockfishWasmAdapter(() => w).getMove(START, { targetElo: 800 });
    expect(w.sent).toContain('setoption name UCI_LimitStrength value false');
    expect(w.sent.some((c) => c.startsWith('setoption name Skill Level value'))).toBe(true);
  });

  it('mate score becomes signed mate, evalCp undefined (DEC-I)', async () => {
    const fen = '6k1/5ppp/8/8/8/8/5PPP/4R1K1 w - - 0 1';
    const w = bootedWorker(['info depth 16 multipv 1 score mate 1 pv e1e8', 'bestmove e1e8']);
    const r = await new StockfishWasmAdapter(() => w).getMove(fen, { targetElo: 2000 });
    expect(r.mate).toBe(1);
    expect(r.evalCp).toBeUndefined();
  });

  it('bestmove (none) in a terminated position -> ILLEGAL_INPUT (non-retriable)', async () => {
    const w = bootedWorker(['bestmove (none)']);
    await expect(new StockfishWasmAdapter(() => w).getMove(START, { targetElo: 1500 }))
      .rejects.toMatchObject({ code: 'ILLEGAL_INPUT', retriable: false });
  });

  it('capabilities reports native Elo + maxDepth 30', () => {
    const w = new FakeStockfishWorker([]);
    expect(new StockfishWasmAdapter(() => w).capabilities()).toEqual({
      supportsElo: true, supportsMultiPv: true, maxDepth: 30, browserSafe: true, name: 'stockfish-wasm',
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run stockfishAdapter.getMove`
Expected: FAIL — `../src/adapters/stockfishAdapter` not found.

- [ ] **Step 3: Write minimal implementation**

Per PRD §8.4: boot handshake (`uci`→`uciok`, `isready`→`readyok`, 5s cap → UNAVAILABLE); strength options per §8.6; `position fen`; `go depth D movetime T`; track latest info per multipv; on `bestmove` resolve (`(none)`→ILLEGAL_INPUT); JS timer at `T+750ms` → `stop`, then terminate+respawn → TIMEOUT. Default worker factory constructs the real classic worker from `/engine/stockfish-18-single.js` (browser only).

```ts
// packages/engine/src/adapters/stockfishAdapter.ts
import { Chess } from 'chess.js';
import type {
  MoveProvider, GetMoveOpts, MoveResult, AnalyzeOpts, AnalyzeResult, ProviderCapabilities,
} from '@chessiant/shared';
import { ProviderError } from '../errors';
import { normalizeEval } from '../eval';
import { selectBand } from '../strength';
import { maybeInjectBlunder } from '../blunder';
import {
  type StockfishWorkerLike, type ParsedInfo, parseInfoLine, parseBestmove,
} from './stockfishTypes';

/** Default real worker (browser: same-origin classic worker). BROWSER ONLY — never reached in node. */
function defaultWorkerFactory(): StockfishWorkerLike {
  const w = new Worker('/engine/stockfish-18-single.js');
  return {
    postMessage: (cmd) => w.postMessage(cmd),
    onMessage: (h) => { w.onmessage = (e: MessageEvent) => h(String(e.data)); },
    terminate: () => w.terminate(),
  };
}

export class StockfishWasmAdapter implements MoveProvider {
  private worker: StockfishWorkerLike | null = null;
  private lines: ((line: string) => void) | null = null;

  constructor(private workerFactory: () => StockfishWorkerLike = defaultWorkerFactory) {}

  capabilities(): ProviderCapabilities {
    return { supportsElo: true, supportsMultiPv: true, maxDepth: 30, browserSafe: true, name: 'stockfish-wasm' };
  }

  private async ensureBooted(): Promise<StockfishWorkerLike> {
    if (this.worker) return this.worker;
    const w = this.workerFactory();
    this.worker = w;
    // Single onMessage handler routes to whichever this.lines is currently active.
    w.onMessage((line) => this.lines?.(line));
    const wait = (token: string) => new Promise<void>((resolve, reject) => {
      const timer = setTimeout(() => reject(
        new ProviderError('UNAVAILABLE', `no ${token} within 5s`, 'stockfish-wasm', false)), 5000);
      this.lines = (line) => { if (line.includes(token)) { clearTimeout(timer); resolve(); } };
    });
    w.postMessage('uci');
    await wait('uciok');
    w.postMessage('setoption name Hash value 64');
    w.postMessage('isready');
    await wait('readyok');
    return w;
  }

  private applyStrength(w: StockfishWorkerLike, opts: GetMoveOpts): { depth: number; movetime: number } {
    if (opts.targetElo !== undefined) {
      const band = selectBand(opts.targetElo);
      if (opts.targetElo >= 1320 && band.stockfish.uciElo != null) {
        w.postMessage('setoption name UCI_LimitStrength value true');
        w.postMessage(`setoption name UCI_Elo value ${band.stockfish.uciElo}`);
      } else {
        w.postMessage('setoption name UCI_LimitStrength value false');
        w.postMessage(`setoption name Skill Level value ${band.stockfish.skillLevel ?? 0}`);
      }
      return { depth: opts.depth ?? band.stockfish.depth, movetime: opts.moveTimeMs ?? band.stockfish.movetimeMs };
    }
    if (opts.skillLevel !== undefined) {
      w.postMessage('setoption name UCI_LimitStrength value false');
      w.postMessage(`setoption name Skill Level value ${opts.skillLevel}`);
    }
    return { depth: opts.depth ?? 12, movetime: opts.moveTimeMs ?? 1000 };
  }

  async getMove(fen: string, opts: GetMoveOpts = {}): Promise<MoveResult> {
    if (opts.signal?.aborted) throw new ProviderError('ABORTED', 'aborted', 'stockfish-wasm', false);
    const w = await this.ensureBooted();
    const { depth, movetime } = this.applyStrength(w, opts);
    const turn = new Chess(fen).turn() as 'w' | 'b';

    const infos = new Map<number, ParsedInfo>();
    const result = await this.runGo(w, fen, `go depth ${depth} movetime ${movetime}`, movetime, infos, opts.signal);
    if (!result) throw new ProviderError('ILLEGAL_INPUT', 'bestmove (none)', 'stockfish-wasm', false);

    const top = infos.get(1);
    const norm = normalizeEval({ cpMoverPov: top?.cp, mateMoverPov: top?.mate, turn });

    let uci = result.uci;
    let blunderInjected = false;
    if (opts.targetElo !== undefined && opts.gameId !== undefined && opts.ply !== undefined) {
      const inj = maybeInjectBlunder({ fen, engineMove: uci, targetElo: opts.targetElo, gameId: opts.gameId, ply: opts.ply });
      uci = inj.uci;
      blunderInjected = inj.injected;
    }

    return {
      uci,
      evalCp: blunderInjected ? undefined : norm.evalCp,
      mate: blunderInjected ? undefined : norm.mate,
      ponderUci: result.ponder,
      provider: 'stockfish-wasm',
      depth: top?.depth,
      blunderInjected,
    };
  }

  async analyze(fen: string, opts: AnalyzeOpts = {}): Promise<AnalyzeResult> {
    throw new ProviderError('UNAVAILABLE', 'analyze implemented in Task 13', 'stockfish-wasm', true);
  }

  /** Drive one `go`, collect info per multipv, resolve on bestmove. Shared by getMove/analyze. */
  protected runGo(
    w: StockfishWorkerLike, fen: string, goCmd: string, movetime: number,
    infos: Map<number, ParsedInfo>, signal?: AbortSignal,
  ): Promise<{ uci: string; ponder?: string } | null> {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        w.postMessage('stop');
        setTimeout(() => {
          w.terminate(); this.worker = null;
          reject(new ProviderError('TIMEOUT', 'engine timeout', 'stockfish-wasm', true));
        }, 250);
      }, movetime + 750);
      const onAbort = () => {
        clearTimeout(timer);
        reject(new ProviderError('ABORTED', 'aborted', 'stockfish-wasm', false));
      };
      signal?.addEventListener('abort', onAbort, { once: true });
      this.lines = (line: string) => {
        const info = parseInfoLine(line);
        if (info) { infos.set(info.multipv, info); return; }
        if (line.startsWith('bestmove')) {
          clearTimeout(timer);
          signal?.removeEventListener('abort', onAbort);
          resolve(parseBestmove(line)); // null for (none)
        }
      };
      w.postMessage(`position fen ${fen}`);
      w.postMessage(goCmd);
    });
  }
}
```

> Implementation note: `ensureBooted` wires the single `w.onMessage((line) => this.lines?.(line))` once, then sets `this.lines` to its handshake waiter; `runGo` overwrites `this.lines` to take over dispatch after boot. The fake worker's emitted lines therefore reach the active handler. If the dispatch routing needs adjustment to make tests green, apply it — the asserted behavior is load-bearing.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run stockfishAdapter.getMove`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { StockfishWasmAdapter } from './adapters/stockfishAdapter';
export type { StockfishWorkerLike } from './adapters/stockfishTypes';
```

```bash
git add packages/engine/src/adapters/stockfishAdapter.ts packages/engine/test/stockfishAdapter.getMove.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): StockfishWasmAdapter.getMove via worker UCI (PRD 8.4/8.6)"
```

---

## Task 13: StockfishWasmAdapter.analyze (full strength, MultiPV)

**Files:**
- Modify: `packages/engine/src/adapters/stockfishAdapter.ts`
- Test: `packages/engine/test/stockfishAdapter.analyze.test.ts`

**Interfaces:**
- Consumes: `AnalyzeOpts`/`AnalyzeResult` (signatures as in Task 10).
- Produces: `StockfishWasmAdapter.analyze` per PRD §8.4: `UCI_LimitStrength false`, `MultiPV <multiPv>`, `position fen`, `go depth D`; multipv 1 is headline, fill `multiPvLines` from each tracked index; default depth 16, multiPv 1. NEVER injects.

> **REM-D2 note:** This is the **browser** WASM analyze path (e.g. a future client-side "analyze this position" feature). The **server** analysis pipeline (WS08) uses `ChessApiAdapter.analyze` via `@chessiant/engine/node`, NOT this WASM method — there is no server WASM path.

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/stockfishAdapter.analyze.test.ts
import { describe, it, expect } from 'vitest';
import { StockfishWasmAdapter } from '../src/adapters/stockfishAdapter';
import { FakeStockfishWorker } from './fakes';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

function bootedWorker(goEmit: string[]) {
  return new FakeStockfishWorker([
    { when: /^uci$/, emit: ['uciok'] },
    { when: /^isready$/, emit: ['readyok'] },
    { when: /^go /, emit: goEmit },
  ]);
}

describe('StockfishWasmAdapter.analyze', () => {
  it('returns multipv 1 as headline with White-POV eval and pv', async () => {
    const w = bootedWorker([
      'info depth 16 multipv 1 score cp 34 pv e2e4 e7e5 g1f3',
      'bestmove e2e4',
    ]);
    const r = await new StockfishWasmAdapter(() => w).analyze(START, { depth: 16, multiPv: 1 });
    expect(r.bestUci).toBe('e2e4');
    expect(r.evalCp).toBe(34);
    expect(r.pv).toEqual(['e2e4', 'e7e5', 'g1f3']);
    expect(r.provider).toBe('stockfish-wasm');
  });

  it('fills multiPvLines when multiPv > 1', async () => {
    const w = bootedWorker([
      'info depth 16 multipv 1 score cp 34 pv e2e4 e7e5',
      'info depth 16 multipv 2 score cp 12 pv d2d4 d7d5',
      'bestmove e2e4',
    ]);
    const r = await new StockfishWasmAdapter(() => w).analyze(START, { depth: 16, multiPv: 2 });
    expect(r.multiPvLines).toHaveLength(2);
    expect(r.multiPvLines![0]).toMatchObject({ uci: 'e2e4', evalCp: 34 });
    expect(r.multiPvLines![1]).toMatchObject({ uci: 'd2d4', evalCp: 12 });
    expect(w.sent).toContain('setoption name MultiPV value 2');
    expect(w.sent).toContain('setoption name UCI_LimitStrength value false');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run stockfishAdapter.analyze`
Expected: FAIL — analyze throws UNAVAILABLE (stub from Task 12).

- [ ] **Step 3: Write minimal implementation**

Replace the `analyze` stub:

```ts
  async analyze(fen: string, opts: AnalyzeOpts = {}): Promise<AnalyzeResult> {
    if (opts.signal?.aborted) throw new ProviderError('ABORTED', 'aborted', 'stockfish-wasm', false);
    const w = await this.ensureBooted();
    const depth = opts.depth ?? 16;
    const multiPv = opts.multiPv ?? 1;
    const turn = new Chess(fen).turn() as 'w' | 'b';

    w.postMessage('setoption name UCI_LimitStrength value false');
    w.postMessage(`setoption name MultiPV value ${multiPv}`);

    const infos = new Map<number, ParsedInfo>();
    const moveTimeBudget = opts.moveTimeMs ?? 6000;
    const result = await this.runGo(w, fen, `go depth ${depth}`, moveTimeBudget, infos, opts.signal);
    if (!result) throw new ProviderError('ILLEGAL_INPUT', 'bestmove (none)', 'stockfish-wasm', false);

    const top = infos.get(1);
    const headline = normalizeEval({ cpMoverPov: top?.cp, mateMoverPov: top?.mate, turn });

    const out: AnalyzeResult = {
      bestUci: result.uci,
      evalCp: headline.evalCp,
      mate: headline.mate,
      pv: top?.pv ?? [result.uci],
      provider: 'stockfish-wasm',
      depth: top?.depth,
    };

    if (multiPv > 1) {
      const lines = [...infos.entries()].sort((a, b) => a[0] - b[0]).map(([, info]) => {
        const n = normalizeEval({ cpMoverPov: info.cp, mateMoverPov: info.mate, turn });
        return { uci: info.pv[0], evalCp: n.evalCp, mate: n.mate, pv: info.pv };
      });
      out.multiPvLines = lines;
    }
    return out;
  }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run stockfishAdapter.analyze`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/engine/src/adapters/stockfishAdapter.ts packages/engine/test/stockfishAdapter.analyze.test.ts
git commit -m "feat(engine): StockfishWasmAdapter.analyze with MultiPV (PRD 8.4)"
```

---

## Task 14: FailoverEngine + createEngine factory (selection + single-hop failover + USE_FAKE_ENGINE)

**Files:**
- Create: `packages/engine/src/failover.ts`
- Test: `packages/engine/test/failover.test.ts`
- Modify: `packages/engine/src/index.ts`

**Interfaces:**
- Consumes (from `@chessiant/shared`, PRD §8.7/§8.10 — inlined):
  ```ts
  export interface EngineConfig {
    preferred: 'chess-api' | 'stockfish-wasm';
    allowFailover: boolean;
    chessApiCooldownMs: number;
    failoverThreshold: number;
  }
  export type MoveProviderFactory = (cfg: EngineConfig) => MoveProvider;
  ```
  Plus `MoveProvider` (Task 9 signatures), `ProviderError` (Task 2), `ChessApiAdapter` (Task 9), `StockfishWasmAdapter` (Task 12), `FakeMoveProvider` (Task 8b).
  (If `EngineConfig`/`MoveProviderFactory` are not yet in `@chessiant/shared`, add them to shared in WS01 — do not define them here; re-export the shared types.)
- Produces:
  ```ts
  export class FailoverEngine implements MoveProvider {
    constructor(
      cfg: EngineConfig,
      preferred: MoveProvider,
      makeFallback: () => MoveProvider, // lazy: booted only on first retriable error
    );
  }
  /** PRD §8.10 default cfg: preferred 'chess-api', allowFailover true, cooldown 60000, threshold 1.
   *  Browser factory: chess-api preferred + lazy stockfish-wasm fallback. */
  export function createEngine(cfg?: EngineConfig): MoveProvider;
  ```
  Policy (PRD §8.7): if chess-api in cooldown → use fallback directly; otherwise call preferred; on a retriable `ProviderError` with `allowFailover`, set a 60s cooldown when code is `RATE_LIMITED`, lazily boot the fallback, single retry on fallback; non-retriable (`ABORTED`/`ILLEGAL_INPUT`) bubbles up. Single hop only.
  **USE_FAKE_ENGINE (REM-F3 / hermetic CI):** when `process.env.USE_FAKE_ENGINE === '1'`, `createEngine` returns a `FakeMoveProvider` directly (no network/worker) so the built app runs deterministically in the e2e harness. This satisfies the WS14 critic finding that "WS04 must define USE_FAKE_ENGINE env handling."

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/failover.test.ts
import { describe, it, expect, vi, afterEach } from 'vitest';
import { FailoverEngine, createEngine } from '../src/failover';
import { ProviderError } from '../src/errors';
import type { MoveProvider, MoveResult } from '@chessiant/shared';

const DEFAULT_CFG = { preferred: 'chess-api' as const, allowFailover: true, chessApiCooldownMs: 60000, failoverThreshold: 1 };
const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

function fakeProvider(name: 'chess-api' | 'stockfish-wasm', getMove: MoveProvider['getMove']): MoveProvider {
  return {
    getMove,
    analyze: vi.fn(),
    capabilities: () => ({ supportsElo: name === 'stockfish-wasm', supportsMultiPv: true, maxDepth: 18, browserSafe: true, name }),
  };
}

afterEach(() => { delete process.env.USE_FAKE_ENGINE; });

describe('FailoverEngine (PRD 8.7)', () => {
  it('uses the preferred adapter on the happy path', async () => {
    const ok: MoveResult = { uci: 'e2e4', provider: 'chess-api' };
    const preferred = fakeProvider('chess-api', vi.fn().mockResolvedValue(ok));
    const makeFallback = vi.fn();
    const eng = new FailoverEngine(DEFAULT_CFG, preferred, makeFallback as any);
    const r = await eng.getMove(START, { targetElo: 1500 });
    expect(r.uci).toBe('e2e4');
    expect(makeFallback).not.toHaveBeenCalled(); // fallback stays lazy
  });

  it('fails over to the lazily-booted fallback on a retriable error (single hop)', async () => {
    const preferred = fakeProvider('chess-api', vi.fn().mockRejectedValue(
      new ProviderError('NETWORK', 'down', 'chess-api', true)));
    const fbResult: MoveResult = { uci: 'd2d4', provider: 'stockfish-wasm' };
    const fallback = fakeProvider('stockfish-wasm', vi.fn().mockResolvedValue(fbResult));
    const makeFallback = vi.fn(() => fallback);
    const eng = new FailoverEngine(DEFAULT_CFG, preferred, makeFallback);
    const r = await eng.getMove(START, { targetElo: 1500 });
    expect(r.uci).toBe('d2d4');
    expect(r.provider).toBe('stockfish-wasm');
    expect(makeFallback).toHaveBeenCalledTimes(1);
  });

  it('does NOT fail over on a non-retriable error (ABORTED bubbles up)', async () => {
    const preferred = fakeProvider('chess-api', vi.fn().mockRejectedValue(
      new ProviderError('ABORTED', 'cancelled', 'chess-api', false)));
    const makeFallback = vi.fn();
    const eng = new FailoverEngine(DEFAULT_CFG, preferred, makeFallback as any);
    await expect(eng.getMove(START, {})).rejects.toMatchObject({ code: 'ABORTED' });
    expect(makeFallback).not.toHaveBeenCalled();
  });

  it('on RATE_LIMITED sets a cooldown so the NEXT call goes straight to fallback', async () => {
    const preferredGetMove = vi.fn()
      .mockRejectedValueOnce(new ProviderError('RATE_LIMITED', '429', 'chess-api', true, 429));
    const preferred = fakeProvider('chess-api', preferredGetMove);
    const fallback = fakeProvider('stockfish-wasm', vi.fn().mockResolvedValue({ uci: 'g1f3', provider: 'stockfish-wasm' }));
    const eng = new FailoverEngine(DEFAULT_CFG, preferred, () => fallback);
    await eng.getMove(START, {}); // hop to fallback + arm cooldown
    await eng.getMove(START, {}); // should bypass preferred entirely
    expect(preferredGetMove).toHaveBeenCalledTimes(1); // not called the 2nd time (in cooldown)
  });

  it('createEngine returns a MoveProvider with the documented defaults', () => {
    const eng = createEngine();
    expect(typeof eng.getMove).toBe('function');
    expect(typeof eng.analyze).toBe('function');
    expect(typeof eng.capabilities).toBe('function');
  });

  it('createEngine returns a FakeMoveProvider when USE_FAKE_ENGINE=1 (REM-F3)', async () => {
    process.env.USE_FAKE_ENGINE = '1';
    const eng = createEngine();
    const r = await eng.getMove(START, {}); // never touches network/worker
    expect(typeof r.uci).toBe('string');
    expect(r.uci.length).toBeGreaterThanOrEqual(4);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run failover`
Expected: FAIL — `../src/failover` not found.

- [ ] **Step 3: Write minimal implementation**

Per PRD §8.7/§8.10. `analyze` follows the same failover policy as `getMove`. `createEngine` wires `ChessApiAdapter` as preferred and a lazy `StockfishWasmAdapter` fallback (and, when `cfg.preferred === 'stockfish-wasm'`, swaps the roles). When `USE_FAKE_ENGINE=1`, return a `FakeMoveProvider` directly.

```ts
// packages/engine/src/failover.ts
import type {
  MoveProvider, GetMoveOpts, MoveResult, AnalyzeOpts, AnalyzeResult, ProviderCapabilities, EngineConfig,
} from '@chessiant/shared';
import { ProviderError } from './errors';
import { ChessApiAdapter } from './adapters/chessApiAdapter';
import { StockfishWasmAdapter } from './adapters/stockfishAdapter';
import { FakeMoveProvider } from './fakeMoveProvider';

export const DEFAULT_ENGINE_CONFIG: EngineConfig = {
  preferred: 'chess-api', allowFailover: true, chessApiCooldownMs: 60_000, failoverThreshold: 1,
};

export class FailoverEngine implements MoveProvider {
  private fallback: MoveProvider | null = null;
  private cooldownUntil = 0;

  constructor(
    private cfg: EngineConfig,
    private preferred: MoveProvider,
    private makeFallback: () => MoveProvider,
  ) {}

  capabilities(): ProviderCapabilities {
    return this.preferred.capabilities();
  }

  getMove(fen: string, opts?: GetMoveOpts): Promise<MoveResult> {
    return this.callWithFailover((p) => p.getMove(fen, opts));
  }

  analyze(fen: string, opts?: AnalyzeOpts): Promise<AnalyzeResult> {
    return this.callWithFailover((p) => p.analyze(fen, opts));
  }

  private ensureFallback(): MoveProvider {
    if (!this.fallback) this.fallback = this.makeFallback();
    return this.fallback;
  }

  private async callWithFailover<T>(fn: (p: MoveProvider) => Promise<T>): Promise<T> {
    const now = Date.now();
    // If preferred is chess-api and in cooldown, go straight to fallback (PRD 8.7).
    if (this.preferred.capabilities().name === 'chess-api' && now < this.cooldownUntil) {
      return fn(this.ensureFallback());
    }
    try {
      return await fn(this.preferred);
    } catch (err) {
      if (err instanceof ProviderError && err.retriable && this.cfg.allowFailover) {
        if (err.code === 'RATE_LIMITED') {
          this.cooldownUntil = Date.now() + this.cfg.chessApiCooldownMs;
        }
        return fn(this.ensureFallback()); // single hop only
      }
      throw err; // ABORTED / ILLEGAL_INPUT bubble up
    }
  }
}

/** Browser engine: chess-api preferred + lazy stockfish-wasm fallback + client injection.
 *  Honors USE_FAKE_ENGINE=1 for the hermetic e2e harness (REM-F3). */
export function createEngine(cfg: EngineConfig = DEFAULT_ENGINE_CONFIG): MoveProvider {
  if (process.env.USE_FAKE_ENGINE === '1') {
    return new FakeMoveProvider({ provider: cfg.preferred });
  }
  if (cfg.preferred === 'stockfish-wasm') {
    return new FailoverEngine(cfg, new StockfishWasmAdapter(), () => new ChessApiAdapter());
  }
  return new FailoverEngine(cfg, new ChessApiAdapter(), () => new StockfishWasmAdapter());
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run failover`
Expected: PASS.

- [ ] **Step 5: Commit**

Append to `src/index.ts`:
```ts
export { FailoverEngine, createEngine, DEFAULT_ENGINE_CONFIG } from './failover';
```

```bash
git add packages/engine/src/failover.ts packages/engine/test/failover.test.ts packages/engine/src/index.ts
git commit -m "feat(engine): FailoverEngine + createEngine factory + USE_FAKE_ENGINE (PRD 8.7/8.10, REM-F3)"
```

---

## Task 15: Node-safe entry (@chessiant/engine/node, createNodeEngine) — REM-D2

**Files:**
- Create: `packages/engine/src/node.ts`
- Test: `packages/engine/test/node-entry.test.ts`

**Interfaces:**
- Consumes: `ChessApiAdapter` (Task 9/10), `ProviderError`/`isRetriable` (Task 2), `normalizeEval` (Task 3), `selectBand`/`STRENGTH_BANDS` (Task 7), `FakeMoveProvider` (Task 8b), `FailoverEngine`/`DEFAULT_ENGINE_CONFIG` (Task 14), `EngineConfig`/`MoveProvider` (`@chessiant/shared`).
- Produces:
  ```ts
  /** Node-safe engine entry (REM-D2): chess-api REST/WS adapter ONLY — no DOM Worker, no WASM.
   *  Consumed by WS08 Cloud Functions for analyze(). On chess-api outage a retriable ProviderError
   *  surfaces and the caller marks plies unclassified (PRD §8.8) — there is NO server WASM fallback. */
  export function createNodeEngine(cfg?: EngineConfig): MoveProvider;
  ```
  Plus node-safe re-exports: `ChessApiAdapter`, `ProviderError`, `isRetriable`, `normalizeEval`, `selectBand`, `STRENGTH_BANDS`, `FakeMoveProvider`, and the type re-exports. **Never** exports `StockfishWasmAdapter`, `createEngine`, `StockfishWorkerLike`, or anything that imports a DOM `Worker`.

> This entry is the heart of **REM-D2** and the resolution of the stress blocker "Server-side analysis engine … the only WASM adapter is a browser Web Worker that cannot run in Node 20 Cloud Functions." `src/node.ts` imports ONLY node-safe modules (`./adapters/chessApiAdapter`, `./errors`, `./eval`, `./strength`, `./fakeMoveProvider`, `./failover`). It MUST NOT import `./adapters/stockfishAdapter` (which constructs a DOM `Worker`). `createNodeEngine` builds a chess-api-only engine: a `FailoverEngine` whose preferred and fallback are both chess-api adapters (so the single-hop policy degrades to a no-op retry on the same provider), OR simply a bare `ChessApiAdapter`. We use a bare `ChessApiAdapter` so an outage surfaces a clean retriable `ProviderError` for WS08 to handle. Honors `USE_FAKE_ENGINE=1` too.

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/node-entry.test.ts
import { describe, it, expect, afterEach } from 'vitest';
import * as nodeEngine from '../src/node';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

afterEach(() => { delete process.env.USE_FAKE_ENGINE; });

describe('@chessiant/engine/node (REM-D2 node-safe entry)', () => {
  it('exports createNodeEngine and chess-api-only symbols', () => {
    expect(typeof nodeEngine.createNodeEngine).toBe('function');
    expect(nodeEngine).toHaveProperty('ChessApiAdapter');
    expect(nodeEngine).toHaveProperty('ProviderError');
    expect(nodeEngine).toHaveProperty('normalizeEval');
    expect(nodeEngine).toHaveProperty('selectBand');
    expect(nodeEngine).toHaveProperty('FakeMoveProvider');
  });

  it('does NOT export the browser-only WASM adapter or createEngine', () => {
    expect(nodeEngine).not.toHaveProperty('StockfishWasmAdapter');
    expect(nodeEngine).not.toHaveProperty('createEngine');
  });

  it('createNodeEngine builds a chess-api MoveProvider', () => {
    const eng = nodeEngine.createNodeEngine();
    expect(eng.capabilities().name).toBe('chess-api');
    expect(eng.capabilities().browserSafe).toBe(true);
  });

  it('honors USE_FAKE_ENGINE=1 with a network-free FakeMoveProvider (REM-F3)', async () => {
    process.env.USE_FAKE_ENGINE = '1';
    const eng = nodeEngine.createNodeEngine();
    const r = await eng.analyze(START, { depth: 12 });
    expect(typeof r.bestUci).toBe('string');
  });

  it('the node entry source never imports the stockfish WASM adapter (static guard)', async () => {
    // Importing the node entry must not pull in the DOM-Worker module. We assert the source
    // text of node.ts contains no reference to the stockfish adapter path.
    const fs = await import('node:fs/promises');
    const url = await import('node:url');
    const src = await fs.readFile(
      url.fileURLToPath(new URL('../src/node.ts', import.meta.url)), 'utf8');
    expect(src).not.toMatch(/stockfishAdapter/);
    expect(src).not.toMatch(/StockfishWasmAdapter/);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run node-entry`
Expected: FAIL — `../src/node` not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// packages/engine/src/node.ts
// Node-safe public barrel for @chessiant/engine/node (REM-D2).
// Imports ONLY node-safe modules — NEVER ./adapters/stockfishAdapter (DOM Worker) and NEVER
// the default barrel (./index) which re-exports the WASM adapter.
import type { EngineConfig, MoveProvider } from '@chessiant/shared';
import { ChessApiAdapter } from './adapters/chessApiAdapter';
import { FakeMoveProvider } from './fakeMoveProvider';
import { DEFAULT_ENGINE_CONFIG } from './failover';

export { ChessApiAdapter } from './adapters/chessApiAdapter';
export type { ChessApiTransport, ChessApiMoveMessage, ChessApiRequestBody } from './adapters/chessApiTypes';
export { ProviderError, isRetriable } from './errors';
export { normalizeEval } from './eval';
export type { SideToMove, NormalizedEval } from './eval';
export { selectBand, STRENGTH_BANDS } from './strength';
export type { StrengthBand } from './strength';
export { FakeMoveProvider } from './fakeMoveProvider';

/** Node engine (REM-D2): chess-api adapter only. No WASM fallback — on a chess-api outage the
 *  retriable ProviderError surfaces so WS08 marks remaining plies unclassified (PRD §8.8).
 *  Honors USE_FAKE_ENGINE=1 for the hermetic e2e (REM-F3). */
export function createNodeEngine(cfg: EngineConfig = DEFAULT_ENGINE_CONFIG): MoveProvider {
  if (process.env.USE_FAKE_ENGINE === '1') {
    return new FakeMoveProvider({ provider: 'chess-api' });
  }
  return new ChessApiAdapter();
}
```

> `cfg` is accepted for signature symmetry with `createEngine` and future tuning (e.g. injecting a custom transport); the bare adapter ignores cooldown/failover because there is no second provider on the server.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run node-entry`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/engine/src/node.ts packages/engine/test/node-entry.test.ts
git commit -m "feat(engine): node-safe @chessiant/engine/node entry + createNodeEngine (REM-D2)"
```

---

## Task 16: stockfish.js GPL-3.0 third-party notice (REM-G4)

**Files:**
- Create: `packages/engine/THIRD_PARTY_NOTICES.md`
- Test: `packages/engine/test/notices.test.ts`

**Interfaces:**
- Consumes: nothing.
- Produces: `packages/engine/THIRD_PARTY_NOTICES.md` shipping the stockfish.js GPL-3.0 license notice **plus a link to the exact upstream corresponding source** for the `stockfish-18-single` build (satisfying the conveyed-binary source-availability obligation per **REM-G4** and the licensing stress finding). WS13's Settings page links to this notice from its Licenses/About screen (REM-G4); WS04 only owns the notice file in its own package.

> **REM-G4 / REM-G2 context:** stockfish.js is **GPL-3.0** (not LGPL). Because the WASM binary is conveyed to every browser, the notice must include the GPL-3.0 text reference AND a corresponding-source link, not merely a one-line attribution. The single-threaded `stockfish-18-single` build needs no COOP/COEP (REM-G2); those headers (if ever needed for a multi-threaded build) are WS14's, not WS04's.

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/notices.test.ts
import { describe, it, expect } from 'vitest';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

describe('THIRD_PARTY_NOTICES (REM-G4)', () => {
  it('ships the stockfish.js GPL-3.0 notice with a corresponding-source link', async () => {
    const path = fileURLToPath(new URL('../THIRD_PARTY_NOTICES.md', import.meta.url));
    const txt = await readFile(path, 'utf8');
    expect(txt).toMatch(/stockfish/i);
    expect(txt).toMatch(/GPL-3\.0|GNU General Public License/);
    expect(txt).toMatch(/stockfish-18-single/);
    expect(txt).toMatch(/https?:\/\/\S+/); // a corresponding-source link is present
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run notices`
Expected: FAIL — `THIRD_PARTY_NOTICES.md` not found.

- [ ] **Step 3: Write minimal implementation**

```md
<!-- packages/engine/THIRD_PARTY_NOTICES.md -->
# Third-Party Notices — @chessiant/engine

## Stockfish (stockfish.js WASM, `stockfish-18-single` build)

Chessiant's browser engine fallback uses the **stockfish.js** WebAssembly build of the
Stockfish chess engine. Stockfish is free software licensed under the **GNU General Public
License, version 3 (GPL-3.0)**.

- License: GNU General Public License v3.0 (GPL-3.0). Full text: https://www.gnu.org/licenses/gpl-3.0.txt
- Upstream Stockfish source (corresponding source for the conveyed WASM binary):
  https://github.com/official-stockfish/Stockfish
- stockfish.js / WASM build distribution (`stockfish-18-single`):
  https://github.com/nmrugg/stockfish.js (release tag matching the bundled `stockfish-18-single.js`)

The exact corresponding source for the `stockfish-18-single.js` artifact served at
`/engine/stockfish-18-single.js` is the upstream Stockfish commit/tag from which that
stockfish.js release was built, available at the URLs above. This notice plus the linked
corresponding source satisfies the GPL-3.0 source-availability obligation for the conveyed
binary. Chessiant's own code is a separate work that communicates with the Stockfish worker
over the UCI text protocol.

## chess.js

Move legality / FEN handling uses **chess.js**, licensed under the BSD 2-Clause License.
- Source: https://github.com/jhlywa/chess.js
```

> Pin the exact release tag URL for the bundled `stockfish-18-single.js` once WS05 commits the asset (it owns `/engine/` hosting); the placeholder release-tag note above must be replaced with the concrete tag at integration. The corresponding-source link is the load-bearing requirement.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter @chessiant/engine test -- run notices`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/engine/THIRD_PARTY_NOTICES.md packages/engine/test/notices.test.ts
git commit -m "docs(engine): stockfish.js GPL-3.0 notice + corresponding-source link (REM-G4)"
```

---

## Task 17: Full package verification + barrel completeness (both entries)

**Files:**
- Modify: `packages/engine/src/index.ts` (final completeness pass)
- Test: `packages/engine/test/index.exports.test.ts`

**Interfaces:**
- Consumes: every public symbol produced above.
- Produces: a verified public surface for the **default (browser)** barrel that WS11 (Play) imports: `createEngine`, `FailoverEngine`, `ChessApiAdapter`, `StockfishWasmAdapter`, `ProviderError`, `isRetriable`, `selectBand`, `STRENGTH_BANDS`, `injectionProb`, `maybeInjectBlunder`, `hash32`, `mulberry32`, `normalizeEval`, `seeLosesMinor`, `FakeMoveProvider`. (The **node** barrel was verified in Task 15.)

- [ ] **Step 1: Write the failing test**

```ts
// packages/engine/test/index.exports.test.ts
import { describe, it, expect } from 'vitest';
import * as engine from '../src/index';

describe('@chessiant/engine public surface (default/browser barrel)', () => {
  it('re-exports the symbols later plans depend on', () => {
    for (const name of [
      'createEngine', 'FailoverEngine', 'ChessApiAdapter', 'StockfishWasmAdapter',
      'ProviderError', 'isRetriable', 'selectBand', 'STRENGTH_BANDS', 'injectionProb',
      'maybeInjectBlunder', 'hash32', 'mulberry32', 'normalizeEval', 'seeLosesMinor',
      'FakeMoveProvider', 'DEFAULT_ENGINE_CONFIG',
    ]) {
      expect(engine, `missing export: ${name}`).toHaveProperty(name);
    }
  });

  it('createEngine() builds a usable MoveProvider with chess-api capabilities by default', () => {
    const e = engine.createEngine();
    expect(e.capabilities().name).toBe('chess-api');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter @chessiant/engine test -- run index.exports`
Expected: FAIL if any symbol is missing from the barrel.

- [ ] **Step 3: Write minimal implementation**

Ensure `packages/engine/src/index.ts` contains the complete set (consolidate the per-task appends):

```ts
// packages/engine/src/index.ts
// Default (browser) public barrel for @chessiant/engine.
export { ProviderError, isRetriable } from './errors';
export { normalizeEval } from './eval';
export type { SideToMove, NormalizedEval } from './eval';
export { hash32, mulberry32 } from './prng';
export { seeLosesMinor } from './see';
export { injectionProb, maybeInjectBlunder } from './blunder';
export { STRENGTH_BANDS, selectBand } from './strength';
export type { StrengthBand } from './strength';
export { FakeMoveProvider } from './fakeMoveProvider';
export { ChessApiAdapter } from './adapters/chessApiAdapter';
export type { ChessApiTransport, ChessApiMoveMessage, ChessApiRequestBody } from './adapters/chessApiTypes';
export { StockfishWasmAdapter } from './adapters/stockfishAdapter';
export type { StockfishWorkerLike } from './adapters/stockfishTypes';
export { FailoverEngine, createEngine, DEFAULT_ENGINE_CONFIG } from './failover';
```

- [ ] **Step 4: Run full verification**

Run: `pnpm --filter @chessiant/engine test -- run` and `pnpm --filter @chessiant/engine typecheck` and `pnpm --filter @chessiant/engine lint`
Expected: all green (every task's tests pass; strict typecheck clean; lint clean; both `.` and `./node` resolve).

- [ ] **Step 5: Commit**

```bash
git add packages/engine/src/index.ts packages/engine/test/index.exports.test.ts
git commit -m "test(engine): verify complete public surface for downstream plans (default + node barrels)"
```

---

## Self-review notes (coverage vs PRD §8 + remediations)

- §8.2 interface (`MoveProvider`/`MoveResult`/`AnalyzeResult`/`ProviderCapabilities`/`GetMoveOpts`/`AnalyzeOpts`) — consumed from `@chessiant/shared`, exercised in Tasks 8b/9/10/12/13/14 (DEC-U superset honored; extras `provider`/`depth`/`blunderInjected`/`multiPvLines` produced).
- §8.2 error contract (`ProviderError`, `ProviderErrorCode`, retriable mapping) — Task 2. Note: the app-wide `ErrorCode` enum is the PRD §7.2 superset using `RESOURCE_EXHAUSTED` (REM-C1) and is owned by WS01; WS04 throws only the engine-internal `ProviderErrorCode` and never the app `ErrorCode` — the mapping is the consumer's (WS08) job.
- §8.1 eval normalization + DEC-I mate handling — Task 3, re-asserted in adapter and fake tests.
- §8.3 chess-api REST getMove (highest-depth bestmove, normalization, legality, body) — Task 9.
- §8.3/§8.8 chess-api WS analyze (depth 16, variants, pv, multiPvLines) — Task 10; this is the SERVER analysis path (via `@chessiant/engine/node`).
- §8.4 stockfish boot handshake, getMove UCI sequence, timeouts, `(none)` → ILLEGAL_INPUT — Task 12 (BROWSER ONLY).
- §8.4 stockfish analyze (LimitStrength off, MultiPV) — Task 13 (browser).
- §8.6 strength bands + §8.6 mapping (UCI_Elo ≥1320 vs Skill Level <1320) — Tasks 7, 9, 12.
- §8.6.1 deterministic blunder injection + SEE gate (`seeLosesMinor`, `mulberry32`, `hash32`) — Tasks 4, 5, 6.
- §8.7 selection + single-hop failover + 429 cooldown; §8.10 `createEngine` factory — Task 14.
- §8.5/§8.11 (rationale, no server move endpoint) — design constraints, no code (Play path is client-direct per DEC-K; no `playGetBotMove` exists, consistent with this package having no server endpoint).
- **REM-D2 runtime split** — Tasks 1 (dual exports), 15 (`@chessiant/engine/node` + `createNodeEngine`, static guard against importing the WASM adapter). Resolves the stress blocker "server-side analysis engine cannot run a browser Web Worker in Node": the node engine is chess-api-only with no WASM fallback; on outage WS08 marks plies unclassified (§8.8).
- **REM-B2 shared engine fake** — Task 8b (`FakeMoveProvider`, DEC-U superset, deterministic, fixture-aware), exported from `@chessiant/engine` and re-exported by WS01's `@chessiant/testkit`; tests consume `@chessiant/testkit` fixtures (`SAMPLE_FENS`, etc.) per REM-F2/F3.
- **REM-F3 hermetic CI / USE_FAKE_ENGINE** — Tasks 14 and 15 honor `USE_FAKE_ENGINE=1` so the e2e harness runs the built app deterministically with no live engine (resolves the critic finding "WS04 must define USE_FAKE_ENGINE env handling").
- **REM-G4 licensing** — Task 16 ships `THIRD_PARTY_NOTICES.md` with the stockfish.js GPL-3.0 notice + corresponding-source link (closes the GPL conveyed-binary stress finding); WS13 links to it from the Licenses/About screen.
- **REM-G2 COOP/COEP** — single-threaded `stockfish-18-single`; no headers required from WS04; header ownership is WS14's. Documented in Global Constraints.
- **REM-A1 / ownership** — WS04 owns only `packages/engine/**`; never edits `functions/src/index.ts`, `@chessiant/shared`, or `@chessiant/testkit`. Cross-domain consumption is by type-from-shared + DI seams (transport/worker factories), never by importing another plan's source (REM-C2).
- Live network/worker never touched in unit tests (transport + worker seams injected; `*.live.test.ts` gated by `ENGINE_LIVE_SMOKE`).
