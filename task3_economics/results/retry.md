# Retry measurement: same context vs. fresh start

Tasks (the bench tasks the weak model failed in at least one baseline run): bench02_validation_index, bench03_negative_amounts, bench04_thousands_sep, bench05_shared_errors, bench10_deprecated_decorator

Up to 3 attempts of 15 steps. After every attempt the hidden check (the oracle, a measurement instrument; the agent never sees it) decides whether the attempt failed. With the oracle, independent attempts measure pass@3.

| mode | task runs | solved | attempts used | model $ total | model $ / task run | model $ / success | latency s / task |
|---|---|---|---|---|---|---|---|
| one attempt alone (baseline_mini, 30 steps) | 10 | 0/10 (0%) | 10 | $0.1229 | $0.01229 | n/a | 71.7 |
| retry_sequential | 10 | 0/10 (0%) | 30 | $0.2384 | $0.02384 | n/a | 95.1 |
| retry_independent | 10 | 2/10 (20%) | 28 | $0.1104 | $0.01104 | $0.05520 | 69.2 |
