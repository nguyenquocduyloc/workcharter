---
title: Roles
type: decision
status: superseded
summary: The harness has four roles (advisor, orchestrator, builder, reviewer) chosen by an admission test; the advisor runs confirmed work one of three ways, and a role lands its own record on its item branch under a reviewer write limit.
date: 2026-12-10
decision_makers: human
supersedes: ["0006", "0018", "0020", "0024"]
superseded_by: ["0051"]
---
# 0035: Roles

## Context

A fresh session costs context and a handoff, while review needs independence and routine work can usually continue in the same session. Eight roles made the planner and orchestrator hold adjacent steps of one flow, the scribe ran only when a handoff line said so, the researcher handed its answer to a caller that kept the item, and security needed a separate session to re-read a diff the reviewer already held. The chain of command is owner, advisor, orchestrator, then builder and reviewer. An advisor that always spawns a session costs more than it protects, because review independence already comes from the tiers. A role also needs to know whether pushing to its own item branch needs a grant.

## Decision

- **Four roles.**

  | Role | Is | Owns |
  |---|---|---|
  | `advisor` | Shapes a shared understanding with the owner, writes the confirmed brief, records decisions, keeps the harness sound | `docs/decisions/`, `agents/`, `design.md` |
  | `orchestrator` | Turns a request or a brief into briefed items, dispatches builders and reviewers, keeps the docs and changelog true, merges as the project's merge policy allows | `work/`, `docs/` except `docs/decisions/`, `CHANGELOG.md`, `brief.md`, `plan.md`, `tasks.md`, `research.md` |
  | `builder` | Implements an item exactly as briefed and never merges | the code folders and `tools/` |
  | `reviewer` | Verifies independently, applies the security lens when the brief or the tier requires one, routes the item on | `review.md`, `security-review.md`, `docs/security/`, `agents/evals/` |

  The owner approves only the shared understanding. The advisor is both a role and a skill: the skill is the method of a session the owner starts (modes, questions, spawning); the role is the charter that owns `docs/decisions/` and `agents/` and is the maker of the brief the orchestrator executes.
- **Where the old roles went.** The planner and the scribe are the orchestrator (briefs, plans, tasks, docs, changelog). The architect is the advisor (decisions, harness, design). The researcher is the `research-question` skill, shared by the advisor and the orchestrator, with `research.md` as the orchestrator's item file. Security is a lens of the reviewer: the `review-security` skill and `security-review.md` ship in every project, and the `security` module keeps only `docs/security/` and `SECURITY.md`. The builder declares the documentation and changelog changes the work needs. The orchestrator owns those updates, and the reviewer checks the declaration and the resulting files against the diff.
- **Admission test.** Add a role only if it has at least one of: exclusive ownership of paths or work-item files; a different access level from its callers; the checker half of a maker and checker pair; work output large enough to need its own context window. Any other method stays a skill. The test is necessary, not sufficient: a role that passes it can still be better as a hat of its neighbor when one session does both steps of one flow. QA work stays with the existing roles until real-agent baselines show test quality is the failing step.
- **Hats and review.** A session may wear more than one role and says so in the pull request description. Review is done by a fresh session independent of the build. Use a separate context for isolated or restricted work where it helps.
- **The advisor's three ways.** In Implement mode the advisor chooses one way for the confirmed work.
  1. *Do it yourself*: small work, at most one pull request of about Tier 0 or Tier 1 size (up to about 300 changed lines) with no open design decision, or an operation the owner asked for such as a merge, a tag or a release. The advisor wears the builder role and, for a merge, the role the merge policy names, and spawns no builder.
  2. *Orchestrate it yourself*: medium work, one or two pull requests or work that gains from the advisor's context. The advisor follows `orchestrate-work` itself: it spawns builders and reviewers and does not build.
  3. *Delegate to an orchestrator*: large work, several pull requests, long-running work or an already heavy advisor context. The advisor spawns an orchestrator with the confirmed brief and does not interfere until it reports.

  The advisor states the way and the reason in the Confirm statement and the owner accepts both together. Midway the advisor may move only up, with a one-line notice, and never down without the owner. A tag, a release or any other irreversible action still needs the owner's explicit request; a merge follows the project's merge policy. The tier comes from the diff, computed with the project's review-tier tool when it has one. Whoever builds never reviews their own work above Tier 0, the advisor included. Tier 1 keeps an independent reviewer in a fresh context even when the advisor built the change, by the owner's explicit choice; Tier 2 needs a reviewer from a different vendor than the builder plus the security lens.
