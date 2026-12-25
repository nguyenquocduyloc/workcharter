---
title: Roles
type: decision
status: accepted
summary: Four roles stay as short charters. What a session may do follows from the project's limits and from who checks its work, not from files that a role owns.
date: 2026-12-26
decision_makers: human
supersedes: ["0071"]
---
# 0088: Roles

## What changed and why

This record replaces [ADR 0071](superseded/0071-roles.md). That record gave each of the four roles its own folders and item files, the orchestrator two modes, and the advisor three ways to have work done. The four charters held about 3,400 words. No tool ever enforced who may edit which file. One of 188 pull request texts named the mode.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **The four roles stay:** advisor, orchestrator, builder, reviewer. A charter says in about 200 words what the role is for, when it is done and when it asks.
- **No role owns files.** The builder also updates the tests, documentation and changelog that its change makes wrong. Two agents that work at the same time never edit the same file.
- **Nobody gives the verdict on their own work** where somebody else has to check it. The reviewer is a fresh session that built none of it. It may be the same model.
- **The size of the job decides who builds.** Whoever can keep the whole in view builds it, an orchestrator or advisor too. An agent may open `orchestrate-work` by itself for three or more parts that must be coordinated, after one line to the user with the number of agents.
- **An orchestrator may merge** where the project lets agents merge, or on the user's yes that was passed on to it.
- **The reviewer changes nothing** except a trifle that alters neither behaviour nor meaning, and only when its brief allows the push.
- **The orchestrator's modes go.** What is left is advice in the model table: a lead that only passes on a finished plan can be a cheaper model and hands back what needs judgement.
- **A new role** needs at least one of: other access than its caller, the checking half of a pair, or so much work that it needs a context of its own. Everything else is a skill. Owning files is no longer a reason.

How advisors start other agents, and which tiers and statuses a review uses, stand in the records on those topics: [ADR 0082](superseded/0082-advisor-method.md), [ADR 0084](0084-who-checks-a-change.md) and [ADR 0086](0086-merging.md).

## Considered and rejected

- No roles at all: the reviewer's independence and its narrower access need a place to stand.
- Keeping file owners as advice: advice that nobody checks and that asks for a second agent for a small repair is not worth its words.

## Consequences

- Only reading and planning stop two agents from editing one file. The lead splits the work so that it does not happen.
- A lead that builds holds more in one session. It has to notice when that is too much.
- The tools still read `owner_role` and the item fields of a charter. They go with the change of the work items.

## Where it runs

- The charters: [advisor](../../template/agents/roles/advisor/ROLE.md), [orchestrator](../../template/agents/roles/orchestrator/ROLE.md), [builder](../../template/agents/roles/builder/ROLE.md), [reviewer](../../template/agents/roles/reviewer/ROLE.md)
- The [model table](../../template/agents/models.md) and [Orchestrate work](../../template/agents/skills/orchestrate-work/SKILL.md)
