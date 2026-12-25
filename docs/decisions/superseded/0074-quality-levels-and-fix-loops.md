---
title: Quality levels and fix loops
type: decision
status: superseded
superseded_by: ["0085"]
summary: The quality level sets the verdict, patching stops at the third blocking verdict on one goal, a change states what is enough before round 1, and only the person may merge over a block, with their own hands.
date: 2026-12-24
decision_makers: human
supersedes: ["0058"]
---
# 0074: Quality levels and fix loops

## What changed and why

This record restates [ADR 0058](0058-quality-levels-and-fix-loops.md) whole. That record gave each level its own number of review rounds (2, 3, 6 or 10), a fallback chosen in advance for each item, a change of method after two fixes that broke something, and a way to accept a major finding so that an agent could pass and merge it. In use, a long limit bought more rounds of the same patching. Rule text never ran out of new situations to find. An accepted major looked like a pass to everybody who read the status later.

The owner decided the points below. This record takes effect when it is merged.

## Decision

The rules stand once, in the shared component [Quality levels](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/quality-levels.md). Everything else points to it. What lifts a block, and what never does, stands in [a component of its own](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/what-lifts-a-block.md), because the first one is full; every skill that carries the first carries this one too, `grant-authority` included, so the rules are there when one skill is installed alone. The steps for the person's own merge over a block stand in [a third component](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/components/merge-over-a-block.md), which only the merging skills carry.

- **Levels.** Four levels set the evidence and which findings block. A decision table names the action for each finding: Fix, Hold or Record. A level that a confirmed brief names stands, and so does a limit the user set there. Older templates told people to fill a "Review-round backstop" field from the table; such a number is nobody's choice and does not stand. What the brief leaves open follows this edition, also for work that has started.
- **Default level.** `usable`, wherever a level is not named, rule text included. Changed rules, documentation and skill text keep the cold reader at `usable`. An ordinary major is then recorded instead of fixed, so the hand-back and the pull request name every open one first, in plain words.
- **When patching stops.** One stop for all levels: the third `blocking` verdict on the same goal, or earlier when a cause returns or a fix creates a new blocking finding for the second time. The lead then changes the method and asks, with one recommendation: cut, promise less, or one different method. A cut or a smaller promise is always a new version with changed files on a new pull request, reviewed whole at its own tier and gates. Every old fault is ranked again there. At most two more verdicts follow. With nobody there the lead takes the first choice that keeps the goal, in this order or the one agreed before, and never waits idle. A fallback the user confirmed for an item counts as agreed before, the brief carries it, and it may give up a criterion when the user confirmed exactly that. The question for the person has one place: the project's queue, linked from the draft, or the draft where there is no queue. A held part is never handed over. No verdict is given while a required check runs, and `agent-review` is never one of these checks. Landing the review record makes a new head, so its own checks are green before a success status. They have only just begun then, so the reviewer waits for them, and whoever merges does too: until they end, at most the time the brief sets, or one hour after the push. When one is red at the moment a verdict is asked for, the first time it goes back to the builder; the second time, whichever it is, it blocks and counts. After the time the brief sets for a check, the reviewer reports without a verdict and other work goes on. The goal is one item of the confirmed plan, or without a plan what the user asked for. The count follows it through new pull requests, sessions and reviewers, and each part of a split goes on from it by itself.
- **What is enough.** Before round 1 the change states its promise, what it leaves out and at most ten situations. The promise includes every confirmed success criterion. The reviewer closes the list in round 1. Later a new situation blocks only when it breaks the promise or touches a red line; the reviewer records others as known limits. A fault that blocked before, or that a fix caused, is never a new situation.
- **A block stays a block.** No acceptance, by the person or a grant holder, turns it into a pass, and no agent merges a blocked or red version. The blocked version keeps its verdict for good, whatever text, level, security setting, tier, rank or reviewer changes around it. The same files are the same version, also in a new commit, branch, copy or pull request. The verdict changes only when all that blocked was missing outside the files and is now there, or when the finding itself is shown to be wrong. Evidence, a green check, a required line and a consent to the work that a rule asks for are outside the files. Until a verdict blocks for want of it, such a consent counts when the brief or the confirmed plan names it as given. After that only the user's own words count. Accepting a defect is no consent to the work. The person may merge it with their own hands, one named fault at a time. The agent prepares the text, names the obstacles and changes no setting. If that merge breaks the default branch, the agent prepares the revert and the person merges it. A tracked item then ends as `done` with the evidence that the human merged it over the named fault; the existing moves allow this, so the tool stays as it is. If no verdict existed, none is invented, and the review that the tier requires is done on the merged head before that. Four cases are never prepared: an exposed secret, harm to others, a breach of the law, a false statement of fact.
- **Who ranks.** The reviewer ranks. At `hardcore` and `extreme` the person settles how severe an ordinary fault is, after the reviewer has proposed a rank and said who is harmed and how. The answer may raise a fault, or settle it among faults that do not block. An answer that lets through a fault proposed as blocking is a decision over a block: the verdict stays, and only the person merges. So no rank opens a merge, as [ADR 0075](0075-advisor-method.md) already says for the advisors. The proposal counts until the answer comes.
- **Unattended runs.** A `grant-authority` run follows the same rules for an absent person. It asks once at its start, each with a default, what an agent cannot settle well alone and no rule settles. One answer can take all defaults. The answers belong to the confirmed grant, and none lifts a rule.

