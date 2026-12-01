# ArcFable Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the five per-requirement design stages (02, 03, 05, 07, 09) with one plan stage that sees the whole app, checks its output before the build stages run, and makes stage 08 build one shared header and verify names the way a browser test would.

**Architecture:** A new stage `02_plan_design` makes two whole-app model calls (data plan, UI plan) and three worker calls per requirement group (data, UI, triggers). It writes the same five design files as the classic stages, but only after a contract check passes. If the plan cannot be completed, the classic stages run instead. Stage 08 gets two small changes: a shared layout component and strict role-and-name assertions in its generated tests.

**Tech Stack:** Python 3 (unittest, no pytest), OpenAI SDK client, the existing `propose_json` loop. Generated apps are React + Express + SQLite with Playwright; this plan changes no template code.

**Spec:** `docs/2-arcfable/arcfable-spec.md` (approved 2026-11-11). Read it before Task 1. Section numbers below refer to it.

## Global Constraints

- **Code scope:** edit only `requirement-compilation-structure-arcfable/`. Never edit `requirement-compilation-structure-david/` or `requirement-compilation-agent/`. The two files outside the agent folder that this plan creates are `docs/2-arcfable/arcfable-changes.md` and files under `docs/2-arcfable/prototype/`.
- **Working directory:** every command runs from `requirement-compilation-structure-arcfable/` unless a step says otherwise. Python is `.venv/bin/python`.
- **No model calls.** No step in Tasks 0–17 may call the model endpoint. Tests use fake models. The paid steps are listed after Task 17 and need the user's yes each time.
- **No `.env`, no ZIP** inside the agent folder. Never read, print or copy any `.env`.
- **Generic.** No prompt, check or code path may name a website, page, entity or field. BookStack data appears only under `tests/fixtures/`, and no file under `infrastructure/` or `main.py` may read `tests/`.
- **Git:** create branch `arcfable` from `main` in the agent folder and commit after each task. **Never push**: `origin` is the upstream starter repository.
- **Entry point, exit code 0, output layout** stay as they are (CLAUDE.md, "Hard constraints").
- **Plan-call limits (spec 5.4):** 3 attempts per call, 32,000 output tokens per call, at most 8 leaf requirements per worker call.
- **Retry delays (spec 5.9):** 15, 30, 60, 120 seconds.
- **Not in this plan (spec 4 and 11):** dependency order (A5), independent verifier (A8), a stronger planner model, parallel workers, and the request log from spec section 10 step 1(c), which waits for the TA.
- **Unit-test baseline:** 153 tests, 77 pass, 75 old failures and errors, 1 skipped. A task is done only if no test name is added to the failing list (Task 0 saves that list).
- **Change log:** after each task add an entry to `docs/2-arcfable/arcfable-changes.md`: what, where, reason, evidence (the test command and its result).

## Review Focus

Conditions the spec implies that are easy to miss. Each has a test in the task named.

1. **A name with quotes or non-ASCII text** (12306 has Chinese names) must produce valid TypeScript in the generated strict assertions. Test in Task 14.
2. **A requirement tree with no folder level, or a group of more than 8 leaves,** must still produce groups that cover every leaf exactly once. Tests in Task 4.
3. **A model answer that is valid JSON but the wrong shape** (a list, or a missing key) must be sent back for repair, not crash the stage. Test in Task 8.
4. **Any unexpected exception inside the plan stage** (for example a `KeyError` in the assembler) must end in the classic stages, never in a failed stage. Test in Task 13.
5. **`ARC_DESIGN` with stray case or spaces** (`" Classic "`) selects the classic pipeline; any other value, including empty, selects ArcFable. Test in Task 13.

## File map

All paths are inside `requirement-compilation-structure-arcfable/` unless they start with `docs/`.

| File | Responsibility |
|---|---|
| `infrastructure/shared/models/text.py` (modify) | Platform-error retry; optional model name and output cap |
| `infrastructure/shared/models/vision.py` (modify) | Use the same retry |
| `infrastructure/stages/design/__init__.py` (create, empty) | Package marker |
| `infrastructure/stages/design/names.py` (create) | Role and name of a design element, as a browser test would look it up |
| `infrastructure/stages/design/contract.py` (create) | Contract check over the five design files and the naming table |
| `infrastructure/stages/design/groups.py` (create) | Split leaf requirements into groups of at most 8 |
| `infrastructure/stages/design/planner.py` (create) | P1 data plan, P2 UI plan, header insertion |
| `infrastructure/stages/design/workers.py` (create) | Data, UI and trigger workers; level-1 retry per leaf |
| `infrastructure/stages/design/assemble.py` (create) | Safe repairs, final check, writing the files |
| `infrastructure/pipeline/plan_design.py` (create) | Stage entry; level-2 fallback to the classic stages |
| `infrastructure/compiler.py`, `main.py`, `infrastructure/utils/presentation/stages.py` (modify) | Pipeline selection by `ARC_DESIGN` |
| `infrastructure/stages/frontend/ui/testing.py` (modify) | Strict name assertions in the generated stage 08 tests |
| `infrastructure/stages/frontend/ui/implementation.py` (modify) | One layout component; pass the plan to the test generator |
| `tests/design_fixtures.py` (create) | Shared test helpers |
| `tests/fixtures/bookstack_lite_design/` (create) | First-try lite design files, sliced answers, expected files |
| `tests/fixtures/bookstack_lite2_design/` (create) | Second-try lite design (has the "Page content" defect) |
| `tests/fixtures/slice_lite_answers.py` (create) | One-off script that cuts the first-try design into per-call answers |
| `tests/test_*.py` (create, one per task) | Tests |
| `docs/tools/read_graded_run.py` (create) | Reads the database and event times from a downloaded run (A7) |
| `docs/2-arcfable/arcfable-changes.md` (create) | Change log |

Fixture sources (copy, never move):
- first try: `docs/old-runs/first-try-bookstack-lite-app/.arc/`
- second try: `docs/old-runs/second-try-bookstack-lite-app/.arc/`

---

### Task 0: Branch, baseline, change log

**Files:**
- Create: `docs/2-arcfable/prototype/unit-baseline.txt`, `docs/2-arcfable/arcfable-changes.md`

- [ ] **Step 1: Create the branch**

```bash
git checkout -b arcfable
git status --short   # expected: no output
```

- [ ] **Step 2: Save the failing-test baseline**

```bash
.venv/bin/python -m unittest discover -s tests 2>&1 | grep -E "^(ERROR|FAIL):" | sort > ../docs/2-arcfable/prototype/unit-baseline.txt
wc -l < ../docs/2-arcfable/prototype/unit-baseline.txt   # expected: 75
.venv/bin/python -m unittest discover -s tests 2>&1 | tail -3   # expected: Ran 153 tests ... FAILED (failures=20, errors=55, skipped=1)
```

- [ ] **Step 3: Create `docs/2-arcfable/arcfable-changes.md`** with a title, one sentence pointing to the spec and the plan, and the baseline numbers. Every later task appends a section: **What / Where / Reason / Evidence**.

The regression command used at the end of every task (called "the baseline check" below):

```bash
.venv/bin/python -m unittest discover -s tests 2>&1 | grep -E "^(ERROR|FAIL):" | sort | diff ../docs/2-arcfable/prototype/unit-baseline.txt -
# expected: no output
```

No commit: nothing in the agent folder changed.

---

### Task 1: Wait out platform errors; model name and output cap (spec 5.9, A2)

**Files:**
- Modify: `infrastructure/shared/models/text.py`, `infrastructure/shared/models/vision.py`
- Test: `tests/test_platform_retry.py`

**Interfaces:**
- Produces, in `text.py`:
  - `PLANNER_MODEL = DEFAULT_MODEL`
  - `RETRY_DELAYS = (15, 30, 60, 120)`
  - `is_platform_error(error) -> bool`: true for `openai.APIConnectionError` (this includes `APITimeoutError`), for a `status_code` of 500 or higher, and for 429.
  - `is_size_or_timeout(error) -> bool`: true for `openai.APITimeoutError` and for status 502 or 504.
  - `retry_platform_errors(call, *, delays=RETRY_DELAYS, sleep=time.sleep, max_size_errors=None)`: runs `call()`; on a platform error prints `Temporary platform error (<type>: <message>); retrying in <n> s.`, sleeps and tries again; after the last delay it re-raises. With `max_size_errors=N` it re-raises as soon as N size-or-timeout errors have occurred. Any other error is re-raised at once.
  - `TextModel(*, json_mode=True, name=None, max_output_tokens=None, max_size_errors=None)`: `name` overrides the `MODEL` environment variable and `DEFAULT_MODEL`; `max_output_tokens` overrides `MAX_OUTPUT_TOKENS`.

- [ ] **Step 1: Write the failing tests** in `tests/test_platform_retry.py`

```python
import os, unittest
from unittest.mock import patch
import httpx, openai
from infrastructure.shared.models import text

REQUEST = httpx.Request("POST", "http://test/v1/chat/completions")
def status_error(code):
    cls = openai.BadRequestError if code == 400 else openai.InternalServerError if code >= 500 else openai.RateLimitError
    return cls("boom", response=httpx.Response(code, request=REQUEST), body=None)

class PlatformRetry(unittest.TestCase):
    def run_with(self, errors, **options):
        waits, calls = [], []
        def call():
            calls.append(1)
            if errors: raise errors.pop(0)
            return "ok"
        result = text.retry_platform_errors(call, sleep=waits.append, **options)
        return result, waits, len(calls)

    def test_503_twice_then_success(self):
        self.assertEqual(self.run_with([status_error(503), status_error(503)]), ("ok", [15, 30], 3))

    def test_429_and_lost_connection_are_retried(self):
        errors = [status_error(429), openai.APIConnectionError(request=REQUEST)]
        self.assertEqual(self.run_with(errors), ("ok", [15, 30], 3))

    def test_gives_up_after_the_four_delays(self):
        with self.assertRaises(openai.InternalServerError):
            self.run_with([status_error(503)] * 5)
        # five calls, four waits
        waits = []
        with self.assertRaises(openai.InternalServerError):
            text.retry_platform_errors(lambda: (_ for _ in ()).throw(status_error(503)), sleep=waits.append)
        self.assertEqual(waits, [15, 30, 60, 120])

    def test_http_400_is_not_retried(self):
        waits = []
        with self.assertRaises(openai.BadRequestError):
            text.retry_platform_errors(lambda: (_ for _ in ()).throw(status_error(400)), sleep=waits.append)
        self.assertEqual(waits, [])

    def test_two_size_or_timeout_errors_end_a_plan_call(self):
        waits = []
        errors = [openai.APITimeoutError(request=REQUEST), status_error(502), status_error(502)]
        def call(): raise errors.pop(0)
        with self.assertRaises(openai.InternalServerError):
            text.retry_platform_errors(call, sleep=waits.append, max_size_errors=2)
        self.assertEqual(waits, [15])

class ModelOptions(unittest.TestCase):
    def test_name_and_output_cap(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test"}, clear=False):
            os.environ.pop("MODEL", None); os.environ.pop("MAX_OUTPUT_TOKENS", None)
            self.assertEqual(text.TextModel().name, "deepseek-flash")
            self.assertEqual(text.TextModel().max_output_tokens, 320000)
            model = text.TextModel(name="other-model", max_output_tokens=32000)
            self.assertEqual((model.name, model.max_output_tokens), ("other-model", 32000))
        self.assertEqual(text.PLANNER_MODEL, text.DEFAULT_MODEL)
```

- [ ] **Step 2: Run to see them fail**

Run: `.venv/bin/python -m unittest discover -s tests -p "test_platform_retry.py" -v`
Expected: errors, `module ... has no attribute 'retry_platform_errors'`.

