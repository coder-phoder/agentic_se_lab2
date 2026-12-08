"""Task 1 - what did compaction lose, and did the agent need it?

For every compaction event in the P3 logs (llm.jsonl entries with "type": "compaction"), this script
lists concrete facts that were in the dropped transcript but are in NEITHER the summary NOR the notes
that survived, and then checks the evidence whether the agent needed them:

  re-fetched later   the agent read/searched that file again after the compaction (it had to get the
                     information back: the loss cost extra steps and tokens)
  in correct answer  the fact is part of the expected answer (answers.json)
  in submission      the fact made it into the submitted answer anyway

"Facts" are things that can be checked mechanically: file paths, registry names (@register("...")),
issue ids, dotted config keys and versions (name:x.y). Read the summary and the dropped messages
yourself as well (both are printed into the report) to pick your three examples for the video.

    python task1_short_term/compaction_report.py            # every compaction event
    python task1_short_term/compaction_report.py --max-events 5
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from budget_breakdown import RUN_RE, read_log

HERE = Path(__file__).resolve().parent
ANSWERS = HERE.parent / "environment" / "suites" / "explore" / "answers.json"

FACT_PATTERNS = [
    re.compile(r"(?:src|tests|docs|tools)/[\w/.-]+\.(?:py|md|toml)"),   # file paths
    re.compile(r"@register\(\s*[\"']([\w.-]+)[\"']"),                    # registry names
    re.compile(r"ISSUE-\d+"),                                             # issue ids
    re.compile(r"\b[a-z_]+\.[a-z_]+(?:\.[a-z_]+)*:\d+\.\d+\b"),         # qualified name:version
]


def facts_in(text: str) -> set[str]:
    found: set[str] = set()
    for pattern in FACT_PATTERNS:
        for match in pattern.finditer(text):
            found.add(match.group(1) if match.groups() else match.group(0))
    return found


def later_tool_text(entries: list[dict], index: int) -> str:
    """Arguments of every tool call the agent made after entry `index`."""
    parts = []
    for entry in entries[index + 1:]:
        if entry.get("type") == "call" and str(entry.get("tag", "")).startswith("step"):
            for call in (entry.get("response") or {}).get("tool_calls") or []:
                if call.get("function", {}).get("name") in ("submit", "notes_write"):
                    continue  # writing the answer or the notes is not fetching the information again
                parts.append(call.get("function", {}).get("arguments", ""))
    return "\n".join(parts)


def report(logs: Path, max_events: int, facts_per_event: int) -> str:
    answers = json.loads(ANSWERS.read_text(encoding="utf-8")) if ANSWERS.is_file() else {}
    lines = ["# Compaction loss report (P3)", ""]
    events = 0
    for run_dir in sorted(p for p in logs.iterdir() if p.is_dir()):
        match = RUN_RE.match(run_dir.name)
        if not match or match["policy"] != "compaction":
            continue
        for task_dir in sorted(p for p in run_dir.iterdir() if (p / "llm.jsonl").is_file()):
            entries = read_log(task_dir / "llm.jsonl")
            result = json.loads((task_dir / "result.json").read_text()) if (task_dir / "result.json").is_file() else {}
            expected = {str(a) for a in answers.get(task_dir.name, [])}
            submitted = json.dumps(result.get("submitted"))
            for index, entry in enumerate(entries):
                if entry.get("type") != "compaction":
                    continue
                events += 1
                if events > max_events:
                    continue
                dropped_text = "\n".join((m.get("content") or "") + json.dumps(m.get("tool_calls") or [])
                                         for m in entry.get("dropped_messages", []))
                kept_text = (entry.get("summary") or "") + "\n" + (entry.get("notes") or "")
                lost = sorted(facts_in(dropped_text) - facts_in(kept_text))
                later = later_tool_text(entries, index)
                lines += [f"## {run_dir.name} / {task_dir.name} - compaction {entry.get('compaction')} "
                          f"(before {entry.get('tag')})", "",
                          f"- task success: {result.get('success')}, steps: {result.get('steps')}, "
                          f"stop: {result.get('stop_reason')}",
                          f"- context before: {entry.get('context_before')} tokens, dropped messages: "
                          f"{len(entry.get('dropped_messages', []))}, missing summary fields: "
                          f"{entry.get('missing_fields')}",
                          f"- facts in dropped transcript: {len(facts_in(dropped_text))}, kept in summary/notes: "
                          f"{len(facts_in(dropped_text) & facts_in(kept_text))}, lost: {len(lost)}", ""]
                if lost:
                    lines += ["| lost fact | re-fetched later | in correct answer | in submission |",
                              "|---|---|---|---|"]
                    ranked = sorted(lost, key=lambda f: (f not in expected, f not in later, f))
                    for fact in ranked[:facts_per_event]:
                        lines.append(f"| `{fact}` | {'yes' if fact in later else 'no'} | "
                                     f"{'yes' if fact in expected else 'no'} | "
                                     f"{'yes' if fact in submitted else 'no'} |")
                    lines.append("")
                lines += ["<details><summary>summary that survived</summary>", "", "```",
                          entry.get("summary") or "", "```", "", "notes that survived:", "", "```",
                          entry.get("notes") or "(empty)", "```", "</details>", ""]
    if events > max_events:
        lines.append(f"_{events - max_events} more compaction events not shown (use --max-events)._")
    if not events:
        lines.append("No compaction events found: did the P3 runs ever exceed the threshold?")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--logs", type=Path, default=HERE / "logs")
    parser.add_argument("--out", type=Path, default=HERE / "results" / "compaction_report.md")
    parser.add_argument("--max-events", type=int, default=1000)
    parser.add_argument("--facts-per-event", type=int, default=12)
    args = parser.parse_args()
    text = report(args.logs, args.max_events, args.facts_per_event)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text, encoding="utf-8")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
