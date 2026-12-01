# ArcLaser Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task by task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Name.** ArcLaser is the generation after ArcFlash. A laser puts little energy on one exact spot. That is the idea of this generation: **every model token goes at a known target.** Code does whatever code can do (fixing the plan, grouping pages, spotting a test that looks in the wrong place), the model writes only what code cannot, and each repair aims at the one failure that blocks the most tests instead of rewriting everything.

**Goal.** Raise the pass rate on large specs (52 to 97 leaves, 447 of the 515 tests), which is where v4 lost its tests, and halve the output tokens on the critical path, so a run on a slow endpoint takes about half as long. Do this with general mechanisms only: nothing may know which website it is building.

**Architecture.** ArcFlash's skeleton stays (one plan, backend and frontend in parallel, one local check, repair rounds, ship the best version); it reached 100% and 97% on the two small specs. Five parts change:
1. **Repairs** become small and aimed: the failures are grouped by the step they fail on, the model sees the three biggest groups and only the files they involve, the answer is capped at 8k tokens and cut off when it starts repeating itself, and there are more, shorter rounds. A build error gets a 2k-token fix instead of a full round.
2. **Our own tests** scope a lookup the way the requirement does ("inside that form"), and the check report says so when a test hits two matches, one in the header and one in the page. A wrong test no longer hides the real failures behind it.
3. **The plan** is fixed by code instead of by resending it: no plan-fix calls. Code groups pages into modules by requirement group, so a flow (booking, then payment) stays in one module.
4. **Waiting** is removed from the critical path: the plan no longer waits for screenshot notes, and the frontend's shared files are written in a small call of their own, so all page modules then run at the same time.
5. **Generality** gets a yardstick: a rule audit, and a held-out spec of a new kind of app that is never used to tune anything.

**Tech stack.** Python 3.12 (`unittest`), the agent in `requirement-compilation-structure-arcflash/` (package `arcflash`; the package keeps its name, the agent is labelled ArcLaser), generated apps in React 18 + Express 4 + SQLite, Playwright 1.57.0.

**Spec.** `docs/6-arclaser/evidence.md` (causes E1 to E8 with evidence). Background: `docs/key-insights.md`, `docs/5-arcflash-v4/plan.md`, `docs/3-arcflash/arcflash-changes.md` (what ArcFlash is).

## Targets

| What | v4 | ArcLaser target | How measured |
|---|---|---|---|
| Output tokens on the critical path, large sites | 111k to 151k | **at most 60% of v4's on every site** | `run.json` `timeline` (Task 12); independent of endpoint speed |
| Model calls one after another before the first check | notes wave(s) + plan + 1 to 3 plan calls + 2 code calls | **plan (+ its continuation) + shell + module** | `timeline` |
| Real changes per 1k repair output tokens | 0.4 to 1.3 in long rounds | **at least 3** | replay (Task 3) and paid lanes |
| Local grader-style suites | BookStack 35/35, PrestaShop 20/21, Ctrip 15/18 | **no site lower** | `scripts/grade_local.py` |
| Stack Overflow and 12306 suites (new in Task 1) | v4 shipped builds | **ArcLaser's build passes more than v4's** | Task 1 suites |
| Held-out spec (new in Task 13) | none | **recorded, never tuned on** | Task 13 suite |
| Estimated cost per site | ¥0.74 to ¥2.51 | **not higher** | `run.json` |

