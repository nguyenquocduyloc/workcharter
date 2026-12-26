---
title: Roles
type: decision
status: superseded
superseded_by: ["0060"]
summary: The harness has four roles (advisor, orchestrator with orchestrate and dispatch modes, builder writing branch docs and optionally carrying several related pull requests, and reviewer) chosen by an admission test; independence rests on role and fresh session (different vendor optional), and a role lands its own record on its item branch under a reviewer write limit.
date: 2026-12-18
decision_makers: human
supersedes: ["0006", "0018", "0020", "0024", "0035"]
---
# 0051: Roles

## What changed and why

Four role duties and independence rules changed from ADR 0035 to remove extra round trips, define dispatch authority, and let single-vendor and single-model users finish reviews:

1. **Pre-review documentation duty.** Waiting on the orchestrator for branch docs cost two extra hand-overs per pull request. The builder now writes item-specific `docs/` updates that inherit orchestrator ownership on the branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners), the orchestrator lands `CHANGELOG.md` and cross-PR doc edits before pinning the review head, and the reviewer verifies `Docs to update:`, docs, and changelog on the pinned review head.
2. **Multiple pull requests per builder.** One builder may carry several related pull requests sequentially or in parallel worktrees to reuse context, keeping each one topic from `main` with a separate independent reviewer per pull request. Branch a dependent pull request from `main` only after the pull request it depends on has merged (no stacking).
3. **Orchestrator modes.** Dispatch runs at a `medium` floor on a confirmed plan. Orchestrate runs at `medium-high` or above for judgment. The Decision section defines which actions each mode may take and when Dispatch must escalate.
4. **Independence without a mandatory second vendor.** Tier 1 and Tier 2 reviews no longer demand a different vendor: Tier 1 uses an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), and Tier 2 uses a fresh session (a new session with no memory of the build) in the reviewer role with the strongest review model available (at least the builder's), the security lens and mechanical evidence, with a different vendor optional. Work-item identity checks compare role and optional public session aliases instead of rejecting same-model or same-vendor agents.

Everything else from ADR 0035 stands unchanged and is restated here whole per ADR 0031.

## Context

A fresh session costs context and a handoff, while review needs independence and routine work can usually continue in the same session. Eight roles made the planner and orchestrator hold adjacent steps of one flow, the scribe ran only when a handoff line said so, the researcher handed its answer to a caller that kept the item, and security needed a separate session to re-read a diff the reviewer already held. The chain of command is owner, advisor, orchestrator, then builder and reviewer. An advisor that always spawns a session costs more than it protects, because review independence already comes from the tiers. A role also needs to know whether pushing to its own item branch needs a grant.

## Decision

- **Four roles.**

  | Role | Is | Owns |
  |---|---|---|
  | `advisor` | Shapes a shared understanding with the owner, writes the confirmed brief, records decisions, keeps the harness sound | `docs/decisions/`, `agents/`, `design.md` |
  | `orchestrator` | Turns a request or a brief into briefed items, dispatches builders and reviewers, lands `CHANGELOG.md` and cross-PR doc edits before pinning the review head, merges as the project's merge policy allows | `work/`, `CHANGELOG.md`, `brief.md`, `plan.md`, `tasks.md`, `research.md`, and cross-PR coherence across `docs/` except `docs/decisions/` and `docs/security/` |
  | `builder` | Implements an item exactly as briefed, updates item-specific `docs/` files that inherit orchestrator ownership on its branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners), and never merges | the code folders, `tools/`, and item-specific `docs/` updates on its branch where the path inherits orchestrator ownership |
  | `reviewer` | Verifies independently, verifies `Docs to update:`, docs, and `CHANGELOG.md` on the pinned review head, applies the security lens when the brief or the tier requires one, routes the item on | `review.md`, `security-review.md`, `docs/security/`, `agents/evals/` |

  The owner approves only the shared understanding. The advisor is both a role and a skill: the skill is the method of a session the owner starts (modes, questions, spawning); the role is the charter that owns `docs/decisions/` and `agents/` and is the maker of the brief the orchestrator executes.
