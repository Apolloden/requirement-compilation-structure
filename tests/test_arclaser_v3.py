"""ArcLaser v3: the changes found in the graded ArcLaser v2 run of 2026-11-15 (docs/8-arclaser-v3/README.md)."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from arcflash import config
from arcflash.check import CheckReport
from arcflash.harness import TestResult
from arcflash.pipeline import run
from arcflash.repair import repair_loop
from arcflash.workspace import Workspace
from tests.fakes import FakeLLM
from tests.golden import golden_files, golden_plan
from tests.support import FIXTURES
from tests.test_pipeline import golden_llm, report, tools

NOTES = FIXTURES / "specs" / "notes"
MAIN = "frontend/src/pages/m1.jsx"


def grouped_report(groups: int, passed: int = 1) -> CheckReport:
    """`passed` passing tests and one failing test per failure group, each group with its own error."""
    tests = [TestResult(f"SCN-p{i} ok", "scenarios-1.spec.ts", "passed") for i in range(passed)]
    tests += [TestResult(f"SCN-f{g} t", "scenarios-1.spec.ts", "failed", error=f"Error: group {g}",
                         url="http://127.0.0.1:1/notes") for g in range(groups)]
    return CheckReport(static_issues=[], built=True, booted=True, scenarios=tests,
                       smoke=[TestResult("smoke /", "smoke.spec.ts", "passed")], browser_checked=True)


def edit(search, replace):
    return f"=== EDIT: {MAIN} ===\n<<<<<<< SEARCH\n{search}\n=======\n{replace}\n>>>>>>> REPLACE\n=== END EDIT ===\n"


class Rounds:
    """A budget that allows a fixed number of `allows` answers, then refuses (the time limit)."""
    def __init__(self, n): self.n = n
    def allows(self, kind):
        self.n -= 1
        return self.n >= 0


class FinalRepairs(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.ws = Workspace(self.tmp / "out"); self.ws.init(NOTES, [])
        self.ws.reset_to_template(); self.ws.write(golden_files())

    def test_final_repairs_are_not_stopped_by_rounds_without_gain(self):
        # ArcLaser v2 graded Ctrip: attempt 2 stopped after three rounds without gain at 107 of 180 min, 35 failure
        # groups left, most never aimed at. The final repairs go on until the budget ends.
        other = edit("      <p>A small public notebook.</p>", "      <p>Other.</p>")
        fixed = edit("      <p>A small public notebook.</p>", "      <p>Fixed.</p>")
        llm = FakeLLM({"repair:": [other] * 5 + [fixed]})
        queue = [grouped_report(2)] * 5 + [grouped_report(0, passed=3)]
        best, snap = repair_loop(self.ws, "CTX", golden_plan(), llm, grouped_report(2), lambda: queue.pop(0),
                                 Rounds(100), "a1c", final=True)
        self.assertGreater(5, config.MAX_ROUNDS_WITHOUT_GAIN)
        self.assertEqual(snap.name, "a1c-r6"); self.assertTrue(best.all_green())

    def test_final_repairs_end_with_the_budget(self):
        other = edit("      <p>A small public notebook.</p>", "      <p>Other.</p>")
        llm = FakeLLM({"repair:": [other] * 10})
        repair_loop(self.ws, "CTX", golden_plan(), llm, grouped_report(2), lambda: grouped_report(2), Rounds(4), "a1c",
                    final=True)
        self.assertEqual(len(llm.calls), 4)

    def test_attempt_repairs_still_stop_after_rounds_without_gain(self):
        # Within an attempt the stop decides whether to restart (BookStack 15/35 → restart → 35/35).
        other = edit("      <p>A small public notebook.</p>", "      <p>Other.</p>")
        llm = FakeLLM({"repair:": [other] * 10})
        repair_loop(self.ws, "CTX", golden_plan(), llm, grouped_report(2), lambda: grouped_report(2), Rounds(100), "a1")
        self.assertEqual(len(llm.calls), config.MAX_ROUNDS_WITHOUT_GAIN)

    def test_the_rotation_starts_again_when_every_group_was_tried(self):
        # Five groups, three per round: round 1 aims at groups 0-2, round 2 at 3-4, round 3 starts again at 0-2 and
        # round 4 at 3-4. Without the restart of the rotation, every round after the second aimed at groups 0-2.
        self.assertEqual(config.FOCUS_GROUPS, 3)
        other = edit("      <p>A small public notebook.</p>", "      <p>Other.</p>")
        llm = FakeLLM({"repair:": [other] * 4})
        repair_loop(self.ws, "CTX", golden_plan(), llm, grouped_report(5), lambda: grouped_report(5), Rounds(4), "a1c",
                    final=True)
        first_group = [c["user"].split("GROUP 1 ", 1)[1].split("\n", 1)[0] for c in llm.calls]
        self.assertEqual([("group 0" in g, "group 3" in g) for g in first_group],
                         [(True, False), (False, True), (True, False), (False, True)])


class RepairsAfterTheLastAttempt(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.out = self.tmp / "out"

    def test_after_a_restart_the_best_version_is_repaired_further(self):
        # ArcLaser v2 graded Ctrip: attempt 1 75/152, restart, attempt 2 86/152 after three rounds without gain, shipped
        # at 107 min. The rest of the time now goes to the best version (here attempt 2's).
        line = golden_files()[MAIN].splitlines()[0]
        fix = f"=== EDIT: {MAIN} ===\n<<<<<<< SEARCH\n{line}\n=======\n{line}\n// resumed\n>>>>>>> REPLACE\n=== END EDIT ===\n"
        llm = golden_llm(attempts=2, repairs=0)
        llm.script["repair:"] = ["no blocks"] * (2 * config.MAX_ROUNDS_WITHOUT_GAIN) + [fix]
        reports = [report(passed=1, total=4), report(passed=2, total=4), report(passed=4, total=4)]
        with contextlib.redirect_stdout(io.StringIO()):
            result = run(NOTES, self.out, llm=llm, tools=tools(reports=reports))
        self.assertEqual([a["attempt"] for a in result["attempts"]], [1, 2, "2c"])
        self.assertEqual(result["attempts"][-1]["resumed_from"], "a2-r0")
        self.assertEqual(result["shipped"]["source"], "a2c-r1")
        self.assertIn("// resumed", (self.out / MAIN).read_text())


if __name__ == "__main__":
    unittest.main()
