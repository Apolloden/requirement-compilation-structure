# ArcFable change log

What changed in `requirement-compilation-structure-arcfable/` (branch `arcfable`) while building the design in `docs/2-arcfable/arcfable-spec.md` by the task list in `docs/2-arcfable/arcfable-plan.md`. Each entry says what, where, why, and the evidence (the command and its result).

## Task 0: branch and unit-test baseline

- **What:** created the local branch `arcfable` from `main` (commit `a0ad1a4`) and saved the names of the tests that already fail before any change.
- **Where:** `docs/2-arcfable/prototype/unit-baseline.txt` (75 lines, one per failing or erroring test).
- **Reason:** the upstream suite has 75 stale failures. A task counts as done only if no new name joins that list.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests` → `Ran 153 tests`, `FAILED (failures=20, errors=55, skipped=1)`. Run twice; the list of failing names was identical both times.
- **Baseline check** used at the end of every task:
  `.venv/bin/python -m unittest discover -s tests 2>&1 | grep -E "^(ERROR|FAIL):" | sort | diff ../docs/2-arcfable/prototype/unit-baseline.txt -` (expected: no output).
- Note: `git status --short` shows one untracked `.DS_Store` (a macOS folder file, not ours). It is left alone.

## Task 1: wait out platform errors; model name and output cap (spec 5.9, A2)

- **What:** a request that fails on the provider's side (HTTP 5xx, 429, timeout, lost connection) is tried again after 15, 30, 60 and 120 s, then the error is raised. Our own errors (for example HTTP 400) are raised at once. `TextModel` also takes an optional model name, output cap and `max_size_errors` (a plan call gives up after 2 size-or-timeout errors so it can fall back instead of waiting). `PLANNER_MODEL` names the plan stage's model (today the same `deepseek-flash`). The SDK's own 2 silent retries are switched off (`max_retries=0`) so there is one retry policy.
- **Where:** `infrastructure/shared/models/text.py` (`is_platform_error`, `is_size_or_timeout`, `retry_platform_errors`, `RETRY_DELAYS`, `PLANNER_MODEL`, `TextModel(...)`), `infrastructure/shared/models/vision.py` (the image call uses the same retry).
- **Reason:** the baseline run lost 31 of 35 tests to one HTTP 503; every logged run had at least one platform error. Failed requests are not billed, so waiting costs time only.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_platform_retry.py" -v` → 6 tests OK. Baseline check: no output.

## Task 2: contract check inside the agent (spec 5.5, first half)

- **What:** the prototype check from `docs/2-arcfable/prototype/contract_check.py` now lives in the agent as `check_artifacts(...)` (in-memory files) and `check_design(arc)` (reads a `.arc` folder, plus `ui_plan.json` when it exists). One fix: a leaf with no read/write record is reported (`db_obligations: no record for leaf requirements ...`) instead of crashing the check with `KeyError`; missing records are filled with empty ones so the remaining checks still run. A malformed record is reported the same way. `check_ui` takes the set of deliberately emptied leaves, for which "no UI elements" is not a problem.
- **Where:** `infrastructure/stages/design/__init__.py`, `infrastructure/stages/design/contract.py`; tests in `tests/test_design_contract.py`; helpers in `tests/design_fixtures.py`; the real first-try lite design copied to `tests/fixtures/bookstack_lite_design/` (the original in `docs/` is untouched).
- **Reason:** the check turns crashes in later stages into a list of repair messages, at no token cost.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_contract.py" -v` → 21 tests OK (the 20 prototype tests plus `test_check_design_reads_a_directory`). The prototype, run on the same input with the leaf record for REQ-3.1 removed, raises `KeyError: 'REQ-3.1'`. Baseline check: no output.

## Task 3: element names and the three naming checks (spec 5.5, second half; A4)

- **What:** `names.py` reads, for a design element, the role and the visible name a browser test would use (`link`, `button`, `heading`, `textbox`, `combobox`, `checkbox`, and `region` only for containers the naming table lists). An input's name is its label, or its placeholder when it has no label, as in a browser. Names filled in at runtime (`{...}`) have no fixed name. With a naming table, the contract check now reports: (1) a listed control that is missing or not exactly once on a page that lists it, (2) a fixed-name link or button that is not listed, (3) a page that shows the header but has no header elements. A page of a deliberately emptied requirement is exempt from (1). Without a naming table the old link/button duplicate check runs as before.
- **Where:** `infrastructure/stages/design/names.py` (`ROLES`, `element_name`, `element_role`, `named_elements`, `page_subtree`), `infrastructure/stages/design/contract.py` (`check_naming`, `check_duplicate_controls`); second-try lite design copied to `tests/fixtures/bookstack_lite2_design/`.
- **Reason:** the "Page content" label in the second try came from the design. A naming table written from the requirement text lets the check catch it before any code is built.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_names.py" -v` → 6 OK; `test_design_contract.py` → 21 OK. On the second-try design, with a naming entry for the placeholder, the check reports exactly two problems: `ui_design.pages.page_form: no textbox named 'Write your page content here...' (naming table)` and the same for `page_edit`. Baseline check: no output.

## Task 4: requirement groups (spec 5.1)

- **What:** `requirement_groups(tree)` returns one group per child of the root (all leaves below it, in file order). A group with more than 8 leaves is cut into parts of at most 8. A child that is itself a leaf is a group of one; a tree with only a root is one group.
- **Where:** `infrastructure/stages/design/groups.py`; tests in `tests/test_design_groups.py`.
- **Reason:** the workers design related requirements together, and the cap of 8 keeps one answer well under the size target (spec 5.4).
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_groups.py" -v` → 4 OK (lite gives REQ-1, REQ-2, REQ-3; 19 leaves give parts of 8, 8, 3; nested folders and a lone root work). Baseline check: no output.

