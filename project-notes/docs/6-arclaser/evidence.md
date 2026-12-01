# ArcFlash v4 on ARC-Bench: what passed, what failed, where the time went

Evidence for the ArcLaser plan (`arclaser-plan.md`). Every number comes from the downloaded runs in `../5-arcflash-v4/builds-2026-11-14/<site>/` (`.arc/run.json`, `.arc/stdout.log`, `.arc/calls/`, `.arc/harness/results.json`, `backend/data/app.db` read with `../tools/read_graded_run.py`). Scripts used: the scratch scripts are reproduced in the appendix so the numbers can be checked again.

Each claim is marked **confirmed** (seen in the logs or the database), **inferred** (fits the evidence, not proven) or **open** (needs Task 1 of the plan).

## 1. Result

Run of 2026-11-14 15:53, ZIP `arcflash-2026-11-14-v4.zip` (commit `f64e202`). **Score 71.51, 289/515 (56.1%), ¥10.24, 9.45M tokens, 604 min summed over the six sites.** Best score so far (v2: 68.44).

| Site | Leaves | v2 | v4 graded | v4 own tests (shipped version) | v4 time | v4 cost |
|---|---|---|---|---|---|---|
| BookStack | 24 | 29/35 | **35/35** | 34/35 | 68 min | ¥1.07 |
| Keep | 16 | 22/33 | **32/33** | 31/33 | 44 min | ¥0.74 |
| PrestaShop | 55 | 0/86 | **39/86** | 37/86 | 143 min | ¥1.70 |
| Ctrip | 97 | 81/152 | **96/152** | 111/152 | 119 min | ¥2.29 |
| 12306 | 93 | 108/142 | **65/142** | 69/142 | 101 min | ¥2.51 |
| Stack Overflow | 52 | 50/67 | **22/67** | 7/66 | 129 min | ¥1.94 |

- The pass count equals v2's (289 against 290). The score gain is the cost: (16.49 / 10.24)^0.1 = 1.05. (confirmed)
- Four sites gained 70 tests, two lost 71. (confirmed)
- **Pass rate falls with spec size**: the two small specs (16 and 24 leaves) are at 97 to 100%, the four large ones (52 to 97 leaves) at 33 to 63%. The large ones hold 447 of the 515 tests. (confirmed)
- **What the score needs.** Cost is far under budget (r = ¥10.24 ÷ (¥0.40 × 289) = 0.089). Halving the cost raises the score by 7% (to about 76.6). Ten more percentage points of pass rate at the same cost raise it by 20% (66.1% → about 85.6); 80% gives about 106. Pass rate first, then time (risk), then cost.

## 2. Where the time went

### 2.1 The endpoint, not the agent

| Run | Output tokens per second of call time | BookStack | 12306 | Stack Overflow |
|---|---|---|---|---|
| v2 (2026-11-13 09:15) | 190 to 250 | 54k tokens, 3.8 min | 254k, 39 min | 207k, 27 min |
| v4 (2026-11-14 15:53) | 11 to 17 | 91k, 68 min | 187k, 101 min | 181k, 129 min |

v4 wrote **fewer** output tokens than v2 on five of six sites. The time grew because the endpoint was about 15 times slower. (confirmed)

Screenshot notes are bound by latency, not length: 60 to 117 s per call for about 200 output tokens (2 to 4 tokens/s), 15 to 46 calls per site, 4 at a time. (confirmed)

### 2.2 The phases (minutes, from `stdout.log` time stamps)

| Site | Notes (until the plan starts) | Plan and plan-fix | Code | First check and repairs | Total |
|---|---|---|---|---|---|
| BookStack | 7.3 | 23.1 | 8.0 | 29.8 | 68.1 |
| Keep | 6.8 | 18.4 | 13.7 | 5.5 | 44.5 |
| PrestaShop | 7.5 | **55.1** | 22.2 | 58.2 | 143.0 |
| Ctrip | 14.8 | 24.9 | 11.9 | 67.7 | 119.2 |
| 12306 | 9.0 | 42.6 | 15.2 | 33.8 | 100.6 |
| Stack Overflow | 7.0 | 34.0 | 22.4 | 65.5 | 128.9 |
| Sum | 52 (9%) | 198 (33%) | 93 (15%) | 261 (43%) | 604 |

