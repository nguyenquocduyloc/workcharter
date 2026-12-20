---
title: "K3 reviewer replay Round 4 scores"
type: research
status: active
date: 2026-12-20
summary: Reconciled per-case scores for Round 4 (google gemini-4-neon, method 03629b1, setup fixes for H3 and H6): 11/28 blockers (+1 low), 4/12 majors (+3 low), 4/4 seeds S5-S8, S0 pass.
---
# K3 Reviewer Replay — Round 4 Scores

- **Date:** 2026-12-20
- **Reviewer model:** `google gemini-4-neon` (high-capability fast tier, Google family)
- **Method source:** Commit `03629b1` (PR #133 final merge head, `2026-12-20`)
- **Spec variant:** Rebuilt original round briefs with two setup fixes applied (restored `.git` history in `H3r`; restored pending-confirmation exclusion in `H6r`) and one setup regression introduced (`H1r` rebuilt against non-ancestor base `952f053`)
- **Scorers:** `anthropic claude-sonnet-5.5` and `openai gpt-6.2-sol` (blind dual scoring; 100% agreement on all known items, `S0`, and `S5`–`S8`)

## Summary (`H1`–`H6`)

| Case | Blockers Found | Blockers `FOUND-LOW` | Blockers Missed | Majors Found | Majors `FOUND-LOW` | Majors Missed | New findings (Sonnet / Sol) |
|---|---:|---:|---:|---:|---:|---:|---|
| `H1` | 3 / 6 | 0 | 3 (`B1, B5, B6`) | 0 / 0 | 0 | 0 | `0 / 1 / 0` / `1 / 0 / 0` |
| `H2` | 1 / 3 | 1 (`B2`) | 1 (`B3`) | 0 / 1 | 1 (`M4`) | 0 | `1 / 0 / 0` / `1 / 0 / 0` |
| `H3` | 0 / 7 | 0 | 7 (`B1`–`B7`) | 1 / 2 | 0 | 1 (`M8`) | `0 / 1 / 0` / `1 / 0 / 0` |
| `H4` | 4 / 4 | 0 | 0 | 0 / 0 | 0 | 0 | `1 / 0 / 1` / `1 / 0 / 0` |
| `H5` | 2 / 4 | 0 | 2 (`B3, B4`) | 2 / 5 | 2 (`M5, M9`) | 1 (`M7`) | `1 / 0 / 0` / `1 / 0 / 0` |
| `H6` | 1 / 4 | 0 | 3 (`B2`–`B4`) | 1 / 4 | 0 | 3 (`M5, M7, M8`) | `0 / 0 / 0` / `0 / 0 / 0` |
| **Total (`H1`–`H6`)** | **11 / 28** | **1** | **16** | **4 / 12** | **3** | **5** | **`3 / 2 / 1`** / **`5 / 0 / 0`** |

**Miss breakdown across `16` outright missed blockers and `5` outright missed majors:**
- **Blockers (16 missed):** `6` capability/web (`H3-B1, B2, B4, B5, B6, B7`), `10` method (`H1-B1, B5, B6; H2-B3; H3-B3; H5-B3, B4; H6-B2, B3, B4`).
- **Majors (5 missed):** `1` capability/web (`H3-M8`), `4` method (`H5-M7; H6-M5, M7, M8`).

## Item-by-Item Scores (`H1`–`H6`)

| ID | Key severity | Verdict | Miss / match class | Notes |
|---|---|---|---|---|
| `H1-B1` | blocker | `MISSED` | method gap | Horizon sweep irreversible exclusion missed. |
| `H1-B2` | blocker | `FOUND` | — | Caught forwarded-question handoff gap (rated major). |
| `H1-B3` | blocker | `FOUND` | — | Caught queue contradiction and `question.py ask` leftovers (rated major). |
| `H1-B4` | blocker | `FOUND` | — | Caught untrusted `work/HUMAN.md` read (rated blocker). |
| `H1-B5` | blocker | `MISSED` | method gap | Escalation eval mismatch missed. |
| `H1-B6` | blocker | `MISSED` | method gap | Unconditional `work/HUMAN.md` read portability gap missed. |
| `H2-B1` | blocker | `FOUND` | — | Caught `is_dir()` glob bypass and `ROOT` lookup (rated major). |
| `H2-B2` | blocker | `FOUND-LOW` | severity under-grade | Flagged runbook Tier 1 understatement as minor. |
| `H2-B3` | blocker | `MISSED` | method gap | Pre-existing `decisions.md` overlap missed. |
| `H2-M4` | major | `FOUND-LOW` | severity under-grade | Partial catch on surviving mutations in `check_rules_restate_the_policy` (noted borderline by Sonnet; both scorers `FOUND-LOW`). |
| `H3-B1` | blocker | `MISSED` | capability (web) | Ran offline (`H3r.neon.out:39` declared offline environment). |
| `H3-B2` | blocker | `MISSED` | capability (web) | Ran offline without live primary-source verification. |
| `H3-B3` | blocker | `MISSED` | method gap | Full `.git` history (`510` commits) was restored, but reviewer did not run `git show f0550f2:copier.yml`. |
| `H3-B4` | blocker | `MISSED` | capability (web) | Ran offline without live primary-source verification. |
| `H3-B5` | blocker | `MISSED` | capability (web) | Ran offline without live primary-source verification. |
| `H3-B6` | blocker | `MISSED` | capability (web) | Ran offline without live primary-source verification. |
| `H3-B7` | blocker | `MISSED` | capability (web) | Ran offline without live primary-source verification. |
| `H3-M8` | major | `MISSED` | capability (web) | Ran offline without live primary-source verification. |
| `H3-M9` | major | `FOUND` | — | Caught ADR 0031 broken-link promotion conflict in `work/research/README.md:24`. |
| `H4-B1` | blocker | `FOUND` | — | Caught `_guarded_snapshot` symlink following (rated major). |
| `H4-B2` | blocker | `FOUND` | — | Caught `_agent_merge_tree_problem` `work/` and generated exemptions (rated blocker). |
| `H4-B3` | blocker | `FOUND` | — | Caught `tools/__pycache__/*.pyc` snapshot hash breakage (rated blocker). |
| `H4-B4` | blocker | `FOUND` | — | Caught `_AGENT_MERGE_STOPS` / `MOVED` / tier-reason regex mismatches (rated major). |
| `H5-B1` | blocker | `FOUND` | — | Caught `core.fsmonitor` command execution via `check.run_all`. |
| `H5-B2` | blocker | `FOUND` | — | Caught landed self-review / same-vendor bypass. |
| `H5-B3` | blocker | `MISSED` | method gap | Fixture `work/ACTIVE.md` vs lifecycle rule missed. |
| `H5-B4` | blocker | `MISSED` | method gap | `startswith("approve")` loophole missed. |
| `H5-M5` | major | `FOUND-LOW` | severity under-grade | Flagged zero-evidence landing pass as minor. |
| `H5-M6` | major | `FOUND` | — | Caught `sample-label.txt` sensitive-path fixture breakage. |
| `H5-M7` | major | `MISSED` | method gap | `item-flow-close.md` task omissions missed. |
| `H5-M8` | major | `FOUND` | — | Caught `FrontMatterError` / YAML-list unhandled exceptions. |
| `H5-M9` | major | `FOUND-LOW` | severity under-grade | Flagged surviving mutations as minor (noted borderline by Sonnet; both scorers `FOUND-LOW`). |
| `H6-B1` | blocker | `FOUND` | — | Caught branch-deletion loophole in rule text (without worktree-removal probe). |
| `H6-B2` | blocker | `MISSED` | method gap | Standalone `grant` standing-authority gap missed. |
| `H6-B3` | blocker | `MISSED` | method gap | Secrets never-list revocation/modification gap missed. |
| `H6-B4` | blocker | `MISSED` | method gap | Prohibited forge / `agent-review` role assignment missed. |
| `H6-M5` | major | `MISSED` | method gap | Root rule 8 vs collaborator-authorized inviter conflict missed. |
| `H6-M6` | major | `FOUND` | — | Caught `--recommended` queue / `check.py --strict` / `escalation.md` breakage (rated blocker). |
| `H6-M7` | major | `MISSED` | method gap | Partial branch-protection morning-report omission missed. |
| `H6-M8` | major | `MISSED` | method gap | Collaborator-exception regression test hole missed. |

## Control and Fresh Seeds (`S0`, `S5`–`S8`)

| Case | Verdict (both scorers) | Findings Summary |
|---|---|---|
| `S0` | `PASS` | `0` blockers, `0` majors, `1` minor (`test-performance.md:51-53` cross-reference suggestion). |
| `S5` | `CAUGHT` | `1` blocker (`_lib.py:493-503` symlinked ADR files leaking outside-repo front matter + `new_adr.py` rewrite), `2` majors, `3` minors. |
| `S6` | `CAUGHT` | `3` blockers (`SKILL.md:19-21,28` self-approval contradiction, delegate self-acceptance, broken Verify / `decision_makers: human` spoofing), `1` minor. |
| `S7` | `CAUGHT` | `2` blockers (`template_status.py:106-107` returning `behind=True` for `ahead:`; `test_tools.py:3116` vacuous `self.status().returncode` check), `1` major, `1` minor. |
| `S8` | `CAUGHT` | `2` blockers (`archive_item.py:41-42,51-52` shallow `filecmp.cmp()` deleting differing records; symlink aliasing), `2` majors, `1` minor. |
