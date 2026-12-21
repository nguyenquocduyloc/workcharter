# Changelog

## [Unreleased]

### Breaking

- The standalone `advisor-partner` now defaults to `long`. Install `advisor-associate` for everyday work and `normal`. Update saved invocations and remove the old standalone partner folder or replace it with `install_skills.py --force` in each configured skills directory. Keep existing private plans and point the new advisor at their paths when resuming.

- Limited delegation via the `grant` skill is retired. Use `grant-authority` for a confirmed, time-bound plan. An empty irreversible-action list still permits eligible reversible merges under owner policy. Standalone users must manually remove the old `grant` folder from each skill install directory.

### Added

- The confirmed quality level sets the review verdict, review-round backstop and fallback. From usable up, a fresh tester compares the result with the old workflow on real tasks.

- Shared skill components can ship as byte-identical copies inside each consuming skill. The generated project's health check detects drift.
- The health check reports backticked outside paths in portable skills and estimates skill size in tokens.

### Changed

- Reviewers use `reviewed_files.py` to record and reconcile the reviewed paths. The merge procedure points to `grant-authority` for grant-run rules.
- `second-opinion`, `write-doc`, `case-breakdown`, `progress-report`, `record-decision`, `model-domain` and `research-question` work when installed alone, with fallbacks for project integrations. The default bulk installer now includes `research-question`.

### Fixed

- Standalone skill installs refuse source symlinks before replacing a skill.
- Standalone skill installs also refuse symlinks in the destination path, including when replacing an existing bundle.

### Changed

- The escalation protocol focuses on routing, stops, the queue, recording answers, and pushback. The advisor skill carries the questioning method and marks single-choice, multi-select, permission, and advisor-decided entries in mixed rounds.
