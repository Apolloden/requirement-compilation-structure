# First try: three changes to the agent

Date: 2026-11-05. Code: `requirement-compilation-structure-david/` (upstream commit `a0ad1a4` plus these changes, not committed yet). Diff: 5 files, +72 / −6 lines, plus `tests/test_first_try_changes.py`.

## Why these three

The BookStack baseline passed 4 of 35 tests. The run's log shows why. A temporary platform error (`503 Model accounting or configuration is unavailable`) hit one model call for one requirement (REQ-8.2) in stage 03. Our code gave up on that requirement at once. Stages 05 and 06 then crashed while loading the stage-03 file (`KeyError: 'REQ-8.2'`), and stages 09 and 10 had no API file to work from. So the backend and every button handler were never built. The same 503 also stopped the image analysis in stage 01.

Changes 1 and 2 stop this from happening again (more of the app gets built, so more tests can pass). Change 3 cuts waste (fewer tokens and less time).

## Change 1: wait out platform errors

- **What:** when a model request fails with a temporary platform error (HTTP 5xx, timeout, lost connection, or 429 rate limit), wait and send the same request again: after 15 s, 30 s, 60 s and 120 s, then give up. Errors that are our fault, such as HTTP 400, are not retried.
- **Where:** `infrastructure/shared/models/text.py` (new `retry_platform_errors`, used by `TextModel`) and `infrastructure/shared/models/vision.py` (image analysis uses it too).
- **Argument:** the error that cost us 31 tests came from the platform, not from our prompt or the model. The OpenAI client only retries twice within a few seconds, and then the task was lost. A failed request returns no usage, so the platform doesn't bill it: waiting costs time, not money.

## Change 2: one failure stays local

- **What:**
  - If a requirement has no stage-03 result, later stages treat it as "no known database effects" and print a warning, instead of crashing. They still design that requirement. The saved stage-03 file is not changed.
  - If one image fails in stage 01, the agent logs it and goes on with the next image, instead of stopping the stage.
- **Where:** `infrastructure/stages/database/obligations/records.py` (`normalize_obligations`, used by stages 05, 06 and 09) and `infrastructure/pipeline/requirements.py` (image loop).
- **Argument:** one failed requirement out of 24 should cost about one test, not 31. The UI loader in the same codebase already handles missing entries this way (`normalize_design`); the obligations loader didn't.

## Change 3: stop a loop when the same failure comes back three times

- **What:** in the shared repair loop, the agent compares each round's check failure with the previous one, with all numbers such as timings masked. If three applied fixes in a row produce exactly the same failure, it stops that loop early. The next requirement then continues, as it would after round 10.
- **Where:** `infrastructure/shared/agent/loop.py` (`SAME_FAILURE_LIMIT = 3`, `failure_key`).
- **Argument:** if three fixes in a row don't change the failure at all, more rounds only burn tokens. This is the same lesson as in HW1: once the result is clear, stop investigating. On the 4-requirement sample, the one loop that used all 10 rounds and still failed cost 38% of the run, with the identical failure every time it ran the tests.
- **Evidence:** I replayed the rule on every repair loop in our local run's history. It would have stopped the stuck loop at round 7 of 10. It would not have stopped any loop that later succeeded, including two that needed 7 rounds.

## How it was verified (no model calls, no cost)

| Check | Result |
|---|---|
| 12 new tests (`tests/test_first_try_changes.py`) on the **original** code | Fail with the BookStack errors: `KeyError: 'REQ-B'` in the stage 05/06 loader and in stage 05 itself, `RuntimeError: … 503` stopping stage 01, and the stuck loop using 10 of 10 rounds |
| Same 12 tests on the **changed** code | All pass: 503 twice then success; give up after 15/30/60/120 s; no retry on HTTP 400; stage 05 runs to the end and writes `backend_apis.json`; the second image is still analysed; the loop stops at round 3 |
| Guard tests for change 3 | A loop whose failure keeps changing still gets all its rounds; a loop that repeats twice and then passes still succeeds |
| Existing test suite (153 tests) | No test changed status: 80 passed before, 92 pass after (80 old plus 12 new). The 71 old failures and errors are unchanged; they come from tests that no longer match the upstream code |
| `main.py --help` and stage 00 run the way ARC-Bench calls them | Exit code 0, app skeleton created |
| Submission ZIP (`python3 scripts/package.py`) | `main.py` and `requirements.txt` at the root, no `.env`, all changed files inside, 4.2 MB |

Not verified: a run against the real model endpoint. It was blocked because it would spend money from the `.env` key without your approval. It's optional. To run it yourself (stages 01–05 on the 4-requirement sample, plus a replay of the BookStack failure on stage 05; a few cents, about 10–15 minutes): `bash /private/tmp/claude-501/-Users-davidwelzien-repos-agentic-CS4810J-Agentic-Project/bc43d185-6da1-4722-b15a-a1539868d1a9/scratchpad/real_smoke.sh`.

## Before submitting

- The old `baseline.zip` was inside this folder and would have been packed into the new submission, which would mean two agents in one ZIP. It now lives one folder up as `baseline-bookstack-2026-11-04.zip`.
- `scripts/package.py` deliberately includes a `.env` file if one exists in the folder. Never copy `.env` into `requirement-compilation-structure-david/` before packaging.
- Package from inside the folder: `cd requirement-compilation-structure-david && python3 scripts/package.py --output ../first-try.zip`.

## What to expect from the next run (honest)

- The agent should no longer lose the backend to a single platform error, and all 11 stages should run.
- **Cost and runtime will go up**, because the expensive stages (05, 06, 09, 10) will actually run. Fengxing's run gives a warning: 614 min, 23.2M tokens, ¥48.76, 14.3% (score 7.54). Change 3 removes stuck loops, but it does not cap the total.
- These changes make the run reliable. They don't yet make the generated app match how the grader tests it. That is the next step: `docs/deprecated/improvement-plan.md` H7 (UI rules for the grader's locators) and H8 (our tests set up data the way the grader does).

## Slide version

1. **Wait out platform errors.** One 503 from the platform cost us 31 of 35 tests. Failed requests aren't billed, so we wait 15 s, 30 s, 1 min, 2 min and retry.
2. **One failure stays local.** One requirement out of 24 failing should cost one test, not the whole backend. Later stages now continue with what they have.
3. **Stop repeating the same failure.** Three fixes in a row with the identical test failure means more rounds won't help. Stop and save the tokens, as in HW1. On our local history: no successful loop cut, the stuck loop cut at round 7 of 10.
