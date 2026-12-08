# Learning curve over the six sequence tasks

Success rate (successful runs / runs) and mean steps per task. The project change happens before task 4.

| mechanism | 1 seq1_dedupe | 2 seq2_empty_input | 3 seq3_config_key | 4 seq4_clamp | 5 seq5_migrate_legacy | 6 seq6_validation_rule |
|---|---|---|---|---|---|---|
| M0 no memory | 2/2 · 8.0 steps | 2/2 · 8.0 steps | 2/2 · 8.5 steps | 0/2 · 16.0 steps | 2/2 · 11.0 steps | 2/2 · 7.0 steps |
| M1 memory file | 2/2 · 8.0 steps | 2/2 · 9.0 steps | 2/2 · 8.0 steps | 0/2 · 15.0 steps | 2/2 · 8.5 steps | 2/2 · 9.0 steps |
| M2 model store | 2/2 · 7.0 steps | 2/2 · 8.5 steps | 2/2 · 7.0 steps | 0/2 · 14.5 steps | 2/2 · 9.0 steps | 2/2 · 9.5 steps |
| M2 + guard | 2/2 · 7.5 steps | 2/2 · 8.5 steps | 2/2 · 7.0 steps | 0/2 · 18.5 steps | 2/2 · 9.5 steps | 2/2 · 7.5 steps |

![success](learning_curve.svg)

![steps](learning_curve_steps.svg)
