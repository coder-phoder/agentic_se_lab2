# Share of the model cost per component

Cached tokens are a prefix of the request (tool schemas first, then the messages in order); local token counts are scaled to the tokens the gateway billed.

| configuration | system | schemas | task | memory | observ. | history | output | model $ total |
|---|---|---|---|---|---|---|---|---|
| explore_compaction_none_react | 1.7% | 11.3% | 0.9% | 23.0% | 25.7% | 1.4% | 36.0% | $0.0783 |
| explore_full_replay_none_react | 2.7% | 17.6% | 1.3% | 0.0% | 54.8% | 1.3% | 22.2% | $0.0206 |
| explore_observation_shaping_none_react | 2.6% | 17.1% | 1.3% | 0.0% | 52.4% | 11.3% | 15.3% | $0.0857 |
| explore_sliding_window_none_react | 2.4% | 15.7% | 1.2% | 0.0% | 61.4% | 3.1% | 16.3% | $0.0742 |
| sequence_full_replay_m1_file_react | 2.0% | 13.1% | 1.0% | 1.8% | 44.5% | 4.3% | 33.3% | $0.0214 |
| sequence_full_replay_m2_guarded_react | 1.3% | 8.7% | 0.7% | 21.3% | 31.9% | 2.7% | 33.5% | $0.0317 |
| sequence_full_replay_m2_store_react | 1.2% | 8.0% | 0.6% | 22.1% | 29.0% | 2.6% | 36.3% | $0.0338 |
| sequence_full_replay_none_react | 1.7% | 10.9% | 0.9% | 0.0% | 45.8% | 3.6% | 37.1% | $0.0240 |
| baseline_luna | 2.0% | 13.2% | 1.2% | 0.0% | 50.4% | 2.9% | 30.2% | $0.0306 |
| baseline_mini | 2.1% | 13.6% | 1.3% | 0.0% | 65.6% | 9.1% | 8.3% | $0.1433 |
| cache_blocked | 2.1% | 13.8% | 1.1% | 0.0% | 55.5% | 2.0% | 25.6% | $0.0216 |
| cache_rolling | 2.3% | 15.2% | 1.1% | 0.0% | 63.4% | 2.1% | 15.8% | $0.0673 |
| cascade_mini_luna | 2.1% | 13.8% | 1.3% | 0.0% | 67.1% | 6.9% | 8.8% | $0.1438 |
| retry_independent | 3.1% | 20.2% | 2.0% | 0.0% | 60.7% | 4.5% | 9.7% | $0.1104 |
| retry_sequential | 1.4% | 9.3% | 1.2% | 0.0% | 66.7% | 13.8% | 7.7% | $0.2384 |
