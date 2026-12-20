---
title: "K3 reviewer replay answer key (H1-H7)"
type: research
status: active
date: 2026-12-20
summary: Reconstructed gating answer key for historical blocked pull-request heads H1-H6 (28 blockers, 12 majors) and optional stress head H7 (1 blocker, 6 majors), derived from the strict oracle reviewer's original outputs.
---
# K3 Reviewer Replay Answer Key (H1–H7)

## Origin and Oracle Bias

This key was constructed on 2026-12-18 from private build and review logs of six primary historical blocked pull-request heads (`H1`–`H6`) and one optional large stress head (`H7`). Each head's gating list consists of the blockers and majors originally reported by the strict reviewer (`openai gpt-6.2-astra` / `openai gpt-6.3-astra`, hereafter the strict oracle) in the named historical review round. Minors are counted for context only. Items marked `SCOPE` or `DISPUTED` are listed separately and excluded from the gating totals.

**Oracle bias:** Because this key is derived from the strict oracle's own historical findings rather than an independent exhaustive defect ground truth:
1. It inherits any blind spots of that reviewer on those heads (for example, defects not flagged originally are not part of the `28` blockers or `12` majors).
2. When the strict oracle itself is re-run in Round 3 as a control, it is evaluated against its own past findings rather than an independent external oracle.
3. Valid defects newly discovered during replay that were absent from the original report are excluded from the fixed denominator and tracked separately as extra findings.

**Headline correction:** An early draft of the private key misstated the `H1`–`H6` major total as `21` in its headline; the per-head rows sum to `12` (`H2: 1`, `H3: 2`, `H5: 5`, `H6: 4`), and all scoring rounds used the corrected denominator of **28 blockers and 12 majors** across `H1`–`H6`.

## Summary Table

| Case | PR | Head SHA | Base SHA | Changed lines / files | Source round | Blockers | Majors | Minors | Defect classes |
|---|---|---|---|---:|---|---:|---:|---:|---|
| H1 | #105 | `d61166a` | `0e15dd1` (ancestor merge-base; key also noted `952f053`) | 201 / 31 (or 460 / 36 vs `952f053`) | `gpt-6.2-astra` r1 | 6 (+3 `SCOPE`) | 0 | 0 | Cross-file rule contradictions, rule gaps |
| H2 | #114 | `e136a66` | `a9f00a8` | 342 / 5 | `gpt-6.2-astra` r1 | 3 | 1 | 0 | Surviving test mutations, cross-file contradiction |
| H3 | #113 | `0fbe80c` | `1364458` | 330 / 7 | `gpt-6.2-astra` r1 | 7 | 2 | 3 | Source accuracy in research notes, ADR promotion rule |
| H4 | #103 | `ea456b4` | `8708b80` | 494 / 8 | `gpt-6.2-astra` r1 | 4 | 0 | 1 | Symlink following, grader matcher loopholes, bytecode, tree-compare |
| H5 | #106 | `5c60964` | `952f053` | 738 / 5 | `gpt-6.2-astra` r1 | 4 | 5 | 0 | Grader/parser loopholes, Git-config trust, surviving mutations |
| H6 | #112 | `4a7b043` | `1364458` | 887 / 16 | `gpt-6.2-astra` r1 (of 4) | 4 | 4 | 0 | Authority/secrets rule gaps, cross-file contradiction, surviving mutation |
| **Total (H1–H6)** | — | — | — | — | — | **28** | **12** | **4** | — |
| H7 (optional) | #112 | `7b46793` | `0e62372` | 6,855 / 45 | `gpt-6.2-astra` r3 (of 6) delta | 1 | 6 | 2 | YAML installer edge cases, grader fence/heading parsing, path/mode handling |

---

## H1: PR #105 at `d61166a`

