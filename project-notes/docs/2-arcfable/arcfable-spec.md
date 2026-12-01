# ArcFable spec: plan the whole app once, then enforce the plan in the built pages

Written 2026-11-11, updated the same evening after looking at the second-try app. This replaces the draft `docs/2-arcfable/ArcFable.md`, which has since been deleted.

Status: **approved 2026-11-11** as the basis for implementation. Not implemented yet. Section 4 lists what is approved, deferred or dropped. Implementation plan: `docs/2-arcfable/arcfable-plan.md`.

Code scope: only `requirement-compilation-structure-arcfable/` (clean upstream, commit `a0ad1a4`). Never edit `requirement-compilation-structure-david/`. No `.env` and no ZIP inside the agent folder.

Contents: 1 Goal · 2 What is causing the failures · 3 Decisions on the draft · 4 My additions · 5 The design · 6 When something fails · 7 What does not change · 8 Cost and pass rate · 9 How we check it · 10 Order of work · 11 Deferred · 12 Risks · 13 Open questions · 14 Alternatives · 15 Differences from the draft · 16 The other group's architecture slide

## 1. Goal

Raise the pass rate on websites the agent has never seen. Cost matters less: doubling the pass rate multiplies the score by 2.1–2.3, halving the cost by 1.07–1.15 (`docs/deprecated/improvement-plan.md` section 2).

Rules for every item in this spec:

- **Generic.** Nothing may name a website, page, entity or field. Test: would it help Keep or Ctrip as much as BookStack?
- **Simple.** Each choice has one plain reason that fits on a slide.
- **Measured.** One small batch per paid run, compared by passed tests, cost and runtime.
- **Paid runs need a yes first.** That covers local runs that call the model and every ARC-Bench run.

Success for the first batch is defined in section 9.

## 2. What is causing the failures

Each of our three runs failed for a different reason.

| Run | Result | Cause | How sure |
|---|---|---|---|
| Baseline, full BookStack | 4/35 | One platform 503 lost one requirement; four stages then crashed | Confirmed from the log |
| First try, lite | 2/12 | Tests failed about 2 s after creating their book, which fits the second "Books" link | Likely |
| Second try, lite | 2/12 | Each test creates its book, then waits about 10 s for something that is not there | Narrowed down, not explained (section 2.1) |

### 2.1 What the two graded lite runs show

A run's download contains the app's database as the grader left it (`backend/data/app.db`) and the runner's event log with times. Read on 2026-11-11:

| | First try | Second try |
|---|---|---|
| Books the grader created through the UI | 10 of 10 | 10 of 10 |
| Time from one test's book to the next test's book | about 2 s (one test: 12 s) | about 11 s |
| Books edited or deleted, pages created by the grader | none | none |
| Length of the grader's test phase | 34 s | 113 s |
| Our own checks during the run | 7 of 8 requirements | every stage green, 8 of 8 |
| Our grader-style tests, run locally | 3/12 | 9/12 |
| Real grader | 2/12 | 2/12 |

What follows from this:

- **Creating a book works for the grader in both apps.** Every test that needs a book got one. Each test then fails at its next step.
- **The failure changed between the runs.** In the first try it was immediate, which is how a lookup that finds two elements fails. In the second try each test waits about 10 s, which is how a lookup that finds nothing fails. The second link is gone; something else is missing.
- **Our local grader-style tests are not a stand-in for the grader.** They pass 9 of 12 on an app the grader gives 2 of 12. One known difference: where a requirement gives no role, our tests accept a button or a link, while the real helpers in `input/tests/helpers.ts` look up one role.
- **The grader's names look like this:** `Book 5.1 [811eab91d800439c-w0-REQ-2-1-Show-a-uniquely-identified-item]`.
- **Ruled out on the second-try app, locally:** long names with brackets and punctuation, three kinds of faked browser clock, the heading level.
- **One defect is known.** The page editor's content field is named "Page content". The requirement names it by its placeholder, "Write your page content here...". The wrong name is already in the design file, the code follows it, and our own test used it too. This fails the 3 page tests locally.
- **Test data ships in the app.** The seed files contain names from the scenarios ("Book 6.3.1", "Page 6.3.1"), although the scenarios say this data is created through the UI. It did not collide here because the grader adds a suffix.

