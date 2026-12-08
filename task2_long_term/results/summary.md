# Task 2 summary (sequence suite)

| mechanism | runs | trajectories | successes | success_rate | mean_steps | agent_prompt_tokens | agent_completion_tokens | memory_calls | memory_tokens | agent_cost_usd | memory_cost_usd | total_cost_usd | cost_per_success_usd | mean_memory_share | final_entries_mean | final_tokens_mean | cache_hits | models |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M0 no memory | 2 | 12 | 10/12 | 0.833 | 9.8 | 566897 | 17817 | 0 | 0 | 0.0238 | 0 | 0.0238 | 0.00238 | 0.0% | 0.0 | 0.0 | 0 | openai.gpt-6-luna |
| M1 memory file | 2 | 12 | 10/12 | 0.833 | 9.6 | 510224 | 14225 | 0 | 0 | 0.02108 | 0 | 0.02108 | 0.00211 | 3.9% | 4.0 | 149.0 | 0 | openai.gpt-6-luna |
| M2 model store | 2 | 12 | 10/12 | 0.833 | 9.2 | 511102 | 14615 | 47 | 66219 | 0.02154 | 0.01176 | 0.0333 | 0.00333 | 4.1% | 7.0 | 282.5 | 0 | openai.gpt-6-luna |
| M2 + guard | 2 | 12 | 10/12 | 0.833 | 9.8 | 552127 | 13644 | 36 | 58668 | 0.02125 | 0.01 | 0.03126 | 0.00313 | 3.6% | 6.0 | 203.5 | 0 | openai.gpt-6-luna |
