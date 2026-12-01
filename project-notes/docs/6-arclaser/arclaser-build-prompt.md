# ArcLaser build prompt

Paste everything below the line into a fresh Claude Code chat opened in the project root (`Agentic Project/`).

---

We are building **ArcLaser**, the next generation of our requirements compilation agent (course CS4810J, ARC-Bench). It evolves ArcFlash v4, our best graded agent so far: score 71.51, 289/515 tests, ¥10.24 (2026-11-14). ArcFlash reached 100% and 97% on the two small specs but only 33 to 63% on the four large ones, and on a slow endpoint each site took 44 to 143 minutes.

**Read first, in this order:**
1. `CLAUDE.md` (project rules, hard constraints from ARC-Bench).
2. `docs/key-insights.md` (the score formula, how the grader tests, cost and failure patterns).
3. `docs/6-arclaser/evidence.md` (what failed in v4 and where the time went: causes E1 to E8).
4. `docs/6-arclaser/arclaser-plan.md` (**the plan you execute**: Tasks 0 to 16).
5. Only when a task needs it: `docs/5-arcflash-v4/plan.md` (the v4 fixes and reviews), `docs/3-arcflash/arcflash-changes.md` (what ArcFlash is), `docs/test-inputs/README.md` (the grader-style suites).

**The idea in one sentence:** every model token goes at a known target. Code does what code can (settle the plan, group pages by requirement group, spot a test that looks in the wrong place); the model writes only what code cannot; each repair aims at the failure group that blocks the most tests.

**How to work:**
- Use superpowers:subagent-driven-development or superpowers:executing-plans, task by task, in the plan's order. Task 1 (find what broke Stack Overflow and 12306) comes before any agent change: if it finds a general cause that no task covers, stop and add a task to the plan before going on, and tell me.
- Work in `requirement-compilation-structure-arcflash/` on a new branch `arclaser` from `arcflash-v4`. Commit after each task (attribution lines from the system reminder). Unit tests first for every code change; the suite stays green.
- **Stay general.** No website, page, entity, field or control name from any task goes into code, prompts or unit tests. A new rule needs evidence from two sites or from the requirements format. Recorded runs in `docs/*/builds-*` and `docs/*/benchmark-runs/` are evidence: read and replay them, never edit them, never copy their content into prompts.
- **Measure time in output tokens on the critical path**, not in minutes: the endpoint's speed changes 15 to 30 times between runs. Report the token effect of every task.
- **Paid runs need my yes.** Unit tests, replays of recorded answers and plans, and grader-style suites against already-built apps are free; running the agent on real requirements costs money (Task 15 asks first, with an estimate).
- Never read, print, commit or zip `.env`.
- Explain decisions in plain, concrete words: I present and defend every choice.

**When you finish (or stop at Task 15 to ask me):** give me a short table per task (done, test names, replay numbers), the lane results if I approved them, the ZIP path, and anything you decided differently from the plan and why. Write the change log to `docs/6-arclaser/arclaser-changes.md` and update `CLAUDE.md`, `docs/README.md` and `docs/key-insights.md` as Task 16 says.
