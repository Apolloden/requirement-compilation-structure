# ArcFlash Update Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the three root causes that cost 152 of the 225 failed tests in the first full ARC-Bench run (PrestaShop 0/86, Ctrip menu chain, BookStack pages) without adding a model call.

**Architecture:** All three causes are one kind of mistake: a role or lookup the spec states (or the grader evidently uses) that our prompts and test helpers had no words for. The fix has three layers. (1) The prompts get a complete role table, a menu rule and a placeholder rule. (2) The test writer's helpers get every role the specs use, so our tests can no longer agree with wrong code. (3) Two cheap code checks catch what slips through: the plan check rejects interactive roles the spec does not state, and the static check compares the roles the JSX renders with the planned roles. A fourth, small change stops counting-sequence runaways.

**Tech Stack:** Python 3.12 (`unittest`), the ArcFlash agent in `requirement-compilation-structure-arcflash/` (branch `arcflash`), generated apps in React 18 + Express 4, Playwright 1.57.0 for the harness and the grader-style suites.

**Spec:** `docs/4-arcflash-update/evidence.md` (root causes C1 to C4 with evidence). Background: `docs/3-arcflash/arcflash-changes.md` (what ArcFlash is now), `docs/key-insights.md` sections 2 and 3.

## Global Constraints

- General only: no website, page, entity, field or control name from any task goes into agent code, prompts or unit tests (CLAUDE.md "Never tune it to `input/` or to one task"). Unit-test fixtures use the existing notes app (`tests/fixtures/golden/`) or invented names.
- No new model call and no larger `MAX_TOKENS`. Prompt text may grow by at most about 1,500 characters in total (it is sent with every call; `rules.md` is the system prompt of every call).
- Paid runs (the agent on real requirements, ARC-Bench) only after the user says yes. Unit tests and the grader-style suites against already-built apps are free.
- Never read, print or zip `.env`. Never edit `docs/3-arcflash/benchmark-runs/` (evidence); patch copies in a scratch folder.
- Work on a new branch `arcflash-update` from `arcflash` in `requirement-compilation-structure-arcflash/`. Commit after each task with the attribution lines from the session's system reminder.
- Unit suite: `uv run python -m unittest discover -s tests` must stay green after every task (172 tests before this plan).
- Exact problem texts below are part of the interface: the repair prompt shows them to the model, and the unit tests assert them.

## Review Focus

1. A control name with brackets or quotes (`Record Wang [a1-w0-x]`, `"Quoted"`) in the role check: the name must be matched literally, not as a pattern. Pinned in Task 4.
2. `aria-label={"Global navigation"}` (a JSX expression holding a literal) must count like `aria-label="Global navigation"`. Pinned in Task 4.
3. The same name with two roles (a `button "Add item"` that opens a `region "Add item"`; a `link "Log in"` in the header and a `button "Log in"` in the form): no false alarm when one occurrence has each role. Pinned in Task 4.
4. Hover menus written with other setter or parameter names (`setMenuOpen(true)` with `setMenuOpen(o => !o)`, or `setOpen(prev => !prev)`): the menu check must catch them. Pinned in Task 5.
5. Allowing `type="number"` for a planned spinbutton must not allow it in an app that plans none. Pinned in Task 6.

---

### Task 1: Branch and a baseline

**Files:**
- none changed

- [ ] **Step 1: Create the branch**

Run: `cd requirement-compilation-structure-arcflash && git status --short && git switch -c arcflash-update`
Expected: a clean tree (or only `RESULTS.md`), then `Switched to a new branch 'arcflash-update'`.

- [ ] **Step 2: Record the unit baseline**

Run: `uv run python -m unittest discover -s tests 2>&1 | tail -3`
Expected: `Ran 172 tests` and `OK`.

- [ ] **Step 3: Record the grader-style baseline on the shipped apps (free, about 6 minutes)**

Run, from `requirement-compilation-structure-arcflash/`:
```bash
for s in bookstack prestashop ctrip; do
  uv run python scripts/grade_local.py ../docs/3-arcflash/benchmark-runs/arcflash-$s-2026-11-13 ../docs/test-inputs/$s/grader-style-tests --port 3420 | tail -1
done
```
Expected: `passed 29 of 35`, `passed 0 of 21`, `passed 8 of 18` (the calibration in evidence.md section 6). If a number differs, stop and report it: the suites are the yardstick for Task 9.

### Task 2: The role table, the menu rule and the placeholder rule in the prompts

