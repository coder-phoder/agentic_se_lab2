"""Runs the Task 3 measurements. Works on Windows, Mac and Linux (no bash needed).

  uv run python task3_economics/run_task3.py check      free: fake model, every configuration once, then the report
  uv run python task3_economics/run_task3.py measure    the real runs: 7 configurations, 2 runs each (costs cents)
  uv run python task3_economics/run_task3.py measure cascade_mini_luna   only one configuration (re-run what broke)
  uv run python task3_economics/run_task3.py collect    copy runs/task3 into task3_economics/logs (no workspaces)
  uv run python task3_economics/run_task3.py report     price everything -> task3_economics/results
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

LUNA, MINI = "openai.gpt-6-luna", "openai.gpt-4o-mini"
EXTRA = "task1_short_term/policies.py,task3_economics/levers.py"
RETRY = {"attempts": 3, "steps_per_attempt": 15}

CONFIGS = {
    "baseline_luna":     dict(suite="bench", model=LUNA),
    "baseline_mini":     dict(suite="bench", model=MINI),
    "cascade_mini_luna": dict(suite="bench", model=MINI, loop="cascade", loop_options={"escalate_model": LUNA}),
    "cache_rolling":     dict(suite="explore", model=LUNA, policy="sliding_window"),
    "cache_blocked":     dict(suite="explore", model=LUNA, policy="blocked_window"),
    "retry_sequential":  dict(suite="bench", model=MINI, loop="retry_sequential", loop_options=RETRY, on_failed=True),
    "retry_independent": dict(suite="bench", model=MINI, loop="retry_independent", loop_options=RETRY, on_failed=True),
}
PHASE1 = ["baseline_luna", "baseline_mini", "cascade_mini_luna", "cache_rolling", "cache_blocked"]
PHASE2 = ["retry_sequential", "retry_independent"]


def command(name: str, run_root: Path, runs: int, fake: bool = False, tasks: str | None = None) -> list[str]:
    c = CONFIGS[name]
    options = dict(c.get("loop_options", {}))
    if fake:                                    # free check: force the second tier / the retries to happen
        if c.get("loop") == "cascade":
            options.update(escalate_model="fake", test_force_escalate=True)
        if c.get("on_failed"):
            options.update(test_force_retries=1)
    cmd = [sys.executable, "-m", "mini_agent.runner", c["suite"], "--model", "fake" if fake else c["model"],
           "--policy", c.get("policy", "full_replay"), "--loop", c.get("loop", "react"),
           "--loop-options", json.dumps(options), "--runs", str(runs), "--cache-mode", "off",
           "--run-dir", str(run_root / name), "--out", str(run_root / name / "results.json"),
           "--extra-modules", EXTRA]
    if fake:
        cmd += ["--limit", "2" if c["suite"] == "explore" else "1"]
    if tasks:
        cmd += ["--tasks", tasks]
    return cmd


def failed_tasks(run_root: Path) -> str:
    """The bench tasks gpt-4o-mini failed in at least one baseline run (the retry measurement runs on them)."""
    results = run_root / "baseline_mini" / "results.json"
    if not results.exists():
        raise SystemExit("baseline_mini/results.json is missing: run baseline_mini first")
    rows = json.loads(results.read_text(encoding="utf-8"))["rows"]
    failed = sorted({r["task_id"] for r in rows if not r["success"]})
    if not failed:
        print("the weak model solved every bench task: the retries run on all tasks (say so in the README)")
        failed = sorted({r["task_id"] for r in rows})
    (run_root / "failed_tasks.txt").write_text(",".join(failed), encoding="utf-8")
    return ",".join(failed)


def run_parallel(names: list[str], run_root: Path, runs: int, tasks_for: dict | None = None) -> bool:
    procs = {}
    for name in names:
        (run_root / name).mkdir(parents=True, exist_ok=True)
        out = open(run_root / f"{name}.out", "w", encoding="utf-8")
        cmd = command(name, run_root, runs, tasks=(tasks_for or {}).get(name))
        procs[name] = (subprocess.Popen(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT), out)
        print(f"started {name}  -> live output: {run_root / (name + '.out')}", flush=True)
    ok = True
    for name, (p, out) in procs.items():
        code = p.wait()
        out.close()
        text = (run_root / f"{name}.out").read_text(encoding="utf-8", errors="replace")
        lines = [l for l in text.splitlines() if " OK " in l or " FAIL " in l or "ERROR" in l]
        print(f"\n== {name}: {sum(' OK ' in l for l in lines)} OK, {sum(' FAIL ' in l for l in lines)} FAIL, "
              f"{sum('ERROR' in l for l in lines)} ERROR (exit code {code})")
        if code != 0 or any("ERROR" in l for l in lines):
            ok = False
            print(f"   ! look at {run_root / (name + '.out')}")
    return ok


def measure(only: list[str]) -> None:
    run_root = ROOT / "runs" / "task3"
    run_root.mkdir(parents=True, exist_ok=True)
    wanted = only or PHASE1 + PHASE2
    ok = True
    p1 = [n for n in PHASE1 if n in wanted]
    if p1:
        print("= phase 1: baselines, cascade and prefix caching, 2 runs each, in parallel")
        ok &= run_parallel(p1, run_root, runs=2)
    p2 = [n for n in PHASE2 if n in wanted]
    if p2:
        tasks = failed_tasks(run_root)
        print(f"\n= phase 2: retry measurement on the tasks mini failed: {tasks}")
        ok &= run_parallel(p2, run_root, runs=2, tasks_for={n: tasks for n in p2})
    print("\ndone." if ok else "\n! at least one step had a problem (see above); re-run only that configuration.")
    print("next: run_task3.py collect, then run_task3.py report")


def check() -> None:
    run_root = ROOT / "runs" / "task3_check"
    if run_root.exists():
        shutil.rmtree(run_root)
    run_root.mkdir(parents=True)
    ok = True
    for name in CONFIGS:
        (run_root / name).mkdir(parents=True, exist_ok=True)
        p = subprocess.run(command(name, run_root, runs=1, fake=True), cwd=ROOT, capture_output=True, text=True)
        status = "ok" if p.returncode == 0 and "Traceback" not in p.stderr else "FAILED"
        ok &= status == "ok"
        print(f"{name:<20} {status}")
        if status != "ok":
            print((p.stderr or p.stdout)[-800:])
    import cost_report
    rows, warnings = cost_report.collect([run_root])
    print(f"\ncost report on the fake runs: {len(rows)} task runs priced, "
          f"{len(warnings)} warnings (expected: the fake model is not a measurement)")
    cost_report.write_reports(rows, warnings, run_root / "results", "final")
    print("\nCHECK PASSED" if ok else "\nCHECK FAILED")


def collect() -> None:
    src, dst = ROOT / "runs" / "task3", HERE / "logs"
    if not src.exists():
        raise SystemExit("runs/task3 does not exist yet: run `measure` first")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("workspace*", "__pycache__"))
    size = sum(f.stat().st_size for f in dst.rglob("*") if f.is_file()) / 1e6
    print(f"copied {src} -> {dst} ({size:.1f} MB, without the project copies)")


def report() -> None:
    import cost_report
    rows, warnings = cost_report.collect(cost_report.DEFAULT_LOGS)
    cost_report.write_reports(rows, warnings, HERE / "results", "final")
    longest = max((r for r in rows if r["attempts"] == 1), key=lambda r: r["calls"])
    cost_report.breakdown(Path(longest["task_dir"]), HERE / "results")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check":
        check()
    elif cmd == "measure":
        measure(sys.argv[2:])
    elif cmd == "collect":
        collect()
    elif cmd == "report":
        report()
    else:
        print(__doc__)
