# tools/ rules

- Standard library only (Python 3.13+). No installs: an agent must always be able to run `python3 tools/<x>.py`.
- Keep output short and actionable. Tools normally stay quiet on success and report each problem on its own line. Return a non-zero exit code on failure.
- The health check prints errors and warnings in full and summarizes notes by code, including on success. Use `python3 tools/check.py --verbose` for individual notes.
- Functions take `root` explicitly so tests can run against temporary trees; CLIs read `REPO_ROOT` or default to the repo that contains `tools/`.
- Anything that writes shared state (items, ADR numbers, the human queue) must hold `file_lock` from `_lib.py`.
- Tools in `tools/` are template-owned: change them upstream, not here. Tests for project-specific tools go under the project's own `tests/`.
- When you change how front matter, statuses or generated files work, update `docs/dev/reference/` in the same change.