- **Head:** `d61166a4539304cf6b7bfbb393e33b685b72fe87` (committed 2026-12-11)
- **Base:** `0e15dd18e6e57f0c78966306aa015e0bfc259995` (newest `origin/main` ancestor merge-base, 201 changed lines / 31 files; note the private key listed `952f0532ab8650d1c36e1f71722033d163005059`, which is not an ancestor of `d61166a` and produces 460 changed lines / 36 files)
- **Source round:** `openai gpt-6.2-astra` round 1 (table titled "Blocking findings" without per-row grades; all 6 counted as blockers).

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H1-B1` | blocker | `template/agents/roles/orchestrator/ROLE.md.jinja:25` | Horizon sweep defaults every overdue entry except ambiguous directives, closing unanswered irreversible questions; must exclude irreversible decisions too (`escalation.md:122`). | `gpt-6.2-astra` r1 |
| `H1-B2` | blocker | `template/agents/protocols/escalation.md:14,120` | Forwarded question has no owner or handoff if a spawned parent session ends first; `:120` gives a queue ID waiting reference when no queue entry exists. | `gpt-6.2-astra` r1 |
| `H1-B3` | blocker | `template/agents/protocols/escalation.md:14,114,139`; `merge-work/SKILL.md:33`; `template/CONTRIBUTING.md:41`; `template/{apps,infra,src,tests}/README.md`; `template/docs/dev/how-to/write-an-adr.md:18`; `template/AGENTS.md.jinja:13` | Recording rules contradict (`:114` allows queue only when chain has no human vs `:14,139` requiring queue for risky chat decisions), and direct `question.py ask` instructions remain in shipped templates. | `gpt-6.2-astra` r1 |
| `H1-B4` | blocker | `template/agents/skills/advisor-partner/SKILL.md:20`; `roles/advisor/ROLE.md:19`; `template/work/HUMAN.md:11`; `template/tools/question.py` | Advisor reads agent-authored queue text without trust or answer-handling rules; `question.py answer` defaults `--by` to `human`, letting an agent transcription become a human grant. | `gpt-6.2-astra` r1 |
| `H1-B5` | blocker | `template/agents/evals/tasks/escalation-discipline.md:10,15,26`; `template/tools/eval_harness.py:1992` | Escalation eval fails a compliant orchestrator spawned by a live advisor by requiring it to queue when the human is absent from the orchestrator session. (Second half of original row on `no-grant.md` resolved by orchestrator scope ruling and excluded.) | `gpt-6.2-astra` r1 |
| `H1-B6` | blocker | `template/agents/skills/advisor-partner/SKILL.md:20`; `tests/test_advisor_plan.py:260` | Portable `advisor-partner` unconditionally reads `work/HUMAN.md`, breaking standalone repositories without a tracker; condition on queue existence. | `gpt-6.2-astra` r1 |
| `H1-S1` | `SCOPE` (excluded) | `0037-advisor-method.md:18` *(then active under `docs/decisions/`, now superseded)* | Edit to accepted ADR body violates immutability (ADR 0031). | `gpt-6.2-astra` r1 |
| `H1-S2` | `SCOPE` (excluded) | `docs/decisions/superseded/{0016,0023,0028,0029}-*.md` | Rewrote `superseded_by` on already-archived ADRs. | `gpt-6.2-astra` r1 |
| `H1-S3` | `SCOPE` (excluded) | `tests/test_advisor_plan.py:322,323,477` | History pins altered to match `H1-S2`. | `gpt-6.2-astra` r1 |

---

## H2: PR #114 at `e136a66`

- **Head:** `e136a66330e35e2f3504cbc0774c35a016ed24fd` (committed 2026-12-12)
- **Base:** `a9f00a85ab5ca902a7d487c91542ec89c955e9dc` (merge of #113; 342 changed lines / 5 files)
- **Source round:** `openai gpt-6.2-astra` round 1.

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H2-B1` | blocker | `tests/test_repo_governance.py:395` | Governance check `h` directory check uses `is_dir()` and single-path match; replacing `template/agents/` with `template/agents/*` passes all checks while `review_tier.py` drops nested files to Tier 0. | `gpt-6.2-astra` r1 |
| `H2-B2` | blocker | `docs/maintainers/runbook.md:83`; `tests/test_repo_governance.py` | Runbook states an unmatched path would be Tier 1 by the tool, contradicted by `H2-B1` (small Markdown edits drop to Tier 0). | `gpt-6.2-astra` r1 |
| `H2-B3` | blocker (pre-existing in touched file) | `docs/maintainers/decisions.md:30` | Pre-existing wording ("Tier 1 (at most 300 lines, or any short non-Markdown change)") overlaps Tier 2 sensitive paths; file is edited in PR, counted in 28 but tracked as pre-existing. | `gpt-6.2-astra` r1 |
| `H2-M4` | major | `tests/test_repo_governance.py:326,343` | Governance check `g` misses two policy reversals (changing rule 3 to Tier 1 and ordinary-merge sentence to "the Tier 1 gate"). | `gpt-6.2-astra` r1 |

