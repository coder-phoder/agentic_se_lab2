"""Task 1 - context budget breakdown: where do the tokens of one call go?

For one trajectory (one task directory with an llm.jsonl), takes the FIRST agent call (start) and the
LAST agent call (end; this is the refused call if the run hit the context limit) and splits the
request into:

    system_prompt          the agent's system prompt
    tool_schemas           the JSON schemas of the tools (sent with every call)
    task_and_instructions  the task prompt (+ the P3 scratchpad instruction)
    scratchpad_notes       notes re-injected by P3, and notes_read / notes_write calls and results
    compaction_summary     the summary that replaced the history (P3)
    tool_observations      everything the tools returned (except notes)
    conversation_history   the agent's own earlier messages and tool calls

Token numbers are the local tiktoken counts the log stores for every message (the same counts the
8000-token window is measured with), not the gateway's billed counts.

Usage:
    python task1_short_term/budget_breakdown.py                       # longest trajectory per policy
    python task1_short_term/budget_breakdown.py --task-dir task1_short_term/logs/<run>/<task>
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN_RE = re.compile(r"^explore_(?P<policy>.+)_none_react_(?P<stamp>\d{8}_\d{6})_run(?P<run>\d+)$")
CATEGORIES = ["system_prompt", "tool_schemas", "task_and_instructions", "scratchpad_notes",
              "compaction_summary", "tool_observations", "conversation_history"]
NOTES_TOOLS = {"notes_read", "notes_write"}


def read_log(path: Path) -> list[dict]:
    entries = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                entries.append(json.loads(line))
    return entries


def agent_calls(entries: list[dict]) -> list[dict]:
    """Calls of the agent loop (tag stepN), including a refused call; not the compaction side calls."""
    return [e for e in entries if e.get("type") in ("call", "refused") and str(e.get("tag", "")).startswith("step")]


def breakdown(entry: dict) -> dict[str, int]:
    """Tokens per category for one logged request."""
    result = {c: 0 for c in CATEGORIES}
    result["tool_schemas"] = entry.get("tools_tokens", 0)
    messages = entry.get("messages") or []
    names: dict[str, str] = {}
    for m in messages:
        for call in m.get("tool_calls") or []:
            names[call.get("id")] = call.get("function", {}).get("name", "")
    for index, info in enumerate(entry.get("message_tokens", [])):
        kind, role, tokens = info.get("kind", ""), info.get("role", ""), info.get("tokens", 0)
        message = messages[index] if index < len(messages) else {}
        if kind == "system":
            category = "system_prompt"
        elif kind in ("task", "memory", "policy_note"):
            category = "task_and_instructions"
        elif kind == "scratchpad":
            category = "scratchpad_notes"
        elif kind == "summary":
            category = "compaction_summary"
        elif role == "assistant":
            calls = [c.get("function", {}).get("name") for c in message.get("tool_calls") or []]
            category = "scratchpad_notes" if calls and all(c in NOTES_TOOLS for c in calls) \
                else "conversation_history"
        elif role == "tool" and names.get(message.get("tool_call_id")) in NOTES_TOOLS:
            category = "scratchpad_notes"
        else:
            category = "tool_observations"
        result[category] += tokens
    return result


def longest_trajectories(logs: Path) -> dict[str, Path]:
    """policy -> task directory with the most agent calls (ties: highest peak context)."""
    best: dict[str, tuple] = {}
    for run_dir in sorted(p for p in logs.iterdir() if p.is_dir()):
        match = RUN_RE.match(run_dir.name)
        if not match:
            continue
        for task_dir in sorted(p for p in run_dir.iterdir() if (p / "llm.jsonl").is_file()):
            calls = len(agent_calls(read_log(task_dir / "llm.jsonl")))
            result = json.loads((task_dir / "result.json").read_text()) if (task_dir / "result.json").is_file() else {}
            key = (calls, result.get("peak_context_tokens", 0))
            if match["policy"] not in best or key > best[match["policy"]][0]:
                best[match["policy"]] = (key, task_dir)
    return {policy: value[1] for policy, value in sorted(best.items())}


def describe(task_dir: Path) -> list[dict]:
    entries = agent_calls(read_log(task_dir / "llm.jsonl"))
    if not entries:
        return []
    match = RUN_RE.match(task_dir.parent.name)
    rows = []
    for point, entry in (("start", entries[0]), ("end", entries[-1])):
        parts = breakdown(entry)
        total = sum(parts.values())
        for category in CATEGORIES:
            rows.append({"policy": match["policy"] if match else "?", "run": match["run"] if match else "?",
                         "task": task_dir.name, "point": point, "call": entry.get("tag"),
                         "refused": entry.get("type") == "refused", "category": category,
                         "tokens": parts[category], "share": round(parts[category] / total, 3) if total else 0,
                         "total": total})
    return rows


def write_outputs(rows: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "budget_breakdown.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out_dir / "budget_breakdown.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")

    lines = ["# Context budget breakdown (local tiktoken counts, as used for the 8000-token window)", ""]
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault((row["policy"], row["run"], row["task"]), []).append(row)
    for (policy, run, task), group in groups.items():
        start = {r["category"]: r for r in group if r["point"] == "start"}
        end = {r["category"]: r for r in group if r["point"] == "end"}
        any_end = next(iter(end.values()))
        lines += [f"## {policy} - run {run} - {task}", "",
                  f"start = {next(iter(start.values()))['call']}, end = {any_end['call']}"
                  + (" (REFUSED: did not fit into the window)" if any_end["refused"] else ""), "",
                  "| component | start tokens | start % | end tokens | end % |", "|---|---:|---:|---:|---:|"]
        for category in CATEGORIES:
            s, e = start[category], end[category]
            lines.append(f"| {category} | {s['tokens']} | {s['share'] * 100:.1f} | {e['tokens']} | "
                         f"{e['share'] * 100:.1f} |")
        start_total = next(iter(start.values()))["total"]
        lines += [f"| **total** | **{start_total}** | 100 | "
                  f"**{any_end['total']}** | 100 |", ""]
    (out_dir / "budget_breakdown.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--logs", type=Path, default=HERE / "logs")
    parser.add_argument("--task-dir", type=Path, action="append",
                        help="a task directory (run_dir/<task_id>); repeatable. Default: longest per policy")
    parser.add_argument("--out", type=Path, default=HERE / "results")
    args = parser.parse_args()

    task_dirs = args.task_dir or list(longest_trajectories(args.logs).values())
    rows = [row for task_dir in task_dirs for row in describe(task_dir)]
    if not rows:
        raise SystemExit(f"no agent calls found (logs: {args.logs})")
    write_outputs(rows, args.out)
    for task_dir in task_dirs:
        print(f"breakdown of {task_dir}")
    print(f"-> {args.out / 'budget_breakdown.md'}")


if __name__ == "__main__":
    main()
