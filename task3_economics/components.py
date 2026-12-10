"""Step 3 of cost_report: split the cost of every call into seven components.

Usage:
  python components.py table      <logs-folder>   share of cost per component, per configuration
  python components.py trajectory <task-folder>   call-by-call split of one trajectory
"""
import json
import re
import sys
from pathlib import Path

from price_check import PRICES

COMPONENTS = ["system_prompt", "tool_schemas", "task_prompt", "memory_notes",
              "tool_observations", "replayed_history", "output"]

# message kind (written by the agent into the log) -> component
KIND_TO_COMPONENT = {
    "system": "system_prompt",
    "task": "task_prompt",
    "memory": "memory_notes",
    "scratchpad": "memory_notes",
    "summary": "memory_notes",
    "policy_note": "memory_notes",   # our assumption: a note the context policy injects
    "observation": "tool_observations",
    "assistant": "replayed_history",
}


def split_call(rec, whole_call_component=None):
    """Return {component: (billed_tokens, usd)} for one call.

    1. local token counts (tools_tokens + message_tokens) are scaled to the prompt tokens the gateway billed
    2. the cached tokens are a PREFIX of the request: tool schemas first, then the messages in order
       -> the first `cached` billed tokens get the cached price, the rest the normal input price
    3. output tokens go to 'output'
    """
    u = rec["usage"]
    p = PRICES[rec["model"]]
    prompt, cached, out = u["prompt_tokens"], u.get("cached_prompt_tokens", 0), u["completion_tokens"]
    res = {c: [0.0, 0.0] for c in COMPONENTS}
    if rec.get("from_cache"):          # never sent: costs 0
        return {c: tuple(v) for c, v in res.items()}

    if whole_call_component:           # e.g. compaction / memory calls: all of the prompt is memory work
        items = [(whole_call_component, 1.0)]
    else:
        items = [("tool_schemas", float(rec.get("tools_tokens", 0)))]
        for m in rec["message_tokens"]:
            items.append((KIND_TO_COMPONENT.get(m.get("kind"), "replayed_history"), float(m["tokens"])))
    local = sum(t for _, t in items) or 1.0
    scale = prompt / local

    pos = 0.0                          # position in the billed prompt, in tokens
    for comp, t in items:
        billed = t * scale
        cached_part = max(0.0, min(pos + billed, cached) - pos)   # overlap with [0, cached)
        fresh_part = billed - cached_part
        usd = (fresh_part * p["input_per_1m"] + cached_part * p["cached_input_per_1m"]) / 1e6
        res[comp][0] += billed
        res[comp][1] += usd
        pos += billed
    res["output"][0] += out
    res["output"][1] += out * p["output_per_1m"] / 1e6
    return {c: tuple(v) for c, v in res.items()}


def read_calls(path):
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rec = json.loads(line)
                if rec.get("usage"):
                    yield rec


def task_split(task_dir, run_dir):
    """Sum of the components over one task: its llm.jsonl plus its memory_llm.jsonl calls."""
    total = {c: [0.0, 0.0] for c in COMPONENTS}
    for rec in read_calls(task_dir / "llm.jsonl"):
        whole = "memory_notes" if rec.get("tag") == "compaction" else None
        for c, (tok, usd) in split_call(rec, whole).items():
            total[c][0] += tok
            total[c][1] += usd
    for rec in read_calls(run_dir / "memory_llm.jsonl"):
        if str(rec.get("tag", "")).startswith(task_dir.name + ":"):
            for c, (tok, usd) in split_call(rec, "memory_notes").items():
                total[c][0] += tok
                total[c][1] += usd
    return total


def table(root):
    groups = {}
    for result_file in sorted(Path(root).rglob("result.json")):
        task_dir = result_file.parent
        if not (task_dir / "llm.jsonl").exists():
            continue
        g = re.sub(r"_\d{8}_\d{6}_run\d+$", "", task_dir.parent.name)
        tot = groups.setdefault(g, {c: [0.0, 0.0] for c in COMPONENTS})
        for c, (tok, usd) in task_split(task_dir, task_dir.parent).items():
            tot[c][0] += tok
            tot[c][1] += usd
    short = ["system", "schemas", "task", "memory", "observ.", "history", "output"]
    print(f"{'configuration (share of model cost, %)':<44}" + "".join(f"{s:>9}" for s in short) + f"{'total $':>10}")
    for g, tot in groups.items():
        total = sum(v[1] for v in tot.values()) or 1.0
        print(f"{g:<44}" + "".join(f"{100 * tot[c][1] / total:>9.1f}" for c in COMPONENTS) + f"{total:>10.4f}")


def trajectory(task_dir):
    task_dir = Path(task_dir)
    short = ["system", "schemas", "task", "memory", "observ.", "history", "output"]
    print(f"{'call':>4} {'prompt':>7} {'cached':>7}" + "".join(f"{s:>9}" for s in short) + f"{'call $':>10}")
    cum = 0.0
    for i, rec in enumerate(read_calls(task_dir / "llm.jsonl"), 1):
        whole = "memory_notes" if rec.get("tag") == "compaction" else None
        sp = split_call(rec, whole)
        usd = sum(v[1] for v in sp.values())
        cum += usd
        u = rec["usage"]
        print(f"{i:>4} {u['prompt_tokens']:>7} {u.get('cached_prompt_tokens', 0):>7}"
              + "".join(f"{sp[c][0]:>9.0f}" for c in COMPONENTS) + f"{usd:>10.6f}")
    print(f"cumulative cost of this trajectory: ${cum:.6f}   (columns = billed tokens per component)")


if __name__ == "__main__":
    cmd, arg = sys.argv[1], sys.argv[2]
    table(arg) if cmd == "table" else trajectory(arg)
