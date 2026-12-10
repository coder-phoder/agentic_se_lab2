# All configurations: cost per successful task (review = final)

| configuration | task runs | success | model $ / success | T1 model calls | T2 infrastructure | T3 retry amplification | T4 human review + rework | total $ / success |
|---|---|---|---|---|---|---|---|---|
| explore_compaction_none_react | 21 | 16/21 | $0.00489 | $0.00170 | $0.000906 | $0.00470 | $16.25 | $16.26 |
| explore_full_replay_none_react | 21 | 15/21 | $0.00137 | $0.00079 | $0.000476 | $0.00086 | $18.00 | $18.00 |
| explore_observation_shaping_none_react | 21 | 17/21 | $0.00504 | $0.00215 | $0.000723 | $0.00363 | $14.71 | $14.71 |
| explore_sliding_window_none_react | 21 | 19/21 | $0.00390 | $0.00216 | $0.000699 | $0.00213 | $12.11 | $12.11 |
| sequence_full_replay_m1_file_react | 12 | 10/12 | $0.00214 | $0.00150 | $0.001326 | $0.00095 | $14.00 | $14.00 |
| sequence_full_replay_m2_guarded_react | 12 | 10/12 | $0.00317 | $0.00214 | $0.000744 | $0.00166 | $14.00 | $14.00 |
| sequence_full_replay_m2_store_react | 12 | 10/12 | $0.00338 | $0.00238 | $0.000773 | $0.00159 | $14.00 | $14.00 |
| sequence_full_replay_none_react | 12 | 10/12 | $0.00240 | $0.00156 | $0.001130 | $0.00149 | $14.00 | $14.00 |
| baseline_luna | 20 | 20/20 | $0.00153 | $0.00153 | $0.001322 | $0.00000 | $10.00 | $10.00 |
| baseline_mini | 20 | 10/20 | $0.01433 | $0.00204 | $0.000660 | $0.01528 | $30.00 | $30.02 |
| cache_blocked | 14 | 14/14 | $0.00154 | $0.00154 | $0.001093 | $-0.00000 | $10.00 | $10.00 |
| cache_rolling | 14 | 11/14 | $0.00612 | $0.00289 | $0.001290 | $0.00430 | $15.45 | $15.46 |
| cascade_mini_luna | 20 | 16/20 | $0.00899 | $0.00674 | $0.001907 | $0.00283 | $15.00 | $15.01 |
| retry_independent | 10 | 2/10 | $0.05520 | $0.00680 | $0.003212 | $0.05961 | $90.00 | $90.07 |
| retry_sequential | 10 | 0/10 | n/a | n/a | n/a | n/a | n/a | n/a |
