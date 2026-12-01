# Improvement plan after the BookStack baseline

> **DEPRECATED (moved here 2026-11-13). Do not use as a plan.** This is the pre-midterm plan for the old multi-pass starter pipeline (`requirement-compilation-structure-david/`), which later iterations replaced. Its file:line references point at code that is no longer the agent. The lasting findings (score formula, grader behaviour, cost and failure patterns) are in `docs/key-insights.md`. Links in this file to `docs/1-initial-improvements/ideas.md`, `docs/runs/` and `docs/example-websites/` are dead: those files were deleted or never created.

Written 2026-11-04 (evening), after our first ARC-Bench BookStack run. Nothing in the agent was changed to write this. Code references point to `requirement-compilation-structure/` at commit `a0ad1a4`, which is the code inside `baseline.zip` that produced the baseline. Paths are relative to that folder unless they start with `docs/` or `input/`.

Contents: 1 Summary · 2 How the score works · 3 The baseline run · 4 Step 0: diagnose · 5 High priority · 6 Medium priority · 7 Low priority · 8 Order of work · 9 How we test a change · 10 For the presentation · 11 Open questions · 12 Corrections to older notes

## 1. Summary

- **Baseline:** BookStack, 4 of 35 tests passed (11.4%), ¥3.54, 1.43M tokens, 55 min 39 s, score **9.75**. The leader has 100% at ¥0.17, score 155.11.
- **Score:** the formula is now known (section 2). Pass rate counts about ten times more than cost. Doubling the pass rate more than doubles the score. Halving the cost adds about 7%.
- **Cause of the low pass rate (confirmed from the run's Stdout, see 3.1):** a temporary platform error (`503 Model accounting or configuration is unavailable`) on a single model call made one requirement, REQ-8.2, fail in stage 03. Stages 05 and 06 then crashed on loading, with the error `'REQ-8.2'`, before making a single model call, and stages 09 and 10 had no API file to work from. The backend and the button handlers were never built, so only tests that look at a static page could pass. The token count fits: our 24 leaf requirements used 1.43M tokens, while the local 4-requirement sample used about 2.9M.
- **What "fail-safe" means here.** Whatever goes wrong inside the agent: (1) one broken requirement only costs its own tests, (2) every loop has a limit on rounds, tokens and time, and (3) the run always ends with an app that builds and starts.
- **Order:** make the pipeline unable to collapse, then make our own tests match the grader's tests, then cut repeated spending, then consider bigger redesigns. High priority items are the easiest and most direct. Low priority items are harder or less certain, not less important.

### Rules for every change

1. **Generic.** A change may not name a website, entity, page or field. Test: would it help Keep or Ctrip as much as BookStack?
2. **Measured.** One change or one small batch per run. Compare pass rate, cost and score (section 9).
3. **Paid for.** A change that adds model calls must raise the pass rate enough to cover them (break-even rule in 2.2).
4. **Exit code stays 0.** A non-zero exit might stop ARC-Bench from deploying the app, and a partial app still scores.
5. Never print, commit or zip `.env`.

## 2. How the score works

### 2.1 The formula

From the "?" panel on the leaderboard:

```
p = pass rate in percent      N = number of tests      b = cost in ¥ (minimum ¥0.10)
E (expected cost) = 0.4 × N × p ÷ 100   =   ¥0.40 × number of passed tests
r = b ÷ E, clamped to 0.01–100
γ = 0.1 if r ≤ 1 (at or under budget), 0.2 if r > 1 (over budget)
S = p ÷ r^γ
```

In plain words: every passed test earns ¥0.40 of budget. Spending under budget divides the pass rate by a number below 1, which is a bonus. Spending over budget divides it by a number above 1, which is a penalty. The biggest bonus is at r = 0.01, a factor of 1.585, so the highest possible score is 158.5.

The formula reproduces all eight results we have (seven leaderboard rows and ours) to two decimals. Ours: 4 tests passed, so E = ¥1.60. Then r = 3.54 ÷ 1.60 = 2.21, and S = 11.43 ÷ 2.21^0.2 = 9.75.

The same formula explains Smoke. We passed 100% there but scored 95.95, which means we spent about 123% of our budget. The best Smoke team (118.05) spent about 19% of theirs.

### 2.2 What it rewards

Because the budget grows with the pass rate, the formula behaves like this:
- under budget, S grows like p^1.1 ÷ b^0.1
- over budget, S grows like p^1.2 ÷ b^0.2

| Change | Score factor under budget | Score factor over budget |
|---|---|---|
| Pass rate × 2 | × 2.14 | × 2.30 |
| Cost ÷ 2 | × 1.07 | × 1.15 |
| Cost ÷ 10 | × 1.26 | × 1.58 |

**Break-even rule** for any change that adds model calls. If the cost grows by a factor c, the pass rate must grow by more than a factor c^0.09 (under budget) or c^0.17 (over budget). For a doubling of the cost, that is +6.5% of the pass rate under budget (40% → 42.6%), or +12% over budget (40% → 44.9%).

### 2.3 BookStack what-ifs (N = 35)

| Passed | Pass rate | Cost | Budget E | Score | Note |
|---|---|---|---|---|---|
| 4 | 11.4% | ¥3.54 | ¥1.60 | 9.75 | our baseline |
| 4 | 11.4% | ¥0.35 | ¥1.60 | 13.3 | 10× cheaper, same tests |
| 18 | 51.4% | ¥3.54 | ¥7.20 | 55.2 | |
| 18 | 51.4% | ¥20 | ¥7.20 | 41.9 | full pipeline with no limits (a guess) |
| 26 | 74.3% | ¥8 | ¥10.40 | 76.3 | |
| 35 | 100% | ¥3.54 | ¥14.00 | 114.7 | |
| 35 | 100% | ¥0.17 | ¥14.00 | 155.1 | the leader |

A real case from the board: one team went from 74.3% at ¥21.15 (score 64.45) to 54.3% at ¥2.47 (score 60.75). They cut their cost by 88% and their score still went down.

### 2.4 The overall leaderboard

- It needs one submission that completes all six tasks. Passed tests, test totals and costs are summed first, then scored once.
- There are 515 tests in total (142 + 35 + 152 + 33 + 86 + 67), so the budget at 100% is ¥206.
- The course PDF estimates about ¥300 to run the six tasks with DeepSeek. At 100% that would already be over budget.
- Each task's leaderboard keeps a team's best run for that task. The class leaderboard shows the latest submission by default, and a submission can be chosen manually in the submission panel.

### 2.5 What this means for us

1. **Pass rate first.** A fix that lets the pipeline finish is worth far more than any token saving.
2. **Spending more is fine when it buys passed tests.** Each passed test adds ¥0.40 to the budget.
3. **Cost still decides close races, and it hurts more over budget** (γ = 0.2). So every loop needs a hard limit (H4).
4. Our average price was about ¥2.48 per million tokens (¥3.54 ÷ 1.427M, all token types mixed). At that price the leader's ¥0.17 buys roughly 70K tokens, about 5% of what we used. Their agent must make far fewer or far smaller calls than ours. This is an inference from two numbers, not something we know.

## 3. The baseline run

| | |
|---|---|
| Code | `requirement-compilation-structure` at `a0ad1a4` (upstream starter, 11 passes 00–10), zipped as `baseline.zip` (404 files, no `.env`) |
| Task | BookStack knowledge base: 24 modules, which are the 24 leaf requirements the stages loop over (stage 02 shows "23/24 REQ-8.2"). The platform's trace counted 34 requirements (24 leaves plus 10 root and folder nodes) and 35 scenarios |
| Tests | 4 passed, 31 failed (11.4%). "Features" 12.5%, probably 3 of 24 modules fully passing; not part of the score |
| Cost | ¥3.5437, 1.427M tokens |
| Runtime | 55 min 39 s for agent, deploy and tests together |
| Score | 9.75 |
| App | built and started: "Generated application is reachable on http://127.0.0.1:3000" |

Leaderboard for BookStack, evening of 2026-11-04 (latest submission per team):

| Rank | Team | Score | Pass rate | Cost |
|---|---|---|---|---|
| 1 | Zhengwei Gong组 | 155.11 | 100.0% | ¥0.17 |
| 2 | Junkai Suo组 | 84.95 | 74.3% | ¥2.72 |
| 3 | Ziyong Rong组 | 60.75 | 54.3% | ¥2.47 |
| 4 | 罗傲宇组 | 33.15 | 34.3% | ¥5.68 |
| 5 | 翟澈组 | 1.41 | 2.9% | ¥13.43 |

Our 9.75 would rank 5th of 6.

Assumptions behind this section: the BookStack run used `baseline.zip` (created 20:05 today, contents match `a0ad1a4`); we have not yet seen the run's Stdout; and ARC-Bench task folders look like `input/` (a `requirements.yaml` plus images).

### 3.1 Why the pipeline collapsed

**Confirmed from the run's Stdout (2026-11-04).** Six stages failed:
- 01 at 20:10: a temporary proxy error during image analysis (`503 Model accounting or configuration is unavailable`). Stage 07 still ran, so at least one image had been analysed before the error. The remaining images were never analysed.
- 03 at 20:26: `1 task(s) failed`, requirement REQ-8.2.
- 05 and 06 at 20:31: error `'REQ-8.2'`, the KeyError from step 3 below. No model calls.
- 09 and 10 at 21:03: `Missing .arc/backend_apis.json`. No model calls.

Stages 02, 04, 07 and 08 ran (07 and 08 from 20:31 to 21:03), so the ¥3.54 bought the schema, the database and static pages. The path below started at step 2, because stage 02 did not fail: stages 02 and 04 both handled REQ-8.2 on the first try. REQ-8.2 failed in stage 03 because of the platform, not the model or our prompts. Its first call (20:23:35) hung for 154 s and then returned the same `503 Model accounting or configuration is unavailable` (`model_proxy_error`) as stage 01, and the task got no second attempt (H2 item 5). So the platform was unreliable from at least 20:10 to 20:26. REQ-8.2 has one scenario, so its own failure costs 1 test. The crash it caused cost the backend for all 24. The log also shows that temporary proxy errors happen. Today a single failed request ends a task: `propose_json` only retries rejected answers, not failed requests (`infrastructure/shared/agent/proposals.py:9`), and the client retries only twice (`infrastructure/shared/models/text.py:71`, `vision.py:64`).

Each stage handles the leaf requirements one at a time. When the model fails on one of them (10 rejected attempts), the stage records the failure and moves on. That part works. The problem is that later stages load the saved file and demand an entry for every requirement:

1. Stage 02 (schema) fails on requirement X, so X gets no schema link.
2. Stage 03 (obligations) then fails on X too, because `check_related_fields(schema, None)` raises (`infrastructure/stages/database/schema.py:8-9`). The stage ends at `failures.finish()` (`infrastructure/pipeline/db_obligations.py:118`) and saves the file without X.
3. Stage 05 (API design) starts with `load_context` (`infrastructure/stages/backend/context.py:15`), which calls `normalize_obligations` (`infrastructure/stages/database/obligations/records.py:30`). That reads `value["requirements"][X]`, gets a KeyError, and stage 05 fails before its first model call. `backend_apis.json` is never written.
4. Stage 06 (backend) uses the same loader (`infrastructure/pipeline/backend_implementation.py:121`) and fails the same way.
5. Stages 09 and 10 (button handlers and end-to-end tests) need `backend_apis.json` (`infrastructure/stages/frontend/context.py:58`) and fail.
6. Stages 07 and 08 (UI) only need the requirements and the image analysis, so they still run.

The result is a set of pages with no backend behind them. A few tests that only look at a page can still pass.

The same "one gap stops everything after it" pattern shows up in other places:
- Stage 01 checks that every referenced image exists **before** it saves `requirements.json` (`infrastructure/pipeline/requirements.py:281`, save at `:289`). One missing image file, and no stage has anything to work on.
- `visual_analysis.json` is written only after an image has been analysed (`requirements.py:294-297`), and stages 07–10 require it (`infrastructure/stages/frontend/context.py:21`). If the first image fails, there is no UI at all.
- In stages 06 and 10, `implementation_task` restores files only for a `ValueError` (`infrastructure/shared/agent/recovery.py:33`). Any other error, such as a KeyError, ends the stage for all remaining requirements (`:56`) and can leave half-edited files behind. One such spot: `design["requirements"][rid]` at `infrastructure/stages/frontend/triggers/implementation.py:278`.
- The UI loader already handles this correctly: `normalize_design` fills missing entries with empty lists (`infrastructure/stages/frontend/ui/design.py:127-129`). The obligations loader should do the same.

Indirect evidence:
- Tokens: the local 4-requirement sample used 3.28M tokens, or about 2.9M without its hung and repeated parts (`docs/1-initial-improvements/ideas.md` sections 2 and 8.4.6). BookStack has 24 leaf requirements and used 1.43M. If every stage had run, we would expect several times more, not half.
- Cost: the course PDF estimates ¥300 for six tasks, about ¥50 per task. We spent ¥3.54.

Still unknown: which stage failed first and why; whether the platform limits the agent's run time; how the evaluator sets the app's clock; whether the task folder holds more than `requirements.yaml` and images.

### 3.2 A second risk: the pipeline is slow at this size

Even without the collapse, the pipeline works through requirements one after another, and every repair round re-runs all earlier tests. On the local sample, stage 10 spent 51.5 minutes waiting on the model for 4 requirements, about half of it in one failed loop (`docs/1-initial-improvements/ideas.md` sections 2 and 8.4.1). Even at half that rate, 24 requirements would need hours for stage 10 alone, and test time grows faster than the requirement count. Ctrip and 12306 have about four times as many modules as BookStack. Once H2 is fixed, time becomes the next limit. That is why H4, M3 and M4 matter.

## 4. Step 0: find out why 31 tests failed

No code, no money, about 30–45 minutes. Do this first, because the order of the High items depends on it.

1. **Stdout tab** of the BookStack run. Search for:
   - `[FAILED; continuing]`: the stages that failed, in order. The first one is where to start.
   - `task(s) failed; all tasks were attempted`: a stage where some requirements failed.
   - `Missing .arc/`, `KeyError`, `exhausted`: loader failures and loops that ran out of rounds.
   - errors right after `Analyzing image:`: image analysis failures.
2. **File tab:** open `.arc/compilation.json` (status and first error of every stage). If they exist, also `.arc/frontend_e2e.json` and `.arc/independent_acceptance.json`.
3. **Preview · Results:** for each failed test, write down the first failing line and put it in one bucket:

| Bucket | What the first failing line looks like | Points to |
|---|---|---|
| A. Feature missing | element or route not found, nothing happens on click, 404 | H2, H3 (collapse) |
| B. Wrong name or role | `getByRole('button', { name: 'Save' })` not found, but a similar button exists | H7, M1 |
| C. Start data missing | login with a seeded account fails | H6, H8 |
| D. Two matches | "strict mode violation: resolved to 2 elements" | H7 |
| E. Date or time | wrong date, wrong "x days ago" | M2 |
| F. Slow or crashing | timeout, HTTP 500 | H5 |

4. **Task folder:** does it contain a README, `tests/` or other files besides `requirements.yaml` and images? Check the File tab or the task page. After H1, the agent prints this itself.
5. **ARC-Bench Docs page:** is there a time limit for the agent? How is the clock set for the app (an environment variable, a faked system time, or nothing)? Do the tests share one database?
6. If the task page offers `requirements.yaml` for download, save it to `docs/example-websites/bookstack/`. Then we can count repeated text and scenarios on folder nodes offline, with no model calls. Never tune the agent to it.

Write the result as a small table in `docs/runs/2026-11-04-bookstack.md`: bucket, count, one example each.

## 5. High priority

Easiest and most direct first. Each item says what goes wrong, what to change, what it costs, how we know it worked, and the risk.

### H1. See what happened in every run (no tokens)

- **Problem:** "Generation agent finished successfully" on the platform means nothing, because `main.py` exits 0 even when compilation fails (`main.py:59, 62`). We can't see which stage failed or what each stage cost without digging through the whole log.
- **Change:**
  1. At startup, print the files in the requirements folder (names and sizes only).
  2. At the end, print one table: stage, status, model calls, input / cached / output tokens, first error line. Save it as `.arc/usage.json`. `show_call_totals()` already exists and is never called (`infrastructure/utils/presentation/model_io.py:257`).
  3. Keep the exit code at 0 (rule 4).
- **Cost:** none.
- **Done when:** a local run of stages 00–01 prints the input listing, and the final table matches the per-call log.
- **Risk:** none.

### H2. One failed requirement must not stop the rest of the pipeline

- **Problem:** section 3.1. One failure in stage 02 can wipe out stages 05, 06, 09 and 10.
- **Change** (smallest version first):
  1. When a requirement's task fails in a design stage (02, 03, 05, 07, 09), save an explicit empty entry for it: no schema fields, empty read and write lists, no APIs, no UI elements, no triggers. Add its ID to a `skipped` list in the same file.
  2. Make `normalize_obligations` fill missing entries with empty records, the way `normalize_design` already does (`records.py:29-31` next to `ui/design.py:127-129`). Do the same for the hard lookups in trigger design (`infrastructure/stages/frontend/triggers/design.py:48-49`) and in stage 10 (`triggers/implementation.py:278`).
  3. In `implementation_task`, treat every `Exception` like a `ValueError`: archive the attempt, restore the files, continue with the next requirement (`recovery.py:33, 56`). Keep re-raising `KeyboardInterrupt`.
  4. Before giving up on a design task, retry it once with a fresh request that leaves out the earlier rejected answers. A long correction history can be what confuses the model.
  5. **Wait out platform errors.** This is what started the BookStack collapse (3.1). The OpenAI client retries only twice, waiting 0.5–8 s (openai `_constants.py`: `INITIAL_RETRY_DELAY` 0.5, `MAX_RETRY_DELAY` 8.0). Then `TextModel` turns the error into a `RuntimeError` (`text.py:110-111`), which `propose_json` does not retry: it only retries bad answers (`proposals.py:9`). So one failed request ends the task, even though 10 attempts were budgeted. Retry server errors, timeouts, connection errors and rate limits in `TextModel._request` and `VisualModel.generate_json`, waiting about 15, 30, 60 and 120 s before giving up. Raising `max_retries` alone is not enough: with the client's 8 s cap, 6 retries wait only about 25 s in total. Failed requests return no usage, so the platform doesn't bill them; the only cost is time.
- **Cost:** no extra tokens when nothing fails, and at most one extra task per failure for the retry. **Total cost will still rise sharply,** because stages that used to die at once will now run. That is the point (section 2.5), but it needs H4's limits in the same run.
- **Done when:** a unit test with a fake model that fails one of three requirements in stage 02 shows stages 03, 05 and 06 still producing records for the other two, and `compilation.json` shows no stage-wide failure. A second test with a fake client that answers 503 twice and then succeeds shows the task finishing.
- **Risk:** low. The skipped requirement fails its tests, as it does today, but no longer takes the others down.

### H3. Images must never block the run

- **Problem:** `requirements.json` is saved only after every image has been found (`requirements.py:281, 289`), so one missing file stops everything. If the first image's analysis fails (a model error, or a format the code rejects such as SVG, `infrastructure/shared/models/vision.py:70`), `visual_analysis.json` never exists and stages 07–10 refuse to start (`frontend/context.py:21`). An image block that isn't a list also stops stage 01 (`requirements.py:239`).
- **Change:** save `requirements.json` first. Skip missing or unsupported images with a log line. Wrap each image's analysis in try/except and store `{}` when it fails. Always write `visual_analysis.json`, even when it is empty. Accept a single image entry as well as a list.
- **Cost:** none.
- **Done when:** stage 01 on a copy of `input/` with one image renamed completes, and stage 07 starts.
- **Risk:** none. Pages are then designed from the text alone, which the UI prompt already allows.

### H4. Limits on rounds, tokens and time

- **Problem:** once H2 lets every stage run, the agent does far more work (section 3.2). Today every loop allows 10 rounds, every call may produce up to 320,000 output tokens (`infrastructure/shared/models/text.py:57`), and the read loop inside a round has no limit at all (`infrastructure/shared/agent/loop.py:78`, `infrastructure/shared/agent/proposals.py:60`). On the sample, one loop that hit the same failure five times in a row cost 38% of the run (`docs/1-initial-improvements/ideas.md` 8.4.1).
- **Change:**
  1. **Stop when the same failure repeats.** If a round fails with the same failing test names and the same first error line as the round before (with timings, paths and colour codes removed), stop that loop. The round loop is at `loop.py:40` and the feedback handling at `:137-151`.
  2. **At most 4 file reads or context requests per round,** then the model must edit.
  3. **Output cap of 64,000 tokens** instead of 320,000. The largest call in the local run used about 30,000.
  4. **Design proposals get 4 attempts instead of 10** (`proposals.py:39`). All 22 design proposals in the local run passed on the first try (`docs/1-initial-improvements/ideas.md` 8.3).
  5. **One deadline for the whole run.** After it, loops start no new rounds and the compiler goes straight to H5's final check. Set the number once we know the platform's limit (open question 1).
  6. **File-editing loops (test generation, repair): keep 10 rounds for now.** In the local run's saved reports, accepted tasks needed 1–2 rounds, except two that needed 7 and still succeeded. The only task that used all 10 rounds failed anyway, and item 1 removes that waste. Lower this limit only when H1 gives us round counts from a competition-size run. If tonight's run has to finish quickly, 6 is a reasonable temporary value.
- **Cost:** lower. Item 1 alone would have saved about 13% of the sample run.
- **Done when:** a fake check that always returns the same failure stops the loop after round 3, and H1's table shows no call above 64K output tokens.
- **Risk:** low to medium. A few repairs that would have succeeded late will stop earlier.

### H5. Always ship an app that starts

- **Problem:** the grader can only test a running app. `deploy.sh` runs `npm run build` under `set -euo pipefail` (`infrastructure/shared/project/templates/deploy.sh`), and the frontend build begins with a type check (`templates/frontend/package.json`: `tsc --noEmit -p tsconfig.json && vite build`). One type error anywhere means the app never starts, and the task scores 0. The same happens if one seed file fails at startup, because `initializeDatabase` runs all the SQL in one transaction and throws (`templates/backend/src/db/initialize.ts`).
- **Change:**
  1. **Release check** at the end of `compile()` (`infrastructure/compiler.py`), with no model calls: run `npm run build`, start `node backend/dist/server.js` on a free port with a fresh database, and request `/api/health` and `/`. Save the result in `compilation.json`.
  2. **Roll back if it fails.** Restore the newest git checkpoint of the output folder that passes the check (`infrastructure/shared/project/git.py` already commits after every accepted step), then check again.
  3. **A small error must not take the whole site down** (template change): build the frontend with `vite build` alone for production, since the agent's own checks still type-check. Run each seed file in its own try/catch that logs the error and carries on.
- **Cost:** no tokens; a few minutes of build time.
- **Done when:** after we add a deliberate type error to a generated app, the release check restores an earlier checkpoint and `bash deploy.sh` starts the app.
- **Risk:** low. A page with a hidden type error may break at runtime, but it would have failed anyway, and the rest of the site keeps working.

### H6. Every task sees the global rules

- **Problem:** only leaf requirements are processed, and each task gets only its own description and steps (`requirement_context`, `infrastructure/stages/backend/context.py:20-22`; leaves at `infrastructure/stages/requirements/tree.py:55`). The root and folder descriptions never reach any task; on BookStack that is 10 of the 34 nodes. On ARC-Bench, that is probably where the global rules are: the clock and timezone, seeded accounts, "no storage injection", the accessibility contract. Scenarios attached to a folder node are never designed, built or tested. Some global text is copied into the leaves already: REQ-9.1's description ends with the clock sentence. So check which folder text is not repeated before building this.
- **Change:**
  1. Build one "global rules" text from the root description and each ancestor's description, without repeats. Put it at the **start** of every stage's system instructions, so it is the same prefix in every call and the provider can cache it.
  2. If a folder node has scenarios, attach them to a synthetic leaf (or to the folder's first child) so they get built and tested.
- **Cost:** the root text once per call, mostly cached. Measure its size on the BookStack YAML first.
- **Done when:** a small script with no model calls reports how many scenarios sit on folder nodes in a YAML, and the model log shows the global text at the start of each prompt.
- **Risk:** low.

### H7. Build the UI for the grader's locators

The grader finds elements the way the example tests in `input/tests/helpers.ts` do: by role and exact name, by label, and by exact text. The five rules below follow from how Playwright works, not from any one website. Add them to the UI design, UI implementation and interaction prompts (stages 07, 08 and 10; `IMPLEMENT_INSTRUCTIONS` in `infrastructure/stages/frontend/triggers/implementation.py`).

1. **Exact text gets its own element.** `getByText(name, { exact: true })` only matches an element whose whole text is `name` (`helpers.ts:39`). Render a dynamic value, such as a username or a title, in its own element: `Signed in as <span>{username}</span>`.
2. **One element per role and name on a page,** unless the requirement says otherwise. Locators are strict: two "Login" links (one in the header, one in the footer) stop the test with "resolved to 2 elements".
3. **Use the control the requirement names.** A field called a textbox is an `<input type="text">`, even for a date (`helpers.ts:59` types a date into a textbox, and `type="date"` has no textbox role). A combobox is a `<select>`. Radio buttons sit in a named group, such as a `fieldset` with a `legend` (`helpers.ts:61`).
4. **Messages use the right role and the exact text.** Errors go in `role="alert"`, success messages in `role="status"`, punctuation included.
5. **Links navigate, buttons act.** Navigation is an `<a href>`. An action is a `<button>`.

- **Cost:** a few hundred tokens of instructions per call, cached.
- **Done when:** the app generated from `input/` passes `input/tests/*.spec.ts` (run them against it; no model calls).
- **Risk:** very low.

### H8. Our tests set up data the way the grader does

- **Problem:** our generated tests and the grader work under different conditions:

| | Our tests today | The grader |
|---|---|---|
| Data a test needs ("Given") | inserted into SQLite by the test (`triggers/implementation.py:94-95`, `triggers/acceptance.py:54`) | only the startup data and UI actions ("no private storage injection" on every task card) |
| Database between tests | wiped and re-seeded before every test (`triggers/e2e_runtime.py:95`) | one database for the whole run; data piles up |
| App under test | Vite dev server and a `tsx` backend (`e2e_runtime.py:28-33`) | the built app started by `deploy.sh` |
| How elements are found | "Prefer supplied UI IDs" (`triggers/implementation.py:98-99`) | role, label and exact text |

So our tests can pass on an app that fails the grader. Example: a seeded account is missing. Our test inserts the account itself and passes. The grader tries to log in with it and fails, along with every other test that needs a login.

- **Change:**
  1. **Prompts** for test generation and acceptance: Given data comes only from the startup data the requirements declare, or from UI actions inside the test. A test may read the database to check a result, but never write to it. Find elements by role, label and exact text from the requirement, not by internal IDs. Add a unique suffix to every name a test creates.
  2. **Fixture:** keep a fresh database for each test run, but stop wiping it between tests in the same run.
  3. **Final check** (no tokens): run all accepted test files once against the built app from H5's release check, with one shared database. Record pass and fail per requirement.
- **Cost:** slightly longer tests. The final check costs time, not tokens.
- **Done when:** generated test files contain no `INSERT` and no `.run(` on the database (check with grep), and the sample's `input/tests` still pass.
- **Risk:** medium. Some Given states take many UI steps, so test generation may need an extra round. Compare test-generation rounds before and after.

### H9. Use the task's own example tests if it has them

- **Problem:** the sample input has example Playwright tests (`input/tests/`), and no stage reads them. If ARC-Bench task folders contain tests too, they are the closest thing to the grader we can get.
- **Change** (only if Step 0 or H1 shows tests in the task folder): copy them into the generated app, run them in H5's final check against the built app, and send failures to a short repair of at most 2 rounds per failing file. Where a provided test covers a requirement, skip generating our own acceptance test for it.
- **Cost:** lower overall. Running a test is free; generating one is not.
- **Done when:** on `input/`, the provided specs run in the final check and their result appears in `compilation.json`.
- **Risk:** low. Without provided tests, nothing changes.

## 6. Medium priority

More work, or the gain needs a before-and-after run to prove.

**M1. Check the spec's exact strings against the code.** Collect names with a role annotation (ARC-Bench writes them like `"Login"(role=link)`, see `docs/test-inputs/12306/README.md`) and quoted texts that appear in Then clauses but not in Given or When, so they are messages and not test data. After stages 08 and 10, search `frontend/src` for each one, exactly, punctuation included. Send the missing ones, grouped by page, to one repair call per page. Cost: nothing for the check, one call per page with misses. Risk: false alarms for text built at runtime, so repair only clear misses.

**M2. One clock for the whole app** (depends on Step 0, item 5). Every task states a clock, either fixed or advancing from a start time, with a timezone. Read it from the global rules (H6) at stage 00 and write `backend/src/clock.ts` and `frontend/src/clock.ts`, each with one `now()` function. All implementation prompts use it for every date decision and every displayed date. If the grader already fakes the system clock, `Date.now()` is enough and this item can be dropped.

**M3. Cover every requirement once before polishing any.** Every test is worth the same. Today requirements are done in order with up to 10 rounds each, so when time runs out the last ones get nothing. Use two passes instead: first every requirement with at most 2 repair rounds, then spend the remaining time on the ones still failing. This needs a restructure of the stage-10 loops (`triggers/implementation.py:277` onwards, `triggers/acceptance.py:109` onwards).

**M4. Less regression per round.** Each repair round re-runs every earlier test file plus the UI and backend suites (`triggers/implementation.py:344` onwards, `triggers/acceptance.py:183-213`). With 24 requirements, test time grows with the square of the count. Run only the current requirement's tests in each round, and the full regression once per requirement. No tokens; saves time. Risk: a break in an earlier requirement is found one step later.

**M5. Stable prompt content first** (`docs/1-initial-improvements/ideas.md` 8.4.2). Order each request as rules, task, unchanged files, earlier reads, then edited files and feedback. Remove the example path `backend/src/db/initialize.ts` from tool errors (`infrastructure/shared/agent/tools/schemas.py:20`, `tools/protocol.py:10, 12`, `loop.py:86`), because it pulls that file into prompts for no reason. About 8–12% cheaper on the sample by replay, with the same content.

**M6. Send repeated text once.** ARC-Bench specs copy each folder's shared contract into every child (`docs/test-inputs/12306/README.md`, "Heavy repetition"). With H6 the folder text is already in the fixed prefix, so the copy can be removed from each leaf. Also drop the duplicate fields in the stage-10 repair prompt (`docs/1-initial-improvements/ideas.md` 8.4.7). First measure the share of repeated text in the BookStack YAML with a script.

**M7. Tell each task what it may read** (`docs/1-initial-improvements/ideas.md` 8.4.4). List the readable files in the task, keep all earlier refusals in the feedback, and accept `context_request kind=file` as a read. On the sample, about 28 calls (11% of the cost) were rejected for breaking a rule, and each used up a round.

**M8. Accessible building blocks in the template.** Add a small `Field` (label and input joined by `htmlFor`), `Alert` (`role="alert"`), `Status` (`role="status"`), a `Link`, and a short router with back and forward support to `templates/frontend/src/`. The template has no router today (`templates/frontend/package.json` lists only React). Point the UI prompts to them with one example. Fewer output tokens and fewer role mistakes. Risk: the model ignores them, and then nothing is lost.

**M9. Less thinking where it isn't needed** (A/B). Hidden reasoning is about half of the cost (`docs/1-initial-improvements/ideas.md` 8.3). Try reasoning `none` for design proposals and read-only rounds, and `low` for repairs (`text.py:34-44`). Quality may drop, so it needs a before-and-after run.

**M10. Limit the independent acceptance phase** (A/B). Locally it used 55% of the tokens and changed no application file, but it also found the only real bug (`docs/1-initial-improvements/ideas.md` 8.4.5). After H8, our normal tests already resemble the grader's, so this phase overlaps more. Options: report only, with no repair; or at most 2 repair rounds. For a quick run tonight, turning its repair off is the simplest way to keep the runtime down.

**M11. Shorter wait for a server that doesn't start.** Playwright waits up to 10 minutes for the test servers (`e2e_runtime.py:29, 33`, `infrastructure/stages/frontend/ui/runtime.py:57`). Use 90 seconds, and report "server did not start" as its own kind of error so the model isn't asked to fix code for an environment problem (`docs/1-initial-improvements/ideas.md` 3.1).

**M12. Show the schema task every table, not just six.** Each stage-02 task sees only the 6 entities that BM25 retrieves (`top_k=6` in `infrastructure/pipeline/db_schema.py`), so it can't reuse a table it doesn't see. On BookStack this produced three tables that track views (`PageView`, `RecentlyViewedItem`, `ItemView`), and two different ways to point at "any content item": `Favorite` has four nullable columns (`page_id`, `shelf_id`, `book_id`, `chapter_id`), while `ItemView` has `item_type` plus `item_id`. Later stages then have to map the same idea in different ways. Send the full list of table and field names (the whole BookStack schema was 58 fields, roughly 1–2K tokens), and keep retrieval only for the full definitions. Cost: a little more input per stage-02 call.

## 7. Low priority

Harder, slower to build, or less certain. Not less important.

**L1. A few-call generator.** The leader's 100% at ¥0.17, about 5% of our tokens, suggests a very different design. Read the whole spec once. Write one short plan: pages and routes, tables and seed rows, APIs, and the exact names and messages. Generate the backend in a few calls, then each page in one call with the full plan in view. Repair only build errors and failing tests. That is maybe 10–40 calls instead of hundreds. Seeing the whole spec at once also avoids inconsistencies between tasks that each see one requirement. Why low: it is a rewrite two weeks before the graded midterm, and it changes our architecture story. Decision point: if BookStack is still under about 50% after the High items, prototype it on `input/` next to the existing pipeline.

**L2. Fewer passes.** Fold obligations (03) into API design (05), and the UI existence tests (08) into stage 10. Fewer calls, but less checking of data access.

**L3. Parallel calls for independent tasks.** Saves time only. The design stages build on each other's results, so this needs care.

**L4. Remember repairs that worked,** and offer them to later tasks (`infrastructure/shared/agent/conventions.py`, `.arc/test_repairs.jsonl`).

**L5. Embedding search instead of BM25** (`infrastructure/shared/rag/`). Probably a small effect, and the embedding model must be served by the same endpoint.

**L6. More tools:** text search, run one test, show a diff (`infrastructure/shared/agent/tools/`).

**L7. A model per task.** By the formula, a model that costs 3× more pays off if it raises the pass rate by more than about 10% of itself (under budget). First find out which models the endpoint serves (open question 4).

## 8. Order of work

**Tonight, 2–3 hours, if Step 0 confirms the collapse:**
1. H1 (30 min), H3 (30 min), H2 (1–2 h), H4 items 1–5 (30 min).
2. Optional, to keep the runtime down: turn off the independent acceptance repair for this run (M10), and set the file-loop limit to 6 (H4 item 6).
3. Run BookStack only. Expect a longer run and a higher cost than the baseline. Compare with the table in 2.3. If it doesn't finish before the presentation, present the plan and the baseline, and bring the new number to the next session.

If Step 0 shows that the stages did not collapse, skip H2 and do H7 and H8 instead. They are prompt changes and just as quick.

**Before the midterm (11/19):** H5–H9, then M1, M4, M5 and M11. After each batch, one run of BookStack and Keep: the two smallest tasks (68 tests), and two different kinds of site. One full six-task run at the end.

**After the midterm:** the remaining Medium items, then the decision on L1.

## 9. How we test a change

- One change or one small batch per run. Record pass rate, cost, tokens, runtime, score and H1's table in `docs/runs/`.
- Before keeping a change, check rule 1 (generic) from section 1.
- Experiments use BookStack and Keep. The full six tasks are for the final run only.
- Do cheap local checks first. Stages 00–03 on `input/` exercise H2, H3 and H6 for little money, for example `uv run main.py input --output-dir outputs/x --stage 01_explore_requirement`. Still ask before any run that calls the model.
- The class leaderboard shows the latest submission per team. If an experiment scores worse, select the better submission again in the submission panel.

Results log:

| Date | Change | Tasks | Pass rate | Cost | Tokens | Runtime | Score |
|---|---|---|---|---|---|---|---|
| 2026-11-04 | none (baseline) | BookStack | 11.4% (4/35) | ¥3.54 | 1.427M | 55m39s | 9.75 |
| 2026-11-04 | none (baseline) | all six | pending | | | | |
| 2026-11-05 | Fengxing's branch `codex/validate-g…` (SQL validation, backend test generation, frontend recovery) | BookStack | 14.3% (5/35) | ¥48.76 | 23.244M | 614m57s | 7.54 |
| 2026-11-05 | first try: H2 item 5 (wait out platform errors), part of H2 (one failure stays local), H4 item 1 (stop repeated failures); see `docs/1-initial-improvements/first-try-changes.md` | BookStack **lite** (12 tests) | 16.7% (2/12) | ¥5.34 | 3.258M | 86m16s | 11.40 |
| 2026-11-05 | second try: H7/H8 for the final acceptance tests and stage 08 UI checks, plus partial file reads; see `docs/1-initial-improvements/second-try-changes.md` | BookStack lite | 16.7% (2/12) | ¥4.86 | 3.015M | 68m54s | 11.62 |
| 2026-11-12 | ArcFlash P1, local run (browser check did not run: relative `-o` path bug, fixed in `1ba80c8`); see `docs/3-arcflash/arcflash-changes.md` | BookStack lite, local grader-style tests | 0% (0/12; all fail on a duplicate "Books" link) | ¥0.18 est. | 0.065M | 3m57s | local, no score |
| 2026-11-12 | ArcFlash P1 rerun after the fix (`1ba80c8`); see `docs/3-arcflash/arcflash-changes.md` | BookStack lite, local grader-style tests | **100% (12/12)** | ¥0.20 est. | 0.107M | 7m30s | local, no score |
| 2026-11-12 | ArcFlash P2 (agent `1ba80c8`); see `docs/3-arcflash/arcflash-changes.md` | sample `input/` (another site), its own 6 tests | **100% (6/6)** | ¥0.23 est. | 0.103M | 14m44s | local, no score |
| 2026-11-13 | ArcFlash final agent (`272c11b`), P1 confirmation | BookStack lite, local grader-style tests | **100% (12/12)** | ¥0.20 est. | 0.090M | 10m12s | local, no score |
| 2026-11-13 | ArcFlash final agent (`272c11b`), P2 confirmation | sample `input/`, its own 6 tests | **100% (6/6)** | ¥0.18 est. | 0.064M | 7m28s | local, no score |

## 10. For the presentation (11/5)

1. **Achieved:** Smoke 100% (score 95.95, about 23% over budget). BookStack baseline 11.4% at ¥3.54, score 9.75. The leader has 155.11.
2. **What we learned:** the score formula. Pass rate counts about ten times more than cost, and one team cut its cost by 88% and still lost points. Our weak spot is robustness, not cost. The logs show one failed requirement (REQ-8.2, 1 of 24) in stage 03 stopping 4 of the 11 stages, including the whole backend and every button handler.
3. **Direction:** robustness first (H1–H5), then build and test the way the grader tests (H6–H9), then limits and savings on cost (H4, M5–M10).
4. **Architecture:** the same 11 passes, plus a guard between stages, limits in the shared loop, the global rules as a fixed prompt prefix, and a release check with rollback at the end.
5. **Challenges:** staying generic for sites we have never seen; telling app errors from test errors from environment errors; and cost will rise once the pipeline really runs end to end, so the savings have to come with it.

## 11. Open questions

1. Is there a time limit for the agent? (ARC-Bench Docs.) Decides H4 item 5 and M3.
2. How does the evaluator set the app's clock? (Docs.) Decides M2.
3. Does the task folder contain tests, a README or other files? (H1 prints it.) Decides H9.
4. Which models does the endpoint serve? (`GET $OPENAI_BASE_URL/models` with our key.) Decides L7.
5. What are the platform's prices per token type? With H1's token table and the platform's cost for two runs, we can work them out.

## 12. Corrections to older notes

- `docs/1-initial-improvements/ideas.md` section 4 and `docs/overview.md` section 5 say `playwright` must be added to `requirements.txt`. In the baseline code no Python file imports Playwright. The agent uses the npm package `@playwright/test` inside the generated app (`infrastructure/stages/frontend/ui/runtime.py:13`, `infrastructure/stages/frontend/ui/testing.py:177-182`), so it isn't needed.
- `docs/overview.md` section 5 says the vision model has no default name. Upstream fixed this: it falls back to `deepseek-flash` (`infrastructure/shared/models/vision.py:55`).
- `CLAUDE.md` describes `requirement-compilation-agent/` (13 passes, scripts `00_…py` to `12_…py`). The baseline ran `requirement-compilation-structure/` (11 passes, stages in `infrastructure/pipeline/`). Before implementing, decide which folder to build on. Suggestion: merge the three upstream commits (`d3da23e`, `47b4def`, `a0ad1a4`) into our fork so the fork equals the baseline, then work there.