The notes, the plan and the first check sit on one line: nothing can start before the plan, and the plan waits for every screenshot note. (confirmed, `pipeline.py:_flow`)

### 2.3 Output tokens on the critical path

The endpoint's speed changes 30 times between runs, so time is measured here in **output tokens on the critical path** (the calls that run one after another): plan + plan-fix + the longer of (backend) and (first frontend module, then the longest other module) + repairs.

| Site | Plan | Plan-fix | Code | Repairs | Critical path | All output |
|---|---|---|---|---|---|---|
| BookStack | 8.7k | 8.7k | 12.0k | 40.3k | **69.7k** | 91k |
| Keep | 5.6k | 10.5k | 11.2k | 8.0k | **35.4k** | 52k |
| PrestaShop | 14.2k | 30.9k | 24.4k | 41.5k | **111.0k** | 153k |
| Ctrip | 16.9k | 38.0k | 24.6k | 72.0k | **151.4k** | 213k |
| 12306 | 15.4k | 34.5k | 24.7k | 51.3k | **125.9k** | 187k |
| Stack Overflow | 13.7k | 28.4k | 25.1k | 72.0k | **139.3k** | 181k |

Plan-fix and repairs are 60 to 75% of the critical path on the large sites. (confirmed)

### 2.4 Plan-fix calls: whole plans resent for small problems

- Each plan-fix call resends the **whole plan** (5k to 19k tokens) to fix a short list of problems. They took 102 min of the 604 (17%), all on the critical path. (confirmed)
- **Ctrip's and PrestaShop's plan-fix-2 answers are byte-identical to plan-fix-1** (19.0k and 15.5k tokens). PrestaShop's took 18.6 min and changed nothing. (confirmed)
- The problems are mostly mechanical or false (problem lists sent to plan-fix-1):
  - "control name ... is filled in at runtime" (Keep 16 of 31): code can move them to `shows`.
  - "button X appears twice" (12306 8 of 13): mostly per-row buttons (a "Cancel" per order row), which rule 5 itself allows.
  - "X repeats a layout control; header controls belong only in layout" (Keep 5, PrestaShop 4, Stack Overflow 5): a sign-in form's submit button legitimately has the header button's name; the grader scopes it (section 3.2). **False.**
  - "requirement REQ-x is on no page" (Ctrip 2, 12306 2) and "the requirements name X, but no page or layout control has it" (Ctrip 6, Stack Overflow 17, many of them runtime values such as `"<created question title>"` or `"Answer by Stack User"`): code can attach the first and ignore the runtime ones.
- Stack Overflow still had 22 problems after two fixes; the plan shipped with them. (confirmed)

### 2.5 Repairs: long answers that repeat themselves

Repair rounds in the v4 graded runs (SEARCH/REPLACE pairs; "no-op" = SEARCH equals REPLACE):

| Site, round | Segments (12k tokens each) | Pairs | No-op | Real, unique | END lines / headers |
|---|---|---|---|---|---|
| BookStack a1.1 | 3 | 111 | 96 | 15 | 99/101 |
| PrestaShop a1.2 | 3 | 103 | 84 | 19 | 103/106 |
| Ctrip a1.1 | 3 | 229 | 212 | 17 | 229/232 |
| Ctrip a1.2 | 3 | 45 | 9 | 36 | 483/485 |
| **12306 a1.1** | 3 | 257 | 237 | 20 | **0/259** |
| Stack Overflow a1.1 | 3 | 134 | 121 | 13 | 134/136 |
| **Stack Overflow a1.2** | 3 | 188 | 156 | 32 | **3/191** |
| rounds that stopped by themselves (8) | 1 | 3 to 47 | 0 to 25 | 3 to 35 | complete |

