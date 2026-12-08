# Task 1 results (explore suite, 8000-token window)

| policy | runs | trajectories | questions | successes | pass@1 | pass@1_sd_over_runs | pass@3 | mean_prompt_tokens | mean_completion_tokens | total_prompt_tokens | total_completion_tokens | mean_peak_context | max_peak_context | mean_steps | mean_wall_clock_s | total_cost_usd | cost_per_success_usd | stop_reasons | cache_hits | models |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P0 full replay | 3 | 21 | 7 | 15 | 0.714 | 0.0 | 0.714 | 13394 | 435 | 281270 | 9143 | 5495 | 9411 | 4.8 | 12.9 | 0.0203 | 0.00135 | submitted=16; context_limit=5 | 0 | openai.gpt-6-luna |
| P1 sliding window | 3 | 21 | 7 | 19 | 0.905 | 0.082 | 1.0 | 30498 | 1149 | 640452 | 24134 | 5101 | 7595 | 8.5 | 23.6 | 0.0738 | 0.00389 | submitted=19; max_steps=2 | 0 | openai.gpt-6-luna |
| P2 observation shaping | 3 | 21 | 7 | 17 | 0.81 | 0.165 | 1.0 | 37381 | 1252 | 784992 | 26287 | 4002 | 7530 | 10.5 | 28.4 | 0.0852 | 0.00501 | submitted=18; max_steps=3 | 0 | openai.gpt-6-luna |
| P3 compaction + scratchpad | 3 | 21 | 7 | 16 | 0.762 | 0.082 | 0.857 | 36943 | 2683 | 775794 | 56343 | 4436 | 5480 | 13.0 | 44.0 | 0.0775 | 0.00485 | submitted=16; max_steps=5 | 0 | openai.gpt-6-luna |
