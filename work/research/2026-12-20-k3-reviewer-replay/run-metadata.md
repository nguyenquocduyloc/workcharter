---
title: "K3 reviewer replay run metadata"
type: research
status: active
date: 2026-12-20
summary: Case inputs, method versions, and reviewer invocation settings for all four rounds.
---
# K3 reviewer replay run metadata

## Cases and invocation settings

Each case yielded one scored primary reviewer report. The primary sessions were fresh and blind. A report can incorporate helper work. Round 4 S0 explicitly records a separate cold reader (S0, SHA-256 `cdcc074657df`). Reviewers could inspect the case inputs and run tests in scratch copies. Read-only mode and the prompt prohibited changes to the review trees and forge writes. No temperature, runner version, or environment version was captured in the surviving records.

| Round | Date | Model and effort | Invocation and web evidence | Cases and spec |
|---|---|---|---|---|
| 1 | 2026-12-19 | `google gemini-4-neon`, model ID `gemini-4-neon-high`, effort `high` | Read-only Gemini harness, omitting the write flag. Primary-source access was used on H3. | H1–H7, S0 and S1–S4. Descriptions recovered from PR edit history near the head push. H3 and H6 contained later context. |
| 2 | 2026-12-19 | `google gemini-4-neon`, same invocation as Round 1 | Read-only Gemini harness. H3 reported running offline. The configured web setting was not preserved. | H1r–H6r. Sanitized excerpts of the original review briefs, with builder-brief excerpts for H1r, H4r, H5r. |
| 3, strict-reviewer round | 2026-12-19 | `openai gpt-6.3-astra`. Exact invocation ID and effort are unrecorded. | Fresh read-only sessions. H3 used live web search. | H1r–H6r with Round 2 specs, plus the reused S0 fixture and S5–S8 on `00c0f6d`. |
| 4 | 2026-12-20 | `google gemini-4-neon`, model ID `gemini-4-neon-high`, effort `high` | Read-only Gemini harness, omitting the write flag. H3 reported an offline environment. The launcher records no explicit web toggle. | Rebuilt H1r–H6r, S0 on `528661b` and S5–S8 on `00c0f6d`. |

Round 1's optional floor comparison used the lower-capability `google gemini-4-hydrogen` (model ID `gemini-4-hydrogen-high`, effort `high`) with Round 1's method and specs. It yielded no scored results.

S0 used `b83c300` in Round 1, apparently reused in Round 3, and `528661b` in Round 4. The Round 1 harness report and retained Round 4 `inputs/tier.txt` both show Tier 2 for S0. Round 3 reuses the case by inference from the handover and lacks a surviving case tree. The historical and planted-fault cases used Tier 2.

## Method files by round

Paths below are relative to `template/agents/`. A directory entry includes its full subtree. Each path is staged under its original repository-relative path in `inputs/method/`.

| File or directory | Round 1 | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| `roles/reviewer/ROLE.md` | `b32309c` | `b32309c` | `4a481f1` | `03629b1` |
| `skills/review-work/SKILL.md` | `b32309c` | `b32309c` | `4a481f1` | `03629b1` |
| Rest of `skills/review-work/` | `b32309c` | `b32309c` | `00c0f6d` | `03629b1` |
| `skills/case-breakdown/SKILL.md` | `b32309c` | `b32309c` | `00c0f6d` | `03629b1` |
| `skills/case-breakdown/references/lens-*.md` | `b32309c` | `b32309c` | `00c0f6d` | `03629b1` |
| `skills/case-breakdown/references/method-*.md` | `b32309c` | `b32309c` | `00c0f6d` | `03629b1` |
| `skills/orchestrate-work/references/review-tiers.md` | `b32309c` | `b32309c` | `4a481f1` | `03629b1` |
| `skills/orchestrate-work/assets/reviewer-brief.md` | `b32309c` | `b32309c` | `4a481f1` | `03629b1` |
| `skills/review-security/` | `b32309c` | `b32309c` | `00c0f6d` | `03629b1` |

This table records the historical bundles. They omitted five referenced dependencies: the lens selection and case-table references, the orchestrator briefs reference, and the review and lifecycle protocols. The Round 1–3 inventory comes from the harness and handover records. The retained Round 4 bundles confirm the omissions. The case repository could contain its own versions, and the records do not establish whether those were used. The [corrected replication](replay-procedure.md#spec-and-method) stages all five from the method baseline.

Round 1 ran against PR #133's intermediate `b32309c`, and Round 2 retained that version. Round 3 used PR #135's merge `00c0f6d` with the four specified PR #133 overlays. Round 4 used `03629b1`, the final PR #133 method head, which included #135 and #136's updates.

## Setup changes

- The Round 1 build replaced initial final PR descriptions with the version near each head's committer date, selected from GraphQL `userContentEdits` up to 30 minutes after that date. The harness replaced the non-ancestor H1 key base with merge base `0e15dd1`. Rounds 2–3 reused those trees and diffs.
- Round 4 reconstructed the case folders after Rounds 1–3 inputs and reviewer outputs were lost. It restored H3 history through `0fbe80c` and H6's instruction to consider the safety of the rule without scoring the pending approval itself as a finding. It also reverted to H1 base `952f053`, which introduces an unrelated reverse diff. The [procedure](replay-procedure.md) documents both historical and corrected layouts.
