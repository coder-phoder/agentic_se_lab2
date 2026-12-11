# Task 4 (optional): same task, different loops

Group members and contributions are in the README and CONTRIBUTIONS.md of the group folder.

We compared three control loops on the same tool layer and the same budget, on the `bench/` suite with the weak model
`openai.gpt-4o-mini`, **2 runs per configuration**, `--cache-mode off` (20 task runs per configuration). The
loops were run on Linux (WSL), because the bench check needs the executable bit of `run_checks.sh`. All numbers come from
`results/*.md`, which `report_task4.py` computes from the logs in `logs/` with the cost accounting of Task 3
(`../task3_economics/cost_report.py`) and the prices in `pricing.json`.

## The configurations

| Configuration | Loop | What it does |
|---|---|---|
| act-only (ablation) | `react` (provided) | thought -> action -> observation, but no visible thought: the model just calls tools |
| A: ReAct with visible thought | `react_thought` | every tool call has a required `thought` argument (what I know, why this call); the thought stays in the transcript, and is stripped before the tool runs |
| B: Reflexion | `reflexion` | 3 attempts of 10 steps; after a failed attempt the agent writes a verbal self-critique (at most 120 words, a separate model call) that goes into the task prompt of the next attempt; every attempt starts with a fresh conversation and a fresh copy of the project |

**Same budget for all.** 30 steps and the same token budget per task. Reflexion splits it: 3 attempts of 10 steps, and its
token budget is shared over the attempts.

**The evaluator of Reflexion is grounded in what an agent may see:** an attempt fails if the agent did not submit within
its 10 steps, or if the project's own checks (tests and lint, the same ones `run_checks.sh` runs) fail after the
submission. The hidden tests, which grade the runs, are never used.

**The ablation** deletes the visible reasoning (the thought argument and its text) and nothing else: same tools, same
prompt, same budget. It is the provided loop, so it is the same configuration as `baseline_mini` of Task 3. gpt-4o-mini is,
as far as we know, not a reasoning model, so unlike gpt-6-luna it has no hidden reasoning that the ablation could not
remove; we did not test this, and we did not run the loops with luna (luna solved all 20 bench task runs in Task 3).
We did not build plan-and-execute / ReWOO or a composition of two patterns.

## How to reproduce every number

```bash
uv run python task4_agent_types/run_task4.py check      # free: fake model, every configuration once
uv run python task4_agent_types/run_task4.py measure    # real runs: 3 configurations x 10 bench tasks x 2 runs
uv run python task4_agent_types/run_task4.py collect    # copies runs/task4 into task4_agent_types/logs (no project copies)
uv run python task4_agent_types/run_task4.py report     # writes task4_agent_types/results/
```

## Results

| configuration | task runs | success | steps / task | prompt tokens / task | completion tokens / task | wall-clock s / task | model $ / success | full $ / success (T1-T4) |
|---|---|---|---|---|---|---|---|---|
| act-only (ablation) | 20 | 12/20 (60%) | 13.1 | 58,592 | 787 | 40.7 | $0.00902 | $23.35 |
| A: ReAct with visible thought | 20 | 12/20 (60%) | 11.7 | 60,598 | 1,354 | 45.3 | $0.00981 | $23.35 |
| B: Reflexion (3 x 10 steps) | 20 | 10/20 (50%) | 13.0 | 38,890 | 1,420 | 53.2 | $0.00889 | $30.01 |

Successful runs per bench task (out of 2), from `results/per_task.md`:

| bench task | act-only | A: ReAct + thought | B: Reflexion |
|---|---|---|---|
| bench01, 06, 07, 08, 09 | 2/2 | 2/2 | 2/2 |
| bench02_validation_index | 2/2 | 1/2 | 0/2 |
| bench03_negative_amounts | 0/2 | 0/2 | 0/2 |
| bench04_thousands_sep | 0/2 | 0/2 | 0/2 |
| bench05_shared_errors | 0/2 | 1/2 | 0/2 |
| bench10_deprecated_decorator | 0/2 | 0/2 | 0/2 |

**How big is the noise?** The act-only configuration is the same loop, model and tasks as `baseline_mini` of Task 3. It
solved 12/20 here and 10/20 there. So a difference of two task runs between configurations is noise. The three loops
differ by at most two task runs, and only on bench02 and bench05. **We cannot name a winner.**

## What the ablation showed

The visible thought did not change the success (12/20 against 12/20). It made the runs somewhat shorter (11.7 steps against
13.1, 11 % fewer), but it cost 72 % more output tokens (1,354 against 787) and 9 % more model cost per success. The
full cost per success is the same ($23.35), because the human-review term depends on the number of successes. On this model
and these tasks, making the thought visible bought no measurable gain.

