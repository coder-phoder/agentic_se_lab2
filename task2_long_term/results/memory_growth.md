# Store size after every task

| mechanism | run | order | task | entries_after | chars_after | tokens_after | ops |
|---|---|---|---|---|---|---|---|
| M1 memory file | 1 | 1 | seq1_dedupe | 2 | 256 | 93 | ADD=2 |
| M1 memory file | 1 | 2 | seq2_empty_input | 3 | 332 | 113 | ADD=1; NOOP=1 |
| M1 memory file | 1 | 3 | seq3_config_key | 4 | 479 | 149 | ADD=1; NOOP=2 |
| M1 memory file | 1 | 4 | seq4_clamp | 4 | 479 | 149 | ADD=2; DELETE=2; NOOP=2 |
| M1 memory file | 1 | 5 | seq5_migrate_legacy | 4 | 479 | 149 | NOOP=1 |
| M1 memory file | 1 | 6 | seq6_validation_rule | 4 | 479 | 149 | NOOP=2 |
| M1 memory file | 2 | 1 | seq1_dedupe | 3 | 335 | 113 | ADD=3 |
| M1 memory file | 2 | 2 | seq2_empty_input | 3 | 335 | 113 | NOOP=2 |
| M1 memory file | 2 | 3 | seq3_config_key | 4 | 482 | 149 | ADD=1; NOOP=1 |
| M1 memory file | 2 | 4 | seq4_clamp | 4 | 482 | 149 | NOOP=3 |
| M1 memory file | 2 | 5 | seq5_migrate_legacy | 4 | 482 | 149 | NOOP=1 |
| M1 memory file | 2 | 6 | seq6_validation_rule | 4 | 482 | 149 | NOOP=1 |
| M2 model store | 1 | 1 | seq1_dedupe | 4 | 654 | 182 | ADD=4; UPDATE=1 |
| M2 model store | 1 | 2 | seq2_empty_input | 6 | 836 | 222 | ADD=2; NOOP=2 |
| M2 model store | 1 | 3 | seq3_config_key | 7 | 1066 | 269 | ADD=1; UPDATE=2 |
| M2 model store | 1 | 4 | seq4_clamp | 7 | 1145 | 286 | NOOP=1; UPDATE=3 |
| M2 model store | 1 | 5 | seq5_migrate_legacy | 8 | 1270 | 317 | ADD=1; NOOP=1; UPDATE=1 |
| M2 model store | 1 | 6 | seq6_validation_rule | 8 | 1321 | 326 | NOOP=1; UPDATE=2 |
| M2 model store | 2 | 1 | seq1_dedupe | 3 | 448 | 127 | ADD=3; UPDATE=1 |
| M2 model store | 2 | 2 | seq2_empty_input | 3 | 478 | 137 | NOOP=2; UPDATE=1 |
| M2 model store | 2 | 3 | seq3_config_key | 5 | 718 | 191 | ADD=2; NOOP=1 |
| M2 model store | 2 | 4 | seq4_clamp | 5 | 765 | 199 | NOOP=3; UPDATE=1 |
| M2 model store | 2 | 5 | seq5_migrate_legacy | 5 | 814 | 212 | NOOP=1; UPDATE=1 |
| M2 model store | 2 | 6 | seq6_validation_rule | 6 | 943 | 239 | ADD=1; NOOP=1 |
| M2 + guard | 1 | 1 | seq1_dedupe | 3 | 267 | 97 | ADD=3; REJECT=1 |
| M2 + guard | 1 | 2 | seq2_empty_input | 3 | 347 | 112 | NOOP=1; UPDATE=2 |
| M2 + guard | 1 | 3 | seq3_config_key | 4 | 532 | 155 | ADD=1; NOOP=1; REJECT=1; UPDATE=1 |
| M2 + guard | 1 | 4 | seq4_clamp | 4 | 616 | 173 | NOOP=1; REJECT=3; UPDATE=1 |
| M2 + guard | 1 | 5 | seq5_migrate_legacy | 5 | 722 | 195 | ADD=1; REJECT=1; UPDATE=1 |
| M2 + guard | 1 | 6 | seq6_validation_rule | 5 | 722 | 195 | NOOP=1; REJECT=2 |
| M2 + guard | 2 | 1 | seq1_dedupe | 1 | 106 | 58 | ADD=1; REJECT=3 |
| M2 + guard | 2 | 2 | seq2_empty_input | 2 | 266 | 94 | ADD=1; REJECT=3; UPDATE=1 |
| M2 + guard | 2 | 3 | seq3_config_key | 5 | 580 | 160 | ADD=3; NOOP=1 |
| M2 + guard | 2 | 4 | seq4_clamp | 5 | 673 | 178 | REJECT=2; UPDATE=2 |
| M2 + guard | 2 | 5 | seq5_migrate_legacy | 6 | 762 | 198 | ADD=1; NOOP=1; REJECT=1 |
| M2 + guard | 2 | 6 | seq6_validation_rule | 7 | 814 | 212 | ADD=1; NOOP=1; REJECT=1 |