## Task 5: sliced answers from the real lite design (spec 9)

- **What:** a one-off script cuts the first-try lite design into the 11 answers the plan stage would receive (P1, P2, and one data, UI and trigger answer for each of the 3 groups), so the plan stage can be tested with a fake model that replays real data. Page roots are renamed `UI-<page ID>` (the ID the header insertion uses); the renamed design and triggers are the expected output. Test helpers: `answer(name)`, `REPLAY_ORDER`, `ReplayModel` (returns the answers in order and records each request), `lite_contexts`, `lite_images`.
- **Where:** `tests/fixtures/slice_lite_answers.py`; output in `tests/fixtures/bookstack_lite_design/answers/` (11 files) and `.../expected/` (2 files); helpers in `tests/design_fixtures.py`.
- **Reason:** spec 9 asks for fake-model tests on real answers before any paid call.
- **Evidence:** `PYTHONPATH=.:tests .venv/bin/python tests/fixtures/slice_lite_answers.py` → 11 answer files. `.venv/bin/python -m unittest discover -s tests -p "test_design_fixture_answers.py" -v` → 2 OK (each API, element and trigger is emitted exactly once; every leaf has an API list; roots renamed). `check_artifacts` on the renamed design → `[]`. Baseline check: no output.
- Facts from the slice used by later tests: P2 places REQ-2.1 on `home` too (it lists the home root); the derived naming table has 15 entries, among them `Books` (link, on `home`, `books`, `book`) and `Save Page` (button, on `page_form`, `page_edit`).

## Task 6: P1, the data plan (spec 5.2)

- **What:** `plan_data(tree, model, console)` makes one model call that sees every leaf requirement (with its steps) and the root and folder descriptions as global rules, and returns all tables plus the API list (ID, description, function name, method, path). The answer is accepted only if every entity has SQL-safe names, valid field types and flags, resolvable references, a primary key and a table order, and if no two APIs share a method and path (path parameters count as equal). A rejected answer goes back with every problem listed, at most 3 attempts.
- **Where:** `infrastructure/stages/design/planner.py` (`PLAN_ATTEMPTS = 3`, `PLAN_OUTPUT_CAP = 32000`, `P1_INSTRUCTIONS`, `global_rules`, `requirement_records`, `check_api_list`, `plan_data`); `contract.py` now has `check_entities` (the entity half of `check_schema`) and `route_key` (shared by the backend check and P1).
- **Reason:** one table per business concept and one route per operation are whole-app decisions; deciding them once avoids the per-requirement drift of the classic stages 02 and 05.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_planner.py" -v` → 3 OK (real answer accepted in one call; a duplicate route repaired on the second call with "same method and path"; a table without a primary key exhausts 3 attempts). `P1_INSTRUCTIONS` equals the plan's text. Contract and naming tests still pass. Baseline check: no output.

## Task 7: P2, the UI plan, and header insertion (spec 5.2, A4)

- **What:** `plan_ui(...)` makes one model call that sees every requirement, the image descriptions and the P1 API list, and returns the pages (route, images, whether the page shows the shared header, which requirements happen there), the shared header designed once, and the naming table (every control the requirement text names, with its role and pages). The prompt says links, buttons and fields come from the requirement text; screenshots decide layout only. Accepted when routes start with `/` and are unique, image IDs exist, every leaf is on a page, naming entries are well formed and not repeated, header elements only nest inside the header, and no header control repeats a naming entry on a header page. After acceptance every header link or button is added to the naming table for the header pages. `ui_skeleton(...)` then builds the page roots (`UI-<page ID>`) and copies the header into every header page with IDs such as `UI-home-layout-header`, marked `prop.layout = true`. No model call is involved in the copy.
- **Where:** `infrastructure/stages/design/planner.py` (`P2_INSTRUCTIONS`, `check_ui_plan`, `plan_ui`, `layout_element_id`, `header_controls`, `ui_skeleton`).
- **Reason:** routes, the header and control names are whole-app decisions. One header designed once and copied by code cannot drift between pages, and the naming table is what the later checks compare the design against.
- **Deviation (one added accept rule):** a page with `layout: true` is rejected when no header was designed (`layout.elements` empty). Without it, the final contract check would report "page shows the header but has no header elements" on every such page only after all 9 worker calls, and the stage would fall back to the classic stages. With it, P2 gets one repair round instead. Test: `test_header_page_without_a_designed_header_is_rejected` (watched fail without the rule, pass with it).
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_planner.py" -v` → 9 OK (3 P1 + the plan's 5 P2 tests + the added one). `P2_INSTRUCTIONS` equals the plan's text. Baseline check: no output.

## Task 8: data worker (spec 5.3)

