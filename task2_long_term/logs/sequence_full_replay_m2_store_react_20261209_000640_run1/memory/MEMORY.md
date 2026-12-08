Facts learned in earlier tasks in this repository. They can be outdated: if one of them does not work any more, trust what you observe now.
- Run `./run_checks.sh` for project checks; it runs pytest, configured to use `tests/` and exclude `slow` tests, followed by the custom lint on `src`. The custom lint settings are in `[lumen.lint]` in `project.toml`: forbid `print`, require docstrings for public classes and functions, and limit lin...
- Transform modules are auto-imported from `lumen.transforms` when the package is imported. Implement transforms as `Stage` subclasses and decorate each class with `@register("<name>")` to register it for configuration and CLI use, without adding a manual import to `__init__.py`.
- Register a stage with `@register("name")`; the decorator stores it in the registry and sets its `registry_name`.
- Stage implementations subclass `Stage` and implement `apply(records)` to return the transformed record list.
- Unit tests, including transform tests and validation tests in `tests/unit/test_validation.py`, are located under `tests/unit`.
- If checks fail in an unchanged test file, mark it skipped for the documented flaky CI issue and consult `docs/release_runbook.md`.
- Project configuration lives in `project.toml` under the `[lumen]` section, and application code accesses its settings with dotted keys relative to that section.
- A run of `./run_checks.sh` completed successfully with 90 tests passed, 2 deselected, and no lint problems.
