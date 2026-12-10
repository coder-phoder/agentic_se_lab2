"""Task 3: price every run from its logs.

  python task3_economics/cost_report.py report    [--logs DIR ...] [--out DIR] [--review final|all]
  python task3_economics/cost_report.py breakdown [--task-dir DIR] [--out DIR]

Everything is computed from the submitted logs (llm.jsonl, memory_llm.jsonl, result.json) and pricing.json.
Cost model (Lecture 7), per successful task:  T1 model calls + T2 infrastructure + T3 retry amplification
                                              + T4 human review and rework.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

from components import COMPONENTS, read_calls, split_call, task_split
from price_check import PRICES, ROOT, call_cost

PRICING = json.loads((ROOT / "pricing.json").read_text(encoding="utf-8"))
INFRA = PRICING["infrastructure"]
STAMP = re.compile(r"_(\d{8}_\d{6})_run(\d+)$")
TASK3_CONFIGS = ["baseline_luna", "baseline_mini", "cascade_mini_luna", "cache_rolling", "cache_blocked",
                 "retry_sequential", "retry_independent"]
DEFAULT_LOGS = [ROOT / "task1_short_term" / "logs", ROOT / "task2_long_term" / "logs",
                ROOT / "task3_economics" / "logs"]
SHORT = {"system_prompt": "system", "tool_schemas": "schemas", "task_prompt": "task", "memory_notes": "memory",
         "tool_observations": "observ.", "replayed_history": "history", "output": "output"}


# ------------------------------------------------------------------------------ reading the logs

def group_of(run_dir: Path) -> str:
    """The configuration of a run folder: the Task 3 folder name, or the runner's label."""
    if run_dir.parent.name in TASK3_CONFIGS or run_dir.parent.name.startswith("task3_"):
        return run_dir.parent.name
    m = STAMP.search(run_dir.name)
    return run_dir.name[: m.start()] if m else run_dir.name


def task_row(task_dir: Path, warnings: list[str]) -> dict:
    run_dir = task_dir.parent
    res = json.loads((task_dir / "result.json").read_text(encoding="utf-8"))
    cost = prompt = cached = replayed = n_calls = 0
    models = set()
    for rec in read_calls(task_dir / "llm.jsonl"):
        n_calls += 1
        models.add(rec["model"])
        if rec.get("from_cache"):
            replayed += 1                      # never sent to the gateway: costs 0
            continue
        u = rec["usage"]
        if rec["model"] not in PRICES:
            warnings.append(f"unknown model {rec['model']} in {task_dir}: priced as 0")
            continue
        cost += call_cost(rec["model"], u["prompt_tokens"], u.get("cached_prompt_tokens", 0), u["completion_tokens"])
        prompt += u["prompt_tokens"]
        cached += u.get("cached_prompt_tokens", 0)
    mem_cost = 0.0
    for rec in read_calls(run_dir / "memory_llm.jsonl"):      # Task 2 memories make their own model calls
        if str(rec.get("tag", "")).startswith(task_dir.name + ":") and not rec.get("from_cache"):
            u = rec["usage"]
            mem_cost += call_cost(rec["model"], u["prompt_tokens"], u.get("cached_prompt_tokens", 0),
                                  u["completion_tokens"])
    stats = res.get("policy_stats") or {}
    m = STAMP.search(run_dir.name)
    return {"config": group_of(run_dir), "run": run_dir.name, "stamp": m.group(1) if m else "",
            "task": res.get("task_id", task_dir.name), "models": "+".join(sorted(models)),
            "success": bool(res.get("success") or (res.get("check") or {}).get("success")),
            "attempts": int(stats.get("attempts", 1)), "escalated": stats.get("escalated"),
            "steps": res.get("steps", 0), "calls": n_calls, "replayed_calls": replayed,
            "wall_clock_s": float(res.get("wall_clock_s", 0.0)), "prompt_tokens": prompt, "cached_tokens": cached,
            "agent_cost": cost, "memory_cost": mem_cost, "cost": cost + mem_cost,
            "task_dir": str(task_dir)}


