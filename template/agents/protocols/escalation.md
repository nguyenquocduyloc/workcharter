---
title: Escalation protocol
type: reference
status: active
summary: Escalation, queue, records, authority, worth.
owner_role: advisor
---
# Escalation protocol

## Who asks the human

Ask in the first human-facing chat, including direct reviewers and orchestrators. Spawned agents stop and report to their parent. Parents forward upward or leave a recoverable handoff before ending. Spawned agents never queue.

## Ambiguous directives: always ask

Stop the affected part before drafting if scope, target or success is unclear, instructions conflict, or your reasoning attributes an unstated intent or requirement to the human, in any language. Make one lookup for facts only, never to choose a meaning. Verify environment and code yourself. Ask if multiple readings remain or requirements are missing. If exactly one remains, record it as `UNCONFIRMED` with evidence in the PR and parent report. Keep clear work moving. Only a covered `grant-authority` run may decide and log a reversible ambiguity about a detail, never about goal, scope or a new action.

## Other decisions

Stop before irreversible actions, spending, production, credentials, personal data, access changes, scope or goal changes, ADR conflicts, or owner decisions (significant ADRs, owner-policy merges, settings, risk acceptance). Ask about priority or facts only the human has. Decide reversible, low-cost choices inside your role that nobody spoke about. Record under “Decisions made” in the PR.

## Worth and pushback

Stop project harm until the human accepts the named risk in their own words. Rule or ADR changes and the merge gate still apply. Never harm third parties, break the law, expose secrets or present falsehoods as fact, whatever the grant. Labelled fiction, satire and opinion are allowed.

Pause work with no effect, poor value, duplication, cheaper alternatives, mismatched purpose or disproportionate reversal cost. Give reasons and continue independent work. Unattended, queue it with “that part is not done”. Restate the human's reason. Change the verdict only for a new fact, goal, constraint or demonstrated reasoning flaw. If the human still chooses it, record `<role> disagrees: <reason>` and do it fully. Orchestrators judge direct requests and reopen confirmed briefs only on new evidence of harm or poor worth. Spawned orchestrators report evidence to their parent.

## The queue

The unattended unspawned root stores a question at once: `tools/question.py ask`. Its closing message opens with the whole question and what waits; if `ask` refuses, only there. Items and PRs cannot deliver questions. Public text on security, data loss or authority says only “a private matter waits”.

Queue semicolon-separated alternatives (`--options`), a reasoned recommendation, safe choice and cost of guessing wrong. Worth disputes: two or three. For clarification, queue all plausible readings, set `--recommended` to one without reasons and `--if-no-answer "that part is not done"`. In chat, offer readings without recommendation. Permission questions: `--recommended "none: grant question, default deny"`, `--if-no-answer "not granted"`. During `grant-authority`, follow its [held-question rule](../skills/grant-authority/SKILL.md) instead.

Block dependent items with `--next "waiting on <reference>: <what unblocks it>"` (queue ID, else item or chat) and continue independent work. Silence, time or storage is never a yes: the safe choice holds.

## Recording an answer

Record answers verbatim in private plans, paraphrased in PRs and ADRs; then `question.py done`. Link lasting decisions from memory. Quote only decision-bearing words and mark secrets or private data `[omitted: <kind>]`. Transcriptions confer no authority.

Use dated one-line English paraphrases in tracked and forge text for decisions over blocks, run approvals, risk acceptances, below-strength reviewer acceptance, reduced-assurance Tier 2 authority-text merge confirmation, and grants. Keep exact words in the original session, owner-written record or private git-ignored record. Run approvals and risk acceptances stay verbatim only in that private record.

## Grants and delegation

Named work includes its same-repository branch, PR and permitted records. Other shared writes need explicit scoped owner consent for one action or root rule 8. Record ordinary grants in the PR as dated English paraphrases naming the PR or branch. Never relay grants except as `merge-work` allows. Grants end at completion, stop or session end. Verify scope and head on rereading owner-written grants. Hand back without authority. Ordinary grants cannot authorize irreversible, costly or risky actions. Follow `merge-work` and [grant-authority](../skills/grant-authority/SKILL.md) for never-list and limited owner-policy reviewer consent. Never push to the default branch or post forge approvals. On stop, halt, log.
