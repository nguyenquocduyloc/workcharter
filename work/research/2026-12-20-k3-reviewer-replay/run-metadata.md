---
title: "K3 reviewer replay run metadata (Rounds 1-4)"
type: research
status: active
date: 2026-12-20
summary: Configuration, dates, reviewer models, method commits, specs, cases, seeds, controls, and scorers for all four K3 replay rounds plus the unscored Round 1 floor run.
---
# K3 Reviewer Replay Run Metadata

## Summary Across Rounds

| Round | Date | Reviewer model (family / tier) | Method source commit(s) | Spec variant | Historical cases | Seeded cases | Control | Scorers |
|---|---|---|---|---|---|---|---|---|
| Round 1 | 2026-12-19 | `google gemini-4-neon` (Google Gemini, fast high-capability tier) | `b32309c` (PR #133 mid-fix-1) | PR description as of head push (GraphQL edit history) | `H1`–`H6` + `H7` | `S1`–`S4` (base `b83c300`) | `S0` (base `b83c300`) | `anthropic claude-sonnet-5.5` (single scorer) |
| Round 1 floor (unscored) | 2026-12-19 | `google gemini-4-hydrogen` (Google Gemini, lower floor tier) | `b32309c` | Same as Round 1 | Queued after Round 1; never scored | — | — | None |
| Round 2 | 2026-12-19 | `google gemini-4-neon` (Google Gemini, fast high-capability tier) | `b32309c` (unchanged from Round 1) | Original round brief (review instructions stripped; `H1`/`H4`/`H5` include builder brief extracts) | `H1r`–`H6r` | None | None | `anthropic claude-sonnet-5.5`, `openai gpt-6.2-sol` |
| Round 3 (control) | 2026-12-19 | `openai gpt-6.3-astra` (OpenAI GPT, frontier high-capability strict oracle) | `00c0f6d` (`#135`) + 4 files from PR #133 at `4a481f1` | Same `H1r`–`H6r` briefs as Round 2 | `H1r`–`H6r` | `S5`–`S8` (base `00c0f6d`) | `S0` (base `b83c300`) | `anthropic claude-sonnet-5.5`, `openai gpt-6.2-sol` |
| Round 4 (gating) | 2026-12-20 | `google gemini-4-neon` (Google Gemini, fast high-capability tier) | `03629b1` (PR #133 merge head) | `H1r`–`H6r` briefs + H3 `.git` history + H6 pending-confirmation instruction | `H1r`–`H6r` (`H1r` base `952f053`) | `S5`–`S8` (rebuilt on `00c0f6d`) | `S0` (base `528661b`) | `anthropic claude-sonnet-5.5`, `openai gpt-6.2-sol` |

---

## Round-by-Round Details

### Round 1 (2026-12-19)
- **Harness state:** Built in an OS temporary directory (`H1`–`H7`, `S0`, `S1`–`S4`). Initial build used `gh pr view` final PR bodies, which leaked later fix rounds (`36` grep hits in `H6`/`H7`); a Round 1 spec fix replaced every historical `inputs/spec.md` with the PR description as of each head's committer timestamp (`+30` min via GraphQL `userContentEdits`) before running. For `H1`, the harness builder noticed key base `952f053` was not an ancestor of `d61166a` and substituted merge-base `0e15dd1` (matching 201 changed lines / 31 files).
- **Method files copied (`inputs/method/`):** `review-work/**`, `case-breakdown/SKILL.md`, `case-breakdown/references/lens-*.md`, `case-breakdown/references/method-*.md`, `orchestrate-work/references/review-tiers.md`, `orchestrate-work/assets/reviewer-brief.md`, `roles/reviewer/ROLE.md`, `review-security/**`, all from `b32309c`.
- **Execution:** Blind, read-only, fresh session per case at `high` effort (`max 4` concurrent jobs).
- **Unscored floor run:** A parallel lower-tier run with `google gemini-4-hydrogen` on the Round 1 inputs was queued behind the `gemini-4-neon` batch, but was never scored or incorporated into gating after Round 1 missed 14 of 28 blockers.

### Round 2 (2026-12-19)
- **Setup changes:** Copied `H1`–`H6` to `H1r`–`H6r` and replaced `inputs/spec.md` with sanitized extracts of the original round briefs given to `gpt-6.2-astra` (keeping task scope, decisions, and constraints; stripping review instructions, finding counts, owner quotes, and private paths). A Round 2 spec fix appended sanitized builder-brief extracts to `H1r`, `H4r`, and `H5r` because their original reviewer briefs pointed to those builder briefs.
- **Pause and relaunch:** Initial 01:17 local batch hit API rate limits before reviewing; failed logs were moved aside and all six `H1r`–`H6r` cases were re-run at 05:49 local.
- **Method:** Unchanged (`b32309c`). No `H7`, `S0`, or seeded cases run.

### Round 3 (2026-12-19)
- **Setup changes:**
  - Method updated after PR #135 (`00c0f6d`, adding generic mechanical checks for test mutations, regex matchers, symlinks, rule scenarios, root rules, and fixture verdicts) overlaid with four files from PR #133 at `4a481f1` (`reviewer/ROLE.md`, `reviewer-brief.md`, `review-tiers.md`, `review-work/SKILL.md`).
  - Four fresh seeded faults (`S5`–`S8`) built on `00c0f6d`. Initial seed authoring on `openai gpt-6.2-sol` failed mid-task on a cybersecurity refusal; completed and verified (`S5` rebuilt cleanly, `S6`–`S8` kept) by `anthropic claude-sonnet-5.5`.
- **Execution:** `openai gpt-6.3-astra` (strict oracle control) run blind in fresh read-only sessions (`H1r`–`H6r`, `S0`, `S5`–`S8`), up to 3 concurrent sessions.

### Round 4 (2026-12-20)
- **Setup rebuild and fixes:** The volatile OS temporary directory was wiped between Rounds 3 and 4, erasing the Round 1–3 case trees and raw outputs. All 11 Round 4 cases (`H1r`–`H6r`, `S0`, `S5`–`S8`) were rebuilt by `google gemini-4-hydrogen` in a persistent local state folder with two explicit setup fixes:
  1. **`H3r` Git history restored:** `H3r/repo/` received a `.git` history pruned strictly to head `0fbe80c` (`510` commit objects, `0` non-ancestors, identical worktree to archive) so `git show f0550f2:copier.yml` could run.
  2. **`H6r` pending-confirmation instruction restored:** Restored the original brief's instruction not to report the pending owner confirmation of the branch-deletion carve-out as a finding.
- **Unintended setup regression in `H1r`:** The rebuild read `952f053` directly from the key for `H1r`'s base instead of Round 1's merge-base `0e15dd1`. Because `952f053` (merge of #103) is not an ancestor of `d61166a`, `H1r/inputs/change.diff` grew to 460 changed lines across 36 files (1,120 unified diff lines) and made #103 appear reverted.
- **Method:** Filled from PR #133's merge head `03629b1` (incorporating #135 + #136 + #133).
- **Execution:** `google gemini-4-neon` at `high` effort (`batch.sh` max 4 concurrent jobs, `STOP`-file guarded), producing 11/11 outputs with zero rate-limit errors.
