# Task 1 - extra numbers (from logs/, see extra_stats.py)

## Successes per run (of 7 questions)

| policy | run 1 | run 2 | run 3 |
|---|---:|---:|---:|
| P0 full replay | 5 | 5 | 5 |
| P1 sliding window | 6 | 6 | 7 |
| P2 observation shaping | 5 | 5 | 7 |
| P3 compaction + scratchpad | 5 | 6 | 5 |

## Prompt tokens served from the gateway's prompt cache

| policy | prompt tokens | cached | share |
|---|---:|---:|---:|
| P0 full replay | 281270 | 166414 | 59.2% |
| P1 sliding window | 640452 | 155957 | 24.4% |
| P2 observation shaping | 784992 | 222044 | 28.3% |
| P3 compaction + scratchpad | 775794 | 407647 | 52.5% |

## On the 5 questions every policy solved in every run

Questions: explore_closed_todos, explore_dead_config, explore_deprecated_api, explore_legacy_untested, explore_name_mismatch

| policy | trajectories | mean prompt tokens | mean completion tokens | mean steps | cost per question (USD) |
|---|---:|---:|---:|---:|---:|
| P0 full replay | 15 | 10032 | 315 | 4.1 | 0.00077 |
| P1 sliding window | 15 | 10052 | 292 | 4.3 | 0.00082 |
| P2 observation shaping | 15 | 11131 | 372 | 5.3 | 0.0013 |
| P3 compaction + scratchpad | 15 | 15379 | 548 | 6.2 | 0.00105 |

## read_file calls and repeated reads (same path and start line again, same trajectory)

| policy | read_file calls | repeated | trajectories with notes_write |
|---|---:|---:|---:|
| P0 full replay | 37 | 0 | 0 |
| P1 sliding window | 47 | 2 | 0 |
| P2 observation shaping | 80 | 12 | 0 |
| P3 compaction + scratchpad | 207 | 31 | 18 |

Per question (repeated / read_file calls):

| question | P0 full replay | P1 sliding window | P2 observation shaping | P3 compaction + scratchpad |
|---|---:|---:|---:|---:|
| explore_closed_todos | 0 / 3 | 0 / 3 | 0 / 3 | 0 / 3 |
| explore_dead_config | 0 / 8 | 0 / 9 | 5 / 18 | 0 / 6 |
| explore_deprecated_api | 0 / 15 | 0 / 15 | 0 / 15 | 0 / 16 |
| explore_legacy_untested | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| explore_name_mismatch | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| explore_unused_stages | 0 / 3 | 2 / 5 | 0 / 6 | 1 / 9 |
| explore_wrong_docstrings | 0 / 8 | 0 / 15 | 7 / 38 | 30 / 173 |

## P3 compaction

- trajectories: 21, with at least one compaction: 9
- compactions: 39, missing summary fields: 0
- compactions where the notes file was non-empty and re-injected (scratchpad_restored): 8
