# Key insights

Facts and findings that hold **whatever the agent looks like** (upstream pipeline, ArcFable, ArcFlash or the next one). Read this before designing or changing an agent. Iteration-specific design lives in `1-initial-improvements/`, `2-arcfable/` and `3-arcflash/`.

Each item says how sure we are: **confirmed** (seen in a log or a run), **inferred** (fits the evidence, not proven) or **estimate**. Dates are 2026.

Contents: 1 The task and the platform · 2 The score · 3 How the grader tests the app · 4 Where the money goes · 5 Failure patterns that cost tests · 6 Results so far · 7 Rules for every agent · 8 Course schedule

## 1. The task and the platform

- **What we hand in:** an agent (Python source, ZIP), never a generated app. ARC-Bench runs `python main.py <requirements-dir> --output-dir <out>`, starts the app with `deploy.sh`, and runs hidden Playwright tests. The score comes from the pass rate and the model cost. (confirmed)
- **Input:** `requirements.yaml` (a tree of requirements, each leaf with Given/When/Then scenarios) plus reference screenshots. Output: React + Express + SQLite with `package.json`, `deploy.sh`, `frontend/`, `backend/` at the root, listening on `PORT`.
- **The output folder is not empty.** The runner runs `main.py /workspace/template/requirements --output-dir /workspace/template`: the requirements folder sits *inside* the output folder, next to the runner's own `.arc/` files. An agent that refuses a non-empty output folder fails every run (our first ArcFlash upload failed this way, 2026-11-13). Never delete or refuse what is already there. (confirmed)
- **Model access:** only through `OPENAI_BASE_URL` and `OPENAI_API_KEY` from the environment (text and vision model on the same endpoint). The model name may be hardcoded; ours is `deepseek-flash`. Do not let `.env` override the injected values and never zip or print `.env`.
- **List prices of `deepseek-flash`:** input ¥1.00, cached input ¥0.02, output ¥4.00 per million tokens. The platform billed ¥5.34 for a run we computed at ¥2.67 at list prices, so **billed ≈ 2 × list** (one data point, estimate).
- **Runner environment** (from a downloaded run's `preflight.json`): Playwright 1.57.0 with Chromium build 1200 preinstalled, Node v22.12.0. Using another Playwright version means a browser download; one from our network hung for 12 minutes. Build against 1.57.0. (confirmed)
- **Platform errors happen.** `503 Model accounting or configuration is unavailable` (`model_proxy_error`) appeared on the platform on 2026-11-04; one call hung 154 s before returning it. Platform unreliability lasted at least 16 minutes. A client with only the OpenAI SDK's default retries (two tries, 0.5 to 8 s) gives up too early. Waiting 15, 30, 60 and 120 s worked. (confirmed)
- **No run-time limit is known.** Our earlier agents took 55 to 86 minutes without being stopped. Keep a self-imposed limit anyway. (unknown, not documented)
- **`main.py` should exit 0 even when generation partly fails.** A non-zero exit might stop deployment, and a partial app still scores. A "finished successfully" message on the platform says nothing about quality.
- **A downloaded run is evidence.** It contains the app's database as the grader left it (`backend/data/app.db`), `.arc/runner-events.jsonl` with times, and `preflight.json`. From these you can tell which tests got how far. `docs/tools/read_graded_run.py "<run folder>"` prints them. The run page itself shows only totals, not which tests passed.
- **Six competition websites, 515 tests:** 12306 (142), BookStack (35), Ctrip (152), Keep (33), PrestaShop (86), Stack Overflow (67). The agent must stay general. A change that names a website, page, entity or field is wrong; ask "would it help Keep or Ctrip as much as BookStack?".
- **Task variants:** "BookStack" is 35 tests (24 leaf requirements); "BookStack lite" is 12 tests (8 requirements, 12 scenarios). The sample in the agent's `input/` is a small 12306 auth app (4 requirements, 6 example tests). Local copies: `docs/test-inputs/`.

## 2. The score

From the "?" panel on the leaderboard; it reproduces every leaderboard row we checked to two decimals.

```
p = pass rate in percent     N = number of tests     b = cost in ¥ (minimum ¥0.10)
E (budget) = 0.4 × N × p ÷ 100   =   ¥0.40 × number of passed tests
r = b ÷ E, clamped to 0.01 .. 100
γ = 0.1 if r ≤ 1 (under budget), 0.2 if r > 1 (over budget)
score S = p ÷ r^γ          (highest possible: 158.5, at r = 0.01)
```

In words: each passed test earns ¥0.40 of budget. Spending under budget is a bonus (a factor up to 1.585), spending over budget a penalty.

| Change | Score factor, under budget | Score factor, over budget |
|---|---|---|
| Pass rate × 2 | × 2.14 | × 2.30 |
| Cost ÷ 2 | × 1.07 | × 1.15 |
| Cost ÷ 10 | × 1.26 | × 1.58 |

- **Pass rate dominates.** Doubling it is worth about 15 times as much as halving the cost.
- **Break-even rule** for a change that adds model calls: if cost grows by a factor c, the pass rate must grow by more than c^0.09 (under budget) or c^0.17 (over budget). Doubling the cost needs +6.5% of the pass rate under budget, +12% over budget.
- **Spending is fine when it buys passed tests**, because each one adds ¥0.40 of budget. Over budget it hurts twice as hard, so every loop needs a hard limit on rounds, tokens and time.
- **Worked example (BookStack, N = 35):** 4 passed, ¥3.54: E = ¥1.60, r = 2.21, S = 11.43 ÷ 2.21^0.2 = 9.75. The leader: 35 passed, ¥0.17: S = 155.1.
- **Real case:** a team cut its cost by 88% (¥21.15 to ¥2.47) while its pass rate fell from 74.3% to 54.3%; its score fell from 64.45 to 60.75.
- **Smoke task:** 100% pass, score 95.95 means about 123% of budget spent; the best team (118.05) spent about 19%.
- **Overall leaderboard:** needs one submission that completes all six tasks. Passed tests, test totals and costs are summed first, then scored once. Budget at 100% is ¥206; the course PDF estimates ¥300 for six tasks with DeepSeek (over budget even at 100%).
- **Leaderboard, BookStack, 2026-11-04 evening:** 155.11 (100%, ¥0.17) · 84.95 (74.3%, ¥2.72) · 60.75 (54.3%, ¥2.47) · 33.15 (34.3%, ¥5.68) · 1.41 (2.9%, ¥13.43).
- **What the leader's cost implies (inferred):** ¥0.17 at flash prices is about 30,000 output and 50,000 input tokens, so a handful of calls. Their agent does not run a design pipeline.

## 3. How the grader tests the app

Learned from two graded lite runs, a downloaded app, and the sample's example tests (`input/tests/helpers.ts` in the agent folder). These are the findings that decided most of our results.

- **Elements are found by role and exact visible name,** for example `getByRole('button', { name: 'Save Book' })`, in strict mode. Hidden test IDs are useless to the grader. (confirmed)
- **Two matches fail the test.** A second "Books" link (site header plus breadcrumb) on six pages gave `strict mode violation: resolved to 2 elements`. Fixing that and one field name by hand took a local grader-style run from 3/12 to 12/12. A name must exist **once per page**. A value shown twice (a username in the header and in the body) breaks an exact text lookup the same way.
- **A field is named by what the requirement calls it,** including a placeholder text: the requirement said "Write your page content here..." and the generated hidden label "Page content" replaced it as the accessible name. Add no label that renames a field. Do not rename or paraphrase anything the requirement spells out.
- **Role matters.** Opening a page is a link, doing something is a button ("Create New Book" was a link, "Save Book" a button). Where the requirement gives no role, the real helpers look up one role, while a lenient test would accept either. A named list or panel may need `role="region"`; radio groups, password fields and date inputs need standard markup.
- **Test data is created through the UI,** not inserted. 10 of the 12 lite scenarios start with "UI-created Book" or "UI-published Page", so the whole create flow must work for the grader. 7 of 8 lite requirements depend on that one flow. The grader's record names look like `Book 5.1 [811eab91d800439c-w0-REQ-2-1-Show-a-uniquely-identified-item]` (long, with brackets).
- **Tests navigate like a user** (click "Books" from a book page, not jump to a URL). Page-by-page tests that start each step from the home page gave 9/12 on an app that scored 3/12 when navigated like a user.
- **Do not ship the scenarios' data.** Seed files that held "Book 6.3.1" and similar names are wrong when the scenarios say the data is created through the UI.
- **Do not add controls the requirement does not ask for.** Copying "Shelves", "Settings" or "Login" from a screenshot adds names that can collide with the grader's lookups.
- **Native form validation is invisible to role-based tests.** `required` or `type="email"` blocks a submit silently. Use `<form noValidate>` and show problems with `role="alert"`.
- **Our own checks have to be written like the grader or they mean nothing.** Checks that read the *design* agree with the design, not with the requirement: the second try reported 8 of 8 acceptance tests green against 2 of 12 graded. Tests written from the requirement text alone, using role and exact name, caught the failures.
- **Local grader-style tests did not predict the grader once:** 9/12 locally, 2/12 graded (second try). What the grader waits for after a book is saved is still unknown. Treat 12/12 locally as necessary, not sufficient.
- **A stated role is looked up as that role.** `"Global navigation"(role=navigation)` rendered as `<section aria-label>` (a region) failed all 86 PrestaShop tests: the grader evidently checks that landmark at the start of every test, because every requirement repeats "Global navigation remains available across pages". The three downloaded specs use 18 roles (button, region, textbox, link, checkbox, dialog, tab, radio, combobox, listitem, navigation, row, article, status, spinbutton, searchbox, timer, group); each needs its own element (`<nav>`, `<tr aria-label>`, `<input type="number">` ...). (confirmed 2026-11-13, `4-arcflash-update/evidence.md` C1)
- **An action named without a role is a button or a link.** The Ctrip spec says so outright ("Actions described only as controls may be buttons or links"). A `menuitem` the spec did not ask for is invisible to that lookup. (confirmed, C2)
- **The grader clicks, and a click hovers first.** A menu that opens on mouse-enter and toggles on click closes again under Playwright's `click()`. About 48 Ctrip tests in a row failed on "My account → Orders / Personal center". Hover and click must both open. (confirmed, C2)
- **Fields named with hint text are likely found by placeholder.** "Write your page content here..." with a label but no `placeholder` failed every page test on BookStack (6) while a role-and-name lookup works. Give every field its label and `placeholder` = its name. (hypothesis consistent with all evidence, C3)
- **Steps fail after about 10 s; one worker; a new worker after each failure.** Seen as 10.9 s between consecutive sign-ins and as `-w0-`, `-w1-` in the grader's record names.
- **The grader scopes a lookup exactly when the requirement names the area.** "Click Log in inside that form" (Stack Overflow) is scoped: v2 had two "Log in" buttons and scored 50/67. "Click the Sign in submit button" (PrestaShop) is not: v4 had two "Sign in" buttons and the graded database holds one session for the whole test phase. So a duplicate name is harmless only where the requirement scopes it; our tests must scope exactly where the requirement does. (confirmed 2026-11-14, `6-arclaser/evidence.md` 6.4)
- **A control the requirement puts inside a named area must be rendered inside it.** "Question feed (role=region) displays Ask Question" plus "Click Ask Question in Question feed": v4 put the button above the region and the grader created no question at all (22/67 against v2's 50). Scoped steps ("in X", "within X") occur in 117 scenario steps on five of the six sites. (confirmed, evidence.md 6.2)
- **One menu entry rendered as text can stop a whole flow.** 12306's "Information management" was a `<div>`; every booking first adds a passenger through it, so no passenger and no order was created (65/142 against v2's 108). (confirmed, evidence.md 6.3)
- **Calibrated suites now predict the grader.** Written with these conventions, local suites reproduce the graded results on the shipped apps: BookStack 29/35 with the same 6 failures, PrestaShop 0, Ctrip with the same failing block (`test-inputs/README.md`).

## 4. Where the money goes

Measured on the first local run of the upstream pipeline (155 calls, 2.78M input and 0.51M output tokens) and later runs. Shares are estimates at relative prices.

- **Hidden reasoning is about half the cost.** 85% of all output tokens were reasoning, though visible answers (all the code edits) were under 10% of cost. `reasoning_effort: low` did not keep it short: single calls used up to 30,000 reasoning tokens. With thinking switched off (`deepseek-flash`), ArcFlash calls showed 0 reasoning tokens.
- **The repair and acceptance phases are the expensive part,** not the design. In the upstream pipeline the last stage (frontend wiring plus acceptance tests) was 75% of cost, and in the first lite run stage 10 was 49%. Its independent acceptance phase changed no application file, and 3 of 4 first failures were mistakes in generated tests.
- **One failed loop cost 38% of a run.** It repeated the same failure on the same test line 27 times, then threw all edits away. Stop a loop when the same failure appears twice.
- **Environment problems look like code bugs.** A local proxy made every browser wait 600 s; the model guessed a cause each time and edited correct code (about 90k tokens, 1.5 hours). Treat timeouts as environment problems, set `NO_PROXY`/`no_proxy` for 127.0.0.1 and localhost, and wait 60 to 120 s for a local server, not 600.
- **A test can be impossible.** A generated assertion read `response.headers()["set-cookie"]`, which Playwright never returns; no backend change could pass it, and the repair loop spent 10 rounds changing the app. When a repair fails, the app and the test can both be wrong.
- **Prompt order decides the cache.** Providers cache only the identical start of a prompt. Put stable content first (rules, task, unchanged files) and changing content last. A cached token costs 2% of an uncached one. Reordering alone was estimated to save 8 to 12% of cost; shared rules placed behind stage-specific text could not be reused at all.
- **Rejections that produce nothing cost a round:** about 11% of cost was calls rejected for breaking a rule (empty content, tool-call markup instead of JSON, reads of files not allowed). Tell each task exactly what it may read. A wrong file path in one read request cost a full repair round, 10 times in a row.
- **Degenerate answers exist.** One flash call looped on whitespace and cost 32,000 tokens and 144 s. Stream with an early stop and cap output per call.
- **Many small calls cost more than a few big ones.** Upstream: 155 calls for 4 requirements. ArcFable on lite: 238 calls, 2.95 to 3.83M tokens. ArcFlash on lite: 13 to 15 calls, about 75,000 input and 15,000 output tokens, about ¥0.20 billed.
- **Time follows output length:** about 120 output tokens per second overall; calls under 500 output tokens averaged 4.5 s, calls over 2,000 averaged 40 s. The endpoint itself can be slow (one frontend call of 4,450 tokens took 255 s, another of 5,295 took 34 s).
- **The endpoint's speed changes about 30 times between runs.** The same test-writer call (68k input, ~4k output) took 14 to 17 s in the v2 run (2026-11-13 09:15 Beijing) and 500 to 600 s in the v3 run (19:50 the same day); a probe on 2026-11-14 13:05 gave 18 tokens/s. Fast-endpoint timings say nothing about a graded run. A time limit tuned on a fast day cancels every repair on a slow one (v3: 290 → 127 tests). (confirmed, `5-arcflash-v4/plan.md`)
- **The endpoint ends every request by 20 minutes.** No call in any downloaded run lasted longer than 1,200.8 s; four ended at 1,200.16 to 1,200.83 s with no usage record (v3 Ctrip plan, v3 12306 plan and tests:4, v3 Stack Overflow plan-fix-2). Cuts also come earlier (714, 805, 1,100 s). So a request in flight is bounded at about 20 min, and at slow speed any answer longer than about 20 min of output arrives in pieces. (confirmed 2026-11-14)
- **Runtime is the output tokens on the critical path divided by the endpoint's speed.** v4 wrote fewer output tokens than v2 on five of six sites (12306 187k against 254k) but ran at 11 to 17 tokens/s against 190 to 250, so 12306 took 101 min instead of 39. Screenshot notes are latency-bound: about 60 to 117 s per call for 200 tokens on a slow day. To be fast on a slow day, cut the tokens and the number of calls that sit on the critical path, not the total. (confirmed, `6-arclaser/evidence.md`)
- **Long repair answers are mostly repetition, also on ARC-Bench.** In the v4 graded runs, every repair round that hit the token limit three times (36k tokens) held 85 to 92% no-op pairs (SEARCH equal to REPLACE) and only 13 to 36 real changes. Two of them (12306, Stack Overflow) were then dropped whole because the model left out the END lines. (confirmed)
- **A full-plan re-ask can return the identical plan.** Ctrip's and PrestaShop's plan-fix-2 answers were byte-identical to plan-fix-1 (19k and 15k tokens; PrestaShop's took 18.6 min). (confirmed)
- **A stream can be closed mid-answer without an error.** Calls of 714 to 1,200 s ended with no finish reason and no usage record; the SDK just stops iterating. Treat that as cut and continue it, never as a finished answer. (confirmed, v3 Ctrip and PrestaShop)

## 5. Failure patterns that cost tests

- **One failure must not collapse the rest.** On 2026-11-04 a single 503 lost one requirement (REQ-8.2) in stage 03; later stages loaded the saved file, found no entry for it, and crashed. The backend and all button handlers were never built: 4 of 35 tests passed. The cost of the platform error was one test, the cost of the crash was 31. Whatever the architecture: (1) one broken requirement costs only its own tests, (2) every loop has limits on rounds, tokens and time, (3) the run always ends with an app that builds and starts.
- **A loader that demands an entry for everything turns one gap into a crash.** Fill missing entries with empty records instead of raising.
- **Tests that agree with the design are not independent.** See section 3.
- **Building in file order ignores dependencies.** Nothing read the YAML `dependencies` field, so pages were built and tested before the flow they depend on existed.
- **Shared structure written by many independent model tasks drifts.** The header existed in 10 files, each written separately; the design said navigation on 2 of 9 pages while REQ-1.1 said "Books" stays available everywhere. One shared layout, written once, avoids it.
- **Code and our own tests can agree on the same mistake.** When the test helpers lack a role (no `navigation` helper), the test writer uses the nearest one (`region`) and passes the wrong code. Give the test writer every role the spec uses, and check tests against the spec's roles too.
- **Read the graded database before guessing.** Empty tables show how far all tests got; the worker index in record names and 10 to 11 s gaps between sign-ins map single failures and whole blocks to one shared step (`tools/read_graded_run.py`).
- **A prompt rule alone is not enough.** The upstream rule about field names did not stop the wrong "Page content" label in two runs; a static check on the output did. Prefer a check over a rule where a check is possible.
- **A check must not outlast the budget.** With only a 30 s test timeout, every failing test held a worker 30 s: 137 failing Ctrip tests made one check take 1,195 s, and no repair round fit in the time budget. A 10 s step limit (what the grader uses) cut checks to 56 to 309 s. The check itself makes no model calls.
- **Never combine files from two different answers.** A re-ask for one missing file returned a version that imported a helper from its own `shared.jsx`; the first answer's `shared.jsx` was kept, the build failed, and with no repair left the empty template shipped: Ctrip 81 → 0 tests. Files written together fit each other. (confirmed, v3 Ctrip)
- **An app that does not start scores 0, so its repair must not depend on the clock.** A one-line build error is cheap to repair and worth every test.
- **Failures cluster on a few shared steps.** In v4's own test results, the top one or two failing lookups hold most failures: Stack Overflow 42 of 61 (the sign-in and sign-up buttons), PrestaShop 38 of 53, 12306 36 of 79. Fixing the cause of the biggest cluster first is worth more than a long answer that touches everything. (confirmed)
- **A wrong test can blind the repair loop.** Our Stack Overflow tests clicked `button "Log in"` unscoped on a page where the header and the form both have one, so 35 tests stopped at sign-in. v2's app had the same two buttons and scored 50/67, so the grader scopes that lookup (because that requirement says "inside that form"; see section 3). With most tests stopped at sign-in, the check never reached the broken question flow; the grader created no question at all. (confirmed)
- **Pass rate falls with spec size.** v4: BookStack (24 leaves) 100%, Keep (16) 97%, but Stack Overflow (52) 33%, PrestaShop (55) 45%, 12306 (93) 46%, Ctrip (97) 63%. The large specs are where the tests are (447 of 515). (confirmed)
- **A model's copy of spec data loses items.** The plan copied the seed rows and dropped 18 of 24 Stack Overflow accounts; the backend seeded the copy, and every scenario signing in with a missing account failed (18/67). Pass the spec's own lines through, and check the output for every identifying value (emails, usernames, numbers) mechanically. (confirmed 2026-11-15, `7-arclaser-v2/README.md` 2.1)
- **A lenient test lookup hides a grader failure.** Our tests and our calibrated Ctrip suite accepted "button or link" for the account menu's entries; the build rendered buttons and the grader failed about 50 tests in a row while our tests passed 129/152. Own tests far above the grader point to a lenient lookup. (confirmed 2026-11-15, 2.2)
- **Continuing a cut stream mid-string corrupts it.** At every seam the model dropped or repeated a few characters (`"in": "` + `"Filter"`); one plan failed to parse after 68 minutes. Continue from the last complete line. (confirmed 2026-11-15, 2.3)
- **Stop rules can waste the budget.** "Half the tests pass: stop", "two rounds without gain: stop" and a 120-minute repair limit ended every graded ArcLaser site at 37 to 118 of 180 minutes, while repair rounds kept retrying the same top failure groups. (confirmed 2026-11-15, 2.4)
- **Reasoning tokens count against the answer limit.** With thinking on, an 8,000-token repair limit was all reasoning and no edit came out. Thinking needs a much larger limit (32k), and a request cut while still reasoning must not be retried as if nothing arrived. (confirmed 2026-11-16, `8-arclaser-v3/README.md` section 3)
- **A stronger model does not write a better first version by itself.** `deepseek-v4-pro` writing plan and code gave first checks of 8/152, 16/142, 3/86, 0/66 against flash's 51, 33, 31, 0 to 2: its short shell answers left out planned layout controls, and it omitted the closing `=== END FILE ===` in 18 of 31 module answers. The same model with thinking did better than flash at repairs on a plateau (replays and lanes). Measure a model per job, not overall. (confirmed 2026-11-16, section 4)
- **One test file that does not parse stops every test.** Playwright loads all files before running any; a duplicate `const` in one generated file made every check of ArcLaser v3's 12306 run report 0 of 0, and 25 repair rounds ran blind (65 graded against v2's 101). Check that each generated test file loads, and treat 0 of 0 as a broken yardstick, never as a result. (confirmed 2026-11-16, `9-arczenith/README.md` 2.1)
- **"From Y" places a control inside area Y, like "in Y".** "Open Addresses from Account overview" (a named region): v3 rendered the links after the region and the grader's scoped lookup timed out on 29 of 31 signed-in tests (41/86 against v2's 61). (confirmed 2026-11-16, 2.2)
- **`status` and `alert` take their name only from `aria-label`, never from their text.** `getByRole('status', { name: 'Login successful' })` cannot match `<div role="status">Login successful</div>`. Our tests used this form for messages the spec gives no name, so 53 of 109 first-check failures on ArcLaser v2's 12306 could not pass whatever the app did. (confirmed 2026-11-16)
- **Check a model's price against the bill before relying on it.** `deepseek-v4-pro` was assumed at 3 times flash; the graded bill puts it near 4.6 times for the same tokens, about ¥14.5 of v3's ¥23.14 (estimate: the bill minus the flash calls at the factor 1.4 measured on v2). (confirmed 2026-11-16, 2.4)
- **Relative paths:** a relative output path was resolved twice by a browser harness, so the check never ran and a bad app shipped. ARC-Bench may pass relative paths. Resolve to absolute early.