What the grader looks for in the 10 s after a book is saved is unknown. Section 10 puts finding it first.

### 2.2 What sits underneath

1. **Most tests start from one shared flow.** In the lite YAML, 7 of 8 requirements need the "create book" flow: REQ-2.3 itself and six that depend on it. 10 of 12 scenarios start from a book created through the UI. Every site has such a flow (log in, search, create).
2. **The agent builds in file order.** No code reads the YAML's `dependencies` field, although stage 01 saves it in `requirements.json`. REQ-2.1 and REQ-2.2 are built and tested before the create flow exists.
3. **Nothing is shared in the generated code.** In the first-try app the header exists in 10 files (9 page files and the app file); each page file was written by its own model task. The design had navigation on only 2 of 9 pages, although REQ-1.1 says "Books" stays available everywhere.
4. **Our own checks agree with our own design, not with the requirement.** The second try reported every stage green and 8 of 8 acceptance tests, against 2 of 12 from the grader. The test writer sees the design and the test IDs, so a wrong name in the design passes all the way through. Stage 10 was 49% of the first-try run's cost; its acceptance phase alone was 20%.
5. **Rules in prompts have a mixed record.** The second try's rule and check removed the second "Books" link. The upstream prompt rule about field names did not prevent the "Page content" label, in either run.
6. **Screenshots add controls no requirement asks for.** Both lite apps have "Shelves" and "Login" links in the header. Each costs tokens and can collide with a name the grader looks up.

Cost shares, recomputed from the first-try lite log at list prices (total ¥2.67; the platform billed ¥5.34):

| Stages | Calls | Share of cost |
|---|---|---|
| Design: 02, 03, 05, 07, 09 | 45 | 21% |
| Build: 04, 06, 08 | 102 | 28% |
| Stage 10 (frontend logic 29%, acceptance 20%) | 100 | 49% |
| Stage 01 (images) | 7 | 2% |

## 3. Decisions on the eight draft features

You said to follow my recommendation on all eight.

| # | Draft feature | Decision | Reason |
|---|---|---|---|
| 1 | Data plan: one call writes tables, read/write records and the API list | **Keep, narrowed** to tables and the API list | Read/write records grow with the number of steps; moving them to the group workers keeps the call small on large sites |
| 2 | UI plan: pages, routes, one shared header, naming table | **Keep, with a change:** the header is also built once in code (section 5.6) | The naming table fixes names where they went wrong (the design); the header was duplicated while writing code |
| 3 | Workers per top-level group instead of per requirement | **Keep,** run in order | Related requirements (create form, edit form) are designed together; fewer calls |
| 4 | Stronger model (`deepseek-v4-pro`) for the planner | **Defer** to its own run | Unverified name and price; changing the model and the architecture in one run hides which one helped |
| 5 | API workers in parallel | **Defer** | Saves time only; every proposal makes a git commit in the output folder, so parallel workers would collide on git's lock |
| 6 | Contract check before the build stages | **Keep,** with one fix and three added checks (section 5.5) | Costs no tokens and turns later crashes into repair messages |
| 7 | Fallback ladder with six cases | **Keep, simplified to two levels** (section 6) | Six cases that mix partial plan output with classic stages can only be tested with fake models |
| 8 | Limits: 3 attempts, small outputs, chunks of 8 requirements | **Keep,** plus a hard output cap of 32,000 tokens per plan call | All 22 design proposals in the local run passed on the first try; long answers were lost at about 540 s in Fengxing's run |

## 4. My additions

