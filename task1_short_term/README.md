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
| `extra_stats.py` | extra numbers used in the analysis: successes per run, prompt-cache share, cost on the always-solved questions, repeated reads, P3 compaction counts |
| `logs/` | the run directories our numbers come from (workspaces removed) |
| `results/` | `results_table.*`, `per_question.*`, `all_trajectories.csv`, `budget_breakdown.*`, `compaction_report.md`, `extra_stats.*`, raw runner results `results_*.json` |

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

`analyze.py`, `budget_breakdown.py`, `compaction_report.py` and `extra_stats.py` only read `task1_short_term/logs/`, so every table can be recomputed from the submitted logs alone.

- Model: `openai.gpt-6-luna` (default from `.env`), context limit 8,000 tokens (runner default for explore).
- Runs: **3 runs per policy**, 7 questions each = 21 trajectories per policy, 84 in total.
- All measured runs with `--cache-mode off` (`analyze.py` warns if a call came from the cache).
- Token counts in the budget breakdown are the local tiktoken counts from the log (the ones the 8,000 window uses); the gateway bills slightly different numbers (`usage.prompt_tokens`). Costs come from `usage.cost_usd` in the logs.

## Results

Explore suite, 7 questions, 8,000-token window, model `openai.gpt-6-luna`, **3 runs per policy** (21 trajectories per policy, 84 in total), all with `--cache-mode off` (0 cache hits). Every column of the full table is in `results/results_table.md` / `.csv`; one row per trajectory is in `results/all_trajectories.csv`.

| Policy | Successes | pass@1 | sd of pass@1 over runs | pass@3 | Mean prompt tokens | Mean completion tokens | Mean / max peak context | Mean steps | Mean wall-clock (s) | Total cost (USD) | Cost per success (USD) | Stop reasons |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| P0 full replay | 15/21 | 0.714 | 0.0 | 0.714 | 13,394 | 435 | 5,495 / 9,411 | 4.8 | 12.9 | 0.0203 | 0.00135 | submitted=16, context_limit=5 |
| P1 sliding window | 19/21 | 0.905 | 0.082 | 1.0 | 30,498 | 1,149 | 5,101 / 7,595 | 8.5 | 23.6 | 0.0738 | 0.00389 | submitted=19, max_steps=2 |
| P2 observation shaping | 17/21 | 0.81 | 0.165 | 1.0 | 37,381 | 1,252 | 4,002 / 7,530 | 10.5 | 28.4 | 0.0852 | 0.00501 | submitted=18, max_steps=3 |
| P3 compaction + scratchpad | 16/21 | 0.762 | 0.082 | 0.857 | 36,943 | 2,683 | 4,436 / 5,480 | 13.0 | 44.0 | 0.0775 | 0.00485 | submitted=16, max_steps=5 |

pass@1 = success rate averaged over the 3 runs; pass@3 = share of questions solved in at least one of the 3 runs. Tokens and steps are per trajectory (one question, one run). Prompt and completion tokens are the gateway's billed counts. Peak context is the local tiktoken count that the 8,000-token window is checked against.

**Successes per question** (successful runs / runs, `results/per_question.md`):

| question | P0 full replay | P1 sliding window | P2 observation shaping | P3 compaction + scratchpad |
|---|---|---|---|---|
| explore_closed_todos | 3/3 | 3/3 | 3/3 | 3/3 |
| explore_dead_config | 3/3 | 3/3 | 3/3 | 3/3 |
| explore_deprecated_api | 3/3 | 3/3 | 3/3 | 3/3 |
| explore_legacy_untested | 3/3 | 3/3 | 3/3 | 3/3 |
| explore_name_mismatch | 3/3 | 3/3 | 3/3 | 3/3 |
| explore_unused_stages | 0/3 | 1/3 | 1/3 | 0/3 |
| explore_wrong_docstrings | 0/3 | 3/3 | 1/3 | 1/3 |

**Successes per run** (of 7 questions, `results/extra_stats.md`):

| Policy | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| P0 full replay | 5 | 5 | 5 |
| P1 sliding window | 6 | 6 | 7 |
| P2 observation shaping | 5 | 5 | 7 |
| P3 compaction + scratchpad | 5 | 6 | 5 |

