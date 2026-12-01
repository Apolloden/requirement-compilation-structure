# Second try: five more changes to the agent (changes 4–8)

Date: 2026-11-05. Code: `requirement-compilation-structure-david/`, built on the first try (`docs/1-initial-improvements/first-try-changes.md`); still not committed. Diff: 7 files, plus `tests/test_second_try_changes.py` (18 tests).

## Motivation (slide)

- **Stability:** one platform error (503) should not decide the fate of the whole run.
- **Effective test pass rate:** one failed requirement should cost 1 test, not the whole backend. The same goes for one missing table or image (change 7).
- **Test like the grader:** our checks said 7 of 8 requirements were done; the grader said 2 of 12 tests passed. Our checks must fail where the grader fails (changes 4 and 5).
- **Repair loops:** less token waste. Stop repeated failures (first try) and don't lose rounds to wrong file paths (change 6).
- **Generalization:** every fix is in the shared pipeline and uses only the requirement text, so it applies to any website.

## What the lite run showed

Run `66c35c0cd007` (ARC-Bench lite, BookStack, first-try agent): 2 of 12 tests (16.7%), 1 of 8 features, ¥5.34, 3.26M tokens, 86 min, score 11.40. Log: `docs/test-inputs/12306/davidc1-lite_compiler_log.md` (the file sits in the 12306 folder, but it is the BookStack lite run); error summary: `errors_stout.md` in the same folder.

- **The first try worked as intended.** All 11 stages ran, the backend was built, and the app deployed and started. Change 1 caught one 503 and continued after 15 s. Changes 2 and 3 had nothing to do in this run.
- **Our agent thought the app was almost done; the grader didn't.** Our own final acceptance passed 7 of 8 requirements. The grader passed 2 of 12 tests.
- **Why:** our agent checks the app differently from the grader.

| | Grader | Our agent (lite log) |
|---|---|---|
| Finds elements by | role and visible name (`getByRole('button', { name: 'Save Book' })`) | hidden test IDs only (`getByTestId` 354 times, `getByRole` 0 times) |
| Test data ("Given") | created through the app's UI ("UI-created isolated Book 5.2.1") | inserted straight into the database |

- **10 of the 12 scenarios** start with "UI-created Book" or "UI-published Page", so they need *Create New Book → Name → Save Book* to work for the grader. The two that don't (open the Books link, cancel a new book) are the likely 2 passes. This is an inference: the run page shows only the totals, not which tests passed.
- **REQ-3.1 failed for a different reason:** the model guessed file paths that don't exist (`backend/src/db/seed.ts`, `routes/books.ts`). Each read request with one wrong path was rejected as a whole and cost a full repair round, 10 rounds in a row.

## What launching the lite app showed (the real cause)

We downloaded the generated app (`docs/old-runs/first-try-bookstack-lite-app`), started it with its own `deploy.sh`, and ran grader-style tests written from the 12 scenarios (`docs/test-inputs/bookstack-lite/grader-style-tests/`; role + exact name, strict, data created through the UI).

| Run | Result |
|---|---|
| Our tests, each step starting from the home page | 9/12 |
| Our tests, navigating like a user ("Click Books" from the book page), as the grader does | **3/12** (real grader: 2/12) |
| Same tests after fixing two bugs by hand in a copy of the app | **12/12** |

The two bugs:
1. **Two "Books" links on six pages.** Every page got the site header (with a "Books" link) *and* a breadcrumb with another "Books" link. The grader's lookups are strict, so "Click Books" from a book page fails: `strict mode violation: getByRole('link', { name: 'Books' }) resolved to 2 elements`. This broke 6 tests. The UI design had only one "Books" link per page; the code generator added the second.
2. **The page editor's content field had the wrong name.** The requirement names it by its placeholder ("Write your page content here..."), but the code added a hidden label "Page content", which became the field's accessible name. This broke the 3 page tests.

Neither was caught: our stage 08 checks only used test IDs (all 9 passed), and our final tests created data through the database and used test IDs.

Also checked and fine: faking the browser clock (the "evaluator clock") changes nothing; no backend length limits; deep-link reloads work. `prerequisites.md` in the task folder is empty and `requirements.md` repeats the YAML.

## Change 4: final acceptance tests check the app the way the grader does

- **What:** the prompt for the independent acceptance tests (the last check in stage 10) now says:
  - Find elements by role and the exact name from the requirement (`getByRole(role, { name, exact: true })`, `getByLabel` for fields). Test IDs only for elements the requirement doesn't name.
  - When a Given says the data was created through the UI, create it in the test through the same UI, with a unique name. No database inserts for that data.
  - Never add `.first()` or `.nth()` to a requirement-named locator (that hides duplicates).
  - After the first `page.goto`, follow each step from the page the previous step left open, using the app's own links ("Click Books" from a book page). That is how the duplicate "Books" link shows up.
  - The test-review step may not undo these rules.