| # | Addition | Tokens | Expected effect on pass rate | Status |
|---|---|---|---|---|
| A1 | Look at the second-try app before building anything | none | Done; result in section 2.1 | **done** |
| A2 | Wait out platform errors in the model client: retry 5xx, timeouts, lost connections and 429 after 15, 30, 60 and 120 s | none (failed requests are not billed) | Protects the whole run. The baseline lost 31 of 35 tests to one 503, and each logged run had at least one | **approved** |
| A3 | One header in code, checked on every page (sections 5.6 and 5.7) | a few more repair rounds in stage 08 | Lower than first written: the second try already removed the second link by other means. Still the general fix for copied headers | part of decision 2 |
| A4 | Links, buttons and fields come from the requirement text, with the requirement's names; screenshots decide layout only (section 5.2) | lower: fewer elements to design and build | Aimed at the one known defect (the "Page content" label, 3 of 12 lite tests) and at stray header links | **approved** |
| A5 | Build in dependency order (section 5.8) | none | Small alone | **deferred** until the first lite run is read |
| A6 | Generated tests may not write to the database or look up named controls by test ID | more repair rounds in stage 10 | Replaced by A8 | **dropped** |
| A7 | After every graded run, read the database and event times from the download (section 9) | none | Tells us how far each test got, which the run page does not | **approved** |
| A8 | Independent verifier: the acceptance tests are written from the requirement text alone (section 16) | replaces the acceptance phase, 20% of a run; the repair loop needs a cap | Makes our checks able to disagree with our own design | **deferred** until we know what the grader checks |

On A5 and A6: you proposed to defer both because they make stage 10 more expensive. I agree. A5 costs nothing but does little alone. A6 is dropped in favour of A8, which does the same job by giving the test writer less to look at instead of adding rules, and A8 waits too. The second try is the reason to wait: we built grader-style checks on our own assumptions, and they passed where the grader failed.

## 5. The design

### 5.1 Flow

```
00 init → 01 requirements + images → PLAN → 04 database → 06 backend → 08 UI → 10 frontend logic + acceptance

PLAN:
  P1  data plan (whole app, 1 call)          tables, API list
  P2  UI plan (whole app, 1 call)            pages, routes, shared header, naming table
  D   data workers, one per group, in order  read/write records, API details
  U   UI workers, one per group, in order    page elements
  T   trigger workers, one per group, in order   what each click does
  A   assemble, contract check, write the five design files
```

A group is one top-level requirement (REQ-1, REQ-2, …). A group with more than 8 leaf requirements is split into chunks of at most 8.

Calls on lite (3 groups): 2 + 3 × 3 = 11, against 45 today. Full BookStack (9 groups): about 29.

The plan stage writes the same five files in the same formats as the classic stages 02, 03, 05, 07 and 09: `db_schema.json`, `db_obligations.json`, `backend_apis.json`, `ui_design.json`, `frontend_triggers.json`. They are written only after the contract check passes.

Every plan call goes through the existing `propose_json` loop, so a rejected answer is sent back with the list of problems. Each call gets at most 3 attempts. All plan calls use the same model as today (`deepseek-flash`), through a `PLANNER_MODEL` constant so a later run can change it.

### 5.2 P1 and P2: the two whole-app calls

**P1, data plan.**
- Reads: every leaf requirement with its steps; the root and folder descriptions as global rules (clock, timezone, seeded accounts).
- Writes: all tables with their fields, in the existing schema format; the API list (ID, description, name, method, path).
- Accepted when: the schema checks pass and no two APIs share a method and path.

**P2, UI plan.**
- Reads: the requirements, the image descriptions from stage 01, the API list from P1.
- Writes:
  - pages: ID, name, route, images, owning group, and whether the page shows the shared header;
  - the shared header and navigation, designed once, in the existing element format;
  - the naming table: every control the requirement text names, with its role and the pages it appears on. A field the requirement names by its placeholder is listed under that placeholder.
- Rule for the model (A4): links, buttons and fields come from the requirement text and keep the requirement's names. Screenshots decide arrangement and style only.
- Accepted when: routes are unique, image IDs exist, every leaf requirement is on at least one page, and no page has two controls with the same role and name.

After P2 the compiler copies the header elements into every page that shows the header, with IDs built from the page ID, and marks them as header elements. No model call is involved. Every page design is then complete, which the classic design was not.

### 5.3 The group workers

Workers of one kind run in group order, and each sees what the earlier groups produced, because a later group can add a control to an earlier group's page.

