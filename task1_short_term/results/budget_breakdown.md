# Context budget breakdown (local tiktoken counts, as used for the 8000-token window)

## compaction - run 3 - explore_unused_stages

start = step1, end = step30

| component | start tokens | start % | end tokens | end % |
|---|---:|---:|---:|---:|
| system_prompt | 133 | 11.6 | 133 | 5.0 |
| tool_schemas | 867 | 75.6 | 867 | 32.4 |
| task_and_instructions | 147 | 12.8 | 147 | 5.5 |
| scratchpad_notes | 0 | 0.0 | 16 | 0.6 |
| compaction_summary | 0 | 0.0 | 431 | 16.1 |
| tool_observations | 0 | 0.0 | 960 | 35.9 |
| conversation_history | 0 | 0.0 | 123 | 4.6 |
| **total** | **1147** | 100 | **2677** | 100 |

## full_replay - run 3 - explore_wrong_docstrings

start = step1, end = step7 (REFUSED: did not fit into the window)

| component | start tokens | start % | end tokens | end % |
|---|---:|---:|---:|---:|
| system_prompt | 133 | 12.4 | 133 | 1.5 |
| tool_schemas | 867 | 80.9 | 867 | 10.1 |
| task_and_instructions | 72 | 6.7 | 72 | 0.8 |
| scratchpad_notes | 0 | 0.0 | 0 | 0.0 |
| compaction_summary | 0 | 0.0 | 0 | 0.0 |
| tool_observations | 0 | 0.0 | 7428 | 86.2 |
| conversation_history | 0 | 0.0 | 121 | 1.4 |
| **total** | **1072** | 100 | **8621** | 100 |

## observation_shaping - run 2 - explore_wrong_docstrings

start = step1, end = step30

| component | start tokens | start % | end tokens | end % |
|---|---:|---:|---:|---:|
| system_prompt | 133 | 12.4 | 133 | 1.9 |
| tool_schemas | 867 | 80.9 | 867 | 12.5 |
| task_and_instructions | 72 | 6.7 | 72 | 1.0 |
| scratchpad_notes | 0 | 0.0 | 0 | 0.0 |
| compaction_summary | 0 | 0.0 | 0 | 0.0 |
| tool_observations | 0 | 0.0 | 3685 | 53.1 |
| conversation_history | 0 | 0.0 | 2181 | 31.4 |
| **total** | **1072** | 100 | **6938** | 100 |

## sliding_window - run 2 - explore_unused_stages

start = step1, end = step30

| component | start tokens | start % | end tokens | end % |
|---|---:|---:|---:|---:|
| system_prompt | 133 | 12.5 | 133 | 2.4 |
| tool_schemas | 867 | 81.6 | 867 | 15.4 |
| task_and_instructions | 63 | 5.9 | 63 | 1.1 |
| scratchpad_notes | 0 | 0.0 | 0 | 0.0 |
| compaction_summary | 0 | 0.0 | 0 | 0.0 |
| tool_observations | 0 | 0.0 | 4245 | 75.5 |
| conversation_history | 0 | 0.0 | 314 | 5.6 |
| **total** | **1063** | 100 | **5622** | 100 |