- Five of the seven questions are solved by every policy in every run. Only `explore_unused_stages` and `explore_wrong_docstrings` separate the policies.
- P0 fails both of them in every run. Five of its six failures end with `context_limit`: the next request would have been 8,204–9,411 tokens. The sixth is a wrong answer (`explore_unused_stages`, run 1).
- P1–P3 never hit the context limit (highest peak: 7,595 tokens). Their failures are runs that used all 30 steps (`max_steps`), plus one wrong answer by P2 (`explore_unused_stages`, run 2, F1 0.783).

## Budget breakdown

Local tiktoken counts (the ones the 8,000-token window is measured with), first and last agent call of the longest trajectory per policy (`results/budget_breakdown.md`, `.csv`, `.json`). Trajectories: P0 run 3 `explore_wrong_docstrings`, P1 run 2 `explore_unused_stages`, P2 run 2 `explore_wrong_docstrings`, P3 run 3 `explore_unused_stages`.

| Component | Start (P0, step 1) | P0 end (step 7, refused) | P1 end (step 30) | P2 end (step 30) | P3 end (step 30) |
|---|---:|---:|---:|---:|---:|
| system prompt | 133 (12.4%) | 133 (1.5%) | 133 (2.4%) | 133 (1.9%) | 133 (5.0%) |
| tool schemas | 867 (80.9%) | 867 (10.1%) | 867 (15.4%) | 867 (12.5%) | 867 (32.4%) |
| task (+ P3 instruction) | 72 (6.7%) | 72 (0.8%) | 63 (1.1%) | 72 (1.0%) | 147 (5.5%) |
| scratchpad / notes | 0 | 0 | 0 | 0 | 16 (0.6%) |
| compaction summary | 0 | 0 | 0 | 0 | 431 (16.1%) |
| tool observations | 0 | 7,428 (86.2%) | 4,245 (75.5%) | 3,685 (53.1%) | 960 (35.9%) |
| conversation history | 0 | 121 (1.4%) | 314 (5.6%) | 2,181 (31.4%) | 123 (4.6%) |
| **total** | **1,072** | **8,621** | **5,622** | **6,938** | **2,677** |

At the start of every trajectory the request is about 1,070 tokens, and the fixed part dominates: the tool schemas alone are 867 tokens (81%), plus 133 for the system prompt. At the end, tool observations take over: under P0 they are 7,428 of 8,621 tokens (86%), and that is exactly why the step-7 request did not fit into the window. P2 keeps observations small (3,685 tokens after 30 steps), but its history of the agent's own messages and tool calls grows to 2,181 tokens (31%). P3 stays at 2,677 tokens after 30 steps: the 431-token summary replaces the history, and the fixed tool schemas are again a third of the request.

## Analysis

### 1. What compaction lost, and whether it mattered

**Event:** P3, run 1, `explore_wrong_docstrings`, compaction 6 (before step 23). Raw log: `logs/explore_compaction_none_react_20261208_225121_run1/explore_wrong_docstrings/llm.jsonl`, line 39 (`"type": "compaction"`); also in `results/compaction_report.md`. The compaction replaced 21 messages (steps 19–22, a 7,436-token request) with a 291-token summary plus the notes file. In steps 21–22 the agent had read 14 transform files: `round_to_weight.py`, the five `scale_*.py`, the four `tag_*.py` and the four `to_text_*.py`.

Three facts that were in the transcript before the compaction and in neither the summary nor the notes afterwards:

1. **`scale_weight.py` is registered as `"scale_alt_weight"`** (line 10 of the file, read in step 21). *Not needed:* this question is about docstrings, and the name is not part of its answer.
2. **`scale_price.py` and `scale_value.py` import `flatten_record` from the deprecated `lumen.util.legacy`** (line 8, read in step 21). *Not needed* for this question either.
3. **Which of the 14 files had already been checked and found matching** (for example, `round_to_weight.py`: “Rounds a numeric field to a number of digits”). The summary kept only “All other transform files ... were checked; no further mismatches found”. But the notes file, put back right after the summary, still said “Remaining to inspect: round_to_weight.py; all five scale_* files; all four tag_* files; all four to_text_* files”. The agent had written that in step 19 and never updated it. *Needed:* in step 24 the agent read exactly the same 14 files again. After compaction 7 it read `round_to_weight.py` and four of the `scale_*.py` files again, one per step (steps 26–30). The run ended with `max_steps` without submitting, although summaries 6 and 7 both contained all 5 correct paths and “NEXT STEPS: Return the five confirmed repository-relative paths”.