**Files:**
- Modify: `arcflash/prompts/rules.md` (rules 3, 6 and 9; add rule 16)
- Modify: `arcflash/prompts/plan.md` (the `controls` rule)
- Test: `tests/test_prompting.py`

**Interfaces:**
- Produces: rule numbers that later problem texts cite: rule 3 (fields), rule 6 (roles of named elements), rule 16 (menus).

- [ ] **Step 1: Write the failing test** `test_rules_cover_every_role_the_specs_use` in `tests/test_prompting.py`:

```python
def test_rules_cover_every_role_the_specs_use(self):
    rules = load_prompt("rules")
    for markup in ('<nav aria-label=', '<section aria-label=', '<article aria-label=', '<tr aria-label=',
                   '<li aria-label=', 'role="group"', 'role="status"', 'role="timer"',
                   'type="search"', 'type="number"', 'role="tabpanel"'):
        self.assertIn(markup, rules)
    self.assertIn("16. Menus.", rules)
    self.assertIn("placeholder", rules.split("4. Choices.")[0])   # rule 3 sets placeholders
    self.assertLess(len(rules), 5233 + 1500)                       # rules.md was 5,233 characters; see Global Constraints
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run python -m unittest tests.test_prompting -v`
Expected: FAIL on `<nav aria-label=`.

- [ ] **Step 3: Edit `rules.md`**

- Rule 3, fields: every field has a `<label>` with its requirement name **and** `placeholder` set to the same text, unless the requirements give a different placeholder. Keep "A field the requirements name by its placeholder gets placeholder and aria-label set to that exact text and no label with other text." Add the exception: a field the requirements give `(role=spinbutton)` is `<input type="number">`; `(role=searchbox)` is `<input type="search">`.
- Rule 6, replace "A named area ... is `<section aria-label>`" with a role table: a stated role decides the element; `navigation` → `<nav aria-label="Name">`, `region` → `<section aria-label="Name">`, `article` → `<article aria-label="Name">`, `row` → `<tr aria-label="Name">` inside a `<table>`, `listitem` → `<li aria-label="Name">` inside a `<ul>`, `group` → `<div role="group" aria-label="Name">`, `status` → `<div role="status" aria-label="Name">`, `timer` → `<div role="timer" aria-label="Name">`, `tabpanel` → `<div role="tabpanel" aria-label="Tab name">`; a list record the requirements call "Record <name>" carries `aria-label="Record <name>"`. When the requirements name a global navigation, every global control (logo, top-level links, search, language, sign in and out, account, cart) sits inside that one `<nav>`.
- Rule 9: replace "Never hide a required control behind a hover menu" with "Never hide a required control behind a hover-only menu or a narrow-screen breakpoint; menus follow rule 16."
- New rule 16, menus: "16. Menus. When the requirements describe a menu (\"X exposes Y\", \"hovering X reveals Y\"), the trigger is a <button>; pointer enter and click both open it, and a click never closes it (setOpen(true), not a toggle); Escape, a click outside or choosing an item closes it. Its entries are links or buttons with their exact names unless the requirements state another role for an entry, such as (role=menuitem)."

- [ ] **Step 4: Edit `plan.md`**, the `controls` rule: append "An action the requirements name without a role is a link or a button; use menuitem, tab, option or switch only where the requirements state that role." 

- [ ] **Step 5: Run the test and the whole suite**

Run: `uv run python -m unittest discover -s tests 2>&1 | tail -3`
Expected: `OK` (173 tests).

- [ ] **Step 6: Commit** `prompts: complete role table, menu rule 16, placeholders on every field`

### Task 3: Test helpers for every role, and the test-writer prompt

**Files:**
- Modify: `arcflash/template/harness/tests/helpers.ts`
- Modify: `arcflash/prompts/tests.md` (the helper list and the import line)
- Modify: `tests/fixtures/golden/tests/*.spec.ts` only if the import line there must match (check `tests/test_harness*.py` or `tests/test_template_integration.py` for an import assertion first)
- Test: `tests/test_template_integration.py` (or the existing template test that reads `helpers.ts`)

**Interfaces:**
- Produces, exported from `helpers.ts` (each `(surface, name: string) => Locator`, exact name): `navigation`, `row`, `listitem`, `article`, `group`, `status`, `searchbox`, `spinbutton`, `tab`, `tabpanel`, `menuitem`; plus `role(surface, role: string, name: string)` for any other role and `placeholder(surface, text: string)` (`getByPlaceholder(text, { exact: true })`).

