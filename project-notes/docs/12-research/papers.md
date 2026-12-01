# Literature review: web-app generation agents and cost-effective test passing

Written 2026-12-01 for the ArcZenith agent (graded 100.24: 403/515 tests, ¥13.54). Every number below was read from the paper's arXiv abstract or HTML full text (or the official page) on that date; the table or section is named so it can be checked. Where something could not be verified, the text says so. "Our data" means our own graded runs and lanes (`docs/key-insights.md`, `docs/9-arczenith/README.md`).

**How to read the mapping lines.** Each method gets: what it does, the evidence, the cost, and a mapping to us: does it hit a remaining failure type, do we already do it, what would change, the expected effect, and a confidence level:
- **strong**: the effect was measured in a setting close to ours (or in our own runs);
- **plausible**: measured elsewhere, and the mechanism clearly applies to us;
- **speculative**: an argument, not a measurement.

**Score arithmetic used throughout** (from the formula, at our current 403 tests and ¥13.54, where r = 0.084 so γ = 0.1):

| Change | Score change |
|---|---|
| +5 / +10 / +20 / +40 tests, same cost | +1.4 / +2.7 / +5.5 / +11.0 |
| +¥1 / +¥3, same tests | −0.7 / −2.0 |
| −¥1.5 (about −11% cost), same tests | +1.2 |
| +10 tests and +¥3 | +0.7 |
| +20 tests and +¥3 | +3.4 |
| +20 tests and +¥6 | +1.7 |

Rule of thumb: **one extra yuan must buy about 2.5 extra passed tests** to break even. Our remaining failures: 12306 52, Ctrip 22, Stack Overflow 19, PrestaShop 18, BookStack 1.

---

## 1. Web-app generation benchmarks: what fails and what works

### 1.1 WebGen-Bench (arXiv 2505.03733, May 2025)
- **What it is.** 647 test cases over 101 website instructions. A GUI agent (WebVoyager on Qwen2.5-VL-32B) runs each test on the generated site and answers YES, PARTIAL or NO. Accuracy = (yes + 0.5 × partial) / total (Sec. 3.2, 4.2).
- **Evidence.**
  - Best framework and model: Bolt.diy + DeepSeek-R1 at 27.8%. Aider + DeepSeek-R1 is close at 27.7%. Bolt.diy + DeepSeek-V3 scores 20.8%, OpenHands + DeepSeek-V3 9.0% (Table 3).
  - Functional tests score lowest: Bolt.diy + Claude-3.5-Sonnet gets 17.1% on functional tests, 26.3% on data display and 52.0% on design validation (Table 4).
  - "Start failed" rates reach 27.7 to 38.6% for some framework and model pairs (Table 3).
  - The GUI-agent judge agrees with humans 86.1 to 94.4% of the time (Table 5).
- **Lessons for us.**
  1. Apps that do not start are a big part of the loss. We already handle that: the rescue round, and repairs of an app that does not start do not wait for the clock.
  2. Functions fail far more often than looks.
  3. A vision GUI agent used as a judge is wrong 6 to 14% of the time. Our hidden grader is deterministic, so such a judge would be a noisier yardstick than our calibrated Playwright suites.
- **Confidence that the lessons transfer:** plausible. The task is close to ours, but their judge is lenient (it accepts PARTIAL) and ours is strict.

### 1.2 WebGen-Agent (arXiv 2509.22644, Sep 2025)
- **What it does.** Each step is: the model edits the code, the app is installed and started (errors go back to the model), a VLM scores a screenshot of the landing page and suggests fixes, and then a GUI agent tests the functions and gives a score. After 5 failed steps in a row it goes back to the best earlier step, and at the end it ships the best step (by GUI score, then screenshot score). It runs at most 20 iterations (Sec. 2.1, 3.1).
- **Evidence (WebGen-Bench accuracy).**
  - DeepSeek-V3 goes from 20.8% under Bolt.diy to 52.6%, and DeepSeek-R1 from 27.8% to 46.4% (Table 1).
  - Table 2 adds the parts one at a time: execution feedback only 45.9 → + screenshot 46.6 → + GUI agent 49.9 → + backtracking 51.2 → + select best 52.6.
  - Gains level off between 14 and 20 iterations (App. H).
- **Cost.** No token or money figures are reported in the part of the paper we could read.
- **Mapping to us.**
  - Most of the gain (20.8 → 45.9) comes from a loop with execution feedback. We already have that loop, plus "keep the best version" (their select-best) and "revert a round without gain" (their backtracking).
  - The screenshot critic adds +0.7 points and the GUI agent +3.3. Both are tied to a VLM judge, and our deterministic grader-style tests play the GUI agent's role more precisely.
  - Nothing new to adopt. **Confidence:** strong that we already have the valuable part (the ablation shows it).

### 1.3 FullStack-Bench and FullStack-Dev (FullStack-Agent, arXiv 2602.03798, Feb 2026, ICML 2026)
- **What it is.**
  - **The benchmark:** 101 WebGen-Bench instructions with 647 frontend, 604 backend and 389 database tests. A frontend test only counts if the database really changed.
  - **The agent (FullStack-Dev):** a planner writes JSON plans for the frontend and backend, a backend agent goes first and summarizes its APIs, and then a frontend agent builds against them. Two debugging tools: `backend_test` (start the server, send one HTTP request, return the response and the server log) and `frontend_test` (start the dev server and drive Chromium with a GUI agent while watching the terminal and browser console) (Sec. 2.1).
- **Evidence (Qwen3-Coder-480B, Table 2; frontend / backend accuracy, both counted with the database check):**
  - FullStack-Dev: 64.7 / 77.8
  - WebGen-Agent: 56.0 / 39.6
  - OpenHands: 40.4 / 35.8
- **Ablation (Table 4).**
  - Without the frontend debugging tool, frontend accuracy falls 64.7 → 51.9.
  - Without the backend debugging tool, backend accuracy falls 77.8 → 57.9.
  - Without the backend tool, the backend agent also needs more iterations (74.9 → 115.5, Sec. 2.1).
- **Error analysis (App. F, 300 sampled errors each).**
  - Backend: "No Database Interaction" (a fake response that looks right) 34.3%, "API Not Implemented" 33.3%.
  - Database: "Database Empty" 46.7%.
  - Frontend: "Functionality Not Implemented" 29.7%, "Unresponsive Component" 23.7%.
