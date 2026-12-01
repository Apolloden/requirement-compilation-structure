"""Code generation from the plan (backend and frontend in parallel), optional domain logic, and audited scenario tests."""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor

from arcflash import config
from arcflash.blocks import RepeatGuard, apply_edits, parse_edits, parse_file_blocks, render_files
from arcflash.llm import LLMError
from arcflash.plan import page_component
from arcflash.prompting import build_context, fill, load_prompt
from arcflash.spec import Spec

BACKEND = "backend/app.js"
LOGIC = "backend/logic.js"
LOGIC_TEST = "backend/logic.test.js"
SHARED = "frontend/src/shared.jsx"
APP = "frontend/src/App.jsx"

FORBIDDEN_TEST_PATTERNS = (
    (re.compile(r"\bwaitForTimeout\s*\("), "uses forbidden waitForTimeout(...)"),
    (re.compile(r"\btest\.(?:skip|only)\s*\("), "uses forbidden test.skip or test.only"),
    (re.compile(r"\.locator\s*\(\s*['\"`][^'\"]*?(?:[#.\[]|//|xpath=)"), "uses CSS/XPath .locator(...) instead of ARIA helpers"),
)
RELOAD_WORD = re.compile(r"\b(?:reload|refresh(?:es|ed)?|across reloads?|survives? reload)\b", re.I)


class GenerationError(RuntimeError):
    pass


def _modules(plan: dict) -> list[dict]:
    return [m for m in plan.get("modules", []) if isinstance(m, dict) and isinstance(m.get("id"), str)]


def _module_pages(plan: dict, module_id: str) -> list[str]:
    module = next((m for m in _modules(plan) if m["id"] == module_id), {})
    return [p for p in module.get("pages", []) if isinstance(p, str)]


def module_key(module_id: str) -> str:
    return f"frontend/src/pages/{module_id}.jsx"


def module_imports(plan: dict) -> str:
    """One import line per module, components in page order."""
    return "\n".join(f'import {{ {", ".join(page_component(p) for p in _module_pages(plan, m["id"]))} }} from "./pages/{m["id"]}.jsx";'
                     for m in _modules(plan))


def components_text(plan: dict, module_id: str) -> str:
    routes = {p.get("id"): p.get("route") for p in plan.get("pages", []) if isinstance(p, dict)}
    return ", ".join(f"{page_component(p)} (page {p}, route {routes.get(p)})" for p in _module_pages(plan, module_id))


def stub_module(module_id: str, components: list[str]) -> str:
    body = "".join(f"\nexport function {name}() {{\n  return <h1>Not built</h1>;\n}}\n" for name in components)
    return f"// Module \"{module_id}\" was not generated; these stubs keep the build working.\n{body}"


def _ask(llm, purpose: str, system: str, user: str, expected: list[str], kind: str, temperature: float,
         background: bool = False) -> dict[str, str]:
    """One call; the expected file blocks that are missing are asked for once more, showing the files already kept so
    the new ones fit them. When the second answer has every expected file, it is used whole (v4 plan R4)."""
    model, thinking = config.route_for(kind)

    def whole(text: str) -> bool:
        return all(k in parse_file_blocks(text) for k in expected)

    answer = llm.complete_long(purpose, system, user, max_tokens=config.MAX_TOKENS[kind], temperature=temperature,
                               background=background, done=whole, model=model, thinking=thinking)
    parsed = parse_file_blocks(answer.text, allow_unclosed=(answer.finish_reason == "stop"))
    files = {k: v for k, v in parsed.items() if k in expected}
    missing = [k for k in expected if k not in files]
    if missing:
        task = fill(load_prompt("missing_files"), paths=", ".join(missing))
        if files:
            task += "\n\n" + fill(load_prompt("kept_files"), files=render_files(files))
        again = llm.complete_long(f"{purpose}-again", system, user + "\n\n" + task, max_tokens=config.MAX_TOKENS[kind],
                                  temperature=temperature, background=background, done=whole, model=model, thinking=thinking)
        more_parsed = parse_file_blocks(again.text, allow_unclosed=(again.finish_reason == "stop"))
        more = {k: v for k, v in more_parsed.items() if k in expected}
        if len(more) == len(expected):
            return more
        files.update({k: more[k] for k in missing if k in more})
    return files


def _domain_logic_items(plan: dict) -> list[str]:
    raw = plan.get("domain_logic")
    if not isinstance(raw, list):
        return []
    return [str(x).strip() for x in raw if str(x).strip()]