- [ ] **Step 1: Write the failing test** `test_helpers_export_every_role_helper`: read `arcflash/template/harness/tests/helpers.ts` and assert that each of `export const navigation`, `export const row`, `export const listitem`, `export const article`, `export const group`, `export const status`, `export const searchbox`, `export const spinbutton`, `export const tab `, `export const tabpanel`, `export const menuitem`, `export function role(`, `export function placeholder(` is in the text, and that `tests.md` mentions `navigation` and `placeholder(`.

- [ ] **Step 2: Run it to see it fail.** Expected: FAIL on `export const navigation`.

- [ ] **Step 3: Add the helpers** with the existing `byRole(...)` pattern; `role` and `placeholder` as functions.

- [ ] **Step 4: Edit `tests.md`**: list the new helpers in the "Find elements only with the helpers" sentence; add: "When the requirements state (role=x), use the helper for x, or role(surface, "x", name) when there is none; never substitute region for another role. A field the requirements name with hint text (such as text ending in \"...\") is found with placeholder(surface, text)." Extend the import line in the output block with the new names.

- [ ] **Step 5: Type-check the helpers** (free): `cd arcflash/template/harness && npx -y tsc@5.6.3 --noEmit --target es2022 --module nodenext --moduleResolution nodenext --skipLibCheck tests/helpers.ts` after `npm install` there, or run `uv run python -m unittest tests.test_template_integration` if it already builds the harness. Expected: no type errors.

- [ ] **Step 6: Run the whole suite.** Expected: `OK`.

- [ ] **Step 7: Commit** `harness: helpers for every role the specs use; test prompt uses stated roles`

### Task 4: Static check, the roles the JSX renders against the planned roles

**Files:**
- Modify: `arcflash/check_static.py` (add `role_issues`, call it from `static_issues`)
- Test: `tests/test_check_static.py`

**Interfaces:**
- Produces: `role_issues(files: dict[str, str], controls: list[dict]) -> list[str]` in `arcflash/check_static.py`; `controls` are the plan's layout and page controls (`{"role", "name", ...}`). `static_issues(files, plan)` keeps its signature and appends `role_issues(files, <all planned controls>)`.

- [ ] **Step 1: Write the failing tests** in `tests/test_check_static.py` (use `changed(...)` and a plan copy with an added control):

```python
SHARED = "frontend/src/shared.jsx"

def with_control(role, name):
    plan = golden_plan(); plan["layout"]["controls"].append({"role": role, "name": name, "when": "always"})
    return plan

def role_issues_of(files, plan):
    return [i for i in static_issues(files, plan) if "(rule 6)" in i or " looks up " in i]

def test_named_element_with_the_wrong_role(self):
    # The golden layout has one "<nav " (no aria-label). A text check does not care that </nav> stays.
    files = changed(SHARED, "<nav ", '<section aria-label="Main menu" ')
    self.assertIn('navigation "Main menu" is rendered as <section> (region) in frontend/src/shared.jsx; '
                  'use <nav aria-label="Main menu"> (rule 6)', static_issues(files, with_control("navigation", "Main menu")))

def test_right_role_is_clean(self):
    files = changed(SHARED, "<nav ", '<nav aria-label="Main menu" ')
    self.assertEqual(role_issues_of(files, with_control("navigation", "Main menu")), [])

def test_tests_look_up_a_planned_name_with_another_role(self):
    files = changed(SHARED, "<nav ", '<nav aria-label="Main menu" ')
    files["tests/scenarios-9.spec.ts"] = 'await expect(region(page, "Main menu")).toBeVisible();\n'
    self.assertIn('tests/scenarios-9.spec.ts looks up "Main menu" as region; the plan and the requirements say navigation',
                  static_issues(files, with_control("navigation", "Main menu")))

def test_literal_expression_and_special_characters(self):
    name = 'Record "A" [x-w0] (1)'
    files = changed(SHARED, "<nav ", '<ul><li aria-label={"Record \\"A\\" [x-w0] (1)"}>A</li></ul><nav ')
    self.assertEqual(role_issues_of(files, with_control("listitem", name)), [])
    wrong = changed(SHARED, "<nav ", '<div aria-label={"Record \\"A\\" [x-w0] (1)"}>A</div><nav ')
    self.assertEqual(len(role_issues_of(wrong, with_control("listitem", name))), 1)

def test_same_name_two_roles_is_fine(self):
    plan = with_control("region", "Add note"); plan["layout"]["controls"].append({"role": "button", "name": "Add note", "when": "always"})
    files = changed(SHARED, "<nav ", '<button>Add note</button><section aria-label="Add note"></section><nav ')
    self.assertEqual(role_issues_of(files, plan), [])
```
The JSX string `{"Record \"A\" [x-w0] (1)"}` holds a JavaScript string literal; compare its unescaped value with the name.

