# ArcLaser: what was built (change log)

What is true in the agent now, task by task, with the evidence and the numbers that were measured. The plan is `arclaser-plan.md`; the causes E1 to E9 are in `evidence.md`. Branch `arclaser` from `arcflash-v4` (`2d35938`) in `requirement-compilation-structure-arcflash/`; the Python package keeps the name `arcflash`.

**Status (2026-11-15):** Tasks 0 to 16 done; paid lanes 1 and 2 run (Task 15). Submission ZIP `arclaser-2026-11-15.zip` (project root) from commit `574f5b5`, ready to upload. Unit suite: 280 tests, green (baseline 223).

## Summary

| Task | What changed | Measured without a model call |
|---|---|---|
| 0 | Branch `arclaser`, label `arclaser` in `run.json` and the log, ZIP name `arclaser-<date>.zip` | unit suite 223 → 224 |
| 1 | Grader-style suites for Stack Overflow and 12306; causes of E8 found | SO: v2 12/14, v4 4/14; 12306: v2 12/13, v4 4/13 |
| 2 | An EDIT block without END lines keeps its complete pairs | 12306 a1.1: 0 → 257 pairs; SO a1.2: 3 → 188 |
| 3 | Repair answers: 8k cap, stopped after 8 bad pairs in a row, never continued; no-op and repeated pairs skipped | 230 of 267 real changes kept (86%) with 34% of the text |
| 4 | Each round aims at the 3 biggest failure groups; up to 6 short rounds | top 3 groups cover 39/51, 21/41, 49/79, 44/59 failures; files per round −24 to −34% (SO 0%) |
| 5 | Build or start failure: a 2k-token quick fix with the log and 40 lines around each named line | SO's missing brace: 5.9k-character task instead of a 36k-token round |
| 6 | Tests scope a lookup exactly where the requirement does; the report marks layout-versus-page strict-mode failures | marked: SO 42/42, PrestaShop 19/21; Ctrip and 12306 page-internal ones not |
| 6b | **New (from Task 1):** a control the requirement puts inside a named area is planned with `in` and checked to be inside it | v4 SO "Ask Question" reported; v2 clean |
| 7 | The plan is settled by code; no plan-fix calls | v4 problems → notes: Keep 31 → 5, Ctrip 11 → 1, 12306 13 → 0, PrestaShop 6 → 6, SO 22 → 5 |
| 8 | Modules follow requirement groups (at most 6 pages) | 12306 booking and payment in one module; every module ≤ 6 pages |
| 9 | Screenshot notes run beside the plan | notes off the critical path (v4: 52 of 604 min before the plans) |
| 10 | The shell (shared.jsx, App.jsx) first, then every module at once | measured in Task 15 |
| 11 | Static check: a planned link or button rendered only as text | on the six v4 builds: exactly 12306's two `<div>` links |
| 12 | `run.json` gets `timeline` and `critical_output_tokens`; hard stop 240 → 180 min | v4 calls: 65k, 35k, 102k, 144k, 116k, 133k |
| 13 | Rule audit; the layout-repeat static check softened; held-out spec written | `rule-audit.md`; `test-inputs/holdout-clinic/` |
| 14 | Free end-to-end checks | see below |

## Task 0: branch and label

`run.json` `"agent": "arclaser"`, log prefix `[arclaser]` (also the retry line in `llm.py`), ZIP `arclaser-<date>.zip`. Tests: `test_happy_path_ships_attempt_one` (label), `test_default_zip_name_is_arclaser`.

## Task 1: what broke Stack Overflow and 12306 (E8)

Details: `evidence.md` section 6. Suites: `test-inputs/stackoverflow/grader-style-tests/` (14 tests) and `test-inputs/12306/grader-style-tests/` (13 tests).

- **Stack Overflow:** "Ask Question" sat in a header row above the "Question feed" region. The requirement says the feed "displays Ask Question" and the scenarios say "Click Ask Question in Question feed", so every scenario that creates a question stopped at its first click. Scoped steps like this occur 117 times on five of the six sites, and no task covered it: **Task 6b was added**.
- **12306:** "Personal" and "Information management" in the personal-center menu were `<div>` headings, not links. Every booking first adds a passenger through that menu, so no passenger and no order was created. Covered by Task 11.
- **PrestaShop changed two premises:** its sign-in step says "click the Sign in submit button" (no area). The graded v4 database holds one session for the whole test phase, and only an unscoped lookup reproduces that (17/21 against 20/21 scoped). So **the grader scopes a lookup exactly when the requirement names the area**. Task 6 (tests) and Task 7 (layout repeats become a note, not dropped) were amended. The PrestaShop suite now looks up that button unscoped.

