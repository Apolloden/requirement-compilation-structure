# ArcFlash: plan once, generate the whole app in one pass, check it locally, repair briefly

Written 2026-11-12. Status: **built (2026-11-12/13). Kept as the blueprint, not as the description of the current code.** Use it to trace an error back to the design decision, the rule or the prompt text it came from (Part A section 12 lists each decision on one line; Appendix A holds the prompt texts as first written). The code was amended after paid checks, so where this file and the code disagree, the code and `docs/3-arcflash/arcflash-changes.md` are right; that log says which task, prompt or check changed and why.

Code location: only `requirement-compilation-structure-arcflash/`, a fresh clone of the upstream starter (commit `b5ac659`), on a new local branch `arcflash`. ArcFlash is written from scratch. No code is imported from the upstream pipeline or from ArcFable; what we learned from them is kept as rules and checks.

**Part A, the design:** 1 Goal · 2 Where the ideas come from · 3 The flow · 4 The parts · 5 The generated app · 6 The local check · 7 Repair, restart and shipping · 8 Cost and time · 9 Limits · 10 How we check ArcFlash · 11 Risks · 12 Decisions, one line each · 13 Deferred · 14 Open questions

**Part B, the implementation plan:** Tasks 0 to 13.

**Appendix A:** prompt texts (copied exactly into the agent). **Appendix B:** formats.

---

# Part A: the design

## 1. Goal

The score rewards pass rate far more than cost: doubling the pass rate multiplies the score by 2.1 to 2.3, halving the cost by 1.07 to 1.15 (`docs/deprecated/improvement-plan.md` section 2). So ArcFlash spends tokens only where they buy passed tests (an independent local test suite, a few repair rounds, one restart) and saves everywhere else (no design stages, no per-requirement loops, small outputs, cached inputs).

Targets for the first runs. These are my estimates; Task 13 measures them.

| | Best so far | ArcFlash target |
|---|---|---|
| BookStack lite on ARC-Bench | 2/12, ¥4.86, 68 min (second try) | 6/12 or more, under ¥1, under 20 min |
| Sample `input/` (another site) against its own 6 tests | 6/6 (ArcFable, third attempt, after fixes found in the first two) | 5/6 or more on the first run |
| Model calls for a lite-sized site | 238 (ArcFable lite) | about 15 |
| Agent runtime for a lite-sized site | 68 to 86 min | 8 to 15 min |

What the score would be on BookStack lite at an estimated ¥0.50 billed:

| Lite result | Billed cost | Score |
|---|---|---|
| 2/12 (second try, for comparison) | ¥4.86 | 11.62 |
| 6/12 | ¥0.50 | 58.5 |
| 9/12 | ¥0.50 | 91.4 |
| 12/12 | ¥0.50 | 125.4 |

Rules for every part:
- **Generic.** No prompt, check or code path names a website, page, entity or field. Test: would it help Keep or Ctrip as much as BookStack?
- **Simple.** Each choice has one plain reason (section 12).
- **Measured.** Every paid run records calls, tokens, cost, minutes and pass rate.
- **Paid runs need a yes first.** That covers local runs that call the model and every ARC-Bench run.

## 2. Where the ideas come from

### 2.1 Your notes on the leaders

| Takeaway | Where it is in ArcFlash |
|---|---|
| Generate fast in one go, not in 12 stages | One generation pass: one backend file, one frontend shell, one page file per group of pages, written in parallel from one plan (4.4) |
| Generate once, check locally, repair briefly, fall back | One local check of the whole app (6), at most 3 repair rounds, the best version is kept (7.1, 7.2) |
| If it still fails, go back to the beginning | One restart from the plan (7.3) |
| Flash, not a thinking model | `deepseek-flash` with thinking switched off on every call (4.6) |
| Plan first, use compact summaries | One plan call (4.3). Every call gets a compact digest of the requirements, short screenshot notes and, for repairs, a compact failure report. No call ever gets a chat history (4.1, 4.2, 6.3) |
| Detect failures together, not at a later stage | All checks run on the whole app at once, and one repair call sees all failures and all files (6, 7.1) |

The leader's number fits this picture: 100% on BookStack (35 tests) for ¥0.17. At the flash list price (¥1 per million input tokens, ¥4 per million output tokens) that is roughly 30,000 output and 50,000 input tokens, so a handful of calls.

### 2.2 What our runs taught us, kept as rules

The rule numbers refer to the shared rules prompt (Appendix A.1).

| What happened | Evidence | What ArcFlash does |
|---|---|---|
| The grader finds elements by role and exact name and fails on duplicates | First try: a second "Books" link on six pages; fixed by hand, 3/12 became 12/12 locally | Rules 1, 2 and 5; the page check counts every planned name (6.1) |
| A label replaced the name the requirement gave a field | "Page content" instead of "Write your page content here..." | Rule 3; a static check that every planned name is in the code |
| Role of a control without a stated role | Second-try app: the grader clicked "Create New Book" (a link) and "Save Book" (a button); all 10 of its books were created through them. "Cancel" was a button too, and the cancel scenario is most likely one of the two passes | Rule 2: opening a page is a link, doing something is a button |
| A named list was not a region | Second-try app: "Page list" was a heading and a list, without `role="region"`; 3 of 12 lite tests need it | Rule 6; the plan lists regions as controls |
| Radio groups, password and date fields need specific markup | Sample run: 1/6 became 6/6 after the radio group and text-input fixes | Rules 3 and 4 |
| A value shown twice breaks an exact text lookup | Sample run: the username shown twice | Rule 5 |
| Controls copied from screenshots | "Shelves", "Settings", "Admin" and a search box in the lite apps | Rule 9 |
| Our own checks agreed with our own design, not with the requirement | Second try: our checks 8/8, the grader 2/12 | The local tests are written from the requirement text only, before and without the plan (4.5) |
| The grader creates data through the UI and moves like a user | Grader-style tests that navigate like a user: 3/12, where page-by-page tests gave 9/12 | Test prompt (Appendix A.8) |
| The grader's names are long and contain brackets | `Book 5.1 [811eab91d800439c-w0-REQ-2-1-Show-a-uniquely-identified-item]` | Rule 11; our tests make names of the same shape (`uniqueName`) |
| Test data shipped in the app | Seed files held "Book 6.3.1" and similar scenario names | Rule 12 |
| One platform 503 lost 31 of 35 tests | Baseline log | Waits of 15, 30, 60 and 120 s (4.6) |
| A degenerate answer cost 32,000 tokens and 144 s | ArcFable run 3: a whitespace loop | Streaming with an early stop (4.6) |
| The final acceptance stage was the most expensive part | Stage 10 was 49% of the first-try cost | One check of the whole app; repairs send edits, not whole files |
| The local proxy held up localhost checks | ArcFable stage 08 waited 600 s | Every local request and subprocess bypasses proxies for 127.0.0.1 and localhost |

### 2.3 What we leave behind

The 11 upstream passes, the five design files, obligations, contracts, per-requirement test-first loops, test IDs, TypeScript in the generated app, a git commit per attempt, and the read/edit tool loop. Each added calls or failure points that the grader never sees.

## 3. The flow

```
requirements folder
   │
   ▼
READ (no model): YAML → requirement tree → compact digest; list screenshots and assets
   │        start in the background: npm install for the app, npm install + Chromium for the test harness
   │
   ├──► TESTS: 1 call per 20 scenarios, in parallel, from the digest only (independent of our plan)
   ▼
SCREENSHOT NOTES: 1 call per image, in parallel
   ▼
PLAN: 1 call (+ up to 2 fixes): tables, seed, API, layout, pages, named controls, page modules
   ▼
GENERATE, in parallel:
   backend/app.js .......................... 1 call
   frontend shell + first page module ...... 1 call ──► each further page module: 1 call, in parallel
   ▼
CHECK (no model): static → build → start → page check → scenario tests
   ▼
REPAIR: up to 3 rounds, 1 call each, the best version is kept
   ▼
good enough? ── no, and budget left ──► RESTART once from PLAN (tests and screenshot notes are reused)
   ▼ yes
SHIP: best version, no test data, .arc/run.json; exit code 0
```

Calls for a small site: one per screenshot, plus about 1 (tests) + 1 (plan) + 2 (code) + up to 3 (repairs). ArcFable needed 238 for BookStack lite.

Timeline for a lite-sized site (estimate):

| Minute | What happens |
|---|---|
| 0 to 2 | npm installs run in the background; tests and screenshot notes are written |
| 0.5 to 1.5 | plan |
| 1.5 to 3.5 | backend and frontend, in parallel |
| 3.5 to 4.5 | first check (build 15 s, start 2 s, browser 30 to 45 s) |
| 4.5 to 9 | up to 3 repair rounds, each about 40 s of model time and 60 s of checking |

## 4. The parts

### 4.1 Reader and digest (no model)

- Reads `requirements.yaml` (required), extra notes (`*.md` and `*.txt` at the top of the folder, except `requirements.md`, which repeats the YAML), the screenshots the YAML references, and the files under `assets/`.
- Builds the requirement tree. A leaf is a requirement without children; groups give context.
- Writes the **digest**, a compact text of the whole document (Appendix B.1). Every requirement text and every Given, When and Then is kept word for word; YAML keys and `\ref[...]` markup are dropped, and requirement references become "Uses: REQ-x". The same input always gives the same bytes, which keeps the prompt prefix cacheable (8.2).
- Collects names the text writes as `"Name"(role=x)`. The plan must contain each of them.
- Copies `assets/` into `frontend/public/assets/` and lists the files in the digest, so the app can show `/assets/logo.png`.

### 4.2 Screenshot notes (1 call per image, in parallel)

- One call per distinct image file, thinking off, at most 800 output tokens: layout, every visible label in quotes, style (Appendix A.12).
- Images are shrunk to at most 1600 pixels on the long side (JPEG) to cut image tokens.
- A missing or failed image becomes "(screenshot unavailable)" and the run goes on.
- The notes go to the plan, code and repair calls. The test writer does not see them.

### 4.3 Plan (1 call, up to 2 fixes)

- One call in JSON mode. It lists tables, seed rows, the API (method, path, request, response, errors), the layout controls, the pages (route, requirements, named controls with role, what they show, flows) and the page modules (Appendix A.2).
- **Why a plan at all:** the backend, the frontend and the checks are written in parallel, so names, routes and API shapes must be fixed before anyone writes code.
- Checked by code at no token cost (12 rules, Task 8): every leaf is on a page; routes and API entries are unique; roles are real ARIA roles; every control name appears word for word in the requirements or screenshot notes; every `"Name"(role=x)` in the text is in the plan; no role and name pair appears twice on a page, counting the layout; modules have at most 8 pages.
- Problems go back to the model in one list; at most 3 attempts. After that the run continues with the last plan that parsed and logs the problems, because a mostly right plan still yields a mostly right app.

### 4.4 Code generation (2 calls for a small site)

- **Backend:** one call writes `backend/app.js`: tables, seed rows and every planned route.
- **Frontend:** one call writes the shell (`shared.jsx`: shared state and the layout; `App.jsx`: the routes) and the pages of the first module. If the plan has more modules, one call per further module runs once the shell exists and sees its real code. A site with 20 pages costs 4 calls; a small site costs 2.
- **Answer format:** plain-text file blocks (Appendix B.3), not JSON. Code needs no escaping, and a missing end marker shows that an answer was cut off.
- A missing file gets one more request. A page module still missing gets a stub that says "Not built", so the build works and the repair sees the gap. A missing backend or shell fails the attempt (7.3).

### 4.5 Scenario tests (1 call per 20 scenarios, in parallel, independent)

- Written at the very start, from the digest only: no plan, no screenshot notes, no code. So they can disagree with our plan, which is the point: in the second try, checks built from our own design passed 8/8 while the grader passed 2/12.
- One Playwright test per scenario, in the grader's style: start at `/`, click through like a user, find everything by role and exact name, create data through the UI with grader-shaped names (`uniqueName`), and use `action()` (a button or a link) when the text gives no role.
- Written once per run. A restart reuses them.

### 4.6 Model client

- Model `deepseek-flash` for every call, thinking off (`"thinking": {"type": "disabled"}`), temperature 0.2 (0.6 on the restart, for a different answer).
- Endpoint and key come only from `OPENAI_BASE_URL` and `OPENAI_API_KEY`. `main.py` loads a local `.env` with `override=False`, so values injected by ARC-Bench always win. Nothing else reads `.env`.
- **Streaming,** so long answers keep the connection busy, and an answer that turns into blank or repeated lines is stopped at once.
- **Retries:** HTTP 429 and 5xx, timeouts and lost connections wait 15, 30, 60 and 120 s, then the call fails. Other 4xx errors fail at once. If the endpoint rejects one of our optional fields (`thinking`, `stream_options`, `response_format`, `max_tokens`), that field is dropped for the rest of the run and the call is sent again.
- Answers cut off by the output limit (`finish_reason=length`) are continued up to 2 times.
- At most 4 calls in flight. Every call is logged to `.arc/calls/` and `.arc/calls/calls.jsonl` with tokens, cached tokens, reasoning tokens, seconds and an estimated cost.

## 5. The generated app

| File | Written by | What it does |
|---|---|---|
| `package.json`, `deploy.sh` | template | npm workspaces; `deploy.sh` installs, builds the frontend and starts the server |
| `backend/package.json` | template | Express 4 and better-sqlite3 12.2.0, exact versions; `start` is `node server.js` |
| `backend/server.js` | template | Opens SQLite at `DATABASE_URL` or `backend/data/app.db`; parses JSON bodies and cookies; answers `/api/health`; calls `registerApi(app, db)`; answers unknown `/api` routes with 404 and errors with 500; serves `frontend/dist` with a fallback to `index.html` for deep links; listens on `PORT` |
| `backend/app.js` | **model** | Tables, seed rows, every planned API |
| `frontend/package.json`, `vite.config.js`, `index.html` | template | React 18.3.1, react-router-dom 6, Vite 7.1.4, Tailwind 4, exact versions; `build` is `vite build`, with no type check |
| `frontend/src/main.jsx`, `api.js`, `index.css` | template | `BrowserRouter` around `App`; `api.get/post/put/patch/del` returning `{ok, status, data}`; the Tailwind import |
| `frontend/src/shared.jsx`, `App.jsx`, `pages/<module>.jsx` | **model** | Shared state and layout; routes; pages |
| `frontend/public/assets/` | copied | The task's `assets/` folder |

Why these choices:
- **JavaScript, not TypeScript.** A type error stops the build but fails no grader test. The browser checks catch the bugs that matter. Fewer build failures means fewer repair rounds.
- **Express 4.** The model writes Express 4 code by habit; Express 5 changed the route syntax (`/{*path}`), which turns a habit into a crash.
- **A fixed server, API helper and entry file.** What every app needs (port, database, static files, deep links, JSON, cookies) is written and tested once instead of regenerated every run.
- **Exact versions everywhere,** so every build installs the same code.
- **The template's placeholder files build and start** (one "Application" page and an empty `registerApi`). They are what ships when nothing generated builds.

## 6. The local check

### 6.1 Levels

Each level runs only if the one before it passed. The server is always stopped at the end.

| Level | How | Catches | Time |
|---|---|---|---|
| Static | code reads the files | missing files or exports; frontend calls without a backend route; planned routes missing in `App.jsx`; planned names missing from the code; packages that are not installed; `window.confirm`, `alert` or `prompt`; `type="date"` or `type="number"` inputs | under 1 s |
| Syntax | `node --check backend/app.js` | backend syntax errors | under 1 s |
| Build | `npm run build` (Vite) | frontend syntax and import errors | 10 to 20 s |
| Start | `node backend/server.js` on a free port with a temporary database, then `GET /api/health` | crashes at start, bad SQL in tables or seed rows | 1 to 5 s |
| Page check | Playwright opens every planned page that has no `:parameter` | page errors, 5xx answers, an empty page, a fixed name found twice | about 1 s per page |
| Scenario tests | Playwright runs our scenario tests with 4 workers | what the grader would see | 3 to 8 s per test |

### 6.2 What a failed test reports

Each failed test records the error, the URL and an **ARIA snapshot** of the page at that moment: the list of roles and names a screen reader would see. That is exactly what the grader's lookups see, so the repair call can tell a wrong name from a missing element at a glance.

### 6.3 The report

The check result becomes a problem text (Appendix B.4), most important first: build, start, static, page check, scenario tests, server log. At most 30,000 characters; tests that fail with the same first error line are grouped.

## 7. Repair, restart and shipping

### 7.1 A repair round

One call gets the shared rules and context (cached), the current files and the problem text. All files are sent when they fit in 240,000 characters; otherwise only the backend, the shell, the modules of the failing pages and the failing test files. The answer is a set of SEARCH/REPLACE edits (Appendix B.3), because output tokens cost four times input tokens. Edits that do not apply get one follow-up call with the exact current content of their files. Then the whole check runs again.

### 7.2 Keep the best

Each version is saved in `.arc/versions/` with its check result. A version is better when it ranks higher on (built, started, scenario tests passed, page checks passed, fewer static problems), compared in that order. A round that is not better is undone, and the next round is told so. The loop stops when every check passes, after 3 rounds, after 2 rounds without a gain, or when the budget says so (section 9).

### 7.3 Restart from the beginning

If the best version does not start, or passes fewer than half of our scenario tests, and the budget allows, the run goes back to the plan once: a new plan (temperature 0.6), new code, a check and up to 3 repairs. Tests and screenshot notes are reused. **Why:** a wrong plan (a missing page, a wrong flow) cannot be fixed with small edits, and a fresh plan costs roughly one more run of the cheap steps.

### 7.4 Ship

- Ship the best version of both attempts that started; otherwise the best one that built; otherwise the template.
- Remove `backend/data/`, the check database and the harness's `node_modules`. Keep `node_modules`, `package-lock.json` and `.arc/`. The grader runs the app in this same folder (the downloaded runs contain its `backend/data/app.db`), which is also why our checks must never use that database.
- Never write or delete `.arc/runner-events.jsonl`: the runner writes it.
- Write `.arc/run.json` (Appendix B.5) and exit with code 0, whatever happened.

## 8. Cost and time

### 8.1 Calls

