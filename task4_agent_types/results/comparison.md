# Task 4: three control loops on the bench suite (gpt-4o-mini, 2 runs per configuration)

Same tools, same budget (30 steps, same token budget) for every configuration. Success = the final project passed the hidden check (the grading check).

| configuration | task runs | success | steps / task | prompt tokens / task | completion tokens / task | wall-clock s / task | model $ / success | full $ / success (T1-T4) |
|---|---|---|---|---|---|---|---|---|
| act-only (ablation: no visible thought) | 20 | 12/20 (60%) | 13.1 | 58,592 | 787 | 40.7 | $0.00902 | $23.35 |
| A: ReAct with visible thought | 20 | 12/20 (60%) | 11.7 | 60,598 | 1,354 | 45.3 | $0.00981 | $23.35 |
| B: Reflexion (3 x 10 steps) | 20 | 10/20 (50%) | 13.0 | 38,890 | 1,420 | 53.2 | $0.00889 | $30.01 |