## Task 2: EDIT blocks without END lines (E1)

`blocks._blocks` closes an open EDIT block at the next header or the end of the text; the pair parser keeps only complete pairs. An open FILE block is still dropped (half a file is worse than none). Tests: `test_an_edit_block_without_end_is_closed_by_the_next_header`, `test_an_edit_block_without_end_at_the_end_of_the_answer_keeps_its_complete_pairs`, `test_a_file_block_without_end_is_still_dropped`. Replay: 12306 a1.1 0 → 257 pairs parsed, Stack Overflow a1.2 3 → 188. After Task 3's filter, 19 and 30 real changes remain (evidence counted 20 and 32 real unique pairs).

## Task 3: short repair answers (E1)

- `MAX_TOKENS["repair"] = 8000` (was 12,000 and continued twice to 36,000).
- `RepeatGuard` stops the stream after 8 bad pairs in a row (SEARCH equal to REPLACE, or a repeat of an earlier pair); a real pair resets the run. `llm._stream` asks it only when a new `>>>>>>> REPLACE` arrives and reports finish `"guard"`.
- Repair and edit-fix calls pass `continue_cut=False`: an answer at the limit is applied, not continued.
- `parse_edits` skips no-op and repeated pairs: applied twice, a duplicate fails and costs an edit-fix call.
- Tests: `test_stop_when_ends_the_stream_and_keeps_the_text`, `test_an_answer_at_the_limit_is_not_continued_when_asked`, `test_repeat_guard_stops_after_eight_bad_pairs_in_a_row`, `test_duplicate_and_no_op_pairs_are_skipped`, `test_a_repair_answer_that_hits_the_limit_is_applied_not_continued`.
- **Token effect:** a repair round is at most 8k output tokens (v4: up to 36k). Replay over all 15 v4 rounds: 230 of 267 real changes kept (86%) with 34% of the text.

## Task 4: aimed repairs (E1, E2)

- The report sorts failure groups (first error line plus element) by test count and shows the 3 biggest in full: error, URL, ARIA snapshot and the 20 lines of the test around the failing line. Every other group gets one line. The repair prompt says to fix the shared step of the first group first, to write each pair once and to stop when done.
- A running app's round gets only the shell, the modules those groups ran on, modules named in static issues and the groups' test files. An app that does not build or start still gets every file that fits.
- `FOCUS_GROUPS = 3`, `MAX_REPAIR_ROUNDS = 6`.
- Tests: `test_groups_are_sorted_by_test_count`, `test_report_shows_the_three_biggest_groups_in_full_and_the_rest_in_one_line`, `test_repair_files_are_those_of_the_focus_groups`.
- **Token effect (input):** files per round −24% (PrestaShop), −25% (Ctrip), −34% (12306), 0% (Stack Overflow, whose top groups touch every module).

## Task 5: quick fix (E6)

When the best version does not build (or builds but does not start) and the log names `file:line`, the round is a 2k-token quick fix (`prompts/quick_fix.md`, `MAX_TOKENS["quick_fix"] = 2000`). The task holds the log tail and 40 numbered lines on each side of every named place (the first one in a start log). There is one quick fix per failure; if it gains nothing, normal rounds follow. Tests: `test_a_build_failure_gets_a_quick_fix_with_only_the_error_and_its_lines`, `test_a_start_failure_gets_a_quick_fix_around_the_backend_line`, `test_a_build_log_without_a_line_gets_a_normal_round`. **Token effect:** at most 2k output tokens instead of a full round; v4's Stack Overflow brace cost 36k tokens and 2,061 s.

## Task 6: tests scope like the requirement (E2, amended)

- `tests.md`: scope a lookup to a named form, region or dialog exactly when the step acts inside it; otherwise look in the whole page, as the grader does.
- The report adds `TEST SCOPE` under a strict-mode group whose matches lie one in the layout (banner, a navigation landmark, a named layout area) and one in the page. The note tells the model: scope the test if the requirement scopes; otherwise hide the layout's duplicate on that page.
- Tests: `test_strict_mode_between_layout_and_page_is_marked_as_a_test_scope_problem`, `test_strict_mode_inside_the_page_is_not_marked`, `test_tests_scope_exactly_where_the_requirement_scopes`.

## Task 6b: controls stay inside their area (E9, new)