- **Where the old roles went.** The planner and the scribe are the orchestrator (briefs, plans, tasks, `CHANGELOG.md`, cross-PR doc coherence). The architect is the advisor (decisions, harness, design). The researcher is the `research-question` skill, shared by the advisor and the orchestrator, with `research.md` as the orchestrator's item file. Security is a lens of the reviewer: the `review-security` skill and `security-review.md` ship in every project, and the `security` module keeps only `docs/security/` and `SECURITY.md`. The builder writes item-specific `docs/` updates that inherit orchestrator ownership on its branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners) and declares documentation and changelog needs in `Docs to update:`. Before pinning the review head, the orchestrator lands `CHANGELOG.md` and cross-PR doc edits it owns, and the reviewer verifies that declaration, the updated docs, and the changelog on the pinned review head.
- **Orchestrator modes.** In every mode the orchestrator never downgrades a reviewer's finding, never accepts a major (only the owner does, in their own words or through a grant that explicitly covers it) and never clears a merge on a disputed severity. Dispatch mode (at least `medium`) may only dispatch from a confirmed plan, read results and run the gates. In Dispatch mode, never classify findings and never split. Escalate when a request hits any of these restrictions or when you encounter a surprise or disputed severity. Orchestrate mode (at least `medium-high`) may split under [ADR 0048](0048-fix-loops.md) and run one blind adjudication if majors remain after the PR round budget set at Confirm is spent.
- **Multiple pull requests per builder.** One builder may carry several related pull requests sequentially or in parallel worktrees, keeping each one topic from `main` with a separate independent reviewer per pull request. Branch a dependent pull request from `main` only after the pull request it depends on has merged (no stacking).
- **Admission test.** Add a role only if it has at least one of: exclusive ownership of paths or work-item files; a different access level from its callers; the checker half of a maker and checker pair; work output large enough to need its own context window. Any other method stays a skill. The test is necessary, not sufficient: a role that passes it can still be better as a hat of its neighbor when one session does both steps of one flow. QA work stays with the existing roles until real-agent baselines show test quality is the failing step.
- **Hats and review.** A session may wear more than one role and says so in the pull request description. Review is done by a fresh session independent of the build. Use a separate context for isolated or restricted work where it helps.
- **The advisor's three ways.** In Implement mode the advisor chooses one way for the confirmed work.
  1. *Do it yourself*: small work, at most one pull request of about Tier 0 or Tier 1 size (up to about 300 changed lines) with no open design decision, or an operation the owner asked for such as a merge, a tag or a release. The advisor wears the builder role and, for a merge, the role the merge policy names, and spawns no builder.
  2. *Orchestrate it yourself*: medium work, one or two pull requests or work that gains from the advisor's context. The advisor follows `orchestrate-work` itself: it spawns builders and reviewers and does not build.
  3. *Delegate to an orchestrator*: large work, several pull requests, long-running work or an already heavy advisor context. The advisor spawns an orchestrator with the confirmed brief and does not interfere until it reports.

  The advisor states the way and the reason in the Confirm statement and the owner accepts both together. Midway the advisor may move only up, with a one-line notice, and never down without the owner. A tag, a release or any other irreversible action still needs the owner's explicit request; a merge follows the project's merge policy. The tier comes from the diff, computed with the project's review-tier tool when it has one. Whoever builds never reviews their own work above Tier 0, the advisor included. Tier 1 keeps an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build) even when the advisor built the change, by the owner's explicit choice (no vendor condition); Tier 2 needs a fresh session (a new session with no memory of the build) in the reviewer role using the strongest review model available and at least the builder's, plus the security lens and mechanical evidence (a different vendor is optional).
