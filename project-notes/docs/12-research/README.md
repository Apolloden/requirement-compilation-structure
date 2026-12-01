# Research: how others build web-app agents, and what is worth taking (2026-12-01)

Question: are we stuck in a local minimum? What do recent papers and real open-source builders do that we do not, and which of those ideas would reliably raise our score?

| File | What it is |
|---|---|
| `papers.md` | About 45 papers (2023 to 2026): web-app benchmarks (WebGen-Bench, FullStack-Bench, E2EDev, TDDev, app.build, Web-Bench, VISTA), repair and test-time-scaling methods (Agentless, CodeMonkeys, SWE-agent, self-repair), trust in LLM-written tests, edit formats, cost. Every number names its table or section. |
| `github-practice.md` | Source survey of 14 builders and agents (bolt.diy, Lovable/Open Lovable, v0, Dyad, aider, OpenHands, Cline/Roo, gpt-pilot, screenshot-to-code, e2b fragments, ...), vendor guidance, the public ARC-Bench repo, a hackathon ARC-Bench agent and 11 public forks of the starter. |
| `README.md` | This file: the free checks run today on our own recorded runs, and the verdict. |

## 1. The situation this verdict is written for

The graded target is no longer the six practice sites. `docs/11-arctree/plan.md` (written today by the agent working on ArcTree) says the final leaderboard counts only the two hidden tasks, GitHub and Spreadsheet (200 tests). The leader has 122.41 (181/200, ¥3.53). ArcZenith scored GitHub 8/100. The ZIP is due Wednesday about 14:00. ArcTree's plan already covers the main cause it found: since Nov 25 the specs have no `"Name"(role=x)` markers and no "Seed prerequisites" blocks, so ArcZenith reads 0 role names and 0 seed lines. So each idea below is judged by one question: **does it add something ArcTree does not already have, and is it safe to build before Wednesday?**

## 2. The short answer

1. **We are not in a local minimum of architecture.** The papers and the builders converge on what we already have: one plan, parallel generation from a fixed template, tests from the requirement text run in a real browser, a repair loop that keeps the best version and reverts rounds without gain, and mechanical checks instead of prompt rules. The closest published setups measure it. In WebGen-Agent's build-up, execution feedback alone lifts DeepSeek-V3 from 20.8% to 45.9%; screenshot critique adds 0.7 points and a GUI agent 3.3 (`papers.md` 1.2). In E2EDev, which uses Given/When/Then scenarios in a browser, MetaGPT scores 0 to 5% and ChatDev scores below a single prompt at 11 times the cost (1.4). Multi-agent role pipelines, VLM judges, tree search and a stronger model all lose in the literature, and all lost in our own runs.
2. **Nothing found here will "without a doubt" take us to the top of the leaderboard.** The gap from about 3.7 to 122 comes from the new input format (GitHub 8/100), and ArcTree's C1 to C4 address it. Every research idea below is worth a few tests at best, and some only on certain sites. Anyone claiming a certain gain from a technique measured on another benchmark and another model is guessing.
3. **Three additions are cheap, generic and cannot lower the pass rate**, and they fit into files ArcTree is already changing. These are worth doing before Wednesday (section 4, "Do now").

## 3. Free checks run today (recorded runs only, no model calls, nothing in the agent changed)

| Check | Result | What it means |
|---|---|---|
| **Does our yardstick see the 12306 booking failure?** (`papers.md` idea 2: a database check after our tests) | In the shipped version `a1c-r16` (108/142 own), **our own tests already fail the whole chain**: "Select and configure booking passenger", "Confirm order and reach payment", "Pay and persist upcoming state", both cancellations, the unpaid-order views. "Add passenger with durable identity" fails too (the hook bug). | The yardstick was not lenient here. The repairs saw the failure for about 35 rounds and could not fix it. **A database persistence check adds nothing on 12306: dropped.** The cause has to be visible to the repair, which points to runtime errors (below). |
| **Do scenario tests record browser crashes?** | No. Only `template/harness/tests/smoke.spec.ts` listens to `pageerror` and API 5xx responses. Scenario failures show the locator error and a cut ARIA snapshot. | A React crash ("Rendered more hooks than during the previous render") shows up as "element not found", so the model edits the wrong thing. This matches the hackathon team's lesson and Lovable's and Dyad's design (`github-practice.md` 9.2). |
| **Where does the money go?** (ArcZenith graded, six sites, list prices) | ¥8.88 at list prices (billed ¥13.54). Repair calls are **66%**, and **uncached repair input alone is ¥3.96 (45%)**. Repair input is 71% cached; frontend and test calls are 89 to 90% cached. | `prompts/repair.md` puts `{{previous_note}}`, which changes every round, **before** the files. Everything after it misses the cache. The files change between rounds as well, so the gain is partial. ArcTree's parallel branch calls (C5) will multiply repair input, which makes this matter more. |
| **How much do first versions vary?** | Same run, same spec: Ctrip first check 21 then 58 after the restart; Stack Overflow 2 then 12. Across our runs: BookStack 9 to 34 of 35, Keep 3 to 32 of 33, 12306 25 to 51. | Breadth (two first versions in parallel) has real signal. The restart already buys part of it, though sequentially. ArcTree lists it as out of scope before Thursday, and that is right: it doubles generation and adds check time. |
| **Harness timeouts** | 15 s per test, 6 s expect timeout, 4 workers (`playwright.config.ts`). The grader: 10 s per whole test, 1 worker, no retries (`code-philia/arc-bench` `playwright.config.cjs`). | The survey's "30 s" was wrong and is corrected in `github-practice.md`. The remaining gap is small; ArcTree C4 already sets it deliberately. |

