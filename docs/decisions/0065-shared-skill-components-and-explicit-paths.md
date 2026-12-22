---
title: Shared skill components and explicit paths
type: decision
status: proposed
summary: Ship checked local copies of shared rules, enforce explicit paths in portable skills and report estimated context load.
date: 2026-12-22
decision_makers: human
supersedes: ["0057"]
---
# 0065: Shared skill components and explicit paths

## What changed and why

[ADR 0057](superseded/0057-shared-skill-components.md) made outside paths non-failing notes during the move toward standalone skills. The shipped skills that still need the tracker now declare it. Outside-path findings become warnings for portable skills, and bare paths in prose get a separate warning. Token and size findings stay notes.

The owner approved raising outside-path findings to warnings on 2026-12-22, in session.

## Context

A skill may be installed by itself. Shared rules need a canonical source and copies inside each consuming skill. Token estimates let maintainers assess the load of a routine invocation. Explicit file references give the checker a bounded way to find paths.

## Decision

- Keep canonical rules and a consumer manifest in `agents/components/`. Sync skill-local copies byte-for-byte and fail the health check when a declared copy drifts. The template and generated projects share the tool and manifest.
- Write each required file path as an inline Markdown link or in backticks. Check the whole portable bundle for backticked outside paths and recognizable bare repository paths. A named optional integration uses an annotation next to its backticked path and a local fallback. Markdown links in a portable skill must stay within the skill. Mark tracker-bound skills such as `orchestrate-work` with `metadata.requires: work-tracker`.
- Estimate tokens with the standard library. Report the body plus declared routine reads as the normal-path load. Report over-budget entry bodies and references as notes. Summarize each note code with its count and an example location by default. The verbose and JSON output retain individual findings.

## Considered and rejected

- A shared runtime directory requires each skill installation to fetch extra files. Manually maintained copies let shared text drift.
- Inferring required files from unconstrained prose makes the path check open-ended. The author marks each required path explicitly.
- Line counts miss long, dense lines. A model-specific tokenizer would add a dependency and tie the budgets to one tokenizer.

## Consequences

- A canonical edit requires refreshed copies for each named consumer.
- Strict checks fail on path warnings in portable skills. Released projects with tracker-bound custom skills must declare the dependency. Portable skills bundle the required files and mark their paths.
- Normal-path estimates depend on accurate declarations of routine reads. Checks remain static.

## Where it runs

- [Component workflow](../../template/agents/components/README.md)
- [Skill checks](../../template/docs/dev/reference/commands.md.jinja#skill-checks)
