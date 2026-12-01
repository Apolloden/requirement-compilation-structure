# ArcLaser graded result and ArcLaser v2

Two parts: (1) what the graded ArcLaser run scored and why tests failed, with the evidence; (2) what ArcLaser v2 changes and what the paid lanes measured. Branch `arclaser-v2` in `requirement-compilation-structure-arcflash/` (package still `arcflash`). Graded builds: `../6-arclaser/builds-2026-11-15/` (evidence, do not edit): b1 12306, b2 PrestaShop, b3 BookStack, b4 Keep, b5 Ctrip, b6 Stack Overflow.

## 1. ArcLaser on ARC-Bench (2026-11-15 14:00, `arclaser-2026-11-15.zip`, commit `574f5b5`)

| Score | Test pass rate | Cost | Runtime (sum) | Tokens |
|---|---|---|---|---|
| **82.24 (best so far; v4 71.51)** | 61.4 % (316/515) | ¥6.76 | 478 min 45 s | 8.219 M |

| Site | Tests | Features | Score | Runtime | Cost | Own tests at ship | v4 tests |
|---|---|---|---|---|---|---|---|
| 12306 | 90/142 (63.4 %) | 57.0 % | 85.76 | 117 min 55 s | ¥1.75 | 47/142 | 65 |
| BookStack | 35/35 | 100 % | 135.93 | 37 min 52 s | ¥0.65 | 35/35 | 35 |
| Ctrip | 80/152 (52.6 %) | 42.3 % | 71.57 | 106 min 5 s | ¥1.48 | **129/152** | 96 |
| Keep | 33/33 | 100 % | 140.40 | 44 min 2 s | ¥0.44 | 33/33 | 32 |
| PrestaShop | 60/86 (69.8 %) | 56.4 % | 94.91 | 91 min 30 s | ¥1.11 | 47/86 | 39 |
| Stack Overflow | 18/67 (26.9 %) | 21.2 % | 31.80 | 81 min 21 s | ¥1.33 | 14/66 | 22 |

Leaderboard (ARC-Bench-practice, 2026-11-15): 1. 117.34 (96.7 %, ¥28.78), 2. 106.70 (87.8 %, ¥25.63), 3. 101.43 (80.2 %, ¥15.76), 4. 89.30 (67.6 %, ¥8.57), 5. 72.90 (63.7 %, ¥33.96). We spend about a quarter of the top two. With r = cost ÷ (¥0.40 × passed) ≈ 0.05, doubling the cost lowers the score by a factor of 2^0.1 = 1.07 only, so spending more is worth it whenever it buys tests.

Gains against v4: +27 tests (12306 +25, PrestaShop +21, Keep +1, Ctrip −16, Stack Overflow −4) and ¥3.48 less.

## 2. Why tests failed (evidence)

Method: run the calibrated grader-style suites on the graded builds (free), read the grader's database (`docs/tools/read_graded_run.py`), read `run.json` timelines and the call logs.

### 2.1 Stack Overflow: 18 of 24 seed accounts were never created (about 30 tests)
- The graded database holds 8 users (6 seeded, 2 signed up during the test phase) and **no** question, answer or comment created by the grader.
- The spec lists 24 accounts under "Seed prerequisites" (`question_creator@example.com`, `answer_submitter@example.com`, ...). `backend/app.js` contains 6 of them. Every scenario that signs in with one of the other 18 fails at sign-in ("No account found with this email" in our own repair reports).
- Cause: the plan wrote its own copy of the seed rows (11k characters), dropped 18 accounts, and the backend seeded only the plan's copy. v4's and every older Stack Overflow build had all 24, so this was a random omission, not a rule.
- A mechanical check (every email, username, mobile, number in the seed lines must appear literally in `backend/app.js`) flags exactly these 18 on the six graded builds and nothing else.
- Second cause, as in v4: "Ask Question" and "Newest" sat outside the "Question feed" region. The plan did not mark them `in` the feed this time, and the page rendered the area with a `<Region name=...>` component the static check could not see.

