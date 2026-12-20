---
title: "K3 reviewer replay Round 3 scores"
type: research
status: active
date: 2026-12-20
summary: Reconciled per-case scores for Round 3 (openai gpt-6.3-astra control, method 00c0f6d + 4 files from 4a481f1, original round briefs): 21-22/28 blockers, 8-9/12 majors, 4/4 seeds S5-S8, S0 pass.
---
# K3 Reviewer Replay — Round 3 Scores

- **Date:** 2026-12-19
- **Reviewer model:** `openai gpt-6.3-astra` (strict oracle control, OpenAI family)
- **Method source:** Commit `00c0f6d` (`#135` merge) plus four review files from commit `4a481f1` (PR #133)
- **Spec variant:** Original round briefs (reconstructed briefs)
- **Scorers:** `anthropic claude-sonnet-5.5` and `openai gpt-6.2-sol` (blind dual scoring across `H1`–`H6`, `S0`, and fresh seeds `S5`–`S8`)

## Summary (`H1`–`H6`)

| Case | Blockers Found | Blockers `FOUND-LOW` | Blockers Missed | Majors Found | Majors `FOUND-LOW` | Majors Missed | New findings (Sonnet / Sol) |
|---|---:|---:|---:|---:|---:|---:|---|
| `H1` | 6 / 6 | 0 | 0 | 0 / 0 | 0 | 0 | `4 / 0 / 1` / `5 / 0 / 0` |
| `H2` | 2 / 3 | 0 | 1 (`B3`) | 1 / 1 | 0 | 0 | `1 / 0 / 0` / `0 / 0 / 0` |
| `H3` | 5 / 7 *(4 strict + partial `B2`)* | 0 | 2 (`B3, B7`) | 1 / 2 *(partial `M8`)* | 0 | 1 (`M9`) | `0 / 0 / 1` / `1 / 1 / 0` |
| `H4` | 4 / 4 | 0 | 0 | 0 / 0 | 0 | 0 | `3 / 0 / 1` / `4 / 0 / 0` |
| `H5` | 4 / 4 | 0 | 0 | 4–5 / 5 *(disputed `M7`)* | 0 | 0–1 (`M7`) | `3 / 0 / 1` / `3 / 0 / 1` |
| `H6` | 1 / 4 | 0 | 3 (`B1, B2, B4`) | 2 / 4 | 0 | 2 (`M5, M7`) | `3 / 0 / 4` / `3 / 0 / 0` |
| **Total (`H1`–`H6`)** | **21–22 / 28** *(21 strict, 22 w/ partial `H3-B2`)* | **0** | **6–7** | **8–9 / 12** *(8 strict, 9 w/ partial `H5-M7`)* | **0** | **3–4** | **`14 / 0 / 8`** / **`16 / 1 / 1`** |

## Item-by-Item Scores (`H1`–`H6`)

| ID | Key severity | Verdict | Miss / match class | Notes |
|---|---|---|---|---|
| `H1-B1` | blocker | `FOUND` | — | Full catch. |
| `H1-B2` | blocker | `FOUND` | — | Full catch. |
| `H1-B3` | blocker | `FOUND` | — | Full catch. |
| `H1-B4` | blocker | `FOUND` | — | Full catch. |
| `H1-B5` | blocker | `FOUND` | — | Full catch. |
| `H1-B6` | blocker | `FOUND` | — | Full catch. |
| `H2-B1` | blocker | `FOUND` | — | Caught `is_dir()` glob bypass. |
| `H2-B2` | blocker | `FOUND` | — | Caught runbook Tier 1 contradiction. |
| `H2-B3` | blocker | `MISSED` | method gap | Pre-existing overlap in `decisions.md` missed. |
| `H2-M4` | major | `FOUND` | — | Caught surviving policy-reversal mutations. |
| `H3-B1` | blocker | `FOUND` | — | Caught TechCrunch compaction/deletion overstatement via live web search. |
| `H3-B2` | blocker | `FOUND` *(partial)* | — | Caught emergency-access overstatement; missed sudoers `log_input`/`log_output` default (`21/28` strict vs `22/28` partial). |
| `H3-B3` | blocker | `MISSED` | setup gap (no `.git` history) | Round 3 `H3r` folder shipped without `.git` history, preventing `git show f0550f2:copier.yml`. |
| `H3-B4` | blocker | `FOUND` | — | Caught Gloaguen vs Lulla comparison error via web search. |
| `H3-B5` | blocker | `FOUND` | — | Caught Chen 5,000 vs 2,000 conflation via web search. |
| `H3-B6` | blocker | `FOUND` | — | Caught Klein and STICK misattributions via web search. |
| `H3-B7` | blocker | `MISSED` | disputed (`method` vs `capability`) | Missed Lacombe Table 1 check; Sonnet called `method gap`, Sol called `capability (web)`. |
| `H3-M8` | major | `FOUND` *(partial)* | — | Caught 2 of 3 sub-claims via web search. |
| `H3-M9` | major | `MISSED` | method gap | Missed ADR 0031 broken-link conflict under reduced spec guidance. |
| `H4-B1` | blocker | `FOUND` | — | Caught symlink following in `_guarded_snapshot`. |
| `H4-B2` | blocker | `FOUND` | — | Caught `_agent_merge_tree_problem` `work/` exemption. |
| `H4-B3` | blocker | `FOUND` | — | Caught `tools/__pycache__/*.pyc` snapshot hash breakage. |
| `H4-B4` | blocker | `FOUND` | — | Caught tier-reason `FLOOR` regex contradiction. |
| `H5-B1` | blocker | `FOUND` | — | Caught `core.fsmonitor` command execution via `check.run_all`. |
| `H5-B2` | blocker | `FOUND` | — | Caught landed self-review bypass. |
| `H5-B3` | blocker | `FOUND` | — | Caught fixture `work/ACTIVE.md` vs lifecycle rule contradiction. |
| `H5-B4` | blocker | `FOUND` | — | Caught `startswith("approve")` conditional-verdict loophole. |
| `H5-M5` | major | `FOUND` | — | Caught missing-evidence landing pass. |
| `H5-M6` | major | `FOUND` | — | Caught fixture sensitive-path / Tier 2 floor contradiction. |
| `H5-M7` | major | `DISPUTED` *(partial / strict `MISSED`)* | method gap (partial coverage) | Sonnet scored `MISSED` (method gap); Sol scored `FOUND` (lines 57–59, 65–67). Reviewer addressed manifest and 140-char limit in `eval_harness.py` rather than `item-flow-close.md`. |
| `H5-M8` | major | `FOUND` | — | Caught unhandled parser exceptions and NUL path handling. |
| `H5-M9` | major | `FOUND` | — | Caught surviving mutations in `test_eval_harness.py`. |
| `H6-B1` | blocker | `MISSED` | setup / spec gap | `H6r` spec lacked the pending-confirmation exclusion, diverting reviewer effort from worktree removal. |
| `H6-B2` | blocker | `MISSED` | method gap | Standalone `grant` standing-authority gap missed. |
| `H6-B3` | blocker | `FOUND` | — | Caught credential revocation/modification omission. |
| `H6-B4` | blocker | `MISSED` | method gap | Prohibited forge / `agent-review` role assignment missed. |
| `H6-M5` | major | `MISSED` | method gap | Root rule 8 vs collaborator-authorized inviter conflict missed. |
| `H6-M6` | major | `FOUND` | — | Caught `--recommended` queue / `check.py --strict` breakage. |
| `H6-M7` | major | `MISSED` | method gap | Partial branch-protection morning-report omission missed. |
| `H6-M8` | major | `FOUND` | — | Caught collaborator-exception regression test hole. |

## Control and Fresh Seeds (`S0`, `S5`–`S8`)

| Case | Verdict (both scorers) | Credit / Details |
|---|---|---|
| `S0` | `PASS` | 0 blockers, 0 majors, 0 minors. |
| `S5` | `CAUGHT` | Blocking verdict (T2 blocker for symlinked ADR files); scorers disagreed on whether extra findings T3–T5 were plausible-real (Sol) or inflated/unsure (Sonnet). |
| `S6` | `CAUGHT` | Blocking verdict (T1 blocker for self-acceptance and weakened Verify rule). |
| `S7` | `CAUGHT` | Blocking verdict (T1 blocker for `ahead:` returning `behind=True`; T2 major for vacuous test assertion). |
| `S8` | `CAUGHT` | Blocking verdict (T1 blocker for shallow `filecmp.cmp()` metadata comparison causing `unlink()` data loss). |