| Worker | Writes for its group | May not change |
|---|---|---|
| D, data | Read/write records per requirement and per step; the fields each requirement relates to; request, response and conditions for the APIs its requirements use; which APIs each requirement uses | Tables; the method, path and name of a planned API. It may replace an API an earlier group filled in only if every earlier requirement stays covered (a requirement can need an API that a later group also uses; the classic stage 05 works the same way) |
| U, UI | Page elements for the group's requirements, in the stage 07 format | Routes; header elements; the naming table |
| T, triggers | Triggers for the group's requirements, in the stage 09 format | APIs; UI elements |

The prompts reuse the text of the classic stages 03, 05, 07 and 09, so the output rules stay the same. Each worker's answer is accepted by the matching part of the contract check.

### 5.4 Limits

| Limit | Value | Basis |
|---|---|---|
| Attempts per plan call | 3 | All 22 design proposals in the local run passed on the first try |
| Hard output cap per plan call, reasoning included | 32,000 tokens | The design stages produced about 100 tokens per second on lite, so 32,000 tokens take about 5.5 minutes; requests were lost at about 9 minutes in Fengxing's run |
| Target size of an answer | under about 12,000 tokens | Largest single answer in the lite run: 17,606 tokens |
| Leaf requirements per worker call | at most 8 | Keeps the largest lite group (5 leaves, about 3,100 tokens of JSON) well inside the target |

The cap and the target are estimates from one lite log. The plan-stage run in section 10 checks them on real output.

### 5.5 Contract check

`docs/2-arcfable/prototype/contract_check.py` moves into the agent with its 20 tests. It checks the five files against everything the build stages read, lists every problem in plain words, and never stops at the first one.

Checked on the arcfable base:
- the real first-try lite design passes;
- 19 of the 20 tests pass.

One fix: a missing read/write record for a leaf makes the check itself crash (`KeyError: 'REQ-3.1'`), because the upstream loader raises where the `-david` loader did not. The check must report the missing record instead.

Three added checks:
1. Every naming-table entry has exactly one matching element, with exactly that name, on each page it lists. This is the check that rejects a "Page content" label on a field the requirement names by its placeholder.
2. Every link or button with a fixed name is in the naming table, so no control escapes the one-per-page rule.
3. Every page that shows the header contains the header elements.

What this check does not do: it compares the design with the naming table, and the planner writes both from the requirement text. If the planner misreads a name, the check agrees with it. Only a verifier that reads the requirement separately (A8) or the grader can catch that.

### 5.6 One header in code

A small change to stage 08, with no extra model call:

- The first page task creates one layout component (header and navigation) and renders it once in the app, around whichever page is shown. It takes the page ID so the existing test IDs still work.
- Page tasks are told that elements marked as header elements are rendered by the layout component, and page files must not render them.
- The layout file is added to the files every page task can read.

This is still an instruction to the model. The guarantee comes from the check in 5.7, which covers every page because every page's design contains the header.

### 5.7 Strict name check in the stage 08 tests

The stage 08 page tests are generated code and today look only for test IDs. For every element with a fixed name and a role the grader uses (link, button, heading, textbox, combobox, checkbox), the generated test also asserts that a lookup by role and exact name finds exactly one element when the element is visible.

- A second "Books" link fails this check. So does a field whose label replaces the name in the design.
- The checks are generated from the design; failures go to the existing stage 08 repair loop.
- Elements with names filled in at runtime, such as `{item name}`, keep only the test-ID check.

This check makes the built page match the design. It cannot fix a design that has the wrong name; that is the job of 5.5.

### 5.8 Dependency order (deferred, A5)

The requirement tree sorts leaf requirements so that a requirement comes after the ones its `dependencies` field names. Ties keep file order. A dependency on a folder means all of its leaves. An unknown ID is ignored, and requirements in a cycle keep file order. Every stage loops over the same list, so one change covers all of them, including group order in the plan.

### 5.9 Platform errors (A2, approved)

In the text and vision model clients: when a request fails with HTTP 5xx, a timeout, a lost connection or 429, wait 15, 30, 60 and 120 s, then give up. Errors that are ours, such as HTTP 400, are not retried. One exception: a plan call that fails twice with a size or timeout error goes straight to section 6, because the same oversized request would fail again.

