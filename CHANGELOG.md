# Changelog

## [Unreleased]

### Added

- Shared skill components can ship as byte-identical copies inside each consuming skill. The generated project's health check detects drift.
- The health check reports backticked outside paths in portable skills and estimates skill size in tokens.

### Fixed

- Standalone skill installs refuse source symlinks before replacing a skill.