- [ ] **Step 3: Implement.** In `TextModel._request`, wrap only the `invoke(...)` call in `retry_platform_errors(..., max_size_errors=self.max_size_errors)`; the existing loop for rejected reasoning controls stays outside it. In `VisualModel.generate_json`, wrap its `invoke(...)` call the same way (no `max_size_errors`). Set `max_retries=0` on both `OpenAI(...)` clients so there is one retry policy.

- [ ] **Step 4: Run the tests, then the baseline check.** Expected: 6 tests pass; baseline check prints nothing.

- [ ] **Step 5: Commit**

```bash
git add infrastructure/shared/models/text.py infrastructure/shared/models/vision.py tests/test_platform_retry.py
git commit -m "feat: wait out platform errors; optional model name and output cap"
```

---

### Task 2: Contract check inside the agent (spec 5.5, first half)

**Files:**
- Create: `infrastructure/stages/design/__init__.py`, `infrastructure/stages/design/contract.py`, `tests/design_fixtures.py`, `tests/test_design_contract.py`
- Create by copying: `tests/fixtures/bookstack_lite_design/{requirements,db_schema,db_obligations,backend_apis,ui_design,frontend_triggers}.json` from the first-try `.arc/`

**Interfaces:**
- Produces, in `contract.py`:
  - `check_artifacts(requirements: dict, schema: dict, obligations: dict, backend: dict, ui: dict, triggers: dict, plan: dict | None = None, skipped: frozenset = frozenset()) -> list[str]`: all problems, `[]` when the files are safe to build from. `obligations` is the raw file content. `skipped` holds leaf IDs that were deliberately emptied: for them "no UI elements" is not a problem.
  - `check_design(arc: Path) -> list[str]`: loads the six files (and `ui_plan.json` if it exists, as `plan`) and calls `check_artifacts`.
  - `check_schema(schema, tree, problems)`, `check_obligations(raw, schema, tree, problems) -> dict`, `check_backend(...)`, `check_ui(ui, tree, images, problems, skipped=frozenset())`, `check_triggers(...)`: as in `docs/2-arcfable/prototype/contract_check.py`.
- Produces, in `tests/design_fixtures.py`:
  - `LITE = Path(__file__).parent / "fixtures" / "bookstack_lite_design"`, `LITE2 = ... / "bookstack_lite2_design"`
  - `load(name: str, root: Path = LITE) -> dict`: one JSON file.
  - `lite_tree() -> RequirementTree`
  - `artifacts(root: Path = LITE) -> dict`: keys `requirements, schema, obligations, backend, ui, triggers` (deep copies), ready for `check_artifacts(**artifacts())`.

- [ ] **Step 1: Copy the fixtures**

```bash
mkdir -p tests/fixtures/bookstack_lite_design
for f in requirements db_schema db_obligations backend_apis ui_design frontend_triggers; do
  cp "../docs/old-runs/first-try-bookstack-lite-app/.arc/$f.json" tests/fixtures/bookstack_lite_design/
done
```

- [ ] **Step 2: Write the failing tests.** Copy the 20 tests from `docs/2-arcfable/prototype/test_contract_check.py` into `tests/test_design_contract.py`, with these changes: import `check_artifacts` from `infrastructure.stages.design.contract` and `artifacts` from `design_fixtures`; replace the temp-directory helper by

```python
def problems_after(self, name, change):
    data = artifacts()
    if name:
        change(data[name])
    return check_artifacts(**data)
```

and pass the artifact key instead of the file name (`"triggers"` for `frontend_triggers.json`, `"ui"`, `"backend"`, `"schema"`, `"obligations"`). Add one test:

```python
def test_check_design_reads_a_directory(self):
    self.assertEqual(check_design(LITE), [])
```

- [ ] **Step 3: Run to see them fail**

Run: `.venv/bin/python -m unittest discover -s tests -p "test_design_contract.py" -v`
Expected: import error for `infrastructure.stages.design.contract`.

- [ ] **Step 4: Implement** by moving the code of `docs/2-arcfable/prototype/contract_check.py` into `contract.py` (leave the original file in `docs/` untouched). One fix: in `check_obligations`, after reporting missing leaves, fill each missing requirement and step with `{"read": [], "write": []}` before calling `normalize_obligations`, so the check reports instead of raising `KeyError`.

- [ ] **Step 5: Run the tests, then the baseline check.** Expected: 21 tests pass, including `test_missing_obligations_for_a_leaf`, which errors with `KeyError: 'REQ-3.1'` without the fix.

- [ ] **Step 6: Commit**

```bash
git add infrastructure/stages/design tests/design_fixtures.py tests/test_design_contract.py tests/fixtures/bookstack_lite_design
git commit -m "feat: design contract check with the real lite design as fixture"
```

---

### Task 3: Element names and the three naming checks (spec 5.5, second half; A4)

**Files:**
- Create: `infrastructure/stages/design/names.py`, `tests/test_design_names.py`
- Create by copying: `tests/fixtures/bookstack_lite2_design/{requirements,db_schema,db_obligations,backend_apis,ui_design,frontend_triggers}.json` from the second-try `.arc/`
- Modify: `infrastructure/stages/design/contract.py`

**Interfaces:**
- Produces, in `names.py`:
  - `ROLES = ("link", "button", "heading", "textbox", "combobox", "checkbox", "region")`
  - `element_name(node: dict) -> str | None`: `prop.text` for a heading; for an input, `prop.label` if present, else `prop.placeholder`; `prop.label` for everything else. Returns `None` when the value is missing, not a string, empty, or contains `{` (a name filled in at runtime).
  - `element_role(node: dict, region_names=frozenset()) -> str | None`: `link`→`link`, `button`→`button`, `heading`→`heading`, `select`→`combobox`, `checkbox`→`checkbox`; `input`→`textbox` only when `prop.input_type` is missing or one of `text, textarea, email, tel, url`; `container` or `list`→`region` only when its name is in `region_names`; otherwise `None`.
  - `named_elements(design: dict, pid: str, plan: dict | None = None) -> list[tuple[str, str, str]]`: `(element ID, role, name)` for every element in the page's subtree that has both. `region_names` are the names of the plan's naming entries with role `region`.
- The naming table (`plan["naming"]`) is a list of `{"name": str, "role": one of ROLES, "pages": [page IDs]}`. `plan["pages"][pid]` has `layout: bool` and `requirements: [leaf IDs]`. Header copies carry `prop.layout == True` (Task 7).
- Adds to `contract.py`: `check_naming(ui, plan, problems, skipped=frozenset())`, called from `check_artifacts` when `plan` is given. Message formats (tests match these substrings):
  - `ui_design.pages.<pid>: no <role> named '<name>' (naming table)`
  - `ui_design.pages.<pid>: <n> <role>s named '<name>' (<ids>); strict browser tests need one` (same wording as the existing duplicate check, now for every naming entry)
  - `ui_design.pages.<pid>: <role> '<name>' (<id>) is not in the naming table` (links and buttons only)
  - `ui_design.pages.<pid>: page shows the header but has no header elements`
  - A page whose `requirements` include a skipped leaf is exempt from the first message.

- [ ] **Step 1: Copy the second-try fixtures** (same loop as Task 2, source `../docs/old-runs/second-try-bookstack-lite-app/.arc/`, target `tests/fixtures/bookstack_lite2_design/`).

- [ ] **Step 2: Write the failing tests** in `tests/test_design_names.py`

```python
import unittest
from infrastructure.stages.design.names import element_name, element_role, named_elements
from infrastructure.stages.design.contract import check_artifacts
from design_fixtures import LITE2, artifacts, load

PLACEHOLDER = "Write your page content here..."

def derived_plan(ui):
    """A naming table that lists every fixed-name link and button of the design, no header."""
    naming = {}
    for pid in ui["pages"]:
        for _, role, name in named_elements(ui, pid):
            if role in ("link", "button"):
                naming.setdefault((name, role), []).append(pid)
    return {"pages": {pid: {"layout": False, "requirements": []} for pid in ui["pages"]},
            "layout": {"elements": {}},
            "naming": [{"name": n, "role": r, "pages": p} for (n, r), p in naming.items()]}

class Names(unittest.TestCase):
    def test_roles_and_names(self):
        self.assertEqual(element_role({"type": "link"}), "link")
        self.assertEqual(element_role({"type": "select"}), "combobox")
        self.assertEqual(element_role({"type": "input", "prop": {"input_type": "textarea"}}), "textbox")
        self.assertIsNone(element_role({"type": "input", "prop": {"input_type": "search"}}))
        self.assertIsNone(element_role({"type": "input", "prop": {"input_type": "password"}}))
        self.assertIsNone(element_role({"type": "container", "prop": {"label": "Book list"}}))
        self.assertEqual(element_role({"type": "container", "prop": {"label": "Book list"}}, {"Book list"}), "region")
        self.assertEqual(element_name({"type": "heading", "prop": {"text": "Books"}}), "Books")
        self.assertEqual(element_name({"type": "input", "prop": {"label": "Page content", "placeholder": PLACEHOLDER}}), "Page content")
        self.assertEqual(element_name({"type": "input", "prop": {"placeholder": PLACEHOLDER}}), PLACEHOLDER)
        self.assertIsNone(element_name({"type": "button", "prop": {"label": "{item name}"}}))
        self.assertIsNone(element_name({"type": "button"}))

    def test_first_try_design_passes_with_a_derived_naming_table(self):
        data = artifacts()
        self.assertEqual(check_artifacts(**data, plan=derived_plan(data["ui"])), [])

    def test_second_try_design_reports_the_page_content_label(self):
        data = artifacts(LITE2)
        plan = derived_plan(data["ui"])
        plan["naming"].append({"name": PLACEHOLDER, "role": "textbox", "pages": ["page_form", "page_edit"]})
        problems = check_artifacts(**data, plan=plan)
        for pid in ("page_form", "page_edit"):
            self.assertIn(f"ui_design.pages.{pid}: no textbox named '{PLACEHOLDER}' (naming table)", problems)

    def test_link_missing_from_the_naming_table(self):
        data = artifacts()
        plan = derived_plan(data["ui"])
        plan["naming"] = [entry for entry in plan["naming"] if entry["name"] != "Create New Book"]
        self.assertTrue(any("'Create New Book'" in p and "is not in the naming table" in p
            for p in check_artifacts(**data, plan=plan)))

    def test_header_page_without_header_elements(self):
        data = artifacts()
        plan = derived_plan(data["ui"])
        plan["pages"]["book"]["layout"] = True
        self.assertIn("ui_design.pages.book: page shows the header but has no header elements",
            check_artifacts(**data, plan=plan))

    def test_page_of_a_skipped_leaf_is_exempt_from_missing_names(self):
        data = artifacts(LITE2)
        plan = derived_plan(data["ui"])
        plan["naming"].append({"name": PLACEHOLDER, "role": "textbox", "pages": ["page_form"]})
        plan["pages"]["page_form"]["requirements"] = ["REQ-3.1"]
        problems = check_artifacts(**data, plan=plan, skipped=frozenset({"REQ-3.1"}))
        self.assertFalse(any(PLACEHOLDER in p for p in problems))
```

- [ ] **Step 3: Run to see them fail.** Run: `.venv/bin/python -m unittest discover -s tests -p "test_design_names.py" -v`. Expected: import error for `names`.

- [ ] **Step 4: Implement `names.py` and `check_naming`.** Replace the link/button-only duplicate loop at the end of `check_ui` by the naming-based checks when a plan is given; keep the old loop when `plan is None`, so Task 2's tests stay green.

- [ ] **Step 5: Run** this file, `test_design_contract.py`, then the baseline check. Expected: 6 + 21 pass.