- **Cost.** No money or token numbers (the setup allows up to 400 tool calls per task).
- **Mapping to us.**
  - Our 12306 booking chain has exactly this shape: at the grader, 45 passengers were added but **no order was ever created**.
  - Their finding that apps "succeed" in the UI without storing anything points to a cheap, deterministic check: after our own E2E run, read the app's SQLite database and confirm that every scenario that creates something left a row behind. We already read graded databases by hand (`read_graded_run.py`) but not inside the agent.
  - A per-request backend probe is less important for us, because our tests already reach the backend through the UI.
  - **Expected effect:** if our tests "pass" bookings that store nothing, this check would turn a hidden 12306 loss (up to about 30 tests in the booking chain) into a visible repair target.
  - **Confidence:** plausible. This needs the free check in shortlist item 2 first.

### 1.4 E2EDev (arXiv 2510.14509, Oct 2025, ACL 2026)
- **What it is.** The setting closest to our input format: 46 web projects, 244 requirements and 703 **Gherkin (Given/When/Then)** scenarios, each run as an executable step through the Behave framework in a browser (Table 1, Sec. 3.2).
- **Evidence (Table 3).**
  - Best requirement-level accuracy: 53.75%, with GPT-Engineer on Claude Haiku 4.5. Vanilla single prompt: 48.69% at $0.015 per project.
  - ChatDev: 44.73% at $0.174, about 11 times the cost.
  - MetaGPT: 5.39% (Claude Haiku) and 0.00% (GPT-4o).
  - Multi-agent frameworks "often underperform single-agent approaches" (Sec. 4.2).
  - MetaGPT's failures: 44% code inconsistency, and over 43% of those are cases where the coder ignored the architect's file structure (Sec. 4.3).
  - For GPT-4o-mini, "Detail Mismatch" (the main function works but feedback content or edge cases are wrong) is the largest category: 22 of 34 counted failures for the vanilla setup (App. C.2, Table 11).
- **Mapping to us.**
  - This independently confirms two of our lessons: one plan plus parallel generation beats role-play pipelines (our ArcFable experience), and once the basics work, the remaining failures are detail mismatches (exact names, scope, message text).
  - Nothing new to adopt. **Confidence:** strong for "do not go back to multi-agent role pipelines".

### 1.5 TDDev (arXiv 2509.25297 v1, and the expanded 2605.17242, May 2026)
- **What it does.**
  - Turns the requirements into acceptance tests (feature, ordered steps, expected outcome).
  - Deploys the app and lets a testing agent read the page's **accessibility tree** and emit Playwright actions with a Pass, Fail or Partial verdict.
  - Turns each failure into a structured report (feature, failing step, observation, steps completed) for the repair (Sec. 3.1 to 3.3).
- **Evidence (2605.17242).**
  - TDD gains are +34.5 to +48.0 points over a no-TDD baseline on WebGen-Bench (Table 5), but only +7.6 points on ArtifactsBench.
  - The way the app is generated matters. Claude Sonnet under "incremental" (feature by feature) generation gained +0.0 points at 9.7M tokens, while its agentic mode reached 65.8%. Qwen-3.5 is the opposite: incremental 71.4%, agentic 41.0%.
  - Tokens per point gained differ 25-fold between pairings (Table 7).
  - The testing agent judged 35 of 40 apps correctly. It caught all 20 broken apps but wrongly failed 5 of 20 correct ones, 3 of them on bad selectors (Sec. 5.1.2).
- **Mapping to us.**
  - TDDev is the published version of what we already do: tests from the requirement text, run in a real browser, failures turned into repair input. Our tests are deterministic scripts rather than an agent, which avoids their 25% false-failure rate on correct apps.
  - Their style-mismatch finding is a warning: changing how the generator splits work can erase the gain from tests. Do not switch to feature-by-feature generation.
  - **Confidence:** strong that we already have it.

### 1.6 app.build (arXiv 2509.03310, Sep 2025, SANER 2026 industry track)
- **What it does.** "Environment scaffolding": a fixed sequence (schema → API → UI). At each step validators run (TypeScript and ESLint, unit tests, Playwright smoke tests), and a failure triggers a repair before the next step (Sec. 1.2, 3.2).
- **Evidence.**
  - Human evaluation of 30 apps (TypeScript stack): 73.3% viable (Table 5).
  - Ablation (Sec. 5.7): removing the Playwright E2E validator **raised** viability to 90.0% (+16.7 points). The authors conclude that their E2E tests "introduce more false rejections than they catch real defects" (over-specified selectors, race conditions).
  - Removing unit tests raised viability (+6.7) but lowered data-integrity checks from 90% to 60%.
  - Cost per viable app: $5.01 with Claude Sonnet 4, $0.61 with the open-weights Qwen3-480B (Table 4).
- **Mapping to us.** This is the most important warning in the literature for us: **a self-written E2E suite can push the agent the wrong way.**
  - We have seen it: an impossible `set-cookie` test, a duplicate `const` that blocked all checks, and lenient lookups that hid about 50 grader failures.
  - Our defence so far: tests calibrated against the grader's conventions, and a round is kept only if the pass count rises.
  - What app.build adds: cheap static validators (type check, lint) as gates. Our React hook bug on 12306 is exactly what a standard lint rule catches (react.dev rules of Hooks; see 4.4 and shortlist item 1).
  - **Confidence:** strong for the lint gate (the bug is confirmed, the rule is standard). Plausible for "audit our tests for false rejections" (shortlist item 3).

### 1.7 VISTA (arXiv 2605.26144, May 2026)
- **What it is.** 18 applications with 8,487 annotated interactive components, used to test 14 deployed coding-agent systems.
- **Evidence (abstract).**
  - Best joint score: 0.553 on web.
  - 13 of 14 systems scored lower on behavior than on finding the components.
  - Component probes found **unresponsive controls in 90.1%** of audited web deliveries.
  - 44.5% of agent runs never opened the design screenshots, 73.0% skipped the required self-audit, and 8.3% reported success after a failed check.
