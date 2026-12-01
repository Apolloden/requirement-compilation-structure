---
name: arc-agent-iteration
description: The improvement loop for this project's ARC-Bench requirements-compilation agent (ArcFlash / ArcLaser, package `arcflash`). Use it whenever the user shares a new ARC-Bench result or leaderboard, downloads graded builds, asks why a site scored low, asks to "improve the agent", "make the next version", "fix what went wrong", run paid lanes, or prepare a ZIP to upload — even if they only paste screenshots of scores or say "here are the new builds". It covers recording the result, finding root causes from the grader's traces, choosing general fixes, verifying them for free and with paid lanes, and packaging.
---

# Improving the ARC-Bench agent, one graded run at a time

The agent turns `requirements.yaml` plus screenshots into a React + Express + SQLite app. ARC-Bench runs it on six sites (515 Playwright tests) and scores **pass rate ÷ r^γ** with r = cost ÷ (¥0.40 × passed tests). Pass rate dominates: doubling cost lowers the score only by ×1.07, doubling the pass rate raises it by ×2.1 or more. So a fix that buys tests is worth paying for; a fix that only saves money rarely is.

Every iteration so far that raised the score came from the same loop: **find the one shared step that blocks a whole block of grader tests, prove it with the grader's own traces, fix its cause with a general rule (preferably code, not a prompt), check the fix on all six recorded builds for free, then confirm with paid lanes.** The loop below is that, step by step.

## Before starting

Read these first; they are short and current, and they stop you from re-learning old lessons:
- `CLAUDE.md` (status, hard ARC-Bench constraints, working rules)
- `docs/README.md` (which folder is current) and `docs/key-insights.md` sections 2, 3, 5 (score, how the grader tests, failure patterns)
- The latest iteration folder `docs/<n>-<name>/` (its README or change log says what is true now)

The agent lives in `requirement-compilation-structure-arcflash/` (git; one branch per generation, e.g. `arclaser-v2`). It holds a local `.env` for paid runs: never read, print, commit or zip it.

## The loop