- [ ] **Step 6: Commit** (`feat: element names and naming-table checks`).

---

### Task 4: Requirement groups (spec 5.1)

**Files:**
- Create: `infrastructure/stages/design/groups.py`, `tests/test_design_groups.py`

**Interfaces:**
- Produces: `requirement_groups(tree, max_leaves: int = 8) -> list[dict]`. Each dict is `{"id": str, "part": int, "leaves": [leaf IDs]}`. A group is one child of the root with all leaves below it, in `tree.leaves` order. A root child that is itself a leaf is a group of one. A tree whose root has no children is one group holding the root. A group with more than `max_leaves` leaves becomes consecutive parts of at most `max_leaves` (`part` starts at 1). `id` is the root child's ID for every part.

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from infrastructure.stages.requirements.tree import RequirementTree
from infrastructure.stages.design.groups import requirement_groups
from design_fixtures import lite_tree

def node(rid, children=()):
    return {"id": rid, "name": rid, "description": "", "scenarios": [], "children": list(children)}

class Groups(unittest.TestCase):
    def test_lite_has_three_groups(self):
        self.assertEqual(requirement_groups(lite_tree()), [
            {"id": "REQ-1", "part": 1, "leaves": ["REQ-1.1"]},
            {"id": "REQ-2", "part": 1, "leaves": ["REQ-2.1", "REQ-2.2", "REQ-2.3", "REQ-2.4", "REQ-2.5"]},
            {"id": "REQ-3", "part": 1, "leaves": ["REQ-3.1", "REQ-3.2"]}])

    def test_large_group_is_split_into_parts_of_eight(self):
        tree = RequirementTree(node("ROOT", [node("A", [node(f"A.{i}") for i in range(1, 20)])]))
        groups = requirement_groups(tree)
        self.assertEqual([(g["id"], g["part"], len(g["leaves"])) for g in groups], [("A", 1, 8), ("A", 2, 8), ("A", 3, 3)])
        self.assertEqual([leaf for g in groups for leaf in g["leaves"]], tree.leaves)

    def test_leaf_directly_under_the_root_and_nested_folders(self):
        tree = RequirementTree(node("ROOT", [node("A"), node("B", [node("B.1", [node("B.1.1"), node("B.1.2")])])]))
        self.assertEqual(requirement_groups(tree), [
            {"id": "A", "part": 1, "leaves": ["A"]}, {"id": "B", "part": 1, "leaves": ["B.1.1", "B.1.2"]}])

    def test_single_requirement_tree(self):
        self.assertEqual(requirement_groups(RequirementTree(node("ROOT"))), [{"id": "ROOT", "part": 1, "leaves": ["ROOT"]}])