| Step | Calls | Output limit per call |
|---|---|---|
| Screenshot notes | 1 per image | 800 |
| Tests | 1 per 20 scenarios | 16,000 |
| Plan | 1 to 3 | 24,000 |
| Backend | 1 (2 if a file is missing) | 32,000 |
| Frontend | 1 + 1 per further module | 32,000 |
| Repairs | up to 3 per attempt (+ up to 3 edit follow-ups) | 12,000 |
| Continuations | at most 2 per call, only after a cut-off | same as the call |

### 8.2 The shared prefix

Every text call is laid out as: system = rules (Appendix A.1); user = digest, then screenshot notes, then the plan, then the task (Appendix B.2). The endpoint caches identical prompt beginnings, and cached input costs ¥0.02 instead of ¥1 per million tokens. So after the first call, the long shared part is almost free, and the cost is mostly output.

### 8.3 Estimates

List prices: `deepseek-flash` input ¥1.00, cached input ¥0.02, output ¥4.00 per million tokens. The platform billed ¥5.34 for a run we estimated at ¥2.67 at list prices, so ArcFlash multiplies its estimate by 2.

| Site (tests) | Calls | Output tokens | Input tokens (share cached) | List | Billed (×2) | Minutes |
|---|---|---|---|---|---|---|
| BookStack lite (12) | 12 to 18 | about 40,000 | about 250,000 (60%) | ¥0.25 | ¥0.50 | 8 to 15 |
| BookStack (35) | 15 to 25 | about 80,000 | about 500,000 (60%) | ¥0.50 | ¥1.00 | 12 to 20 |
| 12306 or Ctrip (about 150) | 30 to 45 | about 250,000 | about 2 million (70%) | ¥1.60 | ¥3.20 | 25 to 45 |

For comparison: ArcFable's first full local lite run used 238 calls and about 2.95 million tokens; its last one used about 3.83 million.

## 9. Limits

All limits live in `arcflash/config.py`.

| Limit | Value | Reason |
|---|---|---|
| Repair rounds per attempt | 3 | "repair briefly"; 2 rounds without gain also stop |
| Attempts | 2 | "go back to the beginning" once |
| Restart when | the best version does not start, or passes under 50% of our scenario tests | below that, a fresh plan has more to gain than edits |
| Run time | 50 minutes; no new repair round with under 4 minutes left, no restart with under 15 | no ARC-Bench limit is known; our earlier runs took 55 to 86 minutes |
| Cost | ¥0.05 per scenario, at least ¥2 (estimated billed cost); a restart only below 60% of that | a perfect test earns ¥0.40 of budget, so we stay under an eighth of it |
| Calls in flight | 4 | parallel without inviting rate limits |
| Tests per test call | 20 scenarios | about 6,000 output tokens per call |
| Pages per frontend module | 8 | keeps one answer near 10,000 to 15,000 tokens |

## 10. How we check ArcFlash

**Free, no model calls:**
- Unit tests for every module with a fake model.
- Integration tests without a model: real npm, real Chromium, on a small hand-written app ("golden app", a generic notes app) and on broken copies of it: a duplicate link, a syntax error, a crashing backend, a wrong field name.
- The whole pipeline with scripted model answers and the real check.

**Paid, each needs a yes (Task 13):**

| Check | Cost | Passes when |
|---|---|---|
| P1: BookStack lite, local, then the grader-style tests in `docs/test-inputs/bookstack-lite/grader-style-tests/` | about ¥0.5 | 9/12 or more; reasoning tokens 0 in the call log; under 15 minutes |
| P2: sample `input/`, local, then its own 6 tests from `input/tests/` | about ¥0.4 | 5/6 or more |
| P3: BookStack lite on ARC-Bench, read afterwards with the database and event times | about ¥0.5 to ¥1 | 6/12 or more |
| P4: full BookStack on ARC-Bench | about ¥1 | better than our 4/35 baseline by a wide margin |
| P5: all six tasks | a few yuan | one complete submission for the overall leaderboard |

How to read P3:

| ARC-Bench lite | Meaning | Next |
|---|---|---|
| 9/12 or more | It works | P4 |
| 5 to 8 | Partly | Read the download (database, event times, our run.json), add a general rule, rerun P1 and P3 |
| 4 or fewer | Something basic is off | Compare with P1; read the download before changing any code |

Local grader-style results do not predict the grader (9/12 locally against 2/12 graded in the second try), so P3 is the real test.

## 11. Risks

| Risk | What we do about it |
|---|---|
| One answer is too long on the big sites | Page modules of at most 8 pages; output limits; up to 2 continuations |
| Backend and frontend disagree on an API detail | The plan fixes method, path and shapes; the static check compares calls with routes; scenario tests find the rest |
| Our tests are wrong and a repair "fixes" a correct app | `action()` where the role is unknown; a repair may correct a test that contradicts the text; keep the best; 3 rounds at most |
| The grader fails at a step we do not know about | Read every graded run (database and event times); add general rules to `prompts/rules.md`, which is one file |
| The rule "opening a page is a link" is wrong for some control | It follows the only evidence we have (2.2). If a graded run shows otherwise, change rule 2: one line |
| Thinking is not really off on the endpoint | P1 reads `reasoning_tokens` from the call log |
| The runner cannot install the browser | The check falls back to static, build and start; nothing crashes |
| `npm install` fails | One retry after 30 s; without it the check is skipped and the generated app ships anyway |
| A platform outage longer than about 4 minutes | That call fails, the attempt fails, the best version or the template ships |
| Tuning to BookStack without noticing | Generic rules only; P2 runs a different site; site data only under `tests/fixtures/` |
| Shipping our test data | Checks use a temporary database under `.arc/check/`; shipping removes `backend/data/` |
| The output folder already has content | Refuse unless it carries the ArcFlash marker, then wipe it |

## 12. Decisions, one line each

| Decision | Reason |
|---|---|
| One plan call before any code | Names, routes and API are decided once, so the parallel code calls agree |
| Backend and frontend in parallel | Halves the waiting; the plan is the contract between them |
| One file per side; frontend split only into modules of 8 pages | Fewer seams to get wrong; big sites are split only where one answer would be too long |
| Thinking off | Reasoning tokens are billed as output and slow every call; the leaders use plain flash |
| JavaScript in the generated app | A type error stops the build but fails no grader test |
| Express 4, exact versions | The model writes Express 4 by habit; pinned versions make every build the same |
| Fixed server, API helper and entry file | Written and tested once instead of regenerated every run |
| Tests from the requirement text only | Our checks must be able to disagree with our own plan (8/8 ours against 2/12 graded) |
| Check the whole app at once | Failures show up together, and one repair fixes several |
| Repairs send edits | Output costs 4 times input; small edits are also faster |
| Keep the best version | A repair can make things worse; we never ship a version worse than one we had |
| One restart from the plan | A wrong plan cannot be fixed with edits |
| The same prompt beginning on every call | Cached input costs ¥0.02 instead of ¥1 per million tokens |
| Retries after 15, 30, 60 and 120 s | One 503 cost the baseline 31 of 35 tests |
| Streaming with an early stop | Stops a degenerate answer at once, not after 32,000 tokens |
| Cost cap at ¥0.05 per scenario | An eighth of the grader's budget per perfect test, so we stay under budget |

## 13. Deferred

| Item | Why not now |
|---|---|
| Thinking or `deepseek-v4-pro` for the plan call only | One comparison run once the base works; one change per run |
| Re-running only the failing tests in a repair round | Only if checks get slow on the big sites |
| Splitting the backend into modules | Only if a real run cuts the backend off twice |
| Reading a task's own `tests/` folder | ARC-Bench task folders have had none |
| A request log in the generated app | Waits for the TA, as decided for ArcFable |
| More than one restart | Measure the first restart before adding a second |

## 14. Open questions

1. Does the endpoint honor `"thinking": {"type": "disabled"}` for `deepseek-flash`? P1 answers it from the call log.
2. Is cached input billed at the cached price on ARC-Bench? Compare our estimate with the bill after P3.
3. Is there a time limit for the agent? Unknown; we stay under 50 minutes.
4. What did the grader wait for after a book was saved in the second try? The running ArcFable job may tell, read with its download.

---

# Part B: the implementation plan

# ArcFlash Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new requirements-to-web-app agent that plans once, generates the backend and frontend in parallel, checks the whole app locally, repairs it in at most 3 rounds and restarts once if needed.

**Architecture:** A Python package `arcflash/` with one module per step (reader, model client, plan, generation, check, repair, pipeline). The generated app is a fixed template plus four kinds of model-written files. All checks are code; the model is called only to plan, write code, write tests and repair.

**Tech Stack:** Python 3.11, `openai`, `PyYAML`, `Pillow`, `python-dotenv`, stdlib `unittest`. Generated app: Node 22, Express 4, better-sqlite3, React 18, react-router-dom 6, Vite 7, Tailwind 4. Checks: `@playwright/test` 1.64.1 with Chromium.

**Spec:** Part A of this file.

## Global Constraints

- Entry point `python main.py <requirements-dir> --output-dir <out>` (also `-o`). It reads only the given folder and writes the app and `.arc/` only under `<out>`. The exit code is 0 in every case.
- The ZIP contains `main.py`, `requirements.txt` and `arcflash/` at its root and nothing else. Runtime Python dependencies: `openai`, `PyYAML`, `Pillow>=11,<13`, `python-dotenv`. Python 3.11 or newer.
- Every model call uses `deepseek-flash` with `"thinking": {"type": "disabled"}`, and the endpoint and key only from `OPENAI_BASE_URL` and `OPENAI_API_KEY`. Only `main.py` loads `.env`, with `override=False`. The model name is a constant; no environment variable changes it.
- Never read, print, copy or create a `.env` file. A real one exists in the agent folder for the user's paid runs: leave it alone. Never put a ZIP inside the agent folder. Never push: `origin` is the public upstream repository.
- The output root keeps `package.json`, `deploy.sh`, `backend/` and `frontend/`. The app listens on `PORT` and keeps its database at `DATABASE_URL` or `backend/data/app.db`. `backend/data/` never ships. `.arc/runner-events.jsonl` is never written or deleted.
- Generic: no website, page, entity or field names anywhere in `arcflash/`. Site data only under `tests/fixtures/`. Nothing in `arcflash/` reads the agent's `tests/` or `input/` folders.
- Prompt texts: Appendix A, copied exactly into `arcflash/prompts/`.
- Exact app versions: react 18.3.1, react-dom 18.3.1, vite 7.1.4, @vitejs/plugin-react 5.0.2, better-sqlite3 12.2.0, @playwright/test 1.64.1. For express, react-router-dom, tailwindcss and @tailwindcss/vite, use the newest 4.x, 6.x, 4.x and 4.x that `npm view <name>@<major> version` reports today, written as exact versions.
- No model calls in Tasks 0 to 12. Every test that runs `main.py` as a subprocess uses `tests.support.SAFE_ENV`, which points the endpoint at a closed local port, so the real `.env` can never be used by a test.
- Every subprocess and every local HTTP request bypasses proxies: `NO_PROXY` and `no_proxy` include `127.0.0.1,localhost`.

## Review Focus

1. **Requirement files far larger than the fixtures** (50,000+ characters, 140+ scenarios, 20+ pages): the plan answer must survive a cut-off, pages must split into modules, tests must be chunked. Tests: Task 8 `test_plan_answer_cut_by_length_is_continued`; Task 9 `test_more_modules_wait_for_the_shell` and `test_tests_chunk_by_twenty_and_see_only_the_digest`.
2. **Model answers with prose, Markdown fences or a cut-off last block:** the parser keeps every complete block and drops the cut-off one, and a missing file is asked for again. Tests: Task 3 `test_prose_and_fences_around_blocks_are_ignored`, `test_cut_off_block_is_dropped`; Task 9 `test_missing_file_is_asked_for_once`.
3. **Names in other languages or with heavy punctuation** (Chinese labels, quotes, three dots, brackets): they must validate and be found in code exactly. Tests: Task 5 `test_unicode_control_names_are_found`; Task 8 `test_unicode_names_validate`; Task 2 `test_digest_keeps_every_text_and_is_stable`.
4. **Paths with spaces** (our example folders have them): workspace, subprocesses and Playwright must work. Tests: Task 4 `test_workspace_path_with_spaces`; Task 6 runs its integration tests in a folder named `check run`.
5. **Leftover servers and reused output folders:** a check must never leave a server running, and a rerun into the same folder must not mix old and new files. Tests: Task 6 `test_server_is_stopped_after_each_check`; Task 4 `test_init_refuses_foreign_content`.

## File Structure

```
requirement-compilation-structure-arcflash/       (branch arcflash)
  main.py                  CLI: parse arguments, load .env (override=False), run the pipeline, exit 0
  requirements.txt         openai, PyYAML, Pillow>=11,<13, python-dotenv
  pyproject.toml           the same dependencies, for uv
  README.md                what ArcFlash is and the commands
  arcflash/
    config.py              every constant
    llm.py                 model client: streaming, thinking off, retries, continuation, usage, logs
    spec.py                requirements folder → tree, digest, role names, images, assets
    prompting.py           prompt files, {{placeholders}}, the shared context, the screenshot-notes block
    vision.py              screenshot notes
    plan.py                plan call, validation rules, fix loop
    generate.py            backend and frontend calls, page modules, test writer
    blocks.py              file blocks and SEARCH/REPLACE edits
    proc.py                subprocesses, free ports, health polling, no-proxy environment
    workspace.py           output folder: template copy, generated files, versions, shipping
    check_static.py        static checks
    harness.py             Playwright install, page-check targets, test runs, report parsing
    check.py               the full local check and its report
    repair.py              repair rounds and keep-best
    pipeline.py            the flow, budget, restart, shipping, run.json
    prompts/*.md           Appendix A
    template/app/**        generated-app skeleton
    template/harness/**    Playwright harness
  scripts/package.py       ZIP of main.py, requirements.txt and arcflash/ only
  scripts/grade_local.py   run a given test folder against a finished output (for paid checks)
  tests/
    support.py, fakes.py, test_*.py
    fixtures/specs/notes/          generic three-requirement spec (+ reference/notes.png)
    fixtures/specs/bookstack-lite/ copy of the lite requirements.yaml
    fixtures/golden/               hand-written notes app: plan.json, app/**, tests/scenarios-1.spec.ts
    fixtures/playwright/report.json  trimmed Playwright JSON report
```

Generated file keys, used everywhere (blocks, workspace, repair): `backend/app.js`, `frontend/src/shared.jsx`, `frontend/src/App.jsx`, `frontend/src/pages/<module>.jsx` (module id `^[a-z][a-z0-9_]*$`), and `tests/scenarios-<n>.spec.ts`. On disk, `tests/` files live in `<out>/.arc/harness/tests/`.

Commands (from the agent folder): unit tests `.venv/bin/python -m unittest discover -s tests -v`; integration tests `ARCFLASH_INTEGRATION=1 .venv/bin/python -m unittest discover -s tests -v` (needs network the first time for npm, and Chromium, which is already in the local Playwright cache).

After each task: run the whole unit suite, add an entry to `docs/3-arcflash/arcflash-changes.md` (what, where, why, evidence with test counts), commit.

---

### Task 0: Branch, clean slate and skeleton

**Files:**
- Remove with `git rm -r`: `infrastructure/`, `course_exercises/`, `playground/`, `tests/`, `assets/`, `principle.md`, and `scripts/stress_test.py` if git tracks it.
- Replace: `main.py`, `requirements.txt`, `pyproject.toml`, `.gitignore`, `.env.example`, `README.md` (one paragraph for now).
- Create: `arcflash/__init__.py`, `arcflash/config.py`, `tests/__init__.py`, `tests/support.py`, `tests/test_config.py`.
- Keep: `input/`, `.gitattributes`, `scripts/package.py` (rewritten in Task 12; until then never run it, because it adds `.env` to the ZIP), `.env` (never open it).
- Outside the agent folder: two lines in the project `CLAUDE.md`; create `docs/3-arcflash/arcflash-changes.md`.

**Interfaces:**
- Produces `arcflash/config.py` with exactly these names and values:

```python
MODEL = "deepseek-flash"
THINKING = False
TEMPERATURE = 0.2
RESTART_TEMPERATURE = 0.6
MAX_PARALLEL_CALLS = 4
MAX_TOKENS = {"vision": 800, "plan": 24000, "backend": 32000, "frontend": 32000, "tests": 16000, "repair": 12000}
MAX_CONTINUATIONS = 2
RETRY_WAITS = (15, 30, 60, 120)
STREAM_IDLE_SECONDS = 180
RUNAWAY_BLANK_CHARS = 2000
RUNAWAY_REPEAT_LINES = 30
CONTINUE_PROMPT = "Continue exactly where your previous answer stopped. Output only the continuation, without repeating anything."
RUNAWAY_PROMPT = "Your previous answer turned into blank or repeated text. Answer again, briefly and completely."
MAX_REPAIR_ROUNDS = 3
MAX_ROUNDS_WITHOUT_GAIN = 2
MAX_ATTEMPTS = 2
GOOD_ENOUGH_PASS_RATIO = 0.5
MAX_RUN_SECONDS = 50 * 60
REPAIR_RESERVE_SECONDS = 4 * 60
ATTEMPT_RESERVE_SECONDS = 15 * 60
MIN_RUN_COST_CNY = 2.0
COST_PER_SCENARIO_CNY = 0.05
RESTART_COST_SHARE = 0.6
PLATFORM_COST_FACTOR = 2.0
PRICES_CNY_PER_MILLION = {"input": 1.0, "cached": 0.02, "output": 4.0}
SCENARIOS_PER_TEST_CALL = 20
MAX_PAGES_PER_MODULE = 8
REPAIR_CONTEXT_CHARS = 240_000
REPORT_CHARS = 30_000
IMAGE_MAX_SIDE = 1600
PLAYWRIGHT_VERSION = "1.64.1"
CHECK_WORKERS = 4
BOOT_TIMEOUT_SECONDS = 30
BUILD_TIMEOUT_SECONDS = 300
INSTALL_TIMEOUT_SECONDS = 900
BROWSER_RUN_TIMEOUT_SECONDS = 1200
SMOKE_ROLES = frozenset({"link", "button", "textbox", "combobox", "checkbox", "radiogroup", "heading", "region", "tab"})
ARIA_ROLES = frozenset({  # the roles Playwright's getByRole accepts
    "alert", "alertdialog", "application", "article", "banner", "blockquote", "button", "caption", "cell",
    "checkbox", "code", "columnheader", "combobox", "complementary", "contentinfo", "definition", "deletion",
    "dialog", "directory", "document", "emphasis", "feed", "figure", "form", "generic", "grid", "gridcell",
    "group", "heading", "img", "insertion", "link", "list", "listbox", "listitem", "log", "main", "marquee",
    "math", "meter", "menu", "menubar", "menuitem", "menuitemcheckbox", "menuitemradio", "navigation", "none",
    "note", "option", "paragraph", "presentation", "progressbar", "radio", "radiogroup", "region", "row",
    "rowgroup", "rowheader", "scrollbar", "search", "searchbox", "separator", "slider", "spinbutton", "status",
    "strong", "subscript", "superscript", "switch", "tab", "table", "tablist", "tabpanel", "term", "textbox",
    "time", "timer", "toolbar", "tooltip", "tree", "treegrid", "treeitem"})
BACKEND_PACKAGES = frozenset({"express", "better-sqlite3"})
FRONTEND_PACKAGES = frozenset({"react", "react-dom", "react-dom/client", "react-router-dom"})
NODE_BUILTINS = frozenset({"assert", "buffer", "crypto", "events", "fs", "fs/promises", "os", "path", "querystring", "url", "util"})
```