- `plan.md`: a control the text places inside a named region, form, dialog, navigation or row gets `"in": "X"`. `frontend_first.md` and `frontend_more.md`: render it inside that element.
- `settle_areas` drops an `in` that names no area of the page or the layout, with a note.
- `check_static.area_issues`: in a file that renders the area on a plain tag with a literal `aria-label`, a control none of whose occurrences lies inside the area's element is reported. Nested tags of the same name are counted, and the area's own label never counts.
- Tests: `test_a_control_outside_its_area_is_reported`, `test_a_control_inside_its_area_is_fine`, `test_an_area_rendered_by_a_component_is_skipped`, `test_the_area_label_itself_does_not_count_as_the_control`, `test_an_unknown_area_is_dropped_from_the_plan`, `test_a_control_can_be_placed_inside_an_area`.

## Task 7: the plan settled by code (E3)

`settle_plan` repairs the plan in place and returns only what it cannot repair. Those notes go into `plan["plan_notes"]`, which every code and repair call reads.
- Runtime names move to `shows`: `{x}` always (the input format writes placeholders that way), `<x>` unless the text has it literally.
- Exact duplicates (role, name and `when`) go; per-row and per-state controls stay.
- An unstated menuitem, tab, option or switch becomes a link (with `to`) or a button.
- An orphan requirement joins the page that holds most requirements of its group; a `"Name"(role=x)` on no page joins its requirement's page.
- Ids, routes, API methods, duplicate APIs and `GET /api/session` are fixed mechanically.
- A page control with a layout control's name stays, with a note to hide the layout's one unless the requirement scopes it (amended after Task 1).
- `make_plan`: one plan call; an answer that is no usable JSON object gets one retry with the error (`plan_fix.md` now holds that retry text). No plan-fix calls.
- Tests: one per rule (`test_runtime_names_move_to_shows`, `test_a_template_name_from_the_requirements_is_still_a_runtime_name`, `test_a_bracketed_name_from_the_requirements_stays_a_control`, `test_exact_duplicates_go_and_different_when_stays`, `test_a_layout_repeat_becomes_a_note_for_the_code_writers`, `test_an_orphan_requirement_joins_the_page_of_its_group`, `test_a_named_control_on_no_page_is_added_to_its_requirement_page`, `test_ids_routes_api_and_roles_are_fixed_mechanically`, `test_an_unknown_role_stays_with_a_note`), plus `test_one_plan_call_and_no_plan_fix`, `test_an_unparsable_plan_gets_one_retry_with_the_error`, `test_plan_notes_reach_the_code_calls_inside_the_plan`, `test_never_parsed_raises`.
- Replay (v4 `validate_plan` problems → notes), first plan answers: BookStack 1 → 1, Keep 31 → 5, PrestaShop 6 → 6 (4 layout-name notes, 2 wording notes), Ctrip 11 → 1, 12306 13 → 0. Stack Overflow's first answer does not parse (v4 had to re-ask too); its `plan-1.json` goes 22 → 5.
- **Token effect:** no plan-fix output on the critical path (v4: 8.7k to 38.0k per site; 102 of 604 min).

## Task 8: modules by requirement group (E4)

`settle_modules` puts each page in the top-level group (`REQ-n`) most of its reqs belong to, ties going to the first; a page without reqs follows the page before it. The home page's group comes first. A group over 6 pages is split in list order, and a module of 1 or 2 pages joins the one before it when the total stays at most 6. Ids are `m1`, `m2`, ... The plan prompt no longer asks for modules; the template's placeholder page is removed when generated modules are written; the golden fixture's module is `m1`. Tests: `test_pages_of_one_requirement_group_share_a_module`, `test_a_group_over_the_limit_is_split_in_list_order`, `test_small_groups_join_the_previous_module`, `test_the_home_page_is_in_the_first_module`, `test_a_page_without_reqs_follows_the_page_before`. Replay on the six v4 plans: 12306's booking and payment pages share `m3`; module sizes BookStack 2,4,5,6,1; PrestaShop 5,2,3,6,1; Ctrip 6,2,5,6,6,2; 12306 2,5,4,5,3; SO 2,5,3,3; Keep 4.

## Task 9: notes beside the plan (E5)

The notes run in the background pool (4 at a time, `NOTES_PARALLEL_CALLS`). The plan starts at once from the requirement text alone. Code generation waits for the notes until they are done or 300 s after they started (`NOTES_WAIT_SECONDS`), and uses those that exist. Tests: `test_the_plan_starts_before_the_notes_finish`, `test_code_uses_the_notes_that_exist_after_the_wait`.