```

- [ ] **Step 2: Run to see them fail**, **Step 3: implement**, **Step 4: run** (4 pass) and the baseline check, **Step 5: commit** (`feat: requirement groups`).

Run: `.venv/bin/python -m unittest discover -s tests -p "test_design_groups.py" -v`

---

### Task 5: Sliced answers from the real lite design (spec 9)

The fake-model tests in Tasks 6–13 replay answers cut from the first-try design. This task writes the script that cuts them and commits its output.

**Files:**
- Create: `tests/fixtures/slice_lite_answers.py`, `tests/test_design_fixture_answers.py`
- Create by running the script: `tests/fixtures/bookstack_lite_design/answers/{p1,p2,d_REQ-1,d_REQ-2,d_REQ-3,u_REQ-1,u_REQ-2,u_REQ-3,t_REQ-1,t_REQ-2,t_REQ-3}.json` and `tests/fixtures/bookstack_lite_design/expected/{ui_design,frontend_triggers}.json`
- Modify: `tests/design_fixtures.py`

**Interfaces:**
- The script reads the six fixture files and writes, with groups from `requirement_groups`:
  - **Root rename first:** every page root ID becomes `UI-<page ID>` (the ID the header-insertion code in Task 7 uses). Apply the rename to element keys, `parent` fields, the requirement and step lists of the UI design, and `source` and `action[].ui` of every trigger. Write the renamed UI design and triggers to `expected/`.
  - `p1.json`: `{"entities": <schema entities>, "apis": {API ID: {"description", "signature"}}}`
  - `p2.json`: `{"pages": {pid: {"name", "route", "images", "layout": false, "requirements": [leaves that reference an element on the page]}}, "layout": {"elements": {}}, "naming": [...]}` where naming lists every fixed-name link and button per page (the `derived_plan` rule of Task 3).
  - `d_<group>.json`: `{"requirement_fields": {leaf: schema["requirements"][leaf]}, "obligations": {"requirements": {leaf: ...}, "steps": {step: ...}}, "apis": {full record of every API one of the group's leaves uses and no earlier group emitted}, "requirement_apis": {leaf: [...]}}`
  - `u_<group>.json`: `{"elements": {every non-root element, not emitted by an earlier group, of every page one of the group's leaves references}, "pages": {}, "requirement_ui": {leaf: [...]}, "step_ui": {step: [...]}}`
  - `t_<group>.json`: `{"triggers": {every trigger in the group's requirement or step lists, not emitted earlier}, "requirement_triggers": {leaf: [...]}, "step_triggers": {step: [...]}}`
- Adds to `design_fixtures.py`:
  - `answer(name: str) -> dict` (for example `answer("d_REQ-2")`)
  - `REPLAY_ORDER = ["p1", "p2", "d_REQ-1", "d_REQ-2", "d_REQ-3", "u_REQ-1", "u_REQ-2", "u_REQ-3", "t_REQ-1", "t_REQ-2", "t_REQ-3"]`
  - `class ReplayModel`: `ReplayModel(answers: list)`; `generate_json(instructions, request)` returns a deep copy of the next answer and appends `(instructions, request)` to `self.requests`; `self.calls` is `len(self.requests)`; raises `AssertionError("no answer left")` when exhausted.
  - `lite_contexts(tree) -> dict`: `{leaf: {**tree.requirements[leaf], "steps": [tree.steps[s] for s in tree.own_steps[leaf]], "images": {}}}`
  - `lite_images() -> dict`: `{image ID: {"id": ..., "page": ..., "reference": ...}}` for every image declared in the fixture `requirements.json` (seven images, `IMG-BOOK` to `IMG-PAGE`).

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from design_fixtures import REPLAY_ORDER, answer, load, lite_tree

class FixtureAnswers(unittest.TestCase):
    def test_every_answer_exists_and_covers_the_design(self):
        tree, backend, ui, triggers = lite_tree(), load("backend_apis.json"), load("expected/ui_design.json"), load("expected/frontend_triggers.json")
        answers = {name: answer(name) for name in REPLAY_ORDER}
        self.assertEqual(set(answers["p1"]["apis"]), set(backend["apis"]))
        self.assertEqual(set(answers["p2"]["pages"]), set(ui["pages"]))
        emitted_apis = [aid for g in ("REQ-1", "REQ-2", "REQ-3") for aid in answers[f"d_{g}"]["apis"]]
        self.assertEqual(sorted(emitted_apis), sorted(backend["apis"]))           # each API exactly once
        roots = {page["root"] for page in ui["pages"].values()}
        emitted = [uid for g in ("REQ-1", "REQ-2", "REQ-3") for uid in answers[f"u_{g}"]["elements"]]
        self.assertEqual(sorted(emitted), sorted(set(ui["elements"]) - roots))    # each element exactly once
        emitted_triggers = [tid for g in ("REQ-1", "REQ-2", "REQ-3") for tid in answers[f"t_{g}"]["triggers"]]
        self.assertEqual(sorted(emitted_triggers), sorted(triggers["triggers"]))
        self.assertEqual({rid for g in ("REQ-1", "REQ-2", "REQ-3") for rid in answers[f"d_{g}"]["requirement_apis"]}, set(tree.leaves))

    def test_roots_are_renamed(self):
        ui = load("expected/ui_design.json")
        self.assertEqual({pid: page["root"] for pid, page in ui["pages"].items()}, {pid: f"UI-{pid}" for pid in ui["pages"]})
        self.assertNotIn("UI-books-page", ui["elements"])
```

- [ ] **Step 2: Run to see them fail.** Run: `.venv/bin/python -m unittest discover -s tests -p "test_design_fixture_answers.py" -v`
- [ ] **Step 3: Write the script and the helpers; run the script once**

```bash
PYTHONPATH=.:tests .venv/bin/python tests/fixtures/slice_lite_answers.py
ls tests/fixtures/bookstack_lite_design/answers | wc -l   # expected: 11
```

- [ ] **Step 4: Run the tests** (2 pass), also `check_design` on the renamed files as a sanity check:

```bash
PYTHONPATH=.:tests .venv/bin/python -c "
from design_fixtures import artifacts, load
from infrastructure.stages.design.contract import check_artifacts
data = artifacts(); data['ui'] = load('expected/ui_design.json'); data['triggers'] = load('expected/frontend_triggers.json')
print(check_artifacts(**data))"
# expected: []
```

- [ ] **Step 5: Baseline check, commit** (`test: sliced lite answers for fake-model tests`).

---

### Task 6: P1, the data plan (spec 5.2)

**Files:**
- Create: `infrastructure/stages/design/planner.py`, `tests/test_design_planner.py`

**Interfaces:**
- Consumes: `propose_json(model, instructions, request, accept, console, label, max_attempts)` from `infrastructure/shared/agent/proposals.py` (no `context_index`); `check_schema` and `METHODS` from `contract.py`.
- Produces:
  - `PLAN_ATTEMPTS = 3`, `PLAN_OUTPUT_CAP = 32000`
  - `global_rules(tree) -> list[dict]`: `{"id", "name", "description"}` of every non-leaf requirement with a non-empty description, in tree order.
  - `requirement_records(tree, leaves) -> list[dict]`: `{**tree.requirements[leaf], "steps": [tree.steps[s] for s in tree.own_steps[leaf]]}`.
  - `plan_data(tree, model, console) -> dict`: one `propose_json` call, label `"Plan P1 data"`. Request: `{"global_rules": global_rules(tree), "requirements": requirement_records(tree, tree.leaves)}`. Returns `{"entities": {...}, "apis": {API ID: {"description", "signature"}}, "conventions": {...}}` (`conventions` defaults to `{}`).
  - `P1_INSTRUCTIONS` (text below).
- Accept rules for P1 (each failure raises `ValueError` listing every problem, so the repair request names them all):
  - `entities` is a non-empty object and passes the entity and field checks of `check_schema` (types, flags, references, primary key, SQL identifiers) and `implementation_groups`;
  - every API has `description` and `signature` with `name`, a `method` in `METHODS` and a `path` starting with `/api/`;
  - no two APIs share method and path (path parameters compared as equal, as in `check_backend`; the message contains `same method and path`).

`P1_INSTRUCTIONS`, exact text:

```text
Plan the shared data design for the WHOLE application in one answer. You see every
requirement. Later calls fill in details per requirement group and may not rename
what you define here.

Return one JSON object: {"entities": {...}, "apis": {...}, "conventions": {...}}.

entities maps each entity name to {"description": string, "fields": {...}}. Each field has
- description: string.
- type: string, integer, number, boolean, date, datetime, uuid or json.
- nullable, primary_key, unique: booleans.
- references: null or a qualified "Entity.field" string.
- constraints: array of plain-language value rules taken from the requirements.
Use SQL-compatible names. Every entity has a primary key. Define ONE entity per business
concept and reuse it across requirements; never create a second entity or field for the
same idea. Include data that requirements only read, and state that a Given describes as
already existing. Store persistent business data only, never transient form values.
Passwords are stored as hashes. Do not invent features no requirement mentions.

apis maps API IDs ("API-<verb>-<noun>") to {"description": string, "signature":
{"name": TypeScript function name, "method": GET, POST, PUT, PATCH or DELETE,
"path": "/api/..."}}. List every operation the requirements need, including read
operations for reload, direct entry and reopening a form. One operation per method and
path. Do not write request or response shapes here.

conventions is optional: {"stable-id": "one-sentence decision"} for choices several APIs
share, such as how the current user is identified. Omit it when there is none.

global_rules apply to every requirement (for example the clock, the time zone and the
accounts that exist at start).
```

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from unittest.mock import Mock
from infrastructure.stages.design import planner
from design_fixtures import ReplayModel, answer, lite_tree

class DataPlan(unittest.TestCase):
    def test_real_answer_is_accepted_in_one_call(self):
        model = ReplayModel([answer("p1")])
        plan = planner.plan_data(lite_tree(), model, Mock())
        self.assertEqual(model.calls, 1)
        self.assertEqual(set(plan["entities"]), {"Book", "Page"})
        self.assertEqual(plan["apis"]["API-create-book"]["signature"]["method"], "POST")
        self.assertEqual(plan["conventions"], {})
        request = model.requests[0][1]
        self.assertEqual([r["id"] for r in request["requirements"]], lite_tree().leaves)
        self.assertEqual(request["global_rules"][0]["id"], "ROOT")

    def test_duplicate_route_is_repaired_on_the_second_attempt(self):
        bad = answer("p1"); bad["apis"]["API-copy"] = bad["apis"]["API-get-book"]
        model = ReplayModel([bad, answer("p1")])
        planner.plan_data(lite_tree(), model, Mock())
        self.assertEqual(model.calls, 2)
        self.assertIn("same method and path", model.requests[1][1]["correction"]["error"])

    def test_entity_without_primary_key_is_rejected(self):
        bad = answer("p1")
        for field in bad["entities"]["Book"]["fields"].values(): field["primary_key"] = False
        model = ReplayModel([bad, bad, bad])
        with self.assertRaisesRegex(RuntimeError, "exhausted 3 proposals"):
            planner.plan_data(lite_tree(), model, Mock())
        self.assertIn("Book has no primary key", model.requests[1][1]["correction"]["error"])
```

- [ ] **Step 2–5:** run to see them fail (`-p "test_design_planner.py"`), implement, run (3 pass) plus the baseline check, commit (`feat: P1 data plan`).

---

### Task 7: P2, the UI plan, and header insertion (spec 5.2, A4)

**Files:**
- Modify: `infrastructure/stages/design/planner.py`, `tests/test_design_planner.py`

**Interfaces:**
- Produces:
  - `plan_ui(tree, contexts: dict, images: dict, data_plan: dict, model, console) -> dict`: one call, label `"Plan P2 UI"`. Request: `{"global_rules", "requirements": [contexts[leaf] for leaf in tree.leaves], "images": {image ID: {"page": hint, "analysis": ...}}, "apis": {API ID: {"description", "signature"}}}`. Returns the UI plan `{"pages", "layout": {"elements"}, "naming"}`.
  - `layout_element_id(pid: str, lid: str) -> str`: `"UI-" + pid + "-" + lid.removeprefix("UI-")`.
  - `ui_skeleton(ui_plan: dict, tree) -> dict`: a UI design (`pages`, `elements`, `requirements`, `steps`) in which every page has root `UI-<pid>` (`type: "page"`, `parent: None`) and, when `layout` is true, a copy of every header element under that root with ID `layout_element_id(pid, lid)`, parents mapped the same way (a top-level header element gets the page root as parent) and `prop.layout = True`. `pages[pid]` holds `name, route, root, images`. `requirements` and `steps` hold `[]` for every ID in the tree. Finish with `normalize_design`.
  - `P2_INSTRUCTIONS` (text below).
- After acceptance, `plan_ui` adds a naming entry for every header link or button with a fixed name that is not listed yet (pages: all pages with `layout` true).
- Accept rules for P2:
  - every route starts with `/` and is used once; every image ID is in `images`;
  - every leaf requirement is in some page's `requirements`, and those lists hold only leaf IDs;
  - every naming entry has a `role` in `ROLES`, a non-empty `name`, and only known page IDs;
  - no two naming entries share role, name and a page; and no header control shares role and name with a naming entry on a page that shows the header;
  - header elements: `parent` is `None` or another header element ID.

`P2_INSTRUCTIONS`, exact text:

```text
Plan the user interface for the WHOLE application in one answer. Later calls design the
elements of each page and may not change routes, the shared header or names.

Return one JSON object: {"pages": {...}, "layout": {"elements": {...}}, "naming": [...]}.

pages maps PAGE IDs (lower-case letters, digits and underscores) to
{"name", "route", "images", "layout", "requirements"}. route is a URL path starting with
"/"; parameters are written ":name". Use each route once. images lists supplied image IDs;
keep each image's page hint. layout is true when the page shows the shared header.
requirements lists the leaf requirement IDs whose behavior happens on this page. Every
leaf requirement appears on at least one page.

layout.elements is the shared header and navigation, designed once: a map of ELEMENT IDs
("UI-layout-...") to {type, parent, mode, data, prop}, the same format as page elements.
A top-level header element has parent null. Put a control here only when the requirements
say it is available across pages. Return {"elements": {}} when there is no shared header.

naming lists every control the requirement text names:
{"name": exact text, "role": link, button, heading, textbox, combobox, checkbox or region,
 "pages": [PAGE IDs]}.
- Copy names exactly: spelling, case and punctuation.
- A role annotation such as "Save"(role=button) fixes the role. Otherwise choose the role
  the wording implies: something that navigates is a link, something that acts is a button.
- A field the requirement names by its placeholder is listed under that placeholder text.
- A name appears at most once per role on a page. If a header control and a page control
  would share a role and name, keep the header control only.
- Do not list names that are filled in at runtime, such as a record's own title.

Links, buttons and fields come from the requirement text. Reference images decide
arrangement and style only: do not add a control because a screenshot shows one.
```

- [ ] **Step 1: Write the failing tests** (append to `tests/test_design_planner.py`)

```python
HEADER = {"UI-layout-header": {"type": "container", "parent": None, "mode": [], "data": [], "prop": {}},
          "UI-layout-nav-home": {"type": "link", "parent": "UI-layout-header", "mode": ["user_read"], "data": [],
                                 "prop": {"label": "Home", "href": "/"}}}

class UiPlan(unittest.TestCase):
    def plan(self, answers):
        tree = lite_tree()
        model = ReplayModel(answers)
        return planner.plan_ui(tree, lite_contexts(tree), lite_images(), answer("p1"), model, Mock()), model

    def test_real_answer_is_accepted(self):
        plan, model = self.plan([answer("p2")])
        self.assertEqual(model.calls, 1)
        self.assertEqual(plan["pages"]["book"]["route"], "/books/:id")

    def test_header_controls_are_added_to_the_naming_table(self):
        with_header = answer("p2"); with_header["layout"]["elements"] = HEADER
        for page in with_header["pages"].values(): page["layout"] = True
        plan, _ = self.plan([with_header])
        entry = next(e for e in plan["naming"] if e["name"] == "Home")
        self.assertEqual((entry["role"], sorted(entry["pages"])), ("link", sorted(plan["pages"])))

    def test_header_control_that_repeats_a_page_control_is_rejected(self):
        bad = answer("p2"); bad["layout"]["elements"] = {**HEADER, "UI-layout-nav-books": {"type": "link",
            "parent": "UI-layout-header", "mode": [], "data": [], "prop": {"label": "Books", "href": "/books"}}}
        for page in bad["pages"].values(): page["layout"] = True
        plan, model = self.plan([bad, answer("p2")])
        self.assertEqual(model.calls, 2)
        self.assertIn("'Books'", model.requests[1][1]["correction"]["error"])

    def test_leaf_without_a_page_and_duplicate_route_are_rejected(self):
        bad = answer("p2")
        for page in bad["pages"].values(): page["requirements"] = [r for r in page["requirements"] if r != "REQ-3.2"]
        bad["pages"]["copy"] = {**bad["pages"]["home"]}
        _, model = self.plan([bad, answer("p2")])
        error = model.requests[1][1]["correction"]["error"]
        self.assertIn("REQ-3.2", error); self.assertIn("same route", error)

    def test_skeleton_copies_the_header_into_every_header_page(self):
        with_header = answer("p2"); with_header["layout"]["elements"] = HEADER
        with_header["pages"]["home"]["layout"] = True
        design = planner.ui_skeleton(with_header, lite_tree())
        self.assertEqual(design["pages"]["home"]["root"], "UI-home")
        self.assertEqual(design["elements"]["UI-home-layout-header"]["parent"], "UI-home")
        self.assertEqual(design["elements"]["UI-home-layout-nav-home"]["parent"], "UI-home-layout-header")
        self.assertTrue(design["elements"]["UI-home-layout-nav-home"]["prop"]["layout"])
        self.assertNotIn("UI-books-layout-header", design["elements"])           # books has layout false
        self.assertEqual(design["requirements"]["REQ-2.1"], [])
```

Add `lite_contexts` and `lite_images` to the imports. The rejection messages must contain the phrase `same route` for a repeated route and the quoted name (for example `'Books'`) for a repeated control.

- [ ] **Step 2–5:** run to see them fail, implement, run (8 pass in this file) plus the baseline check, commit (`feat: P2 UI plan and header insertion`).

---

### Task 8: Data worker (spec 5.3)

**Files:**
- Create: `infrastructure/stages/design/workers.py`, `tests/test_design_workers.py`

**Interfaces:**
- The plan state is one dict passed between workers. Workers return a new dict and never change the one they receive.
  - `new_state(data_plan: dict, tree) -> dict` with keys:
    - `schema`: `{"entities": data_plan["entities"], "requirements": {}}`
    - `api_plan`: `data_plan["apis"]`
    - `obligations`: `{"requirements": {...}, "steps": {...}}` with `{"read": [], "write": []}` for every non-leaf requirement and its steps
    - `backend`: `{"apis": {}, "requirements": {non-leaf ID: []}}`
    - `conventions`: `{}` (the record format of `merge_conventions`); seed it from `data_plan["conventions"]` by calling `merge_conventions({}, {"conventions": ...}, tree.leaves[0], [])` when that map is not empty
    - `ui_plan`: `None`, `ui`: `None`, `triggers`: `empty_triggers(tree)`
    - `done`: `{"data": [], "ui": [], "triggers": []}` (leaf IDs accepted per worker kind)
    - `skipped`: `[]`
- `data_worker(state, leaves: list[str], tree, model, console) -> dict`: one `propose_json` call, label `"Plan D " + ", ".join(leaves)`, `PLAN_ATTEMPTS` attempts.
  - Request: `{"requirements": requirement_records(tree, leaves), "schema": {"entities": state["schema"]["entities"]}, "api_plan": state["api_plan"], "apis": state["backend"]["apis"], "shared_conventions": {id: record["description"]}}`.
  - Instructions: `GROUP_HEADER + "\n\nRULES FOR READ AND WRITE RECORDS\n" + <INSTRUCTIONS of infrastructure/pipeline/db_obligations.py> + "\n\nRULES FOR APIS\n" + <INSTRUCTIONS of infrastructure/pipeline/backend_apis.py> + "\n\n" + CONVENTION_RULES + "\n\n" + D_OUTPUT`.
- Accept rules for D:
  - `requirement_fields`, `obligations.requirements` and `requirement_apis` have an entry for every leaf of the call; `obligations.steps` for every own step of those leaves (a missing key raises `KeyError`, which `propose_json` turns into a repair request);
  - `check_related_fields(schema, requirement_fields[leaf])`; `normalize_inference` per leaf; `check_symbols` on the records and on every returned API;
  - every returned API has the eight record keys of `contract.API_KEYS`; an API whose ID is in `api_plan` keeps that plan's `method`, `path` and `name`; no two APIs in the merged set share method and path;
  - every ID in `requirement_apis` exists in the merged API set;
  - `validate_design({"apis": merged, "requirements": {leaf: ... for done["data"] + leaves}}, obligations, complete=False, tree=tree)`: every requirement accepted so far stays covered.
  - On acceptance: merge into `schema["requirements"]`, `obligations`, `backend`; call `merge_conventions` once per leaf with that leaf's read and write fields; append the leaves to `done["data"]`.

`GROUP_HEADER` and `D_OUTPUT`, exact text:

```text
This call covers several requirements of one group. The rule texts below were written for
one requirement at a time: apply them to each supplied requirement. Where they describe a
return format, use the OUTPUT FORMAT at the end of these instructions instead.
```

```text
OUTPUT FORMAT
{"requirement_fields": {"REQ-ID": ["Entity.field"]},
 "obligations": {"requirements": {"REQ-ID": {"read": [], "write": []}},
                 "steps": {"STEP-ID": {"read": [], "write": []}}},
 "apis": {"API-ID": {complete API record}},
 "requirement_apis": {"REQ-ID": ["API-ID"]}}
Include every supplied requirement ID and every supplied step ID. The schema is fixed: use
its exact names and do not define entities or fields. api_plan lists the planned
operations: keep each one's method, path and function name. Return a complete record for
every planned API your requirements use that is not yet in apis. Return an existing API
only when your requirements need it changed, and keep earlier requirements covered. Add
an API that is not in api_plan only when no planned one fits.
```

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from unittest.mock import Mock
from infrastructure.stages.design import workers
from design_fixtures import ReplayModel, answer, lite_tree

GROUPS = {"REQ-1": ["REQ-1.1"], "REQ-2": ["REQ-2.1", "REQ-2.2", "REQ-2.3", "REQ-2.4", "REQ-2.5"], "REQ-3": ["REQ-3.1", "REQ-3.2"]}

def data_state(upto=("REQ-1", "REQ-2", "REQ-3")):
    tree = lite_tree()
    state = workers.new_state(answer("p1"), tree)
    for gid in upto:
        state = workers.data_worker(state, GROUPS[gid], tree, ReplayModel([answer(f"d_{gid}")]), Mock())
    return state

class DataWorker(unittest.TestCase):
    def test_real_answers_reproduce_schema_obligations_and_apis(self):
        from design_fixtures import load
        state = data_state()
        self.assertEqual(state["backend"]["apis"], load("backend_apis.json")["apis"])
        self.assertEqual(state["backend"]["requirements"]["REQ-2.3"], ["API-create-book", "API-get-book", "API-list-books"])
        self.assertEqual(state["schema"]["requirements"]["REQ-3.1"], load("db_schema.json")["requirements"]["REQ-3.1"])
        self.assertEqual(state["done"]["data"], lite_tree().leaves)

    def test_the_input_state_is_not_changed(self):
        tree = lite_tree(); before = workers.new_state(answer("p1"), tree)
        workers.data_worker(before, GROUPS["REQ-1"], tree, ReplayModel([answer("d_REQ-1")]), Mock())
        self.assertEqual(before["done"]["data"], [])

    def test_changed_signature_is_sent_back(self):
        tree = lite_tree(); state = data_state(("REQ-1",))
        bad = answer("d_REQ-2"); bad["apis"]["API-create-book"]["signature"]["path"] = "/api/book"
        model = ReplayModel([bad, answer("d_REQ-2")])
        workers.data_worker(state, GROUPS["REQ-2"], tree, model, Mock())
        self.assertEqual(model.calls, 2)
        self.assertIn("API-create-book", model.requests[1][1]["correction"]["error"])

    def test_missing_write_coverage_is_sent_back(self):
        tree = lite_tree(); state = data_state(("REQ-1",))
        bad = answer("d_REQ-2"); bad["apis"]["API-create-book"]["write"] = []
        model = ReplayModel([bad, answer("d_REQ-2")])
        workers.data_worker(state, GROUPS["REQ-2"], tree, model, Mock())
        self.assertEqual(model.calls, 2)

    def test_wrong_shape_answers_are_repaired_not_crashed(self):       # Review Focus 3
        tree = lite_tree(); state = data_state(("REQ-1",))
        missing_key = answer("d_REQ-2"); del missing_key["requirement_apis"]["REQ-2.4"]
        model = ReplayModel([[], missing_key, answer("d_REQ-2")])
        workers.data_worker(state, GROUPS["REQ-2"], tree, model, Mock())
        self.assertEqual(model.calls, 3)

    def test_three_bad_answers_raise(self):
        tree = lite_tree(); state = data_state(("REQ-1",))
        with self.assertRaisesRegex(RuntimeError, "exhausted 3 proposals"):
            workers.data_worker(state, GROUPS["REQ-2"], tree, ReplayModel([[], [], []]), Mock())
```

- [ ] **Step 2–5:** run to see them fail (`-p "test_design_workers.py"`), implement, run (6 pass) plus the baseline check, commit (`feat: data worker`).

---

### Task 9: UI worker (spec 5.3)

**Files:**
- Modify: `infrastructure/stages/design/workers.py`, `tests/test_design_workers.py`

**Interfaces:**
- Consumes: `ui_skeleton` (Task 7), `named_elements` (Task 3), `apply_proposal`, `page_context`, `page_elements` from `infrastructure/stages/frontend/ui/design.py`.
- Produces:
  - `with_ui_plan(state, ui_plan, tree) -> dict`: sets `ui_plan` and `ui = ui_skeleton(ui_plan, tree)`.
  - `ui_worker(state, leaves, tree, contexts, model, console) -> dict`: one call, label `"Plan U " + ", ".join(leaves)`.
  - Request: `{"requirements": [contexts[leaf] ...], "ui_plan": {"pages": ..., "naming": ...}, "pages": {pid: page_context(ui, pid)}}` for the pages whose plan `requirements` include one of the leaves.
  - Instructions: `GROUP_HEADER + "\n\n" + <INSTRUCTIONS of infrastructure/stages/frontend/ui/design.py> + "\n\n" + U_OUTPUT`.
- Accept rules for U:
  - `pages` is absent or `{}` (message: `Pages are fixed by the UI plan; return pages as {}`);
  - `requirement_ui` has a non-empty list for every leaf of the call; `step_ui` has every own step;
  - no returned element ID is an existing header copy or a page root, and no returned element has `prop.layout`;
  - every returned element's parent chain ends at an existing page root, without cycles; every ID in `requirement_ui` and `step_ui` exists after the merge;
  - apply with `apply_proposal` once per leaf (it takes one requirement ID; pass the leaf's own `requirement_ui` list and its own steps);
  - the `check_ui` slice of the contract on the merged design reports no problem that mentions a returned element;
  - naming: on every page, at most one element per role and name for names in the naming table, and every fixed-name link or button is in the naming table for that page; on a page whose plan `requirements` are all in `done["ui"] + leaves`, every naming entry has exactly one element.
  - On acceptance append the leaves to `done["ui"]`.

`U_OUTPUT`, exact text:

```text
OUTPUT FORMAT
{"elements": {"ELEMENT-ID": {type, parent, mode, data, prop}},
 "pages": {},
 "requirement_ui": {"REQ-ID": ["ELEMENT-ID"]},
 "step_ui": {"STEP-ID": ["ELEMENT-ID"]}}
Pages and routes are fixed by ui_plan: return pages as {} and attach every element to a
supplied page root or to an element under it. Elements with prop.layout true are the
shared header: use their IDs in requirement_ui and step_ui when a step uses them, but do
not change, repeat or re-create them. ui_plan.naming lists the names the requirements
fix. An element for a listed control uses exactly that name, once per page: label for
links, buttons, fields and regions; text for headings; placeholder with no label when
the listed name is a placeholder. Every link or button you add must be listed in
ui_plan.naming for its page, unless its name is filled in at runtime. Include every
supplied requirement ID and step ID.
```

- [ ] **Step 1: Write the failing tests** (append)

```python
def ui_state(upto=("REQ-1", "REQ-2", "REQ-3")):
    from design_fixtures import lite_contexts
    tree = lite_tree(); state = workers.with_ui_plan(data_state(), answer("p2"), tree)
    for gid in upto:
        state = workers.ui_worker(state, GROUPS[gid], tree, lite_contexts(tree), ReplayModel([answer(f"u_{gid}")]), Mock())
    return state

class UiWorker(unittest.TestCase):
    def run_bad(self, gid, change, upto):
        from design_fixtures import lite_contexts
        tree = lite_tree(); state = ui_state(upto)
        bad = answer(f"u_{gid}"); change(bad)
        model = ReplayModel([bad, answer(f"u_{gid}")])
        workers.ui_worker(state, GROUPS[gid], tree, lite_contexts(tree), model, Mock())
        return model.requests[1][1]["correction"]["error"]

    def test_real_answers_reproduce_the_design(self):
        from design_fixtures import load
        state = ui_state(); expected = load("expected/ui_design.json")
        self.assertEqual(state["ui"]["elements"], expected["elements"])
        self.assertEqual(state["ui"]["requirements"], expected["requirements"])
        self.assertEqual(state["ui"]["steps"], expected["steps"])

    def test_new_page_is_rejected(self):
        error = self.run_bad("REQ-2", lambda a: a["pages"].update(extra={"name": "X", "route": "/x", "root": "UI-x", "images": []}), ("REQ-1",))
        self.assertIn("Pages are fixed by the UI plan", error)

    def test_second_link_with_a_listed_name_is_rejected(self):
        def change(a):
            a["elements"]["UI-book-extra-books"] = {"type": "link", "parent": "UI-book", "mode": [], "data": [],
                "prop": {"label": "Books", "href": "/books"}}
        self.assertIn("2 links named 'Books'", self.run_bad("REQ-2", change, ("REQ-1",)))

    def test_link_that_is_not_in_the_naming_table_is_rejected(self):
        def change(a):
            a["elements"]["UI-book-settings"] = {"type": "link", "parent": "UI-book", "mode": [], "data": [],
                "prop": {"label": "Settings", "href": "/settings"}}
        self.assertIn("is not in the naming table", self.run_bad("REQ-2", change, ("REQ-1",)))

    def test_missing_listed_control_is_reported_when_the_page_is_complete(self):
        def change(a):
            victim = next(uid for uid, n in a["elements"].items() if n["type"] == "button" and n["prop"].get("label") == "Save Page"
                and not any(other.get("parent") == uid for other in a["elements"].values()))
            del a["elements"][victim]
            for ids in [*a["requirement_ui"].values(), *a["step_ui"].values()]:
                if victim in ids: ids.remove(victim)
        self.assertIn("no button named 'Save Page' (naming table)", self.run_bad("REQ-3", change, ("REQ-1", "REQ-2")))

    def test_requirement_without_ui_is_rejected(self):
        error = self.run_bad("REQ-3", lambda a: a["requirement_ui"].update({"REQ-3.2": []}), ("REQ-1", "REQ-2"))
        self.assertIn("REQ-3.2", error)
```

Note for the "Save Page" test: if the sliced data emits the page-form elements with an earlier group, change the group argument so the removed button is in that answer; the assertion stays the same.

- [ ] **Step 2–5:** run to see them fail, implement, run (12 pass in this file) plus the baseline check, commit (`feat: UI worker with naming checks`).

---

### Task 10: Trigger worker (spec 5.3)

**Files:**
- Modify: `infrastructure/stages/design/workers.py`, `tests/test_design_workers.py`

**Interfaces:**
- Consumes: `apply_decomposition`, `validate_coverage`, `relevant_pages`, `api_ids` from `infrastructure/stages/frontend/triggers/design.py`; `INSTRUCTIONS` from `infrastructure/stages/frontend/triggers/prompts.py`; `normalize_obligations`.
- Produces: `trigger_worker(state, leaves, tree, contexts, model, console) -> dict`: one call, label `"Plan T " + ", ".join(leaves)`.
  - Request: `{"requirements": [contexts[leaf] without "images"], "ui": {pid: page_context(ui, pid)} for the pages relevant to the leaves, "required_obligations": {leaf: ...}, "step_obligations": {step: ...}, "existing_triggers": triggers whose source is on those pages, "backend_apis": the APIs of the leaves plus those of the existing triggers, "shared_conventions": ...}`.
  - Instructions: `GROUP_HEADER + "\n\n" + INSTRUCTIONS + "\n\n" + T_OUTPUT`.
- Accept rules for T:
  - `requirement_triggers` has every leaf, `step_triggers` every own step;
  - apply with `apply_decomposition` once per leaf;
  - every listed trigger ID exists; every trigger's `source` and every `action[].ui` is a UI element; every `action[].api` is an API; `action` is a list of `api` or `ui` actions;
  - `validate_coverage(merged, backend, normalize_obligations(obligations, tree), tree, [leaf for leaf in done["triggers"] + leaves if ui["requirements"][leaf]])`.
  - On acceptance append the leaves to `done["triggers"]`.

`T_OUTPUT`, exact text:

```text
OUTPUT FORMAT
{"triggers": {"TRIGGER-ID": {complete trigger record}},
 "requirement_triggers": {"REQ-ID": ["TRIGGER-ID"]},
 "step_triggers": {"STEP-ID": ["TRIGGER-ID"]}}
Include every supplied requirement ID and step ID; use [] where none is needed.
```

- [ ] **Step 1: Write the failing tests** (append)

```python
def full_state():
    from design_fixtures import lite_contexts
    tree = lite_tree(); state = ui_state()
    for gid in GROUPS:
        state = workers.trigger_worker(state, GROUPS[gid], tree, lite_contexts(tree), ReplayModel([answer(f"t_{gid}")]), Mock())
    return state

class TriggerWorker(unittest.TestCase):
    def test_real_answers_reproduce_the_triggers(self):
        from design_fixtures import load
        expected = load("expected/frontend_triggers.json")
        state = full_state()
        self.assertEqual(state["triggers"]["triggers"], expected["triggers"])
        self.assertEqual(state["triggers"]["requirements"], expected["requirements"])

    def test_unknown_api_and_dangling_source_are_sent_back(self):
        from design_fixtures import lite_contexts
        tree = lite_tree(); state = ui_state()
        state = workers.trigger_worker(state, GROUPS["REQ-1"], tree, lite_contexts(tree), ReplayModel([answer("t_REQ-1")]), Mock())
        bad = answer("t_REQ-2")
        first = next(iter(bad["triggers"].values())); first["source"] = "UI-ghost"
        model = ReplayModel([bad, answer("t_REQ-2")])
        workers.trigger_worker(state, GROUPS["REQ-2"], tree, lite_contexts(tree), model, Mock())
        self.assertIn("UI-ghost", model.requests[1][1]["correction"]["error"])
```

- [ ] **Step 2–5:** run to see them fail, implement, run (14 pass in this file) plus the baseline check, commit (`feat: trigger worker`).

---

### Task 11: Run workers per group, with the per-leaf retry (spec 6, level 1)

**Files:**
- Modify: `infrastructure/stages/design/workers.py`, `tests/test_design_workers.py`

**Interfaces:**
- Produces: `run_workers(worker, state, groups: list[dict], console, **arguments) -> dict`. For each group part, call `worker(state, part["leaves"], **arguments)`. If that raises `RuntimeError` or `ValueError` and the part has more than one leaf, call the worker again once per leaf. A leaf whose own call also raises is appended to `state["skipped"]` (once), with a console line `Plan | skipped <leaf>: <error>`. `KeyboardInterrupt` is never caught. Leaves already in `skipped` are left out of later calls (a part with no leaf left is not called).

- [ ] **Step 1: Write the failing tests** (append)

```python
from infrastructure.stages.design.groups import requirement_groups

class RunWorkers(unittest.TestCase):
    def test_group_failure_falls_back_to_one_leaf_per_call(self):
        calls = []
        def worker(state, leaves, **_):
            calls.append(list(leaves))
            if len(leaves) > 1 or leaves == ["REQ-2.4"]:
                raise RuntimeError("exhausted 3 proposals")
            return {**state, "seen": state.get("seen", []) + leaves}
        state = workers.run_workers(worker, {"skipped": []}, requirement_groups(lite_tree()), Mock())
        self.assertEqual(calls, [["REQ-1.1"], ["REQ-2.1", "REQ-2.2", "REQ-2.3", "REQ-2.4", "REQ-2.5"],
            ["REQ-2.1"], ["REQ-2.2"], ["REQ-2.3"], ["REQ-2.4"], ["REQ-2.5"], ["REQ-3.1", "REQ-3.2"],
            ["REQ-3.1"], ["REQ-3.2"]])
        self.assertEqual(state["skipped"], ["REQ-2.4"])
        self.assertEqual(state["seen"], ["REQ-1.1", "REQ-2.1", "REQ-2.2", "REQ-2.3", "REQ-2.5", "REQ-3.1", "REQ-3.2"])

    def test_skipped_leaves_are_left_out_of_later_workers(self):
        calls = []
        def worker(state, leaves, **_):
            calls.append(list(leaves)); return state
        workers.run_workers(worker, {"skipped": ["REQ-1.1", "REQ-2.2"]}, requirement_groups(lite_tree()), Mock())
        self.assertEqual(calls, [["REQ-2.1", "REQ-2.3", "REQ-2.4", "REQ-2.5"], ["REQ-3.1", "REQ-3.2"]])

    def test_interrupt_is_not_swallowed(self):
        def worker(state, leaves, **_): raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            workers.run_workers(worker, {"skipped": []}, requirement_groups(lite_tree()), Mock())
```

- [ ] **Step 2–5:** run to see them fail, implement, run (17 pass in this file) plus the baseline check, commit (`feat: per-leaf retry for workers`).

---

### Task 12: Assemble, repair safely, check, write (spec 5.1 "A", spec 6)

**Files:**
- Create: `infrastructure/stages/design/assemble.py`, `tests/test_design_assemble.py`

**Interfaces:**
- Consumes: `check_artifacts` (Tasks 2–3), `normalize_design`, `normalize_obligations`, `save_json`.
- Produces:
  - `assemble(state: dict, tree, requirements: dict) -> tuple[dict, list[str]]`: returns `(files, problems)`. `files` maps file names to content: `db_schema.json`, `db_obligations.json`, `backend_apis.json`, `ui_design.json`, `frontend_triggers.json`, `shared_conventions.json`, `ui_plan.json`.
  - `write_design(arc_dir: Path, files: dict) -> None`: `save_json` for each.
  - `problem_leaves(problem: str, tree) -> set[str]`: the leaf IDs named in a problem text, plus the owning leaf of any step ID named in it.
- Safe repairs, in this order (none invents content):
  1. Every leaf in `state["skipped"]` gets empty records: `schema["requirements"][leaf] = []`; obligations `{"read": [], "write": []}` for the leaf and its steps; `backend["requirements"][leaf] = []`; `ui["requirements"][leaf] = []` and `[]` for its steps; the same in triggers.
  2. Every requirement and step ID of the tree that is missing from the UI design or the triggers gets `[]` (`normalize_design`; for triggers merge over `empty_triggers(tree)`).
  3. Trigger IDs in requirement or step lists that are not in `triggers["triggers"]` are dropped.
  4. `db_obligations.json` is saved normalized (`normalize_obligations`).
- Then `check_artifacts(requirements, ..., plan=state["ui_plan"], skipped=frozenset(state["skipped"]))`.
- If problems remain: collect `problem_leaves` over all problems. If that set is not empty and no problem is left without a leaf, add those leaves to `skipped`, repeat repairs 1–3 and the check **once**. Return whatever problems are left.

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from infrastructure.stages.design.assemble import assemble, problem_leaves, write_design
from infrastructure.stages.design.contract import check_design
from design_fixtures import lite_tree, load
from test_design_workers import full_state

class Assemble(unittest.TestCase):
    def test_replayed_state_is_clean_and_matches_the_fixture(self):
        files, problems = assemble(full_state(), lite_tree(), load("requirements.json"))
        self.assertEqual(problems, [])
        self.assertEqual(sorted(files), ["backend_apis.json", "db_obligations.json", "db_schema.json",
            "frontend_triggers.json", "shared_conventions.json", "ui_design.json", "ui_plan.json"])
        self.assertEqual(files["backend_apis.json"]["apis"], load("backend_apis.json")["apis"])
        self.assertEqual(files["ui_design.json"]["elements"], load("expected/ui_design.json")["elements"])

    def test_written_files_pass_check_design(self):
        files, _ = assemble(full_state(), lite_tree(), load("requirements.json"))
        with TemporaryDirectory() as directory:
            arc = Path(directory)
            (arc / "requirements.json").write_text((Path(__file__).parent / "fixtures/bookstack_lite_design/requirements.json").read_text())
            write_design(arc, files)
            self.assertEqual(check_design(arc), [])

    def test_skipped_leaf_gets_empty_records_everywhere(self):
        state = full_state(); state["skipped"] = ["REQ-3.2"]
        files, problems = assemble(state, lite_tree(), load("requirements.json"))
        self.assertEqual(problems, [])
        self.assertEqual(files["backend_apis.json"]["requirements"]["REQ-3.2"], [])
        self.assertEqual(files["ui_design.json"]["requirements"]["REQ-3.2"], [])
        self.assertEqual(files["frontend_triggers.json"]["requirements"]["REQ-3.2"], [])
        self.assertEqual(files["db_obligations.json"]["requirements"]["REQ-3.2"], {"read": [], "write": []})

    def test_missing_keys_and_dangling_trigger_ids_are_repaired(self):
        state = full_state()
        del state["triggers"]["requirements"]["REQ-2.3"]
        state["triggers"]["requirements"]["REQ-2.4"].append("TR-GHOST")
        files, problems = assemble(state, lite_tree(), load("requirements.json"))
        self.assertEqual(problems, [])
        self.assertEqual(files["frontend_triggers.json"]["requirements"]["REQ-2.3"], [])
        self.assertNotIn("TR-GHOST", files["frontend_triggers.json"]["requirements"]["REQ-2.4"])

    def test_problem_tied_to_one_leaf_empties_that_leaf(self):
        state = full_state(); state["backend"]["apis"]["API-create-page"]["write"] = []
        files, problems = assemble(state, lite_tree(), load("requirements.json"))
        self.assertEqual(problems, [])
        self.assertEqual(files["ui_design.json"]["requirements"]["REQ-3.1"], [])
        self.assertNotEqual(files["ui_design.json"]["requirements"]["REQ-2.3"], [])

    def test_problem_without_a_leaf_is_returned(self):
        state = full_state(); state["ui"]["pages"]["home"]["root"] = "UI-ghost"
        _, problems = assemble(state, lite_tree(), load("requirements.json"))
        self.assertTrue(any("root 'UI-ghost' is not an element" in p for p in problems))

    def test_problem_leaves(self):
        tree = lite_tree()
        self.assertEqual(problem_leaves("backend_apis: obligation coverage: failed for REQ-3.1: ...", tree), {"REQ-3.1"})
        self.assertEqual(problem_leaves("frontend_triggers.steps[STEP-REQ-2.3-01-01]: unknown trigger X", tree), {"REQ-2.3"})
        self.assertEqual(problem_leaves("ui_design.pages.home: root 'UI-ghost' is not an element", tree), set())
```

Note: `test_problem_tied_to_one_leaf_empties_that_leaf` assumes only REQ-3.1 needs the write of `API-create-page`. If emptying REQ-3.1 leaves REQ-3.2's page triggers dangling, the second round of repairs 1–3 removes them; the assertion on REQ-2.3 guards against over-emptying.

- [ ] **Step 2–5:** run to see them fail (`-p "test_design_assemble.py"`), implement, run (7 pass) plus the baseline check, commit (`feat: assemble with safe repairs and final contract check`).

---

### Task 13: The stage, the classic fallback and the switch (spec 5.1, 6)

**Files:**
- Create: `infrastructure/pipeline/plan_design.py`, `tests/test_plan_design_stage.py`
- Modify: `infrastructure/compiler.py`, `infrastructure/utils/presentation/stages.py`, `main.py` (no change needed if it only reads `PIPELINE`; verify), `tests/design_fixtures.py`

**Interfaces:**
- Produces, in `plan_design.py`:
  - `run_plan(input_dir: Path, arc_dir: Path, model, console) -> tuple[dict, list[str], dict]`: `(files, problems, counts)`. Loads the tree and contexts with `load_ui_context(arc_dir, input_dir)`, then P1, P2, `run_workers` for D, U and T over `requirement_groups(tree)`, then `assemble`. `counts` is `{"calls": int, "skipped": [leaf IDs]}`; count calls by wrapping the model in a small object whose `generate_json` forwards and increments.
  - `classic_design(input_dir: Path, arc_dir: Path, pause: bool = False) -> list[dict]`: deletes `ui_plan.json` if present, then runs `build_db_schema(arc_dir, pause)`, `infer_db_obligations(arc_dir, pause)`, `design_backend_apis(arc_dir, pause)`, `design_frontend_ui(input_dir, arc_dir, pause)`, `design_frontend_triggers(input_dir, arc_dir, pause)` in that order. An `Exception` from one is recorded as `{"stage": name, "error": str(error)}` and the next still runs. Returns the records.
  - `plan_design(input_dir: Path, arc_dir: Path, pause: bool = False) -> dict`: the stage. Model: `TextModel(name=PLANNER_MODEL, max_output_tokens=PLAN_OUTPUT_CAP, max_size_errors=2)`.
    - Plan complete (`problems == []`): `write_design`, return `{"status": "GREEN", "path": "arcfable", "calls": n, "skipped": []}`; with skipped leaves the status is `"COMPLETED_WITH_FAILURES"` and `"failures"` lists `{"task": leaf, "status": "FAILED", "error": "skipped by the plan stage"}`.
    - Otherwise, including **any** `Exception` raised by `run_plan`: print `Plan stage could not complete; running the classic design stages.` followed by the problems, call `classic_design`, return `{"status": "GREEN" if no classic failure else "COMPLETED_WITH_FAILURES", "path": "classic", "plan_problems": [...], "failures": [...]}`. `KeyboardInterrupt` propagates.
- `plan_design.py` imports `TextModel`, `assemble` and the five classic stage functions by name into its own namespace; the tests patch them there.
- Produces, in `compiler.py`:
  - `CLASSIC_PIPELINE`: today's 11 entries. `PLAN_STAGE = ("02_plan_design", plan_design, "design_plan")`.
  - `ARCFABLE_PIPELINE`: stages 00, 01, `PLAN_STAGE`, 04, 06, 08, 10.
  - `PIPELINE = CLASSIC_PIPELINE + (PLAN_STAGE,)`: every stage name, used by `--stage` and by `main.py`'s help text.
  - `active_pipeline() -> tuple`: `CLASSIC_PIPELINE` when `os.getenv("ARC_DESIGN", "arcfable").strip().lower() == "classic"`, else `ARCFABLE_PIPELINE`.
  - `Compiler.compile(stage=None)` uses `active_pipeline()` for a full run and `PIPELINE` to look up a single stage. `plan_design` is called like the other frontend design stages: `(self.input_dir, self.arc_dir, pause=self.pause)`.
- In `stages.py`: `stage_label("02_plan_design")` returns `"Stage 02 | Plan the whole design"`; every other label is unchanged.
- Adds to `design_fixtures.py`: `make_lite_workspace(directory: Path) -> tuple[Path, Path]`: returns `(input_dir, arc_dir)`; writes the fixture `requirements.json` and an empty `visual_analysis.json` (`{}`) into `arc_dir`, and creates an empty file for every image `reference` path in the requirements under `input_dir`.

- [ ] **Step 1: Write the failing tests**

```python
import os, unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from infrastructure import compiler
from infrastructure.pipeline import plan_design as stage
from infrastructure.stages.design.contract import check_design
from infrastructure.utils.presentation.stages import stage_label
from design_fixtures import REPLAY_ORDER, ReplayModel, answer, make_lite_workspace

CLASSIC = ["build_db_schema", "infer_db_obligations", "design_backend_apis", "design_frontend_ui", "design_frontend_triggers"]

class PlanStage(unittest.TestCase):
    def run_stage(self, model, classic_effect=None):
        with TemporaryDirectory() as directory:
            input_dir, arc = make_lite_workspace(Path(directory))
            order = []
            mocks = {name: Mock(side_effect=lambda *a, _n=name, **k: (order.append(_n), classic_effect and classic_effect(_n))[0]) for name in CLASSIC}
            with patch.object(stage, "TextModel", return_value=model), patch.multiple(stage, **mocks):
                report = stage.plan_design(input_dir, arc)
            return report, order, sorted(p.name for p in arc.iterdir()), check_design(arc) if (arc / "db_schema.json").is_file() else None

    def test_replay_writes_a_clean_design_in_eleven_calls(self):
        model = ReplayModel([answer(name) for name in REPLAY_ORDER])
        report, order, files, problems = self.run_stage(model)
        self.assertEqual((report["status"], report["path"], report["calls"], report["skipped"]), ("GREEN", "arcfable", 11, []))
        self.assertEqual(order, [])
        self.assertEqual(problems, [])
        for name in ("db_schema.json", "db_obligations.json", "backend_apis.json", "ui_design.json",
                     "frontend_triggers.json", "shared_conventions.json", "ui_plan.json"):
            self.assertIn(name, files)

    def test_failed_data_plan_runs_the_five_classic_stages_in_order(self):
        report, order, files, _ = self.run_stage(ReplayModel([{}, {}, {}]))
        self.assertEqual(order, CLASSIC)
        self.assertEqual(report["path"], "classic")
        self.assertTrue(report["plan_problems"])
        self.assertNotIn("ui_plan.json", files)
        self.assertNotIn("db_schema.json", files)        # nothing from the plan was written

    def test_unexpected_exception_also_ends_in_the_classic_stages(self):       # Review Focus 4
        model = ReplayModel([answer(name) for name in REPLAY_ORDER])
        with patch.object(stage, "assemble", side_effect=KeyError("boom")):
            report, order, _, _ = self.run_stage(model)
        self.assertEqual((report["path"], order), ("classic", CLASSIC))

    def test_one_failing_classic_stage_does_not_stop_the_others(self):
        def effect(name):
            if name == "infer_db_obligations": raise RuntimeError("503")
        report, order, _, _ = self.run_stage(ReplayModel([{}, {}, {}]), effect)
        self.assertEqual(order, CLASSIC)
        self.assertEqual(report["status"], "COMPLETED_WITH_FAILURES")
        self.assertEqual(report["failures"], [{"stage": "infer_db_obligations", "error": "503"}])

    def test_skipped_leaf_is_reported(self):
        answers = [answer(name) for name in REPLAY_ORDER]
        t3 = REPLAY_ORDER.index("t_REQ-3")
        # the group call fails 3 times, then REQ-3.1 alone fails 3 times, then REQ-3.2 alone fails 3 times
        report, order, _, problems = self.run_stage(ReplayModel(answers[:t3] + [[]] * 9))
        self.assertEqual((report["status"], report["path"]), ("COMPLETED_WITH_FAILURES", "arcfable"))
        self.assertEqual(sorted(report["skipped"]), ["REQ-3.1", "REQ-3.2"])
        self.assertEqual((order, problems), ([], []))

class Switch(unittest.TestCase):
    def names(self, value):
        env = {} if value is None else {"ARC_DESIGN": value}
        with patch.dict(os.environ, env, clear=False):
            if value is None: os.environ.pop("ARC_DESIGN", None)
            return [name for name, _, _ in compiler.active_pipeline()]

    def test_default_is_arcfable(self):
        expected = ["00_project_initialization", "01_explore_requirement", "02_plan_design", "04_implement_db",
            "06_implement_backend_tdd", "08_implement_ui", "10_implement_frontend_tdd"]
        for value in (None, "", "arcfable", "anything"):
            self.assertEqual(self.names(value), expected)

    def test_classic_ignores_case_and_spaces(self):                              # Review Focus 5
        for value in ("classic", " Classic ", "CLASSIC"):
            self.assertEqual(len(self.names(value)), 11)
            self.assertNotIn("02_plan_design", self.names(value))

    def test_every_stage_can_be_selected_by_name(self):
        names = [name for name, _, _ in compiler.PIPELINE]
        self.assertEqual(len(names), 12)
        self.assertIn("02_plan_design", names); self.assertIn("07_design_ui", names)

    def test_labels(self):
        self.assertEqual(stage_label("02_plan_design"), "Stage 02 | Plan the whole design")
        self.assertEqual(stage_label("02_build_db_schema"), "Stage 02 | Design database schema")
```

- [ ] **Step 2: Run to see them fail.** Run: `.venv/bin/python -m unittest discover -s tests -p "test_plan_design_stage.py" -v`
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** (9 pass), then:

```bash
.venv/bin/python main.py --help | grep -c "02_plan_design"   # expected: 1 or more
```

and the baseline check.

- [ ] **Step 5: Commit** (`feat: plan stage with classic fallback and ARC_DESIGN switch`).

---

### Task 14: Strict name assertions in the stage 08 tests (spec 5.7)

**Files:**
- Modify: `infrastructure/stages/frontend/ui/testing.py`, `infrastructure/stages/frontend/ui/implementation.py`
- Test: `tests/test_ui_strict_names.py`

**Interfaces:**
- Consumes: `named_elements(design, pid, plan)` (Task 3), `visible(design, uid, state)`.
- Produces: `existence_suite(design: dict, pid: str, plan: dict | None = None) -> str`. With `plan=None` the output is byte-for-byte what it is today. With a plan, each display test also contains, after the test-ID lines, one line per named element that is visible in that display state:

```ts
  await expect(page.getByRole("link", { name: "Books", exact: true })).toHaveCount(1);
```

  - The role and the name come from `named_elements`. The name is written with `json.dumps(name, ensure_ascii=False)`.
  - Each `(role, name)` pair is asserted once per display test, even if the design lists it twice.
- In `implement_ui`: load `ui_plan.json` from `arc_dir` when it exists and pass it to `existence_suite`; otherwise pass `None`. This keeps the classic path as it is (spec 6).

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from infrastructure.stages.frontend.ui.design import normalize_design
from infrastructure.stages.frontend.ui.testing import existence_suite
from design_fixtures import answer, lite_tree, load

def design():
    return normalize_design(load("expected/ui_design.json"), lite_tree())

class StrictNames(unittest.TestCase):
    def test_without_a_plan_nothing_changes(self):
        suite = existence_suite(design(), "books")
        self.assertNotIn("getByRole", suite)
        self.assertEqual(suite, existence_suite(design(), "books", None))

    def test_named_controls_get_one_strict_assertion(self):
        suite = existence_suite(design(), "books", answer("p2"))
        self.assertIn('await expect(page.getByRole("link", { name: "Create New Book", exact: true })).toHaveCount(1);', suite)
        self.assertIn('getByRole("heading"', suite)
        self.assertNotIn("{item name}", suite)

    def test_placeholder_named_field_is_looked_up_by_its_placeholder(self):
        suite = existence_suite(design(), "page_form", answer("p2"))
        self.assertIn('getByRole("textbox", { name: "Write your page content here...", exact: true })', suite)

    def test_region_only_when_the_naming_table_lists_it(self):
        plan = answer("p2")
        self.assertNotIn('getByRole("region"', existence_suite(design(), "books", plan))
        plan["naming"].append({"name": "Book list", "role": "region", "pages": ["books"]})
        self.assertIn('getByRole("region", { name: "Book list", exact: true })', existence_suite(design(), "books", plan))

    def test_quotes_and_non_ascii_names_are_valid_typescript_strings(self):       # Review Focus 1
        ui = design()
        ui["elements"]["UI-books-odd"] = {"type": "button", "parent": "UI-books", "mode": [], "data": [],
            "prop": {"label": 'Say "hi" 上海\\'}}
        suite = existence_suite(ui, "books", answer("p2"))
        self.assertIn('{ name: "Say \\"hi\\" 上海\\\\", exact: true }', suite)

    def test_same_name_twice_is_asserted_once_per_display(self):
        ui = design()
        ui["elements"]["UI-books-second"] = {"type": "link", "parent": "UI-books", "mode": [], "data": [],
            "prop": {"label": "Create New Book", "href": "/books/create"}}
        suite = existence_suite(ui, "books", answer("p2"))
        tests = suite.count("test(")
        self.assertEqual(suite.count('{ name: "Create New Book", exact: true }'), tests)
```

- [ ] **Step 2–5:** run to see them fail (`-p "test_ui_strict_names.py"`), implement, run (6 pass) plus the baseline check, commit (`feat: strict role-and-name assertions in stage 08 tests`).

---

### Task 15: One header in code (spec 5.6)

**Files:**
- Modify: `infrastructure/stages/frontend/ui/implementation.py`
- Test: `tests/test_ui_layout_rule.py`

**Interfaces:**
- Produces, in `implementation.py`:
  - `LAYOUT_PATH = "frontend/src/Layout.tsx"`
  - `layout_elements(design: dict, pid: str) -> list[str]`: IDs of the page's elements with `prop.layout` true, in design order.
  - `page_instructions(design: dict) -> str`: `INSTRUCTIONS` when no element in the design has `prop.layout`; otherwise `INSTRUCTIONS + "\n" + LAYOUT_RULE`.
  - `page_references(output: Path, relative_test: str) -> list[str]`: the existing reference list (`frontend/src/ui-runtime.ts`, the page's test file, `frontend/package.json`, `frontend/tsconfig.json`, `frontend/playwright.ui.config.ts`, the application entry points), plus `LAYOUT_PATH` when that file exists in `output`.
  - `implement_ui` uses `page_instructions(design)` and `page_references(...)`, and adds `"layout_elements": layout_elements(design, pid)` to the task context.

`LAYOUT_RULE`, exact text:

```text
SHARED HEADER
task.layout_elements lists this page's shared header elements (prop.layout is true in the
design). They are rendered by ONE layout component in frontend/src/Layout.tsx, which the
application renders once around whichever page is shown. If that file does not exist yet,
create it and wire it into the application. It takes the current page ID and sets
data-testid to each header element's ID for that page. Page components must not render
header elements or their own copy of the header or navigation, and must not add another
link or button with a header control's name.
```

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from infrastructure.stages.design.planner import ui_skeleton
from infrastructure.stages.frontend.ui import implementation
from design_fixtures import answer, lite_tree, load
from test_design_planner import HEADER

class LayoutRule(unittest.TestCase):
    def test_classic_design_keeps_today_s_instructions(self):
        self.assertEqual(implementation.page_instructions(load("expected/ui_design.json")), implementation.INSTRUCTIONS)

    def test_design_with_a_header_gets_the_rule_and_the_element_list(self):
        plan = answer("p2"); plan["layout"]["elements"] = HEADER; plan["pages"]["home"]["layout"] = True
        design = ui_skeleton(plan, lite_tree())
        self.assertIn("ONE layout component in frontend/src/Layout.tsx", implementation.page_instructions(design))
        self.assertEqual(implementation.layout_elements(design, "home"), ["UI-home-layout-header", "UI-home-layout-nav-home"])
        self.assertEqual(implementation.layout_elements(design, "books"), [])

    def test_layout_file_is_a_reference_once_it_exists(self):
        with TemporaryDirectory() as directory:
            output = Path(directory)
            self.assertNotIn(implementation.LAYOUT_PATH, implementation.page_references(output, "frontend/tests/ui/home.spec.ts"))
            (output / "frontend/src").mkdir(parents=True); (output / implementation.LAYOUT_PATH).write_text("export {}")
            references = implementation.page_references(output, "frontend/tests/ui/home.spec.ts")
            self.assertIn(implementation.LAYOUT_PATH, references)
            self.assertIn("frontend/src/ui-runtime.ts", references)
            self.assertIn("frontend/tests/ui/home.spec.ts", references)
```

- [ ] **Step 2–5:** run to see them fail (`-p "test_ui_layout_rule.py"`), implement, run (3 pass) plus the baseline check, commit (`feat: one layout component for the shared header`).

---

### Task 16: Read a graded run (A7)

**Files:**
- Create: `docs/tools/read_graded_run.py` (outside the agent folder; standard library only)

**Interfaces:**
- `python3 docs/tools/read_graded_run.py "<downloaded run folder>"` prints:
  - the length of the grader's test phase, from `.arc/runner-events.jsonl`: the time between the first message containing `Test environment ready` and the first containing `Playwright results parsed`, and that result line;
  - for every table in `backend/data/app.db` (opened read-only): the row count and every row, ordered by `created_at` when the table has that column;
  - when a table has `created_at`: the gap in seconds between consecutive rows created during the test phase.
- It never writes into the run folder.

- [ ] **Step 1: Write the script.**
- [ ] **Step 2: Verify on the two runs we have** (run from the project root)

```bash
python3 docs/tools/read_graded_run.py "docs/old-runs/second-try-bookstack-lite-app" | head -30
# expected, among the lines: "test phase: 113 s", "passed=2, failed=10", "Book: 12 rows",
#   a row "Book 5.1 [811eab91d800439c-w0-REQ-2-1-Show-a-uniquely-identified-item]", "Page: 2 rows"
python3 docs/tools/read_graded_run.py "docs/old-runs/first-try-bookstack-lite-app" | grep -E "test phase|rows"
# expected: "test phase: 34 s", "Book: 18 rows", "Page: 2 rows"
```

- [ ] **Step 3: Add the change-log entry.** No commit (the file is outside the agent repository).

---

### Task 17: Free end-to-end checks

No new code. Each step is a check with a stated result; record the results in `docs/2-arcfable/arcfable-changes.md`.

- [ ] **Step 1: Whole unit suite**

```bash
.venv/bin/python -m unittest discover -s tests 2>&1 | tail -3
# expected: 75 failures and errors, as in the baseline; the total and the passes have grown by the new tests
```

and the baseline check (no output).

- [ ] **Step 2: No pipeline code reads the test fixtures or names a website**

```bash
grep -rnEi "bookstack|design_fixtures|tests/fixtures" infrastructure main.py
# expected: no output
```

- [ ] **Step 3: Both pipelines start without a model**

```bash
S=$(mktemp -d)
.venv/bin/python main.py input --output-dir "$S/a" --stage 00_project_initialization; echo "exit $?"   # expected: exit 0
ARC_DESIGN=classic .venv/bin/python main.py --help | grep -c "07_design_ui"                         # expected: 1 or more
```

- [ ] **Step 4: The strict assertions catch the first-try defect in a real browser.** This uses the first-try app, a copy in a scratch folder, and no model.

```bash
S=$(mktemp -d); A="$PWD"
rsync -a --exclude .git --exclude node_modules --exclude compiler.log "../docs/old-runs/first-try-bookstack-lite-app/" "$S/app/"
cd "$S/app" && npm install --include=dev --no-audit --no-fund >/dev/null && node node_modules/@playwright/test/cli.js install chromium >/dev/null
PYTHONPATH="$A" "$A/.venv/bin/python" - <<'EOF'
import json
from pathlib import Path
from infrastructure.stages.requirements.tree import RequirementTree
from infrastructure.stages.frontend.ui.design import normalize_design
from infrastructure.stages.frontend.ui.testing import existence_suite, test_path
arc = Path(".arc")
ui = normalize_design(json.loads((arc / "ui_design.json").read_text()), RequirementTree(json.loads((arc / "requirements.json").read_text())))
for pid in ui["pages"]:
    Path(test_path(pid)).write_text(existence_suite(ui, pid, {"naming": []}))
EOF
ARC_UI_PORT=4319 node node_modules/@playwright/test/cli.js test --config frontend/playwright.ui.config.ts 2>&1 | tail -40
cd "$A"
```

Expected: the `book` page fails with `getByRole('link', { name: 'Books', exact: true })` resolving to 2 elements (expected count 1). Write down every other failing page and its first failing line in the change log; do not change any check to make them pass.

- [ ] **Step 5: The package is clean**

```bash
python3 scripts/package.py --output ../arcfable-check.zip
unzip -l ../arcfable-check.zip | grep -E " main.py$| requirements.txt$" | wc -l    # expected: 2
unzip -l ../arcfable-check.zip | grep -c "\.env$"                                    # expected: 0
unzip -l ../arcfable-check.zip | grep -c "\.zip$"                                    # expected: 0
rm ../arcfable-check.zip
```

- [ ] **Step 6: Report.** Stop here and report to the user: tasks done, test counts, the result of Step 4, and anything that did not match this plan.

---

## Paid steps: not for the builder without the user's yes

These are spec section 10, steps 4, 6 and 7. Each needs a separate yes from the user, who also supplies the endpoint and key as environment variables. Never read a `.env` file.

1. **Plan stage alone on the lite input (about ¥0.3 plus stage 01's image calls).** Input: `docs/test-inputs/bookstack-lite/requirements`. Run stages `00_project_initialization`, `01_explore_requirement`, `02_plan_design` with `--stage` into a scratch output folder, with `--model-log`. Check: `report["path"] == "arcfable"`, at most 11 plan calls, no answer near 32,000 output tokens, the header on every page of `ui_plan.json`, the content field listed under its placeholder in the naming table, and `check_design` returns `[]`.
2. **One ARC-Bench lite run** of the packaged agent. Afterwards the user downloads the run and `docs/tools/read_graded_run.py` is run on it. Read the result with the table in spec section 9.
3. **One local run on `input/`** and its tests in `input/tests/`.

## Self-review notes

- Spec coverage: 5.1 → Tasks 4, 13; 5.2 → Tasks 6, 7; 5.3 → Tasks 8–10; 5.4 → Tasks 1, 6, 13; 5.5 → Tasks 2, 3; 5.6 → Task 15; 5.7 → Task 14; 5.9 → Task 1; 6 → Tasks 11–13; A4 → Tasks 3, 7, 9; A7 → Task 16; spec 9's free checks → Tasks 3, 5, 12, 13, 17. Spec 5.8 (dependency order) and A8 are deferred and have no task.
- One refinement against the first approved wording, now also in the spec (5.2, 5.3): P1 does not assign an owning group to an API, and a data worker may replace an API an earlier group filled in if every earlier requirement stays covered.
- Region lookups are asserted only for names the naming table lists with role `region` (Tasks 3, 14); spec 5.7 lists the other six roles.
