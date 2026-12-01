# Manuscript: mid-term presentation (19 Nov 2026)

**At most 5 minutes, then 3 minutes of questions.** Each slide has two parts:
- **Say:** the exact words, written to be read aloud. All "Say" parts together are about 700 words: about 4 min 40 s at 150 words per minute.
- **Under the hood:** what really happens, so you understand what you say and can answer questions. Not read aloud.

Speakers: **Fangxing** reads slides 1 to 6 (title, our journey, the task, the baseline, ArcFable, ArcFlash). **David** reads slides 7 to 11 (architecture, recipe, results, future work, thank you). Slide numbers are the ones in the footer. The yellow rubric boxes on the slides repeat each slide's time and goal; set `\rubrfalse` in `main.tex` before presenting.

---

## 1. Title (Fangxing)

**Say:**
> Hello, we are Fangxing and David. Our project is ArcZenith, a compiler agent that turns a requirements document into a working, tested website.

---

## 2. Our journey (Fangxing)

**Say:**
> Here is our journey in one picture. On the left, one task, BookStack, solved by our four agents: the course baseline scored 9.75, our final agent 130. On the right, our seven graded runs on all six sites: from 68 to just over 100, with two setbacks along the way. Let us show what each step changed, and why.

**Under the hood:**
- The slide is a teaser: it shows the destination before the story. The score is explained on the next slide; here it is enough to say "higher is better".
- Left chart: the same task (BookStack, 35 tests). The fastest version (ArcFlash, 3.8 min) is not the best; ArcZenith took 48 min and scored higher. Runtime is not part of the score.
- Right chart, the two dips: v3 ran on a very slow endpoint and hit our time limit before any repair ran; Laser 3 had one test file that did not load, so every local exam ran zero tests and it repaired blind for over two hours. Both became rules (time limits measured on a slow endpoint; a test file that does not load is skipped and gets a small fix call).
- "Flash, v3, v4, Laser, Laser 2, Laser 3" are the versions between ArcFlash and ArcZenith (backup slide 1 has every number).

---

## 3. The task (Fangxing)

**Say:**
> The input is a requirements file and a few screenshots. From that, the agent builds a full web app: frontend, backend and database. ARC-Bench deploys it and runs hidden browser tests: 515 tests on six websites we never see in advance. The score is the pass rate divided by a small cost penalty. Doubling the pass rate doubles the score; halving the cost adds only seven percent. So we spend money where it buys passed tests.

**Under the hood:**
- The "hidden browser tests" are Playwright tests. They click through the app like a user: they find a button or link by its role and its exact visible name, type into fields and check what appears.
- Formula: r = cost ÷ (¥0.40 × tests passed). Each passed test earns a budget of ¥0.40; r below 1 means we spent less than that budget. Score = pass rate ÷ r^0.1 (or r^0.2 if over budget). Because of the small exponent, cost barely moves the score.

---

## 4. Baseline (Fangxing)

**Say:**
> We started from the course baseline. It works like a classic compiler: eleven passes in a row, each handing its file to the next. On BookStack it passed only 4 of 35 tests. One network error in pass three lost a single requirement, and four later passes crashed on the gap: one small error cost 31 tests. Two more problems: our own checks passed while the grader failed, and half the money went into the last pass.

**Under the hood: the 11 passes (cheat sheet)**
A **design pass** (blue) asks the model for JSON, checks it in code and sends errors back, up to 10 tries. A **build pass** (grey) lets the model read and edit files, runs real checks or tests after each edit, and repeats until they pass.

| Pass | Kind | What it does |
|---|---|---|
| 00 init | no model | copies the app template (`package.json`, `deploy.sh`, `frontend/`, `backend/`) into the output folder |
| 01 read spec + images | model + vision | parses the YAML into a requirement tree; a vision model describes each screenshot |
| 02 DB schema | design | designs the database tables and fields |
| 03 DB obligations | design | per requirement: which fields it must read or write. **The network error (HTTP 503) hit here** |
| 04 DB build | build | writes the table definitions and seed data |
| 05 API design | design | API contracts: method, path, request and response per requirement |
| 06 API build | build | writes HTTP tests first, then Express code until they pass |
| 07 UI design | design | the UI tree of each page: elements, names, routes |
| 08 UI build | build | writes the React pages, checked by page tests in a browser |
| 09 events design | design | event handlers: click → handler → API call → screen update |
| 10 events build + acceptance | build | implements the handlers and runs browser acceptance tests per requirement |

