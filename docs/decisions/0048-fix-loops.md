---
title: Fix loops
type: decision
status: accepted
summary: Finding threads with root-cause tags, cumulative counting across batches and reviewers, tightest-cap-first precedence (PR budget default 4 settable at Confirm, per-thread cap 3, grader sub-cap 2, minors 1), early stop after two fix-introduced blocking rounds, pre-fix threat model for grader findings, blind adjudication for disputed majors, split-or-stop triage at caps, and grant-authority reserve reconciliation.
date: 2026-12-18
decision_makers: human
---
# 0048: Fix loops

## Context

A single flat "at most 6 fix loops" cap ([ADR 0043](0043-merge-gate-and-governance.md)) treats every post-review round alike and counts poorly across sequential reviewers, test passes, and batched fixes. Recent runs on complex pull requests spent double-digit fix rounds chasing oscillating grader findings while leaving finished features unmerged, or compounding new regressions inside fix patches before escalating.

Empirical repair-loop studies point in the same direction: multi-turn repair saturates quickly and mostly resolves within the first 3–4 rounds (Kiecker et al., `arXiv:2607.05197`, 2026 preprint), while unconstrained iterative fixing introduces net regressions alongside partial fixes (Wang-Lin et al., `arXiv:2609.10123`, 2026 preprint), and grader/validator loops require checking the threat model and specification contract before tuning tests or heuristics (Anthropic Engineering, Jan 2026; local evidence summary in the [evidence note](https://github.com/nguyenquocduyloc/workcharter/blob/47e566506f551c23ce63babceba261480391c/work/research/2026-12-18-review-pipeline-evidence.md)). At the same time, [ADR 0044](superseded/0044-asking-and-authority.md) tied the `grant-authority` fix-round reserve literally to the number `6` (`past the orchestrator's usual limit of 6 fix loops`), creating a direct boundary conflict once the default pull-request budget moves to `4`.

## Decision

- **Finding threads and root-cause tags.** Every blocking finding reported by a reviewer carries a thread tag: `new` (assigning thread id `Tn` and introduction round `r`), `recurrence of thread Tn`, or `introduced by fix round r` (assigning a new thread id `Tm`). Thread identity is judged by root cause, never by wording. Renaming a finding or swapping the reviewer mid-pull-request never resets a thread's round count. Every review record (`review.md` / `## Review`) stores each finding's thread id and introduction round so the orchestrator recounts cumulatively from the record.
- **Cumulative counting across batches and reviewers.** Round counts are cumulative across all review passes and reviewers for the pull request. Each post-review fix batch pushed and re-reviewed consumes one pull-request round and adds one round to every thread touched by that batch (one batch fixing three threads consumes 1 pull-request round and charges 1 round to each of those three threads).
- **Caps and single precedence statement.** Tightest cap fires first; the owner's Confirm override changes only the pull-request budget (never raising any per-thread, grader, early-stop, or minor cap):
  - **Pull-request budget:** default `4` rounds (the owner may set another budget at Confirm).
  - **Per-thread cap:** `3` rounds on any single finding thread `Tn`.
  - **Fixture, grader, and golden-task sub-cap:** `2` rounds on any one fixture, grader, or golden task.
  - **Minors:** `1` round in the pull request if fixed alongside blocking findings; a minor never opens a fix round on its own and goes to a follow-up item (`work/inbox/` or an issue) if not resolved in one round.
- **Early stop.** Stop early—even below the pull-request budget—after **two fix-introduced blocking rounds** (rounds whose fixes introduce new blocking findings or repeatedly damage previously valid inputs), then run triage or escalate instead of compounding patch damage.
- **Pre-fix fixability check.** Before the first fix of any parser, grader, validator, or golden-task finding, verify the threat model and contract first rather than editing code or fixtures blindly.
- **Blind adjudication pass at a cap.** Once per pull request, when a cap halts work on a disputed major (never for a minor—minors go straight to follow-up issues), run one blind adjudication pass using the strongest or strictest reviewer the project has (or the same model strength at higher effort with the full review method in [ADR 0047](0047-review-method.md)), withholding prior round arguments so the reviewer judges the head diff against the contract cleanly. If the review already runs at maximum strength, skip adjudication or switch method rather than repeating the same pass.
- **Split-or-stop triage at a cap.** At a thread cap or the pull-request budget:
  - **Converging:** split only a coherent part that passes its own verification gate (`check.py --strict`, tests, review gate), merge that finished slice, and turn the stalled thread into a new follow-up item (`work/inbox/` or an issue).
  - **Oscillating:** run or revisit the fixability check; if root-cause churn remains, stop and escalate.
  - **Open-ended:** stop so the owner decides the contract or whether the idea stays in scope.
  - **Open major accepted:** a blocker is never accepted (closed only by a fix). An open major may close by acceptance only under `orchestrate-work`'s `references/briefs.md` ("Severity and verdict") without widening those limits: by the owner in their own words scoped to that named finding, or by a `grant-authority` holder when the confirmed grant explicitly covers accepting majors, recording the accepted SHA and following the carry-forward check (a grant holder never accepts a security or safety major, or a major about the grant rules themselves). When closed by acceptance, merge the pull request and open a follow-up issue.
  - **Otherwise:** stop and escalate to the parent (or owner via the escalation protocol) with the pull request, open findings, and per-round change summary.
- **`grant-authority` reserve reconciliation.** Under the successor to ADR 0044 ([ADR 0049](0049-asking-and-authority.md)), a reserve of extra fix rounds set at the grill draws past the pull-request budget in force (the Confirm budget, default `4`), one round at a time, usable only for non-safety findings. It never draws past the per-thread cap (`3`), the fixture/grader/golden-task sub-cap (`2`), or early stop, and every other cap and the end time still apply.
- **Single home for shipped rules.** All fix-loop counting, caps, precedence, early stop, fixability checks, adjudication, triage, and minor rules live once in `template/agents/skills/orchestrate-work/references/briefs.md` ("Severity and verdict" and "Fix loop"); `orchestrate-work/SKILL.md`, `assets/reviewer-brief.md`, `review-work/SKILL.md`, and the grant skills point to it and stay consistent with it.

## Considered and rejected

- **Keeping a flat 6-round PR limit:** spends extra rounds past saturation on stubborn threads while failing to separate multi-thread progress from single-thread oscillation (Kiecker et al., `arXiv:2607.05197`, 2026 preprint).
- **Resetting counts per reviewer or per lens:** lets sequential review passes disguise a 10+ round loop across handoffs.
- **Per-lens loop budgets or always splitting vs. always escalating to the owner:** splits a convergent slice cleanly where one exists, while stopping open-ended contract questions and unsafe partial splits that fail their own gate (Wang-Lin et al., `arXiv:2609.10123`, 2026 preprint).
- **Running the fixability check only at cap:** misses grader/validator spec mismatches until two rounds have already been wasted.
- **Keeping the `grant-authority` reserve tied to "past 6" or dropping the reserve:** leaving "past 6" creates an unowned gap between default budget `4` and `6`; dropping the reserve removes a bounded Confirm/grill escape hatch for legitimate multi-thread non-safety work.

## Consequences

- Functional pull requests finish and land without stalling behind one stubborn grader or edge-case thread, provided any split slice independently passes its gate.
- Disputed majors get one bounded blind adjudication pass before troubling the human, while single-model projects still have a crisp higher-effort/method-switch path without cross-vendor dependencies.
- Reviewer prompts and `review.md` carry slightly more structured metadata (thread tag, thread id, introduction round), offset by ending runaway fix loops at round 3 per thread or round 4 per pull request by default.
- [ADR 0044](superseded/0044-asking-and-authority.md) is restated whole in [ADR 0049](0049-asking-and-authority.md) to point the reserve at this record; [ADR 0043](0043-merge-gate-and-governance.md) retains its historical "Six fix loops" line until restated in its own follow-up PR and remains allowlisted in `tests/test_retired_terms.py`.

## Where it runs

- [Orchestrator briefs reference](../../template/agents/skills/orchestrate-work/references/briefs.md) ("Severity and verdict" and "Fix loop") — authoritative shipped definition.
- [Orchestrator skill](../../template/agents/skills/orchestrate-work/SKILL.md) (step 7 and "Stop and ask") and [reviewer brief template](../../template/agents/skills/orchestrate-work/assets/reviewer-brief.md).
- [Review-work skill](../../template/agents/skills/review-work/SKILL.md) (step 7, recording thread id and introduction round).
- [Grant-authority rules](../../template/agents/skills/grant-authority/references/rules.md), [grant-authority skill](../../template/agents/skills/grant-authority/SKILL.md), and [grant rules](../../template/agents/skills/grant/references/rules.md).
- [ADR 0049](0049-asking-and-authority.md) ("Asking the human and authority") and [maintainer decisions](../maintainers/decisions.md).
- Tests: [fix loops tests](../../tests/test_fix_loops.py), [retired terms](../../tests/test_retired_terms.py), [grant skills](../../tests/test_grant_skills.py), [PR guidance](../../tests/test_test_pr_guidance.py).