The look-up after one failed fix ([ADR 0073](0073-looking-things-up.md)) comes before the stop and stays as it is. The project's security setting ships as `block`, and only the user sets `allow`. The merge guards and the review tiers in [ADR 0054](0054-merge-gate-and-governance.md) stay as strict as they are.

Other records keep their text. Read these places in them as follows:

- Where [ADR 0054](0054-merge-gate-and-governance.md), [ADR 0061](0061-review-method.md), [ADR 0066](0066-asking-and-authority.md), [ADR 0075](0075-advisor-method.md), [ADR 0071](0071-roles.md) and ADR 0073 name ADR 0048 or ADR 0058, this record holds.
- The review-round backstop and the fallback chosen for each item, in ADR 0066 and ADR 0075, are now the stop and its three choices. A fallback that the user confirms says which choice comes first.
- The owner's or a grant's acceptance of a major, and its carry-forward, in ADR 0071, are gone.

## Considered and rejected

- A round limit for each level: more rounds of the same method do not find another method.
- Letting an agent merge once the person has accepted the fault: the status would say that a review passed which did not.
- One acceptance for everything in advance: it would cover faults that nobody has seen.
- Starting the count again after a split or with a new reviewer: that hides how often the goal has failed.
- An open list of situations: a reader of rule text can always think of one more.
- Repeating a rule in short in each skill that lacks it: the short forms lost parts of it.
- Closing a block by a smaller promise in the pull request text or by an empty commit: the same files would pass that were blocked before.
- Letting a lower rank from the person turn a block into a pass: an agent could then merge what the reviewer proposed to stop.
- Keeping the old limits for work that has started: a brief copied from an older plan would bring them back.

## Consequences

- With no level named, an open ordinary major no longer blocks. A project that wants majors fixed names `solid`.
- Hard work reaches the person sooner, after three failed verdicts at the latest.
- A person who wants to merge over a block needs the rights to do so, and may have to change a ruleset and put it back.
- Known limits and open faults stay visible in the pull request, the hand-back or an issue instead of starting rounds.
- At `hardcore` and `extreme` a person who finds a blocking fault harmless still has to merge with their own hands.
- The stop, the ten situations and the two further verdicts are local policy choices, not measured values.

## Where it runs

- [Orchestrator briefs and fix loop](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/briefs.md) and [Merge](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/merge.md)
- [Review work](../../../template/agents/skills/review-work/SKILL.md), [merge work](../../../template/agents/skills/merge-work/SKILL.md) and the [grant rules](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/grant-authority/references/rules.md)
- [Tests](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/tests/test_quality_levels.py)