- Every round that hit the limit three times (36k tokens, 15 to 60 min on this endpoint) held **85 to 92% no-op pairs and 13 to 36 real changes**. (confirmed)
- **12306 a1.1 and Stack Overflow a1.2 were dropped whole**: the model wrote no END lines, so `blocks._blocks` discarded every block. 12306's round list skips r1 for this reason; Stack Overflow's second round applied nothing and then the time limit ended the run. (confirmed)
- A guard that **stops the answer after 8 no-op or repeated pairs in a row** would have kept 226 of 273 real changes (83%) with 34% of the answer text, across all 15 rounds. Stopping at the first repeat keeps far fewer, because no-ops are mixed in with real changes early. (confirmed by replay, appendix A.2)

### 2.6 One missing brace cost a 36k-token round

Stack Overflow's first version did not build: `main.jsx:1481: aria-label={displayName + " tag" className=...` (a missing `}`). The repair round that fixed it got the whole report and all files, wrote 36k tokens, and took 34 min. (confirmed)

## 3. What failed

### 3.1 Failures cluster on a few shared steps

Our own last check, failures grouped by the first failing lookup (`.arc/harness/results.json`):

| Site | Failed | Biggest clusters |
|---|---|---|
| Stack Overflow | 61 | `button "Log in"` 35, `button "Sign up"` 7 |
| PrestaShop | 53 | `navigation "Global navigation" → action "Men"` 20, `button "Sign in"` 18 |
| 12306 | 79 | `status` 21, `link "Information management"` 15, `link "Sign Out"` 13, `link "Ticket orders"` 11, `radiogroup "Gender"` 10 |
| Ctrip | 43 | `button "More services"` 9, `button "Add traveler"` 7, `button "Add invoice title"` 5 |

The top two clusters hold 37 to 72% of the failures (Stack Overflow 69%, PrestaShop 72%, 12306 46%, Ctrip 37%). The repair prompt already groups failures by first error line, but it shows every group and all files, and asks for everything at once. (confirmed)

### 3.2 A wrong test blinded the Stack Overflow repairs

- 35 of our Stack Overflow tests failed with `strict mode violation: getByRole('button', { name: 'Log in' }) resolved to 2 elements`: the header's "Log in" button and the form's submit button. PrestaShop: the same for "Sign in" (18 tests). (confirmed)
- v2's Stack Overflow app had the same two buttons and scored 50/67, so **the grader scopes this lookup** (the spec says "Click Log in inside that form"). Our test was wrong, not the app. (confirmed)
- With 35 tests stopped at sign-in, the check never reached what was really broken. In the grader's database, v4 created **no question through the UI** (all 11 rows are seeded); v2 created at least 22. The repair spent its rounds on a test bug. (confirmed)
- What breaks the question flow in v4 is **open** (Task 1).

### 3.3 12306: the main flow broke

- The grader created **no order and no passenger** in v4 (orders: 1 seeded row; passengers: 35 seeded rows). v2 created 11 orders. The grader's test phase took 857 s against 425 s in v2: many tests waited out the 10 s step limit. (confirmed)
- Our own tests show the same: everything from the order center to payment fails in a block (REQ-5.2 to REQ-9.2). (confirmed)
- **Plan:** the model put all 19 pages in one module "main"; v4's code split it in list order into 8/8/3, which put `booking` in `main` and `payment` in `main_2`, written by two separate calls. v2's plan grouped them by flow (`booking`: booking + payment) and scored 108. Stack Overflow, Ctrip, PrestaShop and BookStack plans were also one module split in list order. (confirmed for the split; **inferred** that the seam broke the flow, Task 1 checks it)
- A planned `link "Information management"` was rendered as a plain `<div>` (`pages/main_2.jsx:24`), so 15 tests failed there. The static role check did not catch it. (confirmed)

### 3.4 The others

- PrestaShop: 55 min of plan phase (two identical plan-fix answers), the first repair round gained 17 tests, the second lost 2, then the time limit (143 min). Clusters: the "Men" entry in the global navigation and the sign-in scope (section 3.2). (confirmed)
- Ctrip: 96 graded against 111 on our tests; clusters on controls that open forms ("Add traveler", "Add address", "Add invoice title") and the "More services" menu. (confirmed)
- Keep 32/33, BookStack 35/35: small specs, no plan problems left, short repairs. (confirmed)