- **Mapping to us.** This supports our choice to make checks mechanical (code runs them, the model cannot skip them) rather than asking the model to self-audit. A component that renders but does nothing is the most common defect even for top agents.
  - A cheap generic probe: click every button and link named in the spec once and flag those with no visible effect. We do not have this, but our scenario tests cover most named controls already.
  - **Confidence:** plausible, low priority.

### 1.8 Web-Bench (arXiv 2505.07473, May 2025)
- **What it is.** 50 projects with 20 **sequential** tasks each, where task n builds on the result of task n−1. Playwright E2E tests, about 3.6 per task. The agent gets one retry with the build or test error (Sec. 2.1, 3.2).
- **Evidence.** Best: Claude 3.7 Sonnet at 25.1% Pass@1. Averages: closed models 15.08% Pass@1 and 20.79% Pass@2, open models 10.73% and 14.84% (Sec. 4.1). So one retry with the error adds about a third.
- **Mapping to us.** This confirms that chained flows (our 12306 booking: passenger, then search, then book, then pay) are where agents collapse, because one broken step hides everything after it. We already group failures by the first failing locator, which finds the blocking step.
- **Confidence:** plausible. Nothing new to adopt.

### 1.9 Other benchmarks (checked, less relevant)
- **ArtifactsBench** (arXiv 2507.04952): 1,825 visual and interactive tasks judged by a multimodal LLM, with 94.4% ranking consistency with WebDev Arena. It rewards looks and interaction, judged by a model, so it does not resemble our grader.
- **Design2Code** (arXiv 2403.03163): 484 real webpages, screenshot to HTML. Models "mostly lag in recalling visual elements ... and generating correct layout designs." Our grader does not score looks, so this is irrelevant to the score.
- **Interaction2Code** (arXiv 2411.03292, v3 Mar 2026): 127 pages and 374 interactions. Models are "prone to ten types of failure". The abstract proposes "failure-aware prompting" but gives no numbers. Not verified further.
- **WebApp1K** (arXiv 2408.00019) and its analysis (arXiv 2409.05177): React apps tested with Jest. Models "possess similar underlying knowledge" and differ by "the frequency of mistakes", and "prompt engineering shows limited efficacy in reducing errors". This matches our lesson "prefer a check over a prompt rule".
- **DevEval / DevBench** (arXiv 2403.08604): full lifecycle (design, setup, implementation, tests). The abstract reports only that "current LLMs, including GPT-4, fail". No numbers checked.
- **ProjectEval** (arXiv 2503.07010): project-level generation with automated evaluation at three input levels. The abstract has no numbers, and we did not read further.

---

## 2. Agent methods for multi-file generation and repair

### 2.1 MetaGPT (arXiv 2308.00352) and ChatDev (arXiv 2307.07924)
- **What they do.** Role-play pipelines (product manager, architect, engineer, tester) following fixed procedures (MetaGPT) or chat chains (ChatDev).
- **Evidence.** Neither abstract gives numbers. Independent tests on web projects: E2EDev, Table 3 (see 1.4), where MetaGPT reaches 0 to 5% and ChatDev scores below a single prompt at 11 times the cost.
- **Mapping to us.** Our own ArcFable used many small calls and did worse at much higher cost. **Do not pursue.** Confidence: strong.

### 2.2 AgentCoder (arXiv 2312.13010)
- **What it does.** Three agents: a programmer, a test designer that writes tests **without seeing the code**, and an executor that runs the tests and returns failures to the programmer.
- **Evidence (Sec. 4.7, Table 6, GPT-3.5).**
  - Tests from a separate test designer are 87.8% correct on HumanEval, against 61.0% when the code-writing agent also writes them. Code coverage: 87.5% against 72.5% (Table 8).
  - Up to 5 refinement rounds raise pass@1 from 74.4% to 79.9% on HumanEval (Table 3).
  - Token use is reported as lower than earlier multi-agent methods (56.9K against 138.2K per task, abstract).
- **Mapping to us.** **We already do this:** our test writer sees only the spec digest, never the plan or the code. The paper explains why that matters: tests written by the code author inherit its mistakes. Keep it.

### 2.3 AlphaCodium (arXiv 2401.08500) and MapCoder (arXiv 2405.11403)
- **What they do.**
  - AlphaCodium is a fixed "flow": reflect on the problem, generate extra tests, write code, then iterate on public and AI-written tests.
  - MapCoder chains four agents (recall examples, plan, code, debug).
- **Evidence.**
  - AlphaCodium: GPT-4 on CodeContests, pass@5 from 19% to 44% (abstract).
  - MapCoder: pass@1 of 93.9% on HumanEval and 28.5% on CodeContests (abstract).
- **Mapping to us.** These are single-function contest problems. The lasting idea, "a fixed flow with tests, not a free agent", is what we already run. In E2EDev (Table 3) MapCoder-style static multi-agent flows needed more than 10 turns per task without beating a single prompt on web projects.
- **Confidence that anything more transfers:** speculative.

### 2.4 Self-Debugging (arXiv 2304.05128) and "Is Self-Repair a Silver Bullet?" (arXiv 2306.09896)
- **What they do.** The model sees its code and the execution feedback and fixes it. The second paper measures whether that is worth the extra tokens.
- **Evidence.**
  - Self-Debugging: up to +12% on MBPP and TransCoder with unit tests. It "can match or outperform baseline models that generate more than 10x candidate programs" (abstract).
  - Self-repair at an equal budget: gains are "often modest" and sometimes absent.
    - With GPT-4 on APPS, 10 first drafts with 1 repair each beat plain sampling (1.05 times), while 2 drafts with 10 repairs each lose to it (0.97 times) (Sec. 1, Fig. 5). More drafts help; more repairs per draft are "not worth the additional cost".
    - The bottleneck is feedback quality. Feedback from a stronger model raises Code Llama's repair success from 9.1% to 39.3% on HumanEval (Table 2). Human feedback raises GPT-4's from 33.3% to 52.6% (Table 1).
- **Mapping to us.**
  - Our repair loop is self-repair with a strong yardstick (the test run) and a keep-only-if-better rule, which removes the downside.
  - Two lessons transfer. (a) Better **evidence** per failure is worth more than more rounds: we already attach an ARIA snapshot of the page at the failure, but it is cut at 2,500 characters and has no browser console errors (shortlist item 4). (b) At a plateau, a fresh different attempt beats more repairs of the same version (see 2.7 and shortlist item 6).
  - **Confidence:** plausible.