- **Advisor wording rules.** The advisor replies in the language of the owner's latest message while files stay in English. When the owner says not to ask but a high-risk point, an ambiguity or a contradiction remains, the advisor still asks exactly that question, briefly, and says why; listing it as an assumption is not enough. The advisor does not spawn a builder for work it can do itself.
- **A role's own branch.** A role's own commits to its item's pull-request branch in the same repository are part of the briefed work, not shared state, and need no grant under either merge policy. That branch is neither a fork nor the default branch. The builder pushes code and records. The reviewer pushes only the record files that the landing procedure lists, after its linear-history and file-list checks. The default branch, forks, merges, forge approvals and pull-request comments stay shared state.
- **Reviewer limit.** The reviewer never pushes code or a file outside that record list, approves on the forge, merges or comments on the pull request. This limit is stated once, in the reviewer charter.
- **Landing the record.** One procedure owns how a review record lands and the status is posted. Only the role's own record changes may land; an unexpected change stops the procedure. The tier is calculated before landing, even without a tracker, and again after tracked records land; a floor above the review performed stops the push and the status. The reviewed-files manifest is recorded on the landed head, reconciled with the live pull request, and the status is posted on that head under the `agent` policy, or under `owner` only with the owner's own grant for that write; otherwise the verdict is returned without a status. A human's acceptance of a major finding carries forward only across a checked record-only range.

## Considered and rejected

- Eight roles, or eight plus the advisor as a ninth: a charter to read, a handoff to write and a session to start for each, with no new access or independence.
- The advisor as a kind of session rather than a role: it owns `docs/decisions/` and `agents/` and writes the brief, so it needs a charter to be checked against.
- Two roles, a maker and a checker: nobody would own the owner's confirmation or the dispatch.
- "The advisor builds nothing and merges nothing": every small change or owner-requested operation would cost a session and a hand-over.
- Choosing the way by changed lines alone: lines do not say whether the advisor's context helps or whether a design decision is open.
- Treating every push to the item branch as shared state needing a grant, and letting the reviewer push fixes as well as records: the first adds a round trip to briefed work, the second makes the reviewer change the work it judges.

## Consequences

- Four charters instead of eight, a roster that mirrors the chain of command, and a security reading with no hand-over.
- The orchestrator is the busiest role and the reviewer carries two methods; the rule that a brief's author is not its only reviewer matters more.
- An advisor that builds holds more in one context and wears two roles, which the pull request description declares but no tool enforces. A wrong size estimate costs a move up and a notice.
- The reviewer must inspect every intervening commit when landing a record, not only the final diff.

## Where it runs

- [Dispatch and charters](../../../template/agents/README.md); the [advisor charter](../../../template/agents/roles/advisor/ROLE.md) and the [reviewer charter](../../../template/agents/roles/reviewer/ROLE.md) (the reviewer's limit).
- [Spawning reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/spawning.md) (the three ways) and [`orchestrate-work`](../../../template/agents/skills/orchestrate-work/SKILL.md).
- [Review tiers and "Land the record, then post the status"](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/review-tiers.md); the [review protocol](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/protocols/review.md#independence) (a brief's author is not its only reviewer).
- Template tests in [`tests/test_template.py`](../../../tests/test_template.py) check that each profile ships exactly the four roles; the [record-landing tests](../../../tests/test_record_landing.py).