**Does it match the lecture?** The lecture on agent types illustrates with an SE example that an act-only agent sees a
wrong value in the code and never reasons about it, which is why reasoning interleaved with acting (ReAct) should help.
Our measurement does not show that gain: same success, within a noise band of two task runs. This is one weak model on
ten bench tasks, measured against a hand-picked illustration, so we do not claim the lecture is wrong; we only did not
reproduce the benefit.

## Reflexion: self-correction, or only a first attempt that ran out of budget?

`results/reflexion.md` lists every run. Six of the 20 runs needed more than one attempt, and **none of them was solved
after attempt 2 or 3**. In all six, attempt 1 had stopped because it **ran out of its 10 steps without submitting**
(`max_steps`), none because a check failed after a submission. So Reflexion's retries were budget exhaustion followed by a
restart, not self-correction. Fifteen of its 31 attempts ended on `max_steps`. The 10-step budget is tight for this model:
5 of the 12 solved runs of the act-only loop needed more than 10 steps (11, 12, 12, 15 and 25).

The evaluator was also blind to the real failures. **Six of the ten failed Reflexion runs ended with the project's own
checks passing** (four after attempt 1, two after a later attempt): the fix was wrong, but the visible tests and lint
could not tell. (`reflexion.md` states four, because its summary counts only first attempts; the table below it shows all six.)
The other four failed runs used all 30 steps without ever submitting. This is the watch-out that the lecture gives for
Reflexion: its own tests can pass wrong code.

**Token cost against the lecture.** The lecture says Reflexion costs more tokens than ReAct, because it runs ReAct several
times. We measured the opposite: Reflexion used 38,890 prompt tokens per task against 60,598 for ReAct with thought
(-36 %), 1,420 against 1,354 completion tokens, and about $0.0044 of model cost per task run against $0.0059 (about
-24 %; model $ / success times successes, divided by 20 runs). The reason is our budget split: ReAct sends its whole
history again at every step, so its prompt grows with every step, while three attempts of 10 steps start from a short
context each, and 14 of the 20 runs used only one attempt. If every attempt had the full 30 steps, Reflexion would cost
more, as the lecture says. We did not measure that case.

## Placing the configurations on the two axes

The axes of the grid in the lecture: *does the agent plan before it acts?* (eager: start, then adjust; deliberate: plan the
whole run first, then act) and *does it go back and fix what it already produced?* (commit; self-correcting).

| | eager <-> deliberate | commit <-> self-correcting |
|---|---|---|
| act-only | eager: starts acting at once | commit: one attempt, keeps its output |
| A: ReAct + thought | eager: it writes a thought before every call, but the thought covers one step; it does not plan the run in advance | commit: one attempt, never checks its final result |
| B: Reflexion | eager: every attempt is a ReAct run that starts at once | self-correcting by design (the critique of a failed attempt goes into the next one); in our data the correction path never fired on a submitted fix, so in practice it behaved like a commit loop |

All three sit in the eager row, like ReAct and Reflexion in the lecture's grid. A visible thought per step is not a
plan: the deliberate row (ReWOO, plan-and-execute) needs a plan before the first action, and we did not build those loops.

## Which pattern for which kind of task?

We argue with feedback quality and error tolerance, not with the average. The lecture's rule of thumb: use ReAct when the next
step depends on the last result; use Reflexion when an attempt can be tested and retried, and watch out that its own tests
can pass wrong code. Our data fits the second half: a retry loop is only as good as its test.
- **Easy tasks** (five bench tasks were solved by all three loops in 6 to 8 steps): the plain loop is enough and the cheapest.
- **Failing-test feedback** (bench01, bench02): a retry with a critique has something to learn from, but our budget split
  (10 steps per attempt) hurt more than the critique helped (bench02: 2/2 for act-only, 0/2 for Reflexion). Give the
  attempts enough steps, or retry only when the failure is an actual check result.
- **Weak test suite** (issue-only tasks, bench03, 04, 05: the project's tests pass before and after the fix): no loop that relies
  on the project's checks can notice a wrong fix, and six of ten failed Reflexion runs show that. More attempts of the same
  agent do not help; what would help is a better first tier (luna solved all 20 runs in Task 3) or a check that the agent
  writes itself (a reproduction test, which we did not build).
- **Misleading feedback** (bench09, bench10): bench09 was solved by all loops, bench10 by none.

## Limits

2 runs per configuration and 10 tasks: a difference of one or two task runs is noise (the same act-only configuration gave
10/20 in Task 3 and 12/20 here). Only gpt-4o-mini was used. Reflexion has a tight budget of 10 steps per attempt, and its
retries were triggered only by running out of steps. No plan-and-execute / ReWOO loop and no composition were built, and
the act-only ablation ran on all 10 bench tasks. The cost per successful task reuses the shared estimates of Task 3 (T2 and T4
are estimates, and T4 dominates the full cost).