## Task 10: shell first, then all modules

`generate_app` runs the backend and `frontend:shell` (shared.jsx and App.jsx only) in parallel. When the shell arrives, every module starts at once with `frontend_more.md`, each written against the shell. `MAX_PARALLEL_CALLS` 4 → 8 so the backend and up to 6 modules run in one wave. Tests: `test_the_shell_call_writes_only_the_two_shared_files`, `test_every_module_starts_after_the_shell_and_sees_it`, `test_at_most_eight_requests_in_flight`. The token effect is measured in Task 15: revert if the code phase's critical path is not below v4's 12k to 25k.

## Task 11: links and buttons rendered as text (E7)

`text_control_issues`: a planned link or button whose name appears only as a JSX text node outside `<a>`, `<Link>`, `<NavLink>`, `<button>`, a matching `role=` or a component is reported; inline wrappers are looked through. A name that also appears as a string literal (menus built from data) or an `aria-label` is not judged: the first replay had 4 false reports of that kind. Replay on the six v4 builds: exactly 12306's two cases. Tests: `test_a_planned_link_rendered_as_a_div_is_reported`, `test_a_planned_link_in_a_link_component_is_fine`, `test_a_name_inside_a_button_and_a_heading_is_fine`, `test_a_name_rendered_from_data_or_as_a_label_is_not_judged`.

## Task 12: timeline and limits

- `run.json` gets `timeline` (notes, plan, code, every check and round, in seconds) and `critical_output_tokens`: per attempt, the plan, plus the longer of the backend and the shell with the longest module, plus all repair and quick-fix output.
- `HARD_STOP_SECONDS` 240 → 180 min (worst case about 226 min). `MAX_PAGES_PER_MODULE` 8 → 6 (set in Task 8).
- On v4's recorded calls the count gives 65k, 35k, 102k, 144k, 116k and 133k (evidence table 2.3 says 70k, 35k, 111k, 151k, 126k, 139k; it also counts v4's first-module wait).
- **Targets (60% of evidence 2.3):** BookStack ≤ 41.8k, Keep ≤ 21.2k, PrestaShop ≤ 66.6k, Ctrip ≤ 90.8k, 12306 ≤ 75.5k, Stack Overflow ≤ 83.6k.

## Task 13: generality guard

`rule-audit.md`: every rule in `rules.md` and the test writer, and every plan and static check, with its evidence and verdict. Nothing is removed outright. Softened: the plan's layout-repeat and "appears twice" problems (Task 7), and the static check for a page that repeats a layout control. Its message no longer invites deleting a form's own submit button. Held-out spec `test-inputs/holdout-clinic/`: a clinic appointment desk, 19 leaves, 28 scenarios, no screenshots, and a 16-test suite written before any agent run. It is never used for tuning.

## Task 14: free end-to-end checks

- Unit suite 268, green. Every replay above re-run on the final code with the same numbers.
- Suites on the v4 graded builds (they test the suites, not the agent): BookStack 33/35 (deterministic, twice; the 35/35 in earlier notes was the local v4 build), PrestaShop 17/21 (unscoped sign-in), Ctrip 15/18, Stack Overflow 4/14, 12306 4/13.
- Package: 49 entries, no `.env`. A fresh venv from `requirements.txt` with no key exits 0 and ships the template, and `deploy.sh` answers 200 on PORT.
- Prompt growth: net +641 characters (additions 954; the shell prompt lost 242). `rules.md` unchanged.

## Final review (fresh reviewer, whole branch)

- **Fixed (critical):** odd model output such as `"reqs": null`, `"shows": "text"` or a list as a role crashed `settle_plan`; nothing caught it and the run shipped the template. `settle_plan` now normalises the pages first, and any error while settling becomes a `PlanError`, which costs one attempt at most. Tests: `test_odd_model_output_never_crashes_the_settling`, `test_an_unexpected_error_while_settling_is_a_plan_error`.
- **Fixed (important):** the containment check reported a control rendered by an item component (`<Row />` inside the area, defined elsewhere in the file). An occurrence inside a component that the area renders now counts as inside. Test: `test_a_control_rendered_by_a_child_component_in_the_area_is_not_judged`.
- **Deferred minors:** identical edits to 9+ different files stop the repeat guard (it ignores the path); `stop_when` is asked twice per pair end; the home page can be alone in `m1`; module grouping depends on `REQ-n` ids; a page's own `<nav>` counts as layout in the TEST SCOPE note; a restart reuses partial notes after a notes timeout; a log line past the end of a file gives an empty quick-fix window; timed-out notes keep up to 4 of 8 slots during code generation.

