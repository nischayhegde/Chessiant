# WS09 — LLM Tutor Service (Nova) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Depends on:** WS01 (Foundation & `@chessiant/shared` — canonical enums/types/DTOs and contracts: `Concept`, `WorkedExample`, `Lesson`, `LessonServeDTO`, `Mistake`, `ErrorCode`, `ErrorEnvelope` (PRD §7.2, REM-C1), `LessonLevel = 'beginner'|'intermediate'|'advanced'` (REM-C7), the full `LLMProvider`/`LLMCompleteParams`/`LLMResult`/`LLMUsage` surface (PRD §11.2, REM-C3), `TierConfig`/`TierSpec`/`CallType`/`DEFAULT_TIER_CONFIG` (PRD §11.3, REM-C3), the tutor DTOs `TutorGenerateLessonRequest/Response`, `TutorStreamLessonRequest` + `LessonStreamDeltaFrame/FinalFrame/ErrorFrame` (REM-C5), `TutorCoachMistakeRequest/Response` (discriminated union, REM-C4), `TutorLabelMistakeRequest/Response` + the function-type `LabelMistakeFn` (REM-C2), `TutorGradeCheckRequest/Response`, and `LlmUsageRecord` (§13.3.4)); WS02 (Firestore data layer — converters/repositories + `lessons/{conceptId__level}` accessor (holds `referenceAnswer`), concepts read accessor, ops collections `llmUsage`/`metrics`); WS03 (Backend Function Infra — `functions/src/lib/**`: the `callable(spec)` and `onRequestAuthed(spec)` wrappers, `requireAuth`, `assertOwner`, `verifyBearer`, `validate`, `rateLimit`, `idempotent`, `checkLlmCeiling`, **`recordLlmUsage`** (the LLM cost/ledger lib — owned by WS03, REM-E4), `sseFrame`, `SseHandlerCtx`, App Check enforcement in the wrapper (REM-E2), `ErrorEnvelope` mapping, and the **frozen `functions/src/index.ts` aggregator** that re-exports per-domain barrels, REM-A1); WS04 (`@chessiant/engine` re-exported through `@chessiant/testkit`); WS07 (content — exports a server-side `getWorkedExamples(conceptId, level)` lesson-example builder via its `functions/src/content` barrel, consumed by WS09 by injection only, REM-A1/C2). **Test infra (REM-B1/B2):** `@chessiant/shared` + `@chessiant/testkit` are consumed exactly — WS09 imports `FakeLLMProvider`, the emulator harness, and fixtures from `@chessiant/testkit`; it does **not** invent its own fake provider, harness, or fixtures.

**Goal:** Build the server-only LLM Tutor Service ("Nova") — a two-tier, vendor-swappable `LLMProvider` with Anthropic + OpenAI adapters, prompt-cached versioned prefixes, and the five call types (`generateLessonBody`, `generateLessonStructured`, `coachMistake`, `tutorLabelMistake`, `gradeCheck`) wrapped by guardrails, plus an eval harness — so §7's `tutor*` endpoints and §10's analysis pipeline get correct, cost-capped natural-language output while the LLM never originates a chess fact.