- **Where:** `infrastructure/stages/frontend/triggers/acceptance.py` (`INSTRUCTIONS`, `REVIEW_INSTRUCTIONS`).
- **Argument:** a test that skips the create flow passes even when the create flow is broken. If our final tests fail where the grader fails, the existing repair step (which can edit the app) fixes the real problem before we ship.
- **Why only the final acceptance tests:** they run after every requirement is built, so the create flows exist by then. The earlier per-requirement tests run in build order, when other flows may not exist yet.

## Change 5: UI checks also find named elements the way the grader does

- **What:** stage 08's generated UI checks keep their test-ID checks. For every element whose name the requirement spells out, they also check that it can be found by role and name:
  - buttons, links and headings by role and name;
  - fields by textbox role or label (so password and date fields also count);
  - selects as comboboxes, checkboxes as checkboxes;
  - regions only when the requirement itself says region, e.g. `"Book list"(role=region)`;
  - a field the requirement names only by its placeholder must have that text as its name (catches the hidden "Page content" label);
  - **strict, like the grader:** two matching elements fail the check (catches the second "Books" link). Exception: if the UI design itself shows a name twice on a page, the check doesn't demand uniqueness, so the agent is never given a check it can't pass.
- **Where:** `infrastructure/stages/frontend/ui/testing.py` (`named_locator`), and `infrastructure/stages/frontend/ui/implementation.py` (passes the saved requirement text to it).
- **Argument:** a label that isn't linked to its field, a `div` instead of a region, or a clickable `span` instead of a button all pass a test-ID check, but the grader can't find them. Stage 08 can fix that cheaply, page by page, before later stages build on it. No extra model calls: the checks are generated code.
- **Generic:** it uses only names that appear in the requirement text. Dynamic names like `{item name}` and names the requirement doesn't mention keep only the test-ID check.

## Change 6: a wrong file path no longer costs a whole repair round

- **What:** when the model asks to read several files and some don't exist, it now gets the ones that exist, plus a list of the missing paths with the files that really are in that folder. Before, one wrong path rejected the whole request and used up a round. If none of the requested files exist, the request still fails as before, so a model that only guesses stays limited to 10 rounds.
- **Where:** `infrastructure/shared/agent/loop.py` (`read_available`, `nearby_files`).
- **Argument:** REQ-3.1 lost all 10 rounds to path guesses and never got to test the product. Showing what is actually in the folder replaces a guess with a fact. It saves tokens too: each lost round re-sent about 25,000 input tokens.

## Change 7: no single missing file stops a whole stage

- **What:** two more places where one missing file stopped everything:
  - **Stage 06:** if stage 04 failed to build the SQL for one table, stage 06 refused to build *any* API (`Missing implemented SQL for Book`). It now prints the missing tables and continues. APIs that need those tables fail their own tests; the rest of the backend is built.
  - **Stage 01:** a missing image file stopped stage 01 before `requirements.json` was saved, so every later stage failed. It now skips that image with a warning.
- **Where:** `infrastructure/pipeline/backend_implementation.py`, `infrastructure/pipeline/requirements.py`.
- **Argument:** the same rule as change 2: one failure should cost what depends on it, not the whole website.
- **Checked and already safe:** stage 03 runs each requirement inside its own failure guard. Failed implementation tasks already restore the code to how it was before the attempt (`shared/agent/recovery.py`). The production server already sends deep links (reloads) to the app.

## Change 8: the UI prompts say "one link per name, keep the field's name"

- **What:** one rule added to the prompts that write the UI (stage 08) and its interactions (stage 10): each requirement-named link or button appears once per page (a breadcrumb shows a name that the header already links as plain text), and a field keeps exactly the name the requirement uses (no extra label when the requirement names it by its placeholder).
- **Where:** `NAMING_RULE` in `infrastructure/stages/frontend/ui/testing.py`, next to the check that enforces it; appended to `INSTRUCTIONS` in `ui/implementation.py` and `IMPLEMENT_INSTRUCTIONS` in `triggers/implementation.py`.
- **Argument:** stage 08 can only check pages where the design lists the element. Five of the six pages with two "Books" links had no "Books" link in their design at all, so the model needs the rule itself. About 90 tokens per call.

## How it was verified (no model calls, no cost)