### 2.5 Reflexion (arXiv 2303.11366) and LATS (arXiv 2310.04406)
- **What they do.**
  - Reflexion: after a failure, the model writes a verbal lesson into memory and retries.
  - LATS: Monte Carlo tree search over agent actions, with model-scored values and reflections.
- **Evidence.** Reflexion: 91% pass@1 on HumanEval (GPT-4). LATS: 92.7% on HumanEval (GPT-4) and a score of 75.9 on WebShop (GPT-3.5) (abstracts). Both are function-level, with no cost comparison in the abstract.
- **Mapping to us.**
  - Tree search multiplies calls and full test runs (each of ours takes minutes) and has no evidence on multi-file apps. **Do not pursue.**
  - Reflexion's memory could stop us repeating failed edits on a group. We already rotate groups and revert rounds without gain, and our replay showed the model repeating the same wrong edit even at temperature 0.7. A one-line note "already tried: X, did not help" in the next prompt for that group is cheap. **Confidence:** speculative.

### 2.6 Agentless (arXiv 2407.01489)
- **What it does.** A fixed three-step process on SWE-bench Lite:
  1. Localize the files and lines to change.
  2. Repair with **search/replace edits**, sampling 40 patches per issue.
  3. Select: keep the patches with the fewest regression failures, then those that pass a generated reproduction test, then majority-vote (Sec. 3, 4).
- **Evidence.**
  - 32.00% resolved at $0.70 per issue and 78K tokens, against SWE-agent's 18.33% at $2.53 with 498K tokens (Table 1).
  - Selection ablation: majority vote alone 25.67%, + regression tests 27.00%, + reproduction tests 32.00% (Table 4).
  - If any sampled patch counted, the ceiling would be 42.0%. Gains level off at about 40 samples (Sec. 5.2.2).
- **Mapping to us.**
  - We already use localization (failure groups and the files that render them), search/replace edits and test-based selection. The difference: Agentless samples many candidates and picks one, while we make one candidate per round and keep it only if it helps.
  - The 10-point gap between "best sample" and "selected" shows that selection is the hard part. Our selection signal (pass count on calibrated tests) is unusually good, so more candidates would be well used.
  - See shortlist item 5. **Confidence:** plausible.

### 2.7 CodeMonkeys (arXiv 2501.14723), Large Language Monkeys (arXiv 2407.21787), S* (arXiv 2502.14382), PlanSearch (arXiv 2409.03733)
- **What they do.** Spend more compute at answer time: many parallel attempts (breadth), several iterations per attempt (depth), and a selector.
- **Evidence.**
  - **Large Language Monkeys:** DeepSeek-Coder-V2 goes from 15.9% (1 sample) to 56% (250 samples) on SWE-bench Lite (abstract), measured as coverage, meaning at least one sample is correct.
  - **CodeMonkeys** (SWE-bench Verified, about $2,300 in total):
    - Coverage is 69.8% but the selected result 57.4%, against 45.8% for a random pick. Selection recovers about half of the gap (Sec. 2.3, Table 2).
    - Cost: generating edits is 59.6% and generated tests 19.2% (Table 1).
    - "The first few serial iterations have a large impact". Depth has a ceiling because it "does not help 'stuck' state machines", while parallel attempts give "a fresh start" (Sec. 2.2).
  - **S\*:** breadth plus depth with generated distinguishing inputs for selection. A 3B model beats GPT-4o-mini on LiveCodeBench (abstract).
  - **PlanSearch:** sampling different **natural-language plans** gives more diverse candidates. Pass@200 on LiveCodeBench is 77.0% against 60.6% for repeated sampling (abstract).
- **Mapping to us.**
  - Our run is mostly depth (one version repaired for up to 200 minutes) plus one restart when the first attempt is poor.
  - The literature says the first few repair rounds give most of the gain and that a stuck version needs a fresh start. Our data agrees: after a plateau we see identical answers and rotations without gain.
  - Two concrete options: (a) two first versions in parallel, ship-select the better one by our tests (shortlist item 6); (b) two repair candidates per round at a plateau (shortlist item 5).
  - Both add cost. Item 6 adds generation tokens once, item 5 adds repair tokens. Neither adds wall-clock time, since the extra calls run in parallel, and time is our binding limit on large sites.
  - **Confidence:** plausible. The size of the gain is unknown for us, and the cheap variance check comes first.

### 2.8 SWE-agent (arXiv 2405.15793) and OpenHands / CodeAct (arXiv 2407.16741, 2402.01030)
- **What they do.**
  - SWE-agent designs the agent's tools ("agent-computer interface"): a file viewer showing 100 lines, short search results, and an edit command that **runs a linter and rejects edits with syntax errors**.
  - CodeAct lets the agent act by writing and running code; OpenHands is the open platform built around it.
- **Evidence.**
  - SWE-agent with GPT-4 Turbo on SWE-bench Lite (Table 3): editing with the lint guardrail 18.0%, without it 15.0%; showing the full file instead of 100-line windows 12.7%.
  - After one failed edit, the chance of eventually succeeding drops from 90.5% to 57.2%. Cascades of failed edits are 23.4% of failures (Sec. 5.2).
  - CodeAct: up to 20% higher success than JSON or text actions (abstract).
  - In WebGen-Bench (Table 3), OpenHands with DeepSeek-V3 reached only 9.0%. A general agent framework is not automatically good at app generation.
- **Mapping to us.** **The lint guardrail transfers directly.** Before an edit is accepted (and before a slow test run), run fast static checks: a JSX build and the React rules-of-hooks lint. Reject or immediately re-ask on a violation. That is cheaper than a full test round, and it catches the 12306 "hook after early return" class. See shortlist item 1. **Confidence:** strong.

### 2.9 Why multi-agent systems fail: MAST (arXiv 2503.13657)
- **What it is.** 1,600+ annotated runs of 7 multi-agent frameworks, sorted into 14 failure modes in 3 groups: system design, inter-agent misalignment, and **task verification** (abstract).
- **Mapping to us.** Verification failures (no check, or a check that is too weak) are one of the three main groups. This is the same lesson as VISTA: verification must be mechanical. Already our design principle.