## 4. Are we overfitting?

- **Yes, in the rules that came from one site.** "Header controls belong only in layout" came from BookStack's duplicate "Books" link (strict mode). On Keep, PrestaShop and Stack Overflow it flagged legitimate submit buttons as problems and cost plan-fix calls. "Appears twice" flags per-row buttons that rule 5 allows. (confirmed)
- **The real gap is scale, not website.** Small specs pass, large ones do not, whatever the site (section 1). A next generation that handles a 100-leaf spec as well as a 20-leaf one is the general fix.
- **The yardsticks are thin.** Calibrated grader-style suites exist only for BookStack, PrestaShop and Ctrip, the three sites the last two iterations were tuned on. Stack Overflow and 12306 have none, Keep has none, and nothing tests an app type outside the six.

## 5. Summary of causes

| # | Cause | Cost in tests or time | Kind |
|---|---|---|---|
| E1 | Repairs ask for everything at once; answers are 85 to 92% repetition | 15 to 60 min per round; a round lost twice when END lines were missing | general |
| E2 | Our tests do not scope a submit button that shares its name with a header control; repairs chase the test | Stack Overflow 42 of 61 failures, PrestaShop 18 of 53; blinded the Stack Overflow repairs | general |
| E3 | Plan-fix resends the whole plan for problems that are mechanical or false | 102 min, 17% of all runtime; two identical answers | general |
| E4 | List-order module split breaks flows across modules | 12306 booking and payment separated (inferred cause of 108 → 65) | general |
| E5 | The plan waits for every screenshot note | 7 to 15 min per site on a slow day | general |
| E6 | A build error gets a full repair round | 34 min for one brace | general |
| E7 | A planned link rendered as text is not caught | 15 of 12306's failures | general |
| E8 | Stack Overflow's question flow and 12306's booking flow: exact cause | 71 tests against v2 | found: E9 and E7 (section 6) |
| E9 | A control the requirement places inside a named area is rendered outside it | Stack Overflow create flows | general (new Task 6b) |

## 6. Findings of plan Task 1 (Stack Overflow and 12306 create flows)

Done 2026-11-14 (free: grader-style suites against the downloaded builds, no model call).

### 6.1 New suites and their calibration

| Suite | Tests | v2 build (graded) | v4 build (graded) |
|---|---|---|---|
| `test-inputs/stackoverflow/grader-style-tests/` | 14 | **12/14** (50/67) | **4/14** (22/67) |
| `test-inputs/12306/grader-style-tests/` | 13 | **12/13** (108/142) | **4/13** (65/142) |

Both suites rank v2 clearly above v4, and v4's failures sit in the create flows, as the graded databases show (no UI-created question on Stack Overflow, no order or passenger on 12306). (confirmed)

Conventions learned while calibrating (both recorded in the suite headers):
- A status message that the app shows and then navigates away from is not a reliable sign-in check; the suites wait for the signed-in control ("Sign Out", the profile button) instead.
- v2 rendered "Gender"(role=group) as a `radiogroup` and still created passengers on the grader, so the grader looks up the radio button inside the dialog, not inside the group.

### 6.2 What broke the Stack Overflow create flows (E8, part 1)

- **"Ask Question" was rendered outside the "Question feed" region.** The requirement says `"Question feed"(role=region) displays Ask Question`, and the scenarios say "Click Ask Question in Question feed". v4 put the button in a header row above the `<section aria-label="Question feed">`; v2 put it inside. A lookup scoped to the region finds nothing in v4, so every scenario that creates a question (publish, answer, comment, edit, delete, vote on own content) stops at its first step. In the graded database the seeded `question_creator` signed in about every 11 s, i.e. each test failed right after signing in. (confirmed)
- The plan had both controls but no way to say that one sits inside the other: `controls` is a flat list per page. (confirmed, `plan-1.json`)
- **General:** scenario steps that act inside a named area ("within Quick Guide", "in Question feed", "inside that form", "within the dialog") occur in 117 steps on five of the six sites (BookStack 1, Keep 3, PrestaShop 25, Ctrip 36, 12306 35, Stack Overflow 17). No ArcLaser task covered it: **new Task 6b**.
- Smaller v4 faults, site-specific: the empty-credentials message for Password was missing; banner search suggestions appeared only on the home page.

