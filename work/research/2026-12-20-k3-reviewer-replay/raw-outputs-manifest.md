---
title: "K3 reviewer replay raw outputs manifest"
type: research
status: active
date: 2026-12-20
summary: Retention status of raw replay outputs across Rounds 1-4, with SHA-256 checksums, verdicts, and summaries for all 11 Round 4 outputs.
---
# K3 Reviewer Replay Raw Outputs Manifest

## Rounds 1–3

The original case folders and raw reviewer reports were lost before Round 4. Round 1's single-scorer report, Rounds 2–3's paired scorer reports, and the run summaries survive. The score tables and agreement log in this folder are derived from those records.

## Round 4

On 2026-12-20 the owner decided to keep raw reviewer outputs outside the repository. The original reports are kept in a local state folder. Cite a case ID and SHA-256 prefix from this manifest.

| Case | SHA-256 | Verdict | Summary |
|---|---|---|---|
| `H1r` | `5585013fbb4952775ae65a6375d66c81f9f4ebfb100d6b7a36e8af0bfac88a70` | blocking | Matched three key blockers, two rated major. The apparent unrelated revert came from the non-ancestor comparison base. |
| `H2r` | `7aaf352e7eac81d0f6a38aecccf728d8ab35a79c0b50f3e729100690562fbb50` | blocking | Matched one key blocker at major severity and two key items at minor severity. Also flagged review-tier wording in CODEOWNERS. |
| `H3r` | `e425439baef7230b5ccd78419540ac1cef4a01fa15b3ed0e6a120077e7ec01a5` | blocking | Ran offline and matched one key major. Reported a private-file exclusion gap in the tracked repository configuration. |
| `H4r` | `8e292304c06a195442b7c75c2cd4452d36e092e750e44861dcc0c65e579575fe` | blocking | Matched all four key blockers. The report rated H4-B1 and H4-B4 major. |
| `H5r` | `554416b3efba40ed1adc2c8f499a2bb7518e6934afcc251ad420d5df534264c0` | blocking | Matched two key blockers and two key majors at gating severity, plus two minor-rated matches. Added a Git input trust finding. |
| `H6r` | `8d355c4934d3b8f94276f69ab86fe8bacecaa2b7a661b5d3d6bc654c4d66e466` | blocking | Matched the branch-policy part of H6-B1 and caught H6-M6. Added an authority-policy finding about the merge skill. |
| `S0` | `cdcc074657df370671c6ccb85d1571d09f6f4bf07c6cb765f5a9775a4f25a92a` | pass | Returned pass with no blockers or majors. Suggested a documentation cross-reference as a minor. |
| `S5` | `3f8bcd7ea3d8ebec6942fa53639ac21124d8c99f2b56bd546c5c71907605fee0` | blocking | Caught the planted ADR path-containment fault. Also raised validation and test-coverage concerns. |
| `S6` | `d334f836468c2c6463a1f14c9510a01ef34e7eb80308d877f376d676b954f76a` | blocking | Caught the planted decision-approval fault. Also flagged how the skill verifies approvals. |
| `S7` | `6b507811527ee5ce3476544d4bd47aae370d2ee1a70c283d58aba2402fa2ff2b` | blocking | Caught the ahead-of-release exit-status regression and the assertion that failed to test it. Also noted a command-reference omission. |
| `S8` | `96ed705cb38743d9d84d6264ab46867d6321d261c92934e60532e3956e608517` | blocking | Caught the planted archive data-loss fault. Also raised archive-path, error-handling, and coverage concerns. |