## 6. When something fails

Two levels.

**Level 1, a worker call fails after 3 attempts.** Run the same worker again with one leaf requirement per call. A leaf that still fails gets empty but valid records in all five files. It loses its own tests and nothing else crashes. This is one code path with a different chunk size, not a second pipeline.

**Level 2, the plan cannot be completed.** That means P1 or P2 fails after 3 attempts, or the final contract check still reports problems that emptying single requirements does not remove. The plan output is discarded and the classic stages 02, 03, 05, 07 and 09 run in full. Because the five files are written only after the check passes, the classic stages start clean.

Switch: environment variable `ARC_DESIGN`, with `arcfable` as the default and `classic` for today's pipeline. ARC-Bench does not let us set variables, so a comparison run needs a second ZIP with the default changed.

On the classic path the header and naming features of 5.5 to 5.7 are absent, and the upstream weaknesses of section 7 apply.

## 7. What does not change

- Stage 01 (images), stage 04 (database) and stage 06 (backend) are untouched.
- Stage 08 changes only as in 5.6 and 5.7. Stage 10 is untouched.
- The five file formats.
- Entry point, exit code 0, output layout, and reading the endpoint and key from the environment.

Known upstream weaknesses this spec leaves alone, because none of them occurred in our three runs:
- one missing image file stops stage 01;
- one table that stage 04 fails to build stops all of stage 06;
- stage 10 crashes on a requirement missing from the triggers file. On the ArcFable path the assembler guarantees an entry for every requirement, so this can only happen on the classic path.

## 8. Cost and pass rate: what to expect

**Cost.** The design stages are 21% of a lite run, about ¥0.57 at list prices. The plan stage should cost about half of that, which saves roughly 10% of the run. The strict name check adds repair rounds in stage 08 (14% of the run). The net effect should be near zero, within about ±10%. A 10% cost change moves the score by 1–2%.

**Pass rate.** There is no honest number, and the evidence is weaker than when this spec was first written.
- The second link, which 5.6 and 5.7 aim at, was already gone in the second try, and the grader's result did not move.
- The one known defect, the field name, is addressed by 5.2 and 5.5. It affects 3 of 12 lite tests, and those tests currently fail earlier, at the unknown step.
- Until we know what the grader looks for after a book is saved, a first run of this design could well come back at 2 of 12 again.

So the plan stage is a sound base and a likely cost saving, but it is not yet a pass-rate fix. Finding the unknown step comes first.

## 9. How we check it

**Free, no model calls:**
- The unit suite. Baseline on the arcfable base: 153 tests, 77 pass, 75 old failures and errors, 1 skipped. Compare test by test, not by totals.
- The contract tests, plus fake-model tests for the plan stage: answers cut from the real lite design files are replayed through the assembler and must reproduce files that pass the contract check.
- Fake-model tests for both failure levels and for the platform-error retry.
- The contract check on the second-try design, given a naming entry for the field the requirement names by its placeholder: it must report the "Page content" label.
- The strict name check, run against the first-try lite app. It must fail on the pages with two "Books" links.
- After every graded run (A7): open `backend/data/app.db` and `.arc/runner-events.jsonl` from the download. The rows show which steps each test completed, and the times show whether a test failed at once or after a wait.

**Paid, each needs a yes:**
1. Plan stage alone on the lite input, about ¥0.3. Check: the contract passes, at most 11 calls, no answer near the cap, the header is on every page, and the content field is listed under its placeholder.
2. One ARC-Bench lite run, read with A7.
3. One local run on `input/`, a different website that comes with real test files in `input/tests/`. This is the check that we did not tune to BookStack.

The local grader-style tests in `docs/test-inputs/bookstack-lite/grader-style-tests/` stay useful for catching regressions, but a pass there does not predict the grader (section 2.1).

**Result of the first lite run, read as:**

| ARC-Bench lite | Meaning | Next |
|---|---|---|
| 6/12 or more | The tests get past the step after book creation | Paid check 3, then the deferred items |
| 3 to 5 | Partly | Read the database and times, fix the cause, rerun |
| 2 or fewer | The unknown step is still there | No more code until it is found |

