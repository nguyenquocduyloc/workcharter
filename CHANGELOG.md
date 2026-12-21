# Changelog

## [Unreleased]

### Added

- The confirmed quality level sets the review verdict, review-round backstop and fallback. From usable up, a fresh tester compares the result with the old workflow on real tasks.

- Shared skill components can ship as byte-identical copies inside each consuming skill. The generated project's health check detects drift.
- The health check reports backticked outside paths in portable skills and estimates skill size in tokens.

### Fixed

- Standalone skill installs refuse source symlinks before replacing a skill.
