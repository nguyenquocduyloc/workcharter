---
title: Looking for what can go wrong
type: decision
status: accepted
summary: One page with nine places to look and ten ways to show a fault replaces the skill case-breakdown and its lenses, methods and case tables.
date: 2026-12-26
decision_makers: human
supersedes: ["0061"]
---
# 0096: Looking for what can go wrong

## What changed and why

This record replaces [ADR 0061](superseded/0061-review-method.md). The skill `case-breakdown` held about 7,400 words of lenses, methods and rules for tables. Agents filled in the tables, and a lens could be dropped only with a written acceptance of the risk.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **The skill goes.** One page, "What can go wrong", names places to look and ways to show a fault. Both advisors and `review-work` carry it.
- **It is a way to think, no form.** No table, no record of what was left out.
- **How a review runs** stands in `review-work`; who reviews stands in [ADR 0084](0084-who-checks-a-change.md), and which faults count in [ADR 0085](0085-faults.md).

## Considered and rejected

- Keeping the catalog beside the short page: two sources, and the long one is read last.
- Dropping the methods too: a few of them found faults that plain reading did not, such as reversing a rule to see whether a test notices.

## Consequences

- Somebody who installed the skill alone deletes its folder by hand. The release notes say so.

## Where it runs

- [What can go wrong](../../template/agents/components/what-can-go-wrong.md) and [review work](../../template/agents/skills/review-work/SKILL.md)
