"""Task 1 - extra numbers used in the README analysis, computed from logs/ only.

    python task1_short_term/extra_stats.py      -> results/extra_stats.md + results/extra_stats.json

1. successes per run and policy (how stable a policy is between runs)
2. share of prompt tokens the gateway served from its prompt cache, per policy
3. tokens, steps and cost per question on the questions EVERY policy solved in every run
4. read_file calls and repeated reads (same path + start line read again in the same trajectory)
5. P3 compaction statistics: compactions, missing summary fields, scratchpad restored, notes written

Like analyze.py it uses only the newest evaluation per policy (--all: every run directory).
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from analyze import LABEL, ORDER, collect
from budget_breakdown import RUN_RE, read_log

HERE = Path(__file__).resolve().parent


def order(policies):
    return sorted(policies, key=lambda p: (ORDER.index(p) if p in ORDER else 99, p))


def tool_stats(logs: Path, keep: set[tuple]) -> dict:
    """read_file calls, repeated reads and notes_write per policy (agent calls only)."""
    out: dict = defaultdict(lambda: {"read_file": 0, "repeated_reads": 0, "trajectories_with_notes_write": 0,
                                      "per_question": defaultdict(lambda: [0, 0])})
    for run_dir in sorted(p for p in logs.iterdir() if p.is_dir()):
        match = RUN_RE.match(run_dir.name)
        if not match or (match["policy"], match["stamp"]) not in keep:
            continue
        for task_dir in sorted(p for p in run_dir.iterdir() if (p / "llm.jsonl").is_file()):
            seen, wrote_notes = set(), False
            stats = out[match["policy"]]
            for entry in read_log(task_dir / "llm.jsonl"):
                if entry.get("type") != "call" or not str(entry.get("tag", "")).startswith("step"):
                    continue
                for call in (entry.get("response") or {}).get("tool_calls") or []:
                    name = call["function"]["name"]
                    wrote_notes |= name == "notes_write"
                    if name != "read_file":
                        continue
                    try:
                        args = json.loads(call["function"]["arguments"] or "{}")
                    except json.JSONDecodeError:
                        continue
                    key = (args.get("path"), args.get("start_line", 1))
                    stats["read_file"] += 1
                    stats["per_question"][task_dir.name][1] += 1
                    if key in seen:
                        stats["repeated_reads"] += 1
                        stats["per_question"][task_dir.name][0] += 1
                    seen.add(key)
            stats["trajectories_with_notes_write"] += wrote_notes
    return out


def compaction_stats(logs: Path, keep: set[tuple]) -> dict:
    total = Counter()
    for run_dir in sorted(p for p in logs.iterdir() if p.is_dir()):
        match = RUN_RE.match(run_dir.name)
        if not match or match["policy"] != "compaction" or (match["policy"], match["stamp"]) not in keep:
            continue
        for result_file in sorted(run_dir.glob("*/result.json")):
            stats = json.loads(result_file.read_text(encoding="utf-8")).get("policy_stats") or {}
            total["trajectories"] += 1
            total["trajectories_with_compaction"] += stats.get("compactions", 0) > 0
            total["compactions"] += stats.get("compactions", 0)
            total["missing_summary_fields"] += stats.get("missing_summary_fields", 0)
            total["scratchpad_restored"] += stats.get("scratchpad_restored", 0)
    return dict(total)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--logs", type=Path, default=HERE / "logs")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()

    rows = collect(args.logs, args.all)
    if not rows:
        raise SystemExit(f"no run directories in {args.logs}")
    keep = {(r["policy"], r["stamp"]) for r in rows}
    policies = order({r["policy"] for r in rows})
    runs = sorted({r["run"] for r in rows})
    questions = sorted({r["task"] for r in rows})
    result: dict = {}

    # 1 successes per run
    result["successes_per_run"] = {p: {f"run{n}": sum(r["success"] for r in rows if r["policy"] == p and r["run"] == n)
                                       for n in runs} for p in policies}
    # 2 cache share
    result["cached_prompt_share"] = {}
    for p in policies:
        prompt = sum(r["prompt_tokens"] for r in rows if r["policy"] == p)
        cached = sum(r["cached_prompt_tokens"] for r in rows if r["policy"] == p)
        result["cached_prompt_share"][p] = {"prompt_tokens": prompt, "cached_prompt_tokens": cached,
                                            "share": round(cached / prompt, 3) if prompt else 0.0}
    # 3 questions every policy solved in every run
    always = [q for q in questions if all(r["success"] for r in rows if r["task"] == q)]
    result["always_solved_questions"] = always
    result["on_always_solved"] = {}
    for p in policies:
        group = [r for r in rows if r["policy"] == p and r["task"] in always]
        n = len(group) or 1
        result["on_always_solved"][p] = {
            "trajectories": len(group),
            "mean_prompt_tokens": round(sum(r["prompt_tokens"] for r in group) / n),
            "mean_completion_tokens": round(sum(r["completion_tokens"] for r in group) / n),
            "mean_steps": round(sum(r["steps"] for r in group) / n, 1),
            "cost_per_question_usd": round(sum(r["cost_usd"] for r in group) / n, 5)}
    # 4 reads
    tools = tool_stats(args.logs, keep)
    result["reads"] = {p: {"read_file": tools[p]["read_file"], "repeated_reads": tools[p]["repeated_reads"],
                           "trajectories_with_notes_write": tools[p]["trajectories_with_notes_write"],
                           "per_question": {q: {"repeated": v[0], "read_file": v[1]}
                                            for q, v in sorted(tools[p]["per_question"].items())}}
                       for p in policies}
    # 5 P3
    result["compaction"] = compaction_stats(args.logs, keep)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "extra_stats.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

    name = lambda p: LABEL.get(p, p)  # noqa: E731
    lines = ["# Task 1 - extra numbers (from logs/, see extra_stats.py)", "",
             "## Successes per run (of 7 questions)", "",
             "| policy | " + " | ".join(f"run {n}" for n in runs) + " |", "|---|" + "---:|" * len(runs)]
    lines += [f"| {name(p)} | " + " | ".join(str(v) for v in result["successes_per_run"][p].values()) + " |"
              for p in policies]
    lines += ["", "## Prompt tokens served from the gateway's prompt cache", "",
              "| policy | prompt tokens | cached | share |", "|---|---:|---:|---:|"]
    lines += [f"| {name(p)} | {v['prompt_tokens']} | {v['cached_prompt_tokens']} | {v['share'] * 100:.1f}% |"
              for p, v in result["cached_prompt_share"].items()]
    lines += ["", f"## On the {len(always)} questions every policy solved in every run", "",
              "Questions: " + ", ".join(always), "",
              "| policy | trajectories | mean prompt tokens | mean completion tokens | mean steps | cost per question (USD) |",
              "|---|---:|---:|---:|---:|---:|"]
    lines += [f"| {name(p)} | {v['trajectories']} | {v['mean_prompt_tokens']} | {v['mean_completion_tokens']} | "
              f"{v['mean_steps']} | {v['cost_per_question_usd']} |" for p, v in result["on_always_solved"].items()]
    lines += ["", "## read_file calls and repeated reads (same path and start line again, same trajectory)", "",
              "| policy | read_file calls | repeated | trajectories with notes_write |", "|---|---:|---:|---:|"]
    lines += [f"| {name(p)} | {v['read_file']} | {v['repeated_reads']} | {v['trajectories_with_notes_write']} |"
              for p, v in result["reads"].items()]
    lines += ["", "Per question (repeated / read_file calls):", "",
              "| question | " + " | ".join(name(p) for p in policies) + " |", "|---|" + "---:|" * len(policies)]
    for q in questions:
        cells = []
        for p in policies:
            v = result["reads"][p]["per_question"].get(q, {"repeated": 0, "read_file": 0})
            cells.append(f"{v['repeated']} / {v['read_file']}")
        lines.append(f"| {q} | " + " | ".join(cells) + " |")
    c = result["compaction"]
    lines += ["", "## P3 compaction", "",
              f"- trajectories: {c.get('trajectories', 0)}, with at least one compaction: "
              f"{c.get('trajectories_with_compaction', 0)}",
              f"- compactions: {c.get('compactions', 0)}, missing summary fields: {c.get('missing_summary_fields', 0)}",
              f"- compactions where the notes file was non-empty and re-injected (scratchpad_restored): "
              f"{c.get('scratchpad_restored', 0)}", ""]
    (args.out / "extra_stats.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
