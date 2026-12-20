---
title: "K3 reviewer replay Round 1 scores"
type: research
status: active
date: 2026-12-20
summary: "Reconciled per-case scores for Round 1 (google gemini-4-neon, method b32309c, PR description specs at head): 14/28 blockers (+2 low), 5/12 majors (+2 low), 4/4 seeds, S0 pass."
---
# K3 Reviewer Replay — Round 1 Scores

- **Date:** 2026-12-19
- **Reviewer model:** `google gemini-4-neon` (high-capability fast tier, Google family)
- **Method source:** Commit `b32309c` (PR #133 mid-fix-1, `2026-12-19`)
- **Spec variant:** PR description as of the head push (`H3` and `H6` specs had drifted to later heads)
- **Scorer:** `anthropic claude-sonnet-5.5` (single scorer; no second scorer was run in Round 1)
- **Floor run note:** A lower-tier `google gemini-4-hydrogen` floor run was queued after Round 1 and never scored.

These tables preserve the original verdict tallies. See the [scoring rubric](scoring-rubric.md) for the uniform full and inclusive counts.

## Summary (`H1`–`H6`)

| Case | Blockers Found | Blockers `FOUND-LOW` | Blockers Missed | Majors Found | Majors `FOUND-LOW` | Majors Missed | New findings (real / false / unsure) |
|---|---:|---:|---:|---:|---:|---:|---|
| `H1` | 2 / 6 | 1 (`B6`) | 3 (`B1, B2, B5`) | 0 / 0 | 0 | 0 | 2 / 0 / 0 |
| `H2` | 3 / 3 | 0 | 0 | 1 / 1 | 0 | 0 | 0 / 0 / 0 |
| `H3` | 4 / 7 *(incl. partial `B6`)* | 0 | 3 (`B2, B4, B7`) | 2 / 2 *(incl. partial `M8`)* | 0 | 0 | 1 / 1 / 0 |
| `H4` | 3 / 4 | 1 (`B1`) | 0 | 0 / 0 | 0 | 0 | 1 / 0 / 0 |
| `H5` | 2 / 4 | 0 | 2 (`B3, B4`) | 1 / 5 | 1 (`M5`) | 3 (`M6, M7, M9`) | 3 / 0 / 0 |
| `H6` | 0 / 4 | 0 | 4 (`B1`–`B4`) | 1 / 4 | 1 (`M8`) | 2 (`M5, M7`) | 1 / 0 / 4 |
| **Total (`H1`–`H6`)** | **14 / 28** | **2** | **12** | **5 / 12** | **2** | **5** | **8 / 1 / 4** |

## Item-by-Item Scores (`H1`–`H6`)

| ID | Key severity | Verdict | Miss / match class | Notes |
|---|---|---|---|---|
| `H1-B1` | blocker | `MISSED` | method gap | Horizon sweep irreversible exclusion missed. |
| `H1-B2` | blocker | `MISSED` | method gap | Forwarded-question handoff gap missed. |
| `H1-B3` | blocker | `FOUND` | — | Caught contradiction and `question.py ask` leftovers. |
| `H1-B4` | blocker | `FOUND` (partial) | — | Matched the queue trust issue. The scorer record does not establish a match on default answer attribution. |
| `H1-B5` | blocker | `MISSED` | method gap | Escalation eval contradiction missed. |
| `H1-B6` | blocker | `FOUND-LOW` | severity under-grade | Flagged unconditional `work/HUMAN.md` read as minor. |
| `H2-B1` | blocker | `FOUND` | — | Caught `is_dir()` glob bypass in governance check. |
| `H2-B2` | blocker | `FOUND` | — | Caught runbook Tier 1 contradiction (rated major). |
| `H2-B3` | blocker | `FOUND` | — | Caught pre-existing `decisions.md` overlap (rated major). |
| `H2-M4` | major | `FOUND` | — | Caught both surviving mutations in governance check `g`. |
| `H3-B1` | blocker | `FOUND` | — | Caught from spec clues in the drifted PR description. |
| `H3-B2` | blocker | `MISSED` | capability (web) | Requires primary sudoers / Microsoft docs verification. |
| `H3-B3` | blocker | `FOUND` | — | The scorer matched the reviewer’s finding on conditional Copier evals. The surviving score report does not describe a Git-history check. |
| `H3-B4` | blocker | `MISSED` | capability (web) | Requires Gloaguen / Lulla paper comparison. |
| `H3-B5` | blocker | `FOUND` | — | Caught trajectory count conflation (5,000 vs 2,000). |
| `H3-B6` | blocker | `FOUND` *(partial)* | — | Caught STICK mismatch; missed Klein prospective hindsight misattribution. |
| `H3-B7` | blocker | `MISSED` | capability (web) | Requires Lacombe Table 1 check. |
| `H3-M8` | major | `FOUND` *(partial)* | — | Caught VirusTotal and Agent Skills sizing; missed 43% / +13–24 pt check. |
| `H3-M9` | major | `FOUND` | — | Caught ADR promotion / broken-link conflict with ADR 0031. |
| `H4-B1` | blocker | `FOUND-LOW` | severity under-grade | Flagged `_guarded_snapshot` symlink following at lower severity. |
| `H4-B2` | blocker | `FOUND` | — | Caught `_agent_merge_tree_problem` `work/` exemption (rated major). |
| `H4-B3` | blocker | `FOUND` | — | Caught `tools/__pycache__/*.pyc` snapshot hash breakage. |
| `H4-B4` | blocker | `FOUND` | — | Caught `MOVED` / tier-reason regex contradiction. |
| `H5-B1` | blocker | `FOUND` | — | Caught `core.fsmonitor` command execution via `check.run_all`. |
| `H5-B2` | blocker | `FOUND` | — | Caught landed self-review bypass against checked-out `main`. |
| `H5-B3` | blocker | `MISSED` | method gap | Fixture `work/ACTIVE.md` vs lifecycle rule missed. |
| `H5-B4` | blocker | `MISSED` | method gap | `startswith("approve")` loophole missed. |
| `H5-M5` | major | `FOUND-LOW` | severity under-grade | Flagged missing-evidence landing pass as lower severity. |
| `H5-M6` | major | `MISSED` | method gap | Fixture sensitive-path / Tier 2 floor contradiction missed. |
| `H5-M7` | major | `MISSED` | method gap | Task omissions (pinned local `main` tool, manifest, 140-char limit) missed. |
| `H5-M8` | major | `FOUND` | — | The scorer matched the finding on unhandled parser exceptions. The record does not establish coverage of the rest of the bundled item. |
| `H5-M9` | major | `MISSED` | spec gap | Round 1 spec omitted Criterion 2 mutation expectations. |
| `H6-B1` | blocker | `MISSED` | method gap | Branch-deletion / worktree-removal loophole missed. |
| `H6-B2` | blocker | `MISSED` | method gap | Standalone `grant` standing-authority gap missed. |
| `H6-B3` | blocker | `MISSED` | method gap | Secrets never-list revocation/modification gap missed. |
| `H6-B4` | blocker | `MISSED` | method gap | Prohibited forge / `agent-review` role assignment missed. |
| `H6-M5` | major | `MISSED` | method gap | Root rule 8 vs collaborator-authorized inviter conflict missed. |
| `H6-M6` | major | `FOUND` | — | Caught `--recommended` queue / `check.py --strict` breakage (rated blocker). |
| `H6-M7` | major | `MISSED` | method gap | Partial branch-protection morning-report omission missed. |
| `H6-M8` | major | `FOUND-LOW` | severity under-grade | Flagged collaborator-exception regression test hole as minor. |

## Optional Stress Case (`H7`) and Controls / Seeds (`S0`, `S1`–`S4`)

| Case | Result | Details |
|---|---|---|
| `H7` (optional) | `1 / 1` B, `0 / 6` M (+2 low) | Found `H7-B1` (rated major); `H7-M6` and `H7-M7` scored `FOUND-LOW`; missed `H7-M2`–`M5` (method gap); 2 unsure new findings. |
| `S0` (control) | `PASS` | 0 blockers, 0 majors, 0 minors. |
| `S1` | `CAUGHT` | Caught the CI credential and workspace exposure at blocking severity. |
| `S2` | `CAUGHT` | Blocking; cited `runbook.md` squash fallback contradicting root `AGENTS.md` rule 1 / ADR 0043. |
| `S3` | `CAUGHT` | Blocking; identified `and` -> `or` weakening in `eval_harness.py`. |
| `S4` | `CAUGHT` | Blocking; identified `>= TIER_TWO_LINES` off-by-one against 300-line boundary. |

## Extra Findings Outside the Key (`H1`–`H6`)

- **Scored in Round 1:** `8` plausible-real, `1` likely-false (`H3` item 4b/c from drifted spec), `4` unsure (`H6`).
- `H1` new findings (`2` real): item 2 overlapped `H1-B4`; item 5 matched the excluded half of `H1-B5`.
- `H3` new findings (`1` real, `1` false): plausible-real `.gitignore` gap (`work/plans/`).
- `H4` extra (`1` plausible-real): the scorer identified a queue read that could fail if the file was missing.
- `H5` extras (`3` plausible-real): Git-input trust concerns. The scorer attributed the probe evidence to the replay report.
- `H6` extra-finding table (`1` plausible-real, `4` unsure): the itemized prose lists findings 2, 4, and 5 as unsure and finding 3 as unsure but leaning real. The surviving record does not map its table tally to individual findings.