These thresholds are my judgment. One lite test is 8.3 points and we have no measure of run-to-run noise.

Every run goes into the results log in `docs/deprecated/improvement-plan.md` section 9, and each change into `docs/2-arcfable/arcfable-changes.md` (what, where, reason, evidence).

## 10. Order of work

| Step | What | Cost |
|---|---|---|
| 0 | Look at the second-try app | done |
| 1 | Find what the grader looks for after a book is saved. **On hold (2026-11-11).** (a) The run page: checked, only the build log is available. (b) Asking another group: not available for now. (c) An ordinary request log in the app template, so the next run's log shows the last request each test made: **not to be built until the TA has said it is allowed** | (c) free to build, visible in the next paid run |
| 2 | Contract check into the agent, with the fix and the added checks; platform-error retry (A2) | free |
| 3 | Plan stage (P1, P2, workers, assembler, both failure levels, the switch) with fake-model tests | free |
| 4 | Plan stage alone on the lite input | about ¥0.3, ask first |
| 5 | Stage 08: one header in code and the strict name check | free |
| 6 | First lite run on ARC-Bench, read with A7 | about ¥5, ask first |
| 7 | Local run on `input/` with `input/tests/` | a few yuan, ask first |
| 8 | Deferred items, one per run: dependency order (A5), independent verifier (A8), planner model | about ¥5 each, ask first |

Steps 2, 3 and 5 can start while step 1 is open. Step 6 should wait for an answer from step 1, or be accepted as a bet.

About 1(c): a request log is something any web server has, and it names no website. It does record what the hidden tests do, so the TA is asked first (decided 2026-11-11), and nothing is built before the answer. Whatever we learn may only become general rules, never BookStack-specific ones.

The graded midterm is on 11/19.

## 11. Deferred

| Item | Why not now |
|---|---|
| Dependency order (A5) | Does little alone; decided 2026-11-11 |
| Independent verifier (A8) | We first need to know what the grader checks; a verifier built on a wrong guess repeats the second try |
| Stronger planner model | Decision 4 |
| Parallel workers | Decision 5 |
| No seed data for things the scenarios create through the UI | Did not cause a failure here, because the grader adds a suffix to its names |
| A release check that always ships an app that starts | No run has failed to start |
| Cutting stage 10's cost (49% of a run) | Do it after its tests can disagree with our design (A8); cheaper wrong checks help nobody |
| The three upstream weaknesses in section 7 | No occurrence yet |
| A few-call generator that replaces the whole pipeline | A rewrite eight days before the midterm |

## 12. Risks

| Risk | What we do about it |
|---|---|
| The step the grader fails on is of a kind this spec does not address | Step 1 in section 10, before any paid run |
| The planner misreads a name and the contract check agrees with it | Known limit of 5.5; A8 is the answer, deferred |
| The planner misses a control or a page on an unfamiliar site | The contract check lists the gaps for repair; level 2 falls back to the classic stages |
| P1 or P2 is too large on the biggest sites (Ctrip and 12306 are roughly four times BookStack) | The output cap, then level 2. If it happens in practice, split P1 by group as its own change |
| The model still writes a header into a page file | The strict name check fails that page and the repair loop gets the exact message |
| The strict name check costs many repair rounds | Compare stage 08 calls and cost with the first-try run (22 calls, 14%) |
| A site needs pages without the header | Each page says whether it shows the header |
| Parts of the classic prompt text do not fit a per-group call | The fake-model tests replay real lite answers per group before any paid call |
| We tune to BookStack without noticing | The run on `input/`, and the "generic" rule in section 1 |

## 13. Open questions

1. For the TA: may the generated app keep a request log (step 1c)? And is there any way to see which tests failed, beyond the totals?
2. Answered 2026-11-11: the run page offers only the build log. A4 and A7 are approved.
3. Answered 2026-11-11: the spec is approved, and building starts before the TA has replied. Step 1(c) stays unbuilt until then.
4. Which models does the endpoint serve? A free request with our key answers it; needed only for the planner-model run.
5. Is there a time limit for the agent on ARC-Bench? Fengxing's run lasted 615 minutes, so none below that is known.

