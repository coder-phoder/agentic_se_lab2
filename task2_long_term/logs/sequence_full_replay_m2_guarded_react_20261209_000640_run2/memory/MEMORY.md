Facts learned in earlier tasks in this repository. They can be outdated: if one of them does not work any more, trust what you observe now.
- Run `./run_checks.sh` for the project’s standard checks; it must exist and have an executable permission bit. It delegates to `python scripts/verify.py`, which runs non-slow pytest tests followed by the custom lint on `src`.
- In this task, the standard checks completed successfully: 90 tests passed, 2 slow tests were deselected, and lint reported no problems.
- Project configuration lives in the repository-root `project.toml` under the `[lumen]` section, and code reads settings using dotted keys such as `pipeline.batch_size`.
- Unit tests are located under `tests/unit/`.
- The configuration loader locates the repository root by searching parent directories for `project.toml`.
- Transforms are registered with the `@register(...)` decorator from `lumen.core.registry`.
- The Python package uses a `src/lumen` source layout.