**How we found out:** we compared the `dropped_messages` of the compaction entry with its `summary` and `notes` fields. Then we followed the tool calls after it in the same `llm.jsonl`: step 24 reads the same 14 paths as steps 21–22. `result.json` shows `stop_reason: max_steps`, `submitted: null`, recall 0.

**Lesson:** the scratchpad did survive compaction, but it was outdated. When the summary and the notes disagreed, the agent followed the notes. This one loss cost 8 of the 30 steps and the question.

Across all P3 runs (`results/extra_stats.md`): 39 compactions in 9 of 21 trajectories, **0 missing summary fields** (STATE / NEXT STEPS / LEARNINGS were present every time). The agent wrote notes in 18 of 21 trajectories, and the notes were non-empty and put back in 8 of the 39 compactions.

Note: `compaction_report.md` detects lost facts automatically (file paths, registry names, issue ids). It counts a path as lost when the summary names the file without its folder, so its counts are an upper bound. We checked the event above by hand.

### 2. When P2 beats P3, and where P1 wins

- **Overall, P2 and P3 are within noise:** 17/21 vs. 16/21 (pass@1 0.81 vs. 0.762), one trajectory apart. pass@3 is 1.0 for P2 and 0.857 for P3.
- **P2 beats P3 on `explore_unused_stages`.** P2 solved it once (run 3) and nearly once more (run 2: submitted, F1 0.783). P3 failed all 3 runs with `max_steps`, after 5–7 compactions each. On `explore_wrong_docstrings` both solved 1/3.
- **Why:** these questions need many files checked one by one. P2 keeps every step (shortened), so the record of what was already checked stays visible. P3 replaces that record with a summary, and the agent does work again (see the example above). On `explore_wrong_docstrings`, P3 made 173 `read_file` calls (30 of them repeats) against 38 (7 repeats) for P2. Per question, P3 needed more steps (13.0 vs. 10.5), more time (44.0 vs. 28.4 s) and twice the completion tokens (2,683 vs. 1,252), because the summaries are extra model output. All 5 P3 failures are `max_steps`; P3 never came close to the window (maximum peak 5,480 tokens).
- **P1 wins on `explore_wrong_docstrings`:** 3/3, against 1/3 for P2 and P3 and 0/3 for P0, in 13, 10 and 5 steps. In all three P1 runs the agent searched the docstrings of all transform files with `search_code` and read only a few files to confirm before submitting (15 `read_file` calls over the three runs, none repeated). The answer only needs the latest search results and reads, so dropping old steps costs nothing here. With 3 runs we cannot say whether the sliding window caused this search strategy; the P2 and P3 runs mostly checked files one by one instead.

### 3. Is better curation cheaper *and* better (Lecture 5)?

- **Better: yes for P1.** P1 solved 6, 6 and 7 questions in its three runs; P0 solved 5 in every run (pass@1 0.905 vs. 0.714, standard deviation 0.082 vs. 0.0). P1 is ahead in every run, and the gap has a clear cause: on `explore_wrong_docstrings`, P0's next request no longer fits into the window (refused at 8,245–9,411 tokens in all 3 runs). P2 (+2 trajectories) and P3 (+1) are within noise of P0.
- **Cheaper: no.** P1 costs $0.00389 per successful question against $0.00135 for P0 (2.9×), and 30,498 vs. 13,394 prompt tokens per question (2.3×). Two reasons show in our logs:
  1. P0's failures are cheap: it stops after 5–7 steps at the context limit, while the curated policies keep working until they succeed or reach 30 steps.
  2. Curation breaks the gateway's prompt cache: P1 and P2 change the beginning of the request every step, so only 24.4% / 28.3% of their prompt tokens were cached, against 59.2% for P0 (P3: 52.5%).

  Even on the 5 questions every policy solves every time, P0 is the cheapest: $0.00077 per question vs. $0.00082 (P1), $0.0013 (P2) and $0.00105 (P3).
- **Our answer:** with an 8,000-token window, better curation bought success, not savings, so in our data it is a trade-off. Based on 3 runs per policy, 7 questions and one model.