- [ ] **Step 2: Run them to see them fail.** Expected: the first two FAIL (no such message), the last two PASS already or FAIL on import; either is fine.

- [ ] **Step 3: Implement `role_issues`**

For each planned control whose role is one of `navigation, region, article, row, listitem, group, status, timer, dialog, tabpanel`: find every `aria-label=` whose value is exactly the name, as `"..."`, `'...'` or `{"..."}` (compare the read literal with `==`, never build a pattern from the name). For each hit, read the opening tag it sits in: the tag name and an explicit `role="x"` in that tag. The rendered role is the explicit role, else `TAG_ROLE[tag]` with `TAG_ROLE = {"nav": "navigation", "section": "region", "article": "article", "tr": "row", "li": "listitem", "fieldset": "group", "dialog": "dialog", "aside": "complementary", "header": "banner", "footer": "contentinfo", "main": "main", "form": "form", "ul": "list", "ol": "list"}`, else `"generic"`. If there is at least one hit and none renders the planned role, report, for the first hit:
`'{role} "{name}" is rendered as <{tag}> ({rendered}) in {file}; use {ADVICE[role]} (rule 6)'`
with `ADVICE = {"navigation": '<nav aria-label="{name}">', "region": '<section aria-label="{name}">', "article": '<article aria-label="{name}">', "row": '<tr aria-label="{name}">', "listitem": '<li aria-label="{name}">', "group": '<div role="group" aria-label="{name}">', "status": '<div role="status" aria-label="{name}">', "timer": '<div role="timer" aria-label="{name}">', "dialog": '<div role="dialog" aria-label="{name}">', "tabpanel": '<div role="tabpanel" aria-label="{name}">'}`.
No hit at all is not this check's problem (static rule 8 already reports a missing name).

For the test files (`tests/*.spec.ts` keys): for every helper call `helper(<surface>, "<name>")` where `helper` is one of the role helpers of Task 3 and `<name>` is a planned name whose planned roles do not include that helper's role, report `'{file} looks up "{name}" as {helper}; the plan and the requirements say {planned role}'`.

- [ ] **Step 4: Run the tests.** Expected: PASS, and `test_golden_app_is_clean` still passes.

- [ ] **Step 5: Run it on the evidence (free)**: a short script in a scratch folder that loads `docs/3-arcflash/benchmark-runs/arcflash-prestashop-2026-11-13/.arc/plan-1.json` and the run's `frontend/src/**` and `.arc/harness/tests/*.spec.ts` into a `files` dict and prints `role_issues(...)`. Expected: it reports `navigation "Global navigation" is rendered as <section> (region) in frontend/src/shared.jsx ...` and the test file that uses `region(page, "Global navigation")`.

- [ ] **Step 6: Commit** `check: compare rendered roles with planned roles, in code and in our tests`

### Task 5: Plan check for unstated interactive roles, and the menu check

**Files:**
- Modify: `arcflash/plan.py` (`_control_problems` or `validate_plan` rule 8)
- Modify: `arcflash/check_static.py` (menu toggle check)
- Test: `tests/test_plan.py`, `tests/test_check_static.py`

**Interfaces:**
- Consumes: `spec.role_names: list[tuple[str, str]]` (exists, `arcflash/spec.py:66`).
- Produces: plan problem `'{where}: {role} "{name}" has a role the requirements do not state; an action they name without a role is a link or a button'`; static problem `'{file} opens a menu on hover and toggles it on click; a click right after the hover closes it. Make the click open it ({setter}(true)) (rule 16)'`.

- [ ] **Step 1: Write the failing tests**

In `tests/test_plan.py`, add to `test_each_rule_reports_its_problem`'s cases (or a new test): a page control `{"role": "menuitem", "name": "Notes", "when": "always"}` (a name that is in the notes spec text but never as `(role=menuitem)`) gives `'page notes: menuitem "Notes" has a role the requirements do not state; an action they name without a role is a link or a button'`. A second case: the same control is accepted when the spec states it: pass `dataclasses.replace(spec, role_names=spec.role_names + [("menuitem", "Notes")])` (the notes fixture spec states `"Notes"(role=link)` only) and assert the problem text is absent. If `Spec` is not a dataclass, build the copy the way the other plan tests build their spec.

