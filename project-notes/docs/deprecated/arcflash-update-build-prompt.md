# Build prompt: ArcFlash update

Paste everything below the line into a new Claude Code chat started in the project root (`Agentic Project/`).

---

You are implementing the ArcFlash update for our CS4810J requirements-compilation agent. The agent lives in `requirement-compilation-structure-arcflash/` (git, branch `arcflash`). Read `CLAUDE.md` first; its rules hold throughout (no paid runs without asking, never read or zip `.env`, stay general: no website-specific names in agent code or prompts).

**Read before you start, in this order:**
1. `docs/4-arcflash-update/evidence.md`: what went wrong in the first full ARC-Bench run (score 68.44, 290/515) and why. Three root causes: the global navigation landmark rendered as a region (PrestaShop 0/86), an account menu that a click closes plus items with an unstated `menuitem` role (Ctrip, about 48 tests in a row), and a page-body field without a placeholder (BookStack, 6 tests). All three are one pattern: a role or lookup the spec states that our prompts and test helpers had no words for.
2. `docs/4-arcflash-update/arcflash-update-plan.md`: the plan, Tasks 1 to 11. It is the authority on files, signatures and exact problem texts.
3. `docs/3-arcflash/arcflash-changes.md`: what ArcFlash is now. Skim; read an entry only when a task touches its code.

**How to work:**
- Use superpowers:subagent-driven-development to execute the plan task by task (or superpowers:executing-plans if you work alone). Test first in every task: write the failing test, see it fail, implement, see the suite pass, commit.
- Task 1 creates the branch `arcflash-update`. Commit after each task; end each commit message with the attribution lines your session's system reminder gives.
- Task 1 Step 3 runs the three grader-style suites against the shipped apps (free, about 6 minutes). The expected numbers are 29/35, 0/21 and 8/18. If they differ, stop and report: these suites are the yardstick.
- Tasks 2 to 8 cost nothing. **Task 9 costs about ¥9:** ask the user before starting it and wait for a yes.
- When a result surprises you (a check fires on something the grader passed, a suite number moves the wrong way), use superpowers:systematic-debugging before changing anything.
- Keep explanations plain. The user has to defend every choice in a presentation, so each change log entry says what changed, why (pointing to evidence.md), and the measured result.

**Done means:**
- Unit suite green (`uv run python -m unittest discover -s tests`), more tests than the 172 at the start.
- Task 8: the new checks report the known faults on the three shipped apps and nothing the grader passed.
- Task 9 (after the user's yes): BookStack ≥ 34/35, PrestaShop ≥ 15/21, Ctrip ≥ 15/18 on the grader-style suites, with estimated cost per site no more than 10% above the graded run's.
- Task 10: change log entries written, `RESULTS.md` updated, a new submission ZIP at the project root holding only `main.py`, `requirements.txt` and `arcflash/`. The ARC-Bench upload is the user's step.
- If the user has downloaded the 12306, Keep and Stack Overflow runs, Task 11 as well.

**Useful commands** (from `requirement-compilation-structure-arcflash/`):
- `python3 ../docs/tools/read_graded_run.py <downloaded run folder> [--counts]`: database rows, the test phase, and the worker map (which tests failed).
- `uv run python scripts/grade_local.py <app folder> ../docs/test-inputs/<site>/grader-style-tests --port 3421`: run a grader-style suite against a built app.
- `uv run main.py <requirements folder> --output-dir outputs/<name>`: a full agent run (**costs money**).
