# Rule audit (ArcLaser Task 13)

Every rule the agent applies, with the evidence behind it and a verdict. The question each row answers: **would this rule help a seventh website as much as the one it came from?**

- **Keep:** the grader's contract (how it finds elements and data), the input format, or failures on two or more sites.
- **Soften:** right idea, but its wording caused false problems on another site.
- **Remove:** one site only, or it caused false problems elsewhere.

Evidence names: C1 to C3 are `../4-arcflash-update/evidence.md`, E1 to E9 and section 6 are `evidence.md` (this folder), "grader contract" is key-insights section 3. Audited on commit `arclaser` after Task 12, 2026-11-14.

## 1. `prompts/rules.md` (the system prompt of every call)

| # | Rule, in short | Evidence | Verdict |
|---|---|---|---|
| 1 | Exact names, same case and punctuation | grader contract (role + exact name, strict mode); BookStack "Page content", 12306 "My passengers" | keep |
| 2 | Opening something is a link, doing something is a button; a stated role wins | grader contract; Ctrip spec ("may be buttons or links"); 12306 `<div>` links (E7) | keep |
| 3 | Fields: label = name, placeholder = name, `<form noValidate>`, input types | grader contract (native validation invisible, P2); placeholder: BookStack C3 + 12306 spec ("keep the placeholders") | keep |
| 4 | Choices: select, radiogroup, checkbox, tabs markup | grader contract (role lookups); input format (`(role=radio)`, `(role=tab)`) | keep |
| 5 | One role and name per screen, except per-item controls | grader contract (strict mode); BookStack duplicate "Books"; PrestaShop two "Sign in" buttons (section 6.4) | keep |
| 6 | Named areas by stated role; one global nav holds the global controls | PrestaShop `navigation` as region (C1), Ctrip "Global navigation"; input format `(role=navigation)` | keep |
| 7 | Each stored value in its own element; record name in `<h1>` | grader contract (exact text lookups); BookStack, Stack Overflow headings | keep |
| 8 | Messages `role="alert"`; in-page dialogs, never `window.confirm` | grader contract (the browser dismisses native dialogs) | keep |
| 9 | Only required controls; screenshots decide layout only | BookStack ("Shelves", "Login" copied from a screenshot); input format (screenshots are references) | keep |
| 10 | Data in SQLite behind the API, loaded on open | grader contract (reload and navigation in scenarios) | keep |
| 11 | Values as entered; numeric ids in URLs | grader record names with brackets (BookStack, Ctrip `isolatedName`) | keep |
| 12 | Seed exactly what the requirements say exists | input format ("Seed prerequisites"); BookStack seeded scenario data | keep |
| 13 | A fixed clock and time zone | input format (every spec fixes the clock) | keep |
| 14 | Accounts: SQLite sessions, HttpOnly cookie, scrypt | input format (accounts on 4 of 6 sites) | keep |
| 15 | Speed: no delays or polling | grader contract (10 s per step) | keep |
| 16 | Menus: hover and click both open, a click never closes | Ctrip account menu (C2); PrestaShop "CLOTHES" hover reveals "Men" (20 v4 failures) | keep |

## 2. Plan rules (`plan.py`, `settle_plan` and `validate_plan`)