- **Advisor wording rules.** The advisor replies in the language of the owner's latest message while files stay in English. When the owner says not to ask but a high-risk point, an ambiguity or a contradiction remains, the advisor still asks exactly that question, briefly, and says why; listing it as an assumption is not enough. The advisor does not spawn a builder for work it can do itself.
- **A role's own branch.** A role's own commits to its item's pull-request branch in the same repository are part of the briefed work, not shared state, and need no grant under either merge policy. That branch is neither a fork nor the default branch. The builder pushes code, branch docs and records. The reviewer pushes only the record files that the landing procedure lists, after its linear-history and file-list checks. The default branch, forks, merges, forge approvals and pull-request comments stay shared state.
- **Reviewer limit.** The reviewer never pushes code or a file outside that record list, approves on the forge, merges or comments on the pull request. This limit is stated once, in the reviewer charter.
- **Landing the record.** One procedure owns how a review record lands and the status is posted. Only the role's own record changes may land; an unexpected change stops the procedure. The tier is calculated before landing, even without a tracker, and again after tracked records land; a floor above the review performed stops the push and the status. The reviewed-files manifest is recorded on the landed head, reconciled with the live pull request, and the status is posted on that head under the `agent` policy, or under `owner` only with the owner's own grant for that write; otherwise the verdict is returned without a status. A human's acceptance of a major finding carries forward only across a checked record-only range.

## Considered and rejected

- Eight roles, or eight plus the advisor as a ninth: a charter to read, a handoff to write and a session to start for each, with no new access or independence.
- The advisor as a kind of session rather than a role: it owns `docs/decisions/` and `agents/` and writes the brief, so it needs a charter to be checked against.
- Two roles, a maker and a checker: nobody would own the owner's confirmation or the dispatch.
- "The advisor builds nothing and merges nothing": every small change or owner-requested operation would cost a session and a hand-over.
- Choosing the way by changed lines alone: lines do not say whether the advisor's context helps or whether a design decision is open.
- Treating every push to the item branch as shared state needing a grant, and letting the reviewer push fixes as well as records: the first adds a round trip to briefed work, the second makes the reviewer change the work it judges.
- Keeping the pre-review docs hand-over round trip or always running dispatch on `medium-high`: both wasted turns or high-tier quota when scoped rules and hard escalation keep quality intact.

## Consequences

- Four charters instead of eight, a roster that mirrors the chain of command, and a security reading with no hand-over.
- The orchestrator focuses on coordination, `CHANGELOG.md`, cross-PR coherence, and merges, with a defined `medium` dispatch floor that escalates every surprise or severity dispute rather than downgrading.
- Builders write branch docs before `review` and can carry several related pull requests while keeping each topic separate and independently reviewed.
- Single-vendor and single-model users can satisfy Tier 1 and Tier 2 checks through role separation, fresh sessions, strongest available review models, security lenses, and mechanical evidence.
- An advisor that builds holds more in one context and wears two roles, which the pull request description declares; identity checks enforce role inequality and compare optional public session aliases without locking out same-model reviews in fresh sessions.

## Where it runs

- [Dispatch and charters](../../../template/agents/README.md); the [advisor charter](../../../template/agents/roles/advisor/ROLE.md), [orchestrator charter](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/roles/orchestrator/ROLE.md.jinja), [builder charter](../../../template/agents/roles/builder/ROLE.md), and the [reviewer charter](../../../template/agents/roles/reviewer/ROLE.md) (the reviewer's limit).
- [Spawning reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/spawning.md) (the three ways) and [`orchestrate-work`](../../../template/agents/skills/orchestrate-work/SKILL.md).
- [Review tiers and "Land the record, then post the status"](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/review-tiers.md); the [review protocol](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/protocols/review.md#independence) (a brief's author is not its only reviewer); [models by tier](../../../template/agents/models.md).
- Template tests in [`tests/test_template.py`](../../../tests/test_template.py) check that each profile ships exactly the four roles; [`tests/test_independence.py`](../../../tests/test_independence.py); the [record-landing tests](../../../tests/test_record_landing.py).
