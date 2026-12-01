# docs/ index

Our notes, sorted by iteration. **Start with `key-insights.md`** (facts that hold for any agent: the score formula, how the grader tests, where the money goes, failure patterns). **Current graded agent: ArcZenith (`9-arczenith/README.md`), graded 100.24 on 2026-11-16.** Everything else is history.

| Path | What it is | Status |
|---|---|---|
| `key-insights.md` | Findings useful regardless of agent type | **Current.** Add new universal findings here. |
| `1-initial-improvements/` | First and second try on the upstream pipeline, before the midterm | History. |
| `2-arcfable/` | ArcFable: one planner plus workers | History. Built and checked locally, replaced by ArcFlash. |
| `3-arcflash/` | ArcFlash: rebuilt from scratch | **Current agent.** Submission ZIP `arcflash-2026-11-13-v2.zip`; ARC-Bench 2026-11-13: score 68.44, 290/515. Downloaded graded runs in `benchmark-runs/`. |
| `4-arcflash-update/` | Analysis of that run and the plan to fix it | **Built** on branch `arcflash-update` (ZIP `arcflash-2026-11-13-v3.zip`, not yet graded). Evidence, plan, build prompt; results in `3-arcflash/arcflash-changes.md` "ArcFlash update". |
| `5-arcflash-v4/` | Why v3 scored lower (slow endpoint, cut streams, mixed answers, one-module plans, 50-min limit), the fixes, two reviews, paid lane results, the graded result (section 8) | **Current agent.** Branch `arcflash-v4` `f64e202`, ZIP `arcflash-2026-11-14-v4.zip`. ARC-Bench 2026-11-14: score 71.51, 289/515, ¥10.24 (best). Graded builds in `builds-2026-11-14/<site>/`. Start at `plan.md`. |
| `6-arclaser/` | ArcLaser, the next generation: analysis of the v4 graded run, the plan, the change log, the rule audit | **Built** (Tasks 0 to 14 and the review fixes, branch `arclaser`); paid lanes (Task 15) not run yet. Start at `arclaser-changes.md`. |
| `7-arclaser-v2/` | ArcLaser's graded result (82.24), why tests failed (missing seed accounts, menu buttons vs links, broken continuation seams, early stops), the v2 changes and lanes, and the graded v2 builds (`builds-2026-11-15/`) | History. Graded 90.19. |
| `8-arclaser-v3/` | ArcLaser v2's graded result (90.19), why tests still fail (stops with time left, long tail of failure groups), the knobs measured (models on the endpoint, thinking, repair replays, pro-written code dropped), the v3 changes and lanes, and the graded v3 builds (`builds-2026-11-16/`) | History. v3 graded 81.88 (a failure; causes in `9-arczenith/`). |
| `9-arczenith/` | ArcLaser v3's graded result (81.88) and why it failed (unloadable test file, area words, no stop at success, pro's price), then ArcZenith, the final agent built from v2, and its graded result (section 6, `builds-2026-11-17/`) | **Current.** ArcZenith graded 100.24, 403/515 (best). Start at `README.md`. |
| `10-midterm-pre/` | Mid-term presentation (19 Nov): Beamer deck, PDF, Overleaf ZIP, slide notes | **Current.** Start at `README.md`. |
| `test-inputs/` | Task inputs and calibrated grader-style suites (BookStack, PrestaShop, Ctrip) | Shared. Start at its `README.md`. |
| `tools/` | `read_graded_run.py`: reads a downloaded ARC-Bench run (database incl. WAL, test phase, worker failure map) | Shared. |
| `deprecated/` | Files agents should not pick up | Do not use. |

## 1-initial-improvements/
- `first-try-changes.md`: changes 1 to 3 (wait out 503s, stop repeated failures).
- `second-try-changes.md`: changes 4 to 8 (grader-style checks, shorter repair loops). Contains the diagnosis of the lite run.
- `overview.md`: the course task and the starter repo as understood on 2026-11-03. Its status block is outdated.

## 2-arcfable/
- `arcfable-spec.md`: the approved design. `arcfable-plan.md`: the task list. `arcfable-changes.md`: what was built and the paid checks.
- `other-groups-architecture-slide.jpg`: another group's architecture, discussed in spec section 16.
- Read these only for the reasons behind a decision. ArcFlash did not reuse ArcFable's code.

## 3-arcflash/
- `arcflash-plan.md`: **the blueprint.** The design as decided before building: goal, flow, limits, one-line decisions (Part A section 12), the task list, and the prompt texts as first written (Appendix A). Kept so an error can be traced back to the decision or prompt that caused it. It is *not* the description of the current code.
- `arcflash-changes.md`: **what is true now.** One entry per task with evidence, plus every amendment made after the paid checks. When it disagrees with the plan, it wins.
- `benchmark-runs/`: the downloaded graded runs of 2026-11-13 (BookStack, Ctrip, PrestaShop): generated app, database as the grader left it, runner events, the agent's `.arc` logs. Evidence; do not edit. Their `requirements/` folders are the full-site inputs for the grader-style suites.

## 4-arcflash-update/
- `evidence.md`: what went wrong in the first full ARC-Bench run, with the evidence and the method (worker map, sign-in gaps, empty tables, local reproduction). Root causes C1 to C4 and where the points are.
- `arcflash-update-plan.md`: the implementation plan (Tasks 1 to 11).
- `arcflash-update-build-prompt.md`: the prompt that starts a clean chat on the plan.

## 6-arclaser/
- `evidence.md`: what passed and failed in v4's graded run, where the time went (phases, critical-path output tokens, plan-fix and repair waste), failure clusters, the overfitting check; causes E1 to E8.
- `arclaser-plan.md`: the implementation plan (Tasks 0 to 16), targets and constraints.
- `arclaser-build-prompt.md`: the prompt that started the build.
- `arclaser-changes.md`: **what is true now**: one entry per task with tests, replay numbers and every decision that differs from the plan.
- `rule-audit.md`: every rule and check with its evidence and verdict (keep, soften, remove).
- `evidence.md` section 6: what broke Stack Overflow and 12306 in v4 (Task 1) and the grader's scoping.

## test-inputs/
- `bookstack-lite/requirements/`: the lite task (`requirements.yaml` plus 7 images).
- `README.md`: which suites exist, how they were calibrated against graded runs, how to run them and how to add one.
- `bookstack/`, `prestashop/`, `ctrip/`, `stackoverflow/`, `12306/` `grader-style-tests/`: calibrated suites for the full sites (35, 21, 18, 14 and 13 tests). `holdout-clinic/`: a held-out spec of a new kind of app with its suite, never used for tuning. `grader-style-helpers.ts`: the shared grader conventions.
- `bookstack-lite/grader-style-tests/`: Playwright specs written the way the grader writes them (role plus exact name, data through the UI). Run with `scripts/grade_local.py` in the ArcFlash folder.
- `12306/README.md`: summary of a competition spec (cut off at 50,000 characters). Do not tune an agent to it.

## deprecated/
- `improvement-plan.md`: the pre-midterm plan for the old pipeline. Superseded; its lasting content moved to `key-insights.md`.

## Removed on 2026-11-13
Deleted on purpose: the downloaded generated apps and raw logs of the first and second try (`old-runs/`), the ArcFable draft `ArcFable.md`, both builder handoff prompts, `ideas.md` (findings from the first local smoke run; the lasting ones are in `key-insights.md`) and the ArcFable contract-check prototype with its unit-test baseline. Older notes still mention these paths; those links are dead.
