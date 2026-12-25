---
title: Who checks a change
type: decision
status: accepted
summary: Three tiers by what a mistake could cost, with a short list of files as a floor, small tested code changes without a second reader where the project allows it, one strong reviewer at the top, and one look at files that steer agents.
date: 2026-12-26
decision_makers: human
supersedes: ["0078"]
---
# 0084: Who checks a change

## What changed and why

This record replaces [ADR 0078](superseded/0078-review-loop.md) and, with [ADR 0086](0086-merging.md) and [ADR 0087](0087-this-repositorys-gate.md), [ADR 0054](superseded/0054-merge-gate-and-governance.md). The old tiers counted lines and kinds of files. Of 180 merges here, 172 were Tier 2, so the top tier no longer said anything. Of 24 passes lost to a push, three had no line of their own changed and 14 had at most 30.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **The tier follows the consequence:** what could go wrong, for whom, and can it be undone. A short list of files gives the lowest tier for a few paths. The builder names the tier, the reviewer corrects it.
- **A small code change** needs no other reader when its test was seen failing without it and one ordinary, correct case was tried. A project can ask for a second reader for all code. This repository does.
- **At the top tier** one session of the strongest model available tries to cause the harm. One model is enough; the report says so once.
- **A verdict holds for the change, not for the commit id.** After a push only the difference is read.
- **Files that steer agents** get one look by a second agent where agents merge. The merge script decides by path, and for the root `AGENTS.md` by the text under "Limits". The user's own edit and an identical template update are exempt.

## Considered and rejected

- Counting lines: on 34 past changes the list plus the consequence missed 2, the consequence alone 5.
- Two reviewers at the top, a label for reduced assurance, and a second confirmation of rule text by the owner: they cost waiting time and found nothing that one strong review did not.

## Consequences

- No script sees that a tier was named too low, or that code went in as "small". That rests on the builder's line and on the reviewer.
- The look at steering files stops mistakes. It does not stop an agent that holds the user's login and means harm.

## Where it runs

- [Review tiers](../../template/agents/components/review-tiers.md), the [tier tool](../../template/tools/review_tier.py), this repository's [list](../../.github/sensitive-paths.txt) and the [list for new projects](../../template/agents/sensitive-paths.txt)