### 2.2 Ctrip: our tests said 129/152, the grader 80/152 (about 50 tests)
- The grader's sign-ins in the database are **10.9 s apart for 52 tests in a row** (orders, personal center, travelers, addresses, contacts, invoices, profile): each test signed in, then failed at its next step after the 10 s timeout. No traveler, address, contact or invoice title was created.
- The next step is "Click My account, inspect the menu, then activate Orders / Personal center". v4 rendered Orders and Personal center as `<Link>` and passed this block (96/152). ArcLaser rendered them as `<button>` with `navigate()`. Everything else on the path (Common information button, Travelers link) is identical.
- Cause: the plan typed them as buttons; ArcLaser's Task 16 rule then gave the Orders button a route but "kept the stated role", though the spec never stated one. Rule 2 of `rules.md` already says a control that opens a page is a link, but the code followed the plan.
- Why our own check missed it: our tests look up "button or link" (`action()`), so a button passed. The calibrated Ctrip suite did the same (14/18 on this build). **The suite is recalibrated:** the menu entries are links now.

### 2.3 12306: 68 minutes lost on a plan broken at a continuation seam
- Plan attempt 1 took 4,102 s and failed to parse: "Expecting ',' delimiter ... (char 49689)". The first retry piece is 49,688 characters long: the error is exactly at the seam where a cut stream was continued.
- Every seam in the run is damaged: the continuation either dropped characters (`"passport": "P202600` + `"passenger_type"`) or repeated a quote (`"in": "` + `"Filter"`). The continue prompt said "continue exactly where you stopped", and the model restarted mid-string.
- The passenger chain (7 of 13 suite tests; booking needs a passenger) fails on "My Passengers": the personal-center sidebar was written three times, by modules m3, m4 and m5, and the page reached through "Information management" has a sidebar without "My Passengers".

### 2.4 All sites: work stopped early
- Every site shipped well before the limits: 37 to 118 of 180 minutes. PrestaShop stopped at 91 min with 47/86 own tests, Ctrip at 106 min, Stack Overflow at 81 min.
- Three stops ended the work: (a) `GOOD_ENOUGH_PASS_RATIO = 0.5`: half the scenarios passing ended the attempt with no further repair; (b) two rounds without gain ended the loop, and each round aimed at the same top three failure groups (Stack Overflow rounds: 13, 14, 12, 14, then 14, 8, 11); (c) repairs only until 120 min.
- Repair rounds also regress hard (PrestaShop 47 → 17, Ctrip 129 → 45); they are undone, but they cost the round.
- The endpoint ran at 7 to 15 output tokens/s; one plan took 26 to 47 min per site.

## 3. ArcLaser v2 changes (commit `8991a64`)

| # | Change | Evidence | Where |
|---|---|---|---|
| 1 | The backend seeds from the spec's own "Seed prerequisites" lines (deduplicated, passed verbatim); the plan no longer copies seed rows (also shortens the plan on the critical path by 2 to 4k tokens) | 2.1 | `spec.py` `seed_lines`, `backend.md`, `plan.md`, `generate.py` |
| 2 | Static check: every seed email, username, mobile, number missing from `backend/app.js` is one issue; the repair prompt fixes it first | 2.1; exact on six builds | `check_static.seed_issues`, `repair.md` |
| 3 | A button with a route becomes a link unless the text writes `"Name"(role=button)`; the plan prompt asks for `to` on every control that opens a page; menu entries that open a page are links (rule 16) | 2.2; replay changes only Ctrip's Orders | `plan.settle_plan`, `plan.md`, `rules.md` |
| 4 | "X in Y" / "X within Y" in the text puts an action control inside area Y (same page or layout only; actions only) | 2.1 second cause | `plan.infer_areas` |
| 5 | The area check also sees a component that takes the area's name (`<Region name="Question feed">`) | 2.1 | `check_static._element_spans` |
| 6 | A navigation on pages of two or more modules is written once by the shell as an exported component (`plan.shared_navs`); modules render it | 2.3; only 12306's "Personal center menu" on six plans | `plan.settle_shared_navs`, `frontend_first.md`, `frontend_more.md` |
| 7 | A cut answer is continued from its last complete line (the partial line is dropped and written again whole) | 2.3 | `llm.complete_lines`, `CONTINUE_PROMPT` |
| 8 | A repair round without gain sets its failure groups aside; the next round aims at the next biggest groups | 2.4 (b) | `check.shown_groups`, `repair.py` |
| 9 | No stop at "good enough": an app above 50 % is not restarted but keeps being repaired | 2.4 (a) | `pipeline.py` |
| 10 | Limits: repairs until 180 min (was 120), rescue until 210, hard stop 220 (worst case about 266 min); 14 rounds (was 8); 3 rounds without gain in a row (was 2); cost cap ¥0.08 per scenario, at least ¥3 | 2.4 (c); runs of 370 and 615 min were accepted before | `config.py` |