def generate_app(spec: Spec, notes_text: str, plan: dict, llm, *, temperature: float) -> tuple[dict[str, str], list[str]]:
    """backend/app.js (after optional backend/logic.js) and the shell (shared.jsx, App.jsx) in parallel; once the shell
    exists, every page module at once, each written against it (Task 10: no module waits for another module)."""
    modules = _modules(plan)
    if not modules:
        raise GenerationError("the plan has no modules")
    context = build_context(spec, notes_text, plan)
    system = load_prompt("rules")

    def ask(purpose, task, expected, kind):
        return _ask(llm, purpose, system, context + "\n\n" + task, expected, kind, temperature)

    def build_backend() -> dict[str, str]:
        logic_items = _domain_logic_items(plan)
        produced: dict[str, str] = {}
        logic_note = ""
        if logic_items:
            logic_task = fill(load_prompt("logic"), domain_logic="\n".join(f"- {item}" for item in logic_items))
            try:
                logic_files = ask("logic", logic_task, [LOGIC, LOGIC_TEST], "logic")
            except LLMError:
                logic_files = {}
            if LOGIC in logic_files:
                produced.update(logic_files)
                logic_note = ("\n\nDOMAIN LOGIC MODULE (already written in backend/logic.js — import and call its "
                              "exported functions from `./logic.js` instead of re-implementing them inline):\n"
                              f"=== backend/logic.js ===\n{logic_files[LOGIC]}\n")
        seeds = "\n".join(f"- {line}" for line in spec.seed_lines) or "(the requirements list no seed records)"
        backend_task = fill(load_prompt("backend"), seeds=seeds)
        if logic_note:
            backend_task = backend_task.replace("Output exactly one file block", logic_note.lstrip("\n") + "\nOutput exactly one file block", 1)
        backend_files = ask("backend", backend_task, [BACKEND], "backend")
        produced.update(backend_files)
        return produced

    problems: list[str] = []
    with ThreadPoolExecutor(max_workers=config.MAX_PARALLEL_CALLS) as pool:
        backend = pool.submit(build_backend)
        shell_task = fill(load_prompt("frontend_first"), imports=module_imports(plan))
        shell = pool.submit(ask, "frontend:shell", shell_task, [SHARED, APP], "frontend")
        try:
            files = shell.result()
        except LLMError as e:
            raise GenerationError(f"the frontend shell call failed: {e}") from e
        if SHARED not in files or APP not in files:
            raise GenerationError("the frontend shell (shared.jsx and App.jsx) was not generated")
        pending = {}
        for module in modules:
            task = fill(load_prompt("frontend_more"), module=module["id"], components=components_text(plan, module["id"]),
                        shared=files[SHARED], app=files[APP])
            pending[module["id"]] = pool.submit(ask, f"frontend:{module['id']}", task, [module_key(module["id"])], "frontend")
        try:
            backend_files = backend.result()
        except LLMError as e:
            raise GenerationError(f"the backend call failed: {e}") from e
        if BACKEND not in backend_files:
            raise GenerationError("backend/app.js was not generated")
        files.update(backend_files)
        pages = {}
        for module_id, future in pending.items():
            try:
                pages[module_id] = future.result().get(module_key(module_id))
            except LLMError:
                pages[module_id] = None
    for module in modules:
        mid = module["id"]
        if pages.get(mid) is not None:
            files[module_key(mid)] = pages[mid]
        else:
            files[module_key(mid)] = stub_module(mid, [page_component(p) for p in _module_pages(plan, mid)])
            problems.append(f"module {mid} was not generated; a stub was written")
    return files, problems


def static_test_issues(spec: Spec, tests: dict[str, str], scenario_ids: list[str] | None = None) -> list[str]:
    """Deterministic test quality checks: scenario coverage, forbidden patterns, missing assertions, missing reload checks."""
    issues: list[str] = []
    by_id = {sc.id: sc for sc in spec.scenarios}
    target_ids = scenario_ids if scenario_ids is not None else [sc.id for sc in spec.scenarios]
    combined = "\n".join(tests.values())
    for sid in target_ids:
        if sid not in combined:
            issues.append(f"missing test for scenario {sid}")
    for path, src in tests.items():
        for pattern, msg in FORBIDDEN_TEST_PATTERNS:
            if pattern.search(src):
                issues.append(f"{path} {msg}")
        test_starts = list(re.finditer(r"\btest\s*\(\s*([\"'`])(.*?)\1", src))
        for idx, m in enumerate(test_starts):
            title = m.group(2)
            end = test_starts[idx + 1].start() if idx + 1 < len(test_starts) else len(src)
            body = src[m.start():end]
            if "expect(" not in body:
                issues.append(f'{path}: test "{title}" has no expect(...) assertions')
            sid = title.split()[0] if title.split() else ""
            sc = by_id.get(sid)
            if sc is not None:
                sc_text = " ".join(f"{st.given} {st.when} {st.then}" for st in sc.steps)
                if RELOAD_WORD.search(sc_text) and ".reload(" not in body:
                    issues.append(f'{path}: test "{title}" covers a reload scenario but never calls page.reload()')
    return list(dict.fromkeys(issues))


