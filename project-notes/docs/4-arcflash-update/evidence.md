# What went wrong in the first full ArcFlash run (ARC-Bench, 2026-11-13)

Evidence for `arcflash-update-plan.md`. Every claim below names the file or command it comes from. Hypotheses are marked as such.

## 1. The run

Archive `arcflash-2026-11-13-v2.zip` (commit `8e7bdf0`, agent code as `272c11b` plus the output-folder fix), all six websites, own API key.

| Website | Tests passed | Failed | Cost | Runtime | Tokens |
|---|---|---|---|---|---|
| 12306 | 108 / 142 (76.1%) | 34 | ¥3.47 | 38.8 min | 3.99 M |
| BookStack | 29 / 35 (82.9%) | 6 | ¥0.69 | 3.8 min | 0.42 M |
| Ctrip | 81 / 152 (53.3%) | 71 | ¥5.48 | 55.0 min | 4.86 M |
| Keep | 22 / 33 (66.7%) | 11 | ¥1.07 | 15.8 min | 0.51 M |
| PrestaShop | 0 / 86 (0%) | 86 | ¥2.94 | 23.8 min | 2.36 M |
| Stack Overflow | 50 / 67 (74.6%) | 17 | ¥2.84 | 27.4 min | 2.25 M |
| **Total** | **290 / 515 (56.3%)** | **225** | **¥16.49** | **164.5 min** | **14.37 M** |

**Score 68.44.** Per-site test counts are from `docs/key-insights.md` section 1; the pass counts follow from the shown rates.

**Old against new on the same site (BookStack, 35 tests):**

| Agent | Tests | Cost | Runtime | Score |
|---|---|---|---|---|
| Upstream pipeline (baseline, 2026-11-04) | 4 (11.4%) | ¥3.54 | 55 min | 9.75 |
| ArcFable (one planner plus workers) | 16 (45.7%) | ¥21.40 | 370 min | 35.91 |
| **ArcFlash** | **29 (82.9%)** | **¥0.69** | **3.8 min** | **109.82** |

ArcFlash is 30× cheaper and 100× faster than ArcFable on the same site and passes 13 more tests. The ArcFable BookStack run was not downloaded, so a per-test comparison is not possible.

## 2. How the evidence was read

Downloaded runs: `docs/3-arcflash/benchmark-runs/arcflash-{bookstack,ctrip,prestashop}-2026-11-13/`. 12306, Keep and Stack Overflow are not downloaded yet.

1. **The database sits in the WAL file.** `backend/data/app.db` is 4 KB; the rows are in `app.db-wal`. The old `read_graded_run.py` opened the file with `immutable=1`, which skips the WAL and shows empty tables. Fixed: it now copies `app.db`, `-wal` and `-shm` to a temporary folder and opens the copy.
2. **The worker index is a failure counter.** The grader runs one Playwright worker. Playwright replaces the worker after every failed test, and the grader's UI-created names carry the worker index: `Book 5.1 [6575336028d48661-w0-REQ-5-1-Show-a-uniquely-identified-item]`. So the last test seen in `w0` failed (or the one right after it, if that one left no rows). `read_graded_run.py` now prints this map.
3. **Gaps between rows tell a wait from a pass.** A step that finds nothing fails after about 10 s. Consecutive sign-ins exactly 10.9 s apart mean each of those tests failed right after signing in.
4. **Which writes did not happen.** A table that stays empty while dozens of tests should have written to it shows how far the tests got.
5. **Reproduce locally.** Each shipped app was started with `scripts/grade_local.py` and probed with grader-style Playwright tests; the root causes below were then confirmed by patching a copy of the shipped app (in a scratch folder, never in the run folder) and running the same tests again.

`python3 docs/tools/read_graded_run.py <run folder> [--counts]` does steps 1 to 3.

## 3. Root causes, largest first

### C1. PrestaShop 0/86: the global navigation landmark was a region (confirmed)

- **Database:** after 86 tests, `sessions`, `carts`, `cart_items`, `addresses` and `recently_viewed` are all empty (opening any product page writes a `recently_viewed` row). No test got past the homepage. The test phase took 944 s, 11 s per test: every test waited out one timeout.
- **Spec:** `"Global navigation"(role=navigation)`; every requirement repeats "Global navigation remains available across pages".
- **Plan:** correct (`{"role": "navigation", "name": "Global navigation"}` in `.arc/plan-1.json`).
- **Code:** `<section aria-label="Global navigation">` in `frontend/src/shared.jsx:105`, which is a region. The app has no `<nav>` at all.
- **Why the agent did that:** `arcflash/prompts/rules.md` rule 6 says "a named area ... is `<section aria-label>`" and no rule maps `role=navigation` to `<nav>`.
- **Why our own check missed it:** our test writer has `region` but no `navigation` helper (`arcflash/template/harness/tests/helpers.ts`), so it wrote `region(page, "Global navigation")`, the same wrong role as the code. Code and tests agreed with each other and both disagreed with the spec.
- **Confirmed:** the grader-style PrestaShop suite (21 tests) gives **0/21 on the shipped app**; with only `<section>` changed to `<nav>` it gives **11/21**.
- **Next layer (shown by the same suite):** Cart, Sign in and My account sit beside the `<nav>`, not in it, although the spec says "Activate Cart (link) in Global navigation" and "Sign in in Global navigation" (5 tests); cart rows named `"Hummingbird cart t-shirt"(role=row)` have no `aria-label`, so their name is all cell text joined (4 tests). The spec also names `"Minimum price"(role=spinbutton)` and `"Quantity"(role=spinbutton)`, but rule 3 and the static check forbid `type="number"`, the only native spinbutton.

