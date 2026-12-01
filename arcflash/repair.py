"""Repair rounds: hypothesis memory, anti-gaming test guard, fast targeted verification, and escalated root-cause fixes."""
from __future__ import annotations

import re
from contextlib import nullcontext
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from arcflash import config
from arcflash.blocks import RepeatGuard, apply_edits, parse_edits, render_files
from arcflash.check import CheckReport, _group_key, _group_line, run_logic_tests
from arcflash.harness import load_errors_of, unloadable_files
from arcflash.llm import LLMError
from arcflash.prompting import fill, load_prompt
from arcflash.workspace import Workspace

SHELL = ("backend/app.js", "backend/logic.js", "frontend/src/shared.jsx", "frontend/src/App.jsx", "frontend/src/lib/logic.js")
WORSE_NOTE = "- Your previous fix made the results worse and was undone. Try a different fix.\n"
TEST_DEF = re.compile(r"\btest\s*\(")
FORBIDDEN_TEST_EDIT = re.compile(r"\b(?:test\.(?:skip|only)|waitForTimeout)\s*\(")


def _route_pattern(route: str) -> re.Pattern:
    parts = []
    for s in route.split("/"):
        if s == "*":
            parts.append(".*")
        elif s.startswith(":"):
            parts.append("[^/]+")
        else:
            parts.append(re.escape(s))
    return re.compile("/".join(parts).rstrip("/") + "/?")


def _modules_for_paths(plan: dict, paths: list[str]) -> set[str]:
    owners = set()
    for page in plan.get("pages", []):
        if not isinstance(page, dict) or not isinstance(page.get("route"), str):
            continue
        pattern = _route_pattern(page["route"])
        if any(pattern.fullmatch(path) for path in paths):
            owners.add(f"frontend/src/pages/{page.get('module')}.jsx")
    return owners


LOG_PLACE = re.compile(r"((?:frontend/)?src/[\w/.-]+\.jsx?|backend/(?:app|logic)\.js):(\d+)")
PAGE_NAMED = re.compile(r"\(page ([a-z][a-z0-9_]*)\)")


def _named_modules(app: dict[str, str], plan: dict, report: CheckReport) -> set[str]:
    """Page modules a build error or static issue names, by file name or by "(page <id>)"."""
    # a name the code never shows is often a value from the database: it does not pull its module into every round
    named = report.build_log + "\n" + "\n".join(i for i in report.static_issues if "does not appear in the frontend code" not in i)
    keys = {k for k in app if k.startswith("frontend/src/pages/") and k.split("/")[-1] in named}
    pages = set(PAGE_NAMED.findall(named))
    keys |= {f"frontend/src/pages/{p.get('module')}.jsx" for p in plan.get("pages", [])
             if isinstance(p, dict) and p.get("id") in pages}
    return keys & set(app)


def repair_files(files: dict[str, str], plan: dict, report: CheckReport, skip=frozenset()) -> dict[str, str]:
    """The files a round needs. A running app: the shell, the page modules the FOCUS_GROUPS biggest failure groups ran
    on, modules named in static issues, and the groups' test files (Task 4). An app that does not build or start: every
    app file when they fit, otherwise the shell and the named modules."""
    app = {k: v for k, v in files.items() if not k.startswith("tests/")}
    named_tests = {k for k in files if k.startswith("tests/") and any(i.startswith(k + " ") for i in report.static_issues)}
    if not report.booted:
        if sum(len(v) for v in app.values()) <= config.REPAIR_CONTEXT_CHARS:
            keys = set(app) | named_tests
        else:
            keys = set(SHELL) | _named_modules(app, plan, report) | named_tests
        return {k: files[k] for k in files if k in keys}
    focus = report.focus_tests(skip)
    tests = ({f"tests/{t.file}" for t in focus} & set(files)) | named_tests
    paths = [urlparse(t.url).path or "/" for t in focus if t.url]
    paths += [t.title.removeprefix("smoke ") for t in report.smoke if t.status != "passed"]
    modules = (_modules_for_paths(plan, paths) | _named_modules(app, plan, report)) & set(app)
    if not modules and sum(len(v) for v in app.values()) <= config.REPAIR_CONTEXT_CHARS:
        modules = {k for k in app if k.startswith("frontend/src/pages/")}   # no URL to go by: every module that fits
    keys = set(SHELL) | modules | tests
    if report.logic_log and "backend/logic.test.js" in files:
        keys.add("backend/logic.test.js")
    return {k: files[k] for k in files if k in keys}