### 2.10 The Debugging Decay Index (arXiv 2506.18403, Jun 2025)
- **Evidence.** "Most models lose 60-80% of their debugging capability within just 2-3 attempts" (abstract). The authors propose clearing the conversation and starting fresh at a computed point. The abstract does not quantify the gain from restarts.
- **Mapping to us.** Each of our repair rounds is already a fresh prompt built from the current failures, not a growing conversation, so the decay does not apply in its stated form. What does apply is the decay on a *version*: the same group stays unfixed across rotations. That supports a fresh attempt over more rounds (2.7). **Confidence:** speculative for us.

---

## 3. Browser feedback, and whether LLM-written tests can be trusted

### 3.1 Accessibility tree or screenshot as what the checker sees
- **Evidence.**
  - EconWebArena (arXiv 2506.08136, Table 5, o4-mini): accessibility tree only 46.9% success; adding raw HTML **drops** it to 36.7%; removing the screenshot drops it only to 44.7%.
  - WebGen-Agent (Table 2): screenshot feedback +0.7 points, GUI-agent functional testing +3.3.
  - TDDev's testing agent reads the accessibility tree, not screenshots (Sec. 3.2).
- **Mapping to us.**
  - Our grader looks elements up by role and accessible name, which is exactly what the accessibility tree contains. **We already attach a Playwright ARIA snapshot** of the page body to each failing test (`helpers.ts`, cut at 2,500 characters in `check.py`).
  - Screenshots add little for a role-based grader. Our vision call only writes short layout notes, which is the right size.
  - Gap: on long pages a 2,500-character snapshot of the whole body can end before the named region the step was scoped to. That is exactly our Stack Overflow ("Edit in Question post") and PrestaShop ("text in Product list") failures. A snapshot of the named region itself (Playwright can snapshot any locator) would show the model what is inside and what is missing (shortlist item 4).
  - **Confidence:** plausible.

### 3.2 GUI agents as testers
- **Evidence.** VLM GUI testers agree with humans 86 to 94% of the time (WebGen-Bench, Table 5). TDDev's tester wrongly failed 5 of 20 correct apps, 3 of them from bad selectors (Sec. 5.1.2). FullStack-Dev's frontend tool is worth 12.7 points (Table 4), but there it is the *only* functional feedback.
- **Mapping to us.** We have something better for our grader: deterministic tests that follow the grader's own lookup rules, calibrated against graded runs.
  - **Do not replace or add a GUI agent as a judge.** It costs many calls per test and is noisier.
  - One narrow use is possible, as a diagnosis tool rather than a judge: when a whole chain is blocked (12306 booking), an exploring agent could report where a user gets stuck. **Confidence:** speculative.

### 3.3 Are LLM-written tests trustworthy?
- **Evidence.**
  - AgentCoder: tests from the code author are 61% correct, from an independent writer 88% (Table 6).
  - app.build: their Playwright suite rejected more good apps than it caught bad ones (Sec. 5.7).
  - CodeMonkeys: generated tests are "(imperfect) verifiers" and can "always report errors, even after a correct codebase edit" (Sec. 2.2, footnote 4).
  - UTGen / UTDebug (arXiv 2502.01619, COLM 2025): there is a trade-off between tests that reveal bugs and tests with correct expected outputs. UTDebug "validates and backtracks edits based on multiple generated UTs to avoid overfitting" (abstract), with +3.17% on HumanEvalFix and +12.35% on a hard MBPP+ split for Qwen2.5-32B.
  - CodeT (arXiv 2207.10397): rank candidates by "dual execution agreement" (a candidate scores well when other candidates pass the same tests). +18.8 points pass@1 on HumanEval for code-davinci-002 (abstract).
  - Mutation-guided tests at Meta, ACH (arXiv 2501.12862): plant small faults ("mutants") and keep only tests that catch them. Engineers accepted 73% of the generated tests (abstract).
- **Mapping to us.** Our tests can be wrong in two directions, and we have been hurt by both:
  - **Too strict, or impossible:** the `set-cookie` read; a duplicate `const` that blocked every check. Our "keep only if the pass count rises" rule is UTDebug's backtracking and limits the damage.
  - **Too lenient:** accepting "button or link" hid about 50 Ctrip grader failures, and 12306 now shows 108 own tests against 90 graded.
  - The literature's tool for the lenient direction is mutation testing. Take a passing app, apply a mechanical fault the grader is known to punish (turn a link into a button, move a control outside its named region, render a name twice, remove a row from the database after a create), and check that our tests fail. A test that still passes is too lenient.
  - This needs no model calls and can run on our recorded builds (shortlist item 3). **Confidence:** plausible. It is the standard method, and our failure history is exactly the gap it closes.

### 3.4 Tests in the generator's prompt (test-driven development)
- **Evidence.** "Test-Driven Development for Code Generation" (arXiv 2402.13521): "including test cases leads to higher success" on MBPP and HumanEval. The abstract gives no figures, and we did not verify numbers.
- **Mapping to us.** Our code generators do not see our tests, because the tests are written in parallel to save time. They do see the plan, with its roles, names and areas, which carries most of the same information. Making generation wait for the tests would add the test writer's time to the critical path. **Not worth it.** Confidence: speculative.

---

## 4. Edit formats, lazy answers and large outputs

### 4.1 Search/replace against unified diff against whole file
- **Evidence.**
  - Aider (official blog, 2023-12-21): for GPT-4 Turbo, switching from SEARCH/REPLACE blocks to unified diffs raised its "laziness" benchmark from 20% to 61% and cut lazy placeholder comments 3 times (12 tasks to 4).
  - Diff-XYZ (arXiv 2510.12487 v2, NeurIPS 2025): "search-replace format performs best for larger models across most tasks", structured unified-diff variants are "slightly weaker", and "smaller open models benefit little from any formatting choice" (abstract).
  - Agentless chose search/replace to avoid regenerating whole files (Sec. 3.2).