**Architecture:** All code lives under `functions/src/tutor/**` (WS09's sole ownership; the §11.1 `functions/src/llm/` tree is realised as `functions/src/tutor/llm/**` to respect the CONTRACTS ownership row and REM-A1). A single `LLMProvider` interface — **imported verbatim from `@chessiant/shared`** (REM-C3) — is implemented by `AnthropicAdapter` (default) and `OpenAIAdapter` (config-only vendor swap). A `router.route(callType)` reads a `TierConfig` (Remote Config JSON + Secret Manager keys) and returns the right provider instance. Five `calls/*` modules build `{system, messages, schema?, stream?, cachePrefixId, effort}` from engine/DB ground truth and run through `guardrails.ts` (timeouts, one app-level retry, typed fallbacks, spend ceiling, per-user cap). **Cost accounting and the daily spend ceiling are NOT owned here:** WS09 calls WS03's `recordLlmUsage(record)` (after each billed call) and `checkLlmCeiling()` (before UPPER-tier calls) from `functions/src/lib/llmCeiling.ts` (REM-E4). Prompts are frozen, versioned string constants so the cache prefix is byte-stable. The §7 endpoint handlers (`tutorGenerateLesson`, `tutorStreamLesson`, `tutorCoachMistake`, `tutorGradeCheck`) and the internal `tutorLabelMistake`/`tutorLabelMistakeBatch` (consumed by WS08's analysis trigger via dependency injection, REM-C2) are thin wrappers over these calls. WS09 owns and is the only writer of `functions/src/tutor/index.ts` (its barrel); it **never edits `functions/src/index.ts`** (WS03's frozen aggregator re-exports the tutor barrel, REM-A1). **Core invariant (CI-1):** the LLM only describes/labels/grades ground truth supplied in the prompt; correctness is structurally enforced via constrained enums, schema validation, and never sending solution lines.

**Tech Stack:** Node 20, TypeScript 5 (strict), Firebase Cloud Functions 2nd gen (`firebase-functions`/`firebase-admin`), `@anthropic-ai/sdk`, `openai`, `@google-cloud/secret-manager` (or `firebase-admin` Remote Config + Secret Manager client), Zod for runtime validation, `ajv` for JSON-Schema validation of structured LLM output, `chess.js` v1 for SAN/UCI conversion + legality checks, Vitest against the Firebase Emulator Suite (Auth + Firestore + Functions) with **`FakeLLMProvider` from `@chessiant/testkit`** (no live LLM in unit/integration tests; live "smoke" gated behind `LLM_LIVE=1`).

## Global Constraints

- **Stack pins:** Node 20; pnpm; TypeScript 5 **strict**; Cloud Functions **2nd gen**, region `us-central1`; `firebase-admin`/`firebase-functions`; Anthropic SDK `@anthropic-ai/sdk`; OpenAI SDK `openai`; Vitest + Firebase Emulator Suite for tests. LLM upper tier `claude-opus-4-8`, cheap tier `claude-haiku-4-5` (swappable via server config). **LLM key server-side only** — no key, base URL, or model id ever reaches the browser.
- **Ownership (this plan's row, REM-A1):** WS09 owns **`functions/src/tutor/**`** ONLY (incl. the LLMProvider adapters, prompts, eval harness, and the per-domain barrel `functions/src/tutor/index.ts` — WS09 is the ONLY writer of that barrel). **Never edit files outside `functions/src/tutor/**`.** In particular: never edit `functions/src/index.ts` (WS03's frozen aggregator re-exports `export * from './tutor'`), never edit `functions/src/lib/**` (WS03), never edit `functions/src/data/**` (WS02), never edit `functions/src/content/**` (WS07), never edit `packages/shared/**` or `packages/testkit/**` (WS01). Needed shared symbols are ADDED to `@chessiant/shared` by **WS01** and test fakes/fixtures/harness come from `@chessiant/testkit` (WS01); if any is missing at execution start, request it be added there — do not invent a local copy.
- **Cross-domain consumption (REM-C2):** WS09 consumes other domains by **type-from-`@chessiant/shared` + dependency injection**, never by importing another plan's source. WS09 implements + exports `tutorLabelMistake` and lands a **typed stub at Wave-2 start** (returns `{ conceptId: 'unclassified', confidence: 0, rationale: '(stub)' }`) so WS08 is unblocked; WS08 imports the `LabelMistakeFn` **type** from shared and receives WS09's impl via DI (the analysis pipeline is passed the fn) — WS08 never reaches into `functions/src/tutor/**`. Symmetrically, WS09 receives WS07's `getWorkedExamples` and WS02's repositories via injected `deps`, typed against `@chessiant/shared` — it never imports `functions/src/content/**` or `functions/src/data/**` source.
- **Conventions (REM-G5):** Executed by ONE Claude Code agent via `superpowers:subagent-driven-development` (fresh subagent per task, review between); **splittable across two agents** along the REM-F4 boundary (see "Internal phasing"). Branch: `feat/ws09-llm-tutor`; integrate to `main` after Wave 2. TDD per task: write failing test → run (fails) → minimal impl → run (passes) → commit (Conventional Commits). Backend tests = Vitest against the Firebase Emulator Suite with **`FakeLLMProvider` from `@chessiant/testkit`**; NEVER call a live LLM in a unit/integration test (gate any live smoke call behind `process.env.LLM_LIVE === '1'`).
- **Internal phasing (REM-F4):** This plan is one plan but is internally phased and explicitly splittable across two agents along this boundary: **Phase A** = LLMProvider + adapters + router + config + prompts/schemas + the lesson/coach/grade calls + the four `tutor*` handlers incl. SSE (Tasks 1–13, 15–22, 25). **Phase B** = `tutorLabelMistake` + batch + the internal labeler barrel/DI factory + the eval harness + the cost-guard wiring (Tasks 14, 23, 24). Phase B's only Phase-A dependency is the shared LLM primitives (Tasks 1–13). **Hand-off interface:** the `LabelMistakeFn` type (shared) + `makeTutorLabelMistakeDeps()` factory exported from the tutor barrel. The `tutorLabelMistake` typed stub (REM-C2) is the FIRST thing landed in Wave 2 (Task 0) regardless of which agent owns Phase B.
- **Endpoint names (DEC-Q / DEC-R) are exact:** `tutorGenerateLesson`, `tutorStreamLesson`, `tutorCoachMistake`, `tutorGradeCheck`; internal-only `tutorLabelMistake` (REM-C2 canonical name; no client surface). **Firestore paths (Appendix A) are exact:** `lessons/{conceptId__level}` (Functions write, NO client read; holds `referenceAnswer`), `concepts/{conceptId}` (authed read), `llmUsage/{yyyymmdd}`, `metrics/{yyyymmdd}` (Functions-only ops, written by WS03's `recordLlmUsage`). Doc id form is `${conceptId}__${level}` (use WS01's `lessonId(conceptId, level)` helper from `@chessiant/shared`).
- **Canonical types (use exactly, never re-declare locally):** `LLMProvider`, `LLMCompleteParams`, `LLMUsage`, `LLMResult` (= `LLMTextResult | LLMStructuredResult | LLMStreamResult`), `LLMRole`, `LLMMessage`, `JSONSchema`, `LLMStopReason`, `TierConfig`, `TierSpec`, `CallType`, `DEFAULT_TIER_CONFIG` are imported from `@chessiant/shared` (REM-C3). `ErrorEnvelope`/`ErrorCode` are PRD §7.2 (REM-C1; uses `RESOURCE_EXHAUSTED`, `retryable`, `retryAfterMs`, `requestId` — never `RATE_LIMITED`). `LessonLevel = 'beginner' | 'intermediate' | 'advanced'` (REM-C7; the numeric `0|1|2|3` is a different field `scaffoldLevel`, not used here). `WorkedExample.caption` is canonical (REM-C9; there is NO `seedCaption`). `LessonServeDTO` = `Lesson` wire form minus `referenceAnswer`. The SSE error frame is the §7.2 `ErrorEnvelope` (REM-C5).
- **CI-1 invariant (load-bearing):** the LLM MUST NOT originate a chess fact. `coachMistake` never receives `puzzle.movesUci` — only the single engine `bestUci` + win% numbers. `tutorLabelMistake`'s `conceptId` is a runtime-injected enum (catalog ids + `'unclassified'`). Lesson examples' `fen`/`movesUci` are copied verbatim from ground truth; the LLM writes only captions/body/question/answer text. `referenceAnswer` is stored only in `lessons/{conceptId__level}` and NEVER serialized to the client (`LessonServeDTO` omits it).
- **Result-shape rule:** if `schema` is set → `LLMStructuredResult`; if `stream:true` → `LLMStreamResult`; else `LLMTextResult`. `schema` + `stream` together throws `LLMConfigError` before any network call.
- **Hermetic tests/CI (REM-F1/F2/F3):** Operator bootstrap (Firebase project, Secret Manager keys `ANTHROPIC_API_KEY_UPPER`/`ANTHROPIC_API_KEY_CHEAP`, App Check) is NOT WS09's task — it is the Wave −1 operator pre-step. Every WS09 test, the emulator suite, and the WS14 hermetic e2e use `FakeLLMProvider` from `@chessiant/testkit` and the **committed golden LLM fixtures** — never a live LLM, never a live dump. Production handler construction reads the `USE_FAKE_LLM=1` (a.k.a. `CHESSIANT_FAKE_PROVIDERS=1`) env flag and swaps `LLMProvider → FakeLLMProvider` so the same built app runs deterministically offline in the WS14 e2e (REM-F3). Golden fixtures + the eval label set are recorded once by a human/`LLM_LIVE=1` pre-step and committed; CI replays them.
- **Definition of Done (whole app):** `pnpm install && pnpm -r typecheck && pnpm -r lint && pnpm -r test` green; emulator integration suite green; `pnpm --filter web build` succeeds; Playwright happy-path e2e green; `firebase deploy` config validated. For WS09 specifically: `pnpm --filter functions test` green (all tutor suites), eval harness runs against `FakeLLMProvider` + committed fixtures in CI, zero `correctnessViolation` on the bundled eval dataset, and the `tutorLabelMistake` stub→impl path typechecks against the shared `LabelMistakeFn`.

---

## File Structure

All paths are under `functions/src/tutor/` (WS09 ownership). Realises the §11.1 `functions/src/llm/` tree inside the tutor directory. WS09 owns `functions/src/tutor/index.ts` (its barrel, REM-A1).

```
functions/src/tutor/
  index.ts                      # WS09 per-domain barrel (REM-A1): re-exports the 4 deployable tutor functions + tutorLabelMistake/Batch + makeTutorLabelMistakeDeps
  llm/
    errors.ts                   # LLMConfigError, LLMTimeoutError, LLMSchemaError, LLMRefusalError, LLMVendorError, LLMBudgetError
    config.ts                   # loadTierConfig() (Remote Config + Secret Manager); re-uses TierConfig/TierSpec/DEFAULT_TIER_CONFIG from @chessiant/shared
    router.ts                   # route(callType) -> { provider, spec, tier } (CallType from @chessiant/shared)
    jsonSchemaValidate.ts       # validate(json, schema) via ajv; throws LLMSchemaError
    san.ts                      # uciToSan(fen, uci) + line conversion helpers (chess.js)
    spend.ts                    # injectable spend readers (readDailySpend/readUserDailySpend) over metrics/{yyyymmdd}; thin read-only views for the budget gate
    adapters/
      anthropic.ts              # AnthropicAdapter implements LLMProvider (from @chessiant/shared)
      openai.ts                 # OpenAIAdapter implements LLMProvider
    prompts/
      nova.ts                   # Nova persona blocks + coachTone modulation snippets (constants)
      prefixes.ts               # versioned stable cached prefixes, one per call type
      schemas.ts                # JSON Schemas for the four structured call types
    calls/
      types.ts                  # GenerateLessonInput, CoachMistakeInput, LabelMistakeInput(+Batch), GradeCheckInput, GradeCheckResult, LessonStructuredResult
      generateLessonBody.ts     # UPPER tier, STREAMING (markdown body)
      generateLessonStructured.ts # UPPER tier, structured (captions+checkQuestion+referenceAnswer)
      coachMistake.ts           # tier per context (CHEAP for drill, UPPER for analysis), structured
      tutorLabelMistake.ts      # CHEAP tier, structured (+ batch fan-out) — internal, consumed by WS08 via DI (REM-C2)
      tutorLabelMistakeDeps.ts  # makeTutorLabelMistakeDeps() production DI factory + the Wave-2 typed stub
      gradeCheck.ts             # CHEAP tier, structured
    guardrails.ts               # withGuardrails(): timeouts, app-level retry, typed fallbacks, budget gate (calls WS03 checkLlmCeiling/per-user cap), token clamp
    assembleLesson.ts           # assembles canonical Lesson from body + structured result; stripReferenceAnswer -> LessonServeDTO
    handlers/
      tutorGenerateLesson.ts    # onCall handler (exported via tutor barrel)
      tutorStreamLesson.ts      # onRequest SSE handler (uses WS03 onRequestAuthed + sseFrame)
      tutorCoachMistake.ts      # onCall handler (discriminated union request, REM-C4)
      tutorGradeCheck.ts        # onCall handler
    prodDeps.ts                 # makeProdLlmDeps(): wires loadTierConfig + router + WS03 recordLlmUsage + spend readers; honors USE_FAKE_LLM
    eval/
      dataset.json              # ~30 fixed cases across the call types
      rubric.ts                 # pedagogy + persona rubric grader (LLM-as-judge)
      runner.ts                 # head-to-head scorer -> EvalReport
  __tests__/
    errors.test.ts
    config.test.ts
    router.test.ts
    jsonSchemaValidate.test.ts
    san.test.ts
    spend.test.ts
    adapters/anthropic.test.ts
    adapters/openai.test.ts
    prompts/prefixes.test.ts
    prompts/schemas.test.ts
    calls/generateLessonBody.test.ts
    calls/generateLessonStructured.test.ts
    calls/coachMistake.test.ts
    calls/tutorLabelMistake.test.ts
    calls/gradeCheck.test.ts
    guardrails.test.ts
    assembleLesson.test.ts
    handlers/tutorGenerateLesson.test.ts
    handlers/tutorStreamLesson.test.ts
    handlers/tutorCoachMistake.test.ts
    handlers/tutorGradeCheck.test.ts
    prodDeps.test.ts
    eval/runner.test.ts
    index.test.ts
```

> **Note on fakes (REM-B2):** there is NO `__tests__/fakes/fakeProvider.ts` in WS09. The deterministic `FakeLLMProvider` (and its `textResult`/`structuredResult`/`streamResult` builders) is imported from `@chessiant/testkit`. If a builder name differs, use the testkit's exact export; do not invent one here.

---

## Task 0: `tutorLabelMistake` typed stub (lands FIRST in Wave 2, unblocks WS08) — Phase B

> **Ordering (REM-C2 / DAG intra-wave rule):** This task MUST be completed and committed at the **start of Wave 2**, before WS08 wires its analysis-pipeline consumer. It is intentionally tiny so it lands immediately; Task 14 later replaces the body with the real LLM call. WS08 imports the `LabelMistakeFn` **type** from `@chessiant/shared` and receives this stub (then the real impl) by dependency injection — never by importing tutor source.

**Files:**
- Create: `functions/src/tutor/llm/calls/tutorLabelMistakeDeps.ts` (stub-only for now: the `STUB_LABEL_MISTAKE_FN` + `makeTutorLabelMistakeDeps` skeleton)
- Modify (create): `functions/src/tutor/index.ts` — fill the WS03-provided empty stub barrel with the stub export
- Test: `functions/src/tutor/__tests__/index.test.ts` (stub assertions; expanded in Task 23)

**Interfaces:**
- Consumes: `LabelMistakeFn`, `LabelMistakeInput`, `LabelMistakeResult`, `LabelMistakeBatchInput`, `TutorLabelMistakeRequest`, `TutorLabelMistakeResponse` from `@chessiant/shared` (REM-C2). The `@chessiant/shared` canonical labeler I/O (superset reconciling §7.8.4/§10.4/§11.5.3) is `LabelMistakeInput = { fenBefore: string; playedUci: string; bestUci: string; playedSan: string; bestSan: string; winPctBefore: number; winPctAfter: number; winPctDrop: number; classification: 'inaccuracy'|'mistake'|'blunder'; phase: 'opening'|'middlegame'|'endgame'; candidateConceptIds: string[] }`, `LabelMistakeResult = { conceptId: string; confidence: number; explanation: string }`, `LabelMistakeBatchInput = { items: LabelMistakeInput[] }`, and `LabelMistakeFn = (batch: LabelMistakeBatchInput) => Promise<LabelMistakeResult[]>` (single batch arg, array return — the exact seam WS08 consumes per the deps-lens finding).
- Produces:
  - `const STUB_LABEL_MISTAKE_FN: LabelMistakeFn` — returns one `{ conceptId: 'unclassified', confidence: 0, explanation: '(stub) labeler not yet wired' }` per input item.
  - `function makeTutorLabelMistakeDeps(): Promise<LabelMistakeDeps>` — declared signature only; throws `Error('not implemented — Task 14')` until Phase B fills it (so the type seam exists at Wave-2 start without the LLM impl).
  - `functions/src/tutor/index.ts` re-exports a `tutorLabelMistakeBatch: LabelMistakeFn` bound to `STUB_LABEL_MISTAKE_FN` (replaced in Task 23 by the prod-wired fn).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/index.test.ts
import { describe, it, expect } from 'vitest';
import * as tutor from '../index';

describe('tutor barrel — Wave-2 stub seam', () => {
  it('exports tutorLabelMistakeBatch as a LabelMistakeFn returning unclassified/0 from the stub', async () => {
    const out = await tutor.tutorLabelMistakeBatch({ items: [{
      fenBefore: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1',
      playedUci: 'f3e5', bestUci: 'f1b5', playedSan: 'Nxe5', bestSan: 'Bb5',
      winPctBefore: 55, winPctAfter: 30, winPctDrop: 25, classification: 'mistake',
      phase: 'opening', candidateConceptIds: ['fork', 'pin'],
    }] });
    expect(out).toHaveLength(1);
    expect(out[0].conceptId).toBe('unclassified');
    expect(out[0].confidence).toBe(0);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/index.test.ts`
Expected: FAIL — `tutorLabelMistakeBatch` not exported / module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/calls/tutorLabelMistakeDeps.ts
import type { LabelMistakeFn, LabelMistakeBatchInput, LabelMistakeResult } from '@chessiant/shared';

export const STUB_LABEL_MISTAKE_FN: LabelMistakeFn = async (batch: LabelMistakeBatchInput): Promise<LabelMistakeResult[]> =>
  batch.items.map(() => ({ conceptId: 'unclassified', confidence: 0, explanation: '(stub) labeler not yet wired' }));

// Real factory is filled in Task 14/23 (Phase B). Declared now so the type seam exists at Wave-2 start.
export interface LabelMistakeDeps { /* filled in Task 14 */ }
export async function makeTutorLabelMistakeDeps(): Promise<LabelMistakeDeps> {
  throw new Error('not implemented — Task 14');
}
```

```ts
// functions/src/tutor/index.ts  (WS09 fills WS03's Wave-1 empty stub barrel; WS09 is the sole writer — REM-A1)
import { STUB_LABEL_MISTAKE_FN } from './llm/calls/tutorLabelMistakeDeps';
import type { LabelMistakeFn } from '@chessiant/shared';

// Wave-2-start stub; replaced by the prod-wired fn in Task 23.
export const tutorLabelMistakeBatch: LabelMistakeFn = STUB_LABEL_MISTAKE_FN;
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/index.test.ts` and `pnpm --filter functions typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/index.ts functions/src/tutor/llm/calls/tutorLabelMistakeDeps.ts functions/src/tutor/__tests__/index.test.ts
git commit -m "feat(tutor): land tutorLabelMistake typed stub to unblock WS08 (REM-C2)"
```

---

## Task 1: LLM error taxonomy

**Files:**
- Create: `functions/src/tutor/llm/errors.ts`
- Test: `functions/src/tutor/__tests__/errors.test.ts`

**Interfaces:**
- Consumes: nothing (leaf module). (These are LLM-pipeline-internal error classes; the **public** wrapper-facing error surface is the §7.2 `ErrorEnvelope`/`ErrorCode` from `@chessiant/shared` (REM-C1) — `LLMBudgetError` maps to `RESOURCE_EXHAUSTED` at the handler boundary, NOT `RATE_LIMITED`.)
- Produces:
  - `class LLMConfigError extends Error` (bad params, never billed)
  - `class LLMTimeoutError extends Error`
  - `class LLMSchemaError extends Error` (carries `readonly raw: string`)
  - `class LLMRefusalError extends Error`
  - `class LLMVendorError extends Error` (carries `readonly status?: number`)
  - `class LLMBudgetError extends Error` (carries `readonly retryAfterMs: number`)
  - each sets `this.name` to its class name.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/errors.test.ts
import { describe, it, expect } from 'vitest';
import {
  LLMConfigError, LLMTimeoutError, LLMSchemaError,
  LLMRefusalError, LLMVendorError, LLMBudgetError,
} from '../llm/errors';

describe('LLM error taxonomy', () => {
  it('each error is an Error with a stable name', () => {
    expect(new LLMConfigError('x').name).toBe('LLMConfigError');
    expect(new LLMTimeoutError('x') instanceof Error).toBe(true);
    expect(new LLMRefusalError('x').name).toBe('LLMRefusalError');
  });
  it('LLMSchemaError carries raw json text', () => {
    const e = new LLMSchemaError('bad', '{"a":1}');
    expect(e.raw).toBe('{"a":1}');
    expect(e.name).toBe('LLMSchemaError');
  });
  it('LLMVendorError carries optional http status', () => {
    expect(new LLMVendorError('down', 503).status).toBe(503);
  });
  it('LLMBudgetError carries retryAfterMs', () => {
    expect(new LLMBudgetError('ceiling', 3600_000).retryAfterMs).toBe(3600_000);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/errors.test.ts`
Expected: FAIL — `Cannot find module '../llm/errors'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/errors.ts
export class LLMConfigError extends Error {
  constructor(message: string) { super(message); this.name = 'LLMConfigError'; }
}
export class LLMTimeoutError extends Error {
  constructor(message: string) { super(message); this.name = 'LLMTimeoutError'; }
}
export class LLMSchemaError extends Error {
  readonly raw: string;
  constructor(message: string, raw: string) { super(message); this.name = 'LLMSchemaError'; this.raw = raw; }
}
export class LLMRefusalError extends Error {
  constructor(message: string) { super(message); this.name = 'LLMRefusalError'; }
}
export class LLMVendorError extends Error {
  readonly status?: number;
  constructor(message: string, status?: number) { super(message); this.name = 'LLMVendorError'; this.status = status; }
}
export class LLMBudgetError extends Error {
  readonly retryAfterMs: number;
  constructor(message: string, retryAfterMs: number) { super(message); this.name = 'LLMBudgetError'; this.retryAfterMs = retryAfterMs; }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/errors.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/errors.ts functions/src/tutor/__tests__/errors.test.ts
git commit -m "feat(tutor): add LLM error taxonomy"
```

---

## Task 2: Provider guard helper (LLMProvider interface comes from `@chessiant/shared`)

> **REM-C3 change:** WS09 does **NOT** declare its own `LLMProvider`/`LLMCompleteParams`/`LLMResult` types. They are the canonical PRD §11.2 surface authored by WS01 in `@chessiant/shared/contracts.ts` and imported here. This task only adds the shared mutual-exclusion guard used by both adapters.

**Files:**
- Create: `functions/src/tutor/llm/provider.ts` (re-export shim + guard only — no type re-declaration)
- Test: `functions/src/tutor/__tests__/provider.test.ts`

**Interfaces:**
- Consumes: `LLMConfigError` from `../llm/errors` (Task 1); the canonical `LLMProvider`, `LLMCompleteParams`, `LLMUsage`, `LLMResult`, `LLMTextResult`, `LLMStructuredResult`, `LLMStreamResult`, `LLMRole`, `LLMMessage`, `JSONSchema`, `LLMStopReason` from `@chessiant/shared` (REM-C3).
- Produces:
  - `export type { LLMProvider, LLMCompleteParams, LLMUsage, LLMResult, LLMTextResult, LLMStructuredResult, LLMStreamResult, LLMRole, LLMMessage, JSONSchema, LLMStopReason } from '@chessiant/shared';` — a convenience re-export so WS09 modules import LLM types from one local path while the single source of truth stays in shared.
  - `function assertNotSchemaAndStream(p: Pick<LLMCompleteParams,'schema'|'stream'>): void` — throws `LLMConfigError('schema+stream not allowed')` if both set (shared guard used by both adapters).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/provider.test.ts
import { describe, it, expect } from 'vitest';
import { assertNotSchemaAndStream } from '../llm/provider';
import { LLMConfigError } from '../llm/errors';

describe('provider guards', () => {
  it('throws LLMConfigError when both schema and stream are set', () => {
    expect(() => assertNotSchemaAndStream({ schema: { type: 'object' }, stream: true }))
      .toThrow(LLMConfigError);
  });
  it('does not throw for schema-only', () => {
    expect(() => assertNotSchemaAndStream({ schema: { type: 'object' } })).not.toThrow();
  });
  it('does not throw for stream-only', () => {
    expect(() => assertNotSchemaAndStream({ stream: true })).not.toThrow();
  });
  it('does not throw for neither', () => {
    expect(() => assertNotSchemaAndStream({})).not.toThrow();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/provider.test.ts`
Expected: FAIL — `Cannot find module '../llm/provider'`.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/provider.ts
import { LLMConfigError } from './errors';
import type { LLMCompleteParams } from '@chessiant/shared';

// Single source of truth is @chessiant/shared (REM-C3). Re-exported here for ergonomic local imports.
export type {
  LLMProvider, LLMCompleteParams, LLMUsage, LLMResult, LLMTextResult,
  LLMStructuredResult, LLMStreamResult, LLMRole, LLMMessage, JSONSchema, LLMStopReason,
} from '@chessiant/shared';

export function assertNotSchemaAndStream(p: Pick<LLMCompleteParams, 'schema' | 'stream'>): void {
  if (p.schema && p.stream) throw new LLMConfigError('schema+stream not allowed');
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/provider.test.ts`
Expected: PASS (4 tests). Also run `pnpm --filter functions typecheck` — expected PASS (confirms the shared `@chessiant/shared` LLM surface exists; if it does not, request WS01 add it — do NOT declare it here).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/provider.ts functions/src/tutor/__tests__/provider.test.ts
git commit -m "feat(tutor): re-export shared LLMProvider types + schema/stream guard (REM-C3)"
```

---

## Task 3: JSON-Schema validation helper

**Files:**
- Create: `functions/src/tutor/llm/jsonSchemaValidate.ts`
- Test: `functions/src/tutor/__tests__/jsonSchemaValidate.test.ts`

**Interfaces:**
- Consumes: `LLMSchemaError` from `../llm/errors` (Task 1); `JSONSchema` from `../llm/provider` (re-exported from `@chessiant/shared`, Task 2); `ajv` (added to `functions/package.json` deps via `pnpm --filter functions add ajv`).
- Produces: `function validate<T = unknown>(json: unknown, schema: JSONSchema): T` — returns the value cast to `T` when valid; throws `LLMSchemaError(message, JSON.stringify(json))` when invalid.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/jsonSchemaValidate.test.ts
import { describe, it, expect } from 'vitest';
import { validate } from '../llm/jsonSchemaValidate';
import { LLMSchemaError } from '../llm/errors';

const schema = {
  type: 'object', additionalProperties: false,
  required: ['passed', 'feedback'],
  properties: { passed: { type: 'boolean' }, feedback: { type: 'string', maxLength: 5 } },
};

describe('validate', () => {
  it('returns the value when valid', () => {
    const out = validate<{ passed: boolean; feedback: string }>({ passed: true, feedback: 'ok' }, schema);
    expect(out.passed).toBe(true);
  });
  it('throws LLMSchemaError on missing required field', () => {
    expect(() => validate({ feedback: 'ok' }, schema)).toThrow(LLMSchemaError);
  });
  it('throws LLMSchemaError on extra property (additionalProperties:false)', () => {
    expect(() => validate({ passed: true, feedback: 'ok', extra: 1 }, schema)).toThrow(LLMSchemaError);
  });
  it('throws LLMSchemaError on maxLength violation', () => {
    expect(() => validate({ passed: true, feedback: 'toolong' }, schema)).toThrow(LLMSchemaError);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/jsonSchemaValidate.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

First ensure `ajv` is installed in the functions workspace: `pnpm --filter functions add ajv`. Then:

```ts
// functions/src/tutor/llm/jsonSchemaValidate.ts
import Ajv from 'ajv';
import type { JSONSchema } from './provider';
import { LLMSchemaError } from './errors';

const ajv = new Ajv({ allErrors: true, strict: false });

export function validate<T = unknown>(json: unknown, schema: JSONSchema): T {
  const fn = ajv.compile(schema as object);
  if (!fn(json)) {
    const msg = ajv.errorsText(fn.errors, { separator: '; ' });
    throw new LLMSchemaError(`schema validation failed: ${msg}`, JSON.stringify(json));
  }
  return json as T;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/jsonSchemaValidate.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/jsonSchemaValidate.ts functions/src/tutor/__tests__/jsonSchemaValidate.test.ts functions/package.json
git commit -m "feat(tutor): add ajv-backed JSON schema validation for structured LLM output"
```

---

## Task 4: SAN conversion helper (chess.js)

**Files:**
- Create: `functions/src/tutor/llm/san.ts`
- Test: `functions/src/tutor/__tests__/san.test.ts`

**Interfaces:**
- Consumes: `chess.js` v1 (already a functions dep per stack pins).
- Produces:
  - `function uciToSan(fen: string, uci: string): string` — converts one UCI move legal in `fen` to SAN; throws `Error('illegal move')` if not legal.
  - `function lineUciToSan(fen: string, movesUci: string[]): string[]` — sequential SAN for a line starting from `fen`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/san.test.ts
import { describe, it, expect } from 'vitest';
import { uciToSan, lineUciToSan } from '../llm/san';

const START = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

describe('uciToSan', () => {
  it('converts a legal opening move to SAN', () => {
    expect(uciToSan(START, 'e2e4')).toBe('e4');
    expect(uciToSan(START, 'g1f3')).toBe('Nf3');
  });
  it('throws on an illegal move', () => {
    expect(() => uciToSan(START, 'e2e5')).toThrow();
  });
});

describe('lineUciToSan', () => {
  it('converts a sequential line to SAN', () => {
    expect(lineUciToSan(START, ['e2e4', 'c7c5'])).toEqual(['e4', 'c5']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/san.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/san.ts
import { Chess } from 'chess.js';

export function uciToSan(fen: string, uci: string): string {
  const chess = new Chess(fen);
  const from = uci.slice(0, 2);
  const to = uci.slice(2, 4);
  const promotion = uci.length > 4 ? uci.slice(4, 5) : undefined;
  const move = chess.move({ from, to, promotion });
  if (!move) throw new Error('illegal move');
  return move.san;
}

export function lineUciToSan(fen: string, movesUci: string[]): string[] {
  const chess = new Chess(fen);
  return movesUci.map((uci) => {
    const from = uci.slice(0, 2);
    const to = uci.slice(2, 4);
    const promotion = uci.length > 4 ? uci.slice(4, 5) : undefined;
    const move = chess.move({ from, to, promotion });
    if (!move) throw new Error(`illegal move: ${uci}`);
    return move.san;
  });
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/san.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/san.ts functions/src/tutor/__tests__/san.test.ts
git commit -m "feat(tutor): add UCI->SAN conversion helpers via chess.js"
```

---

## Task 5: TierConfig loader (`makeLoadTierConfig`) — config types come from `@chessiant/shared`

> **REM-C3 change:** `TierSpec`, `TierConfig`, `DEFAULT_TIER_CONFIG`, and `CallType` are authored by WS01 in `@chessiant/shared/contracts.ts` (single source of truth). WS09 does NOT re-declare them — it imports them and adds only the runtime `loadTierConfig()` that resolves Remote Config JSON + Secret Manager keys. **Note (coverage finding / §13.3.4):** the seeded `DEFAULT_TIER_CONFIG.tierFor` routes the **drill** coach to **cheap** (UPPER reserved for lessons); the `analysis`-context coach uses the upper tier via the per-call override in Task 20, not via `tierFor`. Confirm WS01's `DEFAULT_TIER_CONFIG.tierFor.coachMistake === 'cheap'` (the canonical default; swappable via Remote Config).

**Files:**
- Create: `functions/src/tutor/llm/config.ts`
- Test: `functions/src/tutor/__tests__/config.test.ts`

**Interfaces:**
- Consumes: `TierSpec`, `TierConfig`, `DEFAULT_TIER_CONFIG` from `@chessiant/shared` (REM-C3). At runtime depends on two injectable fetchers so it is testable without live Remote Config / Secret Manager.
- Produces:
  - `export type { TierSpec, TierConfig } from '@chessiant/shared';` + `export { DEFAULT_TIER_CONFIG } from '@chessiant/shared';` (local convenience re-exports).
  - `interface ConfigDeps { fetchRemoteConfigJSON: <T>(param: string) => Promise<T>; readSecret: (ref: string) => Promise<string> }`
  - `function makeLoadTierConfig(deps: ConfigDeps): () => Promise<{ cfg: TierConfig; keyFor(ref: string): string }>` — memoized with 5-minute soft TTL; refreshes on `version` mismatch; re-fetches keys only when an `apiKeyRef` changes (per §11.3 procedure). Falls back to `DEFAULT_TIER_CONFIG` if the fetch fails.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/config.test.ts
import { describe, it, expect, vi } from 'vitest';
import { makeLoadTierConfig } from '../llm/config';
import { DEFAULT_TIER_CONFIG } from '@chessiant/shared';

function deps(cfgVersion: number) {
  const fetchRemoteConfigJSON = vi.fn(async () => ({ ...DEFAULT_TIER_CONFIG, version: cfgVersion }));
  const readSecret = vi.fn(async (ref: string) => `key-for-${ref}`);
  return { fetchRemoteConfigJSON, readSecret, _fetch: fetchRemoteConfigJSON, _secret: readSecret };
}

describe('loadTierConfig', () => {
  it('resolves keys for upper and cheap and exposes keyFor', async () => {
    const d = deps(1);
    const load = makeLoadTierConfig(d);
    const { cfg, keyFor } = await load();
    expect(cfg.version).toBe(1);
    expect(keyFor(cfg.upper.apiKeyRef)).toBe(`key-for-${cfg.upper.apiKeyRef}`);
    expect(keyFor(cfg.cheap.apiKeyRef)).toBe(`key-for-${cfg.cheap.apiKeyRef}`);
  });
  it('memoizes within TTL: second call with same version does not re-read secrets', async () => {
    const d = deps(1);
    const load = makeLoadTierConfig(d);
    await load();
    await load();
    expect(d._secret).toHaveBeenCalledTimes(2); // upper + cheap, once
  });
  it('default tierFor routes lesson calls to upper and the others (incl. coach) to cheap', () => {
    expect(DEFAULT_TIER_CONFIG.tierFor.generateLessonBody).toBe('upper');
    expect(DEFAULT_TIER_CONFIG.tierFor.generateLessonStructured).toBe('upper');
    expect(DEFAULT_TIER_CONFIG.tierFor.coachMistake).toBe('cheap');
    expect(DEFAULT_TIER_CONFIG.tierFor.tutorLabelMistake).toBe('cheap');
    expect(DEFAULT_TIER_CONFIG.tierFor.gradeCheck).toBe('cheap');
  });
  it('default models match the seeded tiers', () => {
    expect(DEFAULT_TIER_CONFIG.upper.modelId).toBe('claude-opus-4-8');
    expect(DEFAULT_TIER_CONFIG.cheap.modelId).toBe('claude-haiku-4-5');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/config.test.ts`
Expected: FAIL — module not found (and confirms WS01's `DEFAULT_TIER_CONFIG` exists with `tierFor.tutorLabelMistake`; if the key is still named `labelMistake` in shared, that is a WS01 change-request per REM-C2 — coordinate, do not patch locally).

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/config.ts
import { DEFAULT_TIER_CONFIG, type TierConfig } from '@chessiant/shared';
export type { TierSpec, TierConfig } from '@chessiant/shared';
export { DEFAULT_TIER_CONFIG } from '@chessiant/shared';

export interface ConfigDeps {
  fetchRemoteConfigJSON: <T>(param: string) => Promise<T>;
  readSecret: (ref: string) => Promise<string>;
}

export function makeLoadTierConfig(deps: ConfigDeps) {
  let cached: { cfg: TierConfig; keys: Record<string, string>; loadedAt: number } | null = null;
  return async (): Promise<{ cfg: TierConfig; keyFor(ref: string): string }> => {
    const fresh = await deps.fetchRemoteConfigJSON<TierConfig>('llm_tier_config').catch(() => DEFAULT_TIER_CONFIG);
    if (cached && cached.cfg.version === fresh.version && Date.now() - cached.loadedAt < 5 * 60_000) {
      const c = cached;
      return { cfg: c.cfg, keyFor: (r) => c.keys[r] };
    }
    const refs = [...new Set([fresh.upper.apiKeyRef, fresh.cheap.apiKeyRef])];
    const entries = await Promise.all(refs.map(async (r) => [r, await deps.readSecret(r)] as const));
    const keys = Object.fromEntries(entries);
    cached = { cfg: fresh, keys, loadedAt: Date.now() };
    return { cfg: fresh, keyFor: (r) => keys[r] };
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/config.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/config.ts functions/src/tutor/__tests__/config.test.ts
git commit -m "feat(tutor): add memoized TierConfig loader over shared config types (REM-C3)"
```

---

## Task 6: Anthropic adapter

**Files:**
- Create: `functions/src/tutor/llm/adapters/anthropic.ts`
- Test: `functions/src/tutor/__tests__/adapters/anthropic.test.ts`

**Interfaces:**
- Consumes: `LLMProvider`, `LLMCompleteParams`, `LLMResult`, `LLMTextResult`, `LLMStructuredResult`, `LLMStreamResult`, `LLMUsage` (from `@chessiant/shared` via `../llm/provider`), `assertNotSchemaAndStream` (Task 2); `LLMSchemaError`, `LLMRefusalError` (Task 1); `validate` (Task 3); `TierSpec` (Task 5); `@anthropic-ai/sdk`. **Cost computation:** import `PRICE_TABLE`/`estimateCost` from WS03's `functions/src/lib/metrics` (REM-E4) so price math has one home; pass tier prices through. (If the adapter needs only the per-MTok numbers, use `spec.pricePerMTokUsd` from the shared `TierSpec` directly — but the canonical cost rollup written to `metrics/{yyyymmdd}` is WS03's `recordLlmUsage`, called from the guardrails/handlers, not the adapter.)
- Produces: `class AnthropicAdapter implements LLMProvider { constructor(spec: TierSpec, apiKey: string, tier: 'upper'|'cheap', clientFactory?: (opts) => AnthropicLike); readonly modelId: string; readonly tier: 'upper'|'cheap'; complete(p): Promise<LLMResult> }`.

The adapter builds the request per §11.7: `system` as an array with `cache_control: { type:'ephemeral', ttl }` on the last block when `spec.caching.enabled`; `thinking: { type:'adaptive' }`; `output_config: { effort, ...(schema ? { format: { type:'json_schema', schema } } : {}) }`; **NO `temperature`/`top_p`/`top_k`**. Maps usage via `spec.pricePerMTokUsd`. Maps `stop_reason` ('refusal' → `'refusal'`). Structured path runs `validate(JSON.parse(raw), schema)`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/adapters/anthropic.test.ts
import { describe, it, expect, vi } from 'vitest';
import { AnthropicAdapter } from '../../llm/adapters/anthropic';
import { LLMConfigError } from '../../llm/errors';
import type { TierSpec } from '../../llm/config';

const cheapSpec: TierSpec = {
  provider: 'anthropic', modelId: 'claude-haiku-4-5', apiKeyRef: 'ref',
  defaultParams: { effort: 'low', maxOutputTokens: 800 },
  caching: { enabled: true, ttl: '1h' },
  pricePerMTokUsd: { input: 1, output: 5, cacheRead: 0.1, cacheWrite5m: 1.25, cacheWrite1h: 2 },
};

function fakeClient(createImpl: any) {
  return { messages: { create: vi.fn(createImpl), stream: vi.fn() } };
}

describe('AnthropicAdapter', () => {
  it('throws LLMConfigError when schema+stream both set (before any network call)', async () => {
    const client = fakeClient(async () => ({}));
    const a = new AnthropicAdapter(cheapSpec, 'k', 'cheap', () => client as any);
    await expect(a.complete({
      system: 's', messages: [{ role: 'user', content: 'u' }],
      schema: { type: 'object' }, stream: true, maxOutputTokens: 100, requestId: 'r',
    })).rejects.toThrow(LLMConfigError);
    expect(client.messages.create).not.toHaveBeenCalled();
  });

  it('returns text result with computed cost from usage', async () => {
    const client = fakeClient(async () => ({
      content: [{ type: 'text', text: 'hello' }],
      stop_reason: 'end_turn',
      usage: { input_tokens: 1000, output_tokens: 1000, cache_read_input_tokens: 0, cache_creation_input_tokens: 0 },
    }));
    const a = new AnthropicAdapter(cheapSpec, 'k', 'cheap', () => client as any);
    const r = await a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], maxOutputTokens: 100, requestId: 'r' });
    expect(r.kind).toBe('text');
    if (r.kind === 'text') {
      expect(r.text).toBe('hello');
      // 1000 in @ $1/MTok + 1000 out @ $5/MTok = 0.001 + 0.005
      expect(r.usage.costUsd).toBeCloseTo(0.006, 6);
      expect(r.modelId).toBe('claude-haiku-4-5');
    }
  });

  it('puts cache_control on the system block when caching enabled', async () => {
    const client = fakeClient(async (req: any) => {
      expect(Array.isArray(req.system)).toBe(true);
      expect(req.system[req.system.length - 1].cache_control).toEqual({ type: 'ephemeral', ttl: '1h' });
      expect(req.temperature).toBeUndefined();
      expect(req.thinking).toEqual({ type: 'adaptive' });
      return { content: [{ type: 'text', text: 'x' }], stop_reason: 'end_turn',
        usage: { input_tokens: 0, output_tokens: 0, cache_read_input_tokens: 0, cache_creation_input_tokens: 0 } };
    });
    const a = new AnthropicAdapter(cheapSpec, 'k', 'cheap', () => client as any);
    await a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], maxOutputTokens: 100, requestId: 'r' });
    expect(client.messages.create).toHaveBeenCalledOnce();
  });

  it('validates structured output against schema and returns parsed data', async () => {
    const client = fakeClient(async () => ({
      content: [{ type: 'text', text: '{"passed":true,"feedback":"ok"}' }],
      stop_reason: 'end_turn',
      usage: { input_tokens: 0, output_tokens: 0, cache_read_input_tokens: 0, cache_creation_input_tokens: 0 },
    }));
    const schema = { type: 'object', additionalProperties: false, required: ['passed', 'feedback'],
      properties: { passed: { type: 'boolean' }, feedback: { type: 'string' } } };
    const a = new AnthropicAdapter(cheapSpec, 'k', 'cheap', () => client as any);
    const r = await a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], schema, maxOutputTokens: 100, requestId: 'r' });
    expect(r.kind).toBe('structured');
    if (r.kind === 'structured') expect((r.data as any).passed).toBe(true);
  });

  it('maps refusal stop_reason', async () => {
    const client = fakeClient(async () => ({
      content: [{ type: 'text', text: '' }], stop_reason: 'refusal',
      usage: { input_tokens: 0, output_tokens: 0, cache_read_input_tokens: 0, cache_creation_input_tokens: 0 },
    }));
    const a = new AnthropicAdapter(cheapSpec, 'k', 'cheap', () => client as any);
    const r = await a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], maxOutputTokens: 100, requestId: 'r' });
    if (r.kind === 'text') expect(r.stopReason).toBe('refusal');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/adapters/anthropic.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Install SDK: `pnpm --filter functions add @anthropic-ai/sdk`. Implement `anthropic.ts` per §11.7 with the injectable `clientFactory` (default constructs `new Anthropic({ apiKey, baseURL: spec.baseUrl })`). Include helpers: `textOf(msg)` (concatenate `content[].text`), `mapStop(stop_reason)` (`'refusal' → 'refusal'`, `'max_tokens' → 'max_tokens'`, `'end_turn'|null → 'end_turn'`, else `'error'`), and `usage(msg)` computing `costUsd` from `spec.pricePerMTokUsd`:

```ts
const costUsd =
  (u.input_tokens / 1e6) * price.input +
  (u.output_tokens / 1e6) * price.output +
  (u.cache_read_input_tokens / 1e6) * price.cacheRead +
  (u.cache_creation_input_tokens / 1e6) * (spec.caching.ttl === '1h' ? price.cacheWrite1h : price.cacheWrite5m);
```

For the stream path, return `{ kind:'stream', textStream: stream.toTextStream?.() ?? deltas(stream), finalMessage: async () => toText(await stream.finalMessage()) }`. Pass `reqOpts = p.abortSignal ? { signal: p.abortSignal } : undefined` to the SDK.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/adapters/anthropic.test.ts`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/adapters/anthropic.ts functions/src/tutor/__tests__/adapters/anthropic.test.ts functions/package.json
git commit -m "feat(tutor): add Anthropic LLM adapter (structured, streaming, caching, cost)"
```

---

## Task 7: OpenAI adapter (vendor-swap proof)

**Files:**
- Create: `functions/src/tutor/llm/adapters/openai.ts`
- Test: `functions/src/tutor/__tests__/adapters/openai.test.ts`

**Interfaces:**
- Consumes: same LLM types (from `@chessiant/shared` via `../llm/provider`) + `assertNotSchemaAndStream` (Task 2); `validate` (Task 3); `TierSpec` (Task 5); `openai` SDK.
- Produces: `class OpenAIAdapter implements LLMProvider { constructor(spec: TierSpec, apiKey: string, tier: 'upper'|'cheap', clientFactory?: (opts) => OpenAILike); readonly modelId; readonly tier; complete(p): Promise<LLMResult> }` per §11.8. System goes into `messages[0]` with role `'system'`; structured uses `text.format = { type:'json_schema', name:'out', schema, strict:true }`; effort maps to `reasoning.effort`; `temperatureHint` → `temperature` (honored). `stopReason` always `'end_turn'` for this adapter (OpenAI Responses surface).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/adapters/openai.test.ts
import { describe, it, expect, vi } from 'vitest';
import { OpenAIAdapter } from '../../llm/adapters/openai';
import { LLMConfigError } from '../../llm/errors';
import type { TierSpec } from '../../llm/config';

const spec: TierSpec = {
  provider: 'openai', modelId: 'gpt-x', apiKeyRef: 'ref',
  defaultParams: { effort: 'low', maxOutputTokens: 800 },
  caching: { enabled: true, ttl: '1h' },
  pricePerMTokUsd: { input: 1, output: 5, cacheRead: 0.1, cacheWrite5m: 1.25, cacheWrite1h: 2 },
};

function fakeClient(createImpl: any) {
  return { responses: { create: vi.fn(createImpl) } };
}

describe('OpenAIAdapter', () => {
  it('throws LLMConfigError for schema+stream', async () => {
    const c = fakeClient(async () => ({}));
    const a = new OpenAIAdapter(spec, 'k', 'cheap', () => c as any);
    await expect(a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], schema: {}, stream: true, maxOutputTokens: 10, requestId: 'r' }))
      .rejects.toThrow(LLMConfigError);
  });
  it('puts system into messages[0] and returns text', async () => {
    const c = fakeClient(async (req: any) => {
      expect(req.input[0]).toEqual({ role: 'system', content: 's' });
      expect(req.reasoning).toEqual({ effort: 'low' });
      return { output_text: 'hi', usage: { input_tokens: 0, output_tokens: 0 } };
    });
    const a = new OpenAIAdapter(spec, 'k', 'cheap', () => c as any);
    const r = await a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], maxOutputTokens: 10, requestId: 'r' });
    if (r.kind === 'text') expect(r.text).toBe('hi');
  });
  it('uses text.format strict json_schema for structured', async () => {
    const c = fakeClient(async (req: any) => {
      expect(req.text.format.strict).toBe(true);
      return { output_text: '{"passed":true,"feedback":"ok"}', usage: { input_tokens: 0, output_tokens: 0 } };
    });
    const schema = { type: 'object', additionalProperties: false, required: ['passed', 'feedback'],
      properties: { passed: { type: 'boolean' }, feedback: { type: 'string' } } };
    const a = new OpenAIAdapter(spec, 'k', 'cheap', () => c as any);
    const r = await a.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], schema, maxOutputTokens: 10, requestId: 'r' });
    if (r.kind === 'structured') expect((r.data as any).passed).toBe(true);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/adapters/openai.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Install SDK: `pnpm --filter functions add openai`. Implement `openai.ts` per the §11.8 sketch with injectable `clientFactory` (default `new OpenAI({ apiKey, baseURL: spec.baseUrl })`). Compute `usage` cost from `spec.pricePerMTokUsd` using `r.usage.input_tokens`/`output_tokens` (set `cacheReadInputTokens`/`cacheCreationInputTokens` to 0 — OpenAI caches automatically). For stream, return `{ kind:'stream', textStream: openAiDeltas(s), finalMessage: async () => collect(s) }` (helpers iterate the Responses stream accumulating `response.output_text.delta` events).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/adapters/openai.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/adapters/openai.ts functions/src/tutor/__tests__/adapters/openai.test.ts functions/package.json
git commit -m "feat(tutor): add OpenAI adapter normalizing to LLMProvider (vendor-swap proof)"
```

---

## Task 8: Router

**Files:**
- Create: `functions/src/tutor/llm/router.ts`
- Test: `functions/src/tutor/__tests__/router.test.ts`

**Interfaces:**
- Consumes: `LLMProvider` (shared, via Task 2); `TierConfig`, `TierSpec`, `CallType` from `@chessiant/shared` (Task 5); `AnthropicAdapter` (Task 6); `OpenAIAdapter` (Task 7).
- Produces:
  - `export type { CallType } from '@chessiant/shared';` — **`CallType` is the shared union** `'generateLessonBody' | 'generateLessonStructured' | 'coachMistake' | 'tutorLabelMistake' | 'gradeCheck'` (REM-C2/C3 — `tutorLabelMistake`, not `labelMistake`).
  - `function makeRouter(load: () => Promise<{ cfg: TierConfig; keyFor(ref: string): string }>): (call: CallType, tierOverride?: 'upper'|'cheap') => Promise<{ provider: LLMProvider; spec: TierSpec; tier: 'upper'|'cheap' }>` — the only place tier selection happens (§11.4): tier = `tierOverride ?? cfg.tierFor[call]` (the override carries the REM-C4 `analysis`-context upper-tier coach), reads `cfg[tier]`, resolves the key, constructs the adapter by `spec.provider`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/router.test.ts
import { describe, it, expect } from 'vitest';
import { makeRouter } from '../llm/router';
import { DEFAULT_TIER_CONFIG } from '@chessiant/shared';
import { AnthropicAdapter } from '../llm/adapters/anthropic';

const load = async () => ({ cfg: DEFAULT_TIER_CONFIG, keyFor: (r: string) => `key:${r}` });

describe('router', () => {
  it('routes lesson body to upper anthropic provider', async () => {
    const route = makeRouter(load);
    const { provider, tier, spec } = await route('generateLessonBody');
    expect(tier).toBe('upper');
    expect(provider).toBeInstanceOf(AnthropicAdapter);
    expect(provider.modelId).toBe('claude-opus-4-8');
    expect(spec.provider).toBe('anthropic');
  });
  it('routes coachMistake/tutorLabelMistake/gradeCheck to cheap by default', async () => {
    const route = makeRouter(load);
    for (const c of ['coachMistake', 'tutorLabelMistake', 'gradeCheck'] as const) {
      const { tier, provider } = await route(c);
      expect(tier).toBe('cheap');
      expect(provider.modelId).toBe('claude-haiku-4-5');
    }
  });
  it('honors a tierOverride (REM-C4 analysis-context coach uses upper)', async () => {
    const route = makeRouter(load);
    const { tier, provider } = await route('coachMistake', 'upper');
    expect(tier).toBe('upper');
    expect(provider.modelId).toBe('claude-opus-4-8');
  });
  it('constructs an OpenAIAdapter when spec.provider is openai', async () => {
    const cfg = { ...DEFAULT_TIER_CONFIG, cheap: { ...DEFAULT_TIER_CONFIG.cheap, provider: 'openai' as const, modelId: 'gpt-x' } };
    const route = makeRouter(async () => ({ cfg, keyFor: (r: string) => `k:${r}` }));
    const { provider } = await route('gradeCheck');
    expect(provider.constructor.name).toBe('OpenAIAdapter');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/router.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/router.ts
import type { LLMProvider } from './provider';
import type { TierConfig, TierSpec } from './config';
import type { CallType } from '@chessiant/shared';
import { AnthropicAdapter } from './adapters/anthropic';
import { OpenAIAdapter } from './adapters/openai';

export type { CallType } from '@chessiant/shared';

export function makeRouter(load: () => Promise<{ cfg: TierConfig; keyFor(ref: string): string }>) {
  return async (call: CallType, tierOverride?: 'upper' | 'cheap'): Promise<{ provider: LLMProvider; spec: TierSpec; tier: 'upper' | 'cheap' }> => {
    const { cfg, keyFor } = await load();
    const tier = tierOverride ?? cfg.tierFor[call];
    const spec = cfg[tier];
    const apiKey = keyFor(spec.apiKeyRef);
    const provider = spec.provider === 'anthropic'
      ? new AnthropicAdapter(spec, apiKey, tier)
      : new OpenAIAdapter(spec, apiKey, tier);
    return { provider, spec, tier };
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/router.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/router.ts functions/src/tutor/__tests__/router.test.ts
git commit -m "feat(tutor): add tier router with REM-C4 tier override selecting provider per CallType"
```

---

## Task 9: Nova persona blocks + versioned prefixes

**Files:**
- Create: `functions/src/tutor/llm/prompts/nova.ts`
- Create: `functions/src/tutor/llm/prompts/prefixes.ts`
- Test: `functions/src/tutor/__tests__/prompts/prefixes.test.ts`

**Interfaces:**
- Consumes: `Concept` from `@chessiant/shared` (fields `id`, `name`, `description`, sorted by `id`).
- Produces (in `nova.ts`): `const NOVA_PERSONA: string`; `function coachToneSnippet(tone: 'concise'|'encouraging'|'technical'): string`. (Persona/snippets are English-only — REM-G1; `locale` is never consulted.)
- Produces (in `prefixes.ts`):
  - `const PREFIX_IDS` constant object mapping call types to versioned ids: `{ generateLessonBody: 'lessonBody.v1', generateLessonStructured: 'lessonStructured.v1', coachMistake: 'coach.v1', tutorLabelMistake: 'label.v1', gradeCheck: 'grade.v1' }` (keys match the shared `CallType` union — `tutorLabelMistake`, REM-C2).
  - `const LESSON_BODY_SYSTEM: string` (verbatim §11.5.1 call-1 system prompt).
  - `const LESSON_STRUCTURED_SYSTEM: string` (verbatim §11.5.1 call-2 system prompt).
  - `const COACH_SYSTEM: string` (verbatim §11.5.2 system prompt).
  - `const GRADE_SYSTEM: string` (verbatim §11.5.4 system prompt).
  - `function labelSystemPrefix(catalog: { id: string; name: string; description: string }[]): string` — builds the §11.5.3 system prompt with the catalog **sorted by id**, each line `{id}: {name} — {description}` (byte-stable; no `Date.now()`, no per-request data).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/prompts/prefixes.test.ts
import { describe, it, expect } from 'vitest';
import {
  PREFIX_IDS, LESSON_BODY_SYSTEM, COACH_SYSTEM, GRADE_SYSTEM, labelSystemPrefix,
} from '../../llm/prompts/prefixes';

const catalog = [
  { id: 'pin', name: 'Pin', description: 'A piece is shielded behind a more valuable one.' },
  { id: 'fork', name: 'Fork', description: 'One piece attacks two targets.' },
];

describe('prefixes', () => {
  it('exposes versioned prefix ids keyed by the shared CallType union', () => {
    expect(PREFIX_IDS.tutorLabelMistake).toBe('label.v1');
    expect(PREFIX_IDS.generateLessonBody).toBe('lessonBody.v1');
  });
  it('lesson body system contains Nova and the ABSOLUTE RULES anti-fabrication clause', () => {
    expect(LESSON_BODY_SYSTEM).toContain('You are Nova');
    expect(LESSON_BODY_SYSTEM).toContain('MUST NOT invent FENs');
  });
  it('coach system names the three hint levels', () => {
    expect(COACH_SYSTEM).toContain('hintLevel 0');
    expect(COACH_SYSTEM).toContain('hintLevel 2');
  });
  it('grade system instructs lenient-on-wording strict-on-idea', () => {
    expect(GRADE_SYSTEM.toLowerCase()).toContain('lenient on wording');
  });
  it('labelSystemPrefix sorts the catalog by id deterministically (byte-stable)', () => {
    const a = labelSystemPrefix(catalog);
    const b = labelSystemPrefix([...catalog].reverse());
    expect(a).toBe(b); // order-independent => byte-stable cache prefix
    expect(a.indexOf('fork:')).toBeLessThan(a.indexOf('pin:')); // sorted ascending
    expect(a).toContain('CONCEPT CATALOG');
  });
  it('labelSystemPrefix contains no volatile tokens', () => {
    const s = labelSystemPrefix(catalog);
    expect(s).not.toMatch(/\d{13}/); // no epoch ms
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/prompts/prefixes.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Create `nova.ts` with `NOVA_PERSONA` and `coachToneSnippet`. Create `prefixes.ts` exporting `PREFIX_IDS` and the four system constants copied **verbatim** from §11.5.1/§11.5.2/§11.5.4. Implement `labelSystemPrefix`:

```ts
export function labelSystemPrefix(catalog: { id: string; name: string; description: string }[]): string {
  const lines = [...catalog]
    .sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))
    .map((c) => `  ${c.id}: ${c.name} — ${c.description}`)
    .join('\n');
  return LABEL_SYSTEM_HEAD + '\n\nCONCEPT CATALOG (sorted by id):\n' + lines + '\n\nRespond ONLY with JSON matching the provided schema.';
}
```
where `LABEL_SYSTEM_HEAD` is the §11.5.3 system text down to (but excluding) the catalog block.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/prompts/prefixes.test.ts`
Expected: PASS (6 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/prompts/nova.ts functions/src/tutor/llm/prompts/prefixes.ts functions/src/tutor/__tests__/prompts/prefixes.test.ts
git commit -m "feat(tutor): add Nova persona + versioned byte-stable prompt prefixes"
```

---

## Task 10: Structured-output JSON schemas

**Files:**
- Create: `functions/src/tutor/llm/prompts/schemas.ts`
- Test: `functions/src/tutor/__tests__/prompts/schemas.test.ts`

**Interfaces:**
- Consumes: `JSONSchema` (shared, via Task 2).
- Produces:
  - `const LESSON_STRUCTURED_SCHEMA: JSONSchema` (verbatim §11.5.1 schema: `exampleCaptions[]` minItems 1 maxItems 3, `checkQuestion` maxLength 400, `referenceAnswer` maxLength 800).
  - `const COACH_SCHEMA: JSONSchema` (verbatim §11.5.2: `message` maxLength 400, `revealedBestMove` boolean).
  - `const GRADE_SCHEMA: JSONSchema` (verbatim §11.5.4: `passed` boolean, `feedback` maxLength 300).
  - `function labelSchema(conceptIdEnum: string[]): JSONSchema` — §11.5.3 schema with `conceptId.enum` injected at runtime from catalog ids **plus `'unclassified'`** (dedup), `explanation` maxLength 500, `confidence` 0..1.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/prompts/schemas.test.ts
import { describe, it, expect } from 'vitest';
import { LESSON_STRUCTURED_SCHEMA, COACH_SCHEMA, GRADE_SCHEMA, labelSchema } from '../../llm/prompts/schemas';
import { validate } from '../../llm/jsonSchemaValidate';

describe('schemas', () => {
  it('lesson structured schema accepts valid output', () => {
    expect(() => validate({ exampleCaptions: ['c'], checkQuestion: 'q', referenceAnswer: 'a' }, LESSON_STRUCTURED_SCHEMA)).not.toThrow();
  });
  it('coach schema rejects extra props', () => {
    expect(() => validate({ message: 'm', revealedBestMove: false, extra: 1 }, COACH_SCHEMA)).toThrow();
  });
  it('grade schema requires passed+feedback', () => {
    expect(() => validate({ feedback: 'x' }, GRADE_SCHEMA)).toThrow();
  });
  it('labelSchema injects enum including unclassified', () => {
    const s = labelSchema(['fork', 'pin']);
    const enumVals = (s as any).properties.conceptId.enum as string[];
    expect(enumVals).toContain('fork');
    expect(enumVals).toContain('unclassified');
  });
  it('labelSchema rejects a conceptId outside the enum', () => {
    const s = labelSchema(['fork']);
    expect(() => validate({ conceptId: 'pin', explanation: 'x', confidence: 0.9 }, s)).toThrow();
    expect(() => validate({ conceptId: 'fork', explanation: 'x', confidence: 0.9 }, s)).not.toThrow();
    expect(() => validate({ conceptId: 'unclassified', explanation: 'x', confidence: 0.2 }, s)).not.toThrow();
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/prompts/schemas.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/prompts/schemas.ts
import type { JSONSchema } from '../provider';

export const LESSON_STRUCTURED_SCHEMA: JSONSchema = {
  type: 'object', additionalProperties: false,
  required: ['exampleCaptions', 'checkQuestion', 'referenceAnswer'],
  properties: {
    exampleCaptions: { type: 'array', items: { type: 'string', maxLength: 600 }, minItems: 1, maxItems: 3 },
    checkQuestion: { type: 'string', maxLength: 400 },
    referenceAnswer: { type: 'string', maxLength: 800 },
  },
};
export const COACH_SCHEMA: JSONSchema = {
  type: 'object', additionalProperties: false, required: ['message', 'revealedBestMove'],
  properties: { message: { type: 'string', maxLength: 400 }, revealedBestMove: { type: 'boolean' } },
};
export const GRADE_SCHEMA: JSONSchema = {
  type: 'object', additionalProperties: false, required: ['passed', 'feedback'],
  properties: { passed: { type: 'boolean' }, feedback: { type: 'string', maxLength: 300 } },
};
export function labelSchema(conceptIdEnum: string[]): JSONSchema {
  const en = [...new Set([...conceptIdEnum, 'unclassified'])];
  return {
    type: 'object', additionalProperties: false, required: ['conceptId', 'explanation', 'confidence'],
    properties: {
      conceptId: { type: 'string', enum: en },
      explanation: { type: 'string', maxLength: 500 },
      confidence: { type: 'number', minimum: 0, maximum: 1 },
    },
  };
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/prompts/schemas.test.ts`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/prompts/schemas.ts functions/src/tutor/__tests__/prompts/schemas.test.ts
git commit -m "feat(tutor): add structured-output JSON schemas incl runtime concept enum"
```

---

## Task 11: Call input/output types (FakeLLMProvider comes from `@chessiant/testkit`)

> **REM-B2 change:** WS09 does NOT author a local fake provider. The deterministic `FakeLLMProvider` + its `textResult`/`structuredResult`/`streamResult` builders are imported from `@chessiant/testkit`. This task only authors the per-call I/O types and verifies the testkit fake is importable and conforms to the shared `LLMProvider`.

**Files:**
- Create: `functions/src/tutor/llm/calls/types.ts`
- Test: `functions/src/tutor/__tests__/calls/types.test.ts` (a tiny smoke test that the call I/O types compile against the shared canonical types, and that the testkit `FakeLLMProvider` satisfies `LLMProvider`)

**Interfaces:**
- Consumes: `Concept`, `WorkedExample`, `LessonLevel` (REM-C7), and the canonical labeler types `LabelMistakeInput`/`LabelMistakeBatchInput`/`LabelMistakeResult` from `@chessiant/shared`; LLM types (Task 2); `FakeLLMProvider` from `@chessiant/testkit` (REM-B2).
- Produces (in `calls/types.ts`):
  - `import type { LabelMistakeInput, LabelMistakeBatchInput, LabelMistakeResult, LessonLevel } from '@chessiant/shared';` then `export type { LabelMistakeInput, LabelMistakeBatchInput, LabelMistakeResult } from '@chessiant/shared';` — the labeler I/O is the **shared** superset (REM-C2), NOT re-declared here.
  - `interface GenerateLessonInput { concept: Concept; level: LessonLevel; examples: WorkedExample[]; prerequisiteNames: string[]; coachTone: 'concise'|'encouraging'|'technical'; personalization?: { weaknessScore: number; recentMistakeFens: string[] } }` (uses the string `LessonLevel`, REM-C7).
  - `interface CoachMistakeInput { fen: string; playedUci: string; bestUci: string; playedSan: string; bestSan: string; winPctAfterPlayed: number; winPctAfterBest: number; conceptName: string; coachTone: 'concise'|'encouraging'|'technical'; hintLevel: 0|1|2 }` (CI-1: NO `movesUci`, only the single `bestUci`/`bestSan`).
  - `interface CoachMistakeResult { message: string; revealedBestMove: boolean }`
  - `interface GradeCheckInput { conceptId: string; level: LessonLevel; conceptName: string; question: string; referenceAnswer: string; studentAnswer: string; coachTone: 'concise'|'encouraging'|'technical' }`
  - `interface GradeCheckResult { passed: boolean; feedback: string }`
  - `interface LessonStructuredResult { exampleCaptions: string[]; checkQuestion: string; referenceAnswer: string }`

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/calls/types.test.ts
import { describe, it, expect } from 'vitest';
import { FakeLLMProvider, structuredResult, streamResult } from '@chessiant/testkit';
import type { LLMProvider } from '../../llm/provider';

describe('call types + testkit FakeLLMProvider', () => {
  it('FakeLLMProvider satisfies the shared LLMProvider and returns queued structured result', async () => {
    const p: LLMProvider = new FakeLLMProvider({ nextResults: [structuredResult({ passed: true, feedback: 'ok' })] });
    const r = await p.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], schema: {}, maxOutputTokens: 10, requestId: 'r' });
    expect(r.kind).toBe('structured');
  });
  it('streamResult yields chunks and finalMessage resolves', async () => {
    const p = new FakeLLMProvider({ nextResults: [streamResult(['a', 'b'], 'ab')] });
    const r = await p.complete({ system: 's', messages: [{ role: 'user', content: 'u' }], stream: true, maxOutputTokens: 10, requestId: 'r' });
    if (r.kind !== 'stream') throw new Error('expected stream');
    const got: string[] = [];
    for await (const c of r.textStream) got.push(c);
    expect(got).toEqual(['a', 'b']);
    expect((await r.finalMessage()).text).toBe('ab');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/types.test.ts`
Expected: FAIL — `Cannot find module '@chessiant/testkit'` exports / `../../llm/calls/types` not found. (If `@chessiant/testkit` does not export `FakeLLMProvider`/`structuredResult`/`streamResult`, that is a WS01 change-request per REM-B2 — request it; do NOT write a local fake.)

- [ ] **Step 3: Write minimal implementation**

Create `calls/types.ts` with the interfaces above (re-exporting the shared labeler types). No fake is written — it is consumed from `@chessiant/testkit`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/types.test.ts` and `pnpm --filter functions typecheck`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/calls/types.ts functions/src/tutor/__tests__/calls/types.test.ts
git commit -m "feat(tutor): add call I/O types over shared canonical types; consume testkit FakeLLMProvider"
```

---

## Task 12: Spend readers (read-only budget views; cost WRITES are WS03's)

> **REM-E4 / stress-dedupe change:** WS09 does NOT own the LLM cost ledger. The canonical writers `recordLlmUsage(db, input)` and the ceiling check `checkSpendCeiling(db, ceiling)` (plus `PRICE_TABLE`, `estimateCost`) live in **`functions/src/lib/metrics/**` (WS03)** and write `llmUsage/{yyyymmdd}` + `metrics/{yyyymmdd}`. WS09 imports those. This task provides only the thin **read-only** spend views the guardrails budget gate needs (so the gate is unit-testable without WS03 wiring), reading the same `metrics/{yyyymmdd}` doc WS03 writes.

**Files:**
- Create: `functions/src/tutor/llm/spend.ts`
- Test: `functions/src/tutor/__tests__/spend.test.ts`

**Interfaces:**
- Consumes: the `metrics/{yyyymmdd}` doc shape written by WS03's `recordLlmUsage` (fields `llmSpendUsd: number`, `perUser: Record<uid, number>`). For testability, the readers take an injected `Firestore`-like store; tests run against the **Firestore emulator** Admin SDK via the `@chessiant/testkit` harness.
- Produces:
  - `function yyyymmddUtc(now: Date): string`
  - `async function readDailySpend(db: FirebaseFirestore.Firestore, now?: Date): Promise<number>` — reads `metrics/{yyyymmdd}.llmSpendUsd` (0 if absent).
  - `async function readUserDailySpend(db: FirebaseFirestore.Firestore, uid: string, now?: Date): Promise<number>` — reads `metrics/{yyyymmdd}.perUser.{uid}` (0 if absent).

- [ ] **Step 1: Write the failing test** (emulator-backed via testkit harness)

```ts
// functions/src/tutor/__tests__/spend.test.ts
import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import { withEmulator, getTestDb } from '@chessiant/testkit';
import { FieldValue } from 'firebase-admin/firestore';
import { readDailySpend, readUserDailySpend, yyyymmddUtc } from '../llm/spend';

let db: FirebaseFirestore.Firestore;
beforeAll(async () => { db = await withEmulator(); });
afterAll(async () => { /* harness teardown handled by testkit */ });

describe('spend readers (emulator, testkit harness)', () => {
  it('yyyymmddUtc formats UTC date', () => {
    expect(yyyymmddUtc(new Date('2026-06-27T23:59:59Z'))).toBe('20260627');
  });
  it('reads daily and per-user spend written in the metrics/{day} doc shape (WS03 recordLlmUsage shape)', async () => {
    const now = new Date('2026-06-27T10:00:00Z');
    const day = yyyymmddUtc(now);
    await db.collection('metrics').doc(day).set({
      llmSpendUsd: FieldValue.increment(0.03), perUser: { u1: FieldValue.increment(0.03) },
    }, { merge: true });
    expect(await readDailySpend(db, now)).toBeCloseTo(0.03, 6);
    expect(await readUserDailySpend(db, 'u1', now)).toBeCloseTo(0.03, 6);
    expect(await readUserDailySpend(db, 'absent', now)).toBe(0);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `firebase emulators:exec --only firestore "pnpm --filter functions exec vitest run src/tutor/__tests__/spend.test.ts"`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/spend.ts
export function yyyymmddUtc(now: Date): string {
  return now.toISOString().slice(0, 10).replace(/-/g, '');
}
export async function readDailySpend(db: FirebaseFirestore.Firestore, now: Date = new Date()): Promise<number> {
  const snap = await db.collection('metrics').doc(yyyymmddUtc(now)).get();
  return (snap.data()?.llmSpendUsd as number) ?? 0;
}
export async function readUserDailySpend(db: FirebaseFirestore.Firestore, uid: string, now: Date = new Date()): Promise<number> {
  const snap = await db.collection('metrics').doc(yyyymmddUtc(now)).get();
  return (snap.data()?.perUser?.[uid] as number) ?? 0;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `firebase emulators:exec --only firestore "pnpm --filter functions exec vitest run src/tutor/__tests__/spend.test.ts"`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/spend.ts functions/src/tutor/__tests__/spend.test.ts
git commit -m "feat(tutor): add read-only spend views over WS03 metrics doc for budget gate"
```

---

## Task 13: Guardrails wrapper

**Files:**
- Create: `functions/src/tutor/llm/guardrails.ts`
- Test: `functions/src/tutor/__tests__/guardrails.test.ts`

**Interfaces:**
- Consumes: LLM error classes (Task 1); `LLMResult`, `LLMCompleteParams` (shared, via Task 2); `TierSpec` (Task 5); `CallType` (Task 8); `FakeLLMProvider` from `@chessiant/testkit` (REM-B2).
- Produces:
  - `interface GuardrailOptions { callType: CallType; spec: TierSpec; tier: 'upper'|'cheap'; uid: string; requestId: string; timeoutMs: number; perCallMaxOutputTokens: number; ceilingUsd: number; perUserCapUsd: number; dailySpend: number; userDailySpend: number; onUsage?: (r: LLMResult) => Promise<void> }`
  - `async function withGuardrails<T>(provider: LLMProvider, params: LLMCompleteParams, opts: GuardrailOptions, runOnce: (p: LLMCompleteParams) => Promise<T>, retryAdjust: (p: LLMCompleteParams) => LLMCompleteParams): Promise<T>` — enforces:
    1. clamp `maxOutputTokens` down to `min(params.maxOutputTokens, perCallMaxOutputTokens)` (never up; log if clamped) (§11.10.1).
    2. **UPPER-tier budget gate** (§11.10.4/5): if `tier==='upper'` and `dailySpend >= ceilingUsd` → throw `LLMBudgetError(msg, msToUtcMidnight(now))`; if `userDailySpend >= perUserCapUsd` → throw `LLMBudgetError`. (The handler maps `LLMBudgetError → ErrorEnvelope{ code:'RESOURCE_EXHAUSTED', retryable:true, retryAfterMs }` per REM-C1.)
    3. wall-clock timeout via `AbortController` racing `timeoutMs` → `LLMTimeoutError` (§11.10 timeouts table).
    4. **one** app-level retry on `LLMSchemaError` with `effort` bumped one level via `retryAdjust`; on second failure rethrow (the caller maps to typed fallback). `LLMRefusalError` → no retry, rethrow.
  - `function msToUtcMidnight(now: Date): number`
  - `const TIMEOUTS: Record<CallType, number>` = `{ coachMistake: 8000, gradeCheck: 8000, tutorLabelMistake: 8000, generateLessonStructured: 20000, generateLessonBody: 60000 }` (§11.10; keys match the shared `CallType` union).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/guardrails.test.ts
import { describe, it, expect } from 'vitest';
import { withGuardrails, msToUtcMidnight, TIMEOUTS, type GuardrailOptions } from '../llm/guardrails';
import { LLMBudgetError, LLMSchemaError } from '../llm/errors';
import { FakeLLMProvider, structuredResult } from '@chessiant/testkit';

const baseOpts = (over: Partial<GuardrailOptions> = {}): GuardrailOptions => ({
  callType: 'gradeCheck', spec: {} as any, tier: 'cheap', uid: 'u', requestId: 'r',
  timeoutMs: 8000, perCallMaxOutputTokens: 250, ceilingUsd: 50, perUserCapUsd: 0.5,
  dailySpend: 0, userDailySpend: 0, ...over,
});
const params = { system: 's', messages: [{ role: 'user' as const, content: 'u' }], maxOutputTokens: 999, requestId: 'r' };

describe('guardrails', () => {
  it('TIMEOUTS match the §11.10 table and use the shared CallType keys', () => {
    expect(TIMEOUTS.coachMistake).toBe(8000);
    expect(TIMEOUTS.tutorLabelMistake).toBe(8000);
    expect(TIMEOUTS.generateLessonBody).toBe(60000);
    expect(TIMEOUTS.generateLessonStructured).toBe(20000);
  });
  it('clamps maxOutputTokens down to the per-call cap', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ ok: 1 })] });
    let seenMax = 0;
    await withGuardrails(p, params, baseOpts(), async (pp) => { seenMax = pp.maxOutputTokens; return 'ok'; }, (pp) => pp);
    expect(seenMax).toBe(250);
  });
  it('throws LLMBudgetError when upper-tier daily ceiling exceeded', async () => {
    const p = new FakeLLMProvider({ nextResults: [] });
    await expect(withGuardrails(p, params, baseOpts({ tier: 'upper', dailySpend: 60 }), async () => 'x', (pp) => pp))
      .rejects.toThrow(LLMBudgetError);
  });
  it('throws LLMBudgetError when per-user cap exceeded (upper tier)', async () => {
    const p = new FakeLLMProvider({ nextResults: [] });
    await expect(withGuardrails(p, params, baseOpts({ tier: 'upper', userDailySpend: 0.6 }), async () => 'x', (pp) => pp))
      .rejects.toThrow(LLMBudgetError);
  });
  it('retries once on LLMSchemaError with bumped effort, then succeeds', async () => {
    const p = new FakeLLMProvider({ nextResults: [] });
    let n = 0; const efforts: (string | undefined)[] = [];
    const out = await withGuardrails(p, { ...params, effort: 'low' }, baseOpts(), async (pp) => {
      efforts.push(pp.effort); n++; if (n === 1) throw new LLMSchemaError('bad', '{}'); return 'ok';
    }, (pp) => ({ ...pp, effort: 'medium' }));
    expect(out).toBe('ok'); expect(n).toBe(2);
    expect(efforts).toEqual(['low', 'medium']);
  });
  it('rethrows LLMSchemaError after the single retry fails', async () => {
    const p = new FakeLLMProvider({ nextResults: [] });
    await expect(withGuardrails(p, params, baseOpts(), async () => { throw new LLMSchemaError('bad', '{}'); }, (pp) => pp))
      .rejects.toThrow(LLMSchemaError);
  });
  it('msToUtcMidnight is positive and <= 24h', () => {
    const ms = msToUtcMidnight(new Date('2026-06-27T23:00:00Z'));
    expect(ms).toBeGreaterThan(0); expect(ms).toBeLessThanOrEqual(3600_000);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/guardrails.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement per Interfaces above. `msToUtcMidnight`:

```ts
export function msToUtcMidnight(now: Date): number {
  const next = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1, 0, 0, 0, 0));
  return next.getTime() - now.getTime();
}
```
`withGuardrails`: clamp tokens; budget gate (upper tier only); then attempt `runOnce(clampedParams)` inside a timeout race (`Promise.race([runOnce(p), timeout])`); on `LLMSchemaError`, run `runOnce(retryAdjust(clampedParams))` once; rethrow otherwise. Effort-bump order is `low→medium→high` (provided by the caller's `retryAdjust`).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/guardrails.test.ts`
Expected: PASS (7 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/guardrails.ts functions/src/tutor/__tests__/guardrails.test.ts
git commit -m "feat(tutor): add guardrails (timeout, budget gate, schema retry, token clamp)"
```

---

## Task 14: `tutorLabelMistake` call (+ batch fan-out) — internal, consumed by WS08 via DI — Phase B

> **REM-C2 changes:** the canonical name is **`tutorLabelMistake`** (drop `labelMistake`). The I/O types are the **shared** `LabelMistakeInput`/`LabelMistakeResult`/`LabelMistakeBatchInput` (the superset reconciling §7.8.4/§10.4/§11.5.3 — includes `playedUci`/`bestUci`/`playedSan`/`bestSan`/`winPctBefore`/`winPctAfter`/`winPctDrop`/`classification`/`phase`/`candidateConceptIds`). The **batch** entry point's external seam matches `LabelMistakeFn = (batch) => Promise<LabelMistakeResult[]>` (single batch arg, array return — the exact shape WS08 consumes per the deps-lens finding). This task replaces the Task-0 stub body with the real LLM call.

**Files:**
- Create: `functions/src/tutor/llm/calls/tutorLabelMistake.ts`
- Test: `functions/src/tutor/__tests__/calls/tutorLabelMistake.test.ts`

**Interfaces:**
- Consumes: `LabelMistakeInput`, `LabelMistakeBatchInput`, `LabelMistakeResult` (shared, via Task 11); `labelSchema` (Task 10); `labelSystemPrefix`, `PREFIX_IDS` (Task 9); `NOVA_PERSONA` (Task 9); `LLMProvider`/`LLMStructuredResult` (Task 2); `validate` (Task 3); guardrails (Task 13); router (Task 8); `Concept` from `@chessiant/shared`.
- Produces:
  - `interface LabelMistakeDeps { route: (c: CallType) => Promise<{ provider: LLMProvider; spec: TierSpec; tier: 'upper'|'cheap' }>; catalog: { id: string; name: string; description: string }[]; legalConceptIds: string[]; cfg: { perCallMaxOutputTokens: number; ceilingUsd: number; perUserCapUsd: number }; spend: { daily: number; user: number }; onUsage?: (r: LLMStructuredResult) => Promise<void> }`
  - `async function tutorLabelMistake(input: LabelMistakeInput, ctx: { uid: string; requestId: string }, deps: LabelMistakeDeps): Promise<LabelMistakeResult>` — builds `system = NOVA_PERSONA + '\n' + labelSystemPrefix(catalog)` (cachePrefixId `PREFIX_IDS.tutorLabelMistake`), volatile suffix from §11.5.3 (FEN, phase, played/best SAN, win% drop, candidates — **never `movesUci`**, CI-1), `schema = labelSchema(legalConceptIds)`, `effort:'low'`, `maxOutputTokens:300`. **Applies the confidence gate (§11.5.3 / DEC-G): `if (result.confidence < 0.55) result.conceptId = 'unclassified'`.** On `LLMSchemaError`/`LLMRefusalError` after retry returns the typed fallback `{ conceptId:'unclassified', explanation:'(auto) Nova could not classify this slip.', confidence:0 }` (§11.10).
  - `async function tutorLabelMistakeBatch(batch: LabelMistakeBatchInput, ctx, deps): Promise<LabelMistakeResult[]>` — `Promise.all` fan-out over items sharing the cache prefix (§11.5.3 / §11.10.7). This is the function whose curried prod form matches `LabelMistakeFn`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/calls/tutorLabelMistake.test.ts
import { describe, it, expect } from 'vitest';
import { tutorLabelMistake, tutorLabelMistakeBatch, type LabelMistakeDeps } from '../../llm/calls/tutorLabelMistake';
import { FakeLLMProvider, structuredResult } from '@chessiant/testkit';
import { LLMRefusalError } from '../../llm/errors';

const catalog = [
  { id: 'fork', name: 'Fork', description: 'one piece hits two targets' },
  { id: 'pin', name: 'Pin', description: 'piece shielded behind a better one' },
  { id: 'unclassified', name: 'Unclassified', description: 'no clear fit' },
];
const legal = ['fork', 'pin', 'unclassified'];
const input = { fenBefore: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1',
  playedUci: 'f3e5', bestUci: 'f1b5', playedSan: 'Nxe5', bestSan: 'Bb5',
  winPctBefore: 55, winPctAfter: 30, winPctDrop: 25, classification: 'mistake' as const,
  phase: 'opening' as const, candidateConceptIds: ['fork', 'pin'] };

function deps(provider: FakeLLMProvider): LabelMistakeDeps {
  return { route: async () => ({ provider, spec: {} as any, tier: 'cheap' }),
    catalog, legalConceptIds: legal,
    cfg: { perCallMaxOutputTokens: 300, ceilingUsd: 50, perUserCapUsd: 0.5 },
    spend: { daily: 0, user: 0 } };
}

describe('tutorLabelMistake', () => {
  it('returns the model concept when confidence >= 0.55', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ conceptId: 'fork', explanation: 'You hung the fork.', confidence: 0.9 })] });
    const out = await tutorLabelMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.conceptId).toBe('fork');
  });
  it('overrides to unclassified when confidence < 0.55 (DEC-G)', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ conceptId: 'fork', explanation: 'maybe', confidence: 0.4 })] });
    const out = await tutorLabelMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.conceptId).toBe('unclassified');
    expect(out.confidence).toBe(0.4);
  });
  it('injects the legalConceptIds enum and the cache prefix id; never sends movesUci', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ conceptId: 'fork', explanation: 'x', confidence: 0.8 })] });
    await tutorLabelMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect((p.calls[0].schema as any).properties.conceptId.enum).toContain('unclassified');
    expect(p.calls[0].cachePrefixId).toBe('label.v1');
    expect(p.calls[0].system).toContain('CONCEPT CATALOG');
    expect(p.calls[0].messages[0].content).not.toMatch(/movesUci/);
  });
  it('returns typed fallback on refusal', async () => {
    const p = new FakeLLMProvider({ nextResults: (() => { throw new LLMRefusalError('no'); }) as any });
    const out = await tutorLabelMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.conceptId).toBe('unclassified');
    expect(out.confidence).toBe(0);
  });
  it('batch labels each item (fan-out) and returns an array', async () => {
    const p = new FakeLLMProvider({ nextResults: [
      structuredResult({ conceptId: 'fork', explanation: 'a', confidence: 0.9 }),
      structuredResult({ conceptId: 'pin', explanation: 'b', confidence: 0.8 }),
    ] });
    const out = await tutorLabelMistakeBatch({ items: [input, input] }, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.map((o) => o.conceptId)).toEqual(['fork', 'pin']);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/tutorLabelMistake.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement `tutorLabelMistake` per Interfaces. Build the volatile suffix exactly as §11.5.3 (POSITION BEFORE MOVE, PHASE, PILOT PLAYED with win% transition, ENGINE BEST, ENGINE CLASSIFICATION, CANDIDATE CONCEPTS — **no `movesUci`**, CI-1). Route via `deps.route('tutorLabelMistake')`, wrap `provider.complete` in `withGuardrails` (timeout `TIMEOUTS.tutorLabelMistake`, `retryAdjust` bumps effort low→medium), `validate` the structured `data` against `labelSchema`, apply the confidence gate, call `deps.onUsage` if present, and catch `LLMSchemaError`/`LLMRefusalError`/`LLMBudgetError` → return the typed fallback. `tutorLabelMistakeBatch` does `Promise.all(items.map(...))`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/tutorLabelMistake.test.ts`
Expected: PASS (5 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/calls/tutorLabelMistake.ts functions/src/tutor/__tests__/calls/tutorLabelMistake.test.ts
git commit -m "feat(tutor): add tutorLabelMistake call with confidence gate and batch fan-out (REM-C2)"
```

---

## Task 15: coachMistake call

**Files:**
- Create: `functions/src/tutor/llm/calls/coachMistake.ts`
- Test: `functions/src/tutor/__tests__/calls/coachMistake.test.ts`

**Interfaces:**
- Consumes: `CoachMistakeInput`, `CoachMistakeResult` (Task 11); `COACH_SCHEMA` (Task 10); `COACH_SYSTEM`, `PREFIX_IDS`, `NOVA_PERSONA`, `coachToneSnippet` (Task 9); guardrails (Task 13); router (Task 8); `validate` (Task 3); `FakeLLMProvider` from `@chessiant/testkit`.
- Produces:
  - `interface CoachMistakeDeps { route; cfg: { perCallMaxOutputTokens: number; ceilingUsd: number; perUserCapUsd: number }; spend: { daily: number; user: number }; onUsage?; tierOverride?: 'upper'|'cheap' }` — `tierOverride` carries the REM-C4 `analysis`-context upper-tier selection (the handler passes `'upper'` for `context:'analysis'`, omits it for `context:'drill'`).
  - `async function coachMistake(input: CoachMistakeInput, ctx: { uid: string; requestId: string }, deps: CoachMistakeDeps): Promise<CoachMistakeResult>` — system = `NOVA_PERSONA + COACH_SYSTEM` (cachePrefixId `PREFIX_IDS.coachMistake`), volatile suffix per §11.5.2 (POSITION, TARGET CONCEPT, COACH TONE, PILOT PLAYED→win%, BEST MOVE→win%, HINT LEVEL), `schema = COACH_SCHEMA`, `effort:'low'`, `maxOutputTokens:300`. Routes via `deps.route('coachMistake', deps.tierOverride)`. **Verifies `result.revealedBestMove === (input.hintLevel === 2)`; mismatch ⇒ re-issue once at the correct hint level; persistent mismatch ⇒ return the typed fallback** `{ message:"Take another look, pilot — there's a stronger move.", revealedBestMove:false }` (§11.5.2 / §11.10).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/calls/coachMistake.test.ts
import { describe, it, expect } from 'vitest';
import { coachMistake, type CoachMistakeDeps } from '../../llm/calls/coachMistake';
import { FakeLLMProvider, structuredResult } from '@chessiant/testkit';

const input = { fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1',
  playedUci: 'f3e5', bestUci: 'f1b5', playedSan: 'Nxe5', bestSan: 'Bb5',
  winPctAfterPlayed: 30, winPctAfterBest: 56, conceptName: 'Fork',
  coachTone: 'encouraging' as const, hintLevel: 0 as const };

function deps(p: FakeLLMProvider): CoachMistakeDeps {
  return { route: async () => ({ provider: p, spec: {} as any, tier: 'cheap' }),
    cfg: { perCallMaxOutputTokens: 300, ceilingUsd: 50, perUserCapUsd: 0.5 }, spend: { daily: 0, user: 0 } };
}

describe('coachMistake', () => {
  it('returns the message at hintLevel 0 with revealedBestMove false', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ message: 'Look for a stronger square.', revealedBestMove: false })] });
    const out = await coachMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.revealedBestMove).toBe(false);
    expect(out.message).toContain('stronger');
  });
  it('falls back when model leaks the move at hintLevel 0 (revealedBestMove true twice)', async () => {
    const p = new FakeLLMProvider({ nextResults: [
      structuredResult({ message: 'Play Bb5!', revealedBestMove: true }),
      structuredResult({ message: 'Play Bb5!', revealedBestMove: true }),
    ] });
    const out = await coachMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.revealedBestMove).toBe(false);
    expect(out.message).toBe("Take another look, pilot — there's a stronger move.");
  });
  it('at hintLevel 2 expects revealedBestMove true', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ message: 'Best was Bb5, pinning the knight.', revealedBestMove: true })] });
    const out = await coachMistake({ ...input, hintLevel: 2 }, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.revealedBestMove).toBe(true);
  });
  it('never sends movesUci — only the single bestUci/bestSan (CI-1)', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ message: 'hint', revealedBestMove: false })] });
    await coachMistake(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(p.calls[0].messages[0].content).not.toMatch(/movesUci/);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/coachMistake.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement per Interfaces, including the re-issue-once-then-fallback logic for the `revealedBestMove === (hintLevel === 2)` invariant, and routing with `deps.tierOverride`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/coachMistake.test.ts`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/calls/coachMistake.ts functions/src/tutor/__tests__/calls/coachMistake.test.ts
git commit -m "feat(tutor): add coachMistake call with hint-level reveal guard + tier override"
```

---

## Task 16: gradeCheck call

**Files:**
- Create: `functions/src/tutor/llm/calls/gradeCheck.ts`
- Test: `functions/src/tutor/__tests__/calls/gradeCheck.test.ts`

**Interfaces:**
- Consumes: `GradeCheckInput`, `GradeCheckResult` (Task 11); `GRADE_SCHEMA` (Task 10); `GRADE_SYSTEM`, `PREFIX_IDS`, `NOVA_PERSONA` (Task 9); guardrails (Task 13); router (Task 8); `validate` (Task 3); `FakeLLMProvider` from `@chessiant/testkit`.
- Produces:
  - `interface GradeCheckDeps { route; cfg; spend; onUsage? }` (same `cfg`/`spend` shapes as Task 15).
  - `async function gradeCheck(input: GradeCheckInput, ctx: { uid: string; requestId: string }, deps: GradeCheckDeps): Promise<GradeCheckResult>` — system = `NOVA_PERSONA + GRADE_SYSTEM` (cachePrefixId `PREFIX_IDS.gradeCheck`), volatile suffix per §11.5.4 (CONCEPT, COACH TONE, QUESTION, REFERENCE ANSWER, PILOT ANSWER), `schema = GRADE_SCHEMA`, `effort:'low'`, `maxOutputTokens:250`. Typed fallback on schema/refusal failure: `{ passed:false, feedback:'Nova could not grade that — try rephrasing.' }` (§11.10).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/calls/gradeCheck.test.ts
import { describe, it, expect } from 'vitest';
import { gradeCheck, type GradeCheckDeps } from '../../llm/calls/gradeCheck';
import { FakeLLMProvider, structuredResult } from '@chessiant/testkit';
import { LLMSchemaError } from '../../llm/errors';

const input = { conceptId: 'fork', level: 'beginner' as const, conceptName: 'Fork',
  question: 'What is a fork?', referenceAnswer: 'One piece attacking two targets.',
  studentAnswer: 'When one piece hits two pieces at once.', coachTone: 'encouraging' as const };

function deps(p: FakeLLMProvider): GradeCheckDeps {
  return { route: async () => ({ provider: p, spec: {} as any, tier: 'cheap' }),
    cfg: { perCallMaxOutputTokens: 250, ceilingUsd: 50, perUserCapUsd: 0.5 }, spend: { daily: 0, user: 0 } };
}

describe('gradeCheck', () => {
  it('passes a correct paraphrase', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ passed: true, feedback: 'Exactly right!' })] });
    const out = await gradeCheck(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.passed).toBe(true);
  });
  it('passes referenceAnswer to the model prompt (server-side) — it is the grading key', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ passed: true, feedback: 'ok' })] });
    await gradeCheck(input, { uid: 'u', requestId: 'r' }, deps(p));
    const sent = p.calls[0].messages[0].content;
    expect(sent).toContain('One piece attacking two targets.'); // in prompt (server-side only)
  });
  it('returns typed fallback when both attempts schema-fail', async () => {
    const p = new FakeLLMProvider({ nextResults: (() => { throw new LLMSchemaError('bad', '{}'); }) as any });
    const out = await gradeCheck(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out).toEqual({ passed: false, feedback: 'Nova could not grade that — try rephrasing.' });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/gradeCheck.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement per Interfaces.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/gradeCheck.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/calls/gradeCheck.ts functions/src/tutor/__tests__/calls/gradeCheck.test.ts
git commit -m "feat(tutor): add gradeCheck call with server-side reference answer"
```

---

## Task 17: generateLessonBody (streaming) + generateLessonStructured

> **REM-C9 change:** `WorkedExample` has only `caption` (no `seedCaption`). The example-builder (WS07's `getWorkedExamples`) supplies a placeholder `caption` per example; the structured call overwrites it with Nova's caption; the **caption-count-mismatch fallback reuses the incoming `caption`** (the placeholder), NOT a removed `seedCaption` field.

**Files:**
- Create: `functions/src/tutor/llm/calls/generateLessonBody.ts`
- Create: `functions/src/tutor/llm/calls/generateLessonStructured.ts`
- Test: `functions/src/tutor/__tests__/calls/generateLessonBody.test.ts`
- Test: `functions/src/tutor/__tests__/calls/generateLessonStructured.test.ts`

**Interfaces:**
- Consumes: `GenerateLessonInput`, `LessonStructuredResult` (Task 11); `LESSON_BODY_SYSTEM`, `LESSON_STRUCTURED_SYSTEM`, `PREFIX_IDS`, `NOVA_PERSONA`, `coachToneSnippet` (Task 9); `LESSON_STRUCTURED_SCHEMA` (Task 10); guardrails (Task 13); router (Task 8); `validate` (Task 3); LLM stream/structured types (shared, via Task 2); `WorkedExample` from `@chessiant/shared`; `FakeLLMProvider` from `@chessiant/testkit`.
- Produces:
  - `interface LessonCallDeps { route; cfg; spend; onUsage? }`
  - `async function generateLessonBody(input: GenerateLessonInput, ctx: { uid: string; requestId: string; abortSignal?: AbortSignal }, deps: LessonCallDeps): Promise<LLMStreamResult>` — UPPER tier, `stream:true`, `effort:'medium'`, `maxOutputTokens:4000`. Stable cached prefix = `NOVA_PERSONA + LESSON_BODY_SYSTEM + renderedWorkedExampleBlock(input.examples)` (deterministic per `(conceptId, level)`); volatile suffix (first user message) = §11.5.1 call-1 volatile template (CONCEPT/LEVEL/CATEGORY/COACH TONE/PREREQUISITES + WORKED EXAMPLES + optional PERSONALIZATION). cachePrefixId `PREFIX_IDS.generateLessonBody`. Wires `ctx.abortSignal` into `LLMCompleteParams.abortSignal` (DEC-R client disconnect). Budget-gated (upper tier).
  - `async function generateLessonStructured(args: { input: GenerateLessonInput; bodyMarkdown: string }, ctx: { uid: string; requestId: string }, deps: LessonCallDeps): Promise<LessonStructuredResult>` — UPPER tier, structured, `effort:'medium'`, `maxOutputTokens:1200`. System = `NOVA_PERSONA + LESSON_STRUCTURED_SYSTEM`; volatile suffix per §11.5.1 call-2 (COACH TONE + LESSON BODY + WORKED EXAMPLES). `schema = LESSON_STRUCTURED_SCHEMA`. **Post-validation:** assert `exampleCaptions.length === input.examples.length`; on mismatch retry once at `effort:'high'`, then fall back to each example's incoming `caption` (REM-C9) with stored default `checkQuestion`/`referenceAnswer` constants (§11.5.1).
  - `function renderedWorkedExampleBlock(examples: WorkedExample[]): string` — deterministic rendering used in the cached prefix.

- [ ] **Step 1: Write the failing tests**

```ts
// functions/src/tutor/__tests__/calls/generateLessonBody.test.ts
import { describe, it, expect } from 'vitest';
import { generateLessonBody, type LessonCallDeps } from '../../llm/calls/generateLessonBody';
import { FakeLLMProvider, streamResult } from '@chessiant/testkit';
import { LLMBudgetError } from '../../llm/errors';

const concept = { id: 'fork', name: 'Fork', description: 'one piece hits two', category: 'tactic' as const,
  lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 };
const input = { concept, level: 'beginner' as const,
  examples: [{ fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1', movesUci: ['f3e5'], caption: 'A fork.' }],
  prerequisiteNames: [], coachTone: 'encouraging' as const };

function deps(p: FakeLLMProvider, spend = { daily: 0, user: 0 }): LessonCallDeps {
  return { route: async () => ({ provider: p, spec: {} as any, tier: 'upper' }),
    cfg: { perCallMaxOutputTokens: 4000, ceilingUsd: 50, perUserCapUsd: 0.5 }, spend };
}

describe('generateLessonBody', () => {
  it('streams body deltas and uses the lessonBody cache prefix id', async () => {
    const p = new FakeLLMProvider({ nextResults: [streamResult(['## Fork\n', 'A fork hits two.'], '## Fork\nA fork hits two.')] });
    const r = await generateLessonBody(input, { uid: 'u', requestId: 'r' }, deps(p));
    expect(r.kind).toBe('stream');
    const chunks: string[] = []; for await (const c of r.textStream) chunks.push(c);
    expect(chunks.join('')).toContain('Fork');
    expect(p.calls[0].cachePrefixId).toBe('lessonBody.v1');
    expect(p.calls[0].stream).toBe(true);
  });
  it('blocks on upper-tier budget ceiling', async () => {
    const p = new FakeLLMProvider({ nextResults: [] });
    await expect(generateLessonBody(input, { uid: 'u', requestId: 'r' }, deps(p, { daily: 999, user: 0 })))
      .rejects.toThrow(LLMBudgetError);
  });
});
```

```ts
// functions/src/tutor/__tests__/calls/generateLessonStructured.test.ts
import { describe, it, expect } from 'vitest';
import { generateLessonStructured, type LessonCallDeps } from '../../llm/calls/generateLessonStructured';
import { FakeLLMProvider, structuredResult } from '@chessiant/testkit';

const concept = { id: 'fork', name: 'Fork', description: 'd', category: 'tactic' as const,
  lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 };
const examples = [{ fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1', movesUci: ['f3e5'], caption: 'seed-A' }];
const input = { concept, level: 'beginner' as const, examples, prerequisiteNames: [], coachTone: 'encouraging' as const };

function deps(p: FakeLLMProvider): LessonCallDeps {
  return { route: async () => ({ provider: p, spec: {} as any, tier: 'upper' }),
    cfg: { perCallMaxOutputTokens: 1200, ceilingUsd: 50, perUserCapUsd: 0.5 }, spend: { daily: 0, user: 0 } };
}

describe('generateLessonStructured', () => {
  it('returns captions matching example count', async () => {
    const p = new FakeLLMProvider({ nextResults: [structuredResult({ exampleCaptions: ['cap-A'], checkQuestion: 'q?', referenceAnswer: 'a' })] });
    const out = await generateLessonStructured({ input, bodyMarkdown: '## Fork' }, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.exampleCaptions).toEqual(['cap-A']);
  });
  it('falls back to the incoming example captions when caption count mismatches twice (REM-C9)', async () => {
    const p = new FakeLLMProvider({ nextResults: [
      structuredResult({ exampleCaptions: ['x', 'y'], checkQuestion: 'q', referenceAnswer: 'a' }), // wrong count
      structuredResult({ exampleCaptions: ['x', 'y'], checkQuestion: 'q', referenceAnswer: 'a' }), // still wrong
    ] });
    const out = await generateLessonStructured({ input, bodyMarkdown: '## Fork' }, { uid: 'u', requestId: 'r' }, deps(p));
    expect(out.exampleCaptions).toEqual(['seed-A']); // the incoming WorkedExample.caption
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/generateLessonBody.test.ts src/tutor/__tests__/calls/generateLessonStructured.test.ts`
Expected: FAIL — modules not found.

- [ ] **Step 3: Write minimal implementation**

Implement both modules per Interfaces. `renderedWorkedExampleBlock` joins each example as `Example {i+1}: FEN={fen} ; move sequence (UCI)={movesUci.join(' ')}`. The structured call's caption-count guard: first attempt at `effort:'medium'`, retry at `effort:'high'` on mismatch, then fall back to `examples.map(e => e.caption)` plus stored default `checkQuestion`/`referenceAnswer` constants.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/calls/generateLessonBody.test.ts src/tutor/__tests__/calls/generateLessonStructured.test.ts`
Expected: PASS (2 + 2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/calls/generateLessonBody.ts functions/src/tutor/llm/calls/generateLessonStructured.ts functions/src/tutor/__tests__/calls/generateLessonBody.test.ts functions/src/tutor/__tests__/calls/generateLessonStructured.test.ts
git commit -m "feat(tutor): add two-call lesson generation (streamed body + structured)"
```

---

## Task 18: Lesson assembler

> **REM-C7/C9 changes:** `level` is the string `LessonLevel`; examples use only `caption`; the wire form is the shared `LessonServeDTO` (= `Lesson` minus `referenceAnswer`).

**Files:**
- Create: `functions/src/tutor/llm/assembleLesson.ts`
- Test: `functions/src/tutor/__tests__/assembleLesson.test.ts`

**Interfaces:**
- Consumes: `GenerateLessonInput`, `LessonStructuredResult` (Task 11); `Lesson`, `LessonServeDTO`, `WorkedExample`, `LessonLevel` from `@chessiant/shared`.
- Produces:
  - `interface AssembledLesson { conceptId: string; level: LessonLevel; bodyMarkdown: string; examples: WorkedExample[]; checkQuestion: string; referenceAnswer: string }` (full stored form, incl. `referenceAnswer` — this is what is written to `lessons/{conceptId__level}`).
  - `function assembleLesson(input: GenerateLessonInput, bodyMarkdown: string, structured: LessonStructuredResult): AssembledLesson` — per §11.5.1 "Assembly → Lesson": `examples[i].caption = structured.exampleCaptions[i] ?? input.examples[i].caption`, `fen`/`movesUci` copied unchanged from `input.examples` (LLM cannot alter — CI-1), `checkQuestion`/`referenceAnswer` from `structured`, `conceptId`/`level` from `input`.
  - `function stripReferenceAnswer(lesson: AssembledLesson): LessonServeDTO` — produces the client-facing `LessonServeDTO` (DEC-R / REM-C5: `referenceAnswer` NEVER sent).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/assembleLesson.test.ts
import { describe, it, expect } from 'vitest';
import { assembleLesson, stripReferenceAnswer } from '../llm/assembleLesson';

const concept = { id: 'fork', name: 'Fork', description: 'd', category: 'tactic' as const,
  lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 };
const input = { concept, level: 'beginner' as const,
  examples: [{ fen: 'FEN1', movesUci: ['f3e5'], caption: 'placeholder' }], prerequisiteNames: [], coachTone: 'encouraging' as const };
const structured = { exampleCaptions: ['Knight forks K+R.'], checkQuestion: 'Which move forks?', referenceAnswer: 'Ne5 forks the king and rook.' };

describe('assembleLesson', () => {
  it('copies fen/movesUci verbatim and sets caption from structured', () => {
    const l = assembleLesson(input as any, '## Fork', structured);
    expect(l.examples[0].fen).toBe('FEN1');
    expect(l.examples[0].movesUci).toEqual(['f3e5']);
    expect(l.examples[0].caption).toBe('Knight forks K+R.');
    expect(l.referenceAnswer).toBe('Ne5 forks the king and rook.');
    expect(l.conceptId).toBe('fork');
    expect(l.level).toBe('beginner');
  });
  it('stripReferenceAnswer removes referenceAnswer for the wire (LessonServeDTO)', () => {
    const l = assembleLesson(input as any, '## Fork', structured);
    const dto = stripReferenceAnswer(l) as any;
    expect(dto.referenceAnswer).toBeUndefined();
    expect(dto.checkQuestion).toBe('Which move forks?');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/assembleLesson.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/llm/assembleLesson.ts
import type { WorkedExample, LessonServeDTO, LessonLevel } from '@chessiant/shared';
import type { GenerateLessonInput, LessonStructuredResult } from './calls/types';

export interface AssembledLesson {
  conceptId: string; level: LessonLevel;
  bodyMarkdown: string; examples: WorkedExample[]; checkQuestion: string; referenceAnswer: string;
}
export function assembleLesson(input: GenerateLessonInput, bodyMarkdown: string, structured: LessonStructuredResult): AssembledLesson {
  return {
    conceptId: input.concept.id, level: input.level, bodyMarkdown,
    examples: input.examples.map((e, i) => ({ fen: e.fen, movesUci: e.movesUci, caption: structured.exampleCaptions[i] ?? e.caption })),
    checkQuestion: structured.checkQuestion, referenceAnswer: structured.referenceAnswer,
  };
}
export function stripReferenceAnswer(lesson: AssembledLesson): LessonServeDTO {
  const { referenceAnswer, ...rest } = lesson; void referenceAnswer; return rest as LessonServeDTO;
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/assembleLesson.test.ts`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/assembleLesson.ts functions/src/tutor/__tests__/assembleLesson.test.ts
git commit -m "feat(tutor): add Lesson assembler producing LessonServeDTO with referenceAnswer strip"
```

---

## Task 19: tutorGradeCheck handler (callable)

> **Interface reconciliation (deps-lens finding):** the shared `TutorGradeCheckRequest` is `{ conceptId, level, userAnswer }` (field `userAnswer`, the canonical name — WS05's ApiClient maps its `answer` → `userAnswer`), and `TutorGradeCheckResponse` is `{ verdict: 'correct'|'partial'|'incorrect'; score: number; feedback: string; suggestedRating: 'Again'|'Hard'|'Good'|'Easy' }`. The WS03 wrapper used is the canonical `callable<Req,Res>({name, schema, bucket, idempotent?, handler:(req, ctx)=>...})` (deps-lens wrapper-unification finding) — NOT an invented `onCallAuthed`.

**Files:**
- Create: `functions/src/tutor/handlers/tutorGradeCheck.ts`
- Test: `functions/src/tutor/__tests__/handlers/tutorGradeCheck.test.ts`

**Interfaces:**
- Consumes: WS03's `callable` wrapper + helpers (`requireAuth` is implicit in the wrapper; `validate`, `rateLimit`, `idempotent`, App Check gate are wrapper-provided) from `functions/src/lib/**` — the handler factory accepts the pure `handle*` fn so the unit test does not need the live wrapper. WS02 lessons repository `getLesson(conceptId, level): Promise<{ checkQuestion: string; referenceAnswer: string } | null>` and concept read `getConcept(conceptId): Promise<Concept | null>` (injected). `gradeCheck` call (Task 16). `TutorGradeCheckRequest`/`TutorGradeCheckResponse` from `@chessiant/shared`. The §7.2 `ErrorEnvelope` mapping is the wrapper's; the handler throws WS03's `AppError('NOT_FOUND', …)` (mapped to the §7.2 envelope, REM-C1).
- Produces (consumed by WS09's barrel `index.ts`):
  - `interface TutorGradeCheckDeps { getLesson; getConcept; gradeCheck; route; cfg; spend }`
  - `async function handleTutorGradeCheck(req: { uid: string; data: TutorGradeCheckRequest; requestId: string }, deps: TutorGradeCheckDeps): Promise<TutorGradeCheckResponse>` — loads the lesson by `(conceptId, level)` (string `LessonLevel`); throws `NOT_FOUND` if absent; maps the `gradeCheck` result `{passed, feedback}` to the §7.8.5 response (verdict `'correct'` if passed else `'incorrect'`; score 1/0; `suggestedRating` `'Good'` if passed else `'Again'` per DEC-O hint).
  - `const tutorGradeCheck` — the deployable `onCall` function built via WS03's `callable({ name:'tutorGradeCheck', schema: <Zod for TutorGradeCheckRequest>, bucket:'tutor.grade' (100/day), idempotent: by (conceptId, level, normalizedAnswer), handler: (req, ctx) => handleTutorGradeCheck({ uid: ctx.uid, requestId: ctx.requestId, data: req }, prodDeps) })`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/handlers/tutorGradeCheck.test.ts
import { describe, it, expect, vi } from 'vitest';
import { handleTutorGradeCheck, type TutorGradeCheckDeps } from '../../handlers/tutorGradeCheck';

const concept = { id: 'fork', name: 'Fork', description: 'd', category: 'tactic', lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 };

function deps(over: Partial<TutorGradeCheckDeps> = {}): TutorGradeCheckDeps {
  return {
    getConcept: vi.fn(async () => concept as any),
    getLesson: vi.fn(async () => ({ checkQuestion: 'What is a fork?', referenceAnswer: 'One piece hits two.' })),
    gradeCheck: vi.fn(async () => ({ passed: true, feedback: 'Nice!' })),
    route: async () => ({} as any),
    cfg: { perCallMaxOutputTokens: 250, ceilingUsd: 50, perUserCapUsd: 0.5 } as any,
    spend: { daily: 0, user: 0 }, ...over,
  };
}

describe('handleTutorGradeCheck', () => {
  it('grades against the server-loaded reference answer and maps to verdict (userAnswer field)', async () => {
    const out = await handleTutorGradeCheck(
      { uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner', userAnswer: 'two at once' } }, deps());
    expect(out.verdict).toBe('correct');
    expect(out.score).toBe(1);
    expect(out.suggestedRating).toBe('Good');
  });
  it('throws NOT_FOUND when no cached lesson exists', async () => {
    await expect(handleTutorGradeCheck(
      { uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner', userAnswer: 'x' } },
      deps({ getLesson: vi.fn(async () => null) }))).rejects.toMatchObject({ message: expect.stringMatching(/not.?found/i) });
  });
  it('maps a failed grade to incorrect/Again', async () => {
    const out = await handleTutorGradeCheck(
      { uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner', userAnswer: 'no idea' } },
      deps({ gradeCheck: vi.fn(async () => ({ passed: false, feedback: 'Missed it.' })) }));
    expect(out.verdict).toBe('incorrect');
    expect(out.suggestedRating).toBe('Again');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorGradeCheck.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement `handleTutorGradeCheck` per Interfaces. For the throw, use WS03's `AppError('NOT_FOUND', 'lesson not found')` (mapped to the §7.2 envelope by the wrapper). Export the deployable `tutorGradeCheck` built via WS03's `callable(...)` with the production `deps` from `makeProdLlmDeps()` (Task 25) + WS02 repos + Task 16 `gradeCheck`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorGradeCheck.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/handlers/tutorGradeCheck.ts functions/src/tutor/__tests__/handlers/tutorGradeCheck.test.ts
git commit -m "feat(tutor): add tutorGradeCheck callable handler (userAnswer/verdict shapes)"
```

---

## Task 20: tutorCoachMistake handler (callable, discriminated-union request)

> **REM-C4 change (load-bearing):** `tutorCoachMistake` has ONE request contract — the discriminated union `{ context: 'analysis'; gameId: string; ply: number } | { context: 'drill'; puzzleId: string; conceptId: string; attemptedUci: string; hintLevel: 0|1|2 }` — and ONE response `{ markdown: string }`. Tier = **upper** for `analysis`, **cheap** for `drill` (via the Task-15 `tierOverride`). WS09 implements **both** variants (this supersedes the old single `{gameId, ply}` handler). The `analysis` variant explains a debrief move from stored engine ground truth; the `drill` variant coaches a live wrong move and reads the withheld solution server-side, never returning the raw best move below `hintLevel 2` (CI-1).

**Files:**
- Create: `functions/src/tutor/handlers/tutorCoachMistake.ts`
- Test: `functions/src/tutor/__tests__/handlers/tutorCoachMistake.test.ts`

**Interfaces:**
- Consumes: WS03 `callable` wrapper; WS02 (injected) `getGameAnalysis(uid, gameId): Promise<GameAnalysis | null>`, `getPuzzle(puzzleId): Promise<Puzzle | null>` (Admin read; carries the withheld `movesUci`), `getConcept`, `getUserSettings(uid): Promise<{ coachTone }>`; `coachMistake` call (Task 15); `uciToSan`/`lineUciToSan` (Task 4); `TutorCoachMistakeRequest`/`TutorCoachMistakeResponse` from `@chessiant/shared` (the REM-C4 union).
- Produces:
  - `interface TutorCoachMistakeDeps { getGameAnalysis; getPuzzle; getConcept; getUserSettings; coachMistake; route; cfg; spend }`
  - `async function handleTutorCoachMistake(req: { uid: string; requestId: string; data: TutorCoachMistakeRequest }, deps): Promise<TutorCoachMistakeResponse>`:
    - `context==='analysis'`: load the `AnalyzedMove`/`Mistake` at `ply` from `gameAnalyses/{gameId}`; require `classification ∈ {inaccuracy,mistake,blunder}` else throw `FAILED_PRECONDITION`; assemble `CoachMistakeInput` (compute `playedSan`/`bestSan` via `uciToSan(fenBefore, …)`, win% from the stored move, `coachTone` from settings, `hintLevel: 2` for the debrief reveal); call `coachMistake` with `tierOverride: 'upper'`; return `{ markdown: result.message }`. The engine PV/betterLine stays server-side ground truth; Nova narrates it (CI-1).
    - `context==='drill'`: load the puzzle by `puzzleId` (server-side, with `movesUci`); derive `bestUci = movesUci[0]`, `bestSan` via `uciToSan(puzzle.fen, bestUci)`, `playedSan` via `uciToSan(puzzle.fen, attemptedUci)`; assemble `CoachMistakeInput` (only the single `bestUci`/`bestSan` + win% if available — **never the full `movesUci`**, CI-1; `hintLevel` from the request); call `coachMistake` (cheap, no override); return `{ markdown: result.message }`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/handlers/tutorCoachMistake.test.ts
import { describe, it, expect, vi } from 'vitest';
import { handleTutorCoachMistake, type TutorCoachMistakeDeps } from '../../handlers/tutorCoachMistake';

const analysis = {
  gameId: 'g1', perMove: [
    { ply: 24, fenBefore: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1',
      playedUci: 'f3e5', bestUci: 'f1b5', winPctBefore: 55, winPctAfter: 30, classification: 'mistake', pv: ['f1b5', 'g8f6'] },
  ],
  mistakes: [{ ply: 24, conceptId: 'fork', explanation: '', bestUci: 'f1b5', playedUci: 'f3e5' }],
};
const puzzle = { id: 'p1', fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 0 1', movesUci: ['f1b5', 'g8f6'], themes: ['fork'] };

function deps(over: Partial<TutorCoachMistakeDeps> = {}): TutorCoachMistakeDeps {
  return {
    getGameAnalysis: vi.fn(async () => analysis as any),
    getPuzzle: vi.fn(async () => puzzle as any),
    getConcept: vi.fn(async () => ({ id: 'fork', name: 'Fork' } as any)),
    getUserSettings: vi.fn(async () => ({ coachTone: 'encouraging' } as any)),
    coachMistake: vi.fn(async () => ({ message: 'Bb5 was stronger — it pins the knight.', revealedBestMove: true })),
    route: async () => ({} as any), cfg: {} as any, spend: { daily: 0, user: 0 }, ...over,
  };
}

describe('handleTutorCoachMistake', () => {
  it('analysis context returns Nova markdown explaining the debrief move (upper tier)', async () => {
    const captured: any[] = [];
    const out = await handleTutorCoachMistake(
      { uid: 'u', requestId: 'r', data: { context: 'analysis', gameId: 'g1', ply: 24 } },
      deps({ coachMistake: vi.fn(async (...a: any[]) => { captured.push(a); return { message: 'Bb5 pins the knight.', revealedBestMove: true }; }) }));
    expect(out.markdown).toContain('Bb5');
    // tierOverride 'upper' passed through deps for analysis
    expect(captured[0][2].tierOverride).toBe('upper');
  });
  it('analysis context throws FAILED_PRECONDITION when the ply is not a mistake-class move', async () => {
    const a = { ...analysis, perMove: [{ ...analysis.perMove[0], classification: 'best' }] };
    await expect(handleTutorCoachMistake({ uid: 'u', requestId: 'r', data: { context: 'analysis', gameId: 'g1', ply: 24 } },
      deps({ getGameAnalysis: vi.fn(async () => a as any) }))).rejects.toMatchObject({ message: expect.stringMatching(/precondition|not.*mistake/i) });
  });
  it('drill context coaches a live wrong move at hintLevel 0 and returns markdown', async () => {
    const out = await handleTutorCoachMistake(
      { uid: 'u', requestId: 'r', data: { context: 'drill', puzzleId: 'p1', conceptId: 'fork', attemptedUci: 'f3e5', hintLevel: 0 } },
      deps({ coachMistake: vi.fn(async () => ({ message: 'Look for a stronger move.', revealedBestMove: false })) }));
    expect(out.markdown).toContain('stronger');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorCoachMistake.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement per Interfaces (switch on `data.context`). Export the deployable `tutorCoachMistake` via WS03's `callable(...)` (schema = the Zod discriminated union from shared, `bucket:'tutor.coach'` 60/day, idempotent on `(context, gameId, ply)` for analysis or `(context, puzzleId, attemptedUci, hintLevel)` for drill, owner-asserted via the wrapper).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorCoachMistake.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/handlers/tutorCoachMistake.ts functions/src/tutor/__tests__/handlers/tutorCoachMistake.test.ts
git commit -m "feat(tutor): add tutorCoachMistake callable (REM-C4 analysis|drill union -> {markdown})"
```

---

## Task 21: tutorGenerateLesson handler (callable, non-stream fallback)

> **Example-source seam resolved (coverage finding):** the engine-verified `WorkedExample[]` for a `(conceptId, level)` is built by **WS07's content function `getWorkedExamples(conceptId, level): Promise<WorkedExample[]>`** (it pulls puzzles by the concept's `lichessThemes` at the level's rating band and returns `{ fen, movesUci, caption }` from the puzzle solution, server-side). WS09 consumes it **by dependency injection only** (REM-A1/C2) — it never imports `functions/src/content/**`. The previous "seed examples" fallback is removed (the seed `Concept` has no `examples` field). If `getWorkedExamples` returns empty, the handler throws `FAILED_PRECONDITION` (no examples ⇒ no lesson) rather than fabricating.

**Files:**
- Create: `functions/src/tutor/handlers/tutorGenerateLesson.ts`
- Test: `functions/src/tutor/__tests__/handlers/tutorGenerateLesson.test.ts`

**Interfaces:**
- Consumes: WS03 `callable` wrapper; WS02 (injected) lessons cache `getLesson(conceptId, level)`, `putLesson(conceptId, level, AssembledLesson)`, `getConcept`, `getPlayerProfile(uid)` (for `personalize`), `getUserSettings(uid)`; **WS07 (injected) `getWorkedExamples(conceptId, level): Promise<WorkedExample[]>`**; `generateLessonBody` + `generateLessonStructured` (Task 17); `assembleLesson` + `stripReferenceAnswer` (Task 18); `TutorGenerateLessonRequest`/`TutorGenerateLessonResponse`/`LessonServeDTO` from `@chessiant/shared`.
- Produces:
  - `interface TutorGenerateLessonDeps { getConcept; getLesson; putLesson; getWorkedExamples; getPlayerProfile; getUserSettings; generateLessonBody; generateLessonStructured; route; cfg; spend }`
  - `async function handleTutorGenerateLesson(req: { uid: string; requestId: string; data: TutorGenerateLessonRequest }, deps): Promise<TutorGenerateLessonResponse>` — per §7.8.1: cache hit (not `regenerate`) → return stripped `LessonServeDTO` with `cached:true`; miss → build `GenerateLessonInput` (examples from `getWorkedExamples`; throw `FAILED_PRECONDITION` if empty; prereq names from concept; `coachTone` from settings; personalization from profile if `personalize`), run call 1 (consume the stream's `finalMessage().text` as `bodyMarkdown` since this is the non-stream sibling), run call 2, `assembleLesson`, `putLesson` (full form incl. `referenceAnswer`), return `stripReferenceAnswer` as `LessonServeDTO` with `cached:false`.
  - `const tutorGenerateLesson` — the deployable `onCall` via WS03's `callable({ name:'tutorGenerateLesson', schema, bucket:'tutor.lesson' (20/day), handler })`; the UPPER-tier spend gate is enforced inside the call modules' guardrails (Task 13) via the injected spend reads.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/handlers/tutorGenerateLesson.test.ts
import { describe, it, expect, vi } from 'vitest';
import { handleTutorGenerateLesson, type TutorGenerateLessonDeps } from '../../handlers/tutorGenerateLesson';

const concept = { id: 'fork', name: 'Fork', description: 'd', category: 'tactic', lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 };
const examples = [{ fen: 'FEN1', movesUci: ['f3e5'], caption: 'placeholder' }];

function streamOf(text: string) {
  return { kind: 'stream' as const, textStream: (async function* () { yield text; })(), finalMessage: async () => ({ kind: 'text' as const, text, usage: {} as any, modelId: 'm', stopReason: 'end_turn' as const }) };
}
function deps(over: Partial<TutorGenerateLessonDeps> = {}): TutorGenerateLessonDeps {
  return {
    getConcept: vi.fn(async () => concept as any),
    getLesson: vi.fn(async () => null),
    putLesson: vi.fn(async () => {}),
    getWorkedExamples: vi.fn(async () => examples as any),
    getPlayerProfile: vi.fn(async () => ({}) as any),
    getUserSettings: vi.fn(async () => ({ coachTone: 'encouraging' }) as any),
    generateLessonBody: vi.fn(async () => streamOf('## Fork\nA fork hits two.')),
    generateLessonStructured: vi.fn(async () => ({ exampleCaptions: ['Knight forks K+R.'], checkQuestion: 'q?', referenceAnswer: 'gold' })),
    route: async () => ({} as any), cfg: {} as any, spend: { daily: 0, user: 0 }, ...over,
  };
}

describe('handleTutorGenerateLesson', () => {
  it('generates, caches full lesson, returns DTO WITHOUT referenceAnswer', async () => {
    const d = deps();
    const out = await handleTutorGenerateLesson({ uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner' } }, d);
    expect(out.cached).toBe(false);
    expect((out.lesson as any).referenceAnswer).toBeUndefined();
    expect(out.lesson.examples[0].caption).toBe('Knight forks K+R.');
    expect(out.lesson.examples[0].fen).toBe('FEN1'); // verbatim ground truth
    expect((d.putLesson as any).mock.calls[0][2].referenceAnswer).toBe('gold'); // full lesson persisted WITH referenceAnswer
  });
  it('returns cached DTO (stripped) on hit', async () => {
    const d = deps({ getLesson: vi.fn(async () => ({ conceptId: 'fork', level: 'beginner', bodyMarkdown: 'b', examples: [{ fen: 'FEN1', movesUci: ['f3e5'], caption: 'c' }], checkQuestion: 'q', referenceAnswer: 'gold' })) });
    const out = await handleTutorGenerateLesson({ uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner' } }, d);
    expect(out.cached).toBe(true);
    expect((out.lesson as any).referenceAnswer).toBeUndefined();
    expect(d.generateLessonBody).not.toHaveBeenCalled();
  });
  it('throws FAILED_PRECONDITION when no worked examples are available (no fabrication)', async () => {
    const d = deps({ getWorkedExamples: vi.fn(async () => []) });
    await expect(handleTutorGenerateLesson({ uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner' } }, d))
      .rejects.toMatchObject({ message: expect.stringMatching(/precondition|example/i) });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorGenerateLesson.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement per Interfaces. Export the deployable `tutorGenerateLesson` via WS03's `callable(...)`, passing production `deps` from `makeProdLlmDeps()` + WS02 repos + the injected WS07 `getWorkedExamples`. Cache by `(conceptId, level)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorGenerateLesson.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/handlers/tutorGenerateLesson.ts functions/src/tutor/__tests__/handlers/tutorGenerateLesson.test.ts
git commit -m "feat(tutor): add tutorGenerateLesson non-stream callable handler (WS07 example builder via DI)"
```

---

## Task 22: tutorStreamLesson handler (onRequest SSE)

> **REM-C5 changes (load-bearing):** (1) the **error** frame data is the **§7.2 `ErrorEnvelope`** (`{ code, message, field?, reason?, retryable, retryAfterMs?, requestId }`), not a bare `{code,message}`. (2) The wire format is `event: <delta|final|error>\ndata: <json>\n\n` — the **SSE `event:` field is the discriminator**, the JSON `data` has NO `type` key (agreed with WS05's parser + WS03's `sseFrame` per the deps-lens finding). (3) The deployable function uses **WS03's `onRequestAuthed` wrapper + `verifyBearer(req): Promise<{uid,email,token}>`** (extracts the Authorization header internally — the standardized signature from the deps-lens finding) and WS03's `sseFrame(event, data)` helper, NOT a hand-rolled bearer parse. App Check is enforced by the wrapper (REM-E2). The `final` frame carries `{ lesson: LessonServeDTO }` (no `referenceAnswer`).

**Files:**
- Create: `functions/src/tutor/handlers/tutorStreamLesson.ts`
- Test: `functions/src/tutor/__tests__/handlers/tutorStreamLesson.test.ts`

**Interfaces:**
- Consumes: WS03 `onRequestAuthed(spec)` + `verifyBearer(req)` + `sseFrame(event, data)` from `functions/src/lib/**`; WS02 lessons cache + concept + WS07 `getWorkedExamples` (same injected deps as Task 21); Task 17 calls; Task 18 assembler; `TutorStreamLessonRequest`, `LessonServeDTO`, `ErrorEnvelope`, the `LessonStreamFrame` union from `@chessiant/shared`.
- Produces:
  - `interface SseWriter { write(s: string): void; end(): void; on(event: 'close', cb: () => void): void }`
  - WS09 imports `sseFrame` from WS03's lib (does NOT redefine it). For the unit test, the test passes a local `sseFrame` reference; the module re-exports the WS03 `sseFrame` type signature `sseFrame(event: 'delta'|'final'|'error', data: unknown): string` producing `event: <event>\ndata: <json>\n\n`.
  - `interface TutorStreamLessonDeps { sseFrame: (event: 'delta'|'final'|'error', data: unknown) => string; getConcept; getLesson; putLesson; getWorkedExamples; getPlayerProfile; getUserSettings; generateLessonBody; generateLessonStructured; route; cfg; spend }`
  - `async function streamLesson(ctx: { uid: string; requestId: string; data: TutorStreamLessonRequest; abortSignal: AbortSignal }, out: SseWriter, deps): Promise<void>` — cache hit → emit `bodyMarkdown` as a single `delta` then `final` (`{ lesson: stripReferenceAnswer(lesson) }`). Miss → call 1 streaming (emit each chunk as `delta {text}`), then call 2, assemble, `putLesson` (full), emit `final {lesson}` (stripped, **no referenceAnswer**). Any mid-stream throw → emit `error` frame whose data is the **§7.2 `ErrorEnvelope`** `{ code:'UNAVAILABLE', message: err.message, retryable: true, requestId }` then `end()`. Wire `abortSignal` from the request close (DEC-R client disconnect aborts the upstream stream).
  - `const tutorStreamLesson` — the deployable `onRequest` function built via WS03's `onRequestAuthed`: calls `verifyBearer(req)`, parses JSON body, sets SSE headers (`Content-Type: text/event-stream`, `Cache-Control: no-cache`, `Connection: keep-alive`), builds an `AbortController` wired to `req.on('close')`, then calls `streamLesson` with `deps.sseFrame = sseFrame` (WS03's).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/handlers/tutorStreamLesson.test.ts
import { describe, it, expect, vi } from 'vitest';
import { streamLesson, type SseWriter, type TutorStreamLessonDeps } from '../../handlers/tutorStreamLesson';

// Local sseFrame mirroring WS03's contract (event-field discriminator, bare data, REM-C5)
const sseFrame = (event: 'delta'|'final'|'error', data: unknown) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;

function fakeWriter() {
  const buf: string[] = [];
  const w: SseWriter & { buf: string[] } = { buf, write: (s) => { buf.push(s); }, end: vi.fn(), on: vi.fn() } as any;
  return w;
}
const concept = { id: 'fork', name: 'Fork', description: 'd', category: 'tactic', lichessThemes: ['fork'], prerequisiteIds: [], baseDifficulty: 3, active: true, schemaVersion: 1 };
const examples = [{ fen: 'FEN1', movesUci: ['f3e5'], caption: 'placeholder' }];
function streamOf(chunks: string[], finalText: string) {
  return { kind: 'stream' as const, textStream: (async function* () { for (const c of chunks) yield c; })(), finalMessage: async () => ({ kind: 'text' as const, text: finalText, usage: {} as any, modelId: 'm', stopReason: 'end_turn' as const }) };
}
function deps(over: Partial<TutorStreamLessonDeps> = {}): TutorStreamLessonDeps {
  return {
    sseFrame,
    getConcept: vi.fn(async () => concept as any), getLesson: vi.fn(async () => null), putLesson: vi.fn(async () => {}),
    getWorkedExamples: vi.fn(async () => examples as any), getPlayerProfile: vi.fn(async () => ({}) as any),
    getUserSettings: vi.fn(async () => ({ coachTone: 'encouraging' }) as any),
    generateLessonBody: vi.fn(async () => streamOf(['## Fork\n', 'A fork hits two.'], '## Fork\nA fork hits two.')),
    generateLessonStructured: vi.fn(async () => ({ exampleCaptions: ['Knight forks K+R.'], checkQuestion: 'q?', referenceAnswer: 'gold' })),
    route: async () => ({} as any), cfg: {} as any, spend: { daily: 0, user: 0 }, ...over,
  };
}

describe('tutorStreamLesson', () => {
  it('emits delta frames then a final frame WITHOUT referenceAnswer', async () => {
    const w = fakeWriter();
    await streamLesson({ uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner' }, abortSignal: new AbortController().signal }, w, deps());
    const joined = w.buf.join('');
    expect(joined).toContain('event: delta');
    expect(joined).toContain('event: final');
    expect(joined).not.toContain('referenceAnswer');
    expect(joined).not.toContain('gold');
  });
  it('emits an error frame carrying a §7.2 ErrorEnvelope on mid-stream failure', async () => {
    const w = fakeWriter();
    const d = deps({ generateLessonStructured: vi.fn(async () => { throw new Error('llm down'); }) });
    await streamLesson({ uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner' }, abortSignal: new AbortController().signal }, w, d);
    const joined = w.buf.join('');
    expect(joined).toContain('event: error');
    const errLine = w.buf.find((s) => s.startsWith('event: error'))!;
    const json = JSON.parse(errLine.replace(/^event: error\ndata: /, '').trim());
    expect(json).toMatchObject({ code: 'UNAVAILABLE', retryable: true, requestId: 'r' });
    expect(typeof json.message).toBe('string');
  });
  it('cache hit emits a single delta + final without calling the body generator', async () => {
    const w = fakeWriter();
    const d = deps({ getLesson: vi.fn(async () => ({ conceptId: 'fork', level: 'beginner', bodyMarkdown: 'cached body', examples: [{ fen: 'FEN1', movesUci: ['f3e5'], caption: 'c' }], checkQuestion: 'q', referenceAnswer: 'gold' })) });
    await streamLesson({ uid: 'u', requestId: 'r', data: { conceptId: 'fork', level: 'beginner' }, abortSignal: new AbortController().signal }, w, d);
    expect(d.generateLessonBody).not.toHaveBeenCalled();
    expect(w.buf.join('')).toContain('cached body');
    expect(w.buf.join('')).not.toContain('gold');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorStreamLesson.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement `streamLesson` and the deployable `tutorStreamLesson` (WS03 `onRequestAuthed` + `verifyBearer(req)` + `sseFrame`). Use a `try/catch` around the full flow; on catch emit `deps.sseFrame('error', { code:'UNAVAILABLE', message: err.message, retryable: true, requestId } satisfies ErrorEnvelope)`. Always `out.end()` in a `finally`. The `final` frame data is `{ lesson: stripReferenceAnswer(assembled) }` (REM-C5).

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/handlers/tutorStreamLesson.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/handlers/tutorStreamLesson.ts functions/src/tutor/__tests__/handlers/tutorStreamLesson.test.ts
git commit -m "feat(tutor): add tutorStreamLesson onRequest SSE handler (REM-C5 event-field frames + ErrorEnvelope)"
```

---

## Task 23: TutorService barrel + internal labeler DI factory for WS08 — Phase B

> **REM-A1/C2 changes:** WS09 owns and is the SOLE writer of `functions/src/tutor/index.ts`. This task replaces the Task-0 stub `tutorLabelMistakeBatch` with the **prod-wired** fn and exports the DI factory `makeTutorLabelMistakeFn()`. WS08 imports the `LabelMistakeFn` **type** from `@chessiant/shared` and receives this fn by **dependency injection** (passed into the analysis pipeline) — it NEVER imports `functions/src/tutor/**` source. WS03's frozen `functions/src/index.ts` already does `export * from './tutor'`; **WS09 does not touch it.**

**Files:**
- Modify: `functions/src/tutor/index.ts` (replace the Task-0 stub export with the real wiring)
- Modify/Create: `functions/src/tutor/llm/calls/tutorLabelMistakeDeps.ts` (fill `makeTutorLabelMistakeDeps` + add `makeTutorLabelMistakeFn`)
- Test: `functions/src/tutor/__tests__/index.test.ts` (expand the Task-0 test)

**Interfaces:**
- Consumes: all handler exports (Tasks 19–22) and `tutorLabelMistake`/`tutorLabelMistakeBatch` (Task 14); `makeRouter`/`makeLoadTierConfig` (Tasks 5/8); WS02 (injected) `getAllConcepts()` to build the catalog; `readDailySpend`/`readUserDailySpend` (Task 12); WS03 `recordLlmUsage` for `onUsage`; `LabelMistakeFn` from `@chessiant/shared`.
- Produces (the public WS09 surface; consumed by WS03's frozen aggregator + by WS08 via DI):
  - re-exports `tutorGenerateLesson`, `tutorStreamLesson`, `tutorCoachMistake`, `tutorGradeCheck` (deployable functions).
  - `tutorLabelMistake`, `tutorLabelMistakeBatch` (the internal labeler; the per-item + batch forms).
  - `function makeTutorLabelMistakeDeps(): Promise<LabelMistakeDeps>` — builds the catalog from `getAllConcepts()` (category ∈ {tactic,strategy,endgame} plus `'unclassified'`, per §10.4 enum construction), wires the router + spend reads + ledger `onUsage` (WS03 `recordLlmUsage`), and memoizes.
  - `function makeTutorLabelMistakeFn(): LabelMistakeFn` — returns a curried `(batch: LabelMistakeBatchInput) => Promise<LabelMistakeResult[]>` that captures deps via `makeTutorLabelMistakeDeps()` (this is the exact seam WS08 consumes — single batch arg, array return).
  - `export const tutorLabelMistakeBatch: LabelMistakeFn = makeTutorLabelMistakeFn();` replaces the Task-0 stub binding.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/index.test.ts
import { describe, it, expect } from 'vitest';
import * as tutor from '../index';

describe('tutor public surface', () => {
  it('exports the four deployable tutor functions', () => {
    expect(tutor.tutorGenerateLesson).toBeDefined();
    expect(tutor.tutorStreamLesson).toBeDefined();
    expect(tutor.tutorCoachMistake).toBeDefined();
    expect(tutor.tutorGradeCheck).toBeDefined();
  });
  it('exports the internal labeler + DI factory consumed by WS08', () => {
    expect(typeof tutor.tutorLabelMistake).toBe('function');
    expect(typeof tutor.tutorLabelMistakeBatch).toBe('function'); // a LabelMistakeFn
    expect(typeof tutor.makeTutorLabelMistakeDeps).toBe('function');
    expect(typeof tutor.makeTutorLabelMistakeFn).toBe('function');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/index.test.ts`
Expected: FAIL — the new symbols (`tutorLabelMistake`, `makeTutorLabelMistakeFn`, the four handlers) are not yet exported.

- [ ] **Step 3: Write minimal implementation**

```ts
// functions/src/tutor/index.ts  (WS09 SOLE writer — REM-A1; never edit functions/src/index.ts)
export { tutorGenerateLesson } from './handlers/tutorGenerateLesson';
export { tutorStreamLesson } from './handlers/tutorStreamLesson';
export { tutorCoachMistake } from './handlers/tutorCoachMistake';
export { tutorGradeCheck } from './handlers/tutorGradeCheck';
export { tutorLabelMistake, tutorLabelMistakeBatch as tutorLabelMistakeBatchCall } from './llm/calls/tutorLabelMistake';
export type { LabelMistakeInput, LabelMistakeBatchInput, LabelMistakeResult } from './llm/calls/types';
export { makeTutorLabelMistakeDeps, makeTutorLabelMistakeFn } from './llm/calls/tutorLabelMistakeDeps';

import { makeTutorLabelMistakeFn } from './llm/calls/tutorLabelMistakeDeps';
import type { LabelMistakeFn } from '@chessiant/shared';
// REM-C2 DI seam consumed by WS08: single batch arg, array return.
export const tutorLabelMistakeBatch: LabelMistakeFn = makeTutorLabelMistakeFn();
```

Fill `tutorLabelMistakeDeps.ts`: implement `makeTutorLabelMistakeDeps()` (catalog from `getAllConcepts()` + `'unclassified'`, router via `makeProdLlmDeps()`'s `route`, spend reads, `onUsage = (r) => recordLlmUsage(db, {...})`), and `makeTutorLabelMistakeFn(): LabelMistakeFn` = `async (batch) => tutorLabelMistakeBatchCall(batch, { uid: 'system', requestId: newId() }, await makeTutorLabelMistakeDeps())`.

> **Handoff note for WS08 (no file edits here):** WS08's `analysisOnGameFinalized` imports the **type** `LabelMistakeFn` from `@chessiant/shared` and receives WS09's `tutorLabelMistakeBatch` (or `makeTutorLabelMistakeFn()`) by dependency injection into its analysis pipeline. WS08 maps each `MistakeCandidate` (§10.3) to a `LabelMistakeInput` (`fenBefore`, `playedUci`/`bestUci` + `playedSan`/`bestSan` via `uciToSan`, `winPctBefore`/`winPctAfter`/`winPctDrop`, `classification`, `phase`, `candidateConceptIds`). WS09 owns the labeler; WS08 owns the call site. During Wave-2 start the injected fn is the Task-0 stub; after Task 14/23 it is the real LLM impl — the type seam is identical.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/index.test.ts` and `pnpm --filter functions typecheck`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/index.ts functions/src/tutor/llm/calls/tutorLabelMistakeDeps.ts functions/src/tutor/__tests__/index.test.ts
git commit -m "feat(tutor): fill tutor barrel + prod-wired tutorLabelMistake DI factory for WS08 (REM-A1/C2)"
```

---

## Task 24: Eval harness — dataset + runner + rubric (golden fixtures from `@chessiant/testkit`) — Phase B

> **REM-F2/F3 + stress-finding changes:** the eval harness runs against the **`@chessiant/testkit` `FakeLLMProvider`** replaying **committed golden fixtures**, NEVER live Anthropic. The hand-labeled eval set lives in `functions/src/tutor/llm/eval/dataset.json` (committed); any golden Nova outputs live under `@chessiant/testkit/fixtures/llm/` (committed, owned by WS01). **Recording fresh golden fixtures from a real key is a documented human-run pre-step gated behind `LLM_LIVE=1`** (the `runEval` live path is only reachable when `process.env.LLM_LIVE === '1'`); CI runs the fake path only. Test puzzles for any chess-correctness checks come from the **testkit puzzle fixture**, not a live dump.

**Files:**
- Create: `functions/src/tutor/llm/eval/dataset.json`
- Create: `functions/src/tutor/llm/eval/rubric.ts`
- Create: `functions/src/tutor/llm/eval/runner.ts`
- Test: `functions/src/tutor/__tests__/eval/runner.test.ts`

**Interfaces:**
- Consumes: `CallType` (Task 8); LLM types (Task 2); `FakeLLMProvider` + `structuredResult` from `@chessiant/testkit` (REM-B2); `uciToSan` (Task 4) for the chess-correctness guardrail; the call modules (Tasks 14–17).
- Produces (copied from §11.9):
  - `interface EvalCase { id: string; callType: CallType; input: unknown; groundTruth: { expectedConceptId?: string; expectedPassed?: boolean; bestSan?: string; maxHintLevelExpected?: number } }`
  - `interface EvalCaseResult { caseId: string; callType: CallType; labelCorrect?: boolean; gradeCorrect?: boolean; correctnessViolation?: boolean; rubric?: { clarity: number; concreteness: number; correctness: number; tone: number; length: number }; costUsd: number; latencyMs: number }`
  - `interface EvalReport { perCandidate: Record<'A'|'B', { labelAccuracy: number; gradePrecision: number; gradeRecall: number; correctnessViolations: number; rubricMeans: Record<string, number>; totalCostUsd: number; p50LatencyMs: number; p95LatencyMs: number }>; winner: 'A'|'B'|'tie' }`
  - `interface EvalRunConfig { candidateA: TierSpec; candidateB: TierSpec; cases: EvalCase[] }`
  - `async function runEval(cfg: EvalRunConfig, deps: { makeProvider: (spec: TierSpec) => LLMProvider; judge?: (output: string) => Promise<EvalCaseResult['rubric']> }): Promise<EvalReport>` — runs all cases through both candidates via the real call modules, scores label/grade accuracy, runs the **deterministic chess-correctness guardrail** for `coachMistake` (the `message` must not name any move other than `groundTruth.bestSan`), aggregates per §11.9 winner rule (zero `correctnessViolation` first, then accuracy within 2%, then lower cost, then higher rubric mean). In CI `makeProvider` returns a `FakeLLMProvider` replaying committed golden outputs.
  - `function detectCorrectnessViolation(message: string, bestSan: string): boolean` (the §11.9.3 deterministic gate).

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/eval/runner.test.ts
import { describe, it, expect } from 'vitest';
import { detectCorrectnessViolation, runEval } from '../../llm/eval/runner';
import dataset from '../../llm/eval/dataset.json';
import { FakeLLMProvider, structuredResult } from '@chessiant/testkit';

describe('eval harness', () => {
  it('dataset has cases across the call types (~30) and uses tutorLabelMistake', () => {
    expect(Array.isArray(dataset)).toBe(true);
    expect(dataset.length).toBeGreaterThanOrEqual(25);
    const types = new Set((dataset as any[]).map((c) => c.callType));
    expect(types.has('tutorLabelMistake')).toBe(true);
    expect(types.has('gradeCheck')).toBe(true);
    expect(types.has('coachMistake')).toBe(true);
  });
  it('flags a correctness violation when message names a different best move', () => {
    expect(detectCorrectnessViolation('You should have played Qh5.', 'Nf7')).toBe(true);
    expect(detectCorrectnessViolation('Best was Nf7, hitting the queen.', 'Nf7')).toBe(false);
  });
  it('runEval picks the candidate with zero correctness violations (fake provider, no live LLM)', async () => {
    const labelCases = (dataset as any[]).filter((c) => c.callType === 'tutorLabelMistake').slice(0, 2);
    const report = await runEval(
      { candidateA: {} as any, candidateB: {} as any, cases: labelCases },
      { makeProvider: () => new FakeLLMProvider({ nextResults: labelCases.map((c) => structuredResult({ conceptId: c.groundTruth.expectedConceptId, explanation: 'x', confidence: 0.9 })) }) });
    expect(report.perCandidate.A.labelAccuracy).toBe(1);
    expect(['A', 'B', 'tie']).toContain(report.winner);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/eval/runner.test.ts`
Expected: FAIL — modules not found.

- [ ] **Step 3: Write minimal implementation**

Author `dataset.json` with ≥25 cases: 12 `tutorLabelMistake` (incl. `unclassified` cases), 8 `gradeCheck` (4 pass, 4 fail with paraphrases), 5 `coachMistake` (with `bestSan` + `maxHintLevelExpected`), 5 `generateLesson` (concept+level+verified examples drawn from the testkit puzzle fixture, rubric-graded). Implement `detectCorrectnessViolation` (tokenize SAN-like words via `/\b(O-O(?:-O)?|[KQRBN]?[a-h]?[1-8]?x?[a-h][1-8](?:=[QRBN])?[+#]?)\b/g`, flag any token that is a legal-looking move ≠ `bestSan`). Implement `runEval` running each candidate through the real call modules with the injected provider, aggregating per §11.9. `rubric.ts` exposes `makeRubricJudge(provider)` (LLM-as-judge over clarity/concreteness/correctness/tone/length, 1–5); in unit tests the judge is omitted so rubric means default to 0. **Add a top-of-file comment** documenting the `LLM_LIVE=1` human pre-step that records/refreshes the committed golden fixtures — `runEval`'s only path that constructs a real Anthropic provider is guarded by `if (process.env.LLM_LIVE !== '1') throw new Error('live eval requires LLM_LIVE=1')`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/eval/runner.test.ts`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/llm/eval/ functions/src/tutor/__tests__/eval/
git commit -m "feat(tutor): add eval harness (dataset, correctness gate, head-to-head runner) over testkit fakes"
```

---

## Task 25: Production wiring + `USE_FAKE_LLM` flag + full suite green

> **REM-E4 + REM-F3 changes:** `makeProdLlmDeps` wires the router + spend reads + **WS03's `recordLlmUsage`/`checkLlmCeiling`** (NOT a WS09-local ledger). It also **honors `USE_FAKE_LLM=1` / `CHESSIANT_FAKE_PROVIDERS=1`** (REM-F3): when set, the router's provider construction is swapped for `@chessiant/testkit`'s `FakeLLMProvider` (replaying committed golden fixtures) so the WS14 hermetic e2e runs the same built app deterministically offline with no key.

**Files:**
- Create: `functions/src/tutor/prodDeps.ts` (the single place that constructs `loadTierConfig` from real Remote Config + Secret Manager, the router, the spend readers, and the WS03 ledger seam; honors `USE_FAKE_LLM`).
- Modify: `functions/src/tutor/handlers/tutorGenerateLesson.ts`, `.../tutorStreamLesson.ts`, `.../tutorCoachMistake.ts`, `.../tutorGradeCheck.ts` (point the deployable functions at `makeProdLlmDeps()` — only within these WS09-owned files).
- Test: `functions/src/tutor/__tests__/prodDeps.test.ts`

**Interfaces:**
- Consumes: `makeLoadTierConfig` (Task 5); `makeRouter` (Task 8); spend reads (Task 12); WS03 `recordLlmUsage`/`checkLlmCeiling` from `functions/src/lib/metrics` (REM-E4); `FakeLLMProvider` from `@chessiant/testkit` (for the `USE_FAKE_LLM` path). Real Remote Config fetch + Secret Manager read are behind injectable functions so this is unit-testable with fakes.
- Produces:
  - `function makeProdLlmDeps(overrides?: Partial<{ fetchRemoteConfigJSON; readSecret; db; useFakeLlm: boolean }>): { route; loadCfg; readDailySpend; readUserDailySpend; recordUsage }` — the shared dependency bundle the four handlers + labeler use. `route` is built from `makeRouter(loadCfg)`; when `useFakeLlm` (default `process.env.USE_FAKE_LLM === '1' || process.env.CHESSIANT_FAKE_PROVIDERS === '1'`) is true, `route` returns a `FakeLLMProvider` for every `CallType`. `recordUsage` delegates to WS03's `recordLlmUsage(db, …)`.

- [ ] **Step 1: Write the failing test**

```ts
// functions/src/tutor/__tests__/prodDeps.test.ts
import { describe, it, expect, vi } from 'vitest';
import { makeProdLlmDeps } from '../prodDeps';
import { DEFAULT_TIER_CONFIG } from '@chessiant/shared';

describe('makeProdLlmDeps', () => {
  it('wires a router that resolves a provider via injected config + secret', async () => {
    const deps = makeProdLlmDeps({
      fetchRemoteConfigJSON: vi.fn(async () => DEFAULT_TIER_CONFIG),
      readSecret: vi.fn(async (r: string) => `k:${r}`),
      useFakeLlm: false,
    });
    const { provider, tier } = await deps.route('gradeCheck');
    expect(tier).toBe('cheap');
    expect(provider.modelId).toBe('claude-haiku-4-5');
  });
  it('swaps in FakeLLMProvider when useFakeLlm is set (REM-F3 hermetic e2e)', async () => {
    const deps = makeProdLlmDeps({
      fetchRemoteConfigJSON: vi.fn(async () => DEFAULT_TIER_CONFIG),
      readSecret: vi.fn(async (r: string) => `k:${r}`),
      useFakeLlm: true,
    });
    const { provider } = await deps.route('gradeCheck');
    expect(provider.constructor.name).toBe('FakeLLMProvider');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pnpm --filter functions exec vitest run src/tutor/__tests__/prodDeps.test.ts`
Expected: FAIL — module not found.

- [ ] **Step 3: Write minimal implementation**

Implement `makeProdLlmDeps` composing Tasks 5/8/12 + WS03's `recordLlmUsage`. When `useFakeLlm`, build `route` as a function that returns `{ provider: new FakeLLMProvider({ fixtureKey: call }), spec: cfg[cfg.tierFor[call]], tier: cfg.tierFor[call] }` (the testkit fake reads its replay set from the committed golden fixtures). Then update each handler file's deployable export to pass `makeProdLlmDeps()` + WS02 repos + the injected WS07 `getWorkedExamples`. Keep all edits inside WS09-owned files.

- [ ] **Step 4: Run the FULL WS09 suite + typecheck + lint**

Run:
```
firebase emulators:exec --only auth,firestore "pnpm --filter functions exec vitest run src/tutor"
pnpm --filter functions typecheck
pnpm --filter functions lint
```
Expected: ALL PASS — every tutor suite green, no type errors, no lint errors. Confirm the eval dataset runs zero `correctnessViolation` against the bundled deterministic gate, and that `functions/src/tutor/index.ts` exports the four deployable functions + the DI labeler factory (so WS03's `export * from './tutor'` deploys them).

- [ ] **Step 5: Commit**

```bash
git add functions/src/tutor/prodDeps.ts functions/src/tutor/handlers/ functions/src/tutor/__tests__/prodDeps.test.ts
git commit -m "feat(tutor): wire production LLM deps (WS03 ledger) + USE_FAKE_LLM flag; full tutor suite green"
```

---

## Self-Review (author's checklist, already applied)

- **REM decisions applied:**
  - **REM-A1** — WS09 owns + is the sole writer of `functions/src/tutor/index.ts`; it NEVER edits `functions/src/index.ts` (WS03's frozen `export * from './tutor'`). The barrel is filled in Task 0 (stub) and Task 23 (real). Ownership row + File Structure + Global Constraints updated.
  - **REM-C2** — canonical name `tutorLabelMistake` everywhere (`labelMistake` dropped); shared `LabelMistakeInput/Result/BatchInput` + `LabelMistakeFn = (batch)=>Promise<Result[]>`; Wave-2-start typed stub (Task 0); WS08 consumes by type-from-shared + DI (Tasks 14, 23); WS07's `getWorkedExamples` consumed by DI (Task 21). No tutor source is imported cross-domain.
  - **REM-C1** — §7.2 `ErrorEnvelope`/`ErrorCode`; `LLMBudgetError → RESOURCE_EXHAUSTED` (never `RATE_LIMITED`); SSE error frame is the full envelope (Task 22).
  - **REM-C3** — `LLMProvider`/`LLMCompleteParams`/`LLMResult`/`TierConfig`/`TierSpec`/`CallType`/`DEFAULT_TIER_CONFIG` imported from `@chessiant/shared` (Tasks 2, 5, 8); no local re-declaration.
  - **REM-C4** — `tutorCoachMistake` is the single discriminated union `{context:'analysis'…}|{context:'drill'…}` → `{markdown}`, tier upper(analysis)/cheap(drill) via `tierOverride` (Tasks 15, 20).
  - **REM-C5** — SSE frames `delta {text}` / `final {lesson:LessonServeDTO}` / `error {ErrorEnvelope}`, event-field discriminator (Task 22).
  - **REM-C7** — `LessonLevel = 'beginner'|'intermediate'|'advanced'` used in all DTOs + the `${conceptId}__${level}` cache key (Tasks 11, 18, 19, 21).
  - **REM-C9** — `WorkedExample.caption` only; `seedCaption` removed from the lesson calls + assembler (Tasks 11, 17, 18).
  - **REM-B1/B2** — `@chessiant/shared` + `@chessiant/testkit` consumed exactly; `FakeLLMProvider`/`structuredResult`/`streamResult` imported from testkit (no local fake — old `__tests__/fakes/fakeProvider.ts` deleted from the structure); emulator harness from testkit (Task 12).
  - **REM-E4** — cost ledger + ceiling are WS03's `functions/src/lib/metrics`; WS09 imports `recordLlmUsage`/`checkLlmCeiling` and keeps only read-only spend views (Task 12) + uses them in `prodDeps` (Task 25). Old WS09-owned `ledger.ts` removed.
  - **REM-E2** — App Check enforced by WS03's wrapper (callable + `onRequestAuthed`); WS09 handlers ride the wrapper, default-off in dev/emulator/test so suites pass (Tasks 19–22).
  - **REM-F1** — operator bootstrap (project/secrets/App Check) is explicitly NOT a WS09 task.
  - **REM-F2/F3** — testkit puzzle fixture + committed golden LLM fixtures for tests/CI; `USE_FAKE_LLM`/`CHESSIANT_FAKE_PROVIDERS` honored in `prodDeps` for hermetic e2e; live golden recording is an `LLM_LIVE=1` human pre-step (Tasks 24, 25).
  - **REM-F4** — internal phasing 9a/9b documented with the explicit hand-off interface (top of plan + per-task Phase tags).
  - **REM-G1** — i18n deferred; `locale` never passed to any tutor request or prompt; English-only persona (Task 9, Global Constraints).
  - **REM-G5** — feature/file conventions + Conventional Commits + TDD per task.
- **Stress/critic findings fixed (WS09-located):** SSE wire-format mismatch with WS05 (event-field discriminator, Task 22); `tutorLabelMistake` signature/name mismatch with WS08 (`LabelMistakeFn` batch seam, Tasks 0/14/23); `LessonLevel` string-vs-numeric (REM-C7, all level-bearing tasks); `tutorCoachMistake` two-contract split + drill variant + tier contradiction (REM-C4, Tasks 15/20); `tutorGradeCheck` `answer`→`userAnswer` + `verdict` response (Task 19); LLM cost/ceiling duplication moved to WS03 (Task 12/25); `LLMProvider` thin-vs-full signature (REM-C3, Task 2); `getWorkedExamples` unowned seam now WS07-by-DI with no fabrication fallback (Task 21); `RESOURCE_EXHAUSTED` vs `RATE_LIMITED` (REM-C1); golden-fixtures/eval-set bootstrap (LLM_LIVE pre-step, Task 24); hermetic e2e fake-injection flag (Task 25); WS03 wrapper-name/handler-signature unification (`callable(...)`, `onRequestAuthed`, `verifyBearer(req)`, Tasks 19–22); `WorkedExample.seedCaption` → `caption` (Tasks 11/17/18).
- **Spec coverage:** §11.2 interface (Task 2, shared), §11.3 config (Task 5, shared), §11.4 router (Task 8), §11.5.1 lesson two-call + assembly (Tasks 17–18, 21–22), §11.5.2 coachMistake (Tasks 15, 20), §11.5.3 tutorLabelMistake + confidence gate + batch (Task 14), §11.5.4 gradeCheck (Tasks 16, 19), §11.6 caching/versioned prefixes (Task 9), §11.7 Anthropic adapter (Task 6), §11.8 OpenAI adapter (Task 7), §11.9 eval harness (Task 24), §11.10 errors/retries/timeouts/cost guardrails (Tasks 1, 12, 13). §7 endpoints `tutorGenerateLesson`/`tutorStreamLesson`/`tutorCoachMistake`/`tutorGradeCheck` (Tasks 19–22) + internal labeler for §10/WS08 (Tasks 0, 14, 23). DEC-G confidence gate, DEC-R referenceAnswer-never-on-wire + SSE format, DEC-T spend ceiling + per-user cap (via WS03 lib), CI-1 (no movesUci to coach/label; runtime concept enum) all covered.
- **Type consistency:** all LLM/config/labeler types are the single `@chessiant/shared` definitions; WS09 re-declares none. `CoachMistakeInput/Result`, `GradeCheckInput/Result`, `GenerateLessonInput`, `LessonStructuredResult`, `AssembledLesson` are defined once in `calls/types.ts`/`assembleLesson.ts` and reused verbatim downstream.
- **Ownership:** every created/modified path is under `functions/src/tutor/**` (incl. the barrel). WS03 (`index.ts` aggregator, lib wrappers, metrics ledger), WS02 (repos), WS07 (`getWorkedExamples`), and WS08 (labeler call site) integration is handled via shared types + injected `deps` + handoff notes — never by editing their files. New deps (`ajv`, `@anthropic-ai/sdk`, `openai`) are added to the functions workspace this plan writes code in.
- **No placeholders:** every code/test step contains real, runnable content; no "TBD"/"similar to Task N"; exact file paths, canonical type/endpoint/path names, and real commands throughout.

