# The levers

Success = task runs whose final project passed the check. All numbers are priced from the logs with pricing.json.

## Lever 1: cascade (weak model first, stronger model on a signal the agent can see)

| configuration | task runs | success | model $ / success | vs baseline | full $ / success (T1-T4) | latency s / task | cached share | escalated |
|---|---|---|---|---|---|---|---|---|
| baseline_luna (baseline) | 20 | 20/20 (100%) | $0.00153 | - | $10.00 | 31.7 | 80% | - |
| baseline_mini | 20 | 10/20 (50%) | $0.01433 | +837% | $30.02 | 43.7 | 90% | - |
| cascade_mini_luna | 20 | 16/20 (80%) | $0.00899 | +488% | $15.01 | 47.8 | 88% | 5/20 |

## Lever 2: prefix caching (sliding window that moves every step vs. in blocks)

| configuration | task runs | success | model $ / success | vs baseline | full $ / success (T1-T4) | latency s / task | cached share | escalated |
|---|---|---|---|---|---|---|---|---|
| cache_rolling (baseline) | 14 | 11/14 (79%) | $0.00612 | - | $15.46 | 44.6 | 26% | - |
| cache_blocked | 14 | 14/14 (100%) | $0.00154 | -75% | $10.00 | 26.2 | 53% | - |

## Lever 3 (no new runs): context policies of Task 1, priced

| configuration | task runs | success | model $ / success | vs baseline | full $ / success (T1-T4) | latency s / task | cached share | escalated |
|---|---|---|---|---|---|---|---|---|
| explore_compaction_none_react | 21 | 16/21 (76%) | $0.00489 | +256% | $16.26 | 44.0 | 53% | - |
| explore_full_replay_none_react (baseline) | 21 | 15/21 (71%) | $0.00137 | - | $18.00 | 12.9 | 59% | - |
| explore_observation_shaping_none_react | 21 | 17/21 (81%) | $0.00504 | +267% | $14.71 | 28.4 | 28% | - |
| explore_sliding_window_none_react | 21 | 19/21 (90%) | $0.00390 | +184% | $12.11 | 23.6 | 24% | - |

## Lever 3 (no new runs): memories of Task 2, priced (memory-model calls included)

| configuration | task runs | success | model $ / success | vs baseline | full $ / success (T1-T4) | latency s / task | cached share | escalated |
|---|---|---|---|---|---|---|---|---|
| sequence_full_replay_m1_file_react | 12 | 10/12 (83%) | $0.00214 | -11% | $14.00 | 32.8 | 84% | - |
| sequence_full_replay_m2_guarded_react | 12 | 10/12 (83%) | $0.00317 | +32% | $14.00 | 27.4 | 86% | - |
| sequence_full_replay_m2_store_react | 12 | 10/12 (83%) | $0.00338 | +41% | $14.00 | 27.2 | 84% | - |
| sequence_full_replay_none_react (baseline) | 12 | 10/12 (83%) | $0.00240 | - | $14.00 | 35.5 | 86% | - |