- The three red boxes in plain words:
  1. **Errors cascade:** passes depend on each other's files, so one gap spreads. The 503 cost 1 requirement directly and 31 tests through the crashes.
  2. **Checks agree with us:** our checks tested our own design (hidden test IDs, database inserts); the grader tests the requirement (visible names, clicks through the UI). Our checks: 8/8. Grader: 2/12.
  3. **Money in one pass:** pass 10 (wiring every button plus its own browser tests) took 49 % of the money, with little to show for it.
- If asked how strict the grader is: a test says "click the link named Books". If the page has two such links (header and breadcrumb), Playwright refuses to guess and the test fails. Our smoke test now checks for this (slide 8).

---

## 5. ArcFable (Fangxing)

**Say:**
> Our first step, ArcFable, improved the baseline instead of replacing it. We replaced its five design passes with one plan of the whole app, so every page uses the same names. That quadrupled the result to 16 of 35, but it cost 21 yuan and six hours, because the expensive build passes were still there.

**Under the hood:**
- Passes 00, 01, 04, 06, 08 and 10 stayed exactly as in the baseline. Passes 02, 03, 05, 07 and 09 were replaced by one plan stage: a data plan (tables, API list) and a UI plan (pages, one shared header, a "naming table" of every control the requirements name), then small workers per requirement group, then a contract check in code. It wrote the same five design files, so the old build passes could run on it.
- Local checks passed: the small BookStack spec 12/12, the sample site 6/6. Graded on full BookStack: 16/35, ¥21.40, 370 min, score 35.91.
- Why we stopped: on the small spec it made 238 model calls, and pass 10 alone made 124 of them (64 % of the tokens). The plan fixed consistency, but the cost lived in the part we had not touched.
- Before ArcFable we made two smaller rounds of fixes to the baseline (wait out network errors, shorter loops, grader-style checks). Both scored 2/12 on the small spec. Mention only if asked.

---

## 6. ArcFlash (Fangxing)

**Say:**
> So we rebuilt from scratch: ArcFlash. One call plans the app, the code is written in parallel, the app is tested in a real browser, and a few rounds repair the failures. BookStack took under four minutes, with 29 of 35 tests. But our code and our tests came from the same model and the same reading of the spec, so they made the same mistakes and agreed. PrestaShop scored zero. David shows how we fixed that.

**Under the hood:**
- ArcFlash copied what the leading teams did: generate in one go, check the whole app at once, repair briefly, restart if needed.
- The test writer already saw only the requirements, not the plan. That was not enough, because it shared the model's misunderstanding of the spec's notation.
- **Correlated errors** is the failure type: a checker built from the same source as the thing it checks cannot catch the mistakes they share. It is not naive planning: the plan was fine; both sides misread one convention. The spec said `"Global navigation"(role=navigation)`. The app drew a generic box with that name, and our tests looked for exactly that box, so they passed. The grader looked for a real navigation element, did not find it, and failed every PrestaShop test (0/86).
- Six-site result: 290/515, score 68.44, ¥16.49.

---

## 7. Architecture (David)

**Say:**
> This is our final agent, ArcZenith. ArcFlash taught us that tests written alongside the code share its mistakes. So we turned the tests into an exam. Like a teacher's exam, it is written first, from the spec alone, before any code exists, and it is marked the way the grader marks, in a real browser. Then comes the compiler: one call plans the app, Settle corrects the plan with fixed rules, and up to eight calls write the code. Then the agent loop: the app takes the exam, the three biggest failures are fixed, and it retakes the exam after every fix, keeping the best version.

**Under the hood: why we call it an exam**
- In ArcFlash the boxes were called "Test writer" and "Test". The name "test" hid the problem: those tests were a self-check, made by the same model from the same reading of the spec as the code, so they passed when the code was wrong (PrestaShop: our tests passed, the grader gave 0/86).
- An exam has three properties a self-check lacks, and ArcZenith's tests have all three:
  1. **Written by someone who does not see the answer.** The exam is written from the requirements only, before the plan or any code exists. It cannot copy a plan mistake.
  2. **Marked by the examiner's rules, not the student's.** Our exam uses the grader's conventions, fixed in code and in the test helpers: find an element by role and exact visible name, create data through the pages (never by writing to the database), a stated role such as `(role=navigation)` must be that real element. That is what fixed PrestaShop: 0/86 → 68/86.
  3. **Retaken until passed.** After every fix the whole exam runs again, and a fix that lowers the mark is undone.
- **"In a browser":** the grader runs Playwright in a real browser, so the exam does too. A page that crashes, a button that never appears or a link that is a button counts as a fail, exactly as at the grader.

