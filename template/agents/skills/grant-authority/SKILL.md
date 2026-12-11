---
name: grant-authority
description: Hands the advisor session bounded authority to run a confirmed plan plus named higher-level actions that the invoker holds and selects one by one, each with a scope and expiry, a decision log, an optional unattended run with caps and a morning report, and a fixed never-list. Runs only when you start it.
metadata:
  invocation: user
---
# Grant authority

Use this skill when the invoker wants to hand the advisor's session everything `grant` covers plus specific higher-level actions named one by one from a confirmed plan — including for an unattended run (for example overnight). The invoker can hand over only authority the invoker holds; owner-reserved actions can be granted only by the owner (a collaborator may invoke this skill for authority they hold, never for owner-reserved actions). Full rules, the fixed never-list, caps and the report format live in [rules](references/rules.md).

## Steps

1. Verify a confirmed plan exists (in a workcharter project, an advisor plan in `work/plans/` with status `confirmed`; a `draft` plan is not a grant). Extract the candidate higher-level actions from that plan.
2. Grill the invoker ([rules](references/rules.md)). Every grant question defaults to deny and carries no recommendation. Ask the higher-level actions as one multi-select list taken from the confirmed plan, with none preselected; no answer means none granted. For each selected action, verify the invoker holds that authority (owner-reserved actions require the owner) and set its exact scope and expiry.
3. Set the run's overall expiry, optional unattended end time and caps (time, pull requests, fix loops, spend on already-paid services), and which never-list items the harness enforces mechanically versus by text only.
4. Restate the full grant (each named action with its scope and expiry, caps, never-list enforcement status) and wait for the invoker's explicit confirmation verbatim before starting.
5. Execute within the confirmed grant. Keep the grant in the advisor's own session: never relay it to delegates. Delegates build and hand back; this session runs every named granted action (and follows the merge policy and merge guard in a workcharter project when they apply).
6. Handle unexpected cases by [rules](references/rules.md): reversible cases — decide, log the decision and reason, continue; irreversible cases or any action the grant did not name — deny it (do not perform it), queue the question (`work/HUMAN.md` in a workcharter project, or the report's queued questions standalone), continue with other work.
7. Stop immediately at the first cap reached, at expiry (or the unattended end time), on "stop", or when the session ends. Write the morning report ([rules](references/rules.md)).

## Verify

- Every granted higher-level action came from the confirmed plan, was selected from an unpreselected default-deny list with no recommendation, carries an explicit scope and expiry, and stayed within the invoker's own authority.
- No never-list item was crossed, no authority was relayed to a delegate, and every unexpected reversible decision was logged.
- The report lists completed work with evidence, advisor decisions, queued questions, next steps, and every never-list item held by text only.

## Stop and ask

- No confirmed plan exists, or the invoker tries to grant authority they do not hold (including a collaborator attempting to grant an owner-reserved action).
- A never-list boundary is reached: refuse unconditionally.
- An irreversible unexpected case or an unnamed action arises: deny, queue the question, and keep working on independent tasks.