- Produces `tests/support.py`: `AGENT_ROOT: Path`, `FIXTURES: Path` (`AGENT_ROOT / "tests" / "fixtures"`), `SAFE_ENV: dict` (`os.environ` plus `OPENAI_BASE_URL="http://127.0.0.1:9/v1"` and `OPENAI_API_KEY="test-key"`), and `integration(test_or_class)`, which skips unless `ARCFLASH_INTEGRATION == "1"`.

- [ ] **Step 1:** In the agent folder: `git switch -c arcflash`. Then the `git rm -r` list above and the file replacements: `.gitignore` = `.venv/`, `.env`, `__pycache__/`, `outputs/`, `*.zip` (one per line); `.env.example` = `OPENAI_API_KEY=` and `OPENAI_BASE_URL=` with a comment that ARC-Bench injects both; `pyproject.toml` with `name = "arcflash"`, `requires-python = ">=3.11"`, the four dependencies and `[tool.uv] package = false`.
- [ ] **Step 2: Write the failing tests** in `tests/test_config.py`:

```python
class ConfigTests(unittest.TestCase):
    def test_model_and_thinking(self):
        self.assertEqual(config.MODEL, "deepseek-flash")
        self.assertIs(config.THINKING, False)

    def test_limits(self):
        self.assertEqual((config.MAX_REPAIR_ROUNDS, config.MAX_ATTEMPTS, config.MAX_PARALLEL_CALLS), (3, 2, 4))
        self.assertEqual(set(config.MAX_TOKENS), {"vision", "plan", "backend", "frontend", "tests", "repair"})
        self.assertEqual(config.RETRY_WAITS, (15, 30, 60, 120))
        self.assertIn("radiogroup", config.ARIA_ROLES)

    def test_main_help_exits_zero(self):
        r = subprocess.run([sys.executable, "main.py", "--help"], cwd=AGENT_ROOT, env=SAFE_ENV, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("--output-dir", r.stdout)
```

- [ ] **Step 3:** Run `.venv/bin/python -m unittest discover -s tests -v`. Expected: errors, `arcflash` does not exist.
- [ ] **Step 4:** Implement `config.py` as listed and a `main.py` with the final arguments (`requirement_path`, `-o/--output-dir`, required) that prints "not implemented yet" and exits 0. Task 11 completes it.
- [ ] **Step 5:** `uv sync` (the venv now holds only the four dependencies), then run the suite. Expected: 3 tests OK.
- [ ] **Step 6:** In the project `CLAUDE.md`, add this bullet to "Layout", after the `-arcfable` entry:

```
- `requirement-compilation-structure-arcflash/`: ArcFlash, the agent rebuilt from scratch (branch `arcflash`, upstream code removed). Plan: `docs/3-arcflash/arcflash-plan.md`; change log: `docs/3-arcflash/arcflash-changes.md`. Holds a local `.env` for paid runs: never read, print or zip it. Its `scripts/package.py` zips only `main.py`, `requirements.txt` and `arcflash/`.
```

and this one as the last bullet of "Current status":

```
- Iteration 5 (in progress): ArcFlash, `docs/3-arcflash/arcflash-plan.md`: one plan call, backend and frontend generated in parallel, one local check of the whole app, at most 3 repair rounds, one restart.
```
- [ ] **Step 7:** Create `docs/3-arcflash/arcflash-changes.md` with a title and the Task 0 entry. Commit: `git add -A && git commit -m "chore: start ArcFlash from a clean slate"`.

### Task 1: Model client

**Files:**
- Create: `arcflash/llm.py`, `tests/fakes.py`, `tests/test_llm.py`

**Interfaces:**
- Consumes: `arcflash.config`.
- Produces in `arcflash/llm.py`:

```python
@dataclass
class Completion:
    text: str
    finish_reason: str            # "stop", "length", "runaway", or what the API sent
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    seconds: float = 0.0

class LLMError(RuntimeError): ...

class Usage:                       # thread-safe
    def add(self, purpose: str, completion: Completion) -> None
    def totals(self) -> dict       # keys: calls, input, cached, output, reasoning, list_cny, billed_cny
    def records(self) -> list[dict]  # per call: purpose, input, cached, output, reasoning, seconds, finish

class LLM:
    def __init__(self, *, usage: Usage | None = None, log_dir: Path | None = None, client=None, sleep=time.sleep) -> None
    usage: Usage
    def complete(self, purpose: str, system: str | None, user: str, *, max_tokens: int,
                 json_mode: bool = False, temperature: float = config.TEMPERATURE) -> Completion
    def complete_long(self, purpose: str, system: str | None, user: str, *, max_tokens: int,
                      json_mode: bool = False, temperature: float = config.TEMPERATURE) -> Completion
    def describe_image(self, purpose: str, prompt: str, image: bytes, mime: str, *, max_tokens: int) -> Completion

def is_runaway(text: str) -> bool
def strip_overlap(previous: str, continuation: str) -> str
```

- Produces in `tests/fakes.py`: `stream_chunks(text, *, finish="stop", usage=(100, 0, 10), pieces=3) -> list` (SDK-shaped chunk objects; the last one has `choices=[]` and a `usage` object with `prompt_tokens`, `completion_tokens`, `prompt_cache_hit_tokens`), `api_error(status: int, message: str) -> Exception` (real `openai.APIStatusError` subclasses built with an `httpx.Response`), `connection_error() -> Exception`, `FakeClient(items, delay=0.0)` (`.chat.completions.create(**kwargs)` records `kwargs` in `.requests`, sleeps `delay`, keeps the highest number of concurrent calls in `.max_in_flight`, then raises the next item if it is an exception or returns it as the stream), `FakeLLM(script: dict[str, list])` (same three methods as `LLM`; picks the answer queue by the longest purpose prefix; an item that is an exception is raised; records `.calls` as dicts with `method, purpose, system, user, max_tokens, json_mode, temperature`; has `.usage`; fails the test with an `AssertionError` when a queue is empty), and `as_blocks(files: dict[str, str]) -> str` (renders file blocks, Appendix B.3).

Rules the code follows:
- Request: `model=config.MODEL`, `messages` (system first when given), `max_tokens`, `temperature`, `stream=True`, `stream_options={"include_usage": True}`, `extra_body={"thinking": {"type": "disabled"}}`, plus `response_format={"type": "json_object"}` in JSON mode.
- A 400 whose message names `thinking`, `stream_options`, `response_format` or `max_tokens` drops that field (for `max_tokens`: renames it to `max_completion_tokens`) for the rest of the run and resends at once, without waiting.
- Waits from `RETRY_WAITS` after HTTP 429 or 5xx, a timeout, a lost connection or an error while reading the stream (the partial text is discarded); after the last wait, `LLMError`. Any other 4xx: `LLMError` at once.
- A `threading.BoundedSemaphore(MAX_PARALLEL_CALLS)` is held during each request, not during waits.
- `is_runaway`: the last `RUNAWAY_BLANK_CHARS` characters are all whitespace, or the last `RUNAWAY_REPEAT_LINES` lines are the same non-empty line. Checked while streaming; a runaway stops the stream with `finish_reason="runaway"`.
- `complete_long`: one retry after a runaway, with `RUNAWAY_PROMPT` appended to the user message; up to `MAX_CONTINUATIONS` continuations after `length`, each sending `[system, user, assistant: text so far, user: CONTINUE_PROMPT]`; each continuation is cleaned with `strip_overlap` (removes the longest prefix of the continuation, 10 to 400 characters, that the previous text ends with). Tokens are summed; every request is a separate `Usage` record (purpose suffixed `+1`, `+2`).
- Cost: `list_cny = ((input - cached) * 1.0 + cached * 0.02 + output * 4.0) / 1e6`; `billed_cny = list_cny * PLATFORM_COST_FACTOR`.
- Logs, when `log_dir` is set: `NNN-<purpose>.prompt.txt` and `NNN-<purpose>.response.txt` (NNN counts from 001; characters other than letters, digits, `.`, `-` and `_` in the purpose become `_`), and one JSON line per request in `log_dir/calls.jsonl`. Images are logged as `[image <mime>, <n> bytes]`. Nothing logs headers or the key.
- `LLM()` without a client raises `LLMError("OPENAI_API_KEY is not set")` when the key is missing or empty; the real client is `OpenAI(api_key=..., base_url=os.environ.get("OPENAI_BASE_URL") or None, max_retries=0, timeout=httpx.Timeout(600, read=STREAM_IDLE_SECONDS))`.

- [ ] **Step 1: Write the failing tests** in `tests/test_llm.py` (helper `make(items)` builds `LLM(client=FakeClient(items), sleep=self.sleeps.append, usage=Usage())`):

```python
def test_streamed_text_and_usage_are_collected(self):
    c = self.make([stream_chunks("Hello", usage=(100, 60, 5))]).complete("plan", "SYS", "USER", max_tokens=123)
    self.assertEqual((c.text, c.finish_reason, c.input_tokens, c.cached_tokens, c.output_tokens), ("Hello", "stop", 100, 60, 5))

def test_every_request_uses_flash_without_thinking(self):
    self.make([stream_chunks("{}")]).complete("plan", "SYS", "USER", max_tokens=123, json_mode=True)
    r = self.client.requests[0]
    self.assertEqual(r["model"], "deepseek-flash")
    self.assertEqual(r["extra_body"], {"thinking": {"type": "disabled"}})
    self.assertEqual((r["stream"], r["max_tokens"], r["response_format"]), (True, 123, {"type": "json_object"}))
    self.assertEqual(r["messages"], [{"role": "system", "content": "SYS"}, {"role": "user", "content": "USER"}])

def test_rejected_optional_field_is_dropped_for_the_run(self):
    llm = self.make([api_error(400, "unknown field: thinking"), stream_chunks("a"), stream_chunks("b")])
    llm.complete("x", None, "u", max_tokens=10); llm.complete("y", None, "u", max_tokens=10)
    self.assertIn("extra_body", self.client.requests[0])
    self.assertNotIn("extra_body", self.client.requests[1]); self.assertNotIn("extra_body", self.client.requests[2])
    self.assertEqual(self.sleeps, [])

def test_platform_errors_wait_and_retry(self):
    c = self.make([api_error(503, "busy"), connection_error(), stream_chunks("ok")]).complete("x", None, "u", max_tokens=10)
    self.assertEqual((c.text, self.sleeps), ("ok", [15, 30]))

def test_gives_up_after_the_last_wait(self):
    llm = self.make([api_error(503, "busy")] * 5)
    with self.assertRaises(LLMError): llm.complete("x", None, "u", max_tokens=10)
    self.assertEqual((self.sleeps, len(self.client.requests)), ([15, 30, 60, 120], 5))

def test_other_client_errors_fail_at_once(self):
    llm = self.make([api_error(400, "messages too long")])
    with self.assertRaises(LLMError): llm.complete("x", None, "u", max_tokens=10)
    self.assertEqual((len(self.client.requests), self.sleeps), (1, []))

def test_blank_runaway_stops_the_stream(self):
    c = self.make([stream_chunks("{" + " " * 3000 + "}", pieces=60)]).complete("x", None, "u", max_tokens=32000)
    self.assertEqual(c.finish_reason, "runaway"); self.assertLess(len(c.text), 3002)

def test_runaway_is_retried_once_with_a_note(self):
    c = self.make([stream_chunks(" " * 2500, pieces=50), stream_chunks("fine")]).complete_long("x", None, "u", max_tokens=10)
    self.assertEqual(c.text, "fine")
    self.assertTrue(self.client.requests[1]["messages"][-1]["content"].endswith(config.RUNAWAY_PROMPT))

def test_cut_answer_is_continued_without_overlap(self):
    llm = self.make([stream_chunks("line one\nline two is long", finish="length"), stream_chunks("line two is long\nline three")])
    c = llm.complete_long("plan", "S", "U", max_tokens=10)
    self.assertEqual(c.text, "line one\nline two is long\nline three")
    messages = self.client.requests[1]["messages"]
    self.assertEqual(messages[-2], {"role": "assistant", "content": "line one\nline two is long"})
    self.assertEqual(messages[-1], {"role": "user", "content": config.CONTINUE_PROMPT})

def test_continuation_stops_after_two(self):
    c = self.make([stream_chunks(f"part{i} ", finish="length") for i in range(3)]).complete_long("x", None, "u", max_tokens=10)
    self.assertEqual((c.finish_reason, len(self.client.requests)), ("length", 3))

def test_cost_uses_the_cached_price_and_platform_factor(self):
    u = Usage(); u.add("x", Completion("", "stop", input_tokens=1_000_000, cached_tokens=500_000, output_tokens=100_000))
    self.assertAlmostEqual(u.totals()["list_cny"], 0.91); self.assertAlmostEqual(u.totals()["billed_cny"], 1.82)

def test_at_most_four_requests_in_flight(self):
    client = FakeClient([stream_chunks("x") for _ in range(8)], delay=0.05)
    llm = LLM(client=client, sleep=lambda s: None)
    threads = [threading.Thread(target=llm.complete, args=(f"c{i}", None, "u"), kwargs={"max_tokens": 5}) for i in range(8)]
    for t in threads: t.start()
    for t in threads: t.join()
    self.assertLessEqual(client.max_in_flight, 4)

def test_calls_are_logged_without_the_key(self):
    with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-secret-123"}):
        LLM(client=FakeClient([stream_chunks("ok")]), log_dir=Path(d), sleep=lambda s: None).complete("plan", "S", "U", max_tokens=5)
        names = {p.name for p in Path(d).iterdir()}
        self.assertTrue({"001-plan.prompt.txt", "001-plan.response.txt", "calls.jsonl"} <= names)
        self.assertNotIn("sk-secret-123", "".join(p.read_text() for p in Path(d).iterdir()))

def test_missing_key_is_a_clear_error(self):
    with mock.patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
        with self.assertRaisesRegex(LLMError, "OPENAI_API_KEY"): LLM()
```

- [ ] **Step 2:** Run `.venv/bin/python -m unittest tests.test_llm -v`. Expected: import errors.
- [ ] **Step 3:** Implement `llm.py` and `tests/fakes.py` by the rules above.
- [ ] **Step 4:** Run the file, then the suite. Expected: all pass.
- [ ] **Step 5:** Change log entry; commit `feat: model client with flash, no thinking, retries and continuation`.

### Task 2: Requirements reader and digest

**Files:**
- Create: `arcflash/spec.py`, `tests/test_spec.py`, `tests/fixtures/specs/notes/requirements.yaml` (content below), `tests/fixtures/specs/notes/reference/notes.png` (a 40×30 white PNG made once with Pillow and committed), `tests/fixtures/specs/bookstack-lite/requirements.yaml` (a copy of `docs/test-inputs/bookstack-lite/requirements/requirements.yaml`)

**Interfaces:**
- Produces:

```python
@dataclass
class ImageRef:  ids: list[str]; path: str; page: str      # path relative to the folder, e.g. "reference/index.png"
@dataclass
class Step:  id: str; given: str; when: str; then: str; uses: list[str]
@dataclass
class Scenario:  id: str; name: str; requirement: str; steps: list[Step]
@dataclass
class Requirement:
    id: str; name: str; text: str; parent: str | None; children: list[str]
    dependencies: list[str]; image_ids: list[str]; scenarios: list[Scenario]
    @property
    def is_leaf(self) -> bool
@dataclass
class Spec:
    title: str; text: str
    requirements: dict[str, Requirement]       # file order
    leaves: list[str]
    scenarios: list[Scenario]                  # file order
    images: list[ImageRef]                     # one per distinct path, in first-reference order
    assets: list[str]                          # paths under assets/, sorted
    notes: str                                 # extra .md/.txt files, "" when none
    role_names: list[tuple[str, str]]          # (role, name) from "Name"(role=x), no names containing "{"
    corpus: str                                # every text in the document, for exact-name lookups
    digest: str                                # Appendix B.1
class SpecError(ValueError): ...
def load_spec(folder: Path) -> Spec
```

Rules: `description` may be a mapping (`text`, `image`) or a plain string; missing `id`s are generated as `REQ-<n>`, `SCN-<requirement>-<n>`, `STEP-<scenario>-<n>`; `references` entries `\ref[requirement](X)` become `uses`, `\ref[image](X)` are dropped from steps (images are listed on the requirement); extra notes are the `*.md` and `*.txt` files at the folder's top level except `requirements.md`, empty ones skipped, each cut at 20,000 characters, sorted by name; role names match `["“]([^"”\n]{1,120})["”]\s*\(role=([a-z]+)\)`.

The notes fixture (`tests/fixtures/specs/notes/requirements.yaml`), used by Tasks 2, 5, 6, 8, 9 and 11:

```yaml
id: ROOT
name: Notes
description:
  text: A small public notebook. Dates use UTC and the shared clock 2026-01-01T09:00:00Z.
scenarios: []
children:
- id: REQ-1
  name: Notes
  description:
    text: Manage notes.
  scenarios: []
  children:
  - id: REQ-1.1
    name: Browse notes
    description:
      text: Opening / shows a "Notes"(role=link) link in navigation. Clicking it shows "Note list"(role=region) with every note once as a link named by its title.
      image:
      - id: IMG-NOTES
        reference: reference/notes.png
        page: notes
    scenarios:
    - id: SCN-REQ-1.1-01
      name: List a created note
      steps:
      - id: STEP-REQ-1.1-01-01
        Given: A UI-created note Note 1.1 with body Body 1.1.
        When: Click Notes and inspect Note list.
        Then: Exactly one entry links the note title.
        references:
        - \ref[requirement](REQ-1.2)
        - \ref[image](IMG-NOTES)
    children: []
    dependencies: [REQ-1.2]
  - id: REQ-1.2
    name: Create a note
    description:
      text: From Notes, Create Note opens Title and Body text fields. Save Note creates the note and opens it with its title as a heading and its body. Cancel returns to Notes without creating it.
    scenarios:
    - id: SCN-REQ-1.2-01
      name: Save a new note
      steps:
      - id: STEP-REQ-1.2-01-01
        Given: No note has the isolated name Note 1.2.
        When: Click Notes and Create Note, fill Title and Body, then Save Note. Reload.
        Then: The note's title heading and body are visible before and after reload.
    children: []
    dependencies: []
  - id: REQ-1.3
    name: Delete a note
    description:
      text: Clicking "Delete"(role=button) on a note opens a confirmation with "Confirm Delete"(role=button) and "Cancel"(role=button). Confirm Delete removes the note and returns to Notes.
    scenarios:
    - id: SCN-REQ-1.3-01
      name: Confirm deletion
      steps:
      - id: STEP-REQ-1.3-01-01
        Given: A UI-created note Note 1.3 is open.
        When: Click Delete, then Confirm Delete.
        Then: Note list has no entry for the note.
        references:
        - \ref[requirement](REQ-1.2)
    children: []
    dependencies: [REQ-1.2]
  dependencies: []
dependencies: []
```

- [ ] **Step 1: Write the failing tests** (`LITE`, `NOTES` under `FIXTURES / "specs"`, `SAMPLE = AGENT_ROOT / "input"`):

```python
def test_lite_tree(self):
    s = load_spec(LITE)
    self.assertEqual(s.leaves, ["REQ-1.1", "REQ-2.1", "REQ-2.2", "REQ-2.3", "REQ-2.4", "REQ-2.5", "REQ-3.1", "REQ-3.2"])
    self.assertEqual((len(s.scenarios), len(s.images), s.title), (12, 7, "BookStack knowledge base"))

def test_sample_tree_and_shared_image(self):
    s = load_spec(SAMPLE)
    self.assertEqual((s.leaves, len(s.scenarios)), (["REQ-1", "REQ-2", "REQ-3"], 9))
    home = next(i for i in s.images if i.path == "reference/homepage.png")
    self.assertEqual(home.ids, ["IMG-HOMEPAGE", "IMG-LOGOUT"])

def test_role_names(self):
    self.assertEqual(set(load_spec(LITE).role_names), {("link", "Books"), ("region", "Book list"),
        ("button", "Delete"), ("button", "Confirm Delete"), ("button", "Cancel")})

def test_digest_keeps_every_text_and_is_stable(self):
    a, b = load_spec(LITE).digest, load_spec(LITE).digest
    self.assertEqual(a, b)
    for needle in ("2026-10-06T12:00:00Z", "Write your page content here...", "SCN-REQ-3.2-02",
                   "Uses: REQ-2.3", "GROUP REQ-2: Manage books", "Save Book"):
        self.assertIn(needle, a)
    self.assertNotIn("\\ref[", a)

def test_digest_format(self):
    d = load_spec(NOTES).digest
    self.assertTrue(d.startswith("APPLICATION: Notes\nA small public notebook."))
    self.assertIn("REQ-1.1: Browse notes\nDepends on: REQ-1.2\nScreenshots: IMG-NOTES (page notes)\n", d)
    self.assertIn("  Step STEP-REQ-1.1-01-01\n    Given: A UI-created note Note 1.1 with body Body 1.1.\n", d)

def test_notes_and_assets(self):
    # temp copy of NOTES + assets/logo.png + prerequisites.md "Seeded user: alice" + requirements.md "ignored"
    self.assertEqual(s.assets, ["logo.png"])
    self.assertIn("ASSETS (served at /assets/<name>): logo.png", s.digest)
    self.assertIn("Seeded user: alice", s.digest); self.assertNotIn("ignored", s.digest)

def test_odd_shapes_load(self):
    # temp YAML with two leaves under the root: one whose description is a plain string and that has no scenarios;
    # one with a scenario that has no id and an image entry without a page
    self.assertEqual(len(s.leaves), 2); self.assertTrue(s.scenarios[0].id.startswith("SCN-"))

def test_missing_yaml(self):
    with self.assertRaisesRegex(SpecError, "requirements.yaml"): load_spec(Path(tempfile.mkdtemp()))
```

- [ ] **Step 2:** Run `tests.test_spec`. Expected: import errors.
- [ ] **Step 3:** Implement `spec.py`; the digest follows Appendix B.1 exactly.
- [ ] **Step 4:** Run the file and the suite. Expected: all pass.
- [ ] **Step 5:** Change log; commit `feat: requirements reader and compact digest`.

### Task 3: File blocks and edits

**Files:**
- Create: `arcflash/blocks.py`, `tests/test_blocks.py`

**Interfaces:**
- Produces:

```python
@dataclass
class Edit:  path: str; search: str | None; replace: str        # search None = replace the whole file
def is_allowed_path(path: str) -> bool        # only the generated file keys (File Structure section)
def parse_file_blocks(text: str) -> dict[str, str]
def parse_edits(text: str) -> list[Edit]      # EDIT blocks and FILE blocks, in answer order
def apply_edits(files: dict[str, str], edits: list[Edit]) -> tuple[dict[str, str], list[str]]
def render_files(files: dict[str, str]) -> str   # "=== <path> ===\n<content>" sections, for prompts
```

Rules: block syntax is Appendix B.3; text outside blocks is ignored; a block without its end line is dropped; one surrounding Markdown fence inside a block is removed; content ends with exactly one newline. `apply_edits` applies edits in order to a copy: an exact, unique match first; then a match that ignores trailing spaces on each line; problems use these exact texts: `"<path>: SEARCH text not found: <first SEARCH line>"`, `"<path>: SEARCH text matches <n> places; add lines to make it unique"`, `"<path>: file does not exist; send a file block"`, `"<path>: path not allowed"`. A failed edit changes nothing.

- [ ] **Step 1: Write the failing tests:**

```python
def test_two_file_blocks(self):
    files = parse_file_blocks("=== FILE: backend/app.js ===\na\n=== END FILE ===\n=== FILE: frontend/src/App.jsx ===\nb\n=== END FILE ===\n")
    self.assertEqual(files, {"backend/app.js": "a\n", "frontend/src/App.jsx": "b\n"})

def test_prose_and_fences_around_blocks_are_ignored(self):
    text = "Here it is:\n=== FILE: backend/app.js ===\n```js\na\n```\n=== END FILE ===\nDone."
    self.assertEqual(parse_file_blocks(text), {"backend/app.js": "a\n"})

def test_cut_off_block_is_dropped(self):
    self.assertEqual(parse_file_blocks("=== FILE: backend/app.js ===\na\n"), {})

def test_only_generated_paths_are_allowed(self):
    for p in ["backend/app.js", "frontend/src/shared.jsx", "frontend/src/App.jsx", "frontend/src/pages/main.jsx", "tests/scenarios-2.spec.ts"]:
        self.assertTrue(is_allowed_path(p), p)
    for p in ["../x.js", "/etc/passwd", "backend/server.js", "frontend/src/api.js", "frontend/src/pages/Main.jsx", "tests/helpers.ts", "deploy.sh"]:
        self.assertFalse(is_allowed_path(p), p)

def test_edit_exact(self): ...            # one pair replaces one unique place
def test_edit_ignores_trailing_spaces(self): ...
def test_ambiguous_edit_is_refused(self):
    self.assertEqual(problems, ["frontend/src/App.jsx: SEARCH text matches 2 places; add lines to make it unique"])
def test_missing_search_is_refused(self):
    self.assertEqual(problems, ["frontend/src/App.jsx: SEARCH text not found: const x = 1;"])
def test_several_pairs_in_one_block(self): ...
def test_file_block_in_a_repair_replaces_the_file(self):
    self.assertEqual(parse_edits(file_block), [Edit("backend/app.js", None, "new\n")])
def test_edit_to_a_missing_file_is_refused(self):
    self.assertEqual(problems, ["frontend/src/pages/extra.jsx: file does not exist; send a file block"])
def test_disallowed_edit_is_refused(self):
    self.assertEqual(problems, ["deploy.sh: path not allowed"])
```

- [ ] **Step 2:** Run `tests.test_blocks`. Expected: import errors.
- [ ] **Step 3:** Implement `blocks.py`.
- [ ] **Step 4:** Run; all pass.
- [ ] **Step 5:** Change log; commit `feat: file blocks and search/replace edits`.

### Task 4: Templates, process helpers and the workspace

**Files:**
- Create: `arcflash/template/app/` (`package.json`, `deploy.sh`, `backend/package.json`, `backend/server.js`, `backend/app.js`, `frontend/package.json`, `frontend/vite.config.js`, `frontend/index.html`, `frontend/src/main.jsx`, `frontend/src/api.js`, `frontend/src/index.css`, `frontend/src/shared.jsx`, `frontend/src/App.jsx`, `frontend/src/pages/main.jsx`), `arcflash/template/harness/` (`package.json`, `playwright.config.ts`, `tests/helpers.ts`, `tests/smoke.spec.ts`), `arcflash/proc.py`, `arcflash/workspace.py`, `tests/test_workspace.py`, `tests/test_template_integration.py`

**Interfaces:**
- Produces in `arcflash/proc.py`:

```python
@dataclass
class ProcResult:  returncode: int; output: str; seconds: float; timed_out: bool = False
def local_env(extra: dict[str, str] | None = None) -> dict[str, str]   # os.environ + NO_PROXY/no_proxy + extra
def run(args: list[str], cwd: Path, *, timeout: float, env: dict[str, str] | None = None) -> ProcResult   # stdout+stderr merged; kills the process group on timeout
def start(args: list[str], cwd: Path, *, env: dict[str, str], log_path: Path) -> subprocess.Popen   # new process group, output to log_path
def stop(process: subprocess.Popen) -> None        # SIGTERM to the group, 5 s, then SIGKILL
def free_port() -> int
def wait_for_http(url: str, timeout: float, process: subprocess.Popen | None = None) -> bool   # no proxies; False as soon as the process exits
def tail(text: str, lines: int = 60) -> str
def npm() -> str                                    # path to npm, or raise FileNotFoundError
```

- Produces in `arcflash/workspace.py`:

```python
class WorkspaceError(RuntimeError): ...
class Workspace:
    def __init__(self, out: Path) -> None
    out: Path; arc: Path; harness: Path; versions: Path; check_dir: Path; calls_dir: Path
    def init(self, req_dir: Path, assets: list[str]) -> None
    def write(self, files: dict[str, str]) -> None              # keys are generated file keys
    def read_generated(self) -> dict[str, str]
    def reset_to_template(self) -> None                         # removes every generated file (app and tests), then writes the template's placeholder app files
    def snapshot(self, label: str, meta: dict) -> Path          # .arc/versions/<label>/ with files + meta.json
    def restore(self, snapshot: Path) -> None                   # exact file set of the snapshot
    def install_app(self) -> ProcResult                         # npm install --include=dev --include=optional --no-audit --no-fund; one retry after 30 s
    def ship(self) -> None
    def save_json(self, name: str, data) -> None                # .arc/<name>
    def save_text(self, name: str, text: str) -> None
```

