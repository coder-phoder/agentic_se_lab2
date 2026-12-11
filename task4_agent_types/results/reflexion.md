# Reflexion: what did the second and third attempts do?

- task runs: 20; runs that needed more than one attempt: 6
- solved only after attempt 2 or 3: 0, of which attempt 1 had stopped without submitting (ran out of its 10 steps, so this is a budget effect, not self-correction): 0; attempt 1 had submitted and the project checks failed (a real retry with a critique): 0
- failed although the evaluator was satisfied after attempt 1 (the project checks passed on a wrong fix): 4

Each attempt: stop reason + whether the visible evaluator (project tests and lint) passed.

| task | run | solved | attempts | attempts: stop + evaluator |
|---|---|---|---|---|
| bench01_to_str_none | _run1 | yes | 1 | submitted+pass |
| bench02_validation_index | _run1 | no | 2 | max_steps+fail / submitted+pass |
| bench03_negative_amounts | _run1 | no | 1 | submitted+pass |
| bench04_thousands_sep | _run1 | no | 1 | submitted+pass |
| bench05_shared_errors | _run1 | no | 3 | max_steps+fail / max_steps+fail / max_steps+fail |
| bench06_csv_delimiter | _run1 | yes | 1 | submitted+pass |
| bench07_parse_loose | _run1 | yes | 1 | submitted+pass |
| bench08_default_stages | _run1 | yes | 1 | submitted+pass |
| bench09_project_root | _run1 | yes | 1 | submitted+pass |
| bench10_deprecated_decorator | _run1 | no | 1 | submitted+pass |
| bench01_to_str_none | _run2 | yes | 1 | submitted+pass |
| bench02_validation_index | _run2 | no | 3 | max_steps+fail / max_steps+fail / max_steps+fail |
| bench03_negative_amounts | _run2 | no | 3 | max_steps+fail / max_steps+fail / max_steps+fail |
| bench04_thousands_sep | _run2 | no | 3 | max_steps+fail / max_steps+fail / submitted+pass |
| bench05_shared_errors | _run2 | no | 1 | submitted+pass |
| bench06_csv_delimiter | _run2 | yes | 1 | submitted+pass |
| bench07_parse_loose | _run2 | yes | 1 | submitted+pass |
| bench08_default_stages | _run2 | yes | 1 | submitted+pass |
| bench09_project_root | _run2 | yes | 1 | submitted+pass |
| bench10_deprecated_decorator | _run2 | no | 3 | max_steps+fail / max_steps+fail / max_steps+fail |