- **What:** `data_worker(state, leaves, ...)` makes one model call per group and returns, for each requirement of the group, its related fields, its read/write records (and those of its steps), the complete records of the APIs it uses, and which APIs it uses. The prompt reuses the classic stage 03 and 05 rule texts, with a group header and one output format at the end. Accepted when every requirement and step of the call has a record, every field exists in the fixed schema, step effects stay inside their requirement, every returned API is complete, a planned API keeps the method, path and function name P1 gave it, no two APIs share a method and path, every listed API exists, and every requirement accepted so far (not only this group's) is still covered by its APIs. A wrong-shaped answer (a list, a missing key) is sent back with a list of what is missing. `new_state(...)` builds the state the workers pass along; a worker never changes the state it receives.
- **Where:** `infrastructure/stages/design/workers.py` (`GROUP_HEADER`, `D_OUTPUT`, `new_state`, `require_sections`, `data_worker`).
- **Reason:** read/write records grow with the number of steps, so they are written per group, not in P1 (spec decision 1).
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_workers.py" -v` → 6 OK. Replaying the three real answers reproduces the first-try `backend_apis.json`, the related fields of `db_schema.json` and the normalized `db_obligations.json` exactly. `GROUP_HEADER` and `D_OUTPUT` equal the plan's text. Baseline check: no output.

## Task 9: UI worker (spec 5.3)

- **What:** `with_ui_plan(...)` puts the P2 plan and the skeleton design (page roots and header copies) into the state. `ui_worker(...)` makes one model call per group with the group's requirements, the UI plan (pages and naming table) and the current content of the pages those requirements use, and asks for page elements in the classic stage 07 format. The prompt reuses the stage 07 rule text with the group header and one output format. Accepted when: `pages` is `{}` (pages are fixed by the plan), every requirement lists its elements and every step is present, no page root or header element is returned or re-created, every element hangs under a page root without cycles, every listed ID exists, the stage 07 element checks report nothing about a returned element, and the naming rules hold: at most one element per listed role and name on a page, every fixed-name link or button is listed for its page, and once all requirements of a page are designed, every listed control exists exactly once.
- **Where:** `infrastructure/stages/design/workers.py` (`U_OUTPUT`, `with_ui_plan`, `call_pages`, `mentions`, `ui_worker`); `contract.py` `check_naming` takes an optional set of complete pages.
- **Reason:** naming rules enforced at design time, per group, catch a second "Books" link or an unlisted control while the model can still fix it.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_workers.py" -v` → 12 OK. Replaying the three real UI answers reproduces the renamed first-try design exactly (elements, requirement lists, step lists). Each rejection test produces exactly one problem, the intended one (for example `ui_design.pages.book: 2 links named 'Books' (UI-book-breadcrumb-books, UI-book-extra-books); strict browser tests need one`). `U_OUTPUT` equals the plan's text. Baseline check: no output.
- **Note on a flaky upstream test:** one baseline run showed `test_portability.PortableProcesses.test_timeout_stops_descendants` as an error. It passed 3 of 3 times alone and in the next two full runs. It starts a child process under a 2-second timeout, so it can lose a race when the machine is busy; it does not touch any file this plan changes.

## Task 10: trigger worker (spec 5.3)

- **What:** `trigger_worker(...)` makes one model call per group and asks what each click, submit or page load does (stage 09 format). The request holds the group's requirements, the pages those requirements use, their read/write records, the triggers already on those pages, the APIs involved and the shared conventions. The prompt reuses the stage 09 rule text with the group header and one output format. Accepted when every requirement and step is present, every listed trigger exists, every trigger's source and every UI action point at real elements, every API action at a real API, actions are an array of `api` or `ui` steps, and the stage 09 coverage check passes for every requirement designed so far that has UI. Requirements emptied by an earlier worker count as having empty read/write records, so they cannot break this check.
- **Where:** `infrastructure/stages/design/workers.py` (`T_OUTPUT`, `full_obligations`, `trigger_worker`).
- **Reason:** completes the five design files from the plan stage; the checks are the ones stage 10 relies on, run while the model can still fix the answer.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_workers.py" -v` → 14 OK. Replaying the three real trigger answers reproduces the renamed first-try `frontend_triggers.json` (triggers, requirement lists and step lists). A trigger with source `UI-ghost` is sent back with exactly `triggers.TR-REQ-2.1-NAV-BOOKS: source 'UI-ghost' is not a UI element`. `T_OUTPUT` equals the plan's text. Baseline check: no output.

## Task 11: run workers per group, with the per-leaf retry (spec 6, level 1)

- **What:** `run_workers(worker, state, groups, console, ...)` runs one worker kind over the groups in order. If a group call fails after its 3 attempts, the same worker runs once per requirement of that group. A requirement whose own call also fails is marked skipped (console line `Plan | skipped <ID>: <error>`); it is left out of every later worker call and later gets empty records. `KeyboardInterrupt` is never caught.
- **Where:** `infrastructure/stages/design/workers.py` (`run_workers`, `skip`).
- **Reason:** one failing requirement should cost its own tests only, not the whole plan (spec 6). It is the same code path with a smaller chunk, not a second pipeline.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_workers.py" -v` → 17 OK (call order for a failing group, skipped leaves left out of later workers, interrupt passes through). Baseline check: no output.

## Task 12: assemble, repair safely, check, write (spec 5.1 "A", spec 6)

- **What:** `assemble(state, tree, requirements)` turns the plan state into the seven files (`db_schema.json`, `db_obligations.json`, `backend_apis.json`, `ui_design.json`, `frontend_triggers.json`, `shared_conventions.json`, `ui_plan.json`), applies only repairs that invent nothing (skipped requirements get empty records everywhere; missing requirement and step keys get `[]`; references to triggers that do not exist are dropped; read/write records are saved normalized), then runs the full contract check with the naming table. If every remaining problem names a requirement (or one of its steps), those requirements are emptied and the check runs once more. Whatever is left is returned, and the caller does not write the files. `write_design` saves them; `problem_leaves` finds the requirements a problem names (whole IDs only, so `REQ-3.1` does not match `REQ-3.10`).
- **Where:** `infrastructure/stages/design/assemble.py`; tests in `tests/test_design_assemble.py`.
- **Reason:** the five files are written only when they pass the check, so the classic fallback starts clean and the build stages never get a file that crashes them.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_design_assemble.py" -v` → 7 OK. The replayed state assembles with no problems, reproduces the first-try `backend_apis.json` and the renamed UI elements, and the written folder passes `check_design`. What the two repair tests actually do: removing `API-create-page`'s writes gives two coverage problems, both for REQ-3.1, so REQ-3.1 alone is emptied; deleting REQ-2.3's trigger list makes REQ-2.3 lose its coverage, so REQ-2.3 is emptied in the second round (it is not rebuilt; nothing is invented). Baseline check: no output.

## Task 13: the stage, the classic fallback and the switch (spec 5.1, 6)

- **What:** a new stage `02_plan_design` runs P1, P2, the data, UI and trigger workers over the requirement groups, and the assembler. If the check passes, it writes the design files and reports `path: "arcfable"`, the number of model calls and the skipped requirements (status `COMPLETED_WITH_FAILURES` when any were skipped). If the plan cannot be completed, or **any** exception happens inside it, it prints `Plan stage could not complete; running the classic design stages.` with the problems, deletes `ui_plan.json`, and runs the classic stages 02, 03, 05, 07 and 09 in order; one failing classic stage does not stop the next. The plan calls use `TextModel(name=PLANNER_MODEL, max_output_tokens=32000, max_size_errors=2)`. The environment variable `ARC_DESIGN` selects the pipeline: `classic` (any case, spaces ignored) gives today's 11 stages; anything else, including nothing, gives ArcFable (00, 01, 02_plan_design, 04, 06, 08, 10). `--stage` accepts all 12 stage names.
- **Where:** `infrastructure/pipeline/plan_design.py` (`CountingModel`, `run_plan`, `classic_design`, `plan_design`); `infrastructure/compiler.py` (`CLASSIC_PIPELINE`, `PLAN_STAGE`, `ARCFABLE_PIPELINE`, `PIPELINE`, `active_pipeline`); `infrastructure/utils/presentation/stages.py` (label "Stage 02 | Plan the whole design"); test helper `make_lite_workspace`. `main.py` is unchanged: it reads `PIPELINE` for the help text and `--stage`.
- **Reason:** spec 5.1 and 6. The five files are written only after the check passes, so the classic fallback starts clean.
- **Deviation:** the assembler now also records the requirements it emptied on purpose in `ui_plan.json` (`"skipped": [...]`), and `check_design` reads that list. Without it, `check_design` on a written folder reported "no UI elements" for exactly the requirements the spec says to leave empty, and the plan's own test `test_skipped_leaf_is_reported` failed at its re-check of the written folder. No check was loosened for any other requirement. New test `test_written_files_with_a_skipped_leaf_pass_check_design` (watched fail with `KeyError: 'skipped'`, then pass).
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_plan_design_stage.py" -v` → 9 OK (11 replayed calls write a clean design; a failed P1, or a `KeyError` inside the assembler, runs the five classic stages in order and writes nothing from the plan; a failing classic stage does not stop the others; a trigger group that fails for both of its leaves ends with both skipped and a clean written design; the switch and the labels). `test_design_assemble.py` → 8 OK. `.venv/bin/python main.py --help | grep -c "02_plan_design"` → 1. Baseline check: no output.

## Task 14: strict name assertions in the stage 08 tests (spec 5.7)

- **What:** when a UI plan exists, every generated stage 08 page test also looks up each visible element that has a fixed name and a role a browser test uses (link, button, heading, textbox, combobox, checkbox; region only when the naming table lists it), by role and exact name, and expects exactly one match, for example `await expect(page.getByRole("link", { name: "Books", exact: true })).toHaveCount(1);`. Each role and name is asserted once per display test. Names are written with `json.dumps(..., ensure_ascii=False)`, so quotes, backslashes and Chinese text stay valid TypeScript. Names filled in at runtime keep only the test-ID check. `implement_ui` loads `ui_plan.json` when it exists; on the classic path there is none and the tests are unchanged.
- **Where:** `infrastructure/stages/frontend/ui/testing.py` (`existence_suite(design, pid, plan=None)`), `infrastructure/stages/frontend/ui/implementation.py` (loads the plan).
- **Reason:** a second "Books" link, or a label that replaces the name in the design, now fails the page's own test, and the existing stage 08 repair loop gets the exact message.
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_ui_strict_names.py" -v` → 6 OK. Without a plan, the suites for all 18 pages of the two fixture designs are byte-identical to the suites before the change. Baseline check: no output.

## Task 15: one header in code (spec 5.6)

- **What:** when the design contains shared header elements (`prop.layout` true, copied in by the plan stage), stage 08 adds a "SHARED HEADER" rule to its page instructions: the header is rendered by ONE layout component in `frontend/src/Layout.tsx`, which the app renders once around whichever page is shown, which the first page task creates and wires in, and which sets each header element's test ID for the current page; page files must not render the header or add a link or button with a header control's name. Each page task gets `layout_elements` (that page's header element IDs), and `Layout.tsx` joins the files every page task can read once it exists. Without header elements (the classic path) the instructions and the task are exactly as before.
- **Where:** `infrastructure/stages/frontend/ui/implementation.py` (`LAYOUT_PATH`, `LAYOUT_RULE`, `layout_elements`, `page_instructions`, `page_references`; `implement_ui` uses them).
- **Reason:** in the first-try app the header was written into 10 files by 10 separate model tasks. The rule is still an instruction to the model; the guarantee comes from the strict name check of Task 14, which fails any page with a second copy.
- **Deviation:** `layout_elements` is added to the task only when the design has a shared header, so the classic path's task is unchanged (spec 6: the header features are absent on the classic path).
- **Evidence:** `.venv/bin/python -m unittest discover -s tests -p "test_ui_layout_rule.py" -v` → 3 OK. `LAYOUT_RULE` equals the plan's text. Checked in `infrastructure/shared/agent/files.py`: every file under `frontend/src/` except `ui-runtime.ts` is writable by a page task, so the first page can create `Layout.tsx`. Baseline check: no output.

## Task 16: read a graded run (A7)

- **What:** a small script that reads a downloaded ARC-Bench run and prints the length of the grader's test phase (from the first "Test environment ready" event to the first "Playwright results parsed" event), the result line, every table of the app database with its row count and rows (ordered by `created_at` when the table has it), and the seconds between rows created during the test phase. Standard library only. The database is opened read-only and immutable, so nothing is written into the run folder.
- **Where:** `docs/tools/read_graded_run.py` (outside the agent; not committed, the agent repository does not contain `docs/`).
- **Reason:** the run page shows only totals; the rows and their times show how far each hidden test got and whether it failed at once or after a wait (spec A7).
- **Evidence:** `python3 docs/tools/read_graded_run.py "docs/old-runs/second-try-bookstack-lite-app"` → `test phase: 113 s`, `Playwright results parsed: passed=2, failed=10, score=16.7`, `Book: 12 rows` (including `Book 5.1 [811eab91d800439c-w0-REQ-2-1-Show-a-uniquely-identified-item]`), 10 books created in the test phase with gaps of 10.8–11.5 s, `Page: 2 rows`. On the first-try run: `test phase: 34 s`, `Book: 18 rows` (gaps 2.0–2.2 s, one of 11.8 s), `Page: 2 rows`. The MD5 of both `app.db` files is the same before and after, and no journal file appeared.

## Task 17: free end-to-end checks

No new code. Results:

1. **Whole unit suite:** `Ran 244 tests` (153 old + 91 new), `FAILED (failures=20, errors=55, skipped=1)`: the same 75 old failures and errors as the baseline, and the baseline check prints nothing. **Side effect found:** the suite now takes about 243 s instead of 15 s. The old test `test_console_logging.ConsoleLogging.test_connection_failure_logs_the_underlying_transport_reason` simulates a lost connection; the new retry (Task 1) now really waits 15 + 30 + 60 + 120 s before re-raising. The test still passes. Not changed, because it is an upstream test and the wait is the approved behaviour (spec A2). A related old test asserts the SDK's `max_retries == 2`, which Task 1 sets to 0 on purpose; that test was already in the baseline failures and fails first on an unrelated transport-timeout assertion, on `main` as on this branch.
2. **No pipeline code reads the fixtures or names a website:** `grep -rnEi "bookstack|design_fixtures|tests/fixtures" infrastructure main.py` → no output.
3. **Both pipelines start without a model:** `main.py input --output-dir <scratch> --stage 00_project_initialization` → exit 0. `ARC_DESIGN=classic main.py --help | grep -c "07_design_ui"` → 1.
4. **Strict assertions against the first-try app in a real browser** (scratch copy, Chromium, no model; suites generated with `existence_suite(ui, pid, {"naming": []})`): 6 of 9 pages pass, 3 fail.
   - `book`: `book.spec.ts:19`, `getByRole('link', { name: 'Books', exact: true })`, expected 1, received 2. This is the expected result.
   - `page_form`: `page_form.spec.ts:19`, `getByRole('textbox', { name: 'Write your page content here...', exact: true })`, expected 1, received 0.
   - `page_edit`: `page_edit.spec.ts:19`, the same textbox lookup, expected 1, received 0.
   - The two textbox failures are the known label defect: the page files render `<label htmlFor="page-...-content">` with "Page content", which replaces the placeholder as the field's name.
   - Limit found: the first-try design lists a "Books" link only on `home`, `books` and `book`. The strict check asserts only names the design lists for that page, so it cannot see a second "Books" link on the other six pages. On the ArcFable path the header is copied into the design of every header page, so its links are asserted there too.
   - Environment note: the first attempt waited the full 600 s for Playwright's web server and ran no test. Vite itself started in 0.3 s; Playwright's readiness check went through this machine's proxy settings. Rerun with `NO_PROXY=127.0.0.1,localhost`: 17 s.
5. **The package is clean:** `scripts/package.py` → `main.py` and `requirements.txt` at the root, 0 `.env`, 0 ZIP entries (counted with `unzip -Z1`; the plan's `unzip -l | grep -c "\.zip$"` counts the listing's own `Archive: ...zip` header line and prints 1). The package also contains `tests/fixtures/` (BookStack design data used only by the unit tests; `tests/` was already packaged upstream) and macOS `.DS_Store` files that are not ours.

## Final review: one fix pass

A review of the whole branch (a self-review by the implementer; no separate reviewer was run) found two places where a wrong-shaped model answer was not sent back for repair (Review Focus 3):

- **UI worker:** a step's element list that was not a list (for example a single string) was accepted and only caught by the final check, which then emptied the requirement. Now rejected with `step_ui[<step>]: must be an array of element IDs`. Test `test_ui_step_list_of_the_wrong_shape_is_sent_back` (failed: accepted in 1 call; now 2 calls).
- **Data worker:** malformed `conventions` (for example a list) raised a `ValueError` after the answer had been accepted, outside the repair loop, so the group fell back to one call per requirement. The conventions are now merged inside the accept step and a malformed answer is sent back. Test `test_malformed_conventions_are_sent_back_not_raised_after_acceptance` (failed with the `ValueError`; now 2 calls).
- **Evidence:** `test_design_workers.py` → 19 OK; whole suite `Ran 246 tests`, the same 75 old failures; baseline check: no output.

## Paid checks, 2026-11-12 (with your yes and the `.env` you added)

All runs: input `docs/test-inputs/bookstack-lite/requirements`, local, `--model-log`, every call on `deepseek-flash`, plan calls capped at 32,000 output tokens (checked in `model_calls.jsonl`). Runs 2 and 3 reused run 1's stage 00/01 output, so the 7 image calls were paid once.

### Run 1: plan stage, stopped after it failed (found two problems)

- P1 and P2 were each accepted on the first attempt, and all three data calls too. P1 was sensible (tables `Book`, `Page`; 9 APIs). P2 put one shared header on all 9 pages, listed the content field under its placeholder, and named the regions "Book list" and "Page list".
- **Problem 1, header format.** P2 wrote the header elements in the wrong shape: the link text in `data` (`{"text": "Books", "href": "/books"}`), `mode` as the string `"static"`, `prop` empty. The copied header link therefore had no name, and every UI call failed with `ui_design.pages.home: no link named 'Books' (naming table)`. The UI workers cannot change the header, so all requirements would have been skipped. I stopped the run after 9 calls.
- Cause: the P2 prompt said "the same format as page elements" but never showed that format, and P2's accept rules did not check it.
- **Fix:** P2 now rejects header elements that are not in the page-element format (`mode` and `data` arrays, `prop` an object, a header link or button needs `prop.label`), and the P2 prompt has one added paragraph that shows the format with a generic example (`{"label": "Home", "href": "/"}`). The same format check now also applies to elements the UI worker returns. Tests: `HeaderFormat` (2) and `ElementFormat` (1), each watched fail first. Replaying run 1's real P2 answer through the new rules: rejected with the format messages (the repair round it should have had).

### Run 2: plan stage, stopped after P2 failed 3 times (found one problem)

- **Problem 2, header vs. naming table.** With the format fixed, the model listed the header's "Books" link in the naming table as well (natural: the requirement names it). The plan's rule rejected that ("header link 'Books' repeats naming[0] on header page home ..."). The model then removed every page from the entry (rejected: empty pages), then put them back (rejected again). 3 of 3 attempts failed and the stage fell back to the classic stages, which I stopped after its first call.
- **Fix (changes a plan test):** the rejection is removed. A naming entry is not an element; the header copy is the one "Books" link on each header page. After P2, every header link or button is made to cover all header pages in the naming table. A real duplicate (a page that adds its own "Books" link) is still rejected by the UI worker's naming check and fails the stage 08 strict test. The plan's test `test_header_control_that_repeats_a_page_control_is_rejected` is replaced by `test_header_control_that_is_also_in_the_naming_table_covers_every_header_page` (watched fail first). Replaying run 2's three real P2 answers: answers 1 and 3 are now accepted; answer 2 (empty pages, only produced because of the old feedback) is still rejected.

### Run 3: plan stage complete

- **Result:** `02_plan_design` GREEN on the ArcFable path, no requirement skipped, `check_design` on the written folder → `[]`.
- **Design:** 7 pages, all showing one shared header (3 elements, 21 copies) with a proper "Books" link. 16 naming entries, among them `textbox 'Write your page content here...'` on the new-page and edit-page pages, and the regions "Book list" and "Page list". 8 APIs, 15 triggers, every requirement with triggers.
- **Calls:** 15 instead of the planned 11. P1, P2 and the 3 data calls were accepted at once; 4 calls needed one repair round each: two UI calls wrote a record's own name as a fixed label (`book.name`, `page title`), one trigger call listed a trigger it did not define, and one trigger call fell into a loop of whitespace after 4,296 characters of JSON and hit the 32,000-token cap (144 s; the JSON was incomplete, so nothing could be kept). Every repair succeeded on the second attempt.
- **Tokens:** about 118k in and 92k out (32k of the output was the whitespace loop); 590 s of model time. Largest useful answer: 10,925 tokens (UI, REQ-2 group), under the 12,000 target.
- **Fix for the runtime names:** the UI worker's output rule and the "not in the naming table" message now say how to mark a name filled in at runtime: leave `prop.label` out and declare the value in `data` (the convention the model itself used in its repair, and the one the first-try designs use). Test `test_unlisted_link_message_says_how_to_mark_a_runtime_name` (watched fail first).
- **Not fixed, observation:** P2 merged "create book" and "edit book" into one page at `/books/:bookId/form`, so creating a book uses a route with a book ID in it. The checks cannot catch this; the build stages have to handle it. Run 1's P2 had separate pages.
- Unit suite after these fixes: 249 tests, the same 75 old failures, baseline check: no output.

### Run 3, continued: build stages 04–10 on the plan's design (local full lite run)

- **Stage 04** GREEN (2 tables, no repair turns). **Stage 06** GREEN: 8 of 8 APIs, 32 of 32 backend tests. **Stage 08** GREEN: 7 of 7 pages, then all page tests together and the build. **Stage 10** GREEN, and all 8 of our own acceptance tests pass.
- **Header in code (spec 5.6) worked:** the first page task created `frontend/src/Layout.tsx`, `App.tsx` renders it once around the page, and no page file renders a header "Books" link (the other mentions of "Books" in page files are headings, a non-link breadcrumb `<span>` and variable names). The generated stage 08 tests contain the strict line `getByRole("link", { name: "Books", exact: true })).toHaveCount(1)` on every page, and they pass.
- **Screenshot links still appear:** the implementing model added "Shelves" and "Login" links and a search box to `Layout.tsx`, copied from the screenshot. The design has none of them, and stage 08 does not check for extra controls. They collide with no name the lite tests look up (both earlier lite apps had them too).
- **Local environment problem (not the agent):** on this machine Playwright's web-server readiness check goes through a proxy and waits 600 s. Stage 08's first attempt lost 30 minutes to it and fed the timeouts to the model as test failures. I stopped it, reset the scratch output to the stage 06 checkpoint with the output's own git history, and reran stages 08 and 10 with `NO_PROXY=127.0.0.1,localhost`. Earlier ARC-Bench runs completed stage 08 normally, so no agent change was made for this.
- **Grader-style tests** (`docs/test-inputs/bookstack-lite/grader-style-tests/`, 12 tests, role plus exact name, data created through the UI), against a fresh copy started with `deploy.sh` on port 3311: **12 of 12 pass** (6.4 s). For comparison, the same tests gave 3/12 on the first-try app and 9/12 on the second-try app. Caveat from spec 2.1: the second-try app passed 9 here and 2 on ARC-Bench, so this does not predict the grader.
- The app still ships seed books named after the scenarios ("Book 5.2.1", "Book 6.3.1", "Book 6.3.2"); deferred item, no collision because the grader adds a suffix.
- **Tokens for the successful path** (stages 01–10, 238 calls): about 2.61M in and 0.34M out, about 2.95M in total (first try 3.26M, second try 3.02M). By stage: 01: 21k, 02 (plan): 211k in 15 calls (the classic design stages used 45 calls), 04: 42k, 06: 528k, 08: 258k, 10: 1.89M in 124 calls. The aborted attempts (run 1, run 2, the first stage 08) used about 17 more calls and are not in these numbers.

### Password fields (found by reading the sample input before its paid run)

- The sample input (`input/`, a different website) has fields named "Password" and "Confirm Password". P2 would list them as text boxes (the closest allowed role), but a browser gives a password input no textbox role, so the naming check could never be satisfied: the UI worker would be skipped, or would make the field plain text, which breaks "conceals typed characters". The sample's own test helpers find password fields by label for this reason.
- **Fix:** a textbox naming entry also counts as present when a password input has exactly that name. The stage 08 strict test still asserts no role for password fields. Tests `PasswordFields` (2; the first watched fail).
- Date fields go the other way on purpose: the sample's tests fill "Date of birth" as a text box, a date-type input has no textbox role, so the check pushes the model to a text input, which is what those tests need.

### Sample input (`input/`, a different website): first attempt, stopped in the plan stage

- P1 needed one repair round (`apis` came back in the wrong shape), and so did P2: it listed scenario step IDs where page requirement IDs belong (on this input every leaf sits directly under the root). Both repairs worked.
- The accepted P2 plan listed "Password" and "Confirm Password" as text boxes, as expected; the password fix above covers them.
- **Problem: a control forced into the wrong role.** P2 listed "Gender" as a **combobox**. The sample's own test looks it up as a radio group (`getByRole('radiogroup', { name: 'Gender' }).getByRole('radio', { name: 'Male' })`). The naming roles have no radio group, so the planner picked the nearest allowed one, and the naming check would have forced the UI worker to build a dropdown, failing that test. I stopped the run after the first data call.
- **Fix:** the P2 prompt gets one bullet ("List only controls that have one of these roles. A radio group, its radio options or an alert is not listed; never give a control a different role to fit this list."), and P2 drops a naming entry whose role is not one of the seven instead of rejecting it, because rejecting pushes the model to force-fit. An entry without a role is still rejected. Tests `OtherRoles` (3; two watched fail first). Such controls are then designed by the UI worker from the requirement and the screenshot, as in the classic stages.

### Sample input, second attempt (with the role fix): plan stage complete

- `02_plan_design` GREEN, no requirement skipped, `check_design` → `[]`. 17 calls (the minimum for 4 groups is 2 + 4 × 3 = 14); largest answer 9,386 tokens. P1, P2, all 4 data calls and all 4 trigger calls were accepted on the first attempt. "Gender" was not forced into a combobox this time.
- UI REQ-2 (registration) needed one repair: the date fields were date-type inputs, the naming check asked for text boxes, and the model switched them to text inputs, which is what the sample's tests fill. The password fields kept `input_type: password` and passed (the password fix).
- **Problem: a step that starts on another page.** UI REQ-3 (login) needed all 3 attempts. The login scenario starts on the home page ("Click Login"), but the call only saw the login page, so the model guessed the home link's ID (rejected: unknown element), then re-created the link (rejected: 2 links named 'Login'), and only the third answer passed.
- **Fix:** the UI worker's request now also lists the named controls that already exist on the other pages (`other_pages`: element ID, role, name), and the output rule says to use those IDs in `requirement_ui` and `step_ui` and never re-create them. Test `CrossPageControls` (watched fail first). This fix was committed while the run was in progress, so the run did not use it; it is covered by the unit test only.
- Unit suite on the latest commit: 256 tests, the same 75 old failures, baseline check: no output.

### Sample input, second attempt: build stages and the sample's own tests

- Stages 04, 06, 08 (3 of 3 pages) and 10 (4 of 4 requirements, then the final type check, backend tests and build) were all GREEN.
- **The sample's own test files** (`input/tests/`, 6 tests, run against a copy started with `deploy.sh` on port 3312, before the run's acceptance phase finished): **1 of 6** passed.
  - 4 tests (both registration tests and both logout tests, which register first) waited 30 s for `getByRole('radiogroup', { name: 'Gender' }).getByRole('radio', { name: 'Male' })`. Every field before it worked, including the two date fields (text boxes after the repair) and the password fields. The design had radio inputs "Male" and "Female" in an unnamed container; the app rendered no radiogroup role. The classic stages have the same gap.
  - 1 test (log in with the seeded account): the login worked, but `getByText('taken_traveler', { exact: true })` found two elements: the home page shows the username twice. The second display was created by the login UI call (REQ-3), which could not see the home page and re-created the display under a new ID. The earlier `other_pages` fix would not have helped: it listed only controls with a fixed name, and a username display is filled in at runtime.
- **Fixes (one commit):**
  - `radiogroup` is now a naming role. A container with a name whose direct children are radio inputs counts as a radiogroup, so the naming check requires it and the stage 08 strict test asserts `getByRole("radiogroup", { name, exact: true })`. The P2 prompt says a choice shown as radio buttons is a radiogroup named by its field name (its options are not listed); the UI prompt says how to design one.
  - `other_pages` now lists every control and display on the other pages: type, role and name when fixed, and the data variables it shows. The UI prompt says to reuse a display of a value the requirement changes.
  - The P2 prompt says a page's requirements include the pages a scenario starts on or returns to (the root cause: P2 put the login requirement only on the login page, though its scenario returns to the home page).
  - Tests: `RadioGroups` (3), a strict-name test for radio groups, two P2 tests and a changed `CrossPageControls` test; all watched fail first. The earlier "another role is dropped" test now uses `slider` as its example, since radiogroup is supported.
- Third full run on the sample input started with these fixes.

### Sample input, third attempt (all fixes up to the radio groups)

- Plan stage GREEN, no requirement skipped. P2 listed `radiogroup 'Gender'`, put all four requirements on the home page (the scenario-page rule) and placed "Register" and "Login" in the shared header. Repairs: P2 once (wrong overall shape), data REQ-1 once (used table names P1 did not define), UI REQ-1 once (returned the page root), UI REQ-2 once (date inputs again; see below). The login UI call was accepted at once (it needed all 3 attempts before the cross-page fix). The design has exactly one username display on the home page, and "Gender" is a container labelled "Gender" with radio inputs "Male" and "Female".
- Build stages 04, 06, 08 (3 of 3 pages), 10 (4 of 4 requirements, final type check, backend tests and build): all GREEN. The stage 08 test for the registration page asserts `getByRole("radiogroup", { name: "Gender", exact: true })`, and the implementation renders `role="radiogroup"`.
- **The sample's own tests** (`input/tests/`, 6 tests, copy started with `deploy.sh`, taken before the run's acceptance phase finished): **6 of 6 pass** (3.7 s). The previous attempt's app: 1 of 6.
- **One more prompt sentence** (committed during this run, so not used by it): the UI output rule now says a listed textbox is an input with `input_type` text, textarea, email, tel or url (not date or number), or a password input for a password. Both sample runs needed a repair round because date fields came out as date inputs. Test `TextboxInputs` (watched fail first).