### 1. Record the graded result first
When the user shares scores (often as screenshots), write them down before any analysis, in a new folder `docs/<n+1>-<next name>/README.md`: total score, pass rate, cost, runtime, tokens; one row per site with tests, features, score, runtime, cost, the agent's **own** test result at ship time (from `.arc/stdout.log`), and the previous version's tests. Add the leaderboard and what it implies (how far the leaders' spending is from ours, given r^γ). Update `CLAUDE.md` status, `docs/README.md` and the results table in `docs/key-insights.md` section 6. The user uses these numbers in presentations, so they must be exact and dated.

### 2. Triage all sites for free
Graded builds are downloaded to `docs/<iteration>/builds-<date>/` (one folder per site, often named b1..b6; the site name is in `requirements/requirements.yaml`). Run, from the project root:

```bash
python3 .claude/skills/arc-agent-iteration/scripts/triage_builds.py docs/<iteration>/builds-<date>   # add --calls for every call
python3 docs/tools/read_graded_run.py <build folder> [--counts]     # what the grader left in the database
# calibrated grader-style suites on the graded build (no model calls), from the agent folder:
uv run python scripts/grade_local.py <build folder> ../docs/test-inputs/<site>/grader-style-tests --port <free port>
```

Run suites one per command or with explicit arguments: the shell is zsh, and `set -- $pair` inside a loop does not split words.

Then compare three numbers per site: **own tests at ship, local suite, grader.**
- Own tests well above the grader (Ctrip 129 vs 80): our tests are more lenient than the grader somewhere. Look for a lookup that accepts two roles (`action()` = button or link), a missing scope, a helper that skips a step.
- Own tests well below the grader: our tests are stricter or wrong; repairs chase failures the grader does not have.
- Both low: the app really is broken on a shared step; find it.

### 3. Find the root cause, with evidence
Work per site, biggest loss first (the large specs hold 447 of 515 tests). Signatures that have each explained dozens of tests:

| Trace | What it means | Where to look next |
|---|---|---|
| Sign-ins in the DB ~10.9 s apart for many tests in a row | each test signed in, then failed on its next step after the 10 s timeout | the first step after sign-in in those scenarios (a menu, a link) |
| A table the scenarios create into is empty or holds only seeds | the create flow never completed at the grader | the controls on that flow; missing seed accounts it signs in with |
| JSON parse error at char N, and a call piece is exactly N long | a continuation seam broke the answer | `.arc/calls/*plan*` seams |
| Shipped long before the time limit, rounds flat or falling | a stop rule ended the work, not the budget | `run.json` timeline, attempts, `config.py` stops |
| A control in the wrong area / wrong role | grader looks up role + exact name, scoped exactly where the text names the area | the spec sentence, the plan entry, the rendered JSX |

Then **diff against the last build that passed the same step** (`docs/5-arcflash-v4/builds-*`, earlier `builds-*`): when only one thing differs on the failing path (Orders as `<Link>` in v4 vs `<button>` now), that is the cause. Trace it back to the plan entry, the settling rule or the prompt that produced it; the blueprint docs exist for exactly this.

State each cause as: tests at stake, the trace that proves it, the line of code or plan that caused it. If a cause stays a hypothesis, say so.

### 4. Choose fixes that hold for any app
- **General.** No prompt, check or code path names a site, page, entity or field. The input format is shared by all sites ("Seed prerequisites", `"Name"(role=x)`, "X in Y"), so rules built on the format are safe; rules built on one site's wording are overfitting.
- **Code over prompt.** A prompt rule that already existed (navigation is a link) did not stop the error; a deterministic settle step or static check did. Prefer: settle the plan by code, check the output statically, feed the check into repairs.
- **Check precision by replay before building on it.** Run the new rule or check on all six recorded plans and builds: it must fire where the grader failed and stay silent on sites the grader passed (BookStack and Keep at 100% are the false-positive test). Report the replay numbers.
- **Measure the cost side.** Say how a change moves critical-path output tokens (runtime = those tokens ÷ endpoint speed, which varies ×30 between runs), number of calls and cost. Time limits are counted on a slow endpoint (7 to 15 tok/s).
- **Simple and explainable.** The user presents every change and must defend it in plain words. One small mechanism per cause; no new framework.

### 5. Implement on a branch, with tests
- New branch from the last generation; package name stays `arcflash`; the label in `run.json` and logs names the generation.
- Each fix gets a unit test whose comment names the evidence (site, numbers). Existing tests that encode old limits or texts are updated deliberately, one by one, never loosened blindly: a failing test can be a real bug in the change (it was twice in ArcLaser v2).
- Run `uv run python -m unittest discover -s tests` until green. Commit before paid lanes so lanes run on a known commit (`COMMIT.txt` in the lane folder).

### 6. Recalibrate the yardstick when it lied
If a calibrated suite passed a step the grader failed, fix the suite (with a comment citing the graded evidence) and re-check: it must now fail the graded build and still pass the build the grader passed. Never tune a suite to make the agent look good. Keep `docs/test-inputs/holdout-clinic/` held out.

### 7. Paid lanes
Paid runs spend the user's money: ask unless the user has said in this session that spending is fine. Run the weak sites in parallel from the agent folder, each followed by its suite:

```bash
uv run main.py <graded build>/requirements --output-dir ../<gen>-lanes-<date>/<site> > ../<gen>-lanes-<date>/<site>.log 2>&1
uv run python scripts/grade_local.py ../<gen>-lanes-<date>/<site> ../docs/test-inputs/<site>/grader-style-tests --port <port>
```

A lane takes 1 to 4 hours on a slow endpoint; run them in the background and do the write-up meanwhile. Compare per site: suite result now vs previous lanes vs graded build, own tests, cost, minutes, and whether each targeted cause is gone (seed check silent, the area/role now right in the JSX). One run per site is noisy (the same site varied 13 to 14 and 8 to 11 of a suite between runs), so read a change as real only when it is larger than that spread or explained by a trace.

### 8. Write up and package
- In the iteration README: the causes (section per site), a table of changes (change, evidence, where in code), the unit-test count, the lane table. Short and dated; numbers over adjectives.
- `docs/key-insights.md`: only findings that hold for any agent.
- `python3 scripts/package.py` in the agent folder; move the ZIP to the project root (a ZIP inside the agent folder would be packed next time). Check that the ZIP holds `main.py`, `requirements.txt`, `arcflash/` and no `.env`.
- `CLAUDE.md` status ends with the next step, usually "the user uploads the ZIP to ARC-Bench" (only the team leader can upload; uploading starts nothing until Run is clicked).

## How this user wants the work done

- **Act, don't plan on paper** when the user asks for the next version: make the plan in your head or in a few lines, execute it, and report. A separate build-plan document is wanted only when asked.
- **Explain in concrete terms**: which tests, which trace, which line. Avoid jargon that hides whether the mechanism is understood; the user has to explain it back in a presentation.
- **Evidence before claims.** Say what was measured and what is still a hypothesis. Report failures and skipped steps plainly.
- **Generality and simplicity are judged as hard as pass rate.** Runtime and tokens are risks too (long runs meet more cut streams and platform errors), but they are not scored, so trade them for tests when the evidence supports it.
- **Keep docs lean**: one README per iteration with results, causes, changes and lanes; history stays in its folder and is not edited.

## Pitfalls already paid for

- Continuing a cut stream mid-string corrupts it; continue from the last complete line.
- A plan or model that copies spec data (seed rows) can drop items silently; pass the spec's own lines through and check them mechanically.
- Lenient test lookups (two roles accepted) hide grader failures; strict but correct lookups surface them.
- A stop rule tuned on one run ("good enough at 50%", "two rounds without gain") can end work with most of the time unused; make the loop aim elsewhere instead of stopping.
- Shared UI written by several independent calls drifts (header in 10 files, a sidebar in 3 modules); write it once in the shell.
- The endpoint ends every request by 20 minutes and its speed varies ×30; never tune a time limit on a fast day.
- A suite result of 0 (or near 0) on a build whose own tests pass is first a yardstick problem: a server left on the port from an earlier session answered `/api/health` and the tests ran against that other app (`lsof -nP -iTCP:<port> -sTCP:LISTEN`). `grade_local.py` now refuses a busy port; rerun alone before analysing.
- Lanes that ship far before the time limit on a fast endpoint ran out of rounds, not time; judge limits at the graded endpoint's speed (7 to 15 tok/s), where the same rounds take about 2.5 times as long.
- One generated test file that does not parse makes Playwright run no test at all; a check of 0 of 0 is a broken yardstick, not a result (v3 12306: 25 blind rounds). The checks now skip such a file and a small fix call repairs it.
- `getByRole('status'|'alert', { name })` matches only an `aria-label`; our old helpers looked unnamed messages up that way, and the repairs answered by rendering messages twice, which a text lookup fails (v2 12306: no order created at the grader).
- "From Y" places a control in area Y like "in Y"; areas are also declared in prose ("X is a named region"). v3 PrestaShop lost 20 tests to links drawn after the region.
- A loop that runs "until the budget" needs a stop at success (v3 Keep: 2.5 h after 33/33), and a model's price must be checked against the bill before shipping it (v3 pro: about 4.6 times flash, ¥14.5 of ¥23).
- Check a tempting rule by replay on all recorded plans before adding it: a "siblings go in the same area" rule was right on one PrestaShop page and wrong on 12306, Ctrip and Stack Overflow.
