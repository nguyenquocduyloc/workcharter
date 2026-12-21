---
title: Escalation protocol
type: reference
status: active
summary: Escalation, queue, records, authority and worth.
owner_role: advisor
---
# Escalation protocol

## Who asks the human

Ask in chat in the first session the human is in, including direct reviewers and orchestrators. Spawned agents stop and report to their parent. Each parent forwards upward. Forward pending questions or leave a recoverable handoff. Spawned agents never queue.

## Ambiguous directives: always ask

Stop the affected part before drafting if scope, target or success is unclear, instructions conflict, or your reasoning attributes an unstated intent or requirement to the human, in any language. Make one lookup for facts only, never to choose a meaning. Verify environment and code yourself. Ask if multiple readings remain or a requirement is missing. If exactly one reading remains, record it as `UNCONFIRMED` with evidence and show it in the PR and parent report. Keep clear work moving. Only a covered `grant-authority` run may decide and log a reversible ambiguity about a detail, never about goal, scope or a new action.

## Other decisions

Stop before irreversible actions, spending, production, credentials, personal data, access changes, scope, goal or priority changes, ADR conflicts, or owner decisions (significant ADRs, owner-policy merges, settings, risk acceptance, facts only the human has). Decide reversible, low-cost choices inside your role that nobody spoke about. Record them under “Decisions made” in the PR.

## Worth and pushback

Stop project harm until the human accepts the named risk in their own words. Rule or ADR changes and the merge gate still apply. Never harm third parties, break the law, expose secrets or present falsehoods as fact, whatever the grant. Labelled fiction, satire and opinion are allowed.

Pause work with no effect, poor value, duplication, a cheaper path, the wrong purpose or disproportionate reversal cost. Give reasons and continue independent work. Unattended, queue it with “that part is not done”. Restate the human's reason. Change the verdict only for a new fact, goal, constraint or demonstrated reasoning flaw. If the human still chooses it, record `<role> disagrees: <reason>` and do it fully. Orchestrators judge direct requests and reopen confirmed briefs only on new evidence of harm or poor worth. Spawned orchestrators report evidence to their parent.

## The queue

The unattended unspawned root uses `python3 tools/question.py ask` to store questions in `work/HUMAN.md`. Human-facing askers record risky decisions there too. The advisor reads open entries at session start. Items and PRs alone cannot deliver questions.

Queue a recommendation, default and cost of guessing wrong. In chat, show plausible readings without recommending one. Queue the leaning as `--recommended`, with `--if-no-answer "that part is not done"`. Permission questions use `--recommended "none: grant question, default deny"` and `--if-no-answer "not granted"`. During `grant-authority`, follow its [held-question rule](../skills/grant-authority/SKILL.md) instead.

Block dependent items with `--next "waiting on <reference>: <what unblocks it>"` (queue ID, else item or chat) and continue independent work. After seven days, orchestrators apply eligible defaults with `question.py answer --by orchestrator` and note them in the PR. Ambiguous and irreversible decisions never auto-default.

## Recording an answer

Record answers verbatim in the PR. Link lasting decisions from memory. Quote only decision-bearing words and mark secrets or private data `[omitted: <kind>]`. Agents transcribe with `--by <role>`. Transcriptions confer no authority.

Use dated one-line English paraphrases in tracked and forge text, including queue entries, for run approvals and risk acceptances, below-strength reviewer acceptance, reduced-assurance Tier 2 authority-text merge confirmation, and any grant containing either review decision. Keep exact words in the original session, owner-written record or private git-ignored record. Run approvals and risk acceptances stay verbatim only in that private record.

## Grants and delegation

Named work includes its same-repository branch, PR and permitted records. Other shared writes need explicit scoped owner consent for one action or root rule 8 authority. Quote ordinary grants with dates in the PR, subject to recording exceptions. Never relay grants. They end at completion, stop or session end. Verify scope and head on rereading owner-written grants. Hand back without authority. Ordinary grants cannot authorize irreversible, costly or risky actions. Follow `merge-work` and [grant-authority](../skills/grant-authority/SKILL.md) for the never-list and narrow owner-policy reviewer consent. Never push to the default branch or post forge approvals. On stop, halt and log.