Next ARC-Bench aim (the user's step): at least 65% (335 of 515), no site below its v4 result, each site under 90 min on a slow endpoint.

## Global Constraints

- **General only.** No website, page, entity, field or control name from any task goes into agent code, prompts or unit tests (CLAUDE.md "Never tune it to `input/` or to one task"). Unit-test fixtures use the existing notes app (`tests/fixtures/golden/`) or invented names. Recorded runs may be *replayed* (read as data) to measure a change, never copied into prompts.
- **Evidence from two sites or from the input format.** A new rule or check must be justified by failures on at least two sites, or by the requirements format itself (for example `"Name"(role=x)` annotations, `REQ-n` groups). Record the evidence in the change log.
- **No new kind of model call on the critical path,** except the 2k-token quick fix (Task 5) and the shell call (Task 10), which each replace a larger one. Report the token effect of every task in the change log.
- Prompt text may grow by at most about 1,500 characters in total; `rules.md` (the system prompt of every call) by at most 500.
- Paid runs (the agent on real requirements, ARC-Bench) only after the user says yes. Unit tests, replays of recorded runs, and grader-style suites against already-built apps are free.
- Never read, print or zip `.env`. Never edit `docs/*/benchmark-runs/` or `docs/*/builds-*/` (evidence); patch copies in a scratch folder.
- Work on a new branch `arclaser` from `arcflash-v4` (`2d35938`) in `requirement-compilation-structure-arcflash/`. Commit after each task with the attribution lines from the session's system reminder.
- Unit suite: `uv run python -m unittest discover -s tests` stays green after every task (run it in Task 0 to get the starting count).
- Problem texts shown to the model are part of the interface: unit tests assert them exactly.

## Review Focus

1. **The repetition guard must not stop a good answer.** Real changes that come after a few no-ops must survive; only a *run* of 8 bad pairs stops the stream (Task 3; replay numbers in evidence.md 2.5).
2. **Closing an EDIT block at the next header** must keep only complete SEARCH/REPLACE pairs; a pair cut in the middle is dropped. FILE blocks keep their current rule (an open FILE block is dropped), because half a file is worse than none (Task 2).
3. **Flow modules:** a page with no requirement, the home page, and a requirement group with more pages than the module limit (Task 8).
4. **Code-fixed plans:** moving a runtime name to `shows` must not remove a fixed name that only *looks* dynamic, such as a name with brackets copied from the requirement text (Task 7).
5. **Test-scope triage** must fire only when the two matches are in different areas (layout and page), not for two buttons inside the page (that one is an app bug) (Task 6).
6. **Containment check** (Task 6b): a control that appears both inside and outside its area is fine; only a control with no occurrence inside is reported. Nested tags of the same name must not end the span early.

---

### Task 0: Branch, baseline, label

**Files:** `arcflash/pipeline.py` (agent label), `README.md`, `scripts/package.py` (ZIP name only)

- [ ] Create the branch: `cd requirement-compilation-structure-arcflash && git status --short && git switch -c arclaser`. Expected: a clean tree.
- [ ] Record the unit baseline: `uv run python -m unittest discover -s tests 2>&1 | tail -3` (expect `OK`; note the count).
- [ ] Label: `run.json` `"agent": "arclaser"`, log prefix `[arclaser]`, ZIP name `arclaser-<date>.zip`. Update the unit tests that assert the old strings. Keep the package name `arcflash` (renaming it would touch every import for no gain).
- [ ] Commit `arclaser: branch and label`.

### Task 1: Find what broke Stack Overflow and 12306 (free, evidence first)

Evidence E8 is open: the grader created no question on Stack Overflow and no order or passenger on 12306 in v4, while v2 did. Before changing the agent for these flows, find the cause. These suites also give us the yardsticks we lack for two of the four large sites.

**Files:** create `docs/test-inputs/stackoverflow/grader-style-tests/` and `docs/test-inputs/12306/grader-style-tests/` (each with `helpers.ts` copied from `docs/test-inputs/grader-style-helpers.ts`), update `docs/test-inputs/README.md`, append findings to `docs/6-arclaser/evidence.md` section 6.

- [ ] Read `docs/test-inputs/README.md` "Add a suite for another site". Requirements: `docs/5-arcflash-v4/builds-2026-11-14/<site>/requirements/`.
- [ ] Write 10 to 15 tests per site, weighted to the shared steps the evidence names: Stack Overflow sign in (scoped to the "Log in" region, as the spec says "inside that form"), ask a question and see its detail, answer it, comment; 12306 sign in, search, open the booking form, add a passenger, submit an order, pay, see it in the order center. Write them from the requirement text only, with the grader's conventions.
- [ ] Calibrate against the four shipped apps (copy each build to a scratch folder first; `grade_local.py` copies the app without its database):
  `uv run python scripts/grade_local.py <build> ../docs/test-inputs/<site>/grader-style-tests --port 3431`
  for v2 (`docs/3-arcflash/benchmark-runs/arcflashv2-build2` = Stack Overflow, `arcflashv2-build1` = 12306) and v4 (`docs/5-arcflash-v4/builds-2026-11-14/stackoverflow`, `.../12306`). **Bar: v2 passes clearly more than v4 on each site** (graded 50 vs 22 and 108 vs 65), and the v4 failures sit in the create flow. If not, the suite does not model the grader yet: fix the suite, not the app.
- [ ] Also check PrestaShop's sign-in scope: run the existing PrestaShop suite's sign-in tests against the v4 build with the submit button looked up (a) in the whole page and (b) inside the sign-in form's region. Record which one matches the graded result (39/86).
- [ ] For each v4 failure, find the cause in the v4 app (open the page in a browser if needed: `cd <copy> && PORT=3431 bash deploy.sh`). Name the mechanism in general words (for example "a flow split over two modules lost the selected record between pages" or "a required field had no label"), and say which ArcLaser task covers it. **If a cause is general and no task below covers it, stop and add a task to this plan before going on.** If it is specific to one site, record it and change nothing.
- [ ] Commit the suites and findings (docs are outside the agent repo: no commit needed for them; commit only if the agent repo changed).

### Task 2: An EDIT block is closed by the next header (E1)

12306 a1.1 (0 END lines in 259 blocks) and Stack Overflow a1.2 (3 in 191) were dropped whole.

**Files:** `arcflash/blocks.py`, `tests/test_blocks.py`

- [ ] Failing tests first:
  - `test_an_edit_block_without_end_is_closed_by_the_next_header`: two EDIT blocks, the first without `=== END EDIT ===`; both blocks' complete pairs are returned.
  - `test_an_edit_block_without_end_at_the_end_of_the_answer_keeps_its_complete_pairs`: the answer stops after a complete pair and half of the next one; the complete pair is returned, the half one is not.
  - `test_a_file_block_without_end_is_still_dropped`: unchanged rule for FILE blocks.
- [ ] Change `_blocks`: when a header or the end of the text arrives while an EDIT block is open, keep that block (the pair parser already ignores a pair without its `>>>>>>> REPLACE`). An open FILE block is still dropped.
- [ ] Replay (no model call): parse the recorded `calls/*-repair_a1.1*.response.txt` of `docs/5-arcflash-v4/builds-2026-11-14/12306` and `.../stackoverflow/...a1.2*` (concatenate the segments in order) and count the pairs `parse_edits` returns. Expected: 257 and 188 pairs instead of 0 and about 3. Record it in the change log.
- [ ] Commit `arclaser: EDIT blocks without END lines keep their complete pairs`.

### Task 3: Repair answers: 8k tokens, no repeats, no continuation (E1)

Evidence: rounds that hit the limit three times held 85 to 92% no-op pairs; stopping after 8 bad pairs in a row keeps 83% of the real changes with 34% of the text (evidence.md 2.5, appendix A.2).

**Files:** `arcflash/llm.py`, `arcflash/blocks.py`, `arcflash/repair.py`, `arcflash/config.py`, `tests/test_llm.py`, `tests/test_blocks.py`, `tests/test_repair.py`

- [ ] Failing tests first:
  - `test_stop_when_ends_the_stream_and_keeps_the_text` (llm): a fake stream; `stop_when(text)` turns true after chunk 3; the completion holds chunks 1 to 3, `finish_reason == "guard"`, and it is **not** continued.
  - `test_repeat_guard_stops_after_eight_bad_pairs_in_a_row` (blocks): `RepeatGuard()(text)` is false for 7 no-op pairs after a real one and true at the 8th; a real pair resets the run.
  - `test_duplicate_and_no_op_pairs_are_skipped` (blocks): `parse_edits` drops a pair whose SEARCH equals its REPLACE (after `strip()`) and a pair identical to an earlier one in the same answer. Why: a duplicate of an applied edit fails ("SEARCH text not found") and costs an `edit_fix` call for nothing.
  - `test_a_repair_answer_that_hits_the_limit_is_applied_not_continued` (repair).
- [ ] `config.py`: `MAX_TOKENS["repair"] = 8000`; `REPEAT_GUARD_PAIRS = 8`.
- [ ] `llm.py`: `complete_long(..., stop_when=None, continue_cut=True)`. `_stream` calls `stop_when(text)` only when the text has grown by a new `>>>>>>> REPLACE` line (cheap), closes the stream when it returns true and reports `finish_reason "guard"`. `complete_long` continues neither "guard" nor, when `continue_cut=False`, "length". The repair and edit-fix calls pass `stop_when=RepeatGuard()` and `continue_cut=False`. Nothing else changes for the plan, code and test calls.
- [ ] Replay: feed each recorded repair answer of the six v4 sites through `RepeatGuard` and `parse_edits` (without a model) and print real pairs kept and characters used per round. Expected about 83% and 34% (evidence.md A.2). Record it.
- [ ] Commit `arclaser: repair answers capped at 8k, stopped when they repeat, never continued`.

### Task 4: Aim each repair at the biggest failure groups (E1, E2)

**Files:** `arcflash/check.py`, `arcflash/repair.py`, `arcflash/prompts/repair.md`, `arcflash/config.py`, `tests/test_check.py`, `tests/test_repair.py`

What the model gets in a round, in this order:
1. Build or start failure (if any; Task 5 handles these with a quick fix).
2. Static issues (all; they are short).
3. Page check failures (each planned page opened directly).
4. **The 3 biggest failure groups in full:** the group key (first error line and the element waited for), the number of tests, the first test's title, error (15 lines), URL, ARIA snapshot, and the 20 lines of its test file around the failing line (the error's stack names it as `scenarios-N.spec.ts:LINE`). Groups are sorted by number of tests, largest first.
5. All other groups as one line each: `(N tests) <first error line> <element>`.