- **Mapping to us.** We use search/replace. The Aider result is specific to one 2023 model's laziness, and the 2025 benchmark favours search/replace. Our measured problem is different: long repair answers full of **no-op pairs** (SEARCH equal to REPLACE, 85 to 92% of capped answers in v4).
  - Already handled by our caps and continuation rules. The cheap, mechanical fix (drop no-op pairs, and stop the stream early once N pairs in a row are no-ops) is a tooling change, not a format change.
  - **Do not switch formats.** Confidence: plausible.

### 4.2 Generating large outputs incrementally
- **Evidence.** TDDev (2605.17242, Sec. 6.1 and Table 7): the same tests helped one model in feature-by-feature mode and gave nothing to another, which rewrote the whole app at each feature and overwrote earlier work, at up to 108.7M tokens.
- **Mapping to us.** Our plan → shell once → page modules in parallel → continue cut streams from the last complete line is the stable pattern. Keep it.

---

## 5. Cost-efficient model use

### 5.1 Cascades and routers: FrugalGPT (arXiv 2305.05176) and RouteLLM (arXiv 2406.18665)
- **What they do.** Ask a cheap model first and escalate to an expensive one only when a scorer is unsure (FrugalGPT), or learn which queries need the strong model (RouteLLM).
- **Evidence.** FrugalGPT: matches GPT-4 "with up to 98% cost reduction" (abstract, on classification and QA tasks). RouteLLM: cost cut "over 2 times in certain cases" (abstract).
- **Mapping to us.** There is only one model family on our endpoint, and its strong member (pro) was billed about 4.6 times flash and wrote worse first versions. Pro rounds improved the best version 13 of 23 times in our lanes, against 34 of 79 for flash.
  - A cascade "flash first, pro only on a group flash failed twice" is the only form left. Our v3 run shows the bill risk (pro cost about ¥14 of ¥23).
  - **Do not pursue** unless a later price check changes the ratio. Confidence: strong (our own bill).

### 5.2 Prompt caching
- **Evidence.**
  - "Don't Break the Cache" (arXiv 2601.06007, Jan 2026): caching "reduces API costs by 41-80%" across providers, and caching only the stable system prompt gave the most consistent benefit (abstract).
  - DeepSeek's documentation: caching is on by default and "best-effort". A request hits only if it "fully matches a cache prefix unit". Usage reports `prompt_cache_hit_tokens` and `prompt_cache_miss_tokens`.
- **Mapping to us.** Cached input costs 2% of uncached input on our price list, and we already order prompts stable-first (`key-insights.md` section 4) and record cache hits (`llm.py`).
  - What is left is an audit: per call type (repair, test fix, generation), what share of input tokens was a cache hit in the graded logs? If the repair prompt puts the changing failure list before the large unchanged files, moving it to the end could cut repair input cost noticeably.
  - **Expected effect:** −5 to −15% of cost is a guess, worth +0.5 to +1.5 score points.
  - **Confidence:** plausible, and the audit is free.

### 5.3 "Cheap model plus a strong checker" and reported cost per success
- **Evidence.**
  - Large Language Monkeys and CodeMonkeys (2.7): a cheap model sampled many times plus a selector beats a strong model's single answer, *if the selector is good*.
  - app.build (Table 4): open-weights Qwen3 reached about 70% success at $0.61 per viable app against $5.01 for Claude, inside the same validator scaffolding.
  - Efficient Agents (arXiv 2508.02694, GAIA benchmark): 96.7% of a baseline framework's performance at $0.228 instead of $0.398 per task (as summarized from the abstract and summary pages; the paper's own conclusion contains an unfilled placeholder, so treat the exact multiple with care).
- **Mapping to us.** This is our design: flash only, with calibrated tests as the selector. The literature says the selector, not the generator, is where to invest. That is why the test-audit item (shortlist item 3) ranks high.

---

## 6. Ranked shortlist: ideas worth testing

Expected gains are for the whole six-site run. Score effects use the table at the top. "Free" means no model calls.

### 1. React rules-of-hooks lint and a build check as a gate on every version and every edit
- **Why.** A confirmed bug: `PagePassengers` calls `useMemo` after `if (!ok) return null;` (graded 12306 build b5, `m4.jsx`), so a full page reload throws. Our suite fails "Add passenger with durable identity" on it, and it plausibly breaks the booking chain on reload.
  - The rule is standard (react.dev: "Do not call Hooks after a conditional return statement"; `eslint-plugin-react-hooks` enforces it).
  - SWE-agent's lint-on-edit guardrail was worth 3 of 18 points (Table 3), and app.build uses linting as a validator.
  - The model cannot learn this from a timeout message, but it can fix it in one round from a lint line.
- **Expected gain:** +2 to +15 tests. The low end is the durable-identity tests; the high end applies if reload breaks booking steps. Other sites benefit if they hide the same pattern.
- **Added cost:** about ¥0 (static check), plus perhaps one cheap repair round per site.
- **Risk:** low. Rules-of-hooks has few false positives. Keep it to that one rule plus "the bundle builds"; do not turn on general ESLint, which app.build found slightly harmful.
- **Cheapest experiment (free):** run `eslint-plugin-react-hooks` (rules-of-hooks only) over `frontend/src` of all 12 recorded graded builds (v3 and ArcZenith) and count violations. Then hand-move the one `useMemo` in a copy of b5 and rerun the calibrated 12306 suite and our own 142 tests. If the booking tests turn green, it is decisive.

### 2. Persistence check after our own E2E run: every scenario that "creates" something must leave a database row
- **Why.**
  - FullStack-Bench: the top backend error is a fake success with "No Database Interaction" (34.3%), and the top database error is "Database Empty" (46.7%) (App. F).
  - Our 12306 graded database has passengers but **no order**, while our own tests are 18 above the grader on 12306. If our tests accept a success message without a stored order, the repair loop never sees the problem.
- **Expected gain:** 0 to +30 tests on 12306 (the booking chain is the biggest single block left), and smaller elsewhere.
- **Added cost:** about ¥0 (read SQLite after the run). It would only make the failing groups visible to repairs.
- **Risk:** low to medium. Mapping "scenario creates X" to a table is fuzzy. A generic version (row counts of every table before and after a test that clicked a submit-like button) avoids naming anything.
- **Cheapest experiment (free):** run our own 12306 tests against a copy of graded build b5 and look at `orders` in `app.db` afterwards. If the booking scenarios "pass" and `orders` is still empty, our tests are lenient there and this check is justified. If they fail, the problem is the repair, not the yardstick, and this idea drops.

