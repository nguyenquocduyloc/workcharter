---
title: Shared skill components and explicit paths
type: decision
status: superseded
summary: Ship checked local copies of shared rules and two review tools, enforce explicit paths in portable skills and report estimated context load.
date: 2026-12-22
decision_makers: human
supersedes: ["0065"]
superseded_by: ["0091"]
---
# 0068: Shared skill components and explicit paths

## What changed and why

[ADR 0065](0065-shared-skill-components-and-explicit-paths.md) marked `orchestrate-work` as tracker-bound. The skill is now portable: it runs when installed alone, states its own fallbacks and ships the two review tools it runs, so it no longer declares `requires: work-tracker`. The sync tool copies those two named tools as well as the components. The rest of this record restates ADR 0065, which had restated ADR 0057.

[ADR 0057](0057-shared-skill-components.md) made backticked outside paths non-failing notes during the move toward standalone skills. The shipped skills that still need the tracker now declare it. A portable skill's backticked outside paths now warn unless annotated for an optional integration. Recognizable bare paths in prose also warn, including within the skill folder. Local Markdown links outside the skill folder stay errors, as do links starting with a single `/` wherever they point, and the scan reads Markdown as CommonMark does. It covers every Markdown file in a portable skill, including assets and nested references, and links with single-quoted or parenthesized titles, angle-bracket destinations, query or fragment parts, labels wrapped across lines, destinations holding template-placeholder characters, and any label, destination or title length. Text that CommonMark does not read as a link is no longer checked as one: a link written with a backslash before its opening bracket, a link in indented code, or link text inside a code span. Only this widened link error fails the plain check, and so blocks commits through the optional pre-commit hook; the new warnings fail only with `--strict`. A released custom skill that trips either has these remedies: write each file reference as an inline Markdown link or in backticks, since a bare path warns even inside the folder; move required outside files into the skill folder and link to them relatively; declare `requires: work-tracker` under `metadata:`; or, for a backticked outside path that is optional, add the optional-integration annotation. A declared normal-path read that resolves outside the folder of a portable skill is also a warning; an invalid declaration that stays inside remains a note. Token and size findings stay notes.

The owner approved raising outside-path findings to warnings on 2026-12-22, in session.

Acceptance takes effect when the pull request merges through the gate. [ADR 0031](../0031-decision-records.md)

## Context

A skill may be installed by itself. A skill that decides how a change is reviewed needs the review tools with it. Shared rules need a canonical source and copies inside each consuming skill. Token estimates let maintainers assess the load of a routine invocation. Explicit file references give the checker a bounded way to find paths.

## Decision

- Keep canonical rules and a consumer manifest in `agents/components/`. Sync skill-local copies byte-for-byte and fail the health check when a declared copy drifts. The template and generated projects share the tool and manifest.
- The sync tool also copies exactly two tools, `tools/review_tier.py` and `tools/reviewed_files.py`, into `scripts/` of `orchestrate-work`. Their source stays in `tools/`, the list is fixed in the sync tool, and the manifest's name rule accepts no free path. A copy that differs fails the health check like a component. Each tool checks the Python version itself, so the copy runs on its own.
- Write file references as inline Markdown links or in backticks. Mark tracker-bound skills with `requires: work-tracker` under `metadata:`. Check the whole portable bundle, except the path warnings in the two tool copies, and fail on warnings with `--strict`. One linear scanner shaped on CommonMark finds fences, code spans and inline links for both the link check and the bare-path check, with no length limit that could drop a valid link. The [skill checks](../../../template/docs/dev/reference/commands.md.jinja#skill-checks) define which paths the checker recognizes. The [optional-integration rule](../../../template/agents/skills/write-skill/references/checklist.md#optional-integrations) defines the exemption for backticked outside paths.
- Estimate tokens with the standard library. Report the body plus declared routine reads as the normal-path load. Report over-budget entry bodies and references as notes. Summarize each note code with its count and an example location by default. The verbose and JSON output retain individual findings.

## Considered and rejected

- A shared runtime directory requires each skill installation to fetch extra files. Manually maintained copies let shared text drift.
- A free source path in the component manifest would let an entry copy any file of the project into a skill.
- Inferring required files from unconstrained prose makes the path check open-ended. The author marks each required path explicitly.
- Line counts miss long, dense lines. A model-specific tokenizer would add a dependency and tie the budgets to one tokenizer.

## Consequences

- A canonical edit requires refreshed copies for each named consumer.
- A change to either of the two tools requires a sync, so that the skill's copy matches.
- Strict checks fail on path warnings in portable skills. Released projects with tracker-bound custom skills must declare the dependency. Portable skills bundle the files they need, or say what to do without them, and mark their paths.
- Normal-path estimates depend on accurate declarations of routine reads. Checks remain static.

## Where it runs

- [Component workflow](../../../template/agents/components/README.md)
- [Skill checks](../../../template/docs/dev/reference/commands.md.jinja#skill-checks)
