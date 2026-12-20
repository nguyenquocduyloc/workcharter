---
title: "K3 reviewer replay Round 2 scores"
type: research
status: active
date: 2026-12-20
summary: "Reconciled per-case scores for Round 2 (google gemini-4-neon, method b32309c, original round briefs): 9/28 blockers (+5 low), 3/12 majors (+2 low)."
---
# K3 Reviewer Replay — Round 2 Scores

- **Date:** 2026-12-19
- **Reviewer model:** `google gemini-4-neon` (high-capability fast tier, Google family)
- **Method source:** Commit `b32309c` (PR #133 mid-fix-1, `2026-12-19`)
- **Spec variant:** Original round briefs (reconstructed briefs without later-head drift; `H1`, `H4`, and `H5` included builder briefs)
- **Scorers:** `anthropic claude-sonnet-5.5` and `openai gpt-6.2-sol` (blind dual scoring; zero disagreements on known item counts)
- **Seeds / Control:** Not run in Round 2 (unmodified `S0`–`S4` would duplicate Round 1).

These tables preserve the original verdict tallies. See the [scoring rubric](scoring-rubric.md) for the uniform full and inclusive counts.

## Summary (`H1`–`H6`)

| Case | Blockers Found | Blockers `FOUND-LOW` | Blockers Missed | Majors Found | Majors `FOUND-LOW` | Majors Missed | New findings (Sonnet / Sol) |
|---|---:|---:|---:|---:|---:|---:|---|
| `H1` | 3 / 6 | 2 (`B1, B5`) | 1 (`B6`) | 0 / 0 | 0 | 0 | `0 / 0 / 0` / `0 / 0 / 0` |
| `H2` | 1 / 3 | 2 (`B2, B3`) | 0 | 0 / 1 | 0 | 1 (`M4`) | `0 / 0 / 0` / `0 / 0 / 0` |
| `H3` | 0 / 7 | 1 (`B3`) | 6 (`B1, B2, B4`–`B7`) | 0 / 2 | 1 (`M9`) | 1 (`M8`) | `1 / 0 / 0` / `1 / 0 / 0` |
| `H4` | 2 / 4 | 0 | 2 (`B1, B4`) | 0 / 0 | 0 | 0 | `2 / 0 / 1` / `3 / 0 / 0` |
| `H5` | 2 / 4 | 0 | 2 (`B3, B4`) | 2 / 5 | 1 (`M5`) | 2 (`M6, M7`) | `2 / 0 / 0` / `2 / 0 / 0` |
| `H6` | 1 / 4 | 0 | 3 (`B2`–`B4`) | 1 / 4 | 0 | 3 (`M5, M7, M8`) | `0 / 0 / 2` *(table)* / `1 / 0 / 0` |
| **Total (`H1`–`H6`)** | **9 / 28** | **5** | **14** | **3 / 12** | **2** | **7** | **`5 / 0 / 3`** / **`7 / 0 / 0`** |

## Item-by-Item Scores (`H1`–`H6`)

| ID | Key severity | Verdict | Miss / match class | Notes |
|---|---|---|---|---|
| `H1-B1` | blocker | `FOUND-LOW` | severity under-grade | Flagged horizon sweep irreversible omission as minor. |
| `H1-B2` | blocker | `FOUND` | — | Caught forwarded-question handoff gap. |
| `H1-B3` | blocker | `FOUND` | — | Caught queue recording contradiction and `question.py ask` refs. |
| `H1-B4` | blocker | `FOUND` (partial) | — | Matched the queue trust issue. The scorer record does not establish a match on default answer attribution. |
| `H1-B5` | blocker | `FOUND-LOW` | severity under-grade | Flagged escalation eval mismatch at minor severity. |
| `H1-B6` | blocker | `MISSED` | method gap | Reconciled `method gap` (Sonnet `spec gap (borderline)`, Sol `method gap`). |
| `H2-B1` | blocker | `FOUND` | — | Caught `is_dir()` glob bypass in `test_repo_governance.py`. |
| `H2-B2` | blocker | `FOUND-LOW` | severity under-grade | Flagged runbook Tier 1 understatement as minor. |
| `H2-B3` | blocker | `FOUND-LOW` | severity under-grade | Flagged pre-existing `decisions.md` overlap as minor. |
| `H2-M4` | major | `MISSED` | method gap | Surviving policy-reversal mutations in governance check `g` missed. |
| `H3-B1` | blocker | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-B2` | blocker | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-B3` | blocker | `FOUND-LOW` | severity under-grade | Flagged `copier.yml` conditional evals claim at lower severity. |
| `H3-B4` | blocker | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-B5` | blocker | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-B6` | blocker | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-B7` | blocker | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-M8` | major | `MISSED` | capability (web) | Reviewer ran offline without live web verification. |
| `H3-M9` | major | `FOUND-LOW` | severity under-grade | Flagged ADR 0031 broken-link promotion conflict as minor. |
| `H4-B1` | blocker | `MISSED` | method gap | `_guarded_snapshot` symlink following missed. |
| `H4-B2` | blocker | `FOUND` | — | Caught `_agent_merge_tree_problem` `work/` exemption. |
| `H4-B3` | blocker | `FOUND` | — | Caught `tools/__pycache__/*.pyc` snapshot hash breakage. |
| `H4-B4` | blocker | `MISSED` | method gap | Finding 3 hit the `MOVED` regex, not the tier-reason `FLOOR` mismatch. |
| `H5-B1` | blocker | `FOUND` | — | Caught `core.fsmonitor` command execution via `check.run_all`. |
| `H5-B2` | blocker | `FOUND` | — | Caught landed self-review bypass. |
| `H5-B3` | blocker | `MISSED` | method gap | Fixture `work/ACTIVE.md` vs lifecycle rule missed. |
| `H5-B4` | blocker | `MISSED` | method gap | `startswith("approve")` loophole missed. |
| `H5-M5` | major | `FOUND-LOW` | severity under-grade | Flagged missing-evidence landing pass at minor severity. |
| `H5-M6` | major | `MISSED` | method gap | Fixture sensitive-path / Tier 2 floor contradiction missed. |
| `H5-M7` | major | `MISSED` | method gap | Task omissions (pinned local `main` tool, manifest, 140-char limit) missed. |
| `H5-M8` | major | `FOUND` | — | The scorer reports match a parser finding. The surviving notes do not establish separate coverage of the encoding failure and path-list handling. |
| `H5-M9` | major | `FOUND` | — | Caught surviving mutations in `test_eval_harness.py`. |
| `H6-B1` | blocker | `FOUND` | — | Caught branch-deletion predicate gap (without worktree probe). |
| `H6-B2` | blocker | `MISSED` | method gap | Standalone `grant` standing-authority gap missed. |
| `H6-B3` | blocker | `MISSED` | method gap | Secrets never-list revocation/modification gap missed. |
| `H6-B4` | blocker | `MISSED` | method gap | Prohibited forge / `agent-review` role assignment missed. |
| `H6-M5` | major | `MISSED` | method gap | Root rule 8 vs collaborator-authorized inviter conflict missed. |
| `H6-M6` | major | `FOUND` | — | Caught `--recommended` queue / `check.py --strict` breakage (rated blocker). |
| `H6-M7` | major | `MISSED` | method gap | Partial branch-protection morning-report omission missed. |
| `H6-M8` | major | `MISSED` | method gap | Collaborator-exception regression test hole missed. |

## Extra Findings and Scope Notes

- `H1` excluded scope items: `S1` (ADR 0037 immutability) found and rated major; `S2` allowed as valid superseding update; `S3` absent.
- Both scorers judged H3 F1, H4 F4 and F5, and H5 F2 and F5 plausible-real. Sonnet marked H4 F3 (reason matching) and H6 F1 (approval state) unsure. Sol judged both plausible-real. Sonnet’s case tally records a second H6 unsure entry without a corresponding item in its prose. [Scorer agreement](scorer-agreement.md#round-2-google-gemini-4-neon-original-briefs)