### 6.3 What broke the 12306 booking flow (E8, part 2)

- **Two planned links were rendered as plain text.** In the "Personal center menu", "Personal" and "Information management" are `<div>` group headings (`pages/main_2.jsx:16, 24`), not links. Every booking scenario first creates its passenger through "My 12306 → Information management → My Passengers", so all booking, confirmation, payment and order tests stop there: no passenger and no order in the graded database. Covered by **Task 11** (static check for a planned link rendered as text). (confirmed)
- The spec itself names the passenger link both "My Passengers" and "My passengers" (two requirements); v4 rendered the lower-case one in the menu. Site-specific; recorded, no change.
- "Login successful" was set and then replaced by a navigation, so it was never visible (v4 `pages/main.jsx:321`). An app bug our own tests should catch; no agent change.
- The list-order module split (E4) put `personal_center` in `main_2` and `passengers` in `main_3`; whether that caused the `<div>` headings cannot be shown. Task 8 still applies.

### 6.4 PrestaShop: the grader scopes only where the requirement scopes

- The PrestaShop sign-in scenario says "click the Sign in submit button" (no area). v4's sign-in page shows two "Sign in" buttons (Global navigation and the form).
- Suite variant (a), the submit button looked up in the whole page: **17/21**, all sign-in tests fail on `strict mode violation ... resolved to 2 elements`. Variant (b), looked up inside `main`: **20/21**. (confirmed)
- The graded v4 database holds **one session created in the whole test phase** and no address: the grader's sign-in failed almost every time. Variant (a) matches the grader; the suite now uses it. (confirmed)
- Stack Overflow's spec does say "Click Log in inside that form", and v2 with two "Log in" buttons scored 50/67 (section 3.2). So **the grader scopes a lookup exactly when the requirement names the area.** This corrects two premises of the plan: our tests must scope only where the requirement scopes (Task 6), and a page control that repeats a layout control's name is a real problem when the requirement does not scope it (Task 7 keeps it, as a note to the code writers instead of a plan-fix call).

### 6.5 Summary for the plan

| # | Cause | Sites | Task |
|---|---|---|---|
| E9 | A control the requirement places inside a named area is rendered outside it | Stack Overflow (create flows, about 30 graded tests); the scoped wording is on 5 of 6 sites | **6b (new)** |
| E7 | Planned links rendered as text block a whole flow | 12306 (passengers, then every booking) | 11 |
| E2' | The grader scopes only where the requirement says so; elsewhere a duplicate layout name breaks the lookup | PrestaShop (sign-in), Stack Overflow (scoped, passes) | 6 and 7, amended |

## Appendix: how the numbers were made

A.1 Phase table: the `[generation-agent.stdout]` lines of `.arc/stdout.log`. Critical path: `.arc/run.json` `calls`, grouped by `purpose`.

A.2 Repetition and guard replay (Python, run inside `../5-arcflash-v4/builds-2026-11-14/`): for each site, concatenate `calls/*-repair_aN.M*.response.txt` (skip `.fix`), find pairs with `<{7} SEARCH\n(.*?)\n={7}\n(.*?)\n>{7} REPLACE` (dot matches newlines), count a pair as bad when SEARCH equals REPLACE after `strip()` or the pair was seen before in the round; stop after N bad pairs in a row; count unique real pairs before the stop. N = 5: 78% of real pairs kept, 30% of text; N = 8: 83%, 34%; N = 12: 85%, 38%.

A.3 Clusters: `harness/results.json`, last result per test, ANSI codes removed, the first line starting with `waiting for` or `Locator:`, counted.

A.4 Grader database: `python3 docs/tools/read_graded_run.py docs/5-arcflash-v4/builds-2026-11-14/<site>`, compared with `docs/3-arcflash/benchmark-runs/arcflashv2-build1` (v2 12306) and `arcflashv2-build2` (v2 Stack Overflow).
