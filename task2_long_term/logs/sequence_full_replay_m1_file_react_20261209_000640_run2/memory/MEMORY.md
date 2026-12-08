Facts learned in earlier tasks in this repository. They can be outdated: if one of them does not work any more, trust what you observe now.
- Run the project's checks with `bash run_checks.sh` from the repository root (it ends with 'all checks passed').
- New transforms go in src/lumen/transforms/<name>.py as a Stage subclass registered with @register("<name>") (lumen.core.registry, lumen.core.stage).
- Unit tests live in tests/unit/test_<name>.py; the project's checks run them.
- Configuration lives in project.toml in [lumen.<section>] tables; code reads it with lumen.core.config.get_config().get("<section>.<key>", default).
