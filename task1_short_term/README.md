# Task 1 – Short-term memory (explore suite, 8,000-token window)

## Files

| File | What it is |
|---|---|
| `policies.py` | P1 `sliding_window`, P2 `observation_shaping`, P3 `compaction` (P0 `full_replay` is the provided baseline) |
| `test_policies.py` | offline tests with the fake model (free) |
| `run_task1.sh` | reproduces every number: `check`, `measure`, `collect`, `analyze` |
| `analyze.py` | results table (success, pass@1, pass@3, tokens, peak context, steps, wall-clock, cost) |
| `budget_breakdown.py` | context budget breakdown at the start and end of a long trajectory |
| `compaction_report.py` | what each compaction dropped, and whether the agent needed it |
| `logs/` | the run directories our numbers come from (workspaces removed) |
| `results/` | `results_table.*`, `per_question.*`, `all_trajectories.csv`, `budget_breakdown.*`, `compaction_report.md`, raw runner results `results_*.json` |

We did **not** change `mini_agent/` or `tools.py`. All policies plug into the `ContextPolicy` seam.

## The four policies

| Policy | What is sent to the model | Permanent? |
|---|---|---|
| P0 `full_replay` | everything | – |
| P1 `sliding_window` | system prompt + task + the last `keep_last=4` steps. **Dropped:** all assistant messages and tool results of older steps. Cut on step boundaries (a tool call never loses its result). Guard: if the window is still above 7,600 tokens, the oldest steps of the window are dropped too, but the newest step is always kept | no (copy) |
| P2 `observation_shaping` | every step, but each tool result rewritten as short plain text: no JSON escaping, no line-number padding, no blank lines; `list_files` grouped per folder; `search_code` grouped per file; `run_command` = exit code + last 25 lines. Duplicate reads of the same file range → older copy replaced by a pointer. Caps: last 2 steps share 9,000 chars per step, older results 600 chars each; guard lowers older caps to 250 → 100 chars if the request is still above 7,600 tokens | no (copy) |
| P3 `compaction` | above 5,500 tokens the model writes a summary with **STATE / NEXT STEPS / LEARNINGS** (missing fields are added and counted). Everything before is deleted in place. A start instruction tells the agent to keep confirmed findings in its notes file (`notes_write`); after every compaction the notes file is **read from disk** and put back into the context (scratchpad survives) | yes (`messages[:] = ...`) |

Every compaction is logged in `llm.jsonl` (`"type": "compaction"`) with the dropped messages, the summary and the notes. The summary call is logged with `"tag": "compaction"` and counted in the task's tokens and cost.

## How to reproduce every number

From the lab root folder (`agentic_se_lab2/`), in the university network or VPN, with `.env` containing the gateway key:

```bash
uv sync
./task1_short_term/run_task1.sh check     # free: tests + fake-model smoke test
./task1_short_term/run_task1.sh measure   # 4 policies x 7 questions x 3 runs, --cache-mode off, openai.gpt-6-luna
./task1_short_term/run_task1.sh collect   # copies runs/task1/ -> task1_short_term/logs/ (without workspaces)
./task1_short_term/run_task1.sh analyze   # writes everything in task1_short_term/results/
```

The exact runner command per policy (what `measure` runs):

```bash
uv run python -m mini_agent.runner explore --policy <policy> --runs 3 --cache-mode off \
    --extra-modules task1_short_term/policies.py --run-dir runs/task1 --out runs/task1/results_<policy>.json
```

`analyze.py`, `budget_breakdown.py` and `compaction_report.py` only read `task1_short_term/logs/`, so every table can be recomputed from the submitted logs alone.

- Model: `openai.gpt-6-luna` (default from `.env`), context limit 8,000 tokens (runner default for explore).
- Runs: **3 runs per policy**, 7 questions each = 21 trajectories per policy, 84 in total.
- All measured runs with `--cache-mode off` (`analyze.py` warns if a call came from the cache).
- Token counts in the budget breakdown are the local tiktoken counts from the log (the ones the 8,000 window uses); the gateway bills slightly different numbers (`usage.prompt_tokens`). Costs come from `usage.cost_usd` in the logs.

## Results

Fill in from `results/results_table.md` and `results/per_question.md` after `analyze`.

TODO: paste the results table here.

## Budget breakdown

From `results/budget_breakdown.md` (longest trajectory per policy, first call vs. last call).

TODO: 2–3 sentences: what dominates at the start (tool schemas + system prompt), what dominates at the end (tool observations under P0).

## Analysis

TODO (use `results/compaction_report.md`):
1. **Compaction loss:** one compaction event, three concrete facts that were in the transcript before and are gone afterwards; did the agent need them (re-fetched later? part of the correct answer?), and how we found out.
2. **P2 vs. P3:** when does P2 win and why; is there a question where P1 wins (`results/per_question.md`).
3. **Lecture 5 claim** ("better curation is cheaper and better"): compare success and tokens/cost of P0 with P1–P3. Say if the difference is bigger than the run-to-run noise (pass@1 standard deviation over the 3 runs).