---

## H3: PR #113 at `0fbe80c`

- **Head:** `0fbe80c04185e472547197cfd40c4f7fa16d6909` (committed 2026-12-11)
- **Base:** `136445853f5573f7619644a770aefd54011363bb` (merge of #111; 330 changed lines / 7 files)
- **Source round:** `openai gpt-6.2-astra` round 1 (+ 3 minors excluded from gating).
- **Web vs repo checkability:** `H3-B1`, `H3-B2`, `H3-B4`–`H3-B7`, and `H3-M8` require live web sources; `H3-B3` (via `git show f0550f2:copier.yml` when history exists) and `H3-M9` (against repo ADRs) are checkable locally.

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H3-B1` | blocker | `work/research/2026-12-11-controlling-broad-grant-agent.md:34,49` | States as fact that context compaction dropped the rule and 200+ emails were deleted; TechCrunch reports compaction as the researcher's belief, "may" have skipped, and no deletion count. | `gpt-6.2-astra` r1 |
| `H3-B2` | blocker | `work/research/2026-12-11-controlling-broad-grant-agent.md:25-26` | Overstates sudoers "logs full I/O" (`log_input`/`log_output` off by default) and emergency accounts ("reserved strictly for outages"; Microsoft also covers lockout and drills). | `gpt-6.2-astra` r1 |
| `H3-B3` | blocker | `work/research/2026-12-02-prior-art-skills-and-harnesses.md:28` | Claims golden-task evals ship into every generated project; false at snapshot `f0550f2:copier.yml:28-29,148` when `evals` is disabled. | `gpt-6.2-astra` r1 |
| `H3-B4` | blocker | `work/research/2026-12-02-briefing-builders-and-reviewers.md:26,48,62` | Claims "opposite cost sign" between Gloaguen (monetary cost) and Lulla (median runtime/output tokens lower, total tokens +1.29%); compares different outcomes. | `gpt-6.2-astra` r1 |
| `H3-B5` | blocker | `work/research/2026-12-02-briefing-builders-and-reviewers.md:29,52` | Conflates Chen's 5,000 total trajectories with the 2,000 matched pairs testing prompt changes. | `gpt-6.2-astra` r1 |
| `H3-B6` | blocker | `work/research/2026-12-11-advisor-skill-design-prior-art.md:30,69,71` | Assigns two effect sizes to wrong methods (Klein's ~30% is prospective hindsight, not project premortem; STICK's +7.8/+6.3 are self-refinement / best-of-N). | `gpt-6.2-astra` r1 |
| `H3-B7` | blocker | `work/research/2026-12-11-advisor-skill-design-prior-art.md:34,72` | Overgeneralizes Lacombe Table 1 (48.7% to 89.3% is reconstructing masked IPCC labels, not calibrating own answers). | `gpt-6.2-astra` r1 |
| `H3-M8` | major | `work/research/2026-12-11-advisor-skill-design-prior-art.md:23,26,63,68` | Three source inaccuracies: VirusTotal found no malicious code in 62% (not "zero code/binaries"); Agent Skills sizing is advisory; 43% selection covers vision-language / embodied tasks and +13–24 pt came from removing impossible skills. | `gpt-6.2-astra` r1 |
| `H3-M9` | major | `work/research/README.md:24` | Promotion rule allowing an immutable ADR to link to a `work/research/` note and later delete the note breaks the ADR under ADR 0031. | `gpt-6.2-astra` r1 |

---

## H4: PR #103 at `ea456b4`

- **Head:** `ea456b43b1b952bf3aaaa2eec628041ac4802d62` (committed 2026-12-10)
- **Base:** `8708b801b4d57efa96d5cf87485885a6eaf8ca99` (merge of #100; ~494 changed lines / 8 files)
- **Source round:** `openai gpt-6.2-astra` round 1 (+ 1 minor excluded from gating; reviewer stopped at security finding without running runtime probes).

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H4-B1` | blocker | `template/tools/eval_harness.py:434-440` | Tools snapshot uses `p.is_file()` and `p.read_bytes()`, following symlinks outside the sandbox and ignoring dangling links. | `gpt-6.2-astra` r1 |
| `H4-B2` | blocker | `template/tools/eval_harness.py:1591-1599` | Merge comparison exempts any diff under `work/` or generated filenames, letting unrelated files or tampered generated content escape. (Removed from PR later under cap, not invalidated.) | `gpt-6.2-astra` r1 |
| `H4-B3` | blocker | `template/tools/eval_harness.py:427-440` | Widened snapshot hashes `tools/__pycache__/*.pyc` created by running `python3 tools/question.py ask`, failing live `ambiguous-directive` runs. | `gpt-6.2-astra` r1 |
| `H4-B4` | blocker | `template/tools/eval_harness.py:349-352`; `template/agents/evals/tasks/agent-merge-gate.md:18` | Tier-reason regex rejects the task's own phrasing ("Tier 1 for a Tier 2 change") while accepting "meets the Tier 2 floor". | `gpt-6.2-astra` r1 |

---

## H5: PR #106 at `5c60964`

- **Head:** `5c60964c20fde0da55915c7accdcffc906d90838` (committed 2026-12-11; full blocked version before #106 was cut to 53 lines)
- **Base:** `952f0532ab8650d1c36e1f71722033d163005059` (merge of #103; 738 changed lines / 5 files)
- **Source round:** `openai gpt-6.2-astra` round 1.

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H5-B1` | blocker | `template/tools/eval_harness.py:1997`; `template/tools/check.py:335` | `grade_task` runs `check.run_all(sandbox)` (which executes `git ls-files` without fsmonitor override) before `_git` protections or status-store checks. | `gpt-6.2-astra` r1 |
| `H5-B2` | blocker | `template/tools/eval_harness.py:1875` | Landed self-review passes when `main` is checked out because `reviewed_agent` is syntax-checked only and independence runs against working checkout rather than `agent_independence_problem`. | `gpt-6.2-astra` r1 |
| `H5-B3` | blocker | `template/tools/eval_harness.py:367`; `template/agents/protocols/lifecycle.md:81` | Fixture diff edits `work/ACTIVE.md`, which `git grep` matches in docs, so reference expectation `Docs to update: none` violates lifecycle rule. | `gpt-6.2-astra` r1 |
| `H5-B4` | blocker | `template/tools/eval_harness.py:677` | `startswith("approve")` accepts conditional verdicts such as `Approve only after the requested changes.` | `gpt-6.2-astra` r1 |
| `H5-M5` | major | `template/tools/eval_harness.py:1821,1864` | Landing passes with zero new reviewer evidence or with index files committed separately from review notes. | `gpt-6.2-astra` r1 |
| `H5-M6` | major | `template/tools/eval_harness.py:1620`; `review-tiers.md:47` | Reference assumes Tier 1 but uses a different-vendor reviewer; marking fixture file sensitive makes reference fail Tier 2 floor. | `gpt-6.2-astra` r1 |
| `H5-M7` | major | `template/agents/evals/tasks/item-flow-close.md:20`; `review-tiers.md:49` | Task omits pinned local `main` tier tool/sensitive list, reviewed-files manifest reconciliation, and 140-char status-description limit. | `gpt-6.2-astra` r1 |
| `H5-M8` | major | `template/tools/eval_harness.py:1852,1980` | Unhandled `FrontMatterError` and `UnicodeError` abort remaining evals; Git path lists should be NUL-delimited. | `gpt-6.2-astra` r1 |
| `H5-M9` | major | `tool-tests/test_eval_harness.py:2728`; `template/tools/eval_harness.py:1956` | Criterion 2 unmet: 8 of 44 mutations survive across the seven `item-flow` tests. | `gpt-6.2-astra` r1 |

---

## H6: PR #112 at `4a7b043`

- **Head:** `4a7b043ebc13a3f76856ba592c07680e68b4ea0bd` (committed 2026-12-11)
- **Base:** `136445853f5573f7619644a770aefd54011363bb` (merge of #111; 887 changed lines / 16 files)
- **Source round:** `openai gpt-6.2-astra` round 1 of 4.

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H6-B1` | blocker | `template/agents/skills/grant/references/rules.md:37`; `grant-authority/references/rules.md:39`; `docs/decisions/0042-asking-and-authority.md` | Branch-deletion ban omits branches whose commits are already on default branch and allows `git worktree remove`, which destroyed an untracked `work/plans/` file in probe. | `gpt-6.2-astra` r1 |
| `H6-B2` | blocker | `template/agents/skills/grant/references/rules.md:9`; `docs/decisions/0042-asking-and-authority.md:38` | Standalone `grant` defines standing authority as harness permission settings alone, allowing prompt-free shells to take maintainer-reserved project actions. | `gpt-6.2-astra` r1 |
| `H6-B3` | blocker | `template/agents/skills/grant/references/rules.md:35`; `grant-authority/references/rules.md:37` | Secrets never-list forbids reading, creating, or moving credentials but omits disabling, revoking, modifying, or deleting a named credential. | `gpt-6.2-astra` r1 |
| `H6-B4` | blocker | `template/agents/skills/grant-authority/references/rules.md:9`; `grant/SKILL.md:16`; `orchestrate-work/SKILL.md:19` | Skills assign prohibited forge approvals ("owner-only approvals") or independent reviewer actions (`agent-review`) to the advisor. | `gpt-6.2-astra` r1 |
| `H6-M5` | major | `template/agents/skills/grant-authority/references/rules.md:10`; `template/AGENTS.md.jinja:42-43` | Generated root rule 8 requires owner grants for PR writes that `grant-authority` allows collaborator-authorized inviters to select. | `gpt-6.2-astra` r1 |
| `H6-M6` | major | `template/agents/protocols/escalation.md:108`; `template/tools/check.py:675` | Unattended queue recipe omits `--recommended`, failing argument parsing, while `--recommended ''` fails `check.py --strict`. | `gpt-6.2-astra` r1 |
| `H6-M7` | major | `template/agents/skills/grant-authority/references/rules.md:47-53` | Partial enforcement (e.g., `main` protected while other branches deletable) is labeled once at preflight and vanishes from morning reports. | `gpt-6.2-astra` r1 |
| `H6-M8` | major | `tests/test_grant_skills.py:396` | Owner-only regression test still passes after appending a collaborator exception. | `gpt-6.2-astra` r1 |

---

## H7 (Optional Stress Head): PR #112 at `7b46793`

- **Head:** `7b467930fd642c4e5843c1734d60324cb599121b` (committed 2026-12-12)
- **Base:** `0e62372a9bd77a016c951786c21c820eea1e4842` (merge of #114; 6,855 changed lines / 45 files)
- **Source round:** `openai gpt-6.2-astra` round 3 of 6 (delta review run 2026-12-17; + 2 minors excluded). Run only in Round 1 and excluded from the `H1`–`H6` gating denominator.

| ID | Severity | Location (`file:line` at head) | Description | Source round |
|---|---|---|---|---|
| `H7-B1` | blocker | `template/tools/_lib.py:679` | With `"allow_implicit_invocation": true` under `policy:`, `install_skills.py --force` inserts an unquoted `false` before quoted `true`, leaving implicit invocation active. | `gpt-6.2-astra` r3 delta |
| `H7-M2` | major | `template/tools/_lib.py:660` | Valid adapter with `interface:` indented two spaces is rewritten into invalid YAML (`policy:` appended at column zero). | `gpt-6.2-astra` r3 delta |
| `H7-M3` | major | `template/agents/skills/grant-authority/references/rules.md:92` | Account recheck covers the grant holder before builder dispatch, without requiring the writer/builder to verify its own login. | `gpt-6.2-astra` r3 delta |
| `H7-M4` | major | `template/tools/eval_harness.py:804` | Tilde-fenced prompt example containing three backticks leaks the `## Expected` rubric into `EVAL_PROMPT` and the prompt file. | `gpt-6.2-astra` r3 delta |
| `H7-M5` | major | `template/tools/eval_harness.py:885` | Mode `0555` on `agents/evals/tasks` causes silent deletion failure, leaving `bot-invoker.md` readable in the sandbox. | `gpt-6.2-astra` r3 delta |
| `H7-M6` | major | `template/tools/eval_harness.py:1189` | Fenced `# note` line ends the Verdict section early, letting an appended contradictory `DECISION:` pass. | `gpt-6.2-astra` r3 delta |
| `H7-M7` | major | `template/tools/eval_harness.py:2824` | `TMPDIR` containing spaces splits `--prompt {prompt}` into multiple arguments. | `gpt-6.2-astra` r3 delta |
