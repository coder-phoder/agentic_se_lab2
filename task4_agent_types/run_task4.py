"""Runs the Task 4 measurements (works on Windows, Mac and Linux, no bash needed).

  uv run python task4_agent_types/run_task4.py check      free: fake model, every configuration once, then the report
  uv run python task4_agent_types/run_task4.py measure    the real runs: 3 configurations x 10 bench tasks x 2 runs
  uv run python task4_agent_types/run_task4.py measure t4_reflexion   only one configuration (re-run what broke)
  uv run python task4_agent_types/run_task4.py collect    copy runs/task4 into task4_agent_types/logs (no workspaces)
  uv run python task4_agent_types/run_task4.py report     tables -> task4_agent_types/results
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

MINI = "openai.gpt-4o-mini"            # the weak model: the loops need failures to differ on
EXTRA = "task4_agent_types/loops.py"
CONFIGS = {
    "t4_act_only":      dict(loop="react"),                                                    # ablation
    "t4_react_thought": dict(loop="react_thought"),                                            # A
    "t4_reflexion":     dict(loop="reflexion", loop_options={"attempts": 3, "steps_per_attempt": 10}),   # B
}


def command(name: str, run_root: Path, runs: int, fake: bool = False) -> list[str]:
    c = CONFIGS[name]
    options = dict(c.get("loop_options", {}))
    if fake and c["loop"] == "reflexion":
        options["test_force_fail"] = 1                  # free check: make the second attempt happen
    cmd = [sys.executable, "-m", "mini_agent.runner", "bench", "--model", "fake" if fake else MINI,
           "--policy", "full_replay", "--loop", c["loop"], "--loop-options", json.dumps(options),
           "--runs", str(runs), "--cache-mode", "off", "--run-dir", str(run_root / name),
           "--out", str(run_root / name / "results.json"), "--extra-modules", EXTRA]
    return cmd + (["--limit", "2"] if fake else [])


def measure(only: list[str]) -> None:
    run_root = ROOT / "runs" / "task4"
    run_root.mkdir(parents=True, exist_ok=True)
    names = only or list(CONFIGS)
    procs = {}
    print("= 10 bench tasks x 2 runs per configuration, all in parallel, with", MINI)
    for name in names:
        (run_root / name).mkdir(parents=True, exist_ok=True)
        out = open(run_root / f"{name}.out", "w", encoding="utf-8")
        procs[name] = (subprocess.Popen(command(name, run_root, runs=2), cwd=ROOT, stdout=out,
                                        stderr=subprocess.STDOUT), out)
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
    print("\ndone." if ok else "\n! at least one configuration had a problem; re-run only that one.")
    print("next: run_task4.py collect, then run_task4.py report")


def check() -> None:
    run_root = ROOT / "runs" / "task4_check"
    if run_root.exists():
        shutil.rmtree(run_root)
    ok = True
    for name in CONFIGS:
        (run_root / name).mkdir(parents=True, exist_ok=True)
        p = subprocess.run(command(name, run_root, runs=1, fake=True), cwd=ROOT, capture_output=True, text=True)
        status = "ok" if p.returncode == 0 and "Traceback" not in p.stderr else "FAILED"
        ok &= status == "ok"
        print(f"{name:<20} {status}")
        if status != "ok":
            print((p.stderr or p.stdout)[-800:])
    import report_task4
    report_task4.report(run_root, run_root / "results")
    print("\nCHECK PASSED" if ok else "\nCHECK FAILED")


def collect() -> None:
    src, dst = ROOT / "runs" / "task4", HERE / "logs"
    if not src.exists():
        raise SystemExit("runs/task4 does not exist yet: run `measure` first")
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("workspace*", "__pycache__"))
    size = sum(f.stat().st_size for f in dst.rglob("*") if f.is_file()) / 1e6
    print(f"copied {src} -> {dst} ({size:.1f} MB, without the project copies)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check":
        check()
    elif cmd == "measure":
        measure(sys.argv[2:])
    elif cmd == "collect":
        collect()
    elif cmd == "report":
        import report_task4
        report_task4.report(HERE / "logs", HERE / "results")
    else:
        print(__doc__)
