"""The full local check of the whole app: static → syntax → build → start → page check → scenario tests."""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field

from arcflash import config, proc
from arcflash.check_static import static_issues as find_static_issues
from arcflash.harness import TestResult, run_playwright, run_playwright_targeted, trim_aria, write_smoke_targets
from arcflash.proc import free_port
from arcflash.workspace import Workspace

SERVER_LOG_LINES = 40
LOG_LINES = 60
ERROR_LINES = 15
ARIA_CHARS = config.ARIA_CHARS
LOCATOR_LINE = re.compile(r"^\s*(?:- )?(?:waiting for |Locator: )")
TEST_SCOPE_NOTE = ("TEST SCOPE: one match is in the shared layout and one in the page. If the requirement acts inside a named "
                   "form or region, scope the test's lookup to it; if not, the grader looks in the whole page, so the page "
                   "must not show the layout's control with the same name (hide it on this page).")
MATCH_LINE = re.compile(r"^\s*\d+\) .* aka (.*)$")
TEST_CODE_LINES = 20
TITLES_PER_GROUP = 10


# The per-test record names of the helpers: uniqueName "<name> [<16 hex>-w<n>-<title>]", uniqueId "<base>_<10 hex>w<n>",
# uniqueSlug "<base>-<8 hex>-w<n>"
UNIQUE_NAME = re.compile(r"\s*\[[0-9a-f]{16}-w\d+-[^\]]*\]")
UNIQUE_ID = re.compile(r"_[0-9a-f]{10}w\d+")
UNIQUE_SLUG = re.compile(r"-[0-9a-f]{8}-w\d+")
# Email addresses in a locator are each test's own account (ArcZenith Stack Overflow lane: the signed-in profile button,
# named with each account's email, failed in 10 tests spread over 7 groups of at most 3; merged, it is the top group, 7).
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _per_test(text: str) -> str:
    return EMAIL.sub("<email>", UNIQUE_SLUG.sub("-…", UNIQUE_ID.sub("_…", UNIQUE_NAME.sub(" […]", text))))


def _group_key(error: str) -> tuple[str, str]:
    """First error line plus the element it was about: Playwright's first line alone is often generic. Per-test record
    names are cut out, so one cause is one group (ArcLaser v2 12306: the booking step's failure was split into seven
    groups by the passenger names in its locator, the biggest of 8 tests, and the rounds aimed at others)."""
    lines = [l.strip() for l in error.splitlines() if l.strip()]
    first = lines[0] if lines else ""
    locator = next((l for l in lines if LOCATOR_LINE.match(l)), "").removeprefix("- ")
    return _per_test(first), _per_test(locator)


def _group_line(key: tuple[str, str]) -> str:
    return " | ".join(part for part in key if part)


def _plural(n: int) -> str:
    return f"{n} test" + ("" if n == 1 else "s")


def _layout_versus_page(error: str, layout_areas) -> bool:
    """A strict-mode failure whose matches lie one in the shared layout (banner, a navigation landmark, a named layout
    area) and one outside it: the test may look in the wrong place (Task 6)."""
    if "strict mode violation" not in error:
        return False
    marks = [f"getByLabel('{name}')" for name in layout_areas] + [f"name: '{name}'" for name in layout_areas]
    places = set()
    for line in error.splitlines():
        m = MATCH_LINE.match(line)
        if m:
            aka = m.group(1)
            places.add(aka.startswith(("getByRole('banner')", "getByRole('navigation'")) or any(aka.startswith(mark) or
                       aka.startswith(f"getByRole('region', {{ {mark}") for mark in marks))
    return places == {True, False}