Which files it gets: `backend/app.js`, `frontend/src/shared.jsx`, `frontend/src/App.jsx`, the page modules whose routes match the URLs of the 3 groups, modules named in static issues, and the test files of the 3 groups. Everything else stays out (it is still on disk and unchanged).

- [ ] Failing tests first: `test_report_shows_the_three_biggest_groups_in_full_and_the_rest_in_one_line`, `test_groups_are_sorted_by_test_count`, `test_repair_files_are_those_of_the_focus_groups`.
- [ ] `config.py`: `FOCUS_GROUPS = 3`, `MAX_REPAIR_ROUNDS = 6` (rounds are short now), `MAX_ROUNDS_WITHOUT_GAIN = 2` (unchanged).
- [ ] `repair.md`: replace "Fix them" with: fix the cause of the groups shown in full, starting with the first; each group is one shared step that many tests pass through; one change at that step can fix all of them. Keep the rule that the requirement text decides between the app and the test. Tell the model to write each SEARCH/REPLACE pair once and to stop when the groups are fixed.
- [ ] Commit `arclaser: each repair round aims at the three biggest failure groups`.

### Task 5: A quick fix for a build or start failure (E6)

Stack Overflow's first build failed on one missing `}`; the round that fixed it wrote 36k tokens in 34 minutes.

