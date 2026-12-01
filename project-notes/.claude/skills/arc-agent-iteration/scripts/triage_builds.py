#!/usr/bin/env python3
"""Triage a folder of downloaded ARC-Bench builds (one subfolder per site, each with .arc/ and requirements/).

For every site it prints what decides where to look first, with no model call:
  - the agent's progress lines (stdout.log): attempts, restarts, shipped version and its own-test result
  - the timeline (run.json): how long the plan, the code and every repair/check took, and when the run stopped
  - the calls: output tokens, seconds, tokens/s, finish reason (cut / length / runaway / guard show trouble)
  - the repair rounds: scenarios passed per round (regressions and plateaus)
  - seed coverage: emails, usernames, numbers from the spec's "Seed prerequisites" missing in backend/app.js

Usage: python3 triage_builds.py <builds folder> [--calls]
Standard library only; reads nothing outside the folder and writes nothing.
"""
import json
import re
import sys
from pathlib import Path

SEED_VALUE = re.compile(r'"(\w+)":\s*"([^"\\]{5,})"')
SEED_KEYS = {"email", "username", "mobile", "phone", "number", "order_number", "sku"}


def site_name(build: Path) -> str:
    req = build / "requirements" / "requirements.yaml"
    if req.is_file():
        for line in req.read_text(encoding="utf-8", errors="replace").splitlines()[:6]:
            if line.startswith("name:"):
                return line.split(":", 1)[1].strip()
    return build.name


def seed_missing(build: Path) -> tuple[int, list[str]]:
    req, app = build / "requirements" / "requirements.yaml", build / "backend" / "app.js"
    if not req.is_file() or not app.is_file():
        return 0, []
    lines, rows = [], req.read_text(encoding="utf-8", errors="replace").splitlines()
    for i, row in enumerate(rows):
        if "Seed prerequisites" in row:
            for nxt in rows[i + 1:]:
                if not nxt.strip().startswith("- ") or nxt.strip().startswith(("- id:", "- \\ref")):
                    break
                lines.append(nxt.strip())
    values = list(dict.fromkeys(v for l in lines for k, v in SEED_VALUE.findall(l) if k.lower() in SEED_KEYS or "@" in v))
    source = app.read_text(encoding="utf-8", errors="replace")
    return len(values), [v for v in values if v not in source]


def main(argv: list[str]) -> int:
    if not argv or not Path(argv[0]).is_dir():
        print(__doc__)
        return 1
    show_calls = "--calls" in argv
    for build in sorted(p for p in Path(argv[0]).iterdir() if (p / ".arc").is_dir()):
        arc = build / ".arc"
        print(f"\n=== {build.name}: {site_name(build)}")
        log = arc / "stdout.log"
        if log.is_file():
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                if "generation-agent.stdout" in line:
                    print("  " + line.split("] ", 2)[-1])
        run_file = arc / "run.json"
        if not run_file.is_file():
            continue
        run = json.loads(run_file.read_text(encoding="utf-8"))
        print(f"  stop reason: {run.get('stop_reason')}; critical output tokens: {run.get('critical_output_tokens')}")
        phases = run.get("timeline", [])
        if phases:
            print("  timeline (min): " + ", ".join(f"{p['phase']} {(p['end'] - p['start']) / 60:.1f}" for p in phases
                                                   if p["end"] - p["start"] > 60))
            print(f"  last phase ends at {max(p['end'] for p in phases) / 60:.0f} min")
        for attempt in run.get("attempts", []):
            rounds = [f"{r['scenarios_passed']}" if r.get("booted") else ("no-start" if r.get("built") else "no-build")
                      for r in attempt.get("rounds", [])]
            print(f"  attempt {attempt.get('attempt')}: rounds {' '.join(rounds) or '-'}"
                  + (f"; error: {attempt['error'][:120]}" if attempt.get("error") else ""))
        calls = [c for c in run.get("calls", []) if not str(c.get("purpose", "")).startswith("vision")]
        trouble = [c for c in calls if c.get("finish") in ("cut", "length", "runaway", "guard")]
        speeds = sorted(c["output"] / c["seconds"] for c in calls if c.get("seconds") and c.get("output", 0) > 1000)
        if speeds:
            print(f"  endpoint speed (calls > 1k tokens): median {speeds[len(speeds) // 2]:.1f} tok/s; "
                  f"{len(trouble)} of {len(calls)} calls cut/length/runaway/guard")
        plan_calls = [c for c in calls if str(c.get("purpose", "")).startswith("plan")]
        if plan_calls:
            print(f"  plan: {len(plan_calls)} calls, {sum(c['output'] for c in plan_calls)} output tokens, "
                  f"{sum(c['seconds'] for c in plan_calls) / 60:.0f} min of calls")
        if show_calls:
            for c in calls:
                print(f"    {c['purpose']:22s} out={c['output']:>6} s={c['seconds']:>6.0f} {c['finish']}")
        total, missing = seed_missing(build)
        if total:
            print(f"  seed values: {total}, missing in backend/app.js: {len(missing)} {missing[:5]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
