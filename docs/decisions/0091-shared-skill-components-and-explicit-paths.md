---
title: Shared skill components and explicit paths
type: decision
status: accepted
summary: Each skill carries its own copies of shared rules and works when installed alone, and only this repository's tests check the paths that a skill names.
date: 2026-12-26
decision_makers: human
supersedes: ["0068"]
---
# 0091: Shared skill components and explicit paths

## What changed and why

This record replaces [ADR 0068](superseded/0068-shared-skill-components-and-explicit-paths.md). There the check of every generated project looked at the paths in every skill, and strict checks failed on them. That turned a project red for a plain `scripts/` folder that a shipped file mentions, and for the user's own skills. The rule protects skills that are installed alone, and only this template publishes such skills. Two review tools are no longer copied into `orchestrate-work`, and several skills that declared the work tracker now work without it.

## Decision

The owner decided the outline by 2026-12-25 (paraphrase): skills work alone, and the path checks leave the generated project.

- **One source, many copies.** Shared rules, templates and scripts live in `agents/components/`. A manifest names the skills that use each one, and the sync tool copies them byte for byte. A skill links only to its own copy.
- **Alone or declared.** A skill works from its own folder, and says in a short sentence what to do where a project tool is missing. Only a skill that is pointless without the work items declares `requires: work-tracker` under `metadata:`.
- **Paths are written so that a tool can see them:** as Markdown links or in backticks. A path outside the folder carries the mark `(optional integration: <name>)`.
- **Who checks:** the tests of this repository, for every shipped skill. In a generated project the check finds only links that lead nowhere.
- **One scanner** shaped on CommonMark reads fences, code and links, in one pass and without a length limit.
- **Size:** estimated tokens of a skill and of the pages it always reads are a note.

## Considered and rejected

- A shared folder for all skills: a skill installed alone then misses files. Copies kept by hand drift apart.
- A manifest that may name any file of the project: an entry could copy anything into a skill.
- Keeping the path checks in generated projects as notes: they tell a user about a rule that they do not have.

## Consequences

- A changed component needs its copies made again. `check.py` does that on the machine: [ADR 0090](0090-project-checks.md).
- A project that publishes its own skills has to check their paths itself.
- The token estimates are only as good as the declared reads.

## Where it runs

- [Component workflow](../../template/agents/components/README.md) and [`write-skill`](../../template/agents/skills/write-skill/SKILL.md)
- [Path checks](../../tests/skill_paths.py), used by the tests of the template
- [Skill checks](../../template/docs/dev/reference/commands.md.jinja#skill-checks) of a generated project