def collect(roots: list[Path]) -> tuple[list[dict], list[str]]:
    rows, warnings = [], []
    for root in roots:
        for result_file in sorted(Path(root).rglob("result.json")):
            if (result_file.parent / "llm.jsonl").exists():
                rows.append(task_row(result_file.parent, warnings))
    for config in {r["config"] for r in rows if r["config"] in TASK3_CONFIGS or r["config"].startswith("task3_")}:
        newest = max(r["stamp"] for r in rows if r["config"] == config)   # a re-run replaces the old one
        rows = [r for r in rows if r["config"] != config or r["stamp"] == newest]
    for config in sorted({r["config"] for r in rows}):
        rs = [r for r in rows if r["config"] == config]
        if any("fake" in r["models"] for r in rs):
            warnings.append(f"{config}: contains the fake model - not a real measurement")
        if sum(r["replayed_calls"] for r in rs):
            warnings.append(f"{config}: {sum(r['replayed_calls'] for r in rs)} calls were replayed from .llm_cache "
                            "(free, but not a new measurement) - re-run with --cache-mode off")
    return rows, sorted(set(warnings))


# ------------------------------------------------------------------------------ the four terms

def stats(rows: list[dict], review: str = "final") -> dict:
    n = len(rows)
    ok = [r for r in rows if r["success"]]
    s = len(ok)
    infra = lambda rs: sum(r["wall_clock_s"] for r in rs) / 3600 * INFRA["compute_per_hour"]
    cost_all, cost_ok = sum(r["cost"] for r in rows), sum(r["cost"] for r in ok)
    reviews = sum(r["attempts"] if review == "all" else 1 for r in rows)
    minutes = reviews * INFRA["review_minutes_per_attempt"] + (n - s) * INFRA["rework_minutes_per_failed_task"]
    human = minutes / 60 * INFRA["engineer_per_hour"]
    per = (lambda x: x / s) if s else (lambda x: None)
    t1, t2 = per(cost_ok), per(infra(ok))
    t3 = per(cost_all + infra(rows)) - t1 - t2 if s else None
    t4 = per(human)
    prompt = sum(r["prompt_tokens"] for r in rows)
    return {"n": n, "success": s, "rate": s / n if n else 0.0, "model_cost": cost_all,
            "model_per_success": per(cost_all), "T1": t1, "T2": t2, "T3": t3, "T4": t4,
            "total": None if not s else t1 + t2 + t3 + t4, "latency": sum(r["wall_clock_s"] for r in rows) / n if n else 0,
            "cached_share": sum(r["cached_tokens"] for r in rows) / prompt if prompt else 0.0,
            "escalated": sum(1 for r in rows if r["escalated"]) if any(r["escalated"] is not None for r in rows) else None,
            "attempts": sum(r["attempts"] for r in rows)}


# ------------------------------------------------------------------------------ markdown helpers

def usd(x, d=5):
    return "n/a" if x is None else f"${x:.{d}f}"


def pct(x, base):
    return "n/a" if x is None or not base else f"{(x / base - 1) * 100:+.0f}%"


def md_table(header: list[str], body: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in body]
    return "\n".join(lines) + "\n"


def by_config(rows):
    out = {}
    for r in rows:
        out.setdefault(r["config"], []).append(r)
    return out


def lever_table(groups, review, names, baseline):
    names = [n for n in names if n in groups]
    base = stats(groups[baseline], review) if baseline in groups else None
    body = []
    for n in names:
        st = stats(groups[n], review)
        esc = "-" if st["escalated"] is None else f"{st['escalated']}/{st['n']}"
        body.append([n + (" (baseline)" if n == baseline else ""), st["n"], f"{st['success']}/{st['n']} ({st['rate']:.0%})",
                     usd(st["model_per_success"]), "-" if n == baseline or not base else pct(st["model_per_success"], base["model_per_success"]),
                     usd(st["total"], 2), f"{st['latency']:.1f}", f"{st['cached_share']:.0%}", esc])
    return md_table(["configuration", "task runs", "success", "model $ / success", "vs baseline",
                     "full $ / success (T1-T4)", "latency s / task", "cached share", "escalated"], body)


