---
title: This repository's gate, account and settings
type: decision
status: accepted
summary: This repository merges through its own script with green ci-gate and agent-review, every code change gets a second reader, only the owner changes settings, and agents work with the owner's account.
date: 2026-12-26
decision_makers: human
supersedes: ["0054"]
---
# 0087: This repository's gate, account and settings

## What changed and why

This record keeps what [ADR 0054](superseded/0054-merge-gate-and-governance.md) said about this repository alone. Tiers now stand in [ADR 0084](0084-who-checks-a-change.md), faults in [ADR 0085](0085-faults.md), merging in [ADR 0086](0086-merging.md).

## Decision

- **Gate.** `main` takes pull requests with merge commits only. GitHub requires `ci-gate` and `agent-review`; required approvals are zero and nobody can bypass the ruleset. Agents merge through `.github/scripts/merge_guarded.sh`. Red CI is not merged here, and every code change gets a second reader.
- **Forks** never go through the script. The owner decides on that very pull request.
- **Settings.** Only the owner changes rulesets, settings, secrets and access. Secret scanning, push protection, private vulnerability reporting, Dependabot and CodeQL stay on. Workflows set their permissions and pin actions to commit ids.
- **Account.** There is one account, the owner's, and agents use it. Two-factor login stays on. Before a second person gets access, agents get an identity of their own.
- **The owner's words stay private.** Public text gets one dated line in other words.

## Considered and rejected

- The owner approving each pull request: the owner becomes the queue and checks less than a reviewer.
- Merging on green CI alone: CI says nothing about a wrong promise or a hole.

## Consequences

- GitHub cannot tell who posted a status. A forged one is a breach of the limits that no setting prevents.
- A public pull request stays hostile input even when it cannot be merged by an agent.

## Where it runs

- The [root rules](../../AGENTS.md), the [script](../../.github/scripts/merge_guarded.sh), the [list of high-risk files](../../.github/sensitive-paths.txt), the [runbook](../maintainers/runbook.md#merge) and [what the owner prefers](../maintainers/decisions.md)