In `tests/test_check_static.py`:
```python
def test_hover_menu_that_click_toggles(self):
    for setter, toggle in (("setOpen", "setOpen((v) => !v)"), ("setMenuOpen", "setMenuOpen(o => !o)"),
                           ("setOpen", "setOpen((prev) => !prev)")):
        files = changed(SHARED, "<nav ", f'<div onMouseEnter={{() => {setter}(true)}}><button onClick={{() => {toggle}}}>Menu</button></div><nav ')
        self.assertIn(f"frontend/src/shared.jsx opens a menu on hover and toggles it on click; a click right after "
                      f"the hover closes it. Make the click open it ({setter}(true)) (rule 16)", static_issues(files, golden_plan()))

def test_click_only_toggle_is_fine(self):
    files = changed(SHARED, "<nav ", '<button onClick={() => setOpen((v) => !v)}>Menu</button><nav ')
    self.assertEqual([i for i in static_issues(files, golden_plan()) if "rule 16" in i], [])
```

- [ ] **Step 2: Run them to see them fail.**

- [ ] **Step 3: Implement.** Plan: interactive roles that need a stated role are `{"menuitem", "menuitemcheckbox", "menuitemradio", "option", "tab", "switch", "treeitem"}`; a control with one of them and a non-empty name is a problem unless `(role, name)` is in `spec.role_names`. Static: per frontend file, for each setter `S` found in `onMouseEnter={() => S(true)}`, report once if the same file has `S(<param> => !<param>)` with or without parentheses around the parameter.

- [ ] **Step 4: Run the whole suite.** Expected: `OK`; `test_golden_plan_is_valid` still passes.

- [ ] **Step 5: Commit** `plan and check: unstated interactive roles, hover menus that a click closes`

### Task 6: Placeholder check for hint-named fields, and spinbutton inputs

**Files:**
- Modify: `arcflash/check_static.py` (`BAD_INPUT` handling, new placeholder check)
- Test: `tests/test_check_static.py`

**Interfaces:**
- Produces: static problem `'textbox "{name}" ({where}) needs placeholder="{name}" as well as its label (rule 3)'` for planned `textbox` controls whose name ends with `...` or `…` and that no frontend file gives as a `placeholder` literal.

- [ ] **Step 1: Write the failing tests**

```python
def test_hint_named_field_needs_a_placeholder(self):
    plan = golden_plan(); page_of(plan, "note_new")["controls"].append({"role": "textbox", "name": "Type here...", "when": "always"})
    files = changed(MAIN, 'id="note-title"', 'id="note-title" aria-label="Type here..."')
    self.assertIn('textbox "Type here..." (page note_new) needs placeholder="Type here..." as well as its label (rule 3)',
                  static_issues(files, plan))

def test_number_input_allowed_only_for_a_planned_spinbutton(self):
    files = changed(MAIN, '<input id="note-title" type="text"', '<input id="note-title" type="number"')
    self.assertIn('frontend/src/pages/main.jsx uses an input of type "number"; use type="text" (rule 3)', static_issues(files, golden_plan()))
    plan = golden_plan(); page_of(plan, "note_new")["controls"].append({"role": "spinbutton", "name": "Title", "when": "always"})
    self.assertNotIn('frontend/src/pages/main.jsx uses an input of type "number"; use type="text" (rule 3)', static_issues(files, plan))
```
(`page_of` = the small helper `test_plan.py` already uses as `page`; copy it.)

- [ ] **Step 2: Run them to see them fail.**

- [ ] **Step 3: Implement**: skip the `number` finding when any planned control has role `spinbutton`; add the placeholder check with literal comparison as in Task 4.

- [ ] **Step 4: Run the whole suite.** Expected: `OK`.

- [ ] **Step 5: Commit** `check: placeholders on hint-named fields; number inputs for planned spinbuttons`

### Task 7: Stop counting-sequence runaways

**Files:**
- Modify: `arcflash/llm.py` (`is_runaway`), `arcflash/config.py` (`RUNAWAY_NUMBER_RUN = 300`)
- Test: `tests/test_llm.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_counting_sequence_is_a_runaway(self):
    self.assertTrue(is_runaway('{"notes": [' + ", ".join(str(i) for i in range(1, 2000))))

def test_a_normal_list_of_numbers_is_not(self):
    self.assertFalse(is_runaway('{"ids": [' + ", ".join(str(i) for i in range(1, 60)) + "]}"))
```

