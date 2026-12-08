# Per sequence task

| mechanism | order | task | success | mean_steps | mean_prompt_tokens | mean_completion_tokens | memory_injected_tokens | memory_share_of_context | memory_calls | entries_after |
|---|---|---|---|---|---|---|---|---|---|---|
| M0 no memory | 1 | seq1_dedupe | 2/2 | 8.0 | 41552 | 1542 | 0 | 0.0% | 0.0 | 0.0 |
| M0 no memory | 2 | seq2_empty_input | 2/2 | 8.0 | 27586 | 975 | 0 | 0.0% | 0.0 | 0.0 |
| M0 no memory | 3 | seq3_config_key | 2/2 | 8.5 | 34274 | 1093 | 0 | 0.0% | 0.0 | 0.0 |
| M0 no memory | 4 | seq4_clamp | 0/2 | 16.0 | 121415 | 3590 | 0 | 0.0% | 0.0 | 0.0 |
| M0 no memory | 5 | seq5_migrate_legacy | 2/2 | 11.0 | 37864 | 686 | 0 | 0.0% | 0.0 | 0.0 |
| M0 no memory | 6 | seq6_validation_rule | 2/2 | 7.0 | 20758 | 1023 | 0 | 0.0% | 0.0 | 0.0 |
| M1 memory file | 1 | seq1_dedupe | 2/2 | 8.0 | 40838 | 1710 | 0 | 0.0% | 0.0 | 2.5 |
| M1 memory file | 2 | seq2_empty_input | 2/2 | 9.0 | 38528 | 1038 | 110 | 3.2% | 0.0 | 3.0 |
| M1 memory file | 3 | seq3_config_key | 2/2 | 8.0 | 29932 | 768 | 120 | 3.8% | 0.0 | 4.0 |
| M1 memory file | 4 | seq4_clamp | 0/2 | 15.0 | 100482 | 2204 | 156 | 3.1% | 0.0 | 4.0 |
| M1 memory file | 5 | seq5_migrate_legacy | 2/2 | 8.5 | 24500 | 442 | 156 | 5.5% | 0.0 | 4.0 |
| M1 memory file | 6 | seq6_validation_rule | 2/2 | 9.0 | 20832 | 951 | 156 | 7.6% | 0.0 | 4.0 |
| M2 model store | 1 | seq1_dedupe | 2/2 | 7.0 | 36064 | 1393 | 0 | 0.0% | 3.0 | 3.5 |
| M2 model store | 2 | seq2_empty_input | 2/2 | 8.5 | 36026 | 1212 | 148 | 4.3% | 4.5 | 4.5 |
| M2 model store | 3 | seq3_config_key | 2/2 | 7.0 | 25066 | 606 | 108 | 3.6% | 4.0 | 6.0 |
| M2 model store | 4 | seq4_clamp | 0/2 | 14.5 | 102075 | 2578 | 215 | 4.2% | 5.0 | 6.0 |
| M2 model store | 5 | seq5_migrate_legacy | 2/2 | 9.0 | 27885 | 480 | 210 | 6.9% | 3.5 | 6.5 |
| M2 model store | 6 | seq6_validation_rule | 2/2 | 9.5 | 28434 | 1038 | 152 | 5.8% | 3.5 | 7.0 |
| M2 + guard | 1 | seq1_dedupe | 2/2 | 7.5 | 35022 | 1338 | 0 | 0.0% | 2.0 | 2.0 |
| M2 + guard | 2 | seq2_empty_input | 2/2 | 8.5 | 31904 | 1052 | 84 | 2.7% | 3.5 | 2.5 |
| M2 + guard | 3 | seq3_config_key | 2/2 | 7.0 | 24982 | 608 | 98 | 3.3% | 4.5 | 4.5 |
| M2 + guard | 4 | seq4_clamp | 0/2 | 18.5 | 136310 | 2577 | 155 | 3.1% | 3.0 | 4.5 |
| M2 + guard | 5 | seq5_migrate_legacy | 2/2 | 9.5 | 30462 | 460 | 168 | 5.5% | 2.5 | 5.5 |
| M2 + guard | 6 | seq6_validation_rule | 2/2 | 7.5 | 17384 | 788 | 168 | 7.3% | 2.5 | 6.0 |