## 6. Results so far

| Run | Task | Tests | Cost | Time | Score | Note |
|---|---|---|---|---|---|---|
| Smoke, unchanged starter | Smoke | 100% | cost ~123% of budget | | 95.95 | best team 118.05 |
| Baseline (upstream, `a0ad1a4`) | BookStack | 4/35 (11.4%) | ¥3.54, 1.43M tokens | 55 min | 9.75 | 503 collapse (section 5) |
| First try (changes 1 to 3) | BookStack lite | 2/12 (16.7%) | ¥5.34, 3.26M tokens | 86 min | 11.40 | second "Books" link |
| Second try (changes 4 to 8) | BookStack lite | 2/12 (16.7%) | ¥4.86, 3.02M tokens | 68 min | 11.62 | cause not found; local grader-style 9/12 |
| ArcFable | lite, local only | local grader-style 12/12 after fixes | about 2.95 to 3.83M tokens | | not submitted as far as these notes show | replaced by ArcFlash |
| ArcFlash `272c11b` | lite, local | grader-style 12/12 | about ¥0.20 billed (estimate) | 10 min, 13 calls | not yet graded | first upload failed on the output-folder layout; fixed in v2 |
| ArcFlash `272c11b` | sample `input/`, local | the sample's own tests 6/6 | about ¥0.18 (estimate) | 7.5 min | | |
| ArcFlash v2 (`8e7bdf0`) | **all six sites, ARC-Bench** | **290/515 (56.3%)** | ¥16.49, 14.37M tokens | 164.5 min | **68.44** | PrestaShop 0/86, Ctrip 81/152, 12306 108/142, SO 50/67, Keep 22/33, BookStack 29/35 (score 109.82, ¥0.69, 3.8 min); causes in `4-arcflash-update/evidence.md` |
| ArcFlash update (`ab7a57f`) | BookStack, PrestaShop, Ctrip, local grader-style suites | 35/35, 20/21, 8/18 (shipped app: 29, 0, 8) | ¥0.64, ¥1.57, ¥1.99 (estimates) | 11, 56, 66 min (slow endpoint) | not yet graded | ZIP v3; change log in `3-arcflash/arcflash-changes.md` |
| ArcFlash update v3 (`ab7a57f`) | **all six sites, ARC-Bench** (19:50, slow endpoint) | 127/515 (24.7%) | ¥5.65, 4.25M tokens | 420 min | 30.72 | BookStack 35/35, PrestaShop 20/86, Keep 23/33, 12306 49/142, Ctrip 0, SO 0: no repair ran (time limit), Ctrip shipped the template; `5-arcflash-v4/plan.md` |
| ArcFlash v4 (`f64e202`) | BookStack, PrestaShop, Ctrip, local grader-style suites | 35/35, 20/21, 15/18 | ¥0.85, ¥2.06, ¥2.52 (estimates) | 27, 54, 71 min | graded below | ZIP `arcflash-2026-11-14-v4.zip`; `5-arcflash-v4/plan.md` |
| **ArcFlash v4 (`f64e202`)** | **all six sites, ARC-Bench** (15:53, slow endpoint) | **289/515 (56.1%)** | ¥10.24, 9.45M tokens | 604 min | **71.51 (best)** | 12306 65, BookStack 35/35, Ctrip 96, Keep 32/33, PrestaShop 39, SO 22; same pass count as v2, lower cost; analysis `6-arclaser/evidence.md` |
| ArcLaser (`arclaser` branch) | free checks only (2026-11-14) | replays: repair text −66% with 86% of real changes kept; plan-fix calls 0 | | | not run yet | paid lanes wait for a yes; `6-arclaser/arclaser-changes.md` |
| **ArcLaser (`574f5b5`)** | **all six sites, ARC-Bench** (2026-11-15 14:00) | **316/515 (61.4%)** | ¥6.76, 8.22M tokens | 479 min | **82.24 (best)** | 12306 90, BookStack 35/35, Ctrip 80, Keep 33/33, PrestaShop 60, SO 18; causes in `7-arclaser-v2/README.md` |
| **ArcLaser v2 (`8991a64`)** | **all six sites, ARC-Bench** (2026-11-15 21:37) | **365/515 (70.9%)** | ¥13.11, 16.96M tokens | 566 min | **90.19 (best)** | 12306 101, BookStack 35/35, Ctrip 81, Keep 33/33, PrestaShop 61, SO 54; own tests within ~8 of the grader; `8-arclaser-v3/README.md` |
| ArcLaser v3 (`973d722`) | **all six sites, ARC-Bench** (2026-11-16 15:32) | 352/515 (68.3%) | ¥23.14, 15.16M tokens | 944 min | 81.88 | 12306 65 (no test loaded), BookStack 35, Ctrip 123 (+42, longer repairs), Keep 32, PrestaShop 41 (links outside a named region), SO 56; pro cost about ¥14; `9-arczenith/README.md` |
| **ArcZenith (`636d034`)** | **all six sites, ARC-Bench** (2026-11-16 23:21) | **403/515 (78.3%)** | ¥13.54, 20.48M tokens | 798 min | **100.24 (best)** | 12306 90, BookStack 34, Ctrip 130, Keep 33/33, PrestaShop 68, SO 48; `9-arczenith/README.md` section 6 |
| ArcFable | BookStack, ARC-Bench | 16/35 (45.7%) | ¥21.40, 16.52M tokens | 370 min | 35.91 | for comparison with ArcFlash's 29/35 at ¥0.69 |