## Decisions that differ from the plan

1. **Task 6b added** after Task 1 (general cause, no task covered it). Tasks 6 and 7 amended on the PrestaShop evidence (section 6.4).
2. `plan_fix.md` kept as the one parse-error retry instead of being deleted.
3. Plan notes travel inside the plan JSON (`plan_notes`) rather than in a separate section.
4. A `{template}` name is always a runtime name, even when the requirement writes it (Keep "Open {title}").
5. `MAX_PARALLEL_CALLS` 4 → 8, with screenshot notes held at 4: otherwise backend plus 5 or 6 modules would run in two waves.
6. Static text check ignores a name that also appears as a string literal or `aria-label` (false reports in the first replay).
7. BookStack's v4 reference for Task 15 is 33/35, measured today on the graded build.

## Task 15 (paid lanes)

### Lanes 1 (2026-11-14 night, commits `192780e` and, for SO lane 2, `56138f2`)

Outputs: `arclaser-lanes-2026-11-14/` (project root). Suites from `docs/test-inputs/`. Cost "corrected" books calls that the repeat guard stopped (or a cut stream) with the cache hit their neighbours had (see Task 16); "v4 est." is v4's own count, which matched the grader within ¥0.0 to ¥0.6.

| Site | Suite ArcLaser | Suite v4 | Own tests shipped | Rounds (scenarios passed per round) | Cost corrected | v4 est. / graded | Minutes |
|---|---|---|---|---|---|---|---|
| BookStack | 33/35 | 33/35 | 33/35 | 27 30 33 33 32 33 | ¥0.86 | ¥1.07 / ¥1.07 | 34 |
| PrestaShop | 20/21 | 17/21 | 60/86 | 27 29 52 57 58 60 60 | ¥2.07 | ¥1.86 / ¥1.70 | 57 |
| Ctrip | 17/18 | 15/18 | 140/152 | 41 43 50 71 123 132 140 | ¥2.59 | ¥2.56 / ¥2.29 | 78 |
| 12306 | 11/13 | 4/13 | 46/142 | 25 27 40 46 44 31 | ¥2.32 | ¥2.82 / ¥2.51 | 62 |
| Stack Overflow | 14/14 | 4/14 | 53/66 | 30 36 39 42 48 49 53 | ¥2.20 | ¥2.51 / ¥1.94 | 52 |
| Stack Overflow, lane 2 | 6/14 | 4/14 | 20/66 | 20 15 (no build); restart failed | ¥1.66 | | 28 |
| Held-out clinic | 15/16 | | 21/28 | a1: 7 (no build) 3; a2: 1 8 13 21 19 19 | ¥0.82 | | 45 |

Critical-path output tokens against the Task 12 targets: BookStack 24.3k (≤ 41.8k), PrestaShop 77.7k (≤ 66.6k, over), Ctrip 85.9k (≤ 90.8k), 12306 56.5k (≤ 75.5k), Stack Overflow 74.6k (≤ 83.6k). The code phase (Task 10) took 6 to 13 minutes per site.

What the lanes showed:
1. **Stack Overflow lane 2 shipped its unrepaired first version (20/66) with 100 minutes unused.** Round 1 scored lower and round 2 did not build, so attempt 1 stopped after two rounds without gain (17 min). The restart's plan was cut by the endpoint three times (about 193 s each), and the one retry ran away into a single JSON key of 19,044 word characters (`..._so_we_put_it_as_empty_string_here_...`) until the 24k limit. The runaway check knew blank text, repeated lines and number runs only.
2. **12306 left 58 minutes unused**: attempt 1 ended at 46/142 after 62 minutes (rounds 4 and 5 lower), and a restart needs as long as the first attempt took.
3. **The cost overestimate**: all 15 repair calls the repeat guard stopped had no usage record, because the endpoint sends usage in the last chunk, and were booked fully uncached. Their neighbours with the same prompt start hit 80k to 133k cached tokens. v4 never stopped a stream, so it had 0 of 30 such calls. The cost cap and the restart gate use this estimate.
4. Ctrip and Stack Overflow were still gaining at round 6, the last one allowed (+8 and +4 scenarios).