def _layout_areas(plan: dict) -> list[str]:
    layout = plan.get("layout") if isinstance(plan.get("layout"), dict) else {}
    return [str(c["name"]) for c in layout.get("controls", []) if isinstance(c, dict) and c.get("name")
            and c.get("role") in ("navigation", "region", "banner", "complementary")]


def validate_test_edits(old_files: dict[str, str], new_files: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """Anti-Gaming Guard: reject any repair edit to tests/scenarios-*.spec.ts that drops test cases, drops assertions,
    or introduces test.skip / test.only / waitForTimeout. Keeps valid app edits in the same round."""
    sanitized = dict(new_files)
    rejected: list[str] = []
    for key, old_src in old_files.items():
        if not key.startswith("tests/"):
            continue
        new_src = new_files.get(key)
        if new_src is None or new_src == old_src:
            continue
        reasons = []
        if len(TEST_DEF.findall(new_src)) < len(TEST_DEF.findall(old_src)):
            reasons.append("removed a test(...) block")
        if new_src.count("expect(") < old_src.count("expect("):
            reasons.append("reduced expect(...) assertion count")
        if FORBIDDEN_TEST_EDIT.search(new_src) and not FORBIDDEN_TEST_EDIT.search(old_src):
            reasons.append("introduced test.skip, test.only, or waitForTimeout")
        if reasons:
            sanitized[key] = old_src
            rejected.append(f"{key}: rejected weakening test edit ({', '.join(reasons)}); fix the application instead")
    return sanitized, rejected


class RepairJournal:
    """Rolling hypothesis memory across repair rounds so the agent never repeats failed fixes blindly."""

    def __init__(self, limit: int = config.REPAIR_JOURNAL_LIMIT) -> None:
        self.limit = limit
        self.entries: list[str] = []

    def record(self, round_num: int, aimed: set[tuple[str, str]], tier: str,
               changed: list[str], outcome: str, detail: str = "") -> None:
        target = "; ".join(_group_line(k) for k in list(aimed)[:2]) if aimed else "build/boot/static"
        files = ", ".join(changed) if changed else "none"
        entry = f"- Round {round_num} [{tier}] target=({target[:120]}) edited=[{files}] -> {outcome}"
        if detail:
            entry += f": {detail[:200]}"
        self.entries.append(entry)

    def render(self) -> str:
        if not self.entries:
            return ""
        shown = self.entries[-self.limit:]
        return ("\nREPAIR JOURNAL (earlier attempts — do NOT repeat failed approaches):\n"
                + "\n".join(shown) + "\n")


def _target_spec_block(spec, focus_tests, max_chars: int = 6000) -> str:
    """Extract the exact requirement & scenario clauses for the failing tests so deep repairs never miss a detail."""
    if spec is None or not focus_tests:
        return ""
    by_sid = {sc.id: sc for sc in getattr(spec, "scenarios", [])}
    seen_sids: list[str] = []
    for t in focus_tests:
        sid = t.title.split()[0] if t.title.split() else ""
        if sid in by_sid and sid not in seen_sids:
            seen_sids.append(sid)
        if len(seen_sids) >= 4:
            break
    if not seen_sids:
        return ""
    blocks = []
    seen_reqs: set[str] = set()
    for sid in seen_sids:
        sc = by_sid[sid]
        req = spec.requirements.get(sc.requirement)
        if req and req.id not in seen_reqs:
            seen_reqs.add(req.id)
            blocks.append(f"{req.id}: {req.name}\n{req.text}" if req.text else f"{req.id}: {req.name}")
        lines = [f"Scenario {sc.id}: {sc.name}"]
        for st in sc.steps:
            lines += [f"  Step {st.id}: Given: {st.given} | When: {st.when} | Then: {st.then}"]
        blocks.append("\n".join(lines))
    text = "\nEXACT REQUIREMENT SCENARIOS FOR FOCUSED FAILURES:\n" + "\n\n".join(blocks) + "\n"
    return text[:max_chars] + ("\n...(truncated)\n" if len(text) > max_chars else "")


def quick_fix_task(files: dict[str, str], report: CheckReport) -> str | None:
    """For an app that does not build (or builds but does not start): the log tail and the lines around each place it
    names (file:line). None when the log names no generated file; the round is then a normal one (Task 5)."""
    if report.built and report.booted:
        return None
    what, log = ("build", report.build_log) if not report.built else ("start", report.boot_log)
    places = []
    for m in LOG_PLACE.finditer(log):
        path = m.group(1) if m.group(1).startswith(("frontend/", "backend/")) else "frontend/" + m.group(1)
        if path in files and (path, int(m.group(2))) not in places:
            places.append((path, int(m.group(2))))
        if what == "start" and places:
            break   # the first place in a start log is where the server threw
    if not places:
        return None
    n = config.QUICK_FIX_LOG_LINES
    code = []
    for path, line in places:
        lines = files[path].splitlines()
        start, end = max(1, line - n), min(len(lines), line + n)
        code.append(f"=== {path}, lines {start} to {end} ===\n"
                    + "".join(f"{k:4d} | {lines[k - 1]}\n" for k in range(start, end + 1)))
    return fill(load_prompt("quick_fix"), what="the application does not build." if what == "build"
                else "the application builds but the server does not start.",
                log=proc_tail(log, n), code="\n".join(code).rstrip("\n"))


def proc_tail(text: str, lines: int) -> str:
    return "\n".join(text.rstrip("\n").splitlines()[-lines:])


def shows_pages(report: CheckReport) -> bool:
    """The server started and at least one page rendered (a frontend that crashes at render fails every smoke test)."""
    return report.booted and not (report.smoke and report.smoke_passed == 0)


def _meta(label: str, report: CheckReport) -> dict:
    return {"label": label, "rank": list(report.rank()), "built": report.built, "booted": report.booted,
            "scenarios_passed": report.scenario_passed, "scenarios_total": report.scenario_total,
            "smoke_passed": report.smoke_passed, "smoke_total": len(report.smoke),
            "static_issues": len(report.static_issues), "all_green": report.all_green(), "report": report.to_json()}


def _apply(llm, purpose: str, system: str, context: str, files: dict[str, str], answer: str) -> dict[str, str]:
    """Apply the answer's edits; edits that fail get one follow-up call with the current content of their files."""
    new, problems = apply_edits(files, parse_edits(answer))
    if not problems:
        return new
    targets = list(dict.fromkeys(p.split(": ", 1)[0] for p in problems))
    task = fill(load_prompt("edit_fix"), problems="\n".join(f"- {p}" for p in problems),
                files=render_files({k: new[k] for k in targets if k in new}))
    model, thinking = config.route_for("quick_fix")
    fix = llm.complete_long(f"{purpose}.fix", system, context + "\n\n" + task, max_tokens=config.MAX_TOKENS["repair"],
                            stop_when=RepeatGuard(), continue_cut=False, model=model, thinking=thinking)
    new, _ = apply_edits(new, parse_edits(fix.text))
    return new


LOAD_PLACE = re.compile(r"\((\d+):\d+\)|:(\d+):\d+\b")


def fix_unloadable_tests(ws: Workspace, llm, load_errors: list[str], label: str) -> dict[str, str]:
    """A generated test file that does not load gets small fix calls (the quick-fix prompt, 2k tokens) with
    Playwright's error and the lines it names, until it loads, at most TEST_FIX_TRIES per file. Returns the files it
    changed. A file that still does not load stays left out of the checks (run_playwright skips it). ArcLaser v3 12306:
    a duplicate const in one file stopped every check at 0 of 0; the repair rounds could not edit test files."""
    system = load_prompt("rules")
    files, changed = ws.read_generated(), {}
    model, thinking = config.route_for("quick_fix")
    for name in unloadable_files(load_errors):
        key = f"tests/{name}"
        errors = [e for e in load_errors if name in (e.splitlines() or [""])[0]]
        for attempt in range(1, config.TEST_FIX_TRIES + 1):
            if key not in files or not errors:
                break
            place = LOAD_PLACE.search(errors[0])
            line = int(place.group(1) or place.group(2)) if place else 1
            lines = files[key].splitlines()
            n = config.QUICK_FIX_LOG_LINES
            start, end = max(1, line - n), min(len(lines), line + n)
            code = f"=== {key}, lines {start} to {end} ===\n" + "".join(f"{k:4d} | {lines[k - 1]}\n" for k in range(start, end + 1))
            task = fill(load_prompt("quick_fix"), what=f"the test file {key} does not load (Playwright cannot parse it), "
                        "so none of its tests run. Keep every test; change only what makes the file invalid.",
                        log=proc_tail(errors[0], n), code=code.rstrip("\n"))
            try:
                answer = llm.complete_long(f"quick_fix:tests.{label}.{name}.{attempt}", system, task,
                                           max_tokens=config.MAX_TOKENS["quick_fix"], stop_when=RepeatGuard(),
                                           continue_cut=False, model=model, thinking=thinking)
            except LLMError:
                break
            new, _ = apply_edits({key: files[key]}, parse_edits(answer.text))
            if new[key] == files[key]:
                continue
            files[key] = changed[key] = new[key]
            ws.write({key: new[key]})
            errors = load_errors_of(ws.harness, [name])
    return changed


def fix_logic_tests(ws: Workspace, llm, label: str) -> str:
    """Fast (<2s) unit-test repair loop on backend/logic.js before Vite/Playwright run. Returns remaining error log or ''."""
    log = run_logic_tests(ws)
    if not log:
        return ""
    system = load_prompt("rules")
    model, thinking = config.route_for("logic")
    for attempt in range(1, config.LOGIC_FIX_TRIES + 1):
        files = ws.read_generated()
        pair = {k: files[k] for k in ("backend/logic.js", "backend/logic.test.js") if k in files}
        if "backend/logic.js" not in pair:
            break
        task = fill(load_prompt("quick_fix"),
                    what="the pure domain logic unit tests (`node --test backend/logic.test.js`) failed. Fix the logic bugs "
                         "in backend/logic.js (only edit backend/logic.test.js if a test assertion contradicts the spec).",
                    log=proc_tail(log, config.QUICK_FIX_LOG_LINES),
                    code=render_files(pair).rstrip("\n"))
        try:
            answer = llm.complete_long(f"quick_fix:logic.{label}.{attempt}", system, task,
                                       max_tokens=config.MAX_TOKENS["repair"], stop_when=RepeatGuard(),
                                       continue_cut=False, model=model, thinking=thinking)
        except LLMError:
            break
        new, _ = apply_edits(pair, parse_edits(answer.text))
        changed = {k: v for k, v in new.items() if pair.get(k) != v}
        if not changed:
            break
        ws.write(changed)
        log = run_logic_tests(ws)
        if not log:
            break
    return log


def scenarios_done(report: CheckReport) -> bool:
    """Every scenario and page check passes (static issues aside): nothing left that our tests can see. ArcLaser v3
    Keep: 13 more rounds after 33/33, aimed at one static issue, cost ¥3.76 against v2's ¥0.62 for the same result."""
    return (report.booted and report.scenario_total > 0 and report.scenario_passed == report.scenario_total
            and report.smoke_passed == len(report.smoke) and not report.logic_log)


def repair_loop(ws: Workspace, context: str, plan: dict, llm, first: CheckReport,
                check: Callable[[], CheckReport], budget, label: str, timeline=None, note: str = "",
                final: bool = False, *, spec=None,
                targeted_check: Callable[[list[str], list[str]], CheckReport] | None = None,
                stats: dict | None = None) -> tuple[CheckReport, Path]:
    """Up to MAX_REPAIR_ROUNDS rounds; a round that is not better is undone, and the failure groups it aimed at are set
    aside, so the next round aims at the next biggest groups. Returns the best report and snapshot.
    ArcNeon upgrades:
    - Rolling RepairJournal records failed hypotheses and regressions so subsequent rounds try new fixes.
    - Anti-Gaming Guard rejects repair edits that weaken or delete scenario tests.
    - Fast targeted inner loop runs only focused failing specs before paying for a full regression check.
    - Two-stage escalation routes stalled failure groups to `repair_deep` (thinking / stronger model + exact spec clauses)."""
    system = load_prompt("rules")
    span = timeline.span if timeline is not None else (lambda phase: nullcontext())
    best, best_snapshot = first, ws.snapshot(f"{label}-r0", _meta(f"{label}-r0", first))
    without_gain, quick_tried = 0, False   # one quick fix per failure; if it gains nothing, normal rounds follow
    tried: set = set()   # failure groups a round aimed at without gain
    group_failures: dict[tuple[str, str], int] = {}
    journal = RepairJournal()
    wrapped = False      # every group was tried and the rotation started over: the same prompt would come back
    rounds = config.MAX_FINAL_ROUNDS if final else config.MAX_REPAIR_ROUNDS
    for n in range(1, rounds + 1):
        # past the time limit only an app that shows nothing is still repaired: it would score 0 (v4 plan R2)
        kind = "repair" if shows_pages(best) else "rescue"
        stalled = without_gain >= (config.MAX_FINAL_ROUNDS_WITHOUT_GAIN if final else config.MAX_ROUNDS_WITHOUT_GAIN)
        blind = final and best.booted and best.scenario_total == 0   # no browser, or no test ran: nothing to aim at
        if best.all_green() or scenarios_done(best) or stalled or blind or not budget.allows(kind):
            break
        if tried and not best.shown_keys(tried) - tried:   # every group was tried: start the rotation again
            tried, wrapped = set(), True
        files = ws.read_generated()
        quick = None if quick_tried else quick_fix_task(files, best)
        focus = best.focus_tests(tried) if quick is None else []
        aimed = best.shown_keys(tried) if quick is None else set()
        if quick is not None:   # a build or start error with a named line: a 2k-token fix, not a full round (E6)
            purpose, task, tokens, quick_tried = f"quick_fix:{label}.{n}", quick, config.MAX_TOKENS["quick_fix"], True
            tier = "quick_fix"
        else:
            purpose = f"repair:{label}.{n}"
            escalate = wrapped or any(group_failures.get(k, 0) >= config.ESCALATE_AFTER_NO_GAIN for k in aimed) or bool(best.logic_log)
            tier = "repair_deep" if escalate else "repair_fast"
            tokens = config.MAX_TOKENS["repair_deep"] if escalate else config.MAX_TOKENS["repair"]
            prompt_name = "repair_deep" if escalate else "repair"
            tests = {k.removeprefix("tests/"): v for k, v in files.items() if k.startswith("tests/")}
            task = fill(load_prompt(prompt_name), previous_note=note, journal=journal.render(),
                        target_spec=_target_spec_block(spec, focus) if escalate else "",
                        files=render_files(repair_files(files, plan, best, tried)),
                        problems=best.to_prompt(test_files=tests, layout_areas=_layout_areas(plan), skip=tried))
        model, thinking = config.route_for(tier)
        try:
            with span(f"{purpose.split(':')[0].replace('_', ' ')} {label}.{n}"):
                temperature = config.RETRY_TEMPERATURE if wrapped else config.TEMPERATURE   # a new idea, not the same fix
                answer = llm.complete_long(purpose, system, context + "\n\n" + task, max_tokens=tokens,
                                           temperature=temperature, stop_when=RepeatGuard(), continue_cut=False,
                                           model=model, thinking=thinking)
                new = _apply(llm, purpose, system, context, files, answer.text)
        except LLMError:
            break
        new, rejected_tests = validate_test_edits(files, new)
        changed_keys = sorted(k for k, v in new.items() if files.get(k) != v)
        if rejected_tests and not changed_keys:
            without_gain += 1
            for k in aimed:
                group_failures[k] = group_failures.get(k, 0) + 1
            journal.record(n, aimed, tier, [], "test_edit_rejected", "; ".join(rejected_tests))
            note = WORSE_NOTE
            tried |= aimed
            continue
        if not changed_keys:   # nothing applied: the check would repeat the last result
            without_gain += 1
            for k in aimed:
                group_failures[k] = group_failures.get(k, 0) + 1
            journal.record(n, aimed, tier, [], "noop", "no edits applied")
            tried |= aimed
            continue
        ws.write({k: new[k] for k in changed_keys})

        # Fast targeted inner-loop check before running the full regression suite on large test suites
        if (targeted_check is not None and quick is None and best.booted
                and best.scenario_total >= config.TARGETED_CHECK_MIN_SCENARIOS and focus):
            target_files = sorted({t.file for t in focus if t.file})
            target_titles = [t.title for t in focus[:6] if t.title]
            with span(f"target check {label}-r{n}"):
                t_report = targeted_check(target_files, target_titles)
            targeted_improved = (t_report.built and t_report.booted and not t_report.logic_log
                                 and (not t_report.browser_checked or t_report.scenario_total == 0
                                      or t_report.scenario_passed > 0))
            if not targeted_improved:
                ws.restore(best_snapshot)
                note, without_gain = WORSE_NOTE, without_gain + 1
                tried |= aimed
                for k in aimed:
                    group_failures[k] = group_failures.get(k, 0) + 1
                if stats is not None:
                    stats["targeted_checks_saved"] = stats.get("targeted_checks_saved", 0) + 1
                detail = ("build failed" if not t_report.built else "server failed to boot" if not t_report.booted
                          else "logic tests failed" if t_report.logic_log
                          else f"0/{t_report.scenario_total} focused tests passed")
                if t_report.scenarios:
                    first_err = next((s for s in t_report.scenarios if s.status != "passed"), None)
                    if first_err and first_err.api_errors:
                        detail += f" ({first_err.api_errors[0]})"
                    elif first_err and first_err.page_errors:
                        detail += f" ({first_err.page_errors[0]})"
                journal.record(n, aimed, tier, changed_keys, "targeted_failed", detail)
                continue

        with span(f"check {label}-r{n}"):
            report = check()
        snapshot = ws.snapshot(f"{label}-r{n}", _meta(f"{label}-r{n}", report))
        if report.rank() > best.rank():
            journal.record(n, aimed, tier, changed_keys, "improved",
                           f"{best.scenario_passed}->{report.scenario_passed}/{report.scenario_total}")
            best, best_snapshot, note, without_gain, quick_tried, wrapped = report, snapshot, "", 0, False, False
            group_failures.clear()
        else:
            prev_passed = {t.title for t in best.scenarios if t.status == "passed"}
            now_failed = [t.title for t in report.scenarios if t.status != "passed" and t.title in prev_passed]
            reg_detail = (f"regressed {len(now_failed)} tests (e.g. {now_failed[0]})" if now_failed
                          else f"stayed {report.scenario_passed}/{report.scenario_total}")
            if rejected_tests:
                reg_detail += "; " + "; ".join(rejected_tests)
            journal.record(n, aimed, tier, changed_keys, "regressed", reg_detail)
            ws.restore(best_snapshot)
            note, without_gain = WORSE_NOTE, without_gain + 1
            tried |= aimed
            for k in aimed:
                group_failures[k] = group_failures.get(k, 0) + 1
    return best, best_snapshot
