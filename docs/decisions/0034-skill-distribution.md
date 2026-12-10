---
title: Skill distribution
type: decision
status: accepted
summary: Skills are canonical in template/agents/skills, run alone or declare the work-tracker dependency, third-party imports are adapted with provenance, and a generated mirror publishes the skills for direct installation.
date: 2026-12-10
decision_makers: human
supersedes: ["0009", "0010", "0027"]
---
# 0034: Skill distribution

## Context

The template's procedures are useful outside generated projects, but some depend on project tools or work state. A second standalone library would need its own maintenance and review path. A third-party skill may rely on upstream conventions or carry license conditions, so copying it unchanged imports hidden dependencies. Users also want to install the skills directly with common agent tools without generating a project first.

## Decision

- **Standalone boundary.** A skill either runs on its own or declares `metadata.requires: work-tracker`. A tracker-bound method may speak concretely about work items and project tools. A portable skill must work from its installed folder without the tracker.
- **Installer.** The standalone installer is a by-product of the template and copies the same canonical skill folders, supporting files included. Bulk installation defaults to portable skills. An explicit skill name or the tracker-bound bulk opt-in can install a dependent skill, whose standalone operation is outside the support promise.
- **Third-party imports.** Review and adapt each legitimate import before shipping it. Keep the source URL, exact revision or tag, author, license, local changes and import date in the import record. Record required notices and attribution with the distributed work and keep a maintainer notice when applicable. Respect the license and keep the history useful for a later upstream comparison. The owner's own material moved between the owner's repositories needs no per-skill provenance files; the repository history is its record.
- **Mirror.** The skills in `template/agents/skills/` remain the single source of truth. A generated mirror repository publishes them. The mirror's own workflow pulls the skills from this repository's newest release tag, copies the source files without editing them, adds only generated tool-specific metadata, validates the result and opens a pull request in the mirror. The mirror's version matches the release tag. Nobody edits skills in the mirror.
- **Bundle.** The bundle holds every skill except `tailor-template`, tracker-bound skills included. For a skill with `metadata.invocation: user`, generation adds `disable-model-invocation: true` and a Codex `agents/openai.yaml`; for a skill with `metadata.requires: work-tracker`, it adds a `compatibility` line. Tracker-bound skills still need a generated project and gain no standalone promise.
- **Install routes.** Users install the bundle with the common skill installer or with the Claude Code plugin marketplace. These are alternatives: do not install both into Claude Code. The standalone installer in a generated project remains the way to copy skills from inside it.

## Considered and rejected

- A second standalone skill library: it needs a parallel maintenance and review path.
- Copying third-party skills unchanged: hidden upstream dependencies and unclear authorship.
- Pushing changes to the mirror with a cross-repository secret: the mirror pulling from release tags needs no secret in this repository.
- Making the mirror canonical and copying skills back: it creates a second source of truth.

## Consequences

- Users can install the published skills without generating a project.
- Updates to a third-party import need a comparison and a judgment; that review keeps the shipped method's dependencies and license clear.
- A mirror update needs its generated pull request validated and merged after each release.
- Making tracker-bound skills work standalone is a separate program of work, not part of this decision.

## Where it runs

- [Standalone installer](../../template/tools/install_skills.py) and its tests in [`tests/test_template.py`](../../tests/test_template.py); [project checks](../../template/tools/check.py) inspect portable references.
- [Adding a skill](../../template/docs/dev/how-to/add-a-skill.md) and the [`write-skill` checklist](../../template/agents/skills/write-skill/references/checklist.md) hold the import provenance record.
- [Installation guide and mirror routes](../../template/docs/dev/how-to/use-with-other-agents.md) and the [skill schema](../../template/docs/dev/reference/front-matter.md).
- The mirror's own workflow runs in the mirror repository, not here.