## Task 16: changes after lanes 1 (2026-11-15, commits `8d3f1f2`, `ad80d53`)

- **No time left unused after attempt 1** (`pipeline._flow` step 6b): when a restart is refused for time or ends before it has an app (plan cut or unusable, model down), the best version is restored and repaired further (label `a<n>c`), as long as the repair budget allows. Its first round carries the "previous fix made the results worse" note, because the earlier rounds on that version gained nothing. Tests: `test_a_failed_restart_goes_back_to_repairing_the_best_version`, `test_a_restart_refused_for_time_goes_back_to_repairing`; `test_better_attempt_is_shipped` checks that a restart with an app is not followed by it.
- **One endless word is a runaway** (`RUNAWAY_WORD_CHARS = 400`): an answer ending in 400 letters, digits or underscores in a row is stopped and asked once more. In 787 recorded answers (ArcLaser lanes, v4 builds, graded runs) no other word reached 150 characters. A minified plan on one line (Ctrip's retry, 58k characters) is not affected. Test: `test_one_endless_word_is_a_runaway`.
- **A call without a usage record keeps its cache hit** (`LLM._book_cache`): it is booked with the cached tokens of the last call whose system prompt and first 20,000 characters of user text were the same. Replay on lanes 1: 12306 ¥3.24 → ¥2.32, Ctrip ¥3.40 → ¥2.59, PrestaShop ¥2.75 → ¥2.07, Stack Overflow ¥2.61 → ¥2.20, BookStack ¥0.88 → ¥0.86. Test: `test_a_stopped_call_counts_the_cache_hit_of_the_same_prompt_start`.
- **`MAX_REPAIR_ROUNDS` 6 → 8** (finding 4). The other stops are unchanged: two rounds without gain, 120 minutes, the cost cap. One round costs about ¥0.15 to ¥0.25 (corrected).
- **A layout button named like a page opens that page** (`settle_plan`, commit `574f5b5`; found in lanes 2): a layout button without `to` whose name equals a page's id or route words (case and `_`, `-`, `/` ignored), with exactly one such page, gets that page's route. A page's own controls are never touched, and the stated role stays. `frontend_first.md`: a layout control with `to` opens that route (a `<Link>`, or a button that calls `useNavigate`). Cause: the shell is written before the pages (Task 10) and went by the plan alone; Keep's "Archived" and "Trash" switched a state no page read. v4's Keep plan had the same gap, but v4 wrote the layout together with the first pages. Replay on every recorded plan (lanes 1 and 2, v4): only Keep (Notes, Archived, Trash) and Ctrip (Orders, Flights, Airport guide) change. Test: `test_a_layout_button_named_like_a_page_opens_that_page`.
- Unit suite: 280 tests, green.

### Lanes 2 (2026-11-15, commit `ad80d53`; Keep rerun on `574f5b5`)

Outputs: `arclaser-lanes-2026-11-15/` (project root; `keep-before-fix/` is the Keep run before `574f5b5`). Costs are already counted the new way.

| Site | Suite ArcLaser (lane 2 / lane 1) | Suite v4 | Own tests shipped | Rounds | Cost | Minutes |
|---|---|---|---|---|---|---|
| Stack Overflow | 13/14 / 14/14 | 4/14 | 45/66 | 4 4 34 34 36 36 36 37 45 (+8 in round 8) | ¥2.38 | 54 |
| 12306 | 8/13 / 11/13 | 4/13 | 79/142 | 33 71 79 72 75 | ¥2.52 | 57 |
| Ctrip | 15/18 / 17/18 | 15/18 | 110/152 | a1: 65 (no build) 43; a2: 47 110 21 58 | ¥2.91 | 88 |
| Keep, before `574f5b5` | no suite | | 26/33 (v4 shipped 31/33) | 17 20 23 22 26 (no build) 26 | ¥0.85 | 26 |
| Keep, on `574f5b5` | no suite | | **33/33** | 22 30 32 33 33 | ¥0.55 | 32 |

- 12306's lane-2 failures are one chain (choose passenger, confirm seat, confirm order, pay) plus "Clear persisted login"; Ctrip's are the signed-out entry, the delivery address and the reimbursement entry. No general cause found; not tuned.
- Spread between two runs of the same site: Stack Overflow 14 and 13 (lane 2 of lanes 1, before the fixes: 6), 12306 11 and 8, Ctrip 17 and 15. Every ArcLaser run is at or above v4's suite result on the same site.
- The fresh-venv check of the ZIP (no key) exits 0 and ships the template.
