# Recommendation: what we would run in production

**Choice.** Run **gpt-6-luna alone** (ReAct, no cascade, no retries) for bug-fixing tasks like the bench suite. If an
agent needs a long exploration with a sliding context window, use the **blocked window** instead of the window that
moves every step.

| Configuration (bench, 20 task runs) | Success | Model $ / success | Full $ / success (T1-T4) | Latency s / task |
|---|---|---|---|---|
| gpt-4o-mini alone | 10/20 (50%) | $0.01433 | $30.02 | 43.7 |
| cascade mini, then luna | 16/20 (80%) | $0.00899 | $15.01 | 47.8 |
| **luna alone (our choice)** | **20/20 (100%)** | **$0.00153** | **$10.00** | **31.7** |

Against the cascade, luna alone is 83 % cheaper in model cost per success, 33 % cheaper in full cost per success
($10.00 against $15.01), and solves all 20 task runs instead of 16. Against the weak model alone it saves 67 % of the
full cost per success.

**Why.**
- **Biggest part of the bill:** human review and rework (T4) is more than 99.9 % of the full cost per success. A failed
  task costs a $10 review plus $10 rework, so the success rate decides the cost, not the price of a call.
- **Cascade:** a weak first tier only pays if it is really cheaper and its failures are visible. Here gpt-4o-mini costs
  4.7 times luna per bench task, and all four failed cascade runs (bench03, 04, 05, 10) were never escalated: on
  issue-only tasks the project's own checks pass before and after the fix.
- **Prefix caching:** the blocked window doubled the cached share (26 % to 53 %) and cut the price per prompt token by
  about 24 %; the rest of its saving came from shorter runs and cannot be credited to caching alone.
- **Retries:** on the tasks mini failed, three sequential attempts solved 0 of 10 and cost about twice as much per attempt
  as independent attempts ($0.0079 against $0.0039), which solved 2 of 10. If you retry, start fresh.

**Limits of our measurement.** 2 runs per configuration and 10 bench tasks: differences of one or two task runs are noise
(for example 14/14 against 11/14 for the two windows). The retries ran on 5 tasks (10 task runs) and used the hidden check
as an oracle, which a real deployment does not have. T2 (compute price) and T4 (review and rework: 10 minutes each, $60/h)
are estimates from `pricing.json`, and we count one review per task run. luna solved every bench task, so we could not
test an escalation to a stronger model. **Our least trustworthy number is T4:** it is a guess, yet it is more than
99.9 % of the total. If review took one minute instead of ten, the model cost would matter more, and the cascade or a
cheaper first tier would have to be judged again.