## 4. Verdict

### Do now (fits ArcTree before Wednesday; cannot lower the pass rate; generic)

| # | Change | Why (evidence) | Cost | Expected effect | Confidence |
|---|---|---|---|---|---|
| R1 | **Runtime errors in every failing scenario's evidence.** A fixture in `helpers.ts` records `pageerror`, `console.error` and API responses ≥ 400 (method, path, status, first 200 characters) per test, deduplicated, at most 5 lines per failure group in the repair prompt. | Scenario tests are blind to crashes (section 3). FullStack-Dev: console-aware frontend debugging is worth 12.7 points (`papers.md` 1.3). Every serious builder sends these to the model (`github-practice.md` 9.2). A spreadsheet app is mostly client-side logic, where a thrown error is the usual failure. | About 100 to 300 input tokens per group, under ¥0.05 per site. | Turns "element not found" into the actual exception. The size is unknown: a few tests per site, more if a crash blocks a chain. | Plausible to strong. It only adds information. ArcTree is rewriting `helpers.ts` in C4 anyway. |
| R2 | **Hook-order check in the static check:** a hook call after a conditional `return` in a component is reported like the other static issues. Narrow regex first; full `eslint-plugin-react-hooks` only if it installs reliably on the runner. | A confirmed bug in graded 12306 (`PagePassengers`, `useMemo` after `if (!ok) return null;`). React forbids it, and it crashes on reload. SWE-agent's lint guardrail was worth 3 of 18 points (`papers.md` 2.8). v0 credits deterministic fixers with a double-digit gain (`github-practice.md` 3.4). Already listed as "Next" in `9-arczenith/README.md` section 6. | None (no model call). | Fixes one crash class early. Found in 1 of 6 ArcZenith builds, so the gain is uneven. | Strong that it is correct, unknown how often it fires on the hidden tasks. |
| R3 | **Cache order in the repair prompt:** move `{{previous_note}}` (and anything else that changes every round) after the files, and keep the file order stable. | Uncached repair input is 45% of list cost (section 3). DeepSeek caches only identical prefixes. Caching study: 41 to 80% cost cuts in agent workloads (`papers.md` 5.2). | None. | Cost only. A guess: −5 to −15% of the bill, about +0.5 to +1.5 score points. | Plausible. Risk is near zero. |

R1 and R3 touch `helpers.ts`, `check.py` and `prompts/repair.md`, which the agent building ArcTree is editing right now (uncommitted). **Hand them to that session rather than editing in parallel.**

### Worth testing after Wednesday (real signal, but not safe to build and verify in a day)

| Idea | Why | Cheapest test |
|---|---|---|
| Two first versions in parallel, keep the better | Large first-check spread (section 3). Best-of-N with a good selector is the most reliable gain in the literature (Agentless, CodeMonkeys, OpenHands +5.8 with 5 rollouts) | Generate two first versions of one large spec from the same plan; drop the idea if they differ by fewer than 5 tests |
| A snapshot of the named region instead of the first 2,500 characters of the page | The remaining region-scoped failures (Stack Overflow "Question post", PrestaShop "Product list") are about what is inside that region, and a cut body snapshot can miss it | Free: count how often recorded repair prompts cut the snapshot before the named region |
| Final check with the grader's settings (1 worker, 10 s) | Own tests ran 18 above the grader on 12306 | Rerun own tests on b5 and b6 with `--workers=1 --timeout=10000` |
| Short widget recipes (menu, tabs, dialog, combobox) attached by keyword to generation prompts | The hackathon team found optional guides "were never read"; v0 injects guidance by detected intent | One paid first-version regeneration, compared with the recorded first check |
| A 200-token diagnosis call for a group that failed twice | aider architect/editor +3 to 4 points with the same model | Replay three stuck rounds by hand |
| `...` elision in SEARCH blocks | Lovable and aider allow it; long and no-op SEARCH blocks were a measured waste | Count failed and long SEARCH blocks in recorded answers first |

### Do not do (evidence against, ours or published)

Multi-agent role pipelines (E2EDev, our ArcFable). A VLM or GUI agent as judge (wrong 6 to 14% of the time, and a quarter of correct apps wrongly failed in TDDev). A stronger model or routing (our bill: pro about 4.6 times flash, worse first versions). Tree search. Temperature resampling (our replay: identical wrong edits). Switching away from SEARCH/REPLACE (DeepSeek writes it correctly 97 to 99.6% of the time on aider's leaderboard). A general ESLint gate (app.build: slightly harmful). Playwright's "healer" that rewrites tests to match the app (it would hide grader failures). A database persistence check (refuted on 12306 today). A mutation audit of our test writer (replaced by the real public suites, which ArcTree already uses through `grade_real.py`).

## 5. Integrity notes

- **The real grader suites of the six practice sites are public** (`github.com/code-philia/arc-bench`). ArcTree already uses them to measure. The hidden tasks (`arc-bench/github`, `arc-bench/sheet`) sat in that repo's history until Nov 29. Our survey cloned with depth 1 (one commit, six practice folders only) and read nothing hidden. Keep it that way, and measure with the suites without tuning prompts to them.
- `github-practice.md` cites a third-party collection of extracted system prompts (Lovable, Same.dev) as **unverified** evidence, marked where used. Nothing in this verdict depends on those alone.
- Other teams' public forks and the hackathon agent are described at the architecture level only. Check the course rules before borrowing anything concrete.