Template contents (behavior; write the code yourself):
- `package.json`: name `arc-application`, private, `"type": "module"`, `"engines": {"node": ">=22.12.0"}`, workspaces `backend` and `frontend`, `"allowScripts": {"better-sqlite3": true, "esbuild": true}`, scripts `build` = `npm run build -w @arc/frontend`, `start` = `npm run start -w @arc/backend`.
- `deploy.sh`: the upstream one unchanged (install with dev and optional, build, `exec npm run start`); mode 755.
- `backend/package.json`: `@arc/backend`, `"type": "module"`, `start` = `node server.js`, dependencies express (exact 4.x) and better-sqlite3 12.2.0.
- `backend/server.js`: database file from `DATABASE_URL` or `backend/data/app.db` next to the file (folder created; `:memory:` allowed); `journal_mode = WAL`, `foreign_keys = ON`; `express.json({limit: "5mb"})`; a small middleware that fills `req.cookies` from the `Cookie` header (URL-decoded); `GET /api/health` → `{"status": "ok"}`; `registerApi(app, db)` from `./app.js`; `app.use("/api", ...)` → 404 `{"error": "Unknown API route"}`; an error handler → 500 `{"error": "Internal error"}` with the error logged; if `../frontend/dist` exists, static files plus `app.get("*")` → `index.html`; listen on `Number(process.env.PORT || 3000)` and log the port.
- `backend/app.js` (placeholder): `export function registerApi(app, db) {}`.
- `frontend/package.json`: `@arc/frontend`, `"type": "module"`, `build` = `vite build`, `dev` = `vite`; dependencies react 18.3.1, react-dom 18.3.1, react-router-dom (exact 6.x); devDependencies vite 7.1.4, @vitejs/plugin-react 5.0.2, tailwindcss and @tailwindcss/vite (exact 4.x).
- `frontend/vite.config.js`: plugins `react()` and `tailwindcss()`; dev proxy `/api` → `http://127.0.0.1:3000`.
- `frontend/index.html`: title "Application", `<div id="root">`, module script `/src/main.jsx`.
- `frontend/src/main.jsx`: `createRoot(...).render(<BrowserRouter><App /></BrowserRouter>)`, imports `./index.css`. No StrictMode.
- `frontend/src/api.js`: `api.get(path)`, `api.post(path, body)`, `api.put(path, body)`, `api.patch(path, body)`, `api.del(path)`; JSON in and out, `credentials: "same-origin"`; resolves to `{ok, status, data}`; a network error resolves to `{ok: false, status: 0, data: {error: "Network error"}}`; a non-JSON body becomes `{error: <text>}`.
- `frontend/src/index.css`: `@import "tailwindcss";` and a plain body font.
- Placeholders: `shared.jsx` exports `AppProvider` (renders children), `useApp` (returns `{}`) and `Layout` (renders children); `App.jsx` routes `/` to `PageHome` from `./pages/main.jsx` and wraps it; `pages/main.jsx` exports `PageHome` showing `<h1>Application</h1>`.
- Harness `package.json`: private, devDependencies `@playwright/test` 1.64.1.
- Harness `playwright.config.ts`: `testDir: "./tests"`, `outputDir: "./test-results"`, workers `Number(process.env.ARCFLASH_WORKERS || 4)`, `retries: 0`, `timeout: 30000`, `expect: {timeout: 5000}`, reporter `[["json", {outputFile: "results.json"}]]`, `use: {baseURL: process.env.ARCFLASH_BASE_URL, headless: true, trace: "off", screenshot: "off", video: "off"}`.
- Harness `tests/helpers.ts` exports: `test` (the Playwright `test` extended with an automatic fixture that, after a test whose status differs from the expected one, attaches `failure-context` as JSON `{url, aria}`, where `aria` is `page.locator("body").ariaSnapshot()` with a 2 s timeout, or `""`), `expect`, and these lookups, each `(surface, name)` with `exact: true` by role: `link`, `button`, `textbox`, `combobox`, `checkbox`, `radio`, `radiogroup`, `heading`, `region`; `action(surface, name)` = `button(...).or(link(...))`; `dialog(surface, name?)` and `alert(surface, name?)`; `text(surface, value)` = `getByText(value, {exact: true})`; `uniqueName(base)` = `` `${base} [${16 hex chars}-w${workerIndex}-${title slug}]` `` where the slug is the test title with runs of non-alphanumerics turned into `-`, trimmed, at most 60 characters (the shape of the grader's names); `invalidateSession(page)` = replace the value of every cookie in the context with `invalid-` plus 16 hex characters.
- Harness `tests/smoke.spec.ts`: reads the JSON file named by `ARCFLASH_SMOKE` (a list of `{route, controls: [{role, name}]}`); one test per route, titled `smoke <route>`: collect page errors and `/api/` responses with status 500 or more; `goto(route)`; wait for `networkidle`; soft-assert `#root` has a child; for each control, soft-assert `getByRole(role, {name, exact: true}).count() <= 1` with the message `` `${n} elements with role ${role} and name "${name}" (at most one allowed)` ``; soft-assert the error list is empty, with the errors as the message.

Workspace rules: `init` refuses a non-empty `out` that lacks `.arc/arcflash.json` (`WorkspaceError`), and wipes one that has it; copies `template/app` into `out` (keeping file modes), `template/harness` into `out/.arc/harness`, and each asset to `frontend/public/assets/<name>`; writes the marker. `write` maps `tests/...` keys to `.arc/harness/tests/...`. `ship` removes `backend/data/`, `.arc/check/` and `.arc/harness/node_modules/`, and nothing else.

- [ ] **Step 1:** Resolve the four open versions: `npm view express@4 version`, `npm view react-router-dom@6 version`, `npm view tailwindcss@4 version`, `npm view @tailwindcss/vite@4 version`; take the last line of each. Record them in the change log.
- [ ] **Step 2: Write the failing tests** in `tests/test_workspace.py` (unit) and `tests/test_template_integration.py` (integration):

```python
def test_init_copies_template_assets_and_marker(self):
    for rel in ["package.json", "deploy.sh", "backend/server.js", "backend/app.js", "frontend/src/main.jsx",
                "frontend/public/assets/logo.png", ".arc/arcflash.json", ".arc/harness/tests/helpers.ts"]:
        self.assertTrue((out / rel).exists(), rel)
    self.assertTrue((out / "deploy.sh").stat().st_mode & 0o111)

def test_init_refuses_foreign_content(self):
    (out / "keep.txt").write_text("x")
    with self.assertRaises(WorkspaceError): Workspace(out).init(NOTES, [])
    # after a successful init and a stray file inside, a second init wipes it

def test_workspace_path_with_spaces(self):        # out = tmp / "out dir with spaces"; init, write, read_generated work

def test_tests_are_written_into_the_harness(self):
    ws.write({"backend/app.js": "x\n", "tests/scenarios-1.spec.ts": "y\n"})
    self.assertEqual((out / ".arc/harness/tests/scenarios-1.spec.ts").read_text(), "y\n")
    self.assertEqual(ws.read_generated()["tests/scenarios-1.spec.ts"], "y\n")

def test_snapshot_restore_round_trip_removes_extra_files(self):
    # write v1, snapshot, write v2 plus frontend/src/pages/extra.jsx, restore → v1 content and no extra.jsx

def test_reset_to_template(self):                 # App.jsx equals the template placeholder again; extra pages and harness tests are gone

def test_ship_removes_test_data_and_harness_modules_but_keeps_runner_files(self):
    # create backend/data/app.db, .arc/check/test.db, .arc/harness/node_modules/x, .arc/runner-events.jsonl
    ws.ship()
    self.assertFalse((out / "backend/data").exists()); self.assertFalse((out / ".arc/harness/node_modules").exists())
    self.assertTrue((out / ".arc/runner-events.jsonl").exists()); self.assertTrue((out / "backend/app.js").exists())

def test_template_is_javascript_with_exact_versions(self):
    self.assertEqual([p for p in TEMPLATE_APP.rglob("*") if p.suffix in {".ts", ".tsx"}], [])
    # every version in template/app/**/package.json and template/harness/package.json matches ^\d+\.\d+\.\d+$

def test_local_env_bypasses_proxies(self):
    env = proc.local_env()
    for key in ("NO_PROXY", "no_proxy"): self.assertIn("127.0.0.1", env[key]); self.assertIn("localhost", env[key])

@integration
def test_template_app_installs_builds_and_starts(self):
    # init in tmp / "template run"; install_app() rc 0; npm run build rc 0; start server.js on free_port() with
    # DATABASE_URL in .arc/check; GET /api/health == {"status": "ok"}; GET / and GET /deep/link contain '<div id="root">';
    # GET /api/nothing → 404; stop → the port refuses connections
```

- [ ] **Step 3:** Run both files (the integration one with `ARCFLASH_INTEGRATION=1`). Expected: failures and import errors.
- [ ] **Step 4:** Write the templates, `proc.py` and `workspace.py`.
- [ ] **Step 5:** Run both files and the suite. Expected: all pass.
- [ ] **Step 6:** Change log (with the resolved versions); commit `feat: app and harness templates, workspace and process helpers`.

### Task 5: Golden app and static checks

**Files:**
- Create: `tests/fixtures/golden/plan.json` (content below), `tests/fixtures/golden/app/backend/app.js`, `tests/fixtures/golden/app/frontend/src/shared.jsx`, `tests/fixtures/golden/app/frontend/src/App.jsx`, `tests/fixtures/golden/app/frontend/src/pages/main.jsx`, `tests/fixtures/golden/tests/scenarios-1.spec.ts`, `arcflash/check_static.py`, `tests/test_check_static.py`, and `tests/golden.py` (helpers `golden_plan() -> dict`, `golden_files() -> dict[str, str]` keyed by generated file keys, including the test file)

**Interfaces:**
- Produces:

```python
def normalize_api_path(path: str) -> str
def frontend_api_calls(sources: dict[str, str]) -> set[tuple[str, str]]   # (METHOD, normalized path)
def backend_routes(source: str) -> set[tuple[str, str]]
def static_issues(files: dict[str, str], plan: dict) -> list[str]
```

The golden plan (`tests/fixtures/golden/plan.json`); it must also pass Task 8's validation against the notes fixture:

```json
{
 "app": {"title": "Notes", "notes": ["Dates use UTC and the shared clock 2026-01-01T09:00:00Z."]},
 "auth": {"accounts": false},
 "tables": [{"name": "notes", "columns": ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "body TEXT NOT NULL DEFAULT ''", "created_at TEXT NOT NULL"]}],
 "seed": [],
 "api": [
  {"method": "GET", "path": "/api/notes", "request": {}, "response": "{\"notes\": [{\"id\": 1, \"title\": \"...\"}]}", "errors": [], "reqs": ["REQ-1.1"]},
  {"method": "POST", "path": "/api/notes", "request": {"title": "string", "body": "string"}, "response": "{\"note\": {\"id\": 1, \"title\": \"...\", \"body\": \"...\"}}", "errors": ["400 {\"error\": \"Title is required\"}"], "reqs": ["REQ-1.2"]},
  {"method": "GET", "path": "/api/notes/:id", "request": {}, "response": "{\"note\": {\"id\": 1, \"title\": \"...\", \"body\": \"...\"}}", "errors": ["404 {\"error\": \"Note not found\"}"], "reqs": ["REQ-1.2", "REQ-1.3"]},
  {"method": "DELETE", "path": "/api/notes/:id", "request": {}, "response": "{\"ok\": true}", "errors": ["404 {\"error\": \"Note not found\"}"], "reqs": ["REQ-1.3"]}
 ],
 "layout": {"controls": [{"role": "link", "name": "Notes", "to": "/notes", "when": "always"}]},
 "pages": [
  {"id": "home", "route": "/", "title": "Notes", "layout": true, "module": "main", "reqs": ["REQ-1.1"], "controls": [], "shows": ["a short welcome text"], "flows": []},
  {"id": "notes", "route": "/notes", "title": "Notes", "layout": true, "module": "main", "reqs": ["REQ-1.1", "REQ-1.2", "REQ-1.3"],
   "controls": [{"role": "region", "name": "Note list", "when": "always"}, {"role": "link", "name": "Create Note", "when": "always"}],
   "shows": ["each note once, as a link named by its title, inside Note list"], "flows": []},
  {"id": "note_new", "route": "/notes/new", "title": "Create Note", "layout": true, "module": "main", "reqs": ["REQ-1.2"],
   "controls": [{"role": "textbox", "name": "Title", "when": "always"}, {"role": "textbox", "name": "Body", "when": "always"}, {"role": "button", "name": "Save Note", "when": "always"}, {"role": "button", "name": "Cancel", "when": "always"}],
   "shows": [], "flows": ["Save Note: POST /api/notes, then open /notes/:id", "Cancel: open /notes without saving"]},
  {"id": "note", "route": "/notes/:id", "title": "Note", "layout": true, "module": "main", "reqs": ["REQ-1.2", "REQ-1.3"],
   "controls": [{"role": "button", "name": "Delete", "when": "always"}, {"role": "button", "name": "Confirm Delete", "when": "after Delete"}, {"role": "button", "name": "Cancel", "when": "after Delete"}],
   "shows": ["the note title as an h1", "the note body"], "flows": ["Confirm Delete: DELETE /api/notes/:id, then open /notes"]}
 ],
 "modules": [{"id": "main", "pages": ["home", "notes", "note_new", "note"]}]
}
```

The golden app, written by hand to rules 1 to 15 of Appendix A.1 (it is also our reference for what good generated code looks like):
- `backend/app.js`: `registerApi(app, db)` creates the `notes` table; `now()` is 2026-01-01T09:00:00Z plus the time since start; the four planned routes with the planned shapes; an empty title → 400 `{"error": "Title is required"}`; an unknown id → 404 `{"error": "Note not found"}`; every handler wrapped so an exception answers 500.
- `shared.jsx`: `AppProvider`, `useApp`, and `Layout` with one `<nav>` holding `<Link to="/notes">Notes</Link>`, then `<main>{children}</main>`.
- `App.jsx`: routes `/`, `/notes`, `/notes/new`, `/notes/:id` and `*` ("Page not found" heading), each inside `Layout`.
- `pages/main.jsx`: `PageHome` (heading "Notes", a sentence, no links); `PageNotes` (heading "Notes", link "Create Note" to `/notes/new`, `<section aria-label="Note list">` with one link per note named by its title); `PageNoteNew` (labelled text input "Title", labelled textarea "Body", submit button "Save Note", button "Cancel" back to `/notes`; on save `POST`, then open `/notes/<id>`; an error message in `role="alert"`); `PageNote` (loads the note; `<h1>` title; body in its own `<p>`; button "Delete" opens `<div role="dialog" aria-label="Delete note">` with buttons "Confirm Delete" and "Cancel"; Confirm deletes, then opens `/notes`).
- `tests/scenarios-1.spec.ts`: three tests titled `SCN-REQ-1.1-01 List a created note`, `SCN-REQ-1.2-01 Save a new note`, `SCN-REQ-1.3-01 Confirm deletion`, written exactly as Appendix A.8 asks (start at `/`, click "Notes", `action(page, "Create Note")`, `uniqueName("Note 1.1")` and so on).

Static check rules, with the exact problem texts:
1. A missing generated file: `missing file <key>` (for `backend/app.js`, `frontend/src/shared.jsx`, `frontend/src/App.jsx` and each module file).
2. `backend/app.js does not export registerApi`.
3. Each planned page: `frontend/src/pages/<module>.jsx does not export <Component>` (an export is `export function X`, `export const X` or `X` inside `export { ... }`).
4. Each planned route: `frontend/src/App.jsx has no route "<route>"` (the route must appear in double or single quotes).
5. Each frontend call, read from `api.<get|post|put|patch|del>(` plus a string or template literal starting with `/api/` (`del` means DELETE; a literal followed by `+` and ending in `/` gets one more `:p` segment): `frontend calls <METHOD> <path> but backend/app.js has no such route`.
6. Each planned API: `plan API <METHOD> <path> is not implemented in backend/app.js`.
7. When the backend has no `app.<method>("/api/...")` call at all: `backend/app.js registers no app.<method>("/api/...") routes; register every route on app with its full path` (and rules 5 and 6 are skipped).
8. Each planned control, page or layout: `<role> "<name>" (page <id>) does not appear in the frontend code` or `<role> "<name>" (layout) does not appear in the frontend code`. The name counts as present when it stands whole between quotes (`"`, `'` or a backtick) or between `>` and `<`, surrounding whitespace ignored, in any frontend file. A plain substring search would be wrong: "Body" would match `setBody`.
9. `<file> uses window.<alert|confirm|prompt>; use an in-page role=dialog or role=alert instead` (also for a bare `confirm(`, `alert(` or `prompt(` that is not a method call).
10. `<file> uses an input of type "<date|number>"; use type="text" (rule 3)`.
11. `<file> imports "<name>", which is not installed; use only the fixed stack` (allowed: relative paths, `node:*`, `config.NODE_BUILTINS`, and `config.BACKEND_PACKAGES` or `config.FRONTEND_PACKAGES` for the side).

`normalize_api_path`: drop the query string; `${...}` and `:name` segments become `:p`; drop a trailing `/` (except for `/`).

- [ ] **Step 1:** Write the golden fixture files and `tests/golden.py`.
- [ ] **Step 2: Write the failing tests:**

```python
def test_golden_app_is_clean(self):
    self.assertEqual(static_issues(golden_files(), golden_plan()), [])

def test_normalize_api_path(self):
    self.assertEqual(normalize_api_path("/api/notes/${id}/tags?x=1"), "/api/notes/:p/tags")
    self.assertEqual(normalize_api_path("/api/notes/:noteId"), "/api/notes/:p")
    self.assertEqual(normalize_api_path("/api/notes/"), "/api/notes")

def test_frontend_calls(self):
    src = {"frontend/src/pages/main.jsx": "api.get(`/api/notes/${id}`); api.post(\"/api/notes\", b); api.del('/api/notes/' + id)"}
    self.assertEqual(frontend_api_calls(src), {("GET", "/api/notes/:p"), ("POST", "/api/notes"), ("DELETE", "/api/notes/:p")})

def test_backend_routes(self):
    self.assertEqual(backend_routes('app.get("/api/notes/:id", h); app.delete(\'/api/notes/:id\', h)'),
                     {("GET", "/api/notes/:p"), ("DELETE", "/api/notes/:p")})

def test_each_problem_message(self):
    # one subTest per rule: mutate golden_files() or golden_plan() and assert the exact text is in static_issues(...)
    # e.g. replace 'aria-label="Note list"' → '"region \\"Note list\\" (page notes) does not appear in the frontend code"'
    #      add 'api.post("/api/notes/" + id + "/tags", {})' → 'frontend calls POST /api/notes/:p/tags but backend/app.js has no such route'
    #      add 'if (window.confirm("x"))' → 'frontend/src/pages/main.jsx uses window.confirm; use an in-page role=dialog or role=alert instead'
    #      add 'import { v4 } from "uuid";' to app.js → 'backend/app.js imports "uuid", which is not installed; use only the fixed stack'

def test_unicode_control_names_are_found(self):
    plan = golden_plan(); plan["pages"][1]["controls"].append({"role": "button", "name": "下一步", "when": "always"})
    self.assertIn('button "下一步" (page notes) does not appear in the frontend code', static_issues(golden_files(), plan))
    files = golden_files(); files["frontend/src/pages/main.jsx"] += "\nconst label = \"下一步\";\n"
    self.assertNotIn('button "下一步" (page notes) does not appear in the frontend code', static_issues(files, plan))
```

- [ ] **Step 3:** Run `tests.test_check_static`. Expected: import errors.
- [ ] **Step 4:** Implement `check_static.py`.
- [ ] **Step 5:** Run; all pass.
- [ ] **Step 6:** Change log; commit `feat: golden app fixture and static checks`.

### Task 6: Browser harness and the full check

**Files:**
- Create: `arcflash/harness.py`, `arcflash/check.py`, `tests/test_check.py`, `tests/test_check_integration.py`, `tests/fixtures/playwright/report.json`

**Interfaces:**
- Consumes: `Workspace`, `proc`, `static_issues`.
- Produces:

```python
# harness.py
@dataclass
class HarnessStatus:  ok: bool; log: str
@dataclass
class TestResult:  title: str; file: str; status: str; error: str = ""; url: str = ""; aria: str = ""
def prepare_harness(out: Path) -> HarnessStatus      # npm install in .arc/harness, then cli.js install chromium
def write_smoke_targets(harness: Path, plan: dict) -> Path   # .arc/harness/smoke.json
def run_playwright(harness: Path, base_url: str, smoke_file: Path, *, timeout: float) -> tuple[list[TestResult], list[str], str]
def parse_report(data: dict) -> tuple[list[TestResult], list[str]]   # results, file load errors

# check.py
@dataclass
class CheckReport:
    static_issues: list[str]; built: bool; build_log: str; booted: bool; boot_log: str; server_log: str
    smoke: list[TestResult]; scenarios: list[TestResult]; load_errors: list[str]; browser_checked: bool; seconds: float
    @property scenario_passed -> int; @property scenario_total -> int; @property smoke_passed -> int
    def rank(self) -> tuple          # (int(built), int(booted), scenario_passed, smoke_passed, -len(static_issues))
    def all_green(self) -> bool      # built, booted, no static issues, no load errors, every smoke and scenario test passed
    def to_prompt(self, max_chars: int = config.REPORT_CHARS) -> str   # Appendix B.4
    def to_json(self) -> dict
def run_check(ws: Workspace, plan: dict, *, harness_ok: bool) -> CheckReport
```

Rules: smoke targets are the planned pages whose route has no `:`, with the page's controls plus the layout's controls when the page has `"layout": true`, kept only for roles in `config.SMOKE_ROLES`. `run_playwright` deletes the old `results.json`, runs `node node_modules/@playwright/test/cli.js test` in the harness folder with `local_env` plus `ARCFLASH_BASE_URL`, `ARCFLASH_SMOKE` and `ARCFLASH_WORKERS=config.CHECK_WORKERS`. `parse_report` walks nested suites; each test takes its last result; the title is the spec title, the file is the file's base name, the error is the first 15 lines of the error message with ANSI codes removed, and `url` and `aria` come from the `failure-context` attachment (base64 JSON; `aria` cut at 2,500 characters); top-level `errors` become load errors. Results from `smoke.spec.ts` go to `smoke`, the rest to `scenarios`. `run_check` order: static issues; `node --check backend/app.js` (a failure adds `backend/app.js has a syntax error:` plus the output to the static issues); `npm run build` (on failure: return with `built=False`); start the server on `free_port()` with `DATABASE_URL=.arc/check/test.db` (deleted first); `wait_for_http(.../api/health, BOOT_TIMEOUT_SECONDS)` (on failure: `booted=False` with the log tail); the browser run only when `harness_ok`; always `stop` the server; keep the last 40 server log lines.

- [ ] **Step 1: Write the integration tests** in `tests/test_check_integration.py` (class decorated with `@integration`; `setUpClass` builds one workspace in `tmp / "check run"` from the notes fixture, writes `golden_files()`, runs `install_app()` and `prepare_harness()` once; each test writes its variant and `tearDown` writes the golden files back):

```python
def test_golden_app_passes_everything(self):
    r = run_check(self.ws, golden_plan(), harness_ok=True)
    self.assertTrue(r.built and r.booted); self.assertEqual(r.static_issues, [])
    self.assertEqual(sorted(t.title for t in r.smoke), ["smoke /", "smoke /notes", "smoke /notes/new"])
    self.assertEqual((r.scenario_passed, r.scenario_total), (3, 3)); self.assertTrue(r.all_green())

def test_duplicate_layout_link_fails_the_page_check(self):
    # add a second <Link to="/notes">Notes</Link> inside PageNotes
    failed = [t for t in r.smoke if t.status != "passed"]
    self.assertEqual(failed[0].title, "smoke /notes")
    self.assertIn('2 elements with role link and name "Notes" (at most one allowed)', failed[0].error)

def test_frontend_syntax_error_fails_the_build(self):
    self.assertFalse(r.built); self.assertIn("main.jsx", r.build_log); self.assertEqual(r.scenarios, [])

def test_backend_crash_fails_the_start(self):
    # registerApi throws new Error("boom at start")
    self.assertTrue(r.built); self.assertFalse(r.booted); self.assertIn("boom at start", r.boot_log)

def test_wrong_field_name_fails_a_scenario_with_an_aria_snapshot(self):
    # the label "Body" becomes "Content"
    failed = [t for t in r.scenarios if t.status != "passed"]
    self.assertTrue(failed); self.assertIn('textbox "Content"', failed[0].aria)
    self.assertIn('textbox "Body" (page note_new) does not appear in the frontend code', r.static_issues)

def test_server_is_stopped_after_each_check(self):
    # wrap arcflash.check's free_port with mock.patch to record the port it returns; after run_check,
    # socket.create_connection(("127.0.0.1", port)) raises ConnectionRefusedError
```

- [ ] **Step 2:** Run with `ARCFLASH_INTEGRATION=1`. Expected: import errors.
- [ ] **Step 3:** Implement `harness.py` and `run_check` with a minimal `CheckReport`. Run the integration tests until they pass.
- [ ] **Step 4:** Make `tests/fixtures/playwright/report.json` from a real run: copy `.arc/harness/results.json` from the wrong-field-name variant and trim it to one passed test, one failed test with its `failure-context` attachment, and one top-level error you add by hand (`{"message": "Error: tests/scenarios-2.spec.ts: SyntaxError: Unexpected token"}`).
- [ ] **Step 5: Write the failing unit tests** in `tests/test_check.py`:

```python
def test_parse_report_fixture(self):
    results, load_errors = parse_report(json.loads(REPORT.read_text()))
    self.assertEqual(sorted(r.status for r in results), ["failed", "passed"])
    failed = next(r for r in results if r.status == "failed")
    self.assertTrue(failed.url.startswith("http://127.0.0.1:")); self.assertIn("textbox", failed.aria)
    self.assertIn("SyntaxError", load_errors[0])

def test_rank_order(self):
    self.assertLess(report(built=True, booted=False).rank(), report(built=True, booted=True).rank())
    self.assertLess(report(passed=1).rank(), report(passed=3).rank())

def test_all_green(self): ...    # true only with no issues, no load errors and every test passed

def test_prompt_order_limits_and_grouping(self):
    text = report_with_everything().to_prompt(max_chars=2000)
    self.assertLess(text.index("STATIC CHECK:"), text.index("PAGE CHECK"))
    self.assertLess(text.index("PAGE CHECK"), text.index("SCENARIO TESTS:"))
    self.assertTrue(text.endswith("(report cut at 2000 characters)"))
    # five failures with the same first error line → one entry and "(4 more tests failed with the same first error line: ...)"

def test_smoke_targets_skip_parameter_routes_and_add_layout(self):
    targets = json.loads(write_smoke_targets(tmp, golden_plan()).read_text())
    self.assertEqual([t["route"] for t in targets], ["/", "/notes", "/notes/new"])
    self.assertIn({"role": "link", "name": "Notes"}, targets[1]["controls"])
```

- [ ] **Step 6:** Run `tests.test_check`; implement the rest of `CheckReport` (`to_prompt` per Appendix B.4, `to_json`); run until all pass, then the integration tests again.
- [ ] **Step 7:** Change log; commit `feat: browser harness and the full local check`.

### Task 7: Prompts, context and screenshot notes

**Files:**
- Create: `arcflash/prompts/rules.md`, `plan.md`, `plan_fix.md`, `backend.md`, `frontend_first.md`, `frontend_more.md`, `missing_files.md`, `tests.md`, `repair.md`, `edit_fix.md`, `vision.md` (each the exact text of Appendix A.1 to A.10 and A.12, without the fence lines), `arcflash/prompting.py`, `arcflash/vision.py`, `tests/test_prompting.py`, `tests/test_vision.py`

**Interfaces:**
- Produces:

```python
# prompting.py
PROMPT_NAMES = ("rules", "plan", "plan_fix", "backend", "frontend_first", "frontend_more", "missing_files", "tests", "repair", "edit_fix", "vision")
def load_prompt(name: str) -> str                          # exact file text, one trailing newline removed
def fill(template: str, **values: str) -> str              # replaces {{key}} in one pass; KeyError for a missing key; other braces untouched
def notes_block(spec: Spec, notes: dict[str, str]) -> str  # Appendix B.2; "" without images
def build_context(spec: Spec, notes_text: str = "", plan: dict | None = None) -> str   # Appendix B.2

# vision.py
def compress_image(data: bytes) -> tuple[bytes, str]       # long side ≤ IMAGE_MAX_SIDE, JPEG quality 80, transparency on white
def describe_images(spec: Spec, req_dir: Path, llm) -> dict[str, str]   # image path → note; parallel
```

Rules: `describe_images` makes one `llm.describe_image(f"vision:{Path(path).name}", load_prompt("vision"), data, mime, max_tokens=config.MAX_TOKENS["vision"])` per distinct image, in a thread pool; a missing file or an `LLMError` gives `"(screenshot unavailable)"` without a call or crash.

- [ ] **Step 1: Write the failing tests:**

```python
def test_every_prompt_exists_and_starts_as_in_appendix_a(self):
    self.assertTrue(load_prompt("rules").startswith("You write complete, working web applications"))
    self.assertIn('uniqueName("<the name the scenario uses>")', load_prompt("tests"))
    self.assertIn("{{problems}}", load_prompt("repair")); self.assertIn("{{imports}}", load_prompt("frontend_first"))
    for name in PROMPT_NAMES: self.assertTrue(load_prompt(name).strip(), name)

def test_fill(self):
    self.assertEqual(fill("a {{x}} {y} {{x}}", x="1"), "a 1 {y} 1")
    with self.assertRaises(KeyError): fill("{{missing}}")

def test_context_prefix_is_stable(self):
    spec = load_spec(NOTES); notes = notes_block(spec, {"reference/notes.png": "Layout: a list."})
    t, p, c = build_context(spec), build_context(spec, notes), build_context(spec, notes, golden_plan())
    self.assertTrue(p.startswith(t)); self.assertTrue(c.startswith(p))
    self.assertIn("PLAN\n" + json.dumps(golden_plan(), ensure_ascii=False, indent=1), c)

def test_notes_block_format(self):
    self.assertTrue(notes.startswith("SCREENSHOT NOTES\nLayout and style only. The requirement text decides controls and names.\n"))
    self.assertIn("IMG-NOTES, reference/notes.png (page notes)\nLayout: a list.", notes)

def test_each_image_is_described_once(self):
    llm = FakeLLM({"vision:": ["Layout: x"] * 3}); describe_images(load_spec(SAMPLE), SAMPLE, llm)
    self.assertEqual(len(llm.calls), 3)

def test_failed_or_missing_image_becomes_unavailable(self): ...   # one LLMError, one missing file → "(screenshot unavailable)"

def test_large_image_is_shrunk(self):
    data, mime = compress_image(png_bytes(3000, 2000))
    self.assertEqual(mime, "image/jpeg"); self.assertEqual(max(Image.open(BytesIO(data)).size), 1600)
```

- [ ] **Step 2:** Run both files. Expected: import errors.
- [ ] **Step 3:** Copy the prompt texts; implement `prompting.py` and `vision.py`.
- [ ] **Step 4:** Run; all pass.
- [ ] **Step 5:** Change log; commit `feat: prompt texts, shared context and screenshot notes`.

### Task 8: The plan

**Files:**
- Create: `arcflash/plan.py`, `tests/test_plan.py`

**Interfaces:**
- Consumes: `load_prompt`, `fill`, `build_context`, `LLM.complete_long`, `Spec`.
- Produces:

```python
class PlanError(RuntimeError): ...
def page_component(page_id: str) -> str          # "item_detail" → "PageItemDetail"
def validate_plan(plan: dict, spec: Spec, notes_text: str = "") -> list[str]
def make_plan(spec: Spec, notes_text: str, llm, *, temperature: float) -> tuple[dict, list[str]]
```

Validation rules, with the exact problem texts (`<where>` is `page <id>` or `layout`):
1. `plan.<key> must be an object` (`app`, `layout`) or `plan.<key> must be a list` (`tables`, `api`, `pages`, `modules`); `plan.layout.controls must be a list`. When any of these fail, return only these problems.
2. `page <n> needs an id in lowercase snake_case` (n counts from 1); `pages: id "<id>" is used twice`.
3. `page <id>: route must start with "/"`; `pages: route "<route>" is used twice`.
4. `page <id>: unknown requirement <REQ>`; `requirement <REQ> is on no page` (leaves only, in file order).
5. `<where>: role "<role>" is not an ARIA role` (`config.ARIA_ROLES`).
6. `<where>: control name "<name>" is filled in at runtime; describe it in "shows"` (name contains `{`); `<where>: control name "<name>" is not in the requirements or screenshot notes; copy names exactly` (name not a substring of `spec.corpus` or `notes_text`).
7. `page <id>: <role> "<name>" appears twice`; `page <id>: <role> "<name>" repeats a layout control; header controls belong only in layout` (pages with `"layout": true`).
8. `the requirements name <role> "<name>", but no page or layout control has it` (each of `spec.role_names`, same role and name).
9. `api <n>: method must be GET, POST, PUT, PATCH or DELETE`; `api <METHOD> <path>: path must start with /api/`; `api: <METHOD> <path> is listed twice`.
10. `auth.accounts is true but api has no GET /api/session`.
11. `module id "<id>" must be lowercase snake_case`; `page <id>: module "<m>" does not exist`; `modules: page <id> is in no module`; `modules: page <id> is in more than one module`; `module <id> has <n> pages; at most 8`.
12. `tables: name "<name>" is used twice`; `table <name> needs at least one column`.

`make_plan`: attempt 1 sends `system=load_prompt("rules")`, `user=build_context(spec, notes_text) + "\n\n" + load_prompt("plan")`, purpose `plan`, JSON mode, `max_tokens=config.MAX_TOKENS["plan"]`, through `complete_long`. Attempts 2 and 3 (purposes `plan-fix-1`, `plan-fix-2`) append `"\n\n" + fill(load_prompt("plan_fix"), problems=<one "- " line per problem>, previous=<previous answer text>)`. An answer that is not a JSON object counts as an attempt with the problem `the answer is not one valid JSON object: <error>`. Return the first plan with no problems; after 3 attempts return the last plan that parsed with its problems; raise `PlanError` if none parsed.

- [ ] **Step 1: Write the failing tests:**

```python
def test_golden_plan_is_valid(self):
    self.assertEqual(validate_plan(golden_plan(), load_spec(NOTES)), [])

def test_each_rule_reports_its_problem(self):
    # one subTest per rule, mutating a deep copy of golden_plan(); for example:
    #  drop REQ-1.3 from pages notes and note       → "requirement REQ-1.3 is on no page"
    #  pages[2]["route"] = "/notes"                 → 'pages: route "/notes" is used twice'
    #  a control with role "menu-item"              → 'page notes: role "menu-item" is not an ARIA role'
    #  rename "Create Note" to "Add Note"           → 'page notes: control name "Add Note" is not in the requirements or screenshot notes; copy names exactly'
    #  add {"role": "link", "name": "Notes"} to the notes page → 'page notes: link "Notes" repeats a layout control; header controls belong only in layout'
    #  remove the region "Note list"                → 'the requirements name region "Note list", but no page or layout control has it'
    #  auth.accounts true                           → "auth.accounts is true but api has no GET /api/session"
    #  nine pages in module main                    → "module main has 9 pages; at most 8"

def test_unicode_names_validate(self):
    # a temp spec whose text contains '"下一步"(role=button)' and a plan with that control → no problem about it

def test_first_valid_answer_is_accepted(self):
    llm = FakeLLM({"plan": [json.dumps(golden_plan())]})
    plan, problems = make_plan(load_spec(NOTES), "", llm, temperature=0.2)
    self.assertEqual((plan, problems, len(llm.calls)), (golden_plan(), [], 1))
    self.assertTrue(llm.calls[0]["json_mode"]); self.assertEqual(llm.calls[0]["system"], load_prompt("rules"))

def test_problems_are_sent_back(self):
    llm = FakeLLM({"plan-fix": [json.dumps(golden_plan())], "plan": [json.dumps(plan_without_req_1_3)]})
    plan, problems = make_plan(load_spec(NOTES), "", llm, temperature=0.2)
    self.assertEqual(problems, []); self.assertEqual(llm.calls[1]["purpose"], "plan-fix-1")
    self.assertIn("- requirement REQ-1.3 is on no page", llm.calls[1]["user"])

def test_three_bad_answers_return_the_last_with_problems(self): ...
def test_invalid_json_counts_as_an_attempt(self): ...       # "not json" then a valid plan → 2 calls, no problems
def test_never_parsed_raises(self): ...                     # three times "not json" → PlanError

def test_plan_answer_cut_by_length_is_continued(self):
    text = json.dumps(golden_plan()); cut = len(text) // 2
    llm = LLM(client=FakeClient([stream_chunks(text[:cut], finish="length"), stream_chunks(text[cut:])]), sleep=lambda s: None)
    plan, problems = make_plan(load_spec(NOTES), "", llm, temperature=0.2)
    self.assertEqual((plan, problems), (golden_plan(), []))

def test_page_component(self):
    self.assertEqual((page_component("item_detail"), page_component("home")), ("PageItemDetail", "PageHome"))
```

- [ ] **Step 2:** Run `tests.test_plan`. Expected: import errors.
- [ ] **Step 3:** Implement `plan.py`.
- [ ] **Step 4:** Run; all pass.
- [ ] **Step 5:** Change log; commit `feat: plan call with code-checked rules`.

### Task 9: Code and test generation

**Files:**
- Create: `arcflash/generate.py`, `tests/test_generate.py`

**Interfaces:**
- Consumes: `build_context`, `load_prompt`, `fill`, `parse_file_blocks`, `page_component`, `LLM.complete_long`.
- Produces:

```python
class GenerationError(RuntimeError): ...
def module_imports(plan: dict) -> str                      # one import line per module, components in page order
def components_text(plan: dict, module_id: str) -> str     # "PageHome (page home, route /), PageNotes (page notes, route /notes)"
def stub_module(module_id: str, components: list[str]) -> str
def generate_app(spec: Spec, notes_text: str, plan: dict, llm, *, temperature: float) -> tuple[dict[str, str], list[str]]
def write_tests(spec: Spec, llm) -> tuple[dict[str, str], list[str]]
```

Rules:
- `context = build_context(spec, notes_text, plan)`; every code call sends `system=load_prompt("rules")` and `user=context + "\n\n" + <task>`, with `max_tokens` from `config.MAX_TOKENS` and the given temperature.
- Tasks: backend = `load_prompt("backend")`, purpose `backend`, expects `backend/app.js`. First module = `fill(load_prompt("frontend_first"), module=<id>, imports=module_imports(plan), components=components_text(plan, <id>))`, purpose `frontend:<id>`, expects `shared.jsx`, `App.jsx` and `pages/<id>.jsx`. Further modules = `fill(load_prompt("frontend_more"), module=<id>, components=..., shared=<shell shared.jsx>, app=<shell App.jsx>)`, purpose `frontend:<id>`, expects `pages/<id>.jsx`.
- The backend and the first module run in parallel; further modules start when the first module's answer is in, and run in parallel with each other (and with the backend, if it is still running).
- Only the expected keys of an answer are kept. When expected keys are missing, one more call (purpose suffixed `-again`) appends `"\n\n" + fill(load_prompt("missing_files"), paths=<comma-separated keys>)`.
- Still missing: `backend/app.js` or the shell → `GenerationError`; a further module → `stub_module(...)` and the problem `module <id> was not generated; a stub was written`.
- `stub_module` exports each component as a function returning `<h1>Not built</h1>`.
- `write_tests`: scenarios in file order, in chunks of `config.SCENARIOS_PER_TEST_CALL`; chunk n (from 1) sends `user=build_context(spec) + "\n\n" + fill(load_prompt("tests"), scenario_ids=<comma-separated IDs>, n=str(n))`, purpose `tests:<n>`, expects `tests/scenarios-<n>.spec.ts`; one more call when missing; then the problem `tests for scenarios <first ID> to <last ID> were not written`. Chunks run in parallel.

- [ ] **Step 1: Write the failing tests** (a helper `answers()` builds FakeLLM scripts from `as_blocks` of the golden files):

```python
def test_one_module_makes_two_parallel_calls(self):
    files, problems = generate_app(spec, "", golden_plan(), llm, temperature=0.2)
    self.assertEqual(set(files), {"backend/app.js", "frontend/src/shared.jsx", "frontend/src/App.jsx", "frontend/src/pages/main.jsx"})
    self.assertEqual((len(llm.calls), problems), (2, []))
    self.assertIn('import { PageHome, PageNotes, PageNoteNew, PageNote } from "./pages/main.jsx";', frontend_call["user"])

def test_prompts_share_the_context_prefix(self):
    prefix = build_context(spec, "", golden_plan())
    for call in llm.calls: self.assertTrue(call["user"].startswith(prefix)); self.assertEqual(call["system"], load_prompt("rules"))

def test_more_modules_wait_for_the_shell(self):
    # synthetic plan: 10 pages, module main (8) and module more (2)
    order = [c["purpose"] for c in llm.calls]
    self.assertGreater(order.index("frontend:more"), order.index("frontend:main"))
    self.assertIn(golden_files()["frontend/src/shared.jsx"], call("frontend:more")["user"])

def test_missing_file_is_asked_for_once(self):
    # first frontend answer lacks App.jsx; the -again answer has all three
    self.assertEqual([c["purpose"] for c in llm.calls if c["purpose"].startswith("frontend")], ["frontend:main", "frontend:main-again"])

def test_missing_extra_module_gets_a_stub(self):
    self.assertEqual(files["frontend/src/pages/more.jsx"], stub_module("more", ["PageMoreA", "PageMoreB"]))
    self.assertIn("module more was not generated; a stub was written", problems)

def test_missing_shell_raises(self):
    with self.assertRaises(GenerationError): generate_app(...)

def test_tests_chunk_by_twenty_and_see_only_the_digest(self):
    # synthetic spec with 45 scenarios
    self.assertEqual(sorted(c["purpose"] for c in llm.calls), ["tests:1", "tests:2", "tests:3"])
    self.assertIn(", ".join(ids[:20]), call("tests:1")["user"])
    for c in llm.calls: self.assertNotIn("\nPLAN\n", c["user"]); self.assertNotIn("SCREENSHOT NOTES", c["user"])

def test_stub_module_exports_every_component(self):
    s = stub_module("more", ["PageA", "PageB"])
    self.assertIn("export function PageA()", s); self.assertIn("export function PageB()", s); self.assertIn("<h1>Not built</h1>", s)
```

- [ ] **Step 2:** Run `tests.test_generate`. Expected: import errors.
- [ ] **Step 3:** Implement `generate.py`.
- [ ] **Step 4:** Run; all pass.
- [ ] **Step 5:** Change log; commit `feat: parallel code generation and the independent test writer`.

### Task 10: Repair loop

**Files:**
- Create: `arcflash/repair.py`, `tests/test_repair.py`

**Interfaces:**
- Consumes: `Workspace.read_generated/write/snapshot/restore`, `CheckReport`, `parse_edits`, `apply_edits`, `render_files`, `load_prompt`, `fill`.
- Produces:

```python
def repair_files(files: dict[str, str], plan: dict, report: CheckReport) -> dict[str, str]
def repair_loop(ws: Workspace, context: str, plan: dict, llm, first: CheckReport,
                check: Callable[[], CheckReport], budget, label: str) -> tuple[CheckReport, Path]
```

Rules:
- `repair_loop` saves `first` as snapshot `<label>-r0`, then for rounds 1 to `MAX_REPAIR_ROUNDS`: stop if the best report is all green, if `budget.allows("repair")` is false, or after `MAX_ROUNDS_WITHOUT_GAIN` rounds without a better rank. A round sends `system=load_prompt("rules")`, `user=context + "\n\n" + fill(load_prompt("repair"), previous_note=..., files=render_files(repair_files(...)), problems=best.to_prompt())`, purpose `repair:<label>.<round>`, `max_tokens=config.MAX_TOKENS["repair"]`. `previous_note` is `""`, or `"- Your previous fix made the results worse and was undone. Try a different fix.\n"` after an undone round.
- Edits that do not apply get one follow-up call, purpose `repair:<label>.<round>.fix`, with `fill(load_prompt("edit_fix"), problems=..., files=<current content of those files>)` in place of the repair task.
- The applied files are written, `check()` runs, the result is saved as `<label>-r<round>`. A higher rank becomes the best; otherwise the workspace is restored to the best snapshot.
- Returns the best report and its snapshot path.
- `repair_files`: all app files plus the test files of failing scenario tests when their total size is at most `config.REPAIR_CONTEXT_CHARS`; otherwise `backend/app.js`, `shared.jsx`, `App.jsx`, the modules owning the failing URLs and smoke routes (a route `/notes/:id` matches a path by turning `:id` into one segment), and the failing test files.
- `budget` is any object with `allows(kind: str) -> bool`.

- [ ] **Step 1: Write the failing tests** (a real `Workspace` in a temp dir holding the golden files; `check` is a fake that returns scripted reports; FakeLLM answers are edit blocks):

```python
def test_green_first_report_makes_no_call(self):
    best, snap = repair_loop(ws, "CTX", golden_plan(), llm, green, check, budget_yes, "a1")
    self.assertEqual((llm.calls, snap.name), ([], "a1-r0"))

def test_better_round_becomes_the_best(self):
    self.assertEqual(snap.name, "a1-r1"); self.assertIn("Fixed", (ws.out / "frontend/src/pages/main.jsx").read_text())

def test_worse_round_is_undone_and_reported(self):
    # round 1 returns a lower rank; round 2 green
    self.assertEqual(snap.name, "a1-r2")
    self.assertIn("Your previous fix made the results worse and was undone", llm.calls[1]["user"])

def test_two_rounds_without_gain_stop_the_loop(self):
    self.assertEqual(len(llm.calls), 2)

def test_edits_that_do_not_apply_get_one_follow_up(self):
    self.assertEqual(llm.calls[1]["purpose"], "repair:a1.1.fix")
    self.assertIn("These edits could not be applied", llm.calls[1]["user"])
    self.assertIn(golden_files()["frontend/src/pages/main.jsx"], llm.calls[1]["user"])

def test_budget_stops_repairs(self):
    repair_loop(ws, "CTX", golden_plan(), llm, failing, check, budget_no, "a1"); self.assertEqual(llm.calls, [])

def test_a_test_file_can_be_corrected(self):
    self.assertIn("corrected", (ws.harness / "tests/scenarios-1.spec.ts").read_text())

def test_large_apps_send_only_implicated_files(self):
    # REPAIR_CONTEXT_CHARS patched to 10; plan with modules main and more; one failing test at URL /notes
    keys = set(repair_files(files, plan, report))
    self.assertIn("frontend/src/pages/main.jsx", keys); self.assertNotIn("frontend/src/pages/more.jsx", keys)
```

- [ ] **Step 2:** Run `tests.test_repair`. Expected: import errors.
- [ ] **Step 3:** Implement `repair.py`.
- [ ] **Step 4:** Run; all pass.
- [ ] **Step 5:** Change log; commit `feat: repair rounds that keep the best version`.

### Task 11: Pipeline, budget and CLI

**Files:**
- Create: `arcflash/pipeline.py`, `tests/test_pipeline.py`, `tests/test_pipeline_integration.py`
- Modify: `main.py`

**Interfaces:**
- Consumes everything above.
- Produces:

```python
@dataclass
class Tools:
    install_app: Callable[[Workspace], ProcResult]
    prepare_harness: Callable[[Path], HarnessStatus]
    check: Callable[[Workspace, dict, bool], CheckReport]
def default_tools() -> Tools
class Budget:
    def __init__(self, usage: Usage, scenarios: int, *, clock=time.monotonic) -> None
    cap_cny: float                     # max(MIN_RUN_COST_CNY, COST_PER_SCENARIO_CNY * scenarios)
    def elapsed(self) -> float
    def allows(self, kind: str) -> bool   # "repair" | "attempt"
    def stop_reason(self) -> str | None
def good_enough(report: CheckReport) -> bool
def run(req_dir: Path, out_dir: Path, *, llm=None, tools: Tools | None = None, clock=time.monotonic) -> dict
```

Rules for `run` (never raises; returns the dict it writes to `.arc/run.json`, Appendix B.5):
1. `load_spec(req_dir)`, then `Workspace(out_dir).init(req_dir, spec.assets)`; save `.arc/digest.txt`. On a `SpecError`, still init the workspace with no assets, so a template app is in place, record the error, write `run.json` and return. On a `WorkspaceError`, print it and return (there is nowhere safe to write).
2. Create the `LLM(log_dir=ws.calls_dir)` unless one is given; an `LLMError` here (no key) is recorded, the template stays in place, and the run ends.
3. In a thread pool, start `tools.install_app(ws)`, `tools.prepare_harness(ws.out)` and `write_tests(spec, llm)`; in the main thread run `describe_images` and build the notes text; save `.arc/notes.json`.
4. For attempt 1 and, when allowed, attempt 2: `make_plan` (temperature `TEMPERATURE`, then `RESTART_TEMPERATURE`), save `.arc/plan-<n>.json`; `generate_app`; on attempt 1 wait for the tests; `ws.reset_to_template()`, then `ws.write(app files + the original tests)`; wait for the install and harness futures; `first = tools.check(ws, plan, harness_ok)`; `repair_loop(ws, build_context(spec, notes_text, plan), plan, llm, first, lambda: tools.check(ws, plan, harness_ok), budget, f"a{n}")`. A `PlanError` or `GenerationError` ends that attempt without a version.
5. If `install_app` failed (after its own retry), nothing can be checked: attempt 1's generated files ship as they are, with `shipped.source = "unchecked"`; no repairs, no restart.
6. Attempt 2 runs only when attempt 1 produced no version or `not good_enough(best)`, and `budget.allows("attempt")`.
7. Ship: the best version by rank that booted; else the best that built; else `ws.reset_to_template()`. Restore it, `ws.ship()`.
8. `default_tools()` wraps the keyword argument: `check=lambda ws, plan, ok: run_check(ws, plan, harness_ok=ok)`.
9. `good_enough`: booted, and either no scenario tests or `scenario_passed / scenario_total >= GOOD_ENOUGH_PASS_RATIO`.
10. `Budget.allows("repair")`: `elapsed + REPAIR_RESERVE_SECONDS <= MAX_RUN_SECONDS` and `billed_cny < cap_cny`. `allows("attempt")`: `elapsed + ATTEMPT_RESERVE_SECONDS <= MAX_RUN_SECONDS` and `billed_cny < cap_cny * RESTART_COST_SHARE`.
11. Print one progress line per step and a final summary (shipped version, local scenario result, calls, output tokens, estimated billed cost, minutes).

`main.py`: parse `requirement_path` and `-o/--output-dir`; `load_dotenv(Path(__file__).with_name(".env"), override=False)` only after parsing; `run(...)`; exit code 0 always, including after an unexpected exception (print it).

- [ ] **Step 1: Write the failing tests** (FakeLLM scripted with golden answers; fake tools that return scripted `CheckReport`s and never call npm):

```python
def test_happy_path_ships_attempt_one(self):
    result = run(NOTES, out, llm=llm, tools=tools(reports=[green]))
    self.assertEqual(result["shipped"]["source"], "a1-r0"); self.assertEqual(len(result["attempts"]), 1)
    self.assertEqual((out / "frontend/src/pages/main.jsx").read_text(), golden_files()["frontend/src/pages/main.jsx"])
    self.assertTrue((out / ".arc/run.json").exists())

def test_restart_when_the_first_attempt_does_not_start(self):
    # attempt 1: every report not booted; attempt 2: green
    self.assertEqual(result["shipped"]["source"], "a2-r0")
    self.assertEqual(len([c for c in llm.calls if c["purpose"] == "plan"]), 2)

def test_better_attempt_is_shipped(self):
    # attempt 1 best: 1 of 3 passed; attempt 2 best: 0 of 3 → files of attempt 1 on disk
    self.assertTrue(result["shipped"]["source"].startswith("a1-"))

def test_template_is_shipped_when_nothing_builds(self):
    self.assertEqual(result["shipped"]["source"], "template")
    self.assertIn("<h1>Application</h1>", (out / "frontend/src/pages/main.jsx").read_text())

def test_built_but_not_started_ships_the_best_built(self): ...

def test_model_failure_still_leaves_a_working_template(self):
    # FakeLLM raises LLMError for every "plan" call
    self.assertTrue(result["errors"]); self.assertTrue((out / "backend/server.js").exists())

def test_budget_cap_scales_with_scenarios(self):
    self.assertEqual(Budget(Usage(), 12).cap_cny, 2.0); self.assertAlmostEqual(Budget(Usage(), 142).cap_cny, 7.1)

def test_no_restart_when_time_is_short(self):
    # clock jumps to MAX_RUN_SECONDS - 60 after attempt 1 → one attempt only, stop_reason mentions time

def test_tests_and_notes_are_made_once(self):
    # attempt 1 not good enough, attempt 2 runs
    self.assertEqual(len([c for c in llm.calls if c["purpose"].startswith("tests:")]), 1)
    self.assertEqual(len([c for c in llm.calls if c["purpose"].startswith("vision:")]), 1)

def test_failed_install_ships_the_unchecked_app(self):
    # tools.install_app returns ProcResult(returncode=1, ...); tools.check must never be called
    self.assertEqual(result["shipped"]["source"], "unchecked")
    self.assertEqual((out / "backend/app.js").read_text(), golden_files()["backend/app.js"])

def test_main_exits_zero_on_bad_input(self):
    r = subprocess.run([sys.executable, "main.py", str(empty_dir), "-o", str(out)], cwd=AGENT_ROOT, env=SAFE_ENV, capture_output=True, text=True)
    self.assertEqual(r.returncode, 0); self.assertIn("requirements.yaml", r.stdout + r.stderr)
    self.assertTrue((out / "deploy.sh").exists())

@integration
def test_end_to_end_with_scripted_answers(self):
    # real default_tools(), FakeLLM with golden answers, notes fixture, out in tmp / "pipeline run"
    self.assertEqual((result["shipped"]["scenarios_passed"], result["shipped"]["scenarios_total"]), (3, 3))
    self.assertFalse((out / "backend/data").exists())
    # then, like deploy.sh: npm run build in out, start backend/server.js with PORT and a temp DATABASE_URL,
    # GET /api/health == {"status": "ok"}, stop it
```

- [ ] **Step 2:** Run `tests.test_pipeline`. Expected: import errors.
- [ ] **Step 3:** Implement `pipeline.py` and finish `main.py`.
- [ ] **Step 4:** Run the unit file, the suite, then the integration file with `ARCFLASH_INTEGRATION=1`. Expected: all pass.
- [ ] **Step 5:** Change log; commit `feat: pipeline with budget, restart and shipping`.

### Task 12: Packaging, local grading and README

**Files:**
- Replace: `scripts/package.py`, `README.md`
- Create: `scripts/grade_local.py`, `tests/test_package.py`

**Interfaces:**
- `python3 scripts/package.py [-o PATH]`: writes a ZIP with `main.py`, `requirements.txt` and every file under `arcflash/` except `__pycache__/` and `*.pyc`, file modes kept (so `deploy.sh` stays executable). Default output `../arcflash-<YYYY-MM-DD>.zip` (the project root, never the agent folder). It refuses an output path inside the agent folder. It prints the entry count and size.
- `python3 scripts/grade_local.py <app-dir> <tests-dir> [--port 3311] [--keep]`: copies `<app-dir>` to a temp folder without `node_modules`, `.arc` and `backend/data`; runs `PORT=<port> bash deploy.sh` there in the background; waits up to 300 s for `/api/health`; copies `<tests-dir>` into a second temp folder, adds `playwright.config.ts` (testDir `.`, workers 1, retries 0, timeout 30 s, expect 5 s, list reporter, `baseURL` `http://127.0.0.1:<port>`) unless one exists, then installs `@playwright/test@1.64.1` there and runs it with `BASE_URL` set; prints the pass count; stops the server; removes both temp folders unless `--keep`. It never changes `<app-dir>` or `<tests-dir>`.

- [ ] **Step 1: Write the failing tests:**

```python
def test_zip_contains_only_the_agent(self):
    # copy the agent tree to a temp dir, add a fake ".env" (text "X=1") and an outputs/ folder there, run package.py on the copy
    names = zipfile.ZipFile(zip_path).namelist()
    self.assertIn("main.py", names); self.assertIn("requirements.txt", names)
    self.assertIn("arcflash/template/app/deploy.sh", names); self.assertIn("arcflash/prompts/rules.md", names)
    self.assertTrue(all(n in ("main.py", "requirements.txt") or n.startswith("arcflash/") for n in names))
    self.assertFalse(any(n.endswith(".env") or "__pycache__" in n for n in names))

def test_deploy_sh_keeps_its_executable_bit(self):
    info = zipfile.ZipFile(zip_path).getinfo("arcflash/template/app/deploy.sh")
    self.assertTrue((info.external_attr >> 16) & 0o111)

def test_output_inside_the_agent_folder_is_refused(self): ...   # returncode != 0

def test_grade_local_help(self):
    r = subprocess.run([sys.executable, "scripts/grade_local.py", "--help"], cwd=AGENT_ROOT, capture_output=True, text=True)
    self.assertEqual(r.returncode, 0)
```

- [ ] **Step 2:** Run `tests.test_package`. Expected: failures.
- [ ] **Step 3:** Write both scripts and a README (what ArcFlash is in five lines; the commands from the File Structure section; "a full run costs money; ask first").
- [ ] **Step 4:** Run the whole unit suite and, with `ARCFLASH_INTEGRATION=1`, the integration tests. Run `.venv/bin/python main.py --help`. Run `python3 scripts/package.py -o <scratchpad>/arcflash-check.zip` and list it with `unzip -l`. Expected: all green, a ZIP of `main.py`, `requirements.txt` and `arcflash/` only.
- [ ] **Step 5:** Change log; commit `feat: packaging, local grading script and README`. Stop here and report (see the builder prompt).

### Task 13: Paid checks (each needs the user's yes)

Not part of the build. Each step is started only after the user says yes to that step. Record every result in `docs/3-arcflash/arcflash-changes.md` and in the results log of `docs/deprecated/improvement-plan.md` section 9.

- [ ] **P1, BookStack lite, local (about ¥0.5):**
  `.venv/bin/python main.py "../docs/test-inputs/bookstack-lite/requirements" -o outputs/lite-1`, then `.venv/bin/python scripts/grade_local.py outputs/lite-1 "../docs/test-inputs/bookstack-lite/grader-style-tests"`.
  Record from `outputs/lite-1/.arc/run.json`: calls, input, cached and output tokens, estimated billed cost, minutes, local scenario result, shipped version. Check that `reasoning` is 0 in every line of `.arc/calls/calls.jsonl`. Passes with 9/12 or more, under 15 minutes.
- [ ] **P2, sample `input/`, local (about ¥0.4):** `.venv/bin/python main.py input -o outputs/sample-1`, then `.venv/bin/python scripts/grade_local.py outputs/sample-1 input/tests`. Passes with 5/6 or more. This is the check that nothing was tuned to BookStack.
- [ ] **P3, ARC-Bench lite (about ¥0.5 to ¥1):** `python3 scripts/package.py`; upload the ZIP; run the lite task. Record pass rate, cost, tokens, runtime and score. Download the run and read `backend/data/app.db`, `.arc/runner-events.jsonl` and our `.arc/run.json` before any change (section 10 says how to read the result).
- [ ] **P4, full BookStack on ARC-Bench,** then **P5, all six tasks,** each after its own yes.

---

# Appendix A: prompt texts

Copy each text exactly into `arcflash/prompts/<name>.md`, without the fence lines. `{{name}}` marks a value that `fill()` inserts.

### A.1 `rules.md` (the system prompt of every text call)

```
You write complete, working web applications from a requirements document. A grader starts the application and runs browser tests written from the same document. The grader finds every element by its ARIA role and exact accessible name, creates its own data through the user interface, and moves through the app like a user: it clicks links and buttons and opens only the URLs that the requirements give.

Stack, fixed and already installed (add no packages): Node.js 22, Express 4, better-sqlite3, React 18, react-router-dom 6, Vite, Tailwind CSS 4. Plain JavaScript and JSX, no TypeScript. No CDN, web fonts or other network access at runtime.

Grader contract. Follow every rule.
1. Exact names. Use the exact words the requirements give for every link, button, heading, label, placeholder, option, region, dialog and message: same case, punctuation and spacing. "Write your text here..." keeps its three dots.
2. Roles. A control that opens another page to look at something or to start something (a list, a record, a form to create or edit) is a link: <Link to> or <a href>. A control that does something (submit, save, cancel, delete, confirm, sign in or out, toggle, open a dialog) is a <button>, even when the app moves to another page afterwards. When the requirements state a role, for example (role=button), use exactly that role. When they allow two roles, use the first one they name.
3. Fields. Every input, select and textarea has an accessible name equal to its requirement name: <label htmlFor="x">Name</label> with <input id="x">. A field the requirements name by its placeholder gets placeholder and aria-label set to that exact text and no label with other text. Short text, dates and numbers use <input type="text"> (dates are typed as YYYY-MM-DD); long text uses <textarea>; email may use type="email"; passwords use type="password" with a label. Use another input type only when the requirements state its role.
4. Choices. A dropdown is a labelled <select>. Radio buttons sit inside <div role="radiogroup" aria-label="Field name">, one <label><input type="radio" name="..." /> Option</label> per option. A checkbox has a label with the exact text. Tabs are <button role="tab" aria-selected="true|false"> inside <div role="tablist">.
5. One per screen. On any screen, a fixed role and name pair appears at most once, except per-item controls inside a list. The layout renders the shared header and navigation once; pages never repeat them. Breadcrumbs are plain text, not links. Show each data value (a username, an item name) once per screen unless the requirements ask for more.
6. Regions and lists. A named area, such as "Item list"(role=region) or "Item list (region)", is <section aria-label="Item list">. A record in a list is one link or button whose accessible name is exactly the record's name; other details sit outside it. Lists show every matching record, without paging or "show more", unless the requirements prescribe it.
7. Text values. Show each stored value (a title, a description, a message) in its own element with nothing else inside it, so an exact text match finds it. A page about one record shows the record's name in an <h1>.
8. Messages and dialogs. Errors and notices use role="alert", rendered only while there is a message, with the requirement's wording when it gives one. Confirmations are in-page dialogs: <div role="dialog" aria-label="..."> with buttons. Never use window.alert, window.confirm or window.prompt; the grader's browser dismisses them.
9. Only required controls. Links, buttons and fields come from the requirement text. Screenshots decide layout, colors and spacing; never add a control seen only in a screenshot. Never hide a required control behind a hover menu, a collapsed menu or a narrow-screen breakpoint.
10. Data. Business data lives in SQLite behind the API and survives reload and navigation. Each page loads its data from the API when it opens and after every change. Create, edit and delete are saved before the UI moves on. Cancel discards pending input and writes nothing.
11. Values as entered. Store and show names and texts exactly as typed, including long ones with brackets, quotes, slashes or any language. URLs carry numeric ids, never names.
12. Seed data. Seed exactly the records the requirements say exist beforehand (accounts, catalogs, fixed records), with their exact values. Never seed records that scenarios create through the UI.
13. Time. When the requirements fix a clock or time zone, the server's now() is that instant plus the time elapsed since the server started, and dates are shown in that time zone.
14. Accounts, only when the requirements have them. Sessions are rows in SQLite; the browser holds only an HttpOnly cookie. On start the app asks GET /api/session who is signed in and renders nothing that depends on the answer until it arrives. Logout deletes the session row and clears the cookie. Passwords are stored as scrypt hashes.
15. Speed. Pages render within a second. No artificial delays, polling, or animations that hide content.
```

### A.2 `plan.md`

```
Task: write the plan of the whole application as one JSON object. The backend, the frontend and the checks are built from this plan in parallel, so it must cover every leaf requirement and use the exact names from the requirement text.

Shape, with example values to replace:
{
  "app": {"title": "...", "notes": ["facts every part needs, copied from the requirements: clock, time zone, seeded accounts, fixed data"]},
  "auth": {"accounts": false},
  "tables": [{"name": "items", "columns": ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL"]}],
  "seed": [{"table": "items", "rows": [{"name": "..."}], "source": "the requirement or scenario ID that says these rows exist"}],
  "api": [{"method": "GET", "path": "/api/items/:id", "request": {}, "response": "{\"item\": {\"id\": 1, \"name\": \"...\"}}", "errors": ["404 {\"error\": \"...\"}"], "reqs": ["REQ-..."]}],
  "layout": {"controls": [{"role": "link", "name": "...", "to": "/...", "when": "always"}]},
  "pages": [{"id": "item_detail", "route": "/items/:id", "title": "...", "layout": true, "module": "main", "reqs": ["REQ-..."],
             "controls": [{"role": "button", "name": "...", "when": "always"}],
             "shows": ["the item's name as an h1"], "flows": ["Save: PUT /api/items/:id, then open /items/:id"]}],
  "modules": [{"id": "main", "pages": ["item_detail"]}]
}

Rules:
- auth is {"accounts": true} only when the requirements have sign-in; then api includes GET /api/session.
- pages: one entry per URL. A form that a control opens gets its own route, for example /items/new or /items/:id/edit, unless the requirements describe it as a dialog. Page ids are lowercase snake_case.
- Every leaf requirement ID is in the "reqs" of each page its scenarios start on, act on or return to.
- controls: every element the requirement text names with a fixed name (links, buttons, fields, headings, regions, dialogs, alerts, checkboxes, radio groups, tabs), with its ARIA role chosen by the rules above and its name copied exactly from the text. "when" is "always", "signed_in", "signed_out" or a few words such as "after Delete". A name filled in at runtime, such as a record's name, goes in "shows", not in controls.
- layout.controls: the shared header and navigation, rendered once around every page that has "layout": true. A layout control is never repeated in a page's controls.
- No page has two controls with the same role and name, counting the layout.
- api: every read and write the pages need, as REST paths under /api with numeric ids written :id.
- seed: only records the requirements say exist before a scenario starts. Write passwords in plain text here; the backend stores their hashes.
- modules: a single module "main" when there are at most 8 pages; otherwise group related pages, at most 8 pages per module, with the home page in the first module. Module ids are lowercase snake_case.
- The requirement text decides names and behavior. The screenshot notes add layout hints only.
```

### A.3 `plan_fix.md`

```
Your previous plan has these problems:
{{problems}}

Your previous plan:
{{previous}}

Return the complete corrected plan as one JSON object.
```

### A.4 `backend.md`

```
Task: write backend/app.js, the complete backend for the plan above.

- An ES module that exports function registerApi(app, db). server.js is fixed and not yours: it parses JSON bodies into req.body and cookies into req.cookies, calls registerApi, then serves the frontend and answers unknown /api routes with 404.
- db is a better-sqlite3 Database, whose API is synchronous. registerApi first runs CREATE TABLE IF NOT EXISTS for every planned table, then inserts the planned seed rows inside one transaction when their table is empty. A seeded password is stored as its hash, never as plain text.
- Register every planned API directly on app, with its full path and exact method, for example app.get("/api/items/:id", handler), and with the planned request and response shapes. Handlers are synchronous.
- Validate input. Answer errors as {"error": "message"} with status 400, 401, 404 or 409. Wrap every handler so that an exception answers 500 with {"error": "..."} instead of stopping the server.
- Set a cookie with res.cookie(name, value, { httpOnly: true, sameSite: "lax", path: "/" }) and clear it with res.clearCookie(name, { path: "/" }).
- Passwords: crypto.scryptSync with a random 16-byte salt, stored as "salt:hash" in hex, verified with crypto.timingSafeEqual.

Output exactly one file block and nothing else:
=== FILE: backend/app.js ===
(the code)
=== END FILE ===
```

### A.5 `frontend_first.md`

```
Task: write the frontend shell and the pages of module "{{module}}" for the plan above.

Fixed files you use but do not write:
- src/main.jsx renders <BrowserRouter><App /></BrowserRouter> and imports src/index.css, which loads Tailwind.
- src/api.js exports api with get(path), post(path, body), put(path, body), patch(path, body) and del(path). Each returns a promise of {ok, status, data}, where data is the parsed JSON body.

Write three files:
1. frontend/src/shared.jsx: export AppProvider (state shared across pages; when the plan has accounts it loads GET /api/session once and exposes user, setUser and ready), export useApp(), export Layout({ children }), which renders layout.controls once and then children, and any small shared components the pages need.
2. frontend/src/App.jsx: export default function App(), returning <AppProvider> around <Routes> with one <Route> per planned page. The element is the page component, wrapped in <Layout> when the page has "layout": true. Add <Route path="*"> showing a "Page not found" heading. Import the page components with exactly these lines:
{{imports}}
3. frontend/src/pages/{{module}}.jsx: export one function component per page: {{components}}. Implement every requirement listed on these pages completely: every control, state, message and flow in the requirement text and its scenarios.

Pages import { api } from "../api.js", what they need from "../shared.jsx", and { Link, useNavigate, useParams } from "react-router-dom". Style with Tailwind classes, following the screenshot notes.

Output the three file blocks in this order and nothing else:
=== FILE: frontend/src/shared.jsx ===
(the code)
=== END FILE ===
=== FILE: frontend/src/App.jsx ===
(the code)
=== END FILE ===
=== FILE: frontend/src/pages/{{module}}.jsx ===
(the code)
=== END FILE ===
```

### A.6 `frontend_more.md`

```
Task: write frontend/src/pages/{{module}}.jsx for the plan above. Export one function component per page: {{components}}. Implement every requirement listed on these pages completely: every control, state, message and flow in the requirement text and its scenarios.

The shell already exists. Use its exports exactly as written:
=== frontend/src/shared.jsx ===
{{shared}}
=== frontend/src/App.jsx ===
{{app}}

Import { api } from "../api.js" (get, post, put, patch and del, each returning {ok, status, data}), what you need from "../shared.jsx", and { Link, useNavigate, useParams } from "react-router-dom". Never render the layout's controls inside a page. Style with Tailwind classes, following the screenshot notes.

Output exactly one file block and nothing else:
=== FILE: frontend/src/pages/{{module}}.jsx ===
(the code)
=== END FILE ===
```

### A.7 `missing_files.md`

```
Your previous answer was missing these file blocks: {{paths}}. Send every requested file block, complete, and nothing else.
```

### A.8 `tests.md`

```
Task: write Playwright tests for these scenarios: {{scenario_ids}}. The grader runs its own tests written from the same scenarios. Write yours the way it does, so that a failure here predicts a failure there.

- One test per scenario, titled "<scenario ID> <scenario name>". Tests are independent, run in parallel and share one database that already holds other tests' records.
- Start with await page.goto("/") unless the scenario names another URL. Then act like a user: click links and buttons and fill fields as the steps say. Never open a URL the requirements do not give.
- Find elements only with the helpers imported from "./helpers". Each takes (page or locator, exact name): link, button, action (a link or a button; use it whenever the requirements do not state the role), textbox, combobox, checkbox, radio, radiogroup, heading and region; dialog and alert take a name only when the requirements give one; text finds exact visible text. Scope a lookup to a region or dialog when the requirement names one. No CSS selectors, test ids or XPath.
- Records the Given says were made through the UI (UI-created, UI-published, registered) are made through the UI first, named uniqueName("<the name the scenario uses>"), and the test uses that returned name everywhere. Records the requirements say already exist are used with their exact values.
- Assert what Then says with expect(...).toBeVisible(), .toHaveCount(n), .toHaveValue(...), .toHaveURL(...) or .toBeChecked(). When a scenario reloads, call page.reload() and assert again.
- When a scenario needs a browser session that matches no account, call invalidateSession(page) first.
- No waitForTimeout, test.skip, test.only or retries.

Output exactly one file block and nothing else:
=== FILE: tests/scenarios-{{n}}.spec.ts ===
import { test, expect, link, button, action, textbox, combobox, checkbox, radio, radiogroup, heading, region, dialog, alert, text, uniqueName, invalidateSession } from "./helpers";
(the tests)
=== END FILE ===
```

### A.9 `repair.md`

```
Task: the local check of the application found the problems below. Fix them.

- The requirement text is the authority. If a test contradicts it, correct the test (tests/scenarios-*.spec.ts) and quote the requirement sentence in a comment above the change. Otherwise change the application.
- Fix the cause. Keep everything that works, the file structure and every export.
- The problems are listed most important first: build, start, static check, page check, scenario tests.
{{previous_note}}
Edit with SEARCH/REPLACE blocks. SEARCH copies lines exactly from the current file, is as short as possible and matches one place only. One EDIT block may hold several pairs:
=== EDIT: frontend/src/pages/main.jsx ===
<<<<<<< SEARCH
(exact current lines)
=======
(new lines)
>>>>>>> REPLACE
=== END EDIT ===
To rewrite a whole file, send a file block instead (=== FILE: path === ... === END FILE ===). Output only blocks.

Current files:
{{files}}

Problems:
{{problems}}
```

### A.10 `edit_fix.md`

```
These edits could not be applied:
{{problems}}

Current content of the files they target:
{{files}}

Send corrected SEARCH/REPLACE blocks for these edits only. SEARCH must copy lines exactly from the content above. Output only blocks.
```

### A.11 Continuation and runaway notes

These two short texts are constants in `config.py` (`CONTINUE_PROMPT`, `RUNAWAY_PROMPT`, Task 0), not prompt files.

### A.12 `vision.md`

```
This is a reference screenshot of one page of a web application. Describe it for a developer who will rebuild the page. Plain text, at most 150 words, in three short parts:
Layout: the regions from top to bottom and left to right.
Labels: the visible texts of links, buttons, field labels, placeholders, headings and tabs, each in double quotes, exactly as shown.
Style: main colors (hex values if you can tell), font feel, spacing and borders.
Do not guess hidden behavior.
```

---

# Appendix B: formats

### B.1 The digest

```
APPLICATION: <root name>
<root text>

NOTES FROM THE TASK FOLDER                       (only when extra notes exist)
From <file name>:
<text>

ASSETS (served at /assets/<name>): <name>, <name>        (only when assets exist)

REQUIREMENTS
Groups give context; leaf requirements are what you build.

GROUP <id>: <name>                               (a requirement with children)
<text>

<id>: <name>                                     (a leaf)
Depends on: <id>, <id>                           (only when there are dependencies)
Screenshots: <image id> (page <page>), ...       (only when there are images)
<text>
Scenario <scenario id>: <scenario name>
  Step <step id>
    Given: <text>
    When: <text>
    Then: <text>
    Uses: <requirement id>, ...                  (only when the step references requirements)
```

Blocks are separated by one empty line; requirements appear in file order; text keeps its own line breaks, with trailing spaces removed.

### B.2 The shared context and the screenshot notes

Every text call except the screenshot calls: `system` = `rules.md`; `user` = the parts below joined by one empty line, in this order, then the task text.

| Call | Digest | Screenshot notes | PLAN section |
|---|---|---|---|
| tests | yes | no | no |
| plan | yes | yes | no |
| backend, frontend, repair | yes | yes | yes |

Screenshot notes block (left out when there are no images):

```
SCREENSHOT NOTES
Layout and style only. The requirement text decides controls and names.

<image ids, comma-separated>, <path> (page <page>)
<note>
```

PLAN section: `PLAN` on its own line, then `json.dumps(plan, ensure_ascii=False, indent=1)`.

### B.3 File blocks and edits

```
=== FILE: <path> ===
<complete file content>
=== END FILE ===

=== EDIT: <path> ===
<<<<<<< SEARCH
<exact current lines>
=======
<new lines>
>>>>>>> REPLACE
=== END EDIT ===
```

An EDIT block may hold several SEARCH/REPLACE pairs. Current files inside prompts are rendered as `=== <path> ===` followed by the content (`render_files`).

### B.4 The problem text of a check report

Sections appear only when they have content, in this order:

```
BUILD FAILED (npm run build). Last lines:
<at most 60 lines>

THE SERVER DID NOT START. Last lines of its log:
<at most 60 lines>

STATIC CHECK:
- <problem>

PAGE CHECK (each planned page opened directly):
- smoke <route>: <first error lines>

SCENARIO TESTS: <passed> of <total> passed.
Test files that could not load:
- <error>
FAILED: <title> (<file>)
<error, at most 15 lines>
URL at failure: <url>
Page at failure (ARIA snapshot):
<at most 2,500 characters>
(<k> more tests failed with the same first error line: <titles>)

SERVER LOG (last 40 lines):
<lines>
```

The whole text is cut at `REPORT_CHARS`, ending with the line `(report cut at <n> characters)` when cut.

### B.5 `.arc/run.json`

```json
{
  "agent": "arcflash",
  "started_utc": "2026-11-12T12:00:00Z",
  "seconds": 0,
  "input": {"requirements": 0, "leaves": 0, "scenarios": 0, "images": 0, "assets": 0},
  "usage": {"calls": 0, "input": 0, "cached": 0, "output": 0, "reasoning": 0, "list_cny": 0.0, "billed_cny": 0.0},
  "calls": [{"purpose": "plan", "input": 0, "cached": 0, "output": 0, "reasoning": 0, "seconds": 0.0, "finish": "stop"}],
  "harness_ok": true,
  "test_problems": [],
  "attempts": [{"attempt": 1, "plan_problems": [], "generation_problems": [], "error": null,
                "rounds": [{"label": "a1-r0", "built": true, "booted": true, "scenarios_passed": 0, "scenarios_total": 0,
                            "smoke_passed": 0, "smoke_total": 0, "static_issues": 0}]}],
  "shipped": {"source": "a1-r0", "built": true, "booted": true, "scenarios_passed": 0, "scenarios_total": 0},
  "stop_reason": null,
  "errors": []
}
```

`shipped.source` is a snapshot label, `"unchecked"` (the app could not be installed for checking) or `"template"`.