def audit_tests(spec: Spec, tests: dict[str, str], llm) -> tuple[dict[str, str], list[str]]:
    """Spec-to-Test Critic pass: checks each generated test file against the exact requirement scenarios it covers
    and applies non-weakening SEARCH/REPLACE fixes before the first browser check."""
    if not tests or not spec.scenarios:
        return tests, []
    ids = [s.id for s in spec.scenarios]
    size = config.SCENARIOS_PER_TEST_CALL
    chunks = {f"tests/scenarios-{n}.spec.ts": ids[i:i + size]
              for n, i in enumerate(range(0, len(ids), size), 1)}
    context = build_context(spec)
    system = load_prompt("rules")
    model, thinking = config.route_for("test_audit")
    audited = dict(tests)
    problems: list[str] = []

    def audit_one(path: str) -> tuple[str, str | None, str | None]:
        src = audited[path]
        chunk = chunks.get(path, [])
        static = static_test_issues(spec, {path: src}, scenario_ids=chunk)
        static_text = "\n".join(f"- {item}" for item in static) if static else "(none)"
        task = fill(load_prompt("test_audit"), path=path, scenario_ids=", ".join(chunk) or "(all)",
                    static_issues=static_text, file=render_files({path: src}))
        try:
            ans = llm.complete_long(f"test_audit:{path.rsplit('/', 1)[-1]}", system, context + "\n\n" + task,
                                    max_tokens=config.MAX_TOKENS["test_audit"], temperature=config.TEMPERATURE,
                                    background=True, stop_when=RepeatGuard(), continue_cut=False,
                                    model=model, thinking=thinking)
        except LLMError as e:
            return path, None, f"test audit failed for {path}: {e}"
        if ans.text.strip().upper() == "OK":
            return path, None, None
        edits = parse_edits(ans.text)
        if not edits:
            return path, None, None
        new_files, edit_problems = apply_edits({path: src}, [e for e in edits if e.path == path])
        candidate = new_files.get(path, src)
        # Anti-weakening guard during audit: never accept an audit edit that drops tests or assertions
        if (candidate != src
                and len(re.findall(r"\btest\s*\(", candidate)) >= len(re.findall(r"\btest\s*\(", src))
                and candidate.count("expect(") >= src.count("expect(")
                and not re.search(r"\btest\.(?:skip|only)\s*\(", candidate)):
            return path, candidate, None
        return path, None, (f"test audit skipped weakening/invalid edits for {path}: {'; '.join(edit_problems)}"
                            if edit_problems else None)

    with ThreadPoolExecutor(max_workers=config.MAX_BACKGROUND_CALLS) as pool:
        for path, updated, prob in pool.map(audit_one, sorted(audited)):
            if updated is not None:
                audited[path] = updated
            if prob:
                problems.append(prob)
    return audited, problems


def write_tests(spec: Spec, llm, *, audit: bool = False) -> tuple[dict[str, str], list[str]]:
    """Playwright tests from the digest only (no plan, no screenshot notes), 20 scenarios per call, in parallel.
    When `audit=True`, runs the Spec-to-Test Critic pass to catch missing assertions, wrong roles, and reload omissions."""
    ids = [s.id for s in spec.scenarios]
    size = config.SCENARIOS_PER_TEST_CALL
    chunks = [ids[i:i + size] for i in range(0, len(ids), size)]
    if not chunks:
        return {}, []
    context = build_context(spec)
    system = load_prompt("rules")

    def one(n: int, chunk: list[str]) -> dict[str, str]:
        task = fill(load_prompt("tests"), scenario_ids=", ".join(chunk), n=str(n))
        try:
            return _ask(llm, f"tests:{n}", system, context + "\n\n" + task, [f"tests/scenarios-{n}.spec.ts"], "tests",
                        config.TEMPERATURE, background=True)
        except LLMError:
            return {}

    with ThreadPoolExecutor(max_workers=config.MAX_PARALLEL_CALLS) as pool:
        answers = list(pool.map(one, range(1, len(chunks) + 1), chunks))
    files, problems = {}, []
    for chunk, answer in zip(chunks, answers):
        if answer:
            files.update(answer)
        else:
            problems.append(f"tests for scenarios {chunk[0]} to {chunk[-1]} were not written")
    if audit and files:
        files, audit_problems = audit_tests(spec, files, llm)
        problems.extend(audit_problems)
    return files, problems
