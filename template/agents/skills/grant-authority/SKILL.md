---
name: grant-authority
description: Hands the advisor session bounded authority to run a confirmed plan plus named higher-level actions that the invoker holds and selects one by one, each with a scope and expiry, a decision log, an optional unattended run with caps and a morning report, and a fixed never-list. Runs only when you start it.
metadata:
  invocation: user
---
# Grant authority

Use this skill when the invoker (the owner or a collaborator) wants to hand the invoking session — in a workcharter project, the advisor's session — everything `grant` covers plus specific higher-level actions named one by one from a confirmed plan, including for an unattended run (for example overnight). The invoker can hand over only authority the invoker holds; owner-reserved actions can be granted only by the owner (if the session cannot tell whether the invoker is the owner, treat them as a collaborator and deny and queue owner-reserved actions for the owner). Full rules, the fixed never-list, caps and the report format live in [rules](references/rules.md).

## Steps

1. Verify a confirmed plan exists (in a workcharter project, an advisor plan in `work/plans/` with status `confirmed`; a `draft` plan is not a grant). Extract the candidate higher-level actions from that plan.
2. Grill the invoker in this session ([rules](references/rules.md)). Every grant question defaults to deny and carries no recommendation. Ask the higher-level actions as one multi-select question split into lists of at most 6 options each, with none preselected; no answer means nothing is granted. For each selected action, verify the invoker holds that authority (treat unknown identity as collaborator; owner-reserved actions require the owner) and set its exact scope and expiry; for an irreversible, costly or risky one, state the risk. `grant` never covers an irreversible, costly or risky action, including a previously answered plan decision. Only `grant-authority`, invoked by the harness-identified owner, can grant one, naming the action with the owner accepting its risk in the same session. The owner's acceptance is in their own words, else it is not granted (a collaborator's invocation cannot grant it).
3. Set the run's overall expiry, optional unattended end time and caps (time, distinct pull requests opened, fix loops, spend on prepaid or subscribed capacity), and list each never-list item per part and target as `enforced by <control> for <targets>` or `held by text only`.
4. Restate the full grant (each named action with its single-use scope and expiry, caps, and the never-list control table) and wait for the invoker's explicit confirmation verbatim in this session before starting. Do not start before the invoker confirms the never-list control list; a written record, PR approval or queue answer never starts, extends or renews this grant.
5. Execute within the confirmed grant. The session the invoker started this skill in holds the grant (in a workcharter project, the advisor's session) and never relays it to delegates. Delegates build and hand back; this session runs every named granted action and never takes over the reviewer's duties (the `agent-review` status; at Tier 0 the builder posts its own self-check status); it merges only through the merge guard recipe in a workcharter project; with no guard it does not merge. Once an action's named scope is done, it is used up and never reused for other targets.
6. Handle unexpected cases by [rules](references/rules.md): a reversible choice of how to do the granted work or a named action — decide, log the decision and reason, continue; an irreversible choice, goal/scope ambiguity, or any new action the grant did not name (even if reversible; unnamed wins) — deny it (do not perform it), ask in chat (attended) or queue the question (unattended; a grant question uses `--recommended "none: grant question, default deny"` and the default "not granted"), continue with other work.
7. Stop immediately at the earliest of expiry, end time, first cap reached other than the pull-request cap (reaching that one means opening no new pull request; work on the pull requests already open continues within the other caps and the end time), "stop", or session end (never reused by a later session). Write the morning report ([rules](references/rules.md)).

## Verify

- Every granted higher-level action came from the confirmed plan, was selected from unpreselected default-deny lists (at most 6 options each) with no recommendation, stayed within the invoker's authority and single-use scope, and the invoker confirmed the never-list control list in-session before the run started.
- No never-list item was crossed, no authority was relayed to a delegate, and every unexpected reversible decision was logged.
- No branch was deleted except the head branch of a pull request this run opened from a branch it created during this run, deleted by the guarded merge after all of its commits were on the default branch; no worktree was removed except a temporary one a recipe created and removed in the same step; every text-only part of the never-list is in the report.
- The report lists completed work with evidence, advisor decisions, queued questions, next steps, and every never-list item held by text only.

## Stop and ask

- No confirmed plan exists, or the invoker tries to grant authority they do not hold (including a collaborator or unverified invoker attempting to grant an owner-reserved action).
- A never-list boundary is reached: refuse unconditionally.
- An irreversible case, goal/scope ambiguity or an unnamed action (even if reversible) arises: deny, ask in chat (attended) or queue (unattended), and keep working on independent tasks.