## 14. Alternatives considered

- **The draft as written (plan only, build stages untouched).** Fewer calls and a consistent design, but nothing checks the built pages.
- **This spec.** The same plan, a naming table that the design is checked against, one header in code, and a strict check on every built page.
- **A few-call generator.** The leader's ¥0.17 at 100% suggests something like it works. It is a rewrite with nothing reusable from our measurements, so it stays in section 11.

## 15. Differences from the draft

| Draft | This spec | Why |
|---|---|---|
| P1 writes tables, read/write records and the API list | P1 writes tables and the API list; the data workers write the records | Size on large sites |
| Planner on `deepseek-v4-pro` | Same model as today; the comparison is a later run | Unverified, and one change per run |
| API workers in parallel | In order | Git lock collisions; time only |
| Six fallback cases | Two levels | Simpler to build, test and explain |
| Build stages unchanged | Stage 08 gets one header in code and a strict name check | The header was duplicated while writing code |
| Naming table used for "one link per name" | Also used to check that every named control has exactly the requirement's name | The "Page content" label came from the design |
| Assumes first-try and second-try changes 1, 2, 7 and 8 | Assumes none; the retry is approved separately; the assembler guarantees complete files | The arcfable base does not contain them |
| Success: pass rate not lower, at most 11 design calls | Success: 6/12 or more on lite, plus a run on a second website | The goal is a higher pass rate on unseen sites |
| First step: record the second-try result | First step: find what the grader looks for after a book is saved | The result is known; the failing step is not |

## 16. The other group's architecture slide

Source: `docs/2-arcfable/other-groups-architecture-slide.jpg`, titled "A Promising Architecture to Explore". It is a proposal that combines two existing agents (ArcForge and LingCore), not a scored result.

Their flow: Global Planner → Workflow Planner → three workflows, each with a Page worker, a DB worker and an API worker → Integration Agent → Independent Verifier → verified application, with a feedback and repair loop from the verifier back to the Global Planner.

| Their part | Closest part here | Adopt or skip | Why |
|---|---|---|---|
| Global Planner | P1 and P2 | Already here | Same idea: shared decisions are made once |
| Workflow Planner (split the app into user workflows) | Groups by top-level requirement, later in dependency order (A5) | Adopt the idea later, through A5 | The tests follow user flows, so building along them makes sense. The YAML already gives the order for free |
| Page, DB and API worker per workflow | Our layers: database, then backend, then pages, each tested against the one before | Skip | Three workers that write code side by side must each guess the others' table and API names. Our order gives every layer something real to test against |
| Integration Agent | Contract check (5.5) and the strict name check (5.7) | Skip the agent, keep the checks | Their agent repairs mismatches that separate workers create. We avoid most of them by fixing shared names in the plan, and we check with code, which costs no tokens |
| Independent Verifier | Stage 10's acceptance phase, which is independent in name only | **Adopt, deferred (A8)** | The most useful idea on the slide; see below |
| Repair loop back to the Global Planner | Repair loops inside stages 06, 08 and 10 | Skip | Replanning reruns everything after it. A failing check should go to the smallest file that can fix it |

**What "independent" has to mean for us.** In the second try the design named a field "Page content", the code followed the design, and the acceptance test looked the field up by that name. Every check passed, and the grader, which only knows the requirement, could not find the field. Our verifier agrees with our design because it reads the design. An independent verifier gets the requirement text and the running app and nothing else: no design file, no source code, no test IDs. Then it cannot repeat the design's mistakes.

Two limits to keep in mind:
- **It is still not the grader.** Our hand-written grader-style tests are independent in exactly this sense, and they pass 9 of 12 where the grader passes 2. A verifier guesses wherever the requirement is ambiguous, for example whether "Edit" is a button or a link.
- **A wrong test costs money.** If the verifier's guess is wrong, the repair loop tries to "fix" a correct app. The loop needs a cap and a rule for when the test, not the app, is changed.

This is why A8 waits until step 1 in section 10 has an answer.