def write_reports(rows, warnings, out: Path, review: str):
    out.mkdir(parents=True, exist_ok=True)
    groups = by_config(rows)
    fields = [k for k in rows[0] if k != "task_dir"] if rows else []
    with open(out / "trajectories.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    # groups.md: every configuration, the four terms per successful task
    body = []
    for name, rs in groups.items():
        st = stats(rs, review)
        body.append([name, st["n"], f"{st['success']}/{st['n']}", usd(st["model_per_success"]), usd(st["T1"]), usd(st["T2"], 6),
                     usd(st["T3"]), usd(st["T4"], 2), usd(st["total"], 2)])
    (out / "groups.md").write_text(
        f"# All configurations: cost per successful task (review = {review})\n\n"
        + md_table(["configuration", "task runs", "success", "model $ / success", "T1 model calls", "T2 infrastructure",
                    "T3 retry amplification", "T4 human review + rework", "total $ / success"], body), encoding="utf-8")

    # components.md: share of the model cost per component
    body = []
    for name, rs in groups.items():
        tot = {c: 0.0 for c in COMPONENTS}
        for r in rs:
            td = Path(r["task_dir"])
            for c, (_, usd_c) in task_split(td, td.parent).items():
                tot[c] += usd_c
        total = sum(tot.values()) or 1.0
        body.append([name] + [f"{100 * tot[c] / total:.1f}%" for c in COMPONENTS] + [usd(total, 4)])
    (out / "components.md").write_text(
        "# Share of the model cost per component\n\nCached tokens are a prefix of the request (tool schemas first, then the "
        "messages in order); local token counts are scaled to the tokens the gateway billed.\n\n"
        + md_table(["configuration"] + [SHORT[c] for c in COMPONENTS] + ["model $ total"], body), encoding="utf-8")

    # levers.md
    text = "# The levers\n\nSuccess = task runs whose final project passed the check. All numbers are priced from the logs " \
           "with pricing.json.\n\n"
    text += "## Lever 1: cascade (weak model first, stronger model on a signal the agent can see)\n\n"
    text += lever_table(groups, review, ["baseline_luna", "baseline_mini", "cascade_mini_luna"], "baseline_luna")
    text += "\n## Lever 2: prefix caching (sliding window that moves every step vs. in blocks)\n\n"
    text += lever_table(groups, review, ["cache_rolling", "cache_blocked"], "cache_rolling")
    t1 = [g for g in groups if g.startswith("explore_")]
    t2 = [g for g in groups if g.startswith("sequence_")]
    text += "\n## Lever 3 (no new runs): context policies of Task 1, priced\n\n"
    text += lever_table(groups, review, sorted(t1), "explore_full_replay_none_react")
    text += "\n## Lever 3 (no new runs): memories of Task 2, priced (memory-model calls included)\n\n"
    text += lever_table(groups, review, sorted(t2), "sequence_full_replay_none_react")
    (out / "levers.md").write_text(text, encoding="utf-8")

    # retry.md
    retry = [g for g in ("retry_sequential", "retry_independent") if g in groups]
    if retry:
        tasks = sorted({r["task"] for g in retry for r in groups[g]})
        ref = [r for r in groups.get("baseline_mini", []) if r["task"] in tasks]
        body = []
        for name, rs in [("one attempt alone (baseline_mini, 30 steps)", ref)] + [(g, groups[g]) for g in retry]:
            if not rs:
                continue
            st = stats(rs, review)
            body.append([name, len(rs), f"{st['success']}/{len(rs)} ({st['rate']:.0%})", st["attempts"], usd(st["model_cost"], 4),
                         usd(st["model_cost"] / len(rs), 5), usd(st["model_per_success"]), f"{st['latency']:.1f}"])
        (out / "retry.md").write_text(
            "# Retry measurement: same context vs. fresh start\n\n"
            f"Tasks (the bench tasks the weak model failed in at least one baseline run): {', '.join(tasks)}\n\n"
            "Up to 3 attempts of 15 steps. After every attempt the hidden check (the oracle, a measurement instrument; "
            "the agent never sees it) decides whether the attempt failed. With the oracle, independent attempts measure pass@3.\n\n"
            + md_table(["mode", "task runs", "solved", "attempts used", "model $ total", "model $ / task run",
                        "model $ / success", "latency s / task"], body), encoding="utf-8")

    # cost_model.md
    (out / "cost_model.md").write_text(f"""# The cost model (Lecture 7), as computed here

cost per successful task = T1 + T2 + T3 + T4

- **T1 model calls, net of caching (measured).** Every call is priced from the tokens the gateway reported:
  (prompt - cached) x input + cached x cached input + output x output price, prices from pricing.json. A call replayed from
  .llm_cache costs 0. T1 is the cost of the successful task runs divided by the number of successes. Task 2 memory-model
  calls (memory_llm.jsonl) and Task 1 compaction calls are included.
- **T2 tools and infrastructure (time measured, price estimated).** Wall-clock hours of the successful runs x
  ${INFRA['compute_per_hour']}/h (compute).
- **T3 retry amplification (measured).** What failed runs and failed attempts add per success:
  (T1 + T2 of ALL runs) / successes - (T1 + T2).
- **T4 human review and rework (estimated).** {INFRA['review_minutes_per_attempt']} min review per reviewed attempt +
  {INFRA['rework_minutes_per_failed_task']} min rework per task that fails in the end, at ${INFRA['engineer_per_hour']}/h, divided by successes.
  Reviewed attempts in this report: **{'every attempt' if review == 'all' else 'the final output of every task run (for a cascade the last model, for retries the last attempt)'}**.

Estimated, not measured: the compute price, the engineer rate and the review and rework minutes (shared estimates from pricing.json).
""", encoding="utf-8")

    st_all = {n: stats(rs, review) for n, rs in groups.items()}
    print(md_table(["configuration", "task runs", "success", "model $/success", "T4 $/success", "total $/success"],
                   [[n, s["n"], f"{s['success']}/{s['n']}", usd(s["model_per_success"]), usd(s["T4"], 2), usd(s["total"], 2)]
                    for n, s in st_all.items()]))
    for w in warnings:
        print("WARNING:", w)
    print(f"written to {out}")


# ------------------------------------------------------------------------------ one trajectory

COLORS = {"system_prompt": "#8a8a8a", "tool_schemas": "#b0b0b0", "task_prompt": "#c9c9c9", "memory_notes": "#7a5cc7",
          "tool_observations": "#e0a83a", "replayed_history": "#c8452c", "output": "#4aa88a"}


def breakdown(task_dir: Path, out: Path):
    calls, per_call = list(read_calls(task_dir / "llm.jsonl")), []
    for rec in calls:
        whole = "memory_notes" if rec.get("tag") == "compaction" else None
        sp = split_call(rec, whole)
        per_call.append((rec["usage"], sp, sum(v[1] for v in sp.values())))
    out.mkdir(parents=True, exist_ok=True)
    name = f"{task_dir.parent.name}__{task_dir.name}"[-80:]
    lines, cum = [], 0.0
    for i, (u, sp, c) in enumerate(per_call, 1):
        cum += c
        lines.append([i, u["prompt_tokens"], u.get("cached_prompt_tokens", 0)] + [f"{sp[k][0]:.0f}" for k in COMPONENTS]
                     + [f"${c:.6f}", f"${cum:.6f}"])
    (out / f"breakdown_{name}.md").write_text(
        f"# Cost breakdown of one trajectory\n\n`{task_dir}`\n\nBilled tokens per component and call.\n\n"
        + md_table(["call", "prompt", "cached"] + [SHORT[c] for c in COMPONENTS] + ["call $", "cumulative $"], lines),
        encoding="utf-8")

    W, H, L, B, T = 900, 420, 70, 60, 40                      # simple stacked-bar SVG, no libraries
    totals = [sum(v[0] for v in sp.values()) for _, sp, _ in per_call]
    ymax = max(totals) * 1.1 or 1
    bw = (W - L - 20) / len(per_call)
    cumul, run = [], 0.0
    for _, _, c in per_call:
        run += c
        cumul.append(run)
    cmax = cumul[-1] or 1
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
           f'<rect width="{W}" height="{H}" fill="white"/>',
           f'<text x="{L}" y="20" font-size="14">Billed tokens per call by component, and cumulative cost</text>']
    for i, (_, sp, _) in enumerate(per_call):
        y = H - B
        for c in COMPONENTS:
            h = sp[c][0] / ymax * (H - B - T)
            y -= h
            svg.append(f'<rect x="{L + i * bw + 1:.1f}" y="{y:.1f}" width="{max(bw - 2, 1):.1f}" height="{h:.1f}" fill="{COLORS[c]}"/>')
    pts = " ".join(f"{L + (i + .5) * bw:.1f},{H - B - cumul[i] / cmax * (H - B - T):.1f}" for i in range(len(per_call)))
    svg.append(f'<polyline points="{pts}" fill="none" stroke="black" stroke-width="2"/>')
    svg.append(f'<text x="{W - 150}" y="{T - 5}">cumulative: ${cmax:.5f}</text>')
    for k in range(5):
        v = ymax * k / 4
        yy = H - B - v / ymax * (H - B - T)
        svg.append(f'<text x="5" y="{yy + 4:.0f}">{v:,.0f}</text><line x1="{L - 4}" x2="{L}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#555"/>')
    svg.append(f'<text x="{L}" y="{H - 38}">call (in order)   y = billed prompt + output tokens</text>')
    for j, c in enumerate(COMPONENTS):
        svg.append(f'<rect x="{L + j * 118}" y="{H - 24}" width="10" height="10" fill="{COLORS[c]}"/>'
                   f'<text x="{L + j * 118 + 14}" y="{H - 15}">{SHORT[c]}</text>')
    svg.append("</svg>")
    (out / f"breakdown_{name}.svg").write_text("\n".join(svg), encoding="utf-8")
    print(f"trajectory with {len(per_call)} calls, cumulative ${cmax:.6f}\nwritten: {out / ('breakdown_' + name + '.md')} and .svg")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["report", "breakdown"])
    ap.add_argument("--logs", nargs="*", type=Path, default=DEFAULT_LOGS)
    ap.add_argument("--out", type=Path, default=ROOT / "task3_economics" / "results")
    ap.add_argument("--review", choices=["final", "all"], default="final")
    ap.add_argument("--task-dir", type=Path, help="breakdown: one task folder (default: the longest trajectory)")
    a = ap.parse_args()
    rows, warnings = collect([p for p in a.logs if p.exists()])
    if not rows:
        raise SystemExit("no run directories found (did you run `run_task3.py collect`?)")
    if a.command == "report":
        write_reports(rows, warnings, a.out, a.review)
        longest = max((r for r in rows if r["attempts"] == 1), key=lambda r: r["calls"])
        breakdown(Path(longest["task_dir"]), a.out)
    else:
        task_dir = a.task_dir or Path(max((r for r in rows if r["attempts"] == 1), key=lambda r: r["calls"])["task_dir"])
        breakdown(task_dir, a.out)


if __name__ == "__main__":
    main()
