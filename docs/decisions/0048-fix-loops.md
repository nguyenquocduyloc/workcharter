---
title: Fix loops
type: decision
status: accepted
summary: Finding threads with root-cause tags, cumulative counting across batches and reviewers, tightest-cap-first precedence (pull-request round budget default 4 settable at Confirm, per-thread cap 3, grader/fixture/golden-task sub-cap 2, minors 1), early stop after two blocking rounds introduced by fixes, pre-fix threat model for parser/grader/validator findings, blind adjudication for disputed majors, split-or-stop triage at caps, and grant-authority reserve reconciliation.
date: 2026-12-18
decision_makers: human
---
# 0048: Fix loops

## Context

A single flat six-round PR cap ([ADR 0043](0043-merge-gate-and-governance.md)) treats every post-review round alike and counts poorly across sequential reviewers, test passes, and batched fixes. Recent runs on complex pull requests spent double-digit fix rounds chasing oscillating grader findings while leaving finished features unmerged, or compounding new regressions inside fix patches before escalating.

Empirical repair-loop studies point in the same direction: multi-turn repair saturates quickly and mostly resolves within the first 3–4 rounds (Kiecker et al., `arXiv:2607.05197`, 2026 preprint), while unconstrained iterative fixing introduces net regressions alongside partial fixes (Wang-Lin et al., `arXiv:2609.10123`, 2026 preprint), and grader/validator loops require checking the threat model and specification contract before tuning tests or heuristics (Anthropic Engineering, Jan 2026; local evidence summary in the [evidence note](https://github.com/nguyenquocduyloc/workcharter/blob/47e566506f551c23ce63babceba261480391c/work/research/2026-12-18-review-pipeline-evidence.md)). At the same time, [ADR 0044](superseded/0044-asking-and-authority.md) tied the `grant-authority` fix-round reserve literally to the previous six-round threshold, creating a direct boundary conflict once the default pull-request budget moves to `4`.

## Decision

- **Finding threads and root-cause tags.** Every blocking finding reported by a reviewer carries a thread tag: `new` (assigning thread id `Tn` and introduction round `r`), `recurrence of thread Tn`, or `introduced by fix round r` (assigning a new thread id `Tm`). Thread identity is judged by root cause, never by wording. Renaming a finding or changing the reviewer never resets a count. Every review record (`review.md` / `## Review`) stores each finding's thread id and introduction round so the orchestrator recounts cumulatively from the record. A finding's rank is the reviewer's, and the orchestrator never downgrades a major to a minor (it may escalate, adjudicate once at a cap, or split).
- **Cumulative counting across batches and reviewers.** Count rounds cumulatively across reviewers and fix batches. Each fix batch pushed and re-reviewed after a blocking verdict charges `1` pull-request round, plus `1` round to each thread it was sent to fix, whether or not the fix worked (a recurrence still counts; so one batch sent to fix three threads consumes `1` pull-request round and adds `1` round to each of those three threads). A thread introduced by fix round `r` (`introduced by fix round r`, thread id `Tm`) starts at `0` and is first charged by the next batch sent to fix it.
- **Caps and single precedence statement.** Tightest cap fires first; the owner's Confirm override changes only the pull-request round budget (never raising any per-thread, grader/fixture/golden-task, early-stop, or minor cap):
  - **Pull-request round budget:** default `4` rounds (the owner may change it at Confirm).
  - **Per-thread cap:** `3` rounds on any single finding thread `Tn`.
  - **Fixtures, graders and golden tasks sub-cap:** `2` rounds on one fixture, grader or golden task.
  - **Minors:** fixed only inside a round that was opened for blocking findings (`1` round in the pull request); it never opens a round by itself. Otherwise it becomes a follow-up issue (or an item in `work/inbox/` if the project has one).
- **Early stop.** Stop early, without waiting for the pull-request round budget, after two blocking rounds that were introduced by fixes (each such round has a new blocking finding tagged `introduced by fix round`). Repeatedly damaging inputs that used to be valid counts as an introduced blocking finding. Then triage or escalate.
- **Pre-fix fixability check.** Before the first fix of any parser, grader or validator finding, check its threat model and contract first rather than tuning tests, assertions or code blindly.
- **Blind adjudication pass at a cap.** Once per pull request, when a cap halts work on a disputed major (never for a minor—minors go straight to follow-up issues), run one blind adjudication pass using the strongest or strictest reviewer the project has (or the same model strength at higher effort with the full review method in [ADR 0047](0047-review-method.md)), withholding prior round arguments so the reviewer judges the head diff against the contract cleanly. If the review already runs at maximum strength, skip adjudication or switch method rather than repeating the same pass.
- **Split-or-stop triage at a cap.** At a thread cap, early stop, or the pull-request round budget/reserve limit:
  - **Converging:** move the stalled thread at its cap to a new follow-up item (`work/inbox/` if the project has one, or an issue); the finished part merges only after its own review passes, with no open blocker or major in its scope, and only when the reviewer confirms it is safe to merge without the moved thread. A blocker is never accepted, but moving it under the split rule is not accepting it.
  - **Oscillating:** run the fixability check or stop and escalate.
  - **Open-ended:** stop so the owner decides the contract or whether the idea stays in scope.
  - **Open major closed by acceptance:** only the owner accepts an open major: in their own words scoped to that named finding, or through a `grant-authority` grant that explicitly covers accepting majors, naming one finding per acceptance — under `orchestrate-work`'s `references/briefs.md` ("Severity and verdict") without widening those limits (a blocker is never accepted, and a grant holder never accepts a security or safety major, or a major about the grant rules themselves), recording the accepted SHA and following the carry-forward check. Acceptance closes the finding; the merge still follows the project's merge policy, and then open a follow-up issue.
  - **Otherwise:** stop and escalate to the parent (or owner via the escalation protocol) with the pull request, open findings, and per-round change summary.
- **`grant-authority` reserve reconciliation.** Under [ADR 0049](0049-asking-and-authority.md): The invoker may set, at the grill, a reserve of extra fix rounds (per run, not per pull request), usable only for non-safety findings and never used for safety or security findings; the grant holder draws it down one round at a time, extending only the pull-request round budget in force (set at Confirm, default 4), and every other cap and stop rule still applies: the per-thread cap (3), the grader, fixture and golden-task sub-cap (2), early stop, and the end time.
- **Single home for shipped rules.** The loop rules (counting, caps, precedence, early stop, fixability checks, adjudication, split-or-stop triage, and minors) live once in shipped text inside `template/agents/skills/orchestrate-work/references/briefs.md` ("Severity and verdict" and "Fix loop"); `orchestrate-work/SKILL.md` points to `references/briefs.md` instead of restating the numbers, `assets/reviewer-brief.md`, `review-work/SKILL.md`, and the grant skills stay consistent with it, and ADRs (`0048`, `0049`) may restate the rules as decision records.

## Considered and rejected

- **Keeping a flat 6-round PR limit:** spends extra rounds past saturation on stubborn threads while failing to separate multi-thread progress from single-thread oscillation (Kiecker et al., `arXiv:2607.05197`, 2026 preprint).
- **Resetting counts per reviewer or per lens:** lets sequential review passes disguise a 10+ round loop across handoffs.
- **Per-lens loop budgets or always splitting vs. always escalating to the owner:** splits a convergent slice cleanly where one exists, while stopping open-ended contract questions and unsafe partial splits that fail their own gate (Wang-Lin et al., `arXiv:2609.10123`, 2026 preprint).
- **Running the fixability check only at cap:** misses grader/validator spec mismatches until two rounds have already been wasted.
- **Keeping the `grant-authority` reserve tied to the old threshold or dropping the reserve:** leaving the reserve tied to the old threshold creates an unowned gap above the default `4`-round PR budget; dropping the reserve removes a bounded Confirm/grill escape hatch for legitimate multi-thread non-safety work.

## Consequences

- Functional pull requests finish and land without stalling behind one stubborn grader or edge-case thread, provided any split slice independently passes its gate.
- Disputed majors get one bounded blind adjudication pass before troubling the human, while single-model projects still have a crisp higher-effort/method-switch path without cross-vendor dependencies.
- Reviewer prompts and `review.md` carry slightly more structured metadata (thread tag, thread id, introduction round), offset by ending runaway fix loops at round 3 per thread or round 4 per pull request by default.
- [ADR 0044](superseded/0044-asking-and-authority.md) is restated whole in [ADR 0049](0049-asking-and-authority.md) to point the reserve at this record; [ADR 0043](0043-merge-gate-and-governance.md) retains its historical flat-cap wording until restated in its own follow-up PR and remains allowlisted in `tests/test_retired_terms.py`.

## Where it runs

- [Orchestrator briefs reference](../../template/agents/skills/orchestrate-work/references/briefs.md) ("Severity and verdict" and "Fix loop") — authoritative shipped definition.
- [Orchestrator skill](../../template/agents/skills/orchestrate-work/SKILL.md) (step 7 and "Stop and ask") and [reviewer brief template](../../template/agents/skills/orchestrate-work/assets/reviewer-brief.md).
- [Review-work skill](../../template/agents/skills/review-work/SKILL.md) (step 7, recording thread id and introduction round).
- [Grant-authority rules](../../template/agents/skills/grant-authority/references/rules.md), [grant-authority skill](../../template/agents/skills/grant-authority/SKILL.md), and [grant rules](../../template/agents/skills/grant/references/rules.md).
- [ADR 0049](0049-asking-and-authority.md) ("Asking the human and authority") and [maintainer decisions](../maintainers/decisions.md).
- Tests: [fix loops tests](../../tests/test_fix_loops.py), [retired terms](../../tests/test_retired_terms.py), [grant skills](../../tests/test_grant_skills.py), [PR guidance](../../tests/test_test_pr_guidance.py).
