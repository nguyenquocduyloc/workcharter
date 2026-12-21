---
title: Quality levels and fix loops
type: decision
status: accepted
summary: The confirmed quality level sets the verdict threshold and one review-round backstop, with red-line holds and an item fallback.
date: 2026-12-21
decision_makers: human
supersedes: ["0048"]
---
# 0058: Quality levels and fix loops

## What changed and why

A repeat finding exhausted its own limit while the pull request still had room to progress. The run waited for a decision overnight. The owner confirmed level-based verdicts and fix loops on 2026-12-21.

## Decision

Use the [quality-level decision table](../../template/agents/components/quality-levels.md) for the verdict, fix loop and merge eligibility, including unattended runs. The finding classifications in ADR 0054 describe impact. Its fix-loop reference to ADR 0048 now resolves to this record. The hard rules, never-list and exact-head guarded merge gate still apply.

Keep a cumulative review record and root-cause threads across reviewers and batches. Before fixing a parser, grader or validator, check the contract and threat model. Use scratch tests for uncertain, risky or disputed fixes. Change method after two fix-introduced blocking rounds, and use blind adjudication only for a genuine dispute.

The generated root rules declare the security setting beside the project-wide rules so reviewers and mergers can read the same value from the trusted base. The template ships with `block`. The user alone can set `allow` in their own words in session.

This decision retires the fix-round reserve. PR-3 restates ADR 0055 and the grant skills, which still describe that reserve until the grant rewrite. The roles record's reference to ADR 0048 also follows this supersession, including the tighter trigger for its optional blind adjudication.

## Considered and rejected

- Limits on individual findings or artifacts. Those ended useful work while the item could still converge.
- Resetting counts per reviewer or lens. That hides churn across handoffs.
- Always splitting or waiting for the user. A safe split has an independent gate, while an unsafe or unavailable split leaves a draft and frees the run to continue.

## Consequences

The brief can trade defect tolerance for delivery time without changing the gates. A backstop runs the item's fallback and never auto-merges. Accepted defects stay visible with follow-ups. The [review pipeline evidence](https://github.com/nguyenquocduyloc/workcharter/blob/01e7d0048ba2833c48e4568a8d1dd2445d9960a5/work/research/2026-12-18-review-pipeline-evidence.md) behind ADR 0048 still supports checking the contract before tuning a grader and changing method when repeated fixes introduce regressions. The levels and round limits are local policy choices.

## Where it runs

- [Orchestrator briefs and fix loop](../../template/agents/skills/orchestrate-work/references/briefs.md)
- [Review work](../../template/agents/skills/review-work/SKILL.md) and [merge work](../../template/agents/skills/merge-work/SKILL.md)
- [Review method selection](../../template/agents/skills/case-breakdown/references/selection.md#review-methods)
