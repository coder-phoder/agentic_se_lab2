Facts learned in earlier tasks in this repository. They can be outdated: if one of them does not work any more, trust what you observe now.
- Use `./run_checks.sh` for project checks instead of calling pytest directly; it runs pytest excluding slow tests, then the custom lint on `src`. The check-runner test requires `run_checks.sh` to exist and have an executable bit.
- The project check runner passed with 96 tests, 2 deselected, and 0 lint problems after the change.
- Unit tests are located under `tests/unit/`; transform test files use names such as `test_scale_value.py`, and pipeline tests are in `tests/unit/test_pipeline.py`.
- Project settings are stored in `project.toml` under the `[lumen]` section, with pipeline settings grouped in `[lumen.pipeline]`.
- Transforms are implemented under `src/lumen/transforms`, with corresponding unit tests under `tests/unit`.
