# Test inputs and grader-style suites

Playwright suites written the way the ARC-Bench grader writes its tests, so that a local result predicts the graded one. They are the yardstick for every agent change: a change counts only when these numbers move.

## Folders

| Folder | Requirements | Suite | Calibrated against |
|---|---|---|---|
| `bookstack-lite/` | `requirements/` (here) | 12 of 12 scenarios | earlier lite runs (did not predict the grader; see key-insights section 3) |
| `bookstack/` | `../3-arcflash/benchmark-runs/arcflash-bookstack-2026-11-13/requirements/` | 35 of 35 | graded 29/35 → **local 29/35, the same 6 failures** |
| `prestashop/` | `../3-arcflash/benchmark-runs/arcflash-prestashop-2026-11-13/requirements/` | 21 of 86, every group | graded 0/86 → **local 0/21** |
| `ctrip/` | `../3-arcflash/benchmark-runs/arcflash-ctrip-2026-11-13/requirements/` | 18 of 152, weighted to shared steps | graded 81/152 with the account-menu block failing → **local 8/18, the menu block fails, the tests the grader passed pass** |
| `12306/` | `../5-arcflash-v4/builds-2026-11-14/12306/requirements/` | 13 of 142, weighted to sign-in, passengers, booking, payment | v2 graded 108 → **local 12/13**; v4 graded 65 (no order, no passenger) → **local 4/13**, the passenger and booking block fails |
| `holdout-clinic/` | `requirements/` (here; written 2026-11-14, no screenshots) | 16 of 28 scenarios, written before any agent run | **held out**: a kind of app none of the six sites is; never used to tune the agent, only recorded (`../6-arclaser/rule-audit.md` section 6) |
| `stackoverflow/` | `../5-arcflash-v4/builds-2026-11-14/stackoverflow/requirements/` | 14 of 67, weighted to sign-in and the question, answer and comment flows | v2 graded 50 → **local 12/14**; v4 graded 22 (no UI-created question) → **local 4/14**, every create flow fails |

Calibration notes (2026-11-15): **the Ctrip suite looked up the account menu's entries as "button or link" and passed a build the grader failed on that block** (ArcLaser: Orders and Personal center as buttons, ~50 grader tests 10.9 s apart; v4 with links passed). The entries are links now: v4 build 15/18, ArcLaser build 7/18 (was 14/18). Details: `../7-arclaser-v2/README.md` section 2.2.

Calibration notes (2026-11-14):
- **PrestaShop runs optimistic:** the graded v3 build scores 11/21 locally (52%) but 20/86 (23%) on ARC-Bench. The suite ranks versions correctly; do not read it as a graded pass rate.
- **The agent's own Stack Overflow tests are far too strict:** v2 shipped at 10/66 on them and scored 50/67 on the grader, so the repair rounds chased failures the grader does not have.
- **"From X" is scoped too (2026-11-16):** the graded ArcLaser v3 PrestaShop build drew the account links after the "Account overview" region and the grader timed out on 29 of 31 signed-in tests (41/86). The PrestaShop suite now looks the account links up inside "Account overview": v3 graded build 16/21 (the three account flows fail after 10.4 s), v2 graded build (61/86) 20/21. Details: `../9-arczenith/README.md` section 2.2.
- **The grader scopes a lookup exactly when the requirement names the area (2026-11-14):** Stack Overflow's "Click Log in inside that form" is scoped (the suite looks inside the "Log in" region); PrestaShop's "click the Sign in submit button" is not, and the PrestaShop suite now looks up that button in the whole page. With that change the v4 PrestaShop build scores 17/21 (scoped: 20/21), and the graded v4 database shows one session for the whole test phase. Details: `../6-arclaser/evidence.md` section 6.

The full-site requirement folders stay inside the downloaded runs (56 MB for three sites); do not delete those run folders.

## Run a suite

From `requirement-compilation-structure-arcflash/`:

```bash
uv run python scripts/grade_local.py <built app folder> ../docs/test-inputs/<site>/grader-style-tests --port 3421
```

`grade_local.py` copies the app without its database, starts it with `deploy.sh`, and runs the suite with its own `playwright.config.ts` (1 worker, no retries, 10 s per step, like the grader).

## The conventions

`grader-style-helpers.ts` is the canonical copy; each suite holds an identical `helpers.ts` (`grade_local.py` copies only the suite folder). Each convention names its evidence in the file header: role and exact name; a control the spec names without a role is a button or a link; passwords by label; UI-created names as `Base [<run>-w<worker>-<test title>]`; about 10 s before a missing element fails; case-insensitive action names where the spec says so; a field named with hint text by placeholder (fitted to the BookStack evidence, see `../4-arcflash-update/evidence.md` C3).

Check the copies agree: `for d in docs/test-inputs/*/grader-style-tests; do [ -f $d/helpers.ts ] && diff -q docs/test-inputs/grader-style-helpers.ts $d/helpers.ts; done` (from the project root; no output means equal).

## Add a suite for another site

1. Download the graded run into `docs/3-arcflash/benchmark-runs/arcflash-<site>-<date>/` and read it: `python3 docs/tools/read_graded_run.py <folder> --counts` (database, test phase, worker map).
2. Find the shared steps behind blocks of failures (consecutive failures in the worker map, or sign-ins 10 to 11 s apart).
3. Write tests from the scenarios with the helpers, weighted toward those shared steps and one or more per requirement group. Use the seeded accounts and values from the scenarios' "Seed prerequisites" exactly.
4. Calibrate on the shipped app: the suite must fail what the grader failed and pass what it passed. Record the result in the table above.
