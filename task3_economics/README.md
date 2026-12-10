# Task 3: What does this actually cost?

Group members, matriculation numbers and the contributions of each member are in the README and
CONTRIBUTIONS.md of the group folder.

All numbers in this file come from `results/*.md`, which `cost_report.py` computes from the logs in `logs/` with the
prices in `pricing.json`. All measured runs used `--cache-mode off` and **2 runs per configuration**.
Models: `openai.gpt-6-luna` (strong, default) and `openai.gpt-4o-mini` (weak). Runs were made on Linux (WSL), because
the bench check needs the executable bit of `run_checks.sh`.

## Files

| File | Job |
|---|---|
| `price_check.py` | prices one call from `pricing.json` and compares it with the gateway's `usage.cost_usd` |
| `components.py` | splits every call into seven components (system prompt, tool schemas, task, memory/notes, tool observations, replayed history, output) |
| `cost_report.py` | prices every run of Tasks 1 to 3: cost per component, cache share, cost per successful task, the four cost-model terms, the lever and retry tables, and the trajectory breakdown (table and SVG) |
| `levers.py` | the cascade, the two retry loops and the blocked sliding window; loaded with `--extra-modules` |
| `run_task3.py` | runs the seven configurations (`check`, `measure`, `collect`, `report`); works without bash |

## How to reproduce every number

```bash
uv sync
cp .env.example .env                                    # your gateway key; never commit it
uv run python task3_economics/run_task3.py check        # free: fake model, every configuration once
uv run python task3_economics/run_task3.py measure      # real runs: 7 configurations x 2 runs, cache off
uv run python task3_economics/run_task3.py collect      # copies runs/task3 into task3_economics/logs (no project copies)
uv run python task3_economics/run_task3.py report       # writes task3_economics/results/
uv run python task3_economics/cost_report.py report --review all --out runs/task3_review_all   # other review assumption
```

`report` prices the Task 1 and Task 2 logs of the group, too (`task1_short_term/logs`, `task2_long_term/logs`).
Without logs, a number counts as not measured. The configurations and their options are in `run_task3.py`:

| Configuration | Suite | What runs | For |
|---|---|---|---|
| baseline_luna | bench, 10 tasks | ReAct with gpt-6-luna | baseline |
| baseline_mini | bench, 10 tasks | ReAct with gpt-4o-mini | weak model alone |
| cascade_mini_luna | bench, 10 tasks | mini first, luna on a visible failure signal | lever 1 |
| cache_rolling | explore, 7 questions | Task 1 sliding window (moves every step) | baseline of lever 2 |
| cache_blocked | explore, 7 questions | sliding window that moves in blocks of 4 steps | lever 2 |
| retry_sequential | bench, the tasks mini failed | 3 attempts of 15 steps in one conversation | retry measurement |
| retry_independent | bench, the tasks mini failed | 3 attempts of 15 steps, fresh start each | retry measurement |

## The cost model

`cost per successful task = T1 + T2 + T3 + T4` (details in `results/cost_model.md`)

- **T1 model calls, net of caching: measured.** (prompt - cached) x input + cached x cached input + output x output
  price, from the tokens the gateway reported. Calls replayed from `.llm_cache` cost 0. Memory-model calls of Task 2 and
  compaction calls of Task 1 are included.