### Final lite run (commit `034e06e`, all fixes except the next one)

- Plan stage GREEN, no requirement skipped, `check_design` → `[]`, 16 calls, largest answer 8,829 tokens. P2 made separate create and edit pages this time and listed the same 16 names as before ("Edit" became a button instead of a link; the requirement gives no role for it).
- **Problem: one coverage gap per attempt.** The REQ-2 trigger call (5 requirements) needed all 3 attempts. The upstream coverage checks stop at the first failing requirement, so the first repair request named a gap in STEP-REQ-2.3-02-01, and the second a different gap in REQ-2.5.
- **Fix (committed during this run, so not used by it):** the data and trigger workers now run the coverage check once per requirement and send every gap in one repair request (`CoverageGaps`). What is checked is unchanged. Tests `AllCoverageGaps` (2, watched fail first).
- Unit suite on the final commit `35b10f9`: 265 tests, the same 75 old failures, baseline check: no output.
- **Build stages:** 04, 06 and 10 GREEN (all 8 acceptance tests pass). **Stage 08 COMPLETED_WITH_FAILURES:** 7 of 8 pages GREEN; `page_edit` failed after 10 rounds. The model kept trying to *create* `frontend/src/PageEdit.tsx`, which already existed, and the file tool refused each time ("Read the existing file and use replace"). This is a loop in the existing upstream file agent, not one of this branch's checks. Stage 10 then built the page while implementing REQ-3.2. The run still exits with code 0.
- **Grader-style tests** on a fresh copy started with `deploy.sh`: **12 of 12 pass**, including "reopen page editor". The last six fixes did not break BookStack.
- **Tokens:** about 3.51M in and 0.32M out (3.83M), more than the earlier ArcFable lite run (2.95M). The difference is in the build stages: stage 08 used 37 calls (10 lost to the `page_edit` loop) against 21, stage 06 82 against 61 (3 of them platform errors, waited out by the retry), stage 10 129 against 124. The plan stage itself: 16 calls, 191k tokens.

## Summary of the paid checks

| Run | Website | Code | Result |
|---|---|---|---|
| Lite run 3 + build | BookStack lite | up to the runtime-name fix | all stages GREEN; grader-style tests **12/12** |
| Sample, attempt 2 | 12306 sample (`input/`) | up to the role fix | all stages GREEN; the site's own tests **1/6** (radio group, duplicate username) |
| Sample, attempt 3 | 12306 sample | up to the radiogroup fix | all stages GREEN; the site's own tests **6/6** (before and after the acceptance phase) |
| Final lite | BookStack lite | `034e06e` (all but the coverage-report fix) | stage 08 one page failed, stage 10 built it; grader-style tests **12/12** |

Fixes made from these runs, each with a test that failed first: header element format (P2), header links in the naming table (changes the plan's test `test_header_control_that_repeats_a_page_control_is_rejected`), runtime names, password fields, roles the checks cannot express, cross-page controls and displays, radio groups, pages a scenario starts on or returns to, which inputs count as text boxes, and reporting every coverage gap at once. The local-only proxy problem was handled with `NO_PROXY=127.0.0.1,localhost`, not in the agent.