Leaders for reference: BookStack 100% at ¥0.17 (score 155.11). Another group's branch: 14.3% at ¥48.76, 23.2M tokens, 615 min (score 7.54).

## 7. Rules for every agent

1. **Generic.** No prompt, check or code path names a website, page, entity or field.
2. **Measured.** One change, or one small batch, per run. Compare pass rate, cost and score. A change that adds model calls must clear the break-even rule (section 2).
3. **Paid runs need a yes.** Full pipeline runs and ARC-Bench runs spend real money; ask first.
4. **Exit code stays 0** when generation partly fails.
5. **Never print, commit or zip `.env`.** Keep ZIPs out of the agent folder, because the packaging script would pack them.
6. **Check against the requirement, in the grader's words.** Role plus exact name, data through the UI, navigation like a user.
7. **Every loop has a limit** (rounds, tokens, time), stops on a repeated failure, and treats environment errors separately from code errors.

## 8. Course schedule

Course: Agentic Software Engineering (CS4810J), SJTU. Dates from the course outline; confirm on Canvas.

| Date | What |
|---|---|
| 11/5 | Ungraded preliminary presentation (rehearsal) |
| **11/19** | **Mid-term presentation, graded: at most 5 minutes plus 3 minutes Q&A (changed from 8 + 2, told 2026-11-17).** Order drawn at random; two random students ask critical questions, and asking good questions is also graded |
| 11/26 to 12/24 | Practice: feature enhancement and bug fixing |
| **12/31** | **Final presentation** |
| about 2027-01-10 | Final agent code due (10 days after the final presentation; confirm the date) |

Both presentations cover: (1) what we achieved on arc-bench (scores, pass rate, cost), (2) our improvement direction, (3) the improved architecture, (4) the challenges we are tackling.

How to submit: `python3 scripts/package.py` inside the agent folder, upload the ZIP on ARC-Bench under Competitions (runtime Python, enter Base URL and API key, no model name), then open the task and click **Run** (uploading starts nothing). Debug on the Smoke task first (1 task, cheap). Only the team leader can upload and run.