| Check | Result |
|---|---|
| 18 new tests (`tests/test_second_try_changes.py`) | All pass |
| Change 5 on the **real lite app** (its own UI design and requirements) | Old stage 08 checks: 9/9 pass despite the bugs. New checks: fail on exactly 3 pages: `book` (two "Books" links), `page_form` and `page_edit` (no field named "Write your page content here..."). No other failures |
| Fixing those two bugs by hand in a copy of the app | Grader-style tests go from 3/12 to 12/12 |
| Change 7 on the **original** upstream code | Both tests fail with the errors the fix removes: `Missing implemented SQL for Book; run step 04` and `Referenced image does not exist` |
| Change 6 on the **original** upstream code | The same read request (`initialize.ts` + missing `seed.ts`) loses the round: `AgentExhausted after 1 round`. With the change: finishes in round 1 |
| Change 5 in a **real Chromium** (Playwright 1.64.1), with the exact generated locators | Correct page: all 6 named elements found. Page with the typical mistakes: test IDs all found, but 4 of 6 named checks fail (unlinked label, `div` region, wrong region name, `span` button) |
| Change 5 on a **real generated app** (our local 12306 demo: a different website) | Regenerated stage 08 suites (strict) still pass 7/7, so no false alarms |
| Generated suite type-checks | `tsc --strict` passes |
| Existing test suite | No test changed status: 92 passed before, 110 after (92 plus 18 new) |
| `main.py --help`, compiler import | Exit code 0 |
| Submission ZIP (`scripts/package.py`) | 209 files, 4.2 MB, `main.py` and `requirements.txt` at the root, no `.env`, no nested ZIP |

Not verified: a real model run. Change 4 is a prompt change, so only the next benchmark run shows its effect.

## Before submitting

- `davidc1.zip` (the first-try submission) was inside the agent folder and would have been packed into the new ZIP. It now lives one folder up as `first-try-davidc1-2026-11-05.zip`.
- Never copy `.env` into `requirement-compilation-structure-david/`; `scripts/package.py` includes it if present.
- Package: `cd requirement-compilation-structure-david && python3 scripts/package.py --output ../second-try.zip`.

## Result of the second-try run

ARC-Bench lite, BookStack: 2 of 12 tests (16.7%), 1 of 8 features (12.5%), ¥4.8565, 3.015M tokens, 68 min 54 s, score 11.62.

| | First try | Second try |
|---|---|---|
| Tests passed | 2 of 12 (16.7%) | 2 of 12 (16.7%) |
| Cost | ¥5.34 | ¥4.86 |
| Tokens | 3.26M | 3.02M |
| Runtime | 86 min | 68 min 54 s |
| Score | 11.40 | 11.62 |

- **The pass rate did not move.** The changes did not fix what the grader tests. The small score gain comes only from lower cost (score is pass rate divided by a cost ratio, so cost alone moves it very little).
- **Runtime and cost went down, not up.** This is the opposite of the "may rise somewhat" guess below. A plausible reason is change 6 (partial file reads, fewer wasted repair rounds), but this is not measured; we have not compared the logs.
- **Still unknown:** which 2 tests passed and why the other 10 failed. The run page shows only totals. Next step from the list below: get the grader's per-test failures before changing more code.

## What to expect (honest)

*(Written before the run; see the result above.)*

- **Pass rate:** should rise if the grader failures were names or the create flow, which the lite log points to. One test on lite is worth 8.3 percentage points, so compare test counts, not just the percentage.
- **Cost and runtime:** may rise somewhat. Stricter checks find more problems, and each one costs repair rounds. Change 6 saves rounds in the other direction. Compare with ¥5.34 and 86 min.
- **Next steps if it doesn't help:**
  - Get the grader's per-test failures. The run page only showed totals.
  - Apply the same two rules to the earlier per-requirement tests (`TEST_INSTRUCTIONS` in `triggers/implementation.py`).

## Slide version

0. **We launched the generated app and found the cause.** Two small UI bugs, a second "Books" link on six pages and a hidden label renaming one field, failed 9 of 12 grader-style tests. Fixed by hand: 12 of 12. Our own checks had passed both bugs.
1. **Test like the grader.** Our final tests now find buttons and fields by their visible names and create data through the UI, as the grader does. Before, they used hidden IDs and database inserts, so our checks said 7 of 8 while the grader said 2 of 12.
2. **Catch naming problems early.** The stage 08 UI checks also look up every element the requirement names. In a real browser, a page with an unlinked label or a fake button passes the old checks and fails the new ones.
3. **No single missing file stops a stage.** One table the database step couldn't build used to stop the whole backend; one missing image stopped the whole run. Now each costs only what depends on it.
4. **Don't waste rounds on wrong paths.** One mistyped file path used to cost a whole repair round, and one requirement lost all 10 that way. Now the model gets the files that exist plus a list of what's in the folder.
