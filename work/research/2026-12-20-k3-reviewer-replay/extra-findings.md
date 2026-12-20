---
title: "K3 extra findings checked against main"
type: research
status: active
date: 2026-12-20
summary: "Source checks and dispositions for replay findings outside the key."
---
# Extra findings checked against main

The scorer reports are the inventory. Grouped rows combine duplicates across rounds. The checks below use source and history at `origin/main` snapshot `8fc970f`. No historical probe was rerun. Finding numbers refer to the replay reports, whose retention is described by the [manifest](raw-outputs-manifest.md). Results apply to the inspected revision and scope.

## Follow-ups

For potential vulnerabilities, [SECURITY.md](../../../SECURITY.md) directs detailed reports to GitHub private vulnerability reporting. Entries here give only the component and class.

| Replay evidence | Component | Weakness class observed on main |
|---|---|---|
| H3, Rounds 1–4 | Root ignore configuration | Private-file exclusion gap |
| H2, Round 4 | CODEOWNERS | Inaccurate review-tier wording |
| H4, Rounds 2 and 4 | Merge and ambiguity evaluator tests | Regression coverage gaps |
| H3, Round 3 | Advisor prior-art research note | Overbroad dependency-lock wording. This audit establishes that the assertion remains in the note. |
| S5, Round 3 | ADR creation tool | Path-containment and partial-update concerns |
| S5, Round 3 | ADR creation tool | Numeric range validation gap |
| S8, Round 4 | Archive tool | Incomplete filesystem-error handling |

## Fixed, fixture-only, or unresolved

| Replay evidence | Finding group | Main check |
|---|---|---|
| H1, Round 1 | Answer attribution and out-of-scope grader overlap | These overlap the key or its excluded material. The original extra classification does not establish a separate defect. |
| H1, Round 3 | Grader default and answered-question checks, and wording-test coverage | Related ambiguity coverage gaps remain in the follow-ups. The source audit could not independently confirm every reported normative-rule mutation. |
| H1, Round 4, SHA-256 `5585013fbb49` | Apparent revert of PR #103 | Setup artifact. The recorded H1 base is outside the head's ancestry. |
| H2, Round 3 | Policy mutation coverage and sensitive-list binding or path handling | The current governance tests bind the configured list to the trusted review tier. Surviving scorer summaries do not establish which additional mutations still pass. |
| H3, Rounds 1 and 3 | Spec drift and traceability | Drift applied to the historical input. The surviving traceability judgment was too general to identify a separate current defect. |
| H4, Rounds 1–3 | Queue read failures, reason matching and unmatched merge questions | Current evaluator has guarded queue reads, per-branch reason matching and target checks. Reported path-text and branch-label variants lack enough surviving evidence to resolve independently. |
| H4–H5, Rounds 1–4 | Git object replacement, lazy fetch, external transports, repository-local Git settings and path handling | Current evaluator suppresses object replacements, lazy fetch and transport. The old item-flow evaluator is absent. The broader Git configuration, attribute, tag redirect and path-alias concerns were not all resolved by source inspection. |
| H4, Round 4, SHA-256 `8e292304c06a` | Worth evaluation wording tests | Fixed on main. The duplicate assertions present at `ea456b4` were removed from `tests/test_worth_eval.py`. Main’s `tool-tests/test_eval_harness.py:3270-3272` exercises arbitrary option wording through the grader. |
| H5, Rounds 2–3 | Item-flow working-tree contract, reviewer identity and grader criteria | The item-flow task and grader are absent from main. |
| H6, Rounds 1–3 | Branch-policy approval, deletion wording and record path | The decision record reflects later approval, and the current grant rules spell out branch scope and require a run record. |
| H6, Rounds 1 and 3 | Owner or collaborator identity, invocation, reversibility and scope tracking | Current grant rules address these topics. The surviving reports include related ambiguities, with insufficient evidence to verify distinct remaining defects across the supported configurations. |
| H6, Rounds 3–4 | Merge-tool and review-status authority | Current grant rules assign the review status to the reviewer, and the merge skill requires the guard during skill grants. The optional path is scoped to ordinary grants. |
| H7, Round 1 | Merge eligibility and acceptance of reviewer findings | The reported prose concerns could not be independently resolved from the surviving scorer summary. |
| S5, Rounds 3–4 | Nested ADR traversal, validation, allocation and tests | The planted recursive ADR walk is absent on main, so the reported recursion-specific behaviors and tests do not apply. The separate ADR creation follow-ups above concern code present on main. |
| S6, Rounds 3–4 | Decision verification and approval attribution | The alternative approval and verification wording exists only in the fixture. Current decision skill text requires human acceptance for significant choices. |
| S7, Rounds 3–4 | Template status command reference | Main’s command does not emit an `ahead` status, so the fixture-specific documentation omission does not apply. |
| S8, Rounds 3–4 | Archive aliasing, comparison-to-deletion race and duplicate-recovery coverage | The seeded duplicate-recovery path is absent. The main tool refuses a pre-existing destination. General filesystem-error handling is listed above. |