| Rule | Evidence | Before ArcLaser | Verdict and what it is now |
|---|---|---|---|
| Page ids snake_case, routes start with "/" | needed by the code (component names, routes) | problem → plan-fix call | keep, **fixed by code** (lowercase, leading slash); the rest is a note |
| Every leaf requirement on a page | input format (leaves are what you build) | problem → plan-fix | keep, **fixed by code** (joins the page of its group) |
| Role is an ARIA role | Playwright accepts only these | problem → plan-fix | keep, as a note |
| A stated-only role (menuitem, tab, option, switch) needs the text to state it | Ctrip C2 | problem → plan-fix | keep, **fixed by code** (becomes a link or a button) |
| Runtime name (`{x}`, `<x>`) is not a control | Keep 17 problems, Stack Overflow, 12306 | problem → plan-fix | keep, **fixed by code** (moves to `shows`) |
| Name not in the requirement text | grader contract (exact names) | problem → plan-fix | keep, as a note ("check the wording"): removing could drop a needed control the model only reworded |
| The same role and name twice on a page | grader contract (strict mode) | (role, name) | **softened**: exact repeats only (role, name and `when`); per-row and per-state controls stay (12306: 8 of 13 problems were per-row buttons) |
| A page control repeats a layout control | BookStack "Books" breadcrumb | problem → plan-fix ("header controls belong only in layout") | **softened**: a note to the code calls ("hide the layout's one on this page unless the requirement scopes it"). On Keep, PrestaShop and Stack Overflow it flagged legitimate submit buttons; PrestaShop's graded sign-in shows the duplicate is still a real problem when the requirement does not scope it (section 6.4) |
| Every `"Name"(role=x)` is planned | input format | problem → plan-fix | keep, **fixed by code** (added to the requirement's page) |
| API method and path, `GET /api/session` with accounts | the generated app's contract | problem → plan-fix | keep, **fixed by code** |
| Modules: snake_case, at most N pages, each page in one | the code calls | model wrote them, code split in list order | **replaced** by code: modules by requirement group (Task 8) |
| Tables: unique names, columns | the backend's contract | problem → plan-fix | keep, as a note |
| `in` names an area of the page or the layout (new) | Stack Overflow "Ask Question" (E9); scoped steps on 5 of 6 sites | none | new, **fixed by code** (unknown area dropped, noted) |

## 3. Static checks (`check_static.py`)

| Check | Evidence | Verdict |
|---|---|---|
| Missing files, exports, routes | the build | keep |
| Frontend API calls and planned APIs exist in the backend | the build; first local runs | keep |
| Every planned name appears in the frontend | grader contract | keep |
| A hint-named field (`...`) has that placeholder | BookStack C3 (6 failures); rule 3 | keep (fires only for names ending in "..." or "…", so it cannot misfire elsewhere) |
| A named area renders its planned role; our tests look a name up with the planned role | PrestaShop C1, Ctrip; input format | keep |
| **A page file repeats a layout link or button** | BookStack breadcrumb | **softened** in this task: the message no longer says only "the layout already shows it"; it says to remove a repeat (a breadcrumb) or keep a form's own control and hide the layout's one on that page. The old wording invited the repair to delete a sign-in form's submit button, which the Stack Overflow grader needs |
| A control planned `in` an area is rendered inside it (new, Task 6b) | Stack Overflow E9; scoped steps on 5 of 6 sites | keep |
| A planned link or button rendered only as text (new, Task 11) | 12306 E7; rule 2 | keep |
| Hover menu toggled by a click | Ctrip C2, PrestaShop hover | keep |
| `window.alert/confirm/prompt` | grader contract | keep |
| Input types other than text (number only for a stated spinbutton) | P2 (native validation), rule 3 | keep |
| `<form>` without `noValidate` | P2 | keep |
| Imports outside the fixed stack | the build | keep |

## 4. Test-writer rules (`prompts/tests.md`) and the report

| Rule | Evidence | Verdict |
|---|---|---|
| Role and exact name, helpers only | grader contract | keep |
| `action` (link or button) when the role is not stated | Ctrip spec ("may be buttons or links"); grader contract | keep |
| Scope a lookup exactly when the step acts inside an area | Stack Overflow (scoped, passes) and PrestaShop (unscoped, fails) — section 6.4 | keep (amended in Task 6) |
| A field named with hint text is found by placeholder | BookStack C3 | keep (only fires for hint-text names) |
| UI-created records via `uniqueName`, fixed-format values via `uniqueId` | grader record names (BookStack, Ctrip); P2 (a uniqueName broke an email field) | keep |
| `invalidateSession` for a session with no account | Ctrip, 12306 sign-in scenarios | keep |
| Report: TEST SCOPE note on layout-versus-page strict mode (new) | Stack Overflow 42, PrestaShop 19 (replay) | keep |

## 5. What changed in the agent

- Removed: nothing outright. Every rule with one site behind it either has a second site now (section 6 of the evidence) or only fires on input that names it (hint text ending in "...").
- Softened: the layout-repeat plan problem (now a note, Task 7), the "appears twice" plan problem (exact repeats only, Task 7), and the layout-repeat static check message (this task; unit tests `test_layout_link_repeated_in_a_page_file`, `test_layout_button_repeated_in_a_page_file`).

## 6. The held-out spec

`../test-inputs/holdout-clinic/`: a clinic appointment desk, a kind of app none of the six sites is. 19 leaf requirements, 28 scenarios, sign-in, a create-edit-delete flow (patients), a three-page flow (doctor, time, confirm), a list with two filters, no screenshots. Its grader-style suite (16 tests) was written from the spec alone before the agent ever ran on it. **It is never used to tune anything**; its numbers are recorded in `arclaser-changes.md` when a lane runs on it.
