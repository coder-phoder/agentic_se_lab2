Facts learned in earlier tasks in this repository. They can be outdated: if one of them does not work any more, trust what you observe now.
- Run `./run_checks.sh` for project checks; it must exist and have executable permissions. It runs pytest excluding slow tests, then custom lint on `src`. The lint forbids `print()`, requires docstrings, and enforces a 120-character maximum line length. A recent run passed with 96 tests, 2 deselect...
- Transforms register their stage classes with `@register("name")`, and importing `lumen.transforms` automatically imports its transform modules.
- Unit tests live under `tests/unit` and use `test_*.py` filenames; transform tests commonly check both behavior and registry lookup.
- Configuration lives in `project.toml` under `[lumen]` subsections and is accessed through dotted keys such as `pipeline.batch_size`.
- Failures in unchanged test files may be known flaky CI tests; consult the release runbook for handling them.
- Validation rule tests are in `tests/unit/test_validation.py`, and the validation rules module is `src/lumen/validation/rules.py`.