def _test_code(test: TestResult, test_files: dict[str, str]) -> str:
    """TEST_CODE_LINES numbered lines of the test file around the failing line the error's stack names."""
    source = test_files.get(test.file)
    found = re.search(rf"{re.escape(test.file)}:(\d+)", test.error) if source else None
    if not found:
        return ""
    lines = source.splitlines()
    line = int(found.group(1))
    start = max(1, line - TEST_CODE_LINES // 2 + 1)
    end = min(len(lines), start + TEST_CODE_LINES - 1)
    numbered = "\n".join(f"{n:4d} | {lines[n - 1]}" for n in range(start, end + 1))
    return f"Test code ({test.file}, lines {start} to {end}):\n{numbered}"


def _shown(groups: list[list[TestResult]], skip) -> list[list[TestResult]]:
    fresh = [g for g in groups if _group_key(g[0].error) not in skip]
    return (fresh or groups)[:config.FOCUS_GROUPS]


def _group_severity(group: list[TestResult]) -> tuple[int, int]:
    """Primary sort: number of failing tests; tie-breaker: groups with uncaught JS page_errors or 5xx API errors
    first (root-cause crashes unblock dependent chains)."""
    has_crash = any(t.page_errors or any(" -> 5" in a for a in t.api_errors) for t in group)
    return (len(group), int(has_crash))


@dataclass
class CheckReport:
    static_issues: list[str]
    built: bool
    build_log: str = ""
    booted: bool = False
    boot_log: str = ""
    server_log: str = ""
    logic_log: str = ""
    smoke: list[TestResult] = field(default_factory=list)
    scenarios: list[TestResult] = field(default_factory=list)
    load_errors: list[str] = field(default_factory=list)
    browser_checked: bool = False
    seconds: float = 0.0

    @property
    def scenario_passed(self) -> int:
        return sum(t.status == "passed" for t in self.scenarios)

    @property
    def scenario_total(self) -> int:
        return len(self.scenarios)

    @property
    def smoke_passed(self) -> int:
        return sum(t.status == "passed" for t in self.smoke)

    def rank(self) -> tuple:
        return (int(self.built), int(self.booted), self.scenario_passed, self.smoke_passed, -len(self.static_issues))

    def all_green(self) -> bool:
        return (self.built and self.booted and not self.static_issues and not self.load_errors
                and not self.logic_log
                and all(t.status == "passed" for t in self.smoke + self.scenarios))

    def failure_groups(self) -> list[list[TestResult]]:
        """Failing scenario tests grouped by first error line and element, largest group first (stable; crash/5xx tie-break)."""
        groups: dict[tuple[str, str], list[TestResult]] = {}
        for t in self.scenarios:
            if t.status != "passed":
                groups.setdefault(_group_key(t.error), []).append(t)
        return sorted(groups.values(), key=_group_severity, reverse=True)

    def shown_groups(self, skip=frozenset()) -> list[list[TestResult]]:
        """The FOCUS_GROUPS biggest groups whose key is not in `skip` (groups a round already tried without gain);
        when every group was tried, the biggest ones again."""
        return _shown(self.failure_groups(), skip)

    def shown_keys(self, skip=frozenset()) -> set[tuple[str, str]]:
        return {_group_key(g[0].error) for g in self.shown_groups(skip)}

    def focus_tests(self, skip=frozenset()) -> list[TestResult]:
        """The failing tests of the groups a repair round aims at."""
        return [t for group in self.shown_groups(skip) for t in group]

    def _scenario_section(self, test_files: dict[str, str], layout_areas=(), skip=frozenset()) -> str:
        groups = self.failure_groups()
        shown = _shown(groups, skip)
        rest = [g for g in groups if all(g is not s for s in shown)]
        head = f"SCENARIO TESTS: {self.scenario_passed} of {self.scenario_total} passed."
        if groups:
            head += f" {len(groups)} failure group{'' if len(groups) == 1 else 's'}, largest first; fix the groups shown in full."
        lines = [head]
        if self.load_errors:
            lines.append("Test files that could not load:")
            lines += [f"- {e}" for e in self.load_errors]
        for n, tests in enumerate(shown, 1):
            t = tests[0]
            lines.append(f"GROUP {n} ({_plural(len(tests))}): {_group_line(_group_key(t.error))}")
            lines.append(f"FAILED: {t.title} ({t.file})")
            if t.error:
                lines.append("\n".join(t.error.splitlines()[:ERROR_LINES]))
            if t.page_errors:
                lines.append("Page JS errors:\n" + "\n".join(f"  - {e}" for e in t.page_errors))
            if t.console_errors:
                lines.append("Console errors:\n" + "\n".join(f"  - {e}" for e in t.console_errors))
            if t.api_errors:
                lines.append("Failed API calls during test:\n" + "\n".join(f"  - {e}" for e in t.api_errors))
            if t.url:
                lines.append(f"URL at failure: {t.url}")
            if t.aria:
                lines.append("Page at failure (ARIA snapshot):\n" + trim_aria(t.aria, ARIA_CHARS))
            code = _test_code(t, test_files)
            if code:
                lines.append(code)
            if _layout_versus_page(t.error, layout_areas):
                lines.append(TEST_SCOPE_NOTE)
            if len(tests) > 1:
                others = [o.title for o in tests[1:]]
                more = f" (and {len(others) - TITLES_PER_GROUP} more)" if len(others) > TITLES_PER_GROUP else ""
                lines.append("Same first error in: " + ", ".join(others[:TITLES_PER_GROUP]) + more)
        if rest:
            lines.append("OTHER FAILURE GROUPS (one line each):")
            lines += [f"- ({_plural(len(g))}) {_group_line(_group_key(g[0].error))}"
                      + (" [an earlier fix did not help; left for later]" if _group_key(g[0].error) in skip else "") for g in rest]
        return "\n".join(lines)

    def to_prompt(self, max_chars: int = config.REPORT_CHARS, test_files: dict[str, str] | None = None,
                  layout_areas=(), skip=frozenset()) -> str:
        """The problem text of Appendix B.4, most important first, cut at max_chars. `test_files` (file name → source)
        adds the lines around each shown group's failing test line; `layout_areas` are the layout's named areas."""
        sections = []
        if not self.built:
            sections.append("BUILD FAILED (npm run build). Last lines:\n" + proc.tail(self.build_log, LOG_LINES))
        elif not self.booted:
            sections.append("THE SERVER DID NOT START. Last lines of its log:\n" + proc.tail(self.boot_log, LOG_LINES))
        if self.logic_log.strip():
            sections.append("DOMAIN LOGIC UNIT TESTS FAILED (node --test backend/logic.test.js):\n"
                            + proc.tail(self.logic_log, LOG_LINES))
        if self.static_issues:
            sections.append("STATIC CHECK:\n" + "\n".join(f"- {issue}" for issue in self.static_issues))
        failed_smoke = [t for t in self.smoke if t.status != "passed"]
        if failed_smoke:
            sections.append("PAGE CHECK (each planned page opened directly):\n" + "\n".join(
                f"- {t.title}: " + "\n  ".join(t.error.splitlines()[:3]) for t in failed_smoke))
        if self.browser_checked and (self.scenarios or self.load_errors):
            sections.append(self._scenario_section(test_files or {}, layout_areas, skip))
        if self.server_log.strip():
            sections.append(f"SERVER LOG (last {SERVER_LOG_LINES} lines):\n" + proc.tail(self.server_log, SERVER_LOG_LINES))
        text = "\n\n".join(sections)
        if len(text) > max_chars:
            note = f"(report cut at {max_chars} characters)"
            text = text[:max_chars - len(note) - 1] + "\n" + note
        return text

    def to_json(self) -> dict:
        data = asdict(self)
        data.update(scenario_passed=self.scenario_passed, scenario_total=self.scenario_total,
                    smoke_passed=self.smoke_passed, smoke_total=len(self.smoke), rank=list(self.rank()))
        return data


def run_logic_tests(ws: Workspace) -> str:
    """Run pure domain-logic unit tests (`node --test backend/logic.test.js`) when present; empty string when green."""
    test_file = ws.out / "backend" / "logic.test.js"
    if not test_file.is_file():
        return ""
    res = proc.run(["node", "--test", "backend/logic.test.js"], ws.out, timeout=60)
    return "" if res.returncode == 0 else proc.tail(res.output, 60)


def _preflight(ws: Workspace, plan: dict) -> tuple[list[str], str, bool, str]:
    """Static checks, backend syntax checks, optional domain logic unit tests, and frontend Vite build."""
    issues = find_static_issues(ws.read_generated(), plan)
    for rel in ("backend/logic.js", "backend/app.js"):
        if (ws.out / rel).is_file():
            syntax = proc.run(["node", "--check", rel], ws.out, timeout=60)
            if syntax.returncode != 0:
                issues.append(f"{rel} has a syntax error:\n" + proc.tail(syntax.output, 20))
    logic_log = run_logic_tests(ws)
    build = proc.run([proc.npm(), "run", "build"], ws.out, timeout=config.BUILD_TIMEOUT_SECONDS)
    if build.returncode != 0:
        return issues, logic_log, False, proc.tail(build.output, 60)
    return issues, logic_log, True, ""


def _boot_and_run(ws: Workspace, plan: dict, *, harness_ok: bool,
                  targeted_files: list[str] | None = None,
                  targeted_titles: list[str] | None = None) -> CheckReport:
    started = time.monotonic()
    issues, logic_log, built, build_log = _preflight(ws, plan)
    report = CheckReport(static_issues=issues, built=built, build_log=build_log, logic_log=logic_log)
    if not built:
        report.seconds = time.monotonic() - started
        return report

    ws.check_dir.mkdir(parents=True, exist_ok=True)
    database = ws.check_dir / "test.db"
    for suffix in ("", "-wal", "-shm"):
        database.with_name(database.name + suffix).unlink(missing_ok=True)
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    log_path = ws.check_dir / "server.log"
    server = proc.start(["node", "backend/server.js"], ws.out, log_path=log_path,
                        env=proc.local_env({"PORT": str(port), "DATABASE_URL": str(database)}))
    try:
        report.booted = proc.wait_for_http(base + "/api/health", config.BOOT_TIMEOUT_SECONDS, server)
        if not report.booted:
            report.boot_log = proc.tail(log_path.read_text(encoding="utf-8", errors="replace"), 60)
        elif harness_ok:
            smoke_file = write_smoke_targets(ws.harness, plan)
            if targeted_files is not None or targeted_titles is not None:
                results, report.load_errors, _ = run_playwright_targeted(
                    ws.harness, base, smoke_file, files=targeted_files or [], titles=targeted_titles or [],
                    timeout=config.TARGETED_CHECK_TIMEOUT_SECONDS)
            else:
                results, report.load_errors, _ = run_playwright(
                    ws.harness, base, smoke_file, timeout=config.BROWSER_RUN_TIMEOUT_SECONDS)
            report.smoke = [t for t in results if t.file == "smoke.spec.ts"]
            report.scenarios = [t for t in results if t.file != "smoke.spec.ts"]
            report.browser_checked = True
    finally:
        proc.stop(server)
    report.server_log = proc.tail(log_path.read_text(encoding="utf-8", errors="replace"), SERVER_LOG_LINES)
    report.seconds = time.monotonic() - started
    return report


def run_check(ws: Workspace, plan: dict, *, harness_ok: bool) -> CheckReport:
    return _boot_and_run(ws, plan, harness_ok=harness_ok)


def run_targeted_check(ws: Workspace, plan: dict, *, harness_ok: bool,
                       files: list[str], titles: list[str]) -> CheckReport:
    """Fast inner-loop check running only the targeted failing scenario files/titles."""
    return _boot_and_run(ws, plan, harness_ok=harness_ok, targeted_files=files, targeted_titles=titles)