**Under the hood: each box**
- **Write exam:** 1 model call per 20 scenarios. It turns each Given/When/Then scenario into a Playwright test.
- **Plan:** 1 call. Tables, seed rows, API, pages, every named control with its role, and page modules of up to 6 pages.
- **Settle:** plain code edits the plan before any code is written. "X in / within / from Y" puts X inside region Y; a role the spec states is kept; a layout button named like a page becomes a link to that page; seed rows are copied from the spec, not from the model.
- **Code:** backend, app shell and page modules, up to 8 calls at the same time. An answer cut off by the endpoint is continued from its last complete line.
- **Exam:** one exam run takes 2 to 7 minutes (its five steps: slide 8).
- **Fix:** one call per round. Failures are grouped by the step they share; the 3 largest groups are sent with the relevant code; the answer is small search/replace edits (max 8k tokens), not whole files.
- **Restart (dashed arrow):** after the first attempt (up to 14 fix rounds), if the best version passes under 50 % of its own exam and time and money allow, it plans again from scratch, once. In the graded run Ctrip (69 of 152) and Stack Overflow (17 of 66) restarted, and both improved a lot (to 139 and 44).
- **Stop:** it keeps fixing the best version until all tests pass, 200 minutes are used, or 10 rounds in a row bring no gain. Keep stopped at 100 % after 45 min; Ctrip used the full time.
- **Compiler vs agent:** the left half is a compiler (a source language, an intermediate plan, fixed passes in code, code generation). The right half is an agent: it acts, observes the result in a browser and decides what to fix. Strictly speaking, the order of steps is fixed in our code, so it is an "agentic workflow"; we chose that because it is cheaper and easier to debug than letting the model steer.

---

## 8. Recipe (David)

**Say:**
> The recipe in two points: one cheap model, DeepSeek-flash without thinking, because a stronger one cost more and scored lower; and rules in code that never name a site. One exam run goes from cheap to expensive. Static checks read the code without running it, in under a second. The smoke test opens every page once: does it load without crashing? The browser scenarios are the exam itself: whole user stories, clicked through like the grader does.

**Under the hood: the five steps of one exam run**
The three kinds of check differ in **how much they run** and **who wrote them**:

| Step | Runs the app? | Written by | What it checks | Example it catches |
|---|---|---|---|---|
| 1 Static checks | no, reads the files (< 1 s, no model) | us, plain code (`check_static.py`) | the code against the plan: every file exists; every API the frontend calls exists in the backend; every planned API is implemented; every planned button or link name appears in the code; seed rows, regions and roles; `node --check` for syntax errors | a page calls `POST /api/orders`, but the backend has no such route |
| 2 Build | compiles only | — | `npm run build` (the frontend bundle) | a missing import |
| 3 Start | starts the server | — | the server starts on a free port with an empty test database and answers `/api/health` | the backend crashes at start |
| 4 Smoke test | yes, a browser | us, one fixed test for any app (`smoke.spec.ts`), with the page list from the plan | every page without a parameter in its address is opened once, directly: no JavaScript error, no server error (5xx), something rendered, and no planned name appears twice (two "Books" links break the grader's click) | a white page; an `undefined` variable on render |
| 5 Browser scenarios | yes, a browser | the model, from the spec only ("Write exam") | the exam: whole user stories, as the grader runs them (log in → add a passenger → see it in the list) | the passenger is saved but never shown |

- **Static vs smoke:** static checks never start anything, so they are instant but can only see the text of the code. The smoke test runs the real app but only asks "does every page open?", the same question for every app.
- **Smoke vs scenarios:** the smoke test is shallow and generic (one visit per page, no clicks). The scenarios are deep and specific (many clicks per test, written for this spec).
- **Why cheapest first:** a build that fails or a server that does not start ends the run, and the fix round gets that one precise error instead of 100 browser failures with the same cause. Static issues do not stop the run; they are sent to the fix round along with the browser results.

**Under the hood: the rest of the table**
- The table is for questions; each row is one box of the architecture.
- Stronger model: in one version we used DeepSeek-pro with thinking for the fix rounds. It cost about ¥14 of a ¥23 run (about 4.6 times flash for the same tokens) and that version scored 81.88, below the 90.19 before it.
- Temperature 0.2 keeps answers stable; when a fix prompt repeats itself exactly, it is raised to 0.7 so the model tries something different.
- Typical site: 41 to 98 model calls, ¥0.52 to ¥3.53.

---

## 9. Results (David)

**Say:**
> Here are all four agents. ArcZenith passed 403 of 515 hidden tests, 78 percent, for thirteen and a half yuan: a score of 100.24. Against ArcFlash, PrestaShop went from zero to 79 percent, and Ctrip from 53 to 86.

**Under the hood:**
- 12306 (90 vs 108) and Stack Overflow (48 vs 50) are below ArcFlash. 12306 is a long chain (log in → add passenger → search → book → confirm → pay): one broken step fails every test behind it, and it is our most variable site (49 to 108 across runs).
- r = 13.54 ÷ (0.40 × 403) = 0.084: we spent about a twelfth of the budget the formula allows.

---

## 10. Future work (David)

**Say:**
> Two plans for the future. First, fewer fixed rules. Most of our rules were added after a failure on one of these six sites, so they may fit these specs rather than websites in general. We will keep the rules that follow from the spec format and check on new specs that the score holds. Second, spend more. We pass 78 percent but use a twelfth of the budget the formula allows; doubling the spend pays off with 27 more tests. And on 12306, no test ever completed a booking: that chain is our biggest single loss.

**Under the hood:**
- **1 Fewer fixed rules.** Settle and the static checks hold hand-written rules, for example "a control 'from Y' goes inside region Y" or "a layout button named like a page becomes a link". Most came from reading a graded run where one of the six sites failed. Each is written on the spec format, never on a site name, but the six sites are both what we improved on and what we are scored on (like tuning on the test set). Plan: sort the rules into those that follow directly from the spec notation (keep: a stated `(role=navigation)` must be a navigation) and those that guess a convention one site happened to use (drop, or replace by a check the exam already does). Then measure on specs we never tuned on. So far we have one such held-out spec (a clinic app), which scored 15/16 on an earlier version.
- **2 Spend more of the budget.** The formula allows ¥0.40 × 403 = ¥161; we spent ¥13.54. Score = (tests ÷ 515) ÷ r^0.1 with r = cost ÷ (0.40 × tests), which simplifies to: score grows with tests^1.1 and falls with cost^0.1. Spending k times more keeps the score equal when tests grow by k^(1/11): ×2 → 430 tests (+27), ×3 → +43, ×4 → +55. Ideas: more fix rounds on the long sites (Ctrip and 12306 used the full 200 min); two plans built in parallel, each taking the exam, keeping the better one (the same site moves 5 to 10 tests between runs, so picking the better of two catches that spread). Caution: money must buy tests. A pricier model alone did not (DeepSeek-pro version: more cost, lower score).
- **3 Long chains.** 12306 holds 52 of our 112 failures. The graded database shows 45 passengers added and 0 orders: no test got through booking. One cause we found: the passenger page returns early (`if (!ok) return null`) before calling a React hook. React needs the same hooks on every render; after a reload the first render returns early, the next calls one more hook, and React throws. A static check can find this pattern, and a fix round could aim at the first broken step of a chain instead of the largest group.

---

## 11. Thank you (David)

**Say:**
> From 9.75 to just over 100. Thank you; we are happy to take your questions.

---

## Likely questions (short answers)
- **Is it a compiler or an agent?** Both: a compiler in structure (spec → plan → fixed passes → code), an agent in its loop (it runs its own exam, sees the failures and decides what to fix). The order of steps is fixed code, by choice.
- **Where do the rules in Settle come from?** From error analysis after each graded run. The tests are hidden, but ARC-Bench lets us download the graded app with the database the tests left behind. That shows where tests stopped: an empty orders table means no booking ever finished; logins exactly 10.9 s apart mean each test logged in, then waited 10 s for a button that never appeared. We find the one step many tests share, write a general rule, and replay it for free on the saved plans and code of earlier runs (it must fire where the grader failed and stay silent where it passed).
- **Isn't that trial and error?** No: 7 graded runs in total, and each version changed only causes we could name and prove from a run's data. Brute force would try many variants and keep the best score.
- **Isn't learning from the benchmark cheating or overfitting?** The agent never sees the tests; we read how they failed and fix general causes, and ARC-Bench gives every team the same download. Overfitting is the real risk, which is why "fewer fixed rules" is our first future step (slide 10).
- **Why not a stronger model?** Measured: more cost, lower score (slide 8 notes).
- **Why 798 minutes in total?** Runtime is not scored. Each site is capped at about 200 min and stops early at 100 % (Keep and BookStack took under 50 min).
- **How close is your own exam to the grader?** Within about 10 tests on five sites (backup slide 2); 12306 is the outlier (108 vs 90).
