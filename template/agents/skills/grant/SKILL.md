---
name: grant
description: Hands the advisor session bounded authority to run a confirmed plan using only what agents may already do in the project plus decisions the user answered beforehand, with expiry, caps, a decision log, an optional unattended run and morning report, and a fixed never-list. Runs only when you start it.
metadata:
  invocation: user
---
# Grant

Use this skill when the user wants the advisor's session to run a confirmed plan under bounded authority — including unattended (for example overnight) — without granting any new kind of action. This skill hands the session only what agents may already do in the project, plus decisions the user answered beforehand in the confirmed plan. Full rules, the fixed never-list, caps and the report format live in [rules](references/rules.md).

## Steps

1. Verify a confirmed plan exists (in a workcharter project, an advisor plan in `work/plans/` with status `confirmed`; a `draft` plan is not a grant). If the user asks for actions beyond what agents may already do, stop and direct them to `grant-authority`.
2. Grill the user to bound the run ([rules](references/rules.md)). Every grant question defaults to deny and carries no recommendation. Set the exact scope, expiry, optional unattended end time and caps (time, pull requests, fix loops, spend on already-paid services), and which never-list items the harness enforces mechanically versus by text only.
3. Restate the grant (scope, expiry, caps, never-list enforcement status) and wait for the user's explicit confirmation verbatim before starting.
4. Execute the confirmed plan within the grant. Keep the grant in the advisor's own session: never relay it to delegates. Delegates build and hand back; this session runs any authorized shared-state action (and follows the merge policy and merge guard in a workcharter project when they apply).
5. Handle unexpected cases by the rule in [rules](references/rules.md): for a reversible case, decide, log the decision and its reason, and continue; for an irreversible case or any unnamed action, deny it (do not perform it), queue the question (`work/HUMAN.md` in a workcharter project, or the report's queued questions standalone), and continue with other work.
6. Stop immediately at the first cap reached, at expiry (or the unattended end time), on "stop", or when the session ends. Write the morning report ([rules](references/rules.md)).

## Verify

- The grant rested on a confirmed plan and the user's explicit confirmation, with every question default-deny and unrecommended.
- No never-list item was crossed, no authority was relayed to a delegate, and every unexpected reversible decision was logged.
- The report lists completed work with evidence, advisor decisions, queued questions, next steps, and every never-list item held by text only.

## Stop and ask

- No confirmed plan exists, or the user requests actions beyond what agents may already do (`grant-authority` is needed).
- A never-list boundary is reached: refuse unconditionally.
- An irreversible unexpected case or an unnamed action arises: deny, queue the question, and keep working on independent tasks.
