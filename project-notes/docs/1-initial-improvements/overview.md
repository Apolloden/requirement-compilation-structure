# Project Overview: Requirements Compilation Agent

> **Written 2026-11-03 for the starter pipeline; the status block (section 0) is outdated.** Current facts, the score formula and the schedule are in `docs/key-insights.md`. Still useful here: sections 1 to 3 (what the starter repo does, how to submit) and 6 (key terms). Links to `ideas.md` are dead (file deleted).

Course: Agentic Software Engineering (CS4810J), Dr. Lin Yun, SJTU
Written: 2026-11-03. Sources: `project_en.pdf`, `requirement-compilation-agent/README.md`, `Intructions message.rtf`, lecture deck "3 Building a website from SE Perspective", and the starter code itself.

---

## 0. Status (updated 2026-11-04, evening)

- **ARC-Bench Smoke:** the unchanged starter agent passed 100% of the tests, with a score of 95.95. The best team has 118.05. By the formula below, a score under 100 at 100% pass means we spent about 123% of our budget; the best team spent about 19% of theirs.
- **BookStack baseline (done):** the unchanged upstream agent (`requirement-compilation-structure/baseline.zip`, commit `a0ad1a4`) passed 4 of 35 tests (11.4%) for ¥3.54 and 1.43M tokens in 55 min 39 s. Score 9.75. The six-task run (515 tests) is in progress.
- **Scoring formula (now known, from the leaderboard's "?" panel):** every passed test earns ¥0.40 of budget (E = 0.4 × N × p ÷ 100). r = cost ÷ E, clamped to 0.01–100, with a ¥0.10 cost floor. Score = p ÷ r^γ, with γ = 0.1 when r ≤ 1 and 0.2 when r > 1. Pass rate dominates: doubling it multiplies the score by 2.1–2.3, halving the cost by only 1.07–1.15. The formula reproduces every leaderboard row. Worked examples: `docs/deprecated/improvement-plan.md` section 2.
- **Leaderboard, ARC-Bench-practice / BookStack knowledge base (evening of 2026-11-04, latest submission per team):**

  | Team | Score | Pass rate | Cost |
  |---|---|---|---|
  | Zhengwei Gong组 | 155.11 | 100.0% | ¥0.17 |
  | Junkai Suo组 | 84.95 | 74.3% | ¥2.72 |
  | Ziyong Rong组 | 60.75 | 54.3% | ¥2.47 |
  | 罗傲宇组 | 33.15 | 34.3% | ¥5.68 |
  | 翟澈组 | 1.41 | 2.9% | ¥13.43 |

  Earlier the same day Ziyong Rong组 had 74.3% at ¥21.15 (score 64.45). They cut cost by 88% and their score fell, as the formula predicts.
- **Competitions:** six different websites (12306, BookStack, Ctrip, Keep, PrestaShop, Stack Overflow), so the agent must be **general**. Never tune it to `input/` or to one task.
- **Plan of record:** `docs/deprecated/improvement-plan.md`. Step 0 (diagnose the BookStack run from the platform logs), then High, Medium and Low items. It folds in the cost levers from `docs/1-initial-improvements/ideas.md` sections 6 and 8.5 and ranks them against pass-rate work.
- **Due 11/5 (ungraded rehearsal):** baseline run done, plan written.

## 1. The task in one paragraph

You build (or improve) an **agent**: a Python program that reads a requirements document (`requirements.yaml` plus reference screenshots) and uses an LLM to **generate a working web app** (React frontend + Express backend + SQLite). You don't hand in the web app. You hand in the **agent's source code** as a ZIP. The ARC-Bench website runs your agent on hidden tasks, starts the app it produced, and runs browser tests against that app. Your score depends on **how many tests pass** and **how much the model calls cost**.

```
requirements.yaml + images ──► YOUR AGENT (Python + LLM) ──► app/ (package.json, deploy.sh, frontend/, backend/)
                                                                   │
                                        ARC-Bench runs deploy.sh ──┘──► Playwright tests ──► score = f(pass rate, cost)
```

## 2. What the starter repo already does

`requirement-compilation-agent/` is a working baseline. It "compiles" requirements the way a compiler compiles code: through a fixed series of **13 passes**. Each pass produces an intermediate artifact, called an IR, that the next pass builds on. The artifacts are saved in `<output>/.arc/`.

| Passes | Layer | What happens |
|---|---|---|
| 00–01 | Requirements | Copy the app template into the output folder; parse the YAML; a vision model describes each reference image |
| 02–05 | Database | Design the schema → infer **obligations** (which fields each requirement must read or write) → check them → write DDL and seed data |
| 06–08 | Backend | Design API contracts → check them → implement with TDD (write HTTP tests first, then code until they pass) |
| 09–12 | Frontend | Design the UI tree → implement it → design the event handlers (click → handler → API call → UI update) → implement with browser (Playwright) tests |

Two kinds of LLM loop do the work (`infrastructure/shared/agent/`):
- **Design passes** (`proposals.py`): the model returns JSON, the code validates it, and errors are sent back for repair (up to 10 attempts).
- **Implementation passes** (`loop.py`): the model can only `read_file` and `edit_file`. After each edit the stage runs real type checks and tests ("the gate"). A pass gets accepted, or feedback goes back to the model and it tries again. Every attempt is a git commit in the output folder.

The lecture's main point is the reason behind this design. Asking an LLM for "a website" in one prompt fails. You break the job into small, checkable steps (DB, then API, then UI, then events), and each step is tested against the requirement's Given/When/Then scenarios before moving on.

## 3. What you need to do

### A. Get the baseline running locally (if not done yet)
1. `cd requirement-compilation-agent && uv sync && uv run playwright install chromium`
2. Make sure `.env` has `OPENAI_API_KEY`, `OPENAI_BASE_URL=https://api.arc-bench.com/v1`, and the model settings.
3. `uv run main.py input --output-dir outputs/demo` **(this costs money)**, then `cd outputs/demo && bash deploy.sh`, then open http://localhost:3000.

### B. Get on the ARC-Bench leaderboard
1. Package: `python3 scripts/package.py` (it zips the repo and respects `.gitignore`, so `.env` and `outputs/` are left out).
2. On ARC-Bench, go to Competitions, upload the ZIP (runtime: Python), and enter the Base URL and API key. You don't enter a model name.
3. **Uploading doesn't start anything.** Open the task and click **Run**.
4. Debug on the **Smoke Competition** first (1 task, cheap). Then run **ARC-Bench: Web Application** (6 tasks, about ¥300 with DeepSeek). To show up on the overall leaderboard, one submission has to complete every task.
5. When a run fails, use History and work out which kind of failure it was: (a) the agent crashed, (b) the app didn't start, or (c) the app started but failed tests.
6. Only the **team leader** can upload and run. Teammates can only view.

### C. Choose and build an improvement
The guiding questions name two directions: a **more interactive compiler** and **lower token use**. The README lists extension points:

| Area | Today | Possible improvement |
|---|---|---|
| Cost / tokens | Every edit turn re-sends the full file state and instructions; up to 10 retries per task; per-call usage is logged, but the run totals are never printed or saved | Measure total cost per run first, then cut repeated context, use smaller retry budgets, or route cheaper models to easy passes |
| Memory | Only shared "conventions" | Store repair lessons that worked (`.arc/test_repairs.jsonl` is a starting point) and reuse them |
| RAG | BM25 / word matching | Embeddings, hybrid search, reranking |
| Tools | `read_file`, `edit_file` only | Search/grep, run a single test, view a diff |
| Skills | No loader exists | Load task-specific `SKILL.md` guidance into prompts |
| Acceptance | The compiler writes its own tests | Use the example specs in `input/tests/` as an extra local check |

Measure before changing anything. The score combines pass rate and cost, so a change that adds tokens has to raise the pass rate by enough to make up for it.

### D. Presentations
- **Preliminary / rehearsal (ungraded), "the next two weeks":** 6–10 min of slides plus 2–5 min of Q&A. No need to submit beforehand, but upload the slides to Canvas eventually.
- **Mid-term (graded):** strictly **8 min**, plus 2 min Q&A (1 min per question). The presentation order is drawn at random. Two random students ask critical questions, and **asking good questions is also graded**.
- Cover these points in both:
  1. What you've achieved on arc-bench (scores, pass rate, cost)
  2. Your improvement direction
  3. The improved architecture
  4. The challenges you're tackling

### E. Final
Final presentation, then submit the final agent code within **10 days**.

## 4. When: timeline

Dates come from the course outline (slide 66). Classes are on Thursdays.

| Date | Week | Expected by then | Status (as of 2026-11-03) |
|---|---|---|---|
| 10/1 | W3 | Team formed (max 3 people) | past |
| 10/8 | W4 | Rank in the **demo** track on arc-bench | done: Smoke 100% pass, score 95.95 |
| 10/22 | W6 | First rank in the **normal** track | past, check that you have it |
| **11/5 (Thu)** | W9 | First rank in the **competition** track (BookStack, at least one run); preliminary presentation (ungraded rehearsal) | **tomorrow** |
| 11/12 | W10 | Preliminary presentations, week 2 (likely) | |
| **11/19** | W11 | **Mid-term presentation (graded)** | in 16 days |
| 11/26–12/24 | W12–15 | Practice: feature enhancement and bug fixing | |
| **12/31** | W16 | **Final presentation** | |
| ~2027-01-10 | | **Final agent code due** (10 days' grace after the final presentation) | confirm the exact date |

Assumptions to confirm with the TA:
- The slides name tracks "demo / normal / competition" and the website names them "Smoke / Web Application / Evolution". They probably match in that order.
- The rehearsal weeks assume the instructions message was sent around 11/3.
- The PDF says "final submission requirements and deadline are determined by the course announcements", so check Canvas.

## 5. Things in the current repo to check before submitting

1. **The vision model name isn't hardcoded.** A recent commit (`4c3b542`) hardcoded the text model to `deepseek-flash` because the website doesn't pass a model name. The vision model (`infrastructure/shared/models/vision.py:55`) still reads `VISUAL_MODEL` or `MODEL` from the environment, and step 01 creates it whenever there are reference images. On the website, with no `.env`, this will likely raise an error in step 01, so the image analysis is skipped. The compiler records the failure and continues. Check a Smoke run's log for this.
2. **Playwright is in `pyproject.toml` but missing from `requirements.txt`.** The website installs from `requirements.txt`, so check that it works there.
3. **`main.py` exits with code 0 even when compilation fails**, so check the run logs and don't trust "success" on its own.
4. **Never put `.env` in the ZIP.** `package.py` already excludes it.
5. The PDF says "main.py only reads the command-line arguments". That's outdated: this repo's `main.py` already runs the full pipeline.

## 6. Key terms

- **IR (intermediate representation):** the structured output of one pass that the next pass uses (DB schema, API contracts, UI tree, event map).
- **Obligation:** a stated promise that a requirement will read or write certain database fields. Obligations flow through every pass, so missing or extra data access can be detected.
- **Contract:** the exact request and response fields and error codes of an API.
- **Gate:** the automatic check (type check plus tests) that decides whether an LLM's edit is accepted.
- **TDD:** write the test first, then have the model write code until the test passes.
- **Given/When/Then scenario:** an acceptance condition in `requirements.yaml`. The ARC-Bench tests are built from these.
