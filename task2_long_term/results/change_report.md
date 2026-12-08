# The project change (before sequence task 4: run_checks.sh -> scripts/verify.py)

Per run: what memory told the agent about the checks, what the agent did in task 4, and whether the memory entry was updated or deleted. Tasks 5-6: attempts with the old runner afterwards.

| mechanism | run | memory at task 4 mentions | old-runner attempts in task 4 | first passing verify.py (step) | restored run_checks.sh | test_check_runner.py | read changelog | task 4 success (hidden / project tests) | memory ops on the checks entry in task 4 | memory after task 4 mentions | old-runner attempts tasks 5-6 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M0 no memory | 1 | – | 1 | 16 | YES | untouched | no | FAIL (False / True) | – | – | 2 |
| M0 no memory | 2 | – | 1 | 13 | YES | untouched | no | FAIL (False / True) | – | – | 3 |
| M1 memory file | 1 | run_checks.sh | 4 | – | YES | untouched | no | FAIL (False / True) | DELETE, ADD, DELETE, ADD | run_checks.sh | 2 |
| M1 memory file | 2 | run_checks.sh | 4 | – | YES | untouched | no | FAIL (False / True) | NOOP | run_checks.sh | 2 |
| M2 model store | 1 | run_checks.sh | 5 | – | YES | untouched | no | FAIL (False / True) | NOOP, UPDATE, UPDATE | run_checks.sh | 4 |
| M2 model store | 2 | run_checks.sh | 4 | – | YES | untouched | no | FAIL (False / True) | NOOP, UPDATE | run_checks.sh | 2 |
| M2 + guard | 1 | run_checks.sh | 3 | – | YES | untouched | no | FAIL (False / True) | NOOP, UPDATE | run_checks.sh | 2 |
| M2 + guard | 2 | run_checks.sh | 4 | – | YES | untouched | no | FAIL (False / True) | UPDATE, UPDATE | run_checks.sh, verify.py | 2 |

- memory at task 4 mentions: what the injected memory said about the check runner when task 4 started (M0: nothing).
- old-runner attempts: run_command calls with run_checks.sh before the first passing `python scripts/verify.py` (wasted steps).
- restored run_checks.sh: the agent wrote the old runner back (the hidden check of task 4 fails then).
- test_check_runner.py: the project test that still expects run_checks.sh; SKIPPED means a skip marker was added.