Unit suite: 289 tests, green (8 new in `tests/test_arclaser_v2.py`).

Recalibrated Ctrip suite (`docs/test-inputs/ctrip/`, the account-menu entries are looked up as links): v4 graded build 15/18 (graded 96/152), ArcLaser graded build **7/18** (before: 14/18; graded 80/152), failing the whole menu block as the grader's trace shows. The suite now ranks the two builds as the grader did.

## 4. Paid lanes (2026-11-15 18:20 to 19:50, commit `8991a64`)

Outputs: `arclaser-v2-lanes-2026-11-15/` (project root): one folder per site, `<site>.log` (agent), `<site>-grade.log` (suite), `graded-b*-<site>.txt` (the same suite on the graded ArcLaser build). Four sites in parallel on the graded builds' own `requirements/`. Cost is the agent's own estimate; on ArcLaser it ran 1.3 to 2 times above the grader's bill (lanes 1 est. ¥2.07 to ¥2.59 per site, graded ¥1.11 to ¥1.75).

| Site | Suite v2 lane | Suite graded ArcLaser build | Suite ArcLaser lanes 1 | Own tests at ship: v2 lane / graded build | Cost est. | Minutes | Calls, output tokens |
|---|---|---|---|---|---|---|---|
| Stack Overflow | **13/14** | 6/14 | 14/14, 6/14 | **45/66** / 14/66 | ¥3.39 | 64 | 49, 135k |
| 12306 | **12/13** | 4/13 | 11/13 | **102/142** / 47/142 | ¥2.85 | 82 | 58, 135k |
| Ctrip | **17/18** | 7/18 | (old suite) | **140/152** / 129/152 | ¥3.21 | 77 | 82, 146k |
| PrestaShop | **21/21** | 20/21 | 20/21 | **70/86** / 47/86 | ¥2.80 | 69 | 56, 149k |

Every targeted cause is gone in the lane builds:
- Seeds: every seed value appears in `backend/app.js` (Stack Overflow 24/24, Ctrip 52/52, 12306 62/62, PrestaShop 19/19); the graded Stack Overflow build had 6 of 24 accounts.
- Ctrip: Orders and Personal center in the account menu are `<Link>`s.
- 12306: one `NavPersonalCenterMenu` exported by `shared.jsx`, rendered by the modules that show the sidebar (m1, m4); the passenger chain passes (the one suite failure left is selecting a booking passenger at the order step).
- Stack Overflow: Ask Question renders inside `<Region name="Question feed">`.
- Plans: one plan call per site, no seam damage, 9 to 12 min each (the graded run took 26 to 68 min; part of that gain is today's faster endpoint).

The remaining suite failures: 12306 "Select and configure booking passenger", Ctrip "Save recipient delivery address".

Why the lanes stopped at 64 to 82 min, not at 180: they used all 14 rounds of attempt 1, then the continued attempt (1c) ended after 3 rounds without gain. The endpoint ran at 27 to 44 output tokens/s (graded run: 7 to 15), so 14 rounds took about 70 min; at the graded run's speed the same work takes about 2.5 times as long, close to the 180-min limit. The limits stay as they are.

A measurement fault, fixed: the first Stack Overflow suite run gave 0/14 because a day-old server from an earlier session still listened on port 3451; it answered `/api/health` while `deploy.sh` was building, and the tests ran against that other app (no "Question feed" on any page). Rerun alone, twice: 13/14 both times. `scripts/grade_local.py` now refuses a port that is already in use.

## 5. Submission

`arclaser-v2-2026-11-15.zip` (project root, 49 files, agent code of commit `8991a64`; later commits `1de839f` and `0895718` change only the local scripts `grade_local.py` and `package.py`). Holds `main.py`, `requirements.txt`, `arcflash/`, no `.env`. Next: the user uploads it to ARC-Bench.