### C2. Ctrip: the account menu closed on click, and its items had a role the grader does not look for (confirmed)

- **Database:** from 02:13:55 to 02:22:28, 48 sign-ins in a row are each 10.8 to 11.0 s apart: orders, personal center, travelers, addresses, contacts, invoices, profile and security tests. None of the create, delete or batch accounts left a single traveler, address, contact or invoice row. The same chain of steps follows every one of those sign-ins: "My account → Orders" or "My account → Personal center". Tests that reach their page another way (More services → vouchers, Flight status history) have 0.6 s gaps, so they passed.
- **Code:** `frontend/src/shared.jsx` opens the menu `onMouseEnter` and toggles it `onClick`. Playwright's `click()` moves the mouse first (opens the menu), then clicks (closes it). Probe: after `click()` on My account, 0 menu items exist.
- **Second fault:** the plan typed "Orders" and "Personal center" as `menuitem`; the spec gives them no role and says "Actions described only as controls may be buttons or links". A button-or-link lookup never finds a `menuitem`. (Log out is stated as `menuitem` in the spec, REQ-1.8, and stays one.)
- **Why our check did not fix it:** our tests did click My account and failed locally (local 68/152), but three repair rounds did not find the hover/click conflict from the failure text.
- **Confirmed:** the grader-style Ctrip suite (18 tests) gives **8/18 on the shipped app**, with every menu-chain test failing as in the database; with the click setting the menu open (not toggling it) and `role="menuitem"` removed from Orders and Personal center: **15/18**.
- **Also inferred, not yet confirmed by the database:** the homepage has no `searchbox` ("together with the searchbox", REQ-1.1); "Baggage carousel" is not a named region inside "Flight details" (REQ-7.2).

### C3. BookStack: no page could be saved by the grader (hypothesis, consistent with all evidence)

- **Database and worker map:** `pages` has 0 rows. The 6 failed tests are exactly the 6 that publish or draft a page first: 6.1-01, 6.1-02, 6.2-01, 6.4-01, 6.4-02, 9.1-01. Each waited about 11 s after its book was created.
- **Code:** the page body textarea has a visible label "Write your page content here..." and no `placeholder`. A role-and-name lookup finds it (our probe saves a page fine).
- **Hypothesis:** the grader locates this field by placeholder (`getByPlaceholder`), the only common lookup that fails on this markup. The name is placeholder wording, and the page tests failed on the grader in every lite run too, whatever we changed.
- **Calibration:** the BookStack grader-style suite locates that field by placeholder and gives **29/35 on the shipped app, with exactly the grader's 6 failures** at 10.4 s each. The placeholder choice was fitted to the evidence; the other 29 matching results are independent.
- **Fix that holds under any lookup:** every field gets both its label and `placeholder` set to the requirement's name.

### C4. Ctrip lost 7 minutes to a degenerate plan (confirmed, cost only)

Attempt 1's plan filled `app.notes` with the numbers 1 to 10000 and hit the 24,000-token limit three times (`run.json` calls `plan`, `plan-fix-1`, `plan-fix-2`, finish `length`). `llm.is_runaway` checks blank tails and repeated identical lines, so a counting sequence passes it. About 130,000 output tokens and 7 minutes were lost before the restart.

## 4. Where the points are

Score = pass% ÷ r^γ with r = cost ÷ (¥0.40 × passed). At ¥16.49, each extra passed test is worth about +0.26 points, and halving the cost alone is worth +4.9.

| Change | Tests | Score change |
|---|---|---|
| PrestaShop to 70% (C1 and its next layer) | +60 | +15.7 |
| Ctrip menu chain (C2) | about +40 | +10.5 |
| 12306, Stack Overflow, Keep (not analysed yet) | 62 failing | about +5 per 20 tests |
| BookStack pages (C3) | +6 | +1.6 |
| Halve all cost, same tests | 0 | +4.9 |
| C1 + C2 + C3 together (396 tests) | +106 | 68.44 → 96.4 |

Pass rate first. Cost is left alone until the pass rate moves.

## 5. The common pattern

All three causes are the same kind of mistake: **a role or lookup the spec states (or the grader evidently uses) that our prompts and test helpers had no words for.** Rule 6 had only `region`, the helpers had only `region`, no rule said how to build a menu, and no rule set placeholders. The tests and the code then agreed with each other. The fix is general (it names no site): a complete role table in the prompts, matching test helpers, and a static check that compares the spec's `"Name"(role=x)` pairs with the roles the JSX actually renders.

## 6. Local grader-style suites (built 2026-11-13)

`docs/test-inputs/{bookstack,prestashop,ctrip}/grader-style-tests/`, shared conventions in `docs/test-inputs/grader-style-helpers.ts`, run with `scripts/grade_local.py <app> <suite>` in the ArcFlash folder.

| Suite | Tests | Shipped app (graded) | Shipped app (local) | Patched copy (local) |
|---|---|---|---|---|
| BookStack | 35 (all) | 29/35 | **29/35, same 6** | not patched |
| PrestaShop | 21 of 86 | 0/86 | **0/21** | 11/21 with `<nav>` |
| Ctrip | 18 of 152 | 81/152 | **8/18**, all menu-chain tests fail | 15/18 with the menu fix |
