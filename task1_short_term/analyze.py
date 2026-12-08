"""Task 1 - results table from the submitted logs.

Reads every run directory in task1_short_term/logs/ (explore_<policy>_none_react_<stamp>_runN/),
one result.json + llm.jsonl per explore question, and writes:

    results/results_table.csv / .md   one row per policy: success, pass@1, pass@k, tokens, peak context,
                                      steps, wall-clock, cost (billed by the gateway), stop reasons
    results/per_question.csv / .md    successes per question and policy
    results/all_trajectories.csv      one row per trajectory (the raw numbers behind the tables)

pass@1 = success rate averaged over the runs; pass@k = share of questions solved in at least one of the
k runs (k = number of runs, 3 in our evaluation).

By default only the newest evaluation (timestamp) per policy is used, so an old test run in logs/ is
not mixed in. Use --all to include every run directory.

    python task1_short_term/analyze.py
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from budget_breakdown import RUN_RE, read_log

HERE = Path(__file__).resolve().parent
ORDER = ["full_replay", "sliding_window", "observation_shaping", "compaction"]
LABEL = {"full_replay": "P0 full replay", "sliding_window": "P1 sliding window",
         "observation_shaping": "P2 observation shaping", "compaction": "P3 compaction + scratchpad"}


def collect(logs: Path, use_all: bool) -> list[dict]:
    runs = []
    for run_dir in sorted(p for p in logs.iterdir() if p.is_dir()):
        match = RUN_RE.match(run_dir.name)
        if match:
            runs.append((match["policy"], match["stamp"], int(match["run"]), run_dir))
    if not use_all:
        newest = {}
        for policy, stamp, _, _ in runs:
            newest[policy] = max(stamp, newest.get(policy, stamp))
        runs = [r for r in runs if r[1] == newest[r[0]]]

    rows = []
    for policy, stamp, run, run_dir in runs:
        for task_dir in sorted(p for p in run_dir.iterdir() if (p / "result.json").is_file()):
            result = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))
            entries = read_log(task_dir / "llm.jsonl") if (task_dir / "llm.jsonl").is_file() else []
            calls = [e for e in entries if e.get("type") == "call"]
            cost = sum((e.get("usage") or {}).get("cost_usd") or 0 for e in calls)
            models = sorted({e.get("model") for e in calls if e.get("model")})
            stats = result.get("policy_stats") or {}
            rows.append({
                "policy": policy, "stamp": stamp, "run": run, "task": task_dir.name,
                "success": bool(result.get("success")), "stop_reason": result.get("stop_reason"),
                "steps": result.get("steps", 0), "prompt_tokens": result.get("prompt_tokens", 0),
                "completion_tokens": result.get("completion_tokens", 0),
                "cached_prompt_tokens": result.get("cached_prompt_tokens", 0),
                "peak_context_tokens": result.get("peak_context_tokens", 0),
                "wall_clock_s": result.get("wall_clock_s", 0.0), "calls": len(calls),
                "compaction_calls": sum(1 for e in calls if e.get("tag") == "compaction"),
                "cache_hits": sum(1 for e in calls if e.get("from_cache")),
                "cost_usd": round(cost, 6), "models": "+".join(models),
                "compactions": stats.get("compactions", ""),
                "f1": (result.get("check") or {}).get("f1"),
            })
    return rows


def mean(values) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def policy_table(rows: list[dict]) -> list[dict]:
    by_policy: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_policy[row["policy"]].append(row)
    table = []
    for policy in sorted(by_policy, key=lambda p: (ORDER.index(p) if p in ORDER else 99, p)):
        group = by_policy[policy]
        runs = sorted({r["run"] for r in group})
        per_run = [mean(r["success"] for r in group if r["run"] == run) for run in runs]
        questions = sorted({r["task"] for r in group})
        solved_any = [q for q in questions if any(r["success"] for r in group if r["task"] == q)]
        successes = sum(r["success"] for r in group)
        cost = sum(r["cost_usd"] for r in group)
        stops = Counter(r["stop_reason"] for r in group)
        table.append({
            "policy": LABEL.get(policy, policy), "runs": len(runs), "trajectories": len(group),
            "questions": len(questions), "successes": successes,
            "pass@1": round(mean(per_run), 3),
            "pass@1_sd_over_runs": round(statistics.stdev(per_run), 3) if len(per_run) > 1 else 0.0,
            f"pass@{len(runs)}": round(len(solved_any) / len(questions), 3) if questions else 0.0,
            "mean_prompt_tokens": round(mean(r["prompt_tokens"] for r in group)),
            "mean_completion_tokens": round(mean(r["completion_tokens"] for r in group)),
            "total_prompt_tokens": sum(r["prompt_tokens"] for r in group),
            "total_completion_tokens": sum(r["completion_tokens"] for r in group),
            "mean_peak_context": round(mean(r["peak_context_tokens"] for r in group)),
            "max_peak_context": max(r["peak_context_tokens"] for r in group),
            "mean_steps": round(mean(r["steps"] for r in group), 1),
            "mean_wall_clock_s": round(mean(r["wall_clock_s"] for r in group), 1),
            "total_cost_usd": round(cost, 4),
            "cost_per_success_usd": round(cost / successes, 5) if successes else "",
            "stop_reasons": "; ".join(f"{k}={v}" for k, v in stops.most_common()),
            "cache_hits": sum(r["cache_hits"] for r in group),
            "models": "+".join(sorted({m for r in group for m in r["models"].split("+") if m})),
        })
    return table


def question_table(rows: list[dict]) -> list[dict]:
    policies = sorted({r["policy"] for r in rows}, key=lambda p: (ORDER.index(p) if p in ORDER else 99, p))
    table = []
    for task in sorted({r["task"] for r in rows}):
        line = {"question": task}
        for policy in policies:
            group = [r for r in rows if r["policy"] == policy and r["task"] == task]
            line[LABEL.get(policy, policy)] = f"{sum(r['success'] for r in group)}/{len(group)}"
        table.append(line)
    return table


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def markdown(rows: list[dict]) -> str:
    keys = list(rows[0])
    lines = ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
    lines += ["| " + " | ".join(str(r[k]) for k in keys) + " |" for r in rows]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--logs", type=Path, default=HERE / "logs")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--all", action="store_true", help="use every run directory, not only the newest per policy")
    args = parser.parse_args()

    rows = collect(args.logs, args.all)
    if not rows:
        raise SystemExit(f"no run directories in {args.logs}")
    args.out.mkdir(parents=True, exist_ok=True)
    policies, questions = policy_table(rows), question_table(rows)
    write_csv(args.out / "all_trajectories.csv", rows)
    write_csv(args.out / "results_table.csv", policies)
    write_csv(args.out / "per_question.csv", questions)
    (args.out / "results_table.md").write_text(
        "# Task 1 results (explore suite, 8000-token window)\n\n" + markdown(policies) + "\n", encoding="utf-8")
    (args.out / "per_question.md").write_text(
        "# Successes per question (successful runs / runs)\n\n" + markdown(questions) + "\n", encoding="utf-8")

    print(markdown(policies))
    print()
    print(markdown(questions))
    if any(r["cache_hits"] for r in rows):
        print("\nWARNING: some calls were answered from .llm_cache - those runs are not fresh measurements. "
              "Re-run them with --cache-mode off.")
    if any(r["models"] and "fake" in r["models"] for r in rows):
        print("\nWARNING: some runs used the fake model - those numbers are not measurements.")


if __name__ == "__main__":
    main()