- [ ] **Step 2: Run them to see them fail.**

- [ ] **Step 3: Implement**: the text ends (ignoring trailing spaces) with at least `RUNAWAY_NUMBER_RUN` comma-separated integers in a row. Look only at the tail the stream check already passes in.

- [ ] **Step 4: Run the whole suite.** Expected: `OK`.

- [ ] **Step 5: Commit** `llm: a counting sequence is a runaway`

### Task 8: Free end-to-end check of the new checks on the shipped apps

**Files:**
- none in the agent; notes go into Task 10's change log

- [ ] **Step 1: Static issues on all three evidence apps.** Extend the Task 4 Step 5 script to all three runs (`plan-2.json` for Ctrip). Expected: PrestaShop reports the navigation role and the cart rows (`row "Hummingbird cart t-shirt"` if the plan has that control; if the plan lacks it, note that plan rule 8 should have reported it); Ctrip reports the hover/toggle menu; BookStack reports `textbox "Write your page content here..." ... needs placeholder=...`. Write down every issue printed; any issue on a control that the grader passed is a false alarm and must be fixed before Task 9.

- [ ] **Step 2: Unit suite once more.** Expected: `OK`.

### Task 9: Paid local check (ask the user first; estimated ¥9, about 90 minutes)

**Files:**
- Output only: `outputs/upd-bookstack/`, `outputs/upd-prestashop/`, `outputs/upd-ctrip/` (git-ignored)

- [ ] **Step 1: Ask the user** for a yes, stating the estimate: BookStack ¥0.7 / 4 min, PrestaShop ¥3 / 25 min, Ctrip ¥5.5 / 55 min (the graded run's figures).

- [ ] **Step 2: Run the agent** on each requirements folder, one at a time:
`uv run main.py ../docs/3-arcflash/benchmark-runs/arcflash-<site>-2026-11-13/requirements --output-dir outputs/upd-<site>`
Record the last log line (local scenarios, calls, output tokens, estimated ¥, minutes).

- [ ] **Step 3: Grade each with its suite**:
`uv run python scripts/grade_local.py outputs/upd-<site> ../docs/test-inputs/<site>/grader-style-tests --port 3421`
Pass bar: BookStack ≥ 34/35, PrestaShop ≥ 15/21, Ctrip ≥ 15/18; estimated cost per site at most 10% above the graded run's. Below the bar: read the failures, map each to a rule or check, and report before changing anything (systematic debugging, no guessing).

### Task 10: Record the results and package

**Files:**
- Modify: `docs/3-arcflash/arcflash-changes.md` (one entry per task with its evidence; the change log stays in the ArcFlash folder of docs), `RESULTS.md` (the "cause has not been found yet" note now points to `docs/4-arcflash-update/evidence.md`), `CLAUDE.md` status block (one line), `docs/key-insights.md` section 6 if new results
- Create: `arcflash-2026-11-1X-v3.zip` at the project root with `python3 scripts/package.py` (only after Task 9 passes)

- [ ] **Step 1: Write the entries**, numbers as measured, failures included.
- [ ] **Step 2: Package** and check the ZIP lists only `main.py`, `requirements.txt` and `arcflash/`, with no `.env`: `unzip -l <zip> | grep -c .env` prints `0`.
- [ ] **Step 3: Commit** `docs: arcflash-update results`. The ARC-Bench upload is the user's step.

### Task 11 (when the user has downloaded 12306, Keep and Stack Overflow)

- [ ] **Step 1:** Save each run under `docs/3-arcflash/benchmark-runs/arcflash-<site>-2026-11-13/` and run `python3 docs/tools/read_graded_run.py <folder> --counts` (it prints the worker map, or says to read sessions when the site uses seeded accounts).
- [ ] **Step 2:** For each site, find the blocks of consecutive failures (worker map or 10 to 11 s gaps between sign-ins) and the shared step they have in common, as in evidence.md section 2. Add each confirmed cause to `evidence.md` section 3.
- [ ] **Step 3:** Write a grader-style suite per site in `docs/test-inputs/<site>/grader-style-tests/` (copy `docs/test-inputs/grader-style-helpers.ts` as `helpers.ts` and `playwright.config.ts` from another suite), weighted toward the shared steps. Calibrate: on the shipped app the suite must fail the same tests the evidence says failed. Record the calibration in `docs/test-inputs/README.md`.
