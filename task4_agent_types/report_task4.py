"""Task 4 report: prices every run with the Task 3 tooling (cost_report.py) and writes the comparison tables.

  uv run python task4_agent_types/run_task4.py report
Writes: results/comparison.md, results/per_task.md, results/reflexion.md, results/trajectories.csv
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "task3_economics"))       # reuse the Task 3 cost accounting

import cost_report  # noqa: E402

CONFIGS = ["t4_act_only", "t4_react_thought", "t4_reflexion"]
LABEL = {"t4_act_only": "act-only (ablation: no visible thought)", "t4_react_thought": "A: ReAct with visible thought",
         "t4_reflexion": "B: Reflexion (3 x 10 steps)"}
SHORT = {"t4_act_only": "act-only", "t4_react_thought": "A: ReAct + thought", "t4_reflexion": "B: Reflexion"}
cost_report.TASK3_CONFIGS.extend(CONFIGS)                # a re-run of a configuration replaces the older one


def result_of(row: dict) -> dict:
    return json.loads((Path(row["task_dir"]) / "result.json").read_text(encoding="utf-8"))


def report(logs: Path, out: Path) -> None:
    rows, warnings = cost_report.collect([Path(logs)])
    if not rows:
        raise SystemExit("no run directories found (did you run `run_task4.py collect`?)")
    out.mkdir(parents=True, exist_ok=True)
    groups = cost_report.by_config(rows)
    names = [c for c in CONFIGS if c in groups]
    for r in rows:                                                 # tokens come from result.json (cumulative usage)
        res = result_of(r)
        r["completion_tokens"] = res.get("completion_tokens", 0)
        r["all_prompt_tokens"] = res.get("prompt_tokens", 0)
        r["policy_stats"] = res.get("policy_stats") or {}

    with open(out / "trajectories.csv", "w", newline="", encoding="utf-8") as f:
        keys = [k for k in rows[0] if k not in ("task_dir", "policy_stats")]
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    # ---- comparison -------------------------------------------------------------------------
    body = []
    for n in names:
        rs = groups[n]
        st = cost_report.stats(rs)
        k = len(rs)
        body.append([LABEL[n], k, f"{st['success']}/{k} ({st['rate']:.0%})", f"{sum(r['steps'] for r in rs) / k:.1f}",
                     f"{sum(r['all_prompt_tokens'] for r in rs) / k:,.0f}", f"{sum(r['completion_tokens'] for r in rs) / k:,.0f}",
                     f"{st['latency']:.1f}", cost_report.usd(st["model_per_success"]), cost_report.usd(st["total"], 2)])
    comparison = cost_report.md_table(
        ["configuration", "task runs", "success", "steps / task", "prompt tokens / task", "completion tokens / task",
         "wall-clock s / task", "model $ / success", "full $ / success (T1-T4)"], body)

    # ---- per task, to see the noise ------------------------------------------------------------
    tasks = sorted({r["task"] for r in rows})
    per = []
    for t in tasks:
        line = [t]
        for n in names:
            rs = [r for r in groups[n] if r["task"] == t]
            line.append(f"{sum(r['success'] for r in rs)}/{len(rs)}")
        per.append(line)
    per_task = cost_report.md_table(["bench task"] + [SHORT[n] for n in names], per)

    (out / "comparison.md").write_text(
        "# Task 4: three control loops on the bench suite (gpt-4o-mini, 2 runs per configuration)\n\n"
        "Same tools, same budget (30 steps, same token budget) for every configuration. Success = the final project passed "
        "the hidden check (the grading check).\n\n" + comparison, encoding="utf-8")
    (out / "per_task.md").write_text("# Successful runs per bench task (out of 2)\n\n" + per_task, encoding="utf-8")

    # ---- reflexion: self-correction or just a first attempt that ran out of budget? ---------------
    text = ""
    if "t4_reflexion" in groups:
        rs = groups["t4_reflexion"]
        lines, multi = [], [r for r in rs if r["attempts"] > 1]
        solved_late = [r for r in multi if r["success"]]
        budget = [r for r in solved_late if r["policy_stats"]["attempt_log"][0]["stop"] != "submitted"]
        selfcorr = [r for r in solved_late if r["policy_stats"]["attempt_log"][0]["stop"] == "submitted"]
        undetected = [r for r in rs if r["attempts"] == 1 and not r["success"]]
        for r in rs:
            log = r["policy_stats"].get("attempt_log", [])
            lines.append([r["task"], r["run"][-5:], "yes" if r["success"] else "no", r["attempts"],
                          " / ".join(f"{a['stop']}{'+pass' if a['evaluator_pass'] else '+fail'}" for a in log)])
        text = (f"# Reflexion: what did the second and third attempts do?\n\n"
                f"- task runs: {len(rs)}; runs that needed more than one attempt: {len(multi)}\n"
                f"- solved only after attempt 2 or 3: {len(solved_late)}, of which attempt 1 had stopped without submitting "
                f"(ran out of its 10 steps, so this is a budget effect, not self-correction): {len(budget)}; attempt 1 had "
                f"submitted and the project checks failed (a real retry with a critique): {len(selfcorr)}\n"
                f"- failed although the evaluator was satisfied after attempt 1 (the project checks passed on a wrong fix): "
                f"{len(undetected)}\n\n"
                "Each attempt: stop reason + whether the visible evaluator (project tests and lint) passed.\n\n"
                + cost_report.md_table(["task", "run", "solved", "attempts", "attempts: stop + evaluator"], lines))
        (out / "reflexion.md").write_text(text, encoding="utf-8")

    print(comparison)
    print(per_task)
    if text:
        print(text.split("Each attempt")[0])
    for w in warnings:
        print("WARNING:", w)
    print(f"written to {out}")


if __name__ == "__main__":
    report(HERE / "logs", HERE / "results")
