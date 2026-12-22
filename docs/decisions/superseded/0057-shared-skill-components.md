---
title: Shared skill components and skill load checks
type: decision
status: superseded
summary: Ship local byte-identical copies of shared skill components and check component parity, portable paths and estimated skill load in generated projects.
date: 2026-12-21
decision_makers: human
superseded_by: ["0065"]
---
# 0057: Shared skill components and skill load checks

## Context

A skill may be installed by itself. Rules reused by several skills need a shared source while remaining available inside each installation. Line budgets miss densely written instructions and provide little evidence about typical context load.

## Decision

- Keep canonical rule text and a consumer manifest in `agents/components/`. Sync skill-local copies byte-for-byte and fail the health check when a declared copy drifts. The template and generated projects use the same tool and manifest.
- Inspect backticked paths across the entire portable skill. A named optional integration uses an explicit annotation next to its path. Report these findings as non-failing notes while existing skills move toward standalone use.
- Estimate tokens with the standard library. Report over-budget entry bodies and references as notes initially. Report the body and declared routine reads as the estimate of the normal invocation.

## Considered and rejected

- A shared runtime directory would require consumers to install extra files each time they install a skill.
- Hand-maintained copies leave no way to detect drift in a generated project.
- Line counts miss long single lines. A model-specific tokenizer adds a dependency and ties the budget to one tokenizer.

## Consequences

- A canonical edit includes refreshed copies for every named consumer.
- Optional integrations stay visible in the skill with a local fallback. The path check is a static diagnostic.
- Normal-path estimates depend on skills declaring their routine reads. Teams can compare estimates before considering stronger thresholds.

## Where it runs

- [Component workflow](../../../template/agents/components/README.md)
- [Skill checks](../../../template/docs/dev/reference/commands.md.jinja#skill-checks)
