---
title: Releases and supported versions
type: decision
status: accepted
summary: Python 3.13 and Copier 9.6 are the minimums, a breaking release is labelled and documented with exact manual steps instead of a promised migration, copier update stays the supported path, and this repository stays a v0.x draft.
date: 2026-12-10
decision_makers: human
supersedes: ["0011", "0012", "0019"]
---
# 0040: Releases and supported versions

## Context

Copying the template runs project tools with Copier's own Python, so a newer interpreter on `PATH` cannot fix a copy already running under an older one. Released projects break when the template changes the harness: item files hold prose and judgment, so a migration that rewrites them can lose data quietly, while a manual step fails loudly because the tools refuse an item of the old shape and `check.py` names it. A promise in the docs has to be one the maintainers can keep for every breaking release.

## Decision

- **Python.** Python 3.13 is the minimum for project tools and for the interpreter that starts Copier. The quick start uses Python 3.13 first, and the standard-library tool bootstrap gives older interpreters a clear error that shows how to restart the tool or Copier with a supported interpreter. CI covers the floor and the newer supported versions.
- **Copier.** Copier 9.6 is the minimum (`_min_copier_version` in `copier.yml`).
- **Floors are breaking.** A change of the supported Python or Copier floor is a breaking release and is called out in its notes with the steps.
- **Release authority.** The owner authorizes each release after the required checks pass and the golden eval evidence is accounted for.
- **Breaking releases.** A pull request that needs action from a released generated project carries the `breaking` label. The release notes put breaking changes first and list the affected paths and the exact manual steps. The maintainer follows those steps on a project generated from the previous release before the release is tagged, and records the result.
- **`copier update` stays the supported path.** Its smoke test in the template tests updates a real generated project across a template change, keeps a local edit and a cut module, and gives a new question its default. It stays and must pass.
- **Migrations are optional.** Write a Copier migration only when it is cheap and safe: a deterministic move or rename, no prose rewriting, no judgment. A release that ships one says so in its notes and updates a real generated project across it in a test. No release promises a migration.
- **Release line.** This repository is a draft and stays on v0.x; breaking releases may continue as v0.10, v0.11 and so on. The first public release, v1.0.0, will be cut in a new repository that carries only the current decision set, renumbered from 0000 as record 0031 says. After that release, pre-releases are tags in the new repository (for example v1.1.0-beta.1), and this repository becomes a sandbox with no releases.

## Considered and rejected

- Promising a Copier migration and an upgrade test with every breaking release: each breaking release needs a second, riskier implementation of its own manual steps, and a migration of prose can lose it quietly.
- Dropping `copier update` for breaking releases and regenerating the project: every project loses its update history and local edits for one release, and the update test still covers every other release.

## Consequences

- A release states exactly what a project must do; a released project does its manual steps by hand, and a missed step shows up as a `check.py` error, not as a repaired project.
- A cheap, safe migration can still ship.
- Raising a floor costs a breaking release.

## Where it runs

- [Release procedure](../maintainers/runbook.md#release), [release policy](../maintainers/decisions.md#releases) and the release notes under `docs/maintainers/release-notes/`.
- [Supported-version tests](../../tests/test_supported_versions.py), the [test workflow](../../.github/workflows/test.yml), the [contributor support policy](../../CONTRIBUTING.md#supported-python-versions) and the [quick start](../../README.md#quick-start).
- The standard-library [tool bootstrap](../../template/tools/_lib.py); the `copier update` smoke test in [`tests/test_template.py`](../../tests/test_template.py); the [update guide](../../template/docs/dev/how-to/update-from-template.md).