### 3. Mutation audit of our own test writer (dev-time tool, not a runtime feature)
- **Why.**
  - Our worst surprises came from lenient tests: about 50 Ctrip tests hidden by "button or link", and a 12306 gap of 108 against 90.
  - Mutation testing (Meta ACH; the selection theory in CodeT and UTDebug) is the standard way to measure whether tests catch the faults that matter.
  - We know the grader's fault classes precisely: wrong role, outside the named region, duplicate name (strict mode), text not inside the region, data not persisted, page broken on reload.
- **Expected gain:** indirect. Each lenient test pattern found and fixed in the test-writer prompt or helpers turns a hidden grader failure into a repairable one. +5 to +25 tests over the next run is a guess.
- **Added cost:** ¥0 at run time; development time only.
- **Risk:** low. It changes only our yardstick, and it is verified against graded builds before shipping.
- **Cheapest experiment (free):** a script that applies 5 to 6 mechanical mutations to a passing recorded build (for example graded Keep b4, BookStack b3, Ctrip b2), reruns our own generated tests, and lists tests that still pass. Every such test is a leniency to fix.

### 4. Sharper failure evidence: snapshot the named region (not the first 2,500 characters of the body) and add browser console errors
- **Why.**
  - The self-repair paper: feedback quality is the bottleneck (stronger feedback lifts repair success 2 to 4 times, Table 2).
  - FullStack-Dev: console-aware frontend debugging is worth 12.7 points (Table 4).
  - EconWebArena: the accessibility tree is the useful view (Table 5).
  - Our remaining Stack Overflow and PrestaShop failures are region-scoped lookups ("Edit" in "Question post", text in "Product list", "Store User" in "Global navigation"), where the useful fact is what *is* inside that region. On long pages the current body snapshot may be cut before the region.
- **Expected gain:** +3 to +15 tests (Stack Overflow, PrestaShop, Ctrip tail).
- **Added cost:** a few thousand extra input tokens per repair round, well under ¥0.1 per site at flash input prices.
- **Risk:** low.
- **Cheapest experiment.** (a) Free: in the recorded repair prompts of the graded Stack Overflow and PrestaShop runs, count how often the ARIA snapshot was cut before the region the failing locator names. (b) About ¥0.3: replay 4 to 5 repair rounds from the recorded best Stack Overflow version, with and without the region snapshot, and compare rounds that gained.

### 5. Two repair candidates per round on large specs once progress stalls (parallel, select by pass count)
- **Why.**
  - Agentless and CodeMonkeys: sampling several patches and selecting with tests beats one patch. Agentless's best-sample ceiling is 42% against 32% selected (Sec. 5.2.2).
  - Self-repair: breadth beats depth (Fig. 5).
  - Our selector (pass count on calibrated tests) is strong, and on large sites the 200-minute budget is what binds, so parallel candidates buy more attempts in the same time.
  - Use two *different* groups (or the same group with a different evidence view), not two temperature samples. Our replay showed temperature alone gave identical wrong edits.
- **Expected gain:** +5 to +20 tests on the four large sites.
- **Added cost:** repair output is most of our spend, so +¥1.5 to +¥3 per run. That needs about +4 to +8 tests to break even, and +20 tests at +¥3 is worth +3.4 points.
- **Risk:** medium. Never merge files from two answers (`key-insights.md` section 5). Apply candidate A; if it gains, test candidate B on top in the next check, or keep only the better one.
- **Cheapest experiment (about ¥1 to ¥2):** replay 6 rounds from the recorded best PrestaShop and Stack Overflow versions, single against double candidates. Measure tests gained per round and per yuan.

### 6. Two first versions in parallel, keep the better one (instead of a restart only when the first is poor)
- **Why.** Large Language Monkeys and CodeMonkeys: breadth gives a fresh start that depth cannot. PlanSearch: diversity comes from different plans. On large specs the first version's pass count may vary a lot between runs.
- **Expected gain:** 0 to +20 tests. This depends entirely on the run-to-run variance of first versions.
- **Added cost:** one extra generation pass (plan and modules) per large site, roughly +¥0.5 to +¥1.5 per run (an estimate; measure it from logs). No extra time, since it runs in parallel.
- **Risk:** medium. Two full test runs before repairs start add check time.
- **Cheapest experiment (free first):** from our existing lanes and graded runs (v2, v3, ArcZenith lanes and builds), tabulate the first-check pass count per site. A spread of 20 or more tests on the same site makes this worth a paid lane; a spread under 10 means drop it.

### 7. Cache audit of repair and test-fix prompts
- **Why.** Prompt caching cuts cost 41 to 80% in agent workloads (arXiv 2601.06007). DeepSeek caches only identical prefixes and reports hits per call.
- **Expected gain:** 0 tests, −5 to −15% cost, +0.5 to +1.5 points.
- **Added cost:** none.
- **Risk:** very low.
- **Cheapest experiment (free):** sum `prompt_cache_hit_tokens` against the miss tokens per call type from the graded or lane logs. If the repair hit rate is under about 70%, move the changing parts of the repair prompt to the end.

---

## 7. Ideas we would explicitly not pursue

