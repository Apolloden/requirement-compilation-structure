"""ArcNeon unit tests: routing profiles, rich runtime telemetry, targeted inner loop, Spec-to-Test Critic,
Anti-Gaming Guard, RepairJournal, two-stage escalation, modular domain logic, and React Rules-of-Hooks checks."""
import base64
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from arcflash import config
from arcflash.blocks import parse_file_blocks
from arcflash.check import CheckReport, _group_key, run_logic_tests
from arcflash.check_static import hook_order_issues, route_serves, static_issues
from arcflash.generate import audit_tests, generate_app, static_test_issues
from arcflash.harness import TestResult, parse_report, run_playwright_targeted, trim_aria, write_smoke_targets
from arcflash.llm import LLM, Completion, Usage
from arcflash.plan import make_plan
from arcflash.proc import ProcResult
from arcflash.repair import RepairJournal, fix_logic_tests, repair_loop, validate_test_edits
from arcflash.spec import load_spec
from arcflash.workspace import Workspace
from tests.fakes import FakeClient, FakeLLM, as_blocks, stream_chunks
from tests.golden import golden_files, golden_plan
from tests.support import AGENT_ROOT, FIXTURES

NOTES = FIXTURES / "specs" / "notes"
MAIN = "frontend/src/pages/m1.jsx"


def _edit(path, search, replace):
    return f"=== EDIT: {path} ===\n<<<<<<< SEARCH\n{search}\n=======\n{replace}\n>>>>>>> REPLACE\n=== END EDIT ===\n"


class BudgetAll:
    def allows(self, kind):
        return True


class ArcNeonTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    # ---- Component 1: ArcNeon identity, routing profiles, per-model pricing, cut fallback, unclosed blocks --------

    def test_routing_profiles_and_per_model_pricing(self):
        self.assertEqual(config.DEFAULT_PROFILE, "pro_hybrid")
        with mock.patch.dict(os.environ, {"ARCNEON_PROFILE": "flash_hybrid_think"}):
            self.assertEqual(config.active_profile(), "flash_hybrid_think")
            self.assertEqual(config.route_for("plan"), (config.MODEL, False))
            self.assertEqual(config.route_for("backend"), (config.MODEL, False))
            self.assertEqual(config.route_for("test_audit"), (config.MODEL, False))
            self.assertEqual(config.route_for("repair_fast"), (config.MODEL, False))
            self.assertEqual(config.route_for("repair_deep"), (config.MODEL, True))

        with mock.patch.dict(os.environ, {"ARCNEON_PROFILE": "pro_hybrid"}):
            self.assertEqual(config.route_for("plan"), (config.PRO_MODEL, False))
            self.assertEqual(config.route_for("repair_deep"), (config.PRO_MODEL, True))
            self.assertEqual(config.route_for("backend"), (config.MODEL, False))
            self.assertEqual(config.route_for("test_audit"), (config.MODEL, False))

        with mock.patch.dict(os.environ, {"ARCNEON_PROFILE": "unknown_profile"}):
            self.assertEqual(config.active_profile(), config.DEFAULT_PROFILE)

        u = Usage()
        u.add("backend", Completion("a", "stop", input_tokens=1_000_000, cached_tokens=0, output_tokens=100_000, model=config.MODEL))
        u.add("plan", Completion("b", "stop", input_tokens=1_000_000, cached_tokens=0, output_tokens=100_000, model=config.PRO_MODEL))
        totals = u.totals()
        # flash: 1.0 + 0.4 = 1.4; pro: 4.6 + 1.84 = 6.44; total list = 7.84
        self.assertAlmostEqual(totals["list_cny"], 7.84, places=4)
        self.assertEqual(set(totals["by_model"]), {config.MODEL, config.PRO_MODEL})

    def test_llm_thinking_enabled_and_mid_reasoning_cut_fallback(self):
        reasoning_only_cut = [
            SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None, reasoning_content="thinking hard..."),
                                                     finish_reason=None)], usage=None)
        ]
        client = FakeClient([reasoning_only_cut, stream_chunks("final answer")])
        llm = LLM(client=client, sleep=lambda s: None)
        c = llm.complete_long("plan", "SYS", "USER", max_tokens=100, model=config.MODEL, thinking=True)
        self.assertEqual(c.text, "final answer")
        self.assertEqual(client.requests[0]["extra_body"], {"thinking": {"type": "enabled"}})
        self.assertEqual(client.requests[1]["extra_body"], {"thinking": {"type": "disabled"}})
        self.assertEqual([r["purpose"] for r in llm.usage.records()], ["plan", "plan+nothink"])

        # Also recover when thinking hits max_tokens ('length') with zero visible content
        reasoning_only_len = [
            SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="", reasoning_content="long chain"),
                                                     finish_reason="length")], usage=None)
        ]
        client2 = FakeClient([reasoning_only_len, stream_chunks("recovered edit")])
        llm2 = LLM(client=client2, sleep=lambda s: None)
        c2 = llm2.complete_long("repair:a1.4", "SYS", "USER", max_tokens=8000, model=config.MODEL, thinking=True, continue_cut=False)
        self.assertEqual(c2.text, "recovered edit")
        self.assertEqual([r["purpose"] for r in llm2.usage.records()], ["repair:a1.4", "repair:a1.4+nothink"])

    def test_unclosed_final_file_block_recovered_when_allowed(self):
        raw = "=== FILE: backend/app.js ===\nexport function registerApi() {}\n"
        self.assertEqual(parse_file_blocks(raw), {})
        recovered = parse_file_blocks(raw, allow_unclosed=True)
        self.assertEqual(recovered, {"backend/app.js": "export function registerApi() {}\n"})

    # ---- Component 2: Rich browser/network telemetry, smart ARIA truncation, targeted runs, smoke_route -----------

    def test_parse_report_and_prompt_include_rich_runtime_telemetry(self):
        ctx = {
            "url": "http://127.0.0.1:3000/alice/repo/pulls/new",
            "aria": "TOP_HEADER\n" + ("gridcell " * 700) + "\nBOTTOM_DIALOG",
            "pageErrors": ["TypeError: Cannot read properties of undefined (at m1.jsx:42)"],
            "consoleErrors": ["Failed to load resource: 500"],
            "apiErrors": ["POST /api/repos/alice/repo/pulls -> 400: {\"error\":\"head branch required\"}"],
        }
        report_json = {
            "suites": [{
                "title": "scenarios-1.spec.ts",
                "file": "scenarios-1.spec.ts",
                "specs": [{
                    "title": "SCN-1 Create PR",
                    "file": "scenarios-1.spec.ts",
                    "tests": [{
                        "results": [{
                            "status": "failed",
                            "errors": [{"message": "TimeoutError: waiting for status"}],
                            "attachments": [{
                                "name": "failure-context",
                                "body": base64.b64encode(json.dumps(ctx).encode()).decode(),
                            }],
                        }],
                    }],
                }],
            }],
            "errors": [],
        }
        results, load_errors = parse_report(report_json)
        self.assertEqual(load_errors, [])
        res = results[0]
        self.assertEqual(res.page_errors, ctx["pageErrors"])
        self.assertEqual(res.console_errors, ctx["consoleErrors"])
        self.assertEqual(res.api_errors, ctx["apiErrors"])
        self.assertIn("TOP_HEADER", res.aria)
        self.assertIn("BOTTOM_DIALOG", res.aria)
        self.assertIn("... (middle truncated) ...", res.aria)

        prompt = CheckReport(static_issues=[], built=True, booted=True, scenarios=results, browser_checked=True).to_prompt()
        self.assertIn("Page JS errors:", prompt)
        self.assertIn("TypeError: Cannot read properties of undefined", prompt)
        self.assertIn("Console errors:", prompt)
        self.assertIn("Failed API calls during test:", prompt)
        self.assertIn('POST /api/repos/alice/repo/pulls -> 400: {"error":"head branch required"}', prompt)

    def test_group_key_normalizes_unique_slug_and_prioritizes_crashes_on_ties(self):
        a = "TimeoutError\n  - waiting for getByRole('link', { name: 'my-repo-a1b2c3d4-w0', exact: true })"
        b = "TimeoutError\n  - waiting for getByRole('link', { name: 'my-repo-9f8e7d6c-w2', exact: true })"
        self.assertEqual(_group_key(a), _group_key(b))
        # Equal group sizes: crash/5xx group sorts ahead of plain timeout group
        plain = TestResult("SCN-1 t", "scenarios-1.spec.ts", "failed", error="TimeoutError: plain")
        crash = TestResult("SCN-2 t", "scenarios-1.spec.ts", "failed", error="TimeoutError: crash",
                           page_errors=["ReferenceError: boom"])
        groups = CheckReport(static_issues=[], built=True, booted=True, scenarios=[plain, crash],
                             browser_checked=True).failure_groups()
        self.assertEqual(groups[0][0].title, "SCN-2 t")

    def test_smoke_targets_include_dynamic_page_smoke_route(self):
        plan = golden_plan()
        plan["pages"].append({
            "id": "repo_view", "route": "/:owner/:repo", "smoke_route": "/alice/demo",
            "title": "Repo", "layout": True, "module": "m1", "reqs": [], "controls": [{"role": "tab", "name": "Code"}],
        })
        targets = json.loads(write_smoke_targets(self.tmp, plan).read_text())
        self.assertIn("/alice/demo", [t["route"] for t in targets])

    def test_run_playwright_targeted_filters_files_and_titles(self):
        harness = self.tmp / "harness"
        (harness / "tests").mkdir(parents=True)
        captured = []

        def fake_run(args, cwd, timeout, env=None):
            captured.append(args)
            (harness / "results.json").write_text(json.dumps({"suites": [], "errors": []}))
            return ProcResult(0, "", 0.1)

        with mock.patch("arcflash.harness.proc.run", side_effect=fake_run):
            run_playwright_targeted(harness, "http://127.0.0.1:9", harness / "smoke.json",
                                    files=["scenarios-2.spec.ts"], titles=["SCN-1 Open sheet"], timeout=30)
        args = captured[0]
        self.assertIn("-g", args)
        self.assertIn(r"^(?:SCN\-1\ Open\ sheet)$", args)
        self.assertIn(r"scenarios\-2\.spec\.ts$", args)

    def test_helpers_ts_exports_interactive_roles_and_unique_slug(self):
        helpers = (AGENT_ROOT / "arcflash" / "template" / "harness" / "tests" / "helpers.ts").read_text(encoding="utf-8")
        for symbol in ("export const grid ", "export const gridcell ", "export const cell ", "export const columnheader ",
                       "export const rowheader ", "export const table ", "export const toolbar ", "export const tree ",
                       "export const treeitem ", "export function uniqueSlug(", "pageErrors", "consoleErrors", "apiErrors"):
            self.assertIn(symbol, helpers)

    # ---- Component 3: Static test quality validator, Spec-to-Test Critic, Anti-Gaming Guard ----------------------

    def test_static_test_issues_detects_missing_scenario_reload_and_forbidden_calls(self):
        spec_yaml = """id: ROOT
name: SheetApp
description:
  text: Spreadsheet app.
children:
- id: REQ-1
  name: Formula recalc
  description:
    text: Recalculates formulas.
  scenarios:
  - id: SCN-1
    name: Persist formula
    steps:
    - id: S1
      Given: Open sheet.
      When: Enter =SUM(A1:A2) and reload the page.
      Then: Value persists after reload.
  - id: SCN-2
    name: Delete sheet
    steps:
    - id: S2
      Given: Two sheets.
      When: Click Delete.
      Then: Sheet removed.
  children: []
"""
        (self.tmp / "requirements.yaml").write_text(spec_yaml, encoding="utf-8")
        spec = load_spec(self.tmp)
        bad_test = (
            'test("SCN-1 Persist formula", async ({ page }) => {\n'
            '  await page.waitForTimeout(500);\n'
            '  await page.locator(".cell-a1").click();\n'
            '});\n'
        )
        issues = static_test_issues(spec, {"tests/scenarios-1.spec.ts": bad_test})
        joined = "\n".join(issues)
        self.assertIn("missing test for scenario SCN-2", joined)
        self.assertIn("waitForTimeout", joined)
        self.assertIn("CSS/XPath .locator", joined)
        self.assertIn("no expect(...) assertions", joined)
        self.assertIn("never calls page.reload()", joined)

    def test_audit_tests_applies_valid_fix_and_blocks_weakening_edit(self):
        spec = load_spec(NOTES)
        orig = golden_files()["tests/scenarios-1.spec.ts"]
        fix = _edit("tests/scenarios-1.spec.ts",
                    'test("SCN-REQ-1.1-01 List a created note", async ({ page }) => {',
                    '// audited\ntest("SCN-REQ-1.1-01 List a created note", async ({ page }) => {')
        llm_ok = FakeLLM({"test_audit:": [fix]})
        updated, problems = audit_tests(spec, {"tests/scenarios-1.spec.ts": orig}, llm_ok)
        self.assertIn("// audited", updated["tests/scenarios-1.spec.ts"])
        self.assertEqual(problems, [])

        # Weakening edit that drops an assertion is rejected
        first_expect = next(line for line in orig.splitlines() if "expect(" in line)
        weaken = _edit("tests/scenarios-1.spec.ts", first_expect, "// dropped assertion")
        llm_bad = FakeLLM({"test_audit:": [weaken]})
        kept, _ = audit_tests(spec, {"tests/scenarios-1.spec.ts": orig}, llm_bad)
        self.assertEqual(kept["tests/scenarios-1.spec.ts"], orig)

    def test_anti_gaming_guard_rejects_weakened_test_but_keeps_app_edits(self):
        old_files = {
            "frontend/src/pages/m1.jsx": "export function PageHome() { return <h1>Old</h1>; }\n",
            "tests/scenarios-1.spec.ts": 'test("SCN-1", async ({ page }) => {\n  await expect(page).toHaveURL("/");\n});\n',
        }
        new_files = {
            "frontend/src/pages/m1.jsx": "export function PageHome() { return <h1>New</h1>; }\n",
            "tests/scenarios-1.spec.ts": 'test("SCN-1", async ({ page }) => {\n  // weakened\n});\n',
        }
        sanitized, rejected = validate_test_edits(old_files, new_files)
        self.assertEqual(sanitized["frontend/src/pages/m1.jsx"], new_files["frontend/src/pages/m1.jsx"])
        self.assertEqual(sanitized["tests/scenarios-1.spec.ts"], old_files["tests/scenarios-1.spec.ts"])
        self.assertTrue(rejected and "reduced expect(...) assertion count" in rejected[0])

    # ---- Component 4: React Rules-of-Hooks check, wildcard routes, modular domain_logic + logic unit tests --------

    def test_hook_order_issues_catches_hook_after_early_return_without_false_positives(self):
        buggy = (
            "import { useMemo } from 'react';\n"
            "export function PagePassengers() {\n"
            "  const { ready } = useApp();\n"
            "  if (!ready) return null;\n"
            "  const rows = useMemo(() => [], []);\n"
            "  return <div>{rows.length}</div>;\n"
            "}\n"
        )
        issues = hook_order_issues({"frontend/src/pages/m4.jsx": buggy})
        self.assertEqual(len(issues), 1)
        self.assertIn("useMemo()", issues[0])
        self.assertIn("PagePassengers", issues[0])

        clean = (
            "import { useState, useEffect } from 'react';\n"
            "export function PageClean() {\n"
            "  const [x, setX] = useState(0);\n"
            "  const onSave = () => {\n"
            "    if (!x) return;\n"
            "    setX(1);\n"
            "  };\n"
            "  useEffect(() => { return () => {}; }, []);\n"
            "  if (!x) return null;\n"
            "  return <button onClick={onSave}>Save</button>;\n"
            "}\n"
        )
        self.assertEqual(hook_order_issues({"frontend/src/pages/m1.jsx": clean}), [])

    def test_wildcard_api_route_serving_and_domain_logic_generation(self):
        self.assertTrue(route_serves("/api/repos/:p/:p/blob/*", "/api/repos/alice/app/blob/main/src/index.js"))
        self.assertFalse(route_serves("/api/repos/:p/:p/blob/*", "/api/repos/alice/app/tree/main"))

        spec = load_spec(NOTES)
        plan = golden_plan()
        plan["domain_logic"] = ["Formula evaluator"]
        files = golden_files()
        logic_js = "export function evalFormula(expr) { return expr === '=1+1' ? 2 : 0; }\n"
        logic_test = (
            'import test from "node:test";\nimport assert from "node:assert/strict";\n'
            'import { evalFormula } from "./logic.js";\n'
            'test("adds", () => { assert.equal(evalFormula("=1+1"), 2); });\n'
        )
        llm = FakeLLM({
            "logic": [as_blocks({"backend/logic.js": logic_js, "backend/logic.test.js": logic_test})],
            "backend": [as_blocks({"backend/app.js": files["backend/app.js"]})],
            "frontend:shell": [as_blocks({k: files[k] for k in ("frontend/src/shared.jsx", "frontend/src/App.jsx")})],
            "frontend:m1": [as_blocks({MAIN: files[MAIN]})],
        })
        generated, problems = generate_app(spec, "", plan, llm, temperature=0.2)
        self.assertEqual(problems, [])
        self.assertIn("backend/logic.js", generated)
        self.assertIn("backend/logic.test.js", generated)
        backend_call = next(c for c in llm.calls if c["purpose"] == "backend")
        self.assertIn("DOMAIN LOGIC MODULE", backend_call["user"])

        # Real `node --test backend/logic.test.js` runs in milliseconds!
        ws = Workspace(self.tmp / "out")
        ws.init(NOTES, [])
        ws.replace_app(generated)
        self.assertEqual(run_logic_tests(ws), "")

        # Break logic.js and verify fix_logic_tests repairs it via node --test
        ws.write({"backend/logic.js": "export function evalFormula(expr) { return 99; }\n"})
        self.assertNotEqual(run_logic_tests(ws), "")
        fixer = FakeLLM({"quick_fix:logic": [_edit("backend/logic.js",
                                                   "export function evalFormula(expr) { return 99; }",
                                                   "export function evalFormula(expr) { return expr === '=1+1' ? 2 : 0; }")]})
        self.assertEqual(fix_logic_tests(ws, fixer, "a1"), "")
        self.assertEqual(run_logic_tests(ws), "")

    # ---- Component 5: RepairJournal, fast targeted inner loop short-circuit, two-stage escalation ----------------

    def test_targeted_inner_loop_short_circuits_full_check_and_escalates_with_journal(self):
        ws = Workspace(self.tmp / "out")
        ws.init(NOTES, [])
        ws.reset_to_template()
        ws.write(golden_files())
        spec = load_spec(NOTES)

        # Build a report with 15 scenarios (>= TARGETED_CHECK_MIN_SCENARIOS) so targeted check activates
        scenarios = [
            TestResult(f"SCN-REQ-1.1-01 fail {i}", "scenarios-1.spec.ts", "failed",
                       error="TimeoutError: waiting for button Save", url="http://127.0.0.1:1/notes",
                       api_errors=["POST /api/notes -> 500: boom"])
            if i < 5 else TestResult(f"SCN-ok-{i}", "scenarios-1.spec.ts", "passed")
            for i in range(15)
        ]
        first = CheckReport(static_issues=[], built=True, booted=True, scenarios=scenarios,
                            smoke=[TestResult("smoke /", "smoke.spec.ts", "passed")], browser_checked=True)
        targeted_fail = CheckReport(static_issues=[], built=True, booted=True, scenarios=[scenarios[0]], browser_checked=True)
        targeted_pass = CheckReport(static_issues=[], built=True, booted=True,
                                    scenarios=[TestResult("SCN-REQ-1.1-01 fail 0", "scenarios-1.spec.ts", "passed")],
                                    browser_checked=True)
        all_pass = CheckReport(static_issues=[], built=True, booted=True,
                               scenarios=[TestResult(f"SCN-{i}", "scenarios-1.spec.ts", "passed") for i in range(15)],
                               smoke=[TestResult("smoke /", "smoke.spec.ts", "passed")], browser_checked=True)

        full_calls = []
        targeted_calls = [targeted_fail, targeted_pass]

        def full_check():
            full_calls.append(1)
            return all_pass

        def target_check(files, titles):
            return targeted_calls.pop(0)

        e1 = _edit(MAIN, "      <p>A small public notebook.</p>", "      <p>Attempt 1.</p>")
        e2 = _edit(MAIN, "      <p>A small public notebook.</p>", "      <p>Attempt 2 fixed.</p>")
        llm = FakeLLM({"repair:": [e1, e2]})
        stats = {}
        with mock.patch.dict(os.environ, {"ARCNEON_PROFILE": "flash_hybrid_think"}):
            best, snap = repair_loop(ws, "CTX", golden_plan(), llm, first, full_check, BudgetAll(), "a1",
                                     spec=spec, targeted_check=target_check, stats=stats)

        # Round 1 failed targeted check -> skipped full check (saved=1); Round 2 escalated to repair_deep (thinking=True)
        # with RepairJournal + exact requirement block, passed targeted check, then passed full check!
        self.assertEqual(stats["targeted_checks_saved"], 1)
        self.assertEqual(len(full_calls), 1)
        self.assertTrue(best.all_green())
        self.assertEqual(snap.name, "a1-r2")
        self.assertFalse(llm.calls[0]["thinking"])
        self.assertTrue(llm.calls[1]["thinking"])
        self.assertIn("REPAIR JOURNAL", llm.calls[1]["user"])
        self.assertIn("targeted_failed", llm.calls[1]["user"])
        self.assertIn("EXACT REQUIREMENT SCENARIOS", llm.calls[1]["user"])


if __name__ == "__main__":
    unittest.main()