**Files:** `arcflash/repair.py`, `arcflash/prompts/quick_fix.md` (new, short), `arcflash/config.py`, `tests/test_repair.py`

- [ ] Failing test first: `test_a_build_failure_gets_a_quick_fix_with_only_the_error_and_its_lines`: with a report that did not build and a build log naming `src/pages/x.jsx:120:5`, the task holds the last 40 log lines and lines 80 to 160 of that file (numbered), and the call uses `max_tokens = MAX_TOKENS["quick_fix"] = 2000`.
- [ ] When the best version did not build: the round's task is the build log tail plus about 40 lines on each side of every `file:line` the log names (Vite/esbuild print `file:line:col`). When it built but did not start: the start log tail plus the same window around the first `backend/app.js:line` in it. The answer is SEARCH/REPLACE edits as usual. If the log names no line, fall back to a normal round.
- [ ] Commit `arclaser: build and start failures get a 2k-token quick fix`.

### Task 6: Our tests scope where the requirement scopes (E2)

35 of our Stack Overflow tests stopped at `button "Log in"` resolving to the header's and the form's buttons; the grader scopes it (v2's app had the same two buttons and scored 50/67).

**Files:** `arcflash/prompts/tests.md`, `arcflash/check.py`, `tests/test_check.py`

> **Amended after Task 1 (evidence.md 6.4):** the grader scopes a lookup exactly when the requirement names the area. PrestaShop ("click the Sign in submit button", no area) failed its sign-ins on two "Sign in" buttons; Stack Overflow ("Click Log in inside that form") passed with two. So the rule and the report note must say both halves.

- [ ] `tests.md`, one rule (about 250 characters): scope a lookup to a named form, region or dialog exactly when the step says it acts inside it ("in X", "within X", "inside that form"); otherwise look it up in the whole page, as the grader does.
- [ ] `check.py`: when a failing test's error says `strict mode violation` and the listed matches include one inside the banner or a navigation landmark and one outside it (Playwright prints `aka getByRole('banner')...`, `aka getByLabel('<nav name>')...`, `aka getByRole('navigation', { name: ... })...`, `aka getByRole('main')...`), add under that group: `TEST SCOPE: one match is in the shared layout and one in the page. If the requirement acts inside a named form or region, scope the test's lookup to it; if not, the grader looks in the whole page, so the page must not show the layout's control with the same name (hide it on this page).`
- [ ] Failing tests first: `test_strict_mode_between_layout_and_page_is_marked_as_a_test_scope_problem` (built from the recorded Stack Overflow error text in evidence.md 3.2, with invented names), `test_strict_mode_inside_the_page_is_not_marked` (two page buttons: an app problem).
- [ ] Commit `arclaser: tests scope like the requirement; the report marks layout-versus-page strict-mode failures`.

### Task 6b: A control stays inside the area the requirement puts it in (E9, added after Task 1)

Stack Overflow's "Ask Question" was rendered above the "Question feed" region instead of inside it; the scenarios say "Click Ask Question in Question feed", so every create flow stopped at its first step (evidence.md 6.2). Steps scoped to a named area occur on five of the six sites (117 steps). The plan cannot say "inside" today: `controls` is a flat list.

**Files:** `arcflash/prompts/plan.md`, `arcflash/prompts/frontend_more.md`, `arcflash/plan.py` (`settle_plan` drops an unknown `in`), `arcflash/check_static.py`, `tests/test_check_static.py`, `tests/test_plan.py`

- [ ] `plan.md` (about 200 characters): a control may carry `"in": "<area name>"` when the requirement or a scenario places it inside a named region, form, dialog, navigation or row ("X displays Y", "Y in X", "within X").
- [ ] `frontend_more.md` (about 120 characters): a control with `"in"` is rendered inside that area's element, never beside it.
- [ ] `settle_plan`: an `in` that names no area (layout or the same page) is removed and reported as a plan note.
- [ ] `check_static.py`: for a control with `in`, in each frontend file that renders the area with a literal `aria-label` on a plain tag (`section`, `nav`, `div`, `form`, `article`, `tr`, `li`, `dialog`), find the area's element span (opening tag to its matching closing tag, nesting counted). If the control's name appears in that file as JSX text or an `aria-label` and **none** of its occurrences falls inside a span of the area, report `button "Y" is outside region "X" in <file>; render it inside that element (the requirement puts it there)`. An area rendered by a component or a name that appears in no file is skipped (other checks cover it).
- [ ] Failing tests first: `test_a_control_outside_its_area_is_reported`, `test_a_control_inside_its_area_is_fine`, `test_an_area_rendered_by_a_component_is_skipped`, `test_an_unknown_area_is_dropped_from_the_plan`.
- [ ] Replay: the v4 Stack Overflow build with a copy of its plan where "Ask Question" gets `"in": "Question feed"` reports the issue; the v2 build with the same control does not.
- [ ] Commit `arclaser: controls stay inside the area the requirement names`.

### Task 7: Code fixes the plan; no plan-fix calls (E3)

Plan-fix calls took 102 of 604 minutes; two were byte-identical to the one before; most problems are mechanical or false (evidence.md 2.4).

**Files:** `arcflash/plan.py`, `arcflash/prompts/plan.md`, `arcflash/prompts/plan_fix.md` (delete), `arcflash/generate.py` (notes for code calls), `tests/test_plan.py`

- [ ] Replace `validate_plan` + plan-fix loop by `settle_plan(plan, spec) -> list[str]` that repairs in place and returns only what it could not repair (these become a short "Plan notes" section in the code calls' context):
  - **Runtime names:** a control whose name the requirement text does not contain literally and that has `{`, `<...>` or the shape of a record value moves to the page's `shows`. A name copied from the requirement text stays, even with brackets (Review Focus 4).
  - **Duplicates:** an exact duplicate (same role, name and `when`) is removed. The same role and name with different `when`, or a per-item control (`"per_item": true`, or a name the page also lists as a row action), stays.
  - **Layout repeats** (amended after Task 1, evidence.md 6.4): no longer a problem for a plan-fix call. A page control with a layout control's name stays; settle_plan adds a plan note for the code calls: `page P shows button "Y" like the layout; unless the requirement acts on it inside a named form or region, hide the layout's "Y" on route R`. (The grader scopes only where the requirement does: PrestaShop's unscoped sign-in failed on two "Sign in" buttons.)
  - **Requirement on no page:** attach it to the page that holds most requirements of the same parent group (`REQ-3.10` → the page with most `REQ-3.*`); if none, the home page.
  - **Named control on no page:** for each `"Name"(role=x)` in the requirement text (code already extracts these into `spec.role_names`), if no page or layout has it, add it to the page that holds the requirement whose text names it. Names that are runtime values (above) are skipped.
  - **A name the requirement text does not contain** (and not a runtime value): keep the control, add a plan note ("not in the requirements; check the wording"). Removing it could drop a needed control the model only reworded.
  - **Unknown role, bad id, bad route, duplicate route:** keep the checks; these are real model mistakes. Fix what is mechanical (lowercase the id, add the leading `/`); report the rest as plan notes.
- [ ] `make_plan`: one plan call (with its continuation and the runaway retry, as now); a plan that does not parse gets **one** retry with the parse error; no plan-fix calls otherwise.
- [ ] Replay on the six recorded `plan-1.json` files and on the first plan answer of each v4 run (`calls/*-plan.response.txt`, plus `plan_1` when it was continued): report problems before (v4 `validate_plan`) and after `settle_plan`. Expected: no "repeats a layout control", no runtime-name problems, no orphan requirement; leftover notes short. Record the numbers.
- [ ] Tests: one per repair rule above, plus `test_a_bracketed_name_from_the_requirements_stays_a_control`.
- [ ] Commit `arclaser: the plan is settled by code; no plan-fix calls`.

### Task 8: Modules follow requirement groups (E4)

The model returned one module for most specs; v4 then split it in list order and separated 12306's booking and payment pages. Requirement groups follow the flows of the app (the input format groups leaves under `REQ-n`).

**Files:** `arcflash/plan.py` (`settle_modules`), `arcflash/prompts/plan.md` (drop the "modules" key from the shape and the rule), `arcflash/config.py`, `tests/test_plan.py`

- [ ] Algorithm (deterministic, no model):
  1. Each page's group is the top-level group (`REQ-8` for `REQ-8.3.1`) that most of its `reqs` belong to; ties go to the first one listed. A page without reqs takes the group of the page before it.
  2. Modules are the groups in order of first appearance, with the home page's group first. Ids: `m1`, `m2`, ... (stable, never a name from the spec).
  3. A module over `MAX_PAGES_PER_MODULE = 6` is split in list order. A module of 1 or 2 pages joins the module before it when the total stays at 6 or fewer.
  4. Write both `plan["modules"]` and every `page["module"]`, as `settle_modules` does now.
- [ ] Tests: `test_pages_of_one_requirement_group_share_a_module`, `test_a_group_over_the_limit_is_split_in_list_order`, `test_small_groups_join_the_previous_module`, `test_the_home_page_is_in_the_first_module`, `test_a_page_without_reqs_follows_the_page_before`.
- [ ] Replay on the six v4 plans: print the modules. Check that 12306's booking and payment pages share a module, and that no module has more than 6 pages.
- [ ] Commit `arclaser: modules follow requirement groups`.

### Task 9: The plan does not wait for screenshot notes (E5)

**Files:** `arcflash/pipeline.py`, `arcflash/plan.py`, `arcflash/prompting.py`, `tests/test_pipeline.py`

- [ ] Start `describe_images` in the background pool, like the test writer, and start the plan at once from the requirements alone. Code generation waits for the notes (they hold layout and style hints) and uses whatever notes exist after `NOTES_WAIT_SECONDS = 300`; missing notes are left out, never a reason to stop.
- [ ] The plan's name check accepts only names from the requirement text (rules.md rule 9 already says a control seen only in a screenshot is never added).
- [ ] Test: `test_the_plan_starts_before_the_notes_finish` (fake LLM with slow vision calls; the plan call's start time is before the last vision call ends).
- [ ] Commit `arclaser: screenshot notes run beside the plan`.

### Task 10: The shell first, then all modules at once

Today the first module is written together with `shared.jsx` and `App.jsx` (15k to 18k tokens on the large sites), and the other modules wait for it. Writing the two shared files alone (about 3k to 5k tokens) lets every module start right after them.

**Files:** `arcflash/generate.py`, `arcflash/prompts/frontend_first.md` (becomes the shell task: `shared.jsx` and `App.jsx` only), `arcflash/prompts/frontend_more.md` (now used for every module), `tests/test_generate.py`

- [ ] `generate_app`: backend and shell in parallel; when the shell arrives, every module in parallel (each sees `shared.jsx` and `App.jsx`). `App.jsx` imports are still written by code (`module_imports`). The whole-answer rule for re-asks stays.
- [ ] Tests: `test_every_module_starts_after_the_shell_and_sees_it`, `test_the_shell_call_writes_only_the_two_shared_files`.
- [ ] Measure: the replay cannot measure this; Task 15 records the code phase's critical-path tokens. If it is not lower than v4's (12k to 25k), revert this task.
- [ ] Commit `arclaser: the shell is written first, then all modules in parallel`.

### Task 11: A planned link or button rendered as text (E7)

12306's planned `link "Information management"` was a `<div>`; 15 tests failed on it and no check noticed.

**Files:** `arcflash/check_static.py`, `tests/test_check_static.py`

- [ ] For every planned control with role `link` or `button` and a fixed name: find JSX text nodes equal to the name (`>Name<`, ignoring surrounding whitespace). If at least one exists and **none** sits directly in `<a>`, `<Link>`, `<NavLink>`, `<button>` or an element with a matching `role=`, report: `link "Name" is rendered as text in <tag> in <file>; use <Link to> (rule 2)` (or `<button>`). A name that appears nowhere is already reported by the existing check.
- [ ] Tests: `test_a_planned_link_rendered_as_a_div_is_reported`, `test_a_planned_link_in_a_link_component_is_fine`, `test_a_name_inside_a_button_and_a_heading_is_fine` (the heading may repeat it).
- [ ] Replay on `docs/5-arcflash-v4/builds-2026-11-14/12306` with its `plan-1.json`: the issue appears for "Information management".
- [ ] Commit `arclaser: static check for planned links and buttons rendered as text`.

### Task 12: Timeline, limits, smaller modules

**Files:** `arcflash/pipeline.py`, `arcflash/config.py`, `tests/test_pipeline.py`

- [ ] `run.json` gets `"timeline"`: for each phase (notes, plan, code, each check, each repair round) its start and end in seconds since the run started, and `"critical_output_tokens"`: plan + the longest code path (backend versus shell plus the longest module) + all repair and quick-fix output. This is the endpoint-independent time measure of the targets table.
- [ ] `HARD_STOP_SECONDS` 240 → 180 min (worst case then about 226 min); `MAX_RUN_SECONDS` stays 120; `RESCUE_UNTIL_SECONDS` stays 180. Update the comment's arithmetic.
- [ ] `MAX_PAGES_PER_MODULE` 8 → 6 (Task 8 uses it). Smaller modules mean shorter answers that run in parallel.
- [ ] Commit `arclaser: timeline in run.json, 180-minute hard stop`.

### Task 13: Generality guard (the user's overfitting concern)

**Files:** `docs/6-arclaser/rule-audit.md` (new), `docs/test-inputs/holdout-<domain>/` (new), `docs/test-inputs/README.md`

- [ ] **Rule audit.** One table row per rule in `prompts/rules.md`, per plan check in `plan.py`, per static check in `check_static.py`, and per test-writer rule: what it says, the evidence (which sites, or "grader contract" / "input format"), and a verdict: *keep* (grader contract or two or more sites), *soften* or *remove* (one site, or it caused false problems elsewhere). Apply the removals in the agent and run the unit suite. Expected candidates: the layout-repeat check (already removed in Task 7) and any rule whose only evidence is one site.
- [ ] **Held-out spec.** Write one new `requirements.yaml` in the exact competition format (copy the structure of `docs/test-inputs/bookstack-lite/requirements/requirements.yaml`: groups, leaves with `"Name"(role=x)`, scenarios with Given/When/Then, seed prerequisites) for a **kind of app none of the six is**, for example a clinic appointment system or a library loan desk: about 20 leaf requirements, 25 to 30 scenarios, sign-in, one create-edit-delete flow, one multi-step flow across three pages, one list with a filter. No screenshots are needed (the agent runs without them). Then write its grader-style suite from the spec alone, **before** the agent ever runs on it. Never change agent code because of this suite; only record its numbers.
- [ ] Commit nothing in the agent repo for the docs; commit the audit's code removals as `arclaser: rule audit removals`.

### Task 14: Free end-to-end checks

- [ ] Unit suite green; the count is the baseline plus the new tests.
- [ ] All replays of Tasks 2, 3, 7, 8 and 11 re-run on the final code; numbers recorded.
- [ ] The local suites against the **v4 shipped builds** still give the calibrated numbers (they test the suites, not the agent): BookStack 35, PrestaShop ~20, Ctrip ~15, and Task 1's suites as calibrated.
- [ ] Package: `python3 scripts/package.py`; unzip into an empty folder; fresh virtualenv from `requirements.txt`; run without a key: exit code 0, the template layout ships; `deploy.sh` answers on `PORT`. No `.env` in the ZIP.

### Task 15: Paid local lanes (ask the user first; estimate about ¥11 and 1.5 to 3 hours depending on the endpoint)

- [ ] Ask the user. State the estimate: six lanes (BookStack, PrestaShop, Ctrip, Stack Overflow, 12306, held-out) at v4's per-site costs or lower.
- [ ] Run each lane detached (`nohup`), on the final commit, each into its own output folder outside the agent repo. Record the commit each process loaded.
- [ ] Grade each built app with its suite; record per lane: suite result, own tests at r0 and shipped, estimated cost, minutes, measured output tokens per second (to compare with v4's 11 to 17), `critical_output_tokens`, repair rounds and real changes per round.
- [ ] Bars: every calibrated suite at or above v4's local result; Stack Overflow and 12306 above the v4 shipped build on Task 1's suites; `critical_output_tokens` at most 60% of v4's on every site; cost per site not above v4's; every lane ships an app that starts.
- [ ] If a bar fails: find the cause in the lane's `.arc` (do not guess), fix it generally, re-run only that lane.

### Task 16: Record and package

- [ ] Change log `docs/6-arclaser/arclaser-changes.md`: one entry per task with its evidence, the replay numbers, the lane results, and every decision that differs from this plan.
- [ ] Update `docs/key-insights.md` (new universal findings only), `docs/README.md`, `CLAUDE.md` status, and the agent's `RESULTS.md` (local results; graded results come after the user's upload).
- [ ] Package `arclaser-<date>.zip` at the project root (not inside the agent folder). Hand the user the ZIP path and the commit.

## What this plan deliberately does not do

- **No second draft in parallel** (two plans, keep the better app). Cost would allow it (r = 0.09), but it doubles the load on a slow endpoint and the time. Revisit only if Task 15 shows large run-to-run variance on the same site.
- **No backend split by module.** The backend answer (12k to 16k tokens) may become the longest code call after Task 10. Split it only if the timeline shows that, and only with the same whole-answer rule.
- **No new model or thinking mode.** Same `deepseek-flash`, thinking off.
- **No effort levels by spec size** (for example small, medium and large by leaf count). We have two small specs and four large ones, so any cut-off would be fitted to these six sites. ArcLaser scales by cutting work into fixed-size pieces instead (modules of at most 6 pages by requirement group, 20 scenarios per test call, 3 failure groups per repair round), which works for any size. The one piece that grows with the spec is the plan call (5.6k tokens for 16 leaves, 15k to 17k for 93 to 97). If Task 15's timeline shows it is the longest step on the critical path, split it the same way: a short skeleton plan (tables, API, page list), then page details per module in parallel. Decided 2026-11-14.