| Idea | Why not |
|---|---|
| Role-play multi-agent pipelines (MetaGPT, ChatDev, MapCoder-style) | E2EDev Table 3: 0 to 5% for MetaGPT and ChatDev below a single prompt at 11 times the cost on web projects. Our ArcFable confirmed it at our prices. |
| A VLM GUI agent or screenshot critic as the judge | It agrees with humans only 86 to 94% of the time, and up to 25% of correct apps fail in TDDev. Screenshot feedback added +0.7 points in WebGen-Agent. Our deterministic, grader-calibrated tests are a better judge for a role-based grader. |
| Tree search (LATS, MCTS over edits) | Evidence is function-level only, and each node needs a minutes-long app test run. The cost explodes with no web-app result. |
| A stronger model for generation, or a pro cascade | Our own bill: pro at about 4.6 times flash, worse first versions. FrugalGPT and RouteLLM assume a cheap and a strong model with a reliable scorer. Only "pro on twice-failed groups" remains, and v3 showed its bill risk. |
| Temperature resampling of the same repair prompt | Our replay: identical wrong edits, no gain. Self-repair: more repairs per draft are "not worth the additional cost". Diversity must come from a different input (group, evidence, plan), not from the sampler. |
| Switching to unified diff or whole-file edits | The 2025 Diff-XYZ result favours search/replace for capable models. Aider's unified-diff gain was about one 2023 model's laziness. Our real issue (no-op pairs) is fixed by tooling. |
| More prompt rules for detail mistakes | WebApp1K analysis: "prompt engineering shows limited efficacy". Our own history: checks beat rules every time. |
| Fine-tuning or reinforcement learning (WebGen-LM, Step-GRPO, FullStack-Agent training) | Not possible: we can only call the given endpoint. |
| A general ESLint or unit-test gate | app.build: removing ESLint and unit tests slightly raised viability. Keep only targeted rules with near-zero false positives (rules-of-hooks, build passes). |
| Feeding our generated tests to the code generators | It would put the test writer on the critical path. The plan already carries roles, names and areas. Evidence is only function-level (arXiv 2402.13521). |

---

## 8. Caveats

- Almost none of these papers use our setting: a hidden, strict role-and-name Playwright grader, deepseek-flash with thinking off, and Gherkin specs of 16 to 97 leaves. Function-level results (HumanEval, APPS, LiveCodeBench) and SWE-bench results (repair of existing repos with GPT-4-class models) tell us about mechanisms, not about effect sizes for us.
- The closest settings are E2EDev (Gherkin, browser steps), WebGen-Bench / WebGen-Agent / FullStack-Bench (whole web apps, DeepSeek and Qwen models), TDDev (requirement tests run in a browser) and app.build (validators around generation). Their lessons are mostly ones we have already learned and built in, which is reassuring: the remaining gains are in the yardstick (items 2 and 3), cheap static gates (item 1), evidence quality (item 4), and spending breadth where time binds (items 5 and 6).
- Numbers we could not verify: per-category percentages in E2EDev's Figure 5 (only raw counts in Table 11 were readable); the exact cost multiple in Efficient Agents; any numbers in the ProjectEval, DevEval and Interaction2Code abstracts (none given there).

---

## Sources

- WebGen-Bench: https://arxiv.org/abs/2505.03733 , https://arxiv.org/html/2505.03733v2
- WebGen-Agent: https://arxiv.org/abs/2509.22644 , https://arxiv.org/html/2509.22644v1
- FullStack-Agent / FullStack-Bench: https://arxiv.org/html/2602.03798 , https://arxiv.org/abs/2602.03798v1
- E2EDev: https://arxiv.org/abs/2510.14509 , https://arxiv.org/html/2510.14509v4
- TDDev: https://arxiv.org/abs/2509.25297v1 , https://arxiv.org/html/2605.17242v1
- app.build: https://arxiv.org/abs/2509.03310 , https://arxiv.org/html/2509.03310v2
- VISTA: https://arxiv.org/abs/2605.26144
- Web-Bench: https://arxiv.org/abs/2505.07473 , https://arxiv.org/html/2505.07473v1
- ArtifactsBench: https://arxiv.org/abs/2507.04952
- Design2Code: https://arxiv.org/abs/2403.03163
- Interaction2Code: https://arxiv.org/abs/2411.03292
- WebApp1K: https://arxiv.org/abs/2408.00019 ; analysis: https://arxiv.org/abs/2409.05177
- DevEval (DevBench): https://arxiv.org/abs/2403.08604
- ProjectEval: https://arxiv.org/abs/2503.07010
- MetaGPT: https://arxiv.org/abs/2308.00352
- ChatDev: https://arxiv.org/abs/2307.07924
- AgentCoder: https://arxiv.org/abs/2312.13010 , https://arxiv.org/html/2312.13010v3
- AlphaCodium: https://arxiv.org/abs/2401.08500
- MapCoder: https://arxiv.org/abs/2405.11403
- CodeT: https://arxiv.org/abs/2207.10397
- Self-Debugging: https://arxiv.org/abs/2304.05128
- Is Self-Repair a Silver Bullet?: https://arxiv.org/abs/2306.09896 , https://arxiv.org/html/2306.09896v5
- Reflexion: https://arxiv.org/abs/2303.11366
- LATS: https://arxiv.org/abs/2310.04406
- Agentless: https://arxiv.org/abs/2407.01489 , https://arxiv.org/html/2407.01489v2
- SWE-agent: https://arxiv.org/abs/2405.15793 , https://arxiv.org/html/2405.15793v3
- CodeAct: https://arxiv.org/abs/2402.01030
- OpenHands: https://arxiv.org/abs/2407.16741
- CodeMonkeys: https://arxiv.org/abs/2501.14723 , https://arxiv.org/html/2501.14723v2
- Large Language Monkeys: https://arxiv.org/abs/2407.21787
- S*: https://arxiv.org/abs/2502.14382
- PlanSearch: https://arxiv.org/abs/2409.03733
- MAST (Why Do Multi-Agent LLM Systems Fail?): https://arxiv.org/abs/2503.13657
- Debugging Decay Index: https://arxiv.org/abs/2506.18403v2
- UTGen / UTDebug: https://arxiv.org/abs/2502.01619
- Mutation-Guided LLM-based Test Generation at Meta (ACH): https://arxiv.org/abs/2501.12862
- Test-Driven Development for Code Generation: https://arxiv.org/abs/2402.13521
- EconWebArena: https://arxiv.org/html/2506.08136v2
- Aider unified diffs: https://aider.chat/2023/12/21/unified-diffs.html
- Diff-XYZ: https://arxiv.org/abs/2510.12487v2
- FrugalGPT: https://arxiv.org/abs/2305.05176
- RouteLLM: https://arxiv.org/abs/2406.18665
- Don't Break the Cache: https://arxiv.org/abs/2601.06007
- Efficient Agents: https://arxiv.org/abs/2508.02694v1 , https://huggingface.co/papers/2508.02694
- DeepSeek context caching: https://api-docs.deepseek.com/guides/kv_cache
- React Rules of Hooks: https://react.dev/reference/rules/rules-of-hooks