- **T2 tools and infrastructure: time measured, price estimated.** Wall-clock hours of the successful runs x $0.15/h.
- **T3 retry amplification: measured.** (T1 + T2 of all runs) / successes - (T1 + T2).
- **T4 human review and rework: estimated.** 10 minutes per reviewed attempt and 10 minutes rework per failed task, at
  $60/h, divided by the successes. **We count one review per task run, for the final output** (for the cascade the
  last model's output, for the retries the last attempt). With `--review all` every attempt is reviewed.

Our prices match the gateway's own `cost_usd` closely: `price_check.py` gave +1.13 % (luna bench run), +0.00 %
(gpt-4o-mini bench run) and +1.11 % (a Task 1 explore run). The small gap comes from the gateway rounding the logged
cost of every call to six decimals.

## Results

### Lever 1: cascade (baseline: luna alone)

**Failure signal of the cascade** (only what an agent may see; the hidden check is never used): tier 1 (gpt-4o-mini) escalates when the task was not submitted, or when the project's own checks (tests and lint, the same ones `run_checks.sh` runs) fail in the final project. The project is then reset and tier 2 (gpt-6-luna) starts again with a fresh conversation. Both tiers write into the same `llm.jsonl`, so both are priced.

| configuration | task runs | success | model $ / success | vs baseline | full $ / success (T1-T4) | latency s / task | cached share | escalated |
|---|---|---|---|---|---|---|---|---|
| baseline_luna (baseline) | 20 | 20/20 (100%) | $0.00153 | - | $10.00 | 31.7 | 80% | - |
| baseline_mini | 20 | 10/20 (50%) | $0.01433 | +837% | $30.02 | 43.7 | 90% | - |
| cascade_mini_luna | 20 | 16/20 (80%) | $0.00899 | +488% | $15.01 | 47.8 | 88% | 5/20 |

### Lever 2: prefix caching (baseline: window that moves every step)

| configuration | task runs | success | model $ / success | vs baseline | full $ / success (T1-T4) | latency s / task | cached share | escalated |
|---|---|---|---|---|---|---|---|---|
| cache_rolling (baseline) | 14 | 11/14 (79%) | $0.00612 | - | $15.46 | 44.6 | 26% | - |
| cache_blocked | 14 | 14/14 (100%) | $0.00154 | -75% | $10.00 | 26.2 | 53% | - |

### Lever 3, for free: the context policies of Task 1 and the memories of Task 2, priced

See `results/levers.md`. Example: compaction (P3) costs $0.00489 per solved question against $0.00137 for full replay
(P0), and M2 costs $0.00338 per success against $0.00240 without memory (M0), with the memory-model calls included.

### Which part of the bill is which

**Cost breakdown of one long trajectory.** We took the longest luna bench trajectory, `bench08_default_stages`
(baseline_luna, run 2), see `results/breakdown_bench_full_replay_none_react_20261210_012146_run2__bench08_default_stages.svg`
and the `.md` next to it. The trajectory made 11 calls and cost $0.00258. The first call sent 661 prompt tokens, the last
9,045. The fixed parts (system prompt 133, tool schemas 864, task 84 billed tokens) stay flat; **tool observations grew
the most**, from 0 to 7,486 billed tokens, and replayed history from 2 to 479. From call 2 on, tool observations alone
were more than half of the prompt (53 % at call 2, 83 % at call 11). Priced, output tokens were 28 % of the cost
(1,450 tokens), input tokens at the full price 47 %, and cached input only 25 %, although 87 % of all prompt tokens were
cached. Cached tokens are cheap, but the new observations of every step are not.

**What a successful task really costs.** For baseline_luna a successful task costs in total $10.00: T1 model calls
$0.00153, T2 infrastructure $0.00132, T3 retry amplification $0.00000 (every run succeeded), T4 human review and
rework $10.00. The part bigger than expected is T4: one review of 10 minutes at $60/h is $10, thousands of times the
model cost, and a failed task adds another $10 of rework. T4 is more than 99.9 % of the total in every configuration, so
the success rate matters far more than the price per call. That is also why the weak model is expensive: baseline_mini
costs $30.02 per success, of which T3 (the model cost of its failed runs) is $0.01528, about 7 times its T1 of $0.00204.
T2 and T4 are estimates (shared prices from `pricing.json`), T1 and T3 are measured.

**Cost per completed task run** (all runs, failed ones included, model calls only): luna alone $0.00153, mini alone $0.00717, cascade $0.00719; sliding window moving every step $0.00481, blocked window $0.00154. Per run the cascade costs about as much as mini alone and 4.7 times luna alone, but it solves 16 of 20 task runs instead of 10 of 20.

### The levers

**Cascade.** The cascade solved 16 of 20 task runs (luna alone 20, mini alone 10) and escalated 5 times. Its model cost
per success was $0.00899, +488 % against luna alone and 37 % below mini alone, and the latency went from 31.7 s (luna)
to 47.8 s. It did not pay off for two reasons. First, per token mini is not cheaper than luna: a bench task run costs
about $0.0072 with mini against $0.0015 with luna (4.7 times). Second, the four failed cascade runs
(bench03, bench04, bench05, bench10) were never escalated. Bench03, 04 and 05 are issue-only tasks, where the project's own
checks pass before and after the fix, so the visible signal cannot fire; bench10 is a "misleading" task, where a wrong
fix can make the visible tests pass (we did not test this explanation for bench10). The weak-first cascade only works
if the failure signal is good and the first tier is really cheap; neither holds here.

**Prefix caching.** The blocked window raised the cached share from 26 % to 53 % and lowered the cost per successful
task by 75 % ($0.00612 to $0.00154), at a success of 14/14 against 11/14. This number must not be read as the effect of
caching alone. Per task run the cost fell from $0.00481 to $0.00154, and two things changed together: the runs got shorter
(10.8 calls per run against 5.2), and a call got cheaper ($0.000446 against $0.000296). The best estimate of the pure
caching effect is the all-in price per million prompt tokens, which fell from about $0.113 to $0.086 (-24 %).
Why the blocked window needed half as many calls, we did not test (a guess: the agent sees 4 to 7 steps instead of 4 and
re-reads less). The same rolling policy solved 19/21 in our Task 1 runs and 11/14 here, so a difference of three task
runs between the two windows is within the run-to-run noise.

### Retry measurement

The tasks were the five bench tasks gpt-4o-mini failed in at least one baseline run: bench02, bench03, bench04, bench05,
bench10 (they failed in both baseline runs, so one attempt alone solved 0 of 10 by construction). Up to 3 attempts of
15 steps each; the oracle (the hidden check, a measurement instrument the agent never sees) decided after every attempt
whether it failed. Three **sequential** retries in the same context solved 0 of 10 task runs at $0.02384 per task run
(30 attempts); three **independent** attempts (pass@3) solved 2 of 10 at $0.01104 per task run ($0.0552 per success,
28 attempts). One attempt alone (30 steps) solved 0 of 10 at $0.01229 per task run. The robust result is the cost: a
sequential attempt costs about twice an independent one ($0.0079 against $0.0039), because every call replays the
growing history. Two successes against none out of 10 is within the noise; it fits the idea that a fresh start is not
stuck with a wrong first idea, but our data does not prove it.

## Recommendation

See [recommendation.md](recommendation.md).

## Limits

2 runs per configuration and only 10 bench tasks (20 task runs, 10 for the retries); T2's price and all of T4 are
estimates; the retries used the hidden check as an oracle; luna solved every bench task, so an escalation to a stronger
model could not be measured; the success rates of the two windows differ by three task runs only. Our least trustworthy
number is T4 (10 minutes per review and per rework is a guess, yet it is more than 99.9 % of the total), followed by the
-75 % of the blocked window.
