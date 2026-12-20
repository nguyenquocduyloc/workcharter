---
title: "K3 reviewer replay"
type: research
status: active
date: 2026-12-20
summary: Four blinded review rounds compare historical defect recall and planted-fault detection for Gemini Neon and GPT Astra.
---
# K3 reviewer replay

*2026-12-20. Four blinded rounds on six historical pull-request heads, one optional stress case, eight planted faults, and one clean control case run on two bases.*

### Glossary

- **K3** is the study ID. **H1–H6** label historical pull-request heads, and **H7** is the optional stress case. The **r** suffix marks a copy made for the replay with a replacement spec.
- A **blocker** is a defect judged serious enough to stop approval. A **major** is a material defect below blocker severity. A **minor** is a lower-impact finding. **FOUND-LOW** means the reviewer reported a matching defect only as a minor.
- **Tier 0** permits a builder self-check for small Markdown-only changes. **Tier 1** requires an independent reviewer in a fresh session. **Tier 2** requires a fresh independent review with the strongest eligible model, a security lens, and mechanical evidence. The [tier rule](../../docs/decisions/superseded/0050-merge-gate-and-governance.md) specifies the escalation criteria.
- A **seed** is a deliberately planted fault, S1–S8. **Control** refers to S0, a deliberately clean documentation change.
- An **oracle** supplies the reference findings. This study uses historical reviews as its oracle, so the key reflects what that reviewer found.
- The **spec variant** is the version of the task description given to the reviewer. The **method** is the supplied snapshot of the reviewer role, skills, and reference files.
- A **setup miss** has a documented case-fixture or spec omission. A **capability miss** requires external evidence the reviewer could not access or did not verify. A **method miss** concerns evidence available to the reviewer and a check the method could have led to. The [scoring rubric](2026-12-20-k3-reviewer-replay/scoring-rubric.md) gives the assignment rule and documents disputed tags.
- A **floor run** is the planned lower-capability model comparison. **T1**, **T2**, and similar labels number findings within one reviewer report. **H4-B1**, for example, identifies blocker 1 in the answer key for H4.
- **pass@k** is the chance that at least one of k repeated runs meets a specified success criterion. This study scored one primary review report per case per round.

## Question

Can a single fast reviewer, `google gemini-4-neon`, match a frontier strict reviewer, `openai gpt-6.3-astra`, on Tier 2 pull requests using the repository's structured review method? The hypothesis was that explicit mechanical checks would let the fast model match the strict model as the sole Tier 2 reviewer. No Tier 1 case was run.

On 2026-12-20 the owner chose to record measured catch rates in place of requiring the replay to find every known blocker.

## Answer

Across six historical pull requests, the strict reviewer found more of the 28 known blockers in its one round than the fast reviewer found in any of its three rounds. Counting full matches only, Neon found **12, 7, and 9** in Rounds 1, 2, and 4. Astra found **21** in Round 3. Including partial matches at blocker or major severity gives **14, 9, and 11** for Neon and **22** for Astra. All eight planted faults were caught in the rounds that ran them, and S0 passed in all three rounds that ran it.

Under these conditions the fast reviewer did not match the strict reviewer. There were six historical cases and one scored primary report per case per round. This gives an observed gap, without an estimate of repeatability or a formal equivalence test. Repeated runs with identical inputs and several models per family could test whether the gap persists and whether it tracks capability tier.

- The observed ordering is consistent with a model-capability explanation. Each family contributed one scored reviewer with different method snapshots and setup, so the study cannot separate model strength from vendor, spec, or access to evidence.
- The Round 1 to Round 2 drop from 14 to 9 matches including partials is concentrated in H3, which fell from 4 to 0. H2 fell from 3 to 1 and H4 from 3 to 2, while H1 rose from 2 to 3 and H6 from 0 to 1. The rounds supplied different specs and the H3 reviews also differed in observed web use. Minor-rated blocker matches rose from 2 to 5, a net increase of 3.
- Round 4 matched all four H4 key blockers when counting partials. Neon rated H4-B1 and H4-B4 as major, which still earned catch credit under the rubric. Round 4 also caught S5–S8, which were first tested after method updates. The effect of those updates on these seeds was not measured.
- From Round 2 to Round 4, matches including partials rose from 9 to 11 blockers and from 3 to 4 majors. The method, H3 Git history, H6 instructions, and H1 comparison base changed together. The replay does not isolate their effects. Visible rule and grader defects remained among the misses.

## Evidence

### Setup

- Six Tier 2 heads (H1–H6) were chosen from reviews that had blocked their merge. They cover conflicting governance rules, test coverage, source accuracy, evaluation tooling, and authority boundaries. H7 was a larger stress case scored in Round 1 and tabulated separately. The [answer key](2026-12-20-k3-reviewer-replay/answer-key.md) gives the base and head SHAs, PR numbers and finding IDs.
- The reference key came from the original `openai gpt-6.2-astra` historical reviews. The Round 3 reviewer was `openai gpt-6.3-astra`. The case tables sum to 28 key blockers and 12 majors. An early key headline listed 21 majors. The key can miss real defects and may favor Round 3's reviewer from the same model family. Scope exclusions and historical minor findings are outside those totals.
- Round 1 planted S1–S4 on `b83c300`. Rounds 3–4 planted S5–S8 on `00c0f6d`. Round 1 used S0 on `b83c300`, which Round 3 appears to have reused. Round 4 rebuilt S0 on `528661b`. The harness passed Tier 2 for the surviving S0 case even though the change was a clean documentation edit. [Seed and control key](2026-12-20-k3-reviewer-replay/seed-keys.md)
- Reviewers received a historical tree or patched export, its base and diff, a spec, a tier, and a method snapshot. Each primary review began in a fresh read-only session without the answer key. A primary report could incorporate helper work. Round 1 used descriptions near the head pushes, some of which contained later context. Rounds 2–4 used excerpts from original task briefs, with fixture changes in Round 4. [Round settings and method files](2026-12-20-k3-reviewer-replay/run-metadata.md)

### Scoring

Round 1 had one scorer, `anthropic claude-sonnet-5.5`. Rounds 2–4 used that scorer and `openai gpt-6.2-sol` independently. They matched reviewer reports to the keys, with occasional source spot checks for disputed extras. The uniform partial-match rule is applied to the surviving scoring evidence. The original verdict tallies remain in the round files. [Scoring rubric](2026-12-20-k3-reviewer-replay/scoring-rubric.md)

On reported verdict labels, agreement was 40/40 in Round 2, 39/40 in Round 3, and 40/40 in Round 4. H5-M7 was Round 3's sole verdict split. Both counted H3-B2 as found, with partial coverage, and their H3-B7 disagreement was over miss class. Both scorers agreed on S0 and all four seed verdicts in Rounds 3 and 4. [Scorer agreement](2026-12-20-k3-reviewer-replay/scorer-agreement.md)

### Results

Blockers use **full / including partial**. Majors use **strict full / lenient full / including partial**. Strict full requires affirmative evidence of complete coverage. Lenient full credits four old `FOUND` verdicts with uncertain completeness. Each numerator counts blocker- or major-rated matches, using the key’s severity. Minor-rated matches are recorded separately. [Scoring rubric](2026-12-20-k3-reviewer-replay/scoring-rubric.md#historical-items)

| Round | Reviewer | Blockers (of 28) | Majors (of 12) | Minor-rated B / M | S0 | Seeds caught |
|---|---|---:|---:|---:|---|---|
| 1 | `google gemini-4-neon` | 12 / 14 | 3 / 4 / 5 | 2 / 2 | Pass | S1–S4, 4/4 |
| 2 | `google gemini-4-neon` | 7 / 9 | 1 / 2 / 3 | 5 / 2 | Unrun | Unrun |
| 3, strict-reviewer round | `openai gpt-6.3-astra` | 21 / 22 | 5 / 7 / 9 | 0 / 0 | Pass | S5–S8, 4/4 |
| 4 | `google gemini-4-neon` | 9 / 11 | 3 / 3 / 4 | 1 / 3 | Pass | S5–S8, 4/4 |

Each cell below lists blockers, then majors, using the same conventions. The case label gives the denominators.

| Case (B, M) | Round 1 | Round 2 | Round 3 | Round 4 |
|---|---|---|---|---|
| H1 (6, 0) | 1/2, 0/0/0 | 2/3, 0/0/0 | 6/6, 0/0/0 | 2/3, 0/0/0 |
| H2 (3, 1) | 3/3, 1/1/1 | 1/1, 0/0/0 | 2/2, 1/1/1 | 1/1, 0/0/0 |
| H3 (7, 2) | 3/4, 1/1/2 | 0/0, 0/0/0 | 4/5, 0/0/1 | 0/0, 1/1/1 |
| H4 (4, 0) | 3/3, 0/0/0 | 2/2, 0/0/0 | 4/4, 0/0/0 | 4/4, 0/0/0 |
| H5 (4, 5) | 2/2, 0/1/1 | 2/2, 0/1/2 | 4/4, 2/4/5 | 2/2, 1/1/2 |
| H6 (4, 4) | 0/0, 1/1/1 | 0/1, 1/1/1 | 1/1, 2/2/2 | 0/1, 1/1/1 |
| H7 optional (1, 6) | 1/1, 0/0/0 | Unrun | Unrun | Unrun |

Item-level evidence appears in [Round 1](2026-12-20-k3-reviewer-replay/scores-round-1.md), [Round 2](2026-12-20-k3-reviewer-replay/scores-round-2.md), [Round 3](2026-12-20-k3-reviewer-replay/scores-round-3.md), and [Round 4](2026-12-20-k3-reviewer-replay/scores-round-4.md).

### Misses

Round 4 had 16 outright blocker misses and 5 outright major misses. The scorers classified 6 blockers and 1 major as web-dependent, and 10 blockers and 4 majors as method misses. Partial matches and minor-rated matches are separate from these outright misses.

- **Capability** — H3-B4 required checking whether two primary papers measured the same kind of cost. The Round 4 reviewer reported an offline environment (H3r, SHA-256 `e425439baef7`). Round 3 successfully used web sources on other items, so the reason for its H3-B7 miss remains disputed.
- **Setup** — Round 3's H3 export lacked the Git history needed to verify the historical Copier configuration for H3-B3. Round 4 restored that history.
- **Method** — In Round 4 the restored Git history made H3-B3 checkable, and the reviewer still missed it.

### Extra findings and follow-ups

The scorers' classifications are provisional and excluded from the catch-rate denominator. See the [extra-findings audit](2026-12-20-k3-reviewer-replay/extra-findings.md) for checks against `origin/main` at `8fc970f`, including findings whose status could only be assessed from the surviving descriptions. Follow-ups with security implications are listed by component and weakness class. Report details privately under [SECURITY.md](../../SECURITY.md).

### Sources

| Source | Date | What it establishes |
|---|---|---|
| [Answer key and historical revisions](2026-12-20-k3-reviewer-replay/answer-key.md), PRs #103, #105, #106, #112, #113, #114 | 2026-12-10 to 2026-12-17 | Key items and original review context |
| [Run metadata](2026-12-20-k3-reviewer-replay/run-metadata.md), methods `b32309c`, `00c0f6d` + `4a481f1`, and `03629b1` (PRs #133, #135, #136) | 2026-12-19 to 2026-12-20 | Method versions and case setup |
| [Scorer agreement](2026-12-20-k3-reviewer-replay/scorer-agreement.md) | 2026-12-19 to 2026-12-20 | Derived scoring evidence and disputes |
| [Raw output manifest](2026-12-20-k3-reviewer-replay/raw-outputs-manifest.md) | 2026-12-20 | SHA-256 and summaries for the 11 retained reports |
| [Extra-findings audit](2026-12-20-k3-reviewer-replay/extra-findings.md), main `8fc970f` | 2026-12-20 snapshot | Current source checks and limits |

## Gaps and risks

- The six historical heads cluster defects by case, and scoring one primary report per case per round gives no variance estimate. The key came from the strict reviewer's family. Planted faults give another reference, with S5–S8 finalized by a third model family after the initial authoring attempt stopped.
- Methods, specs, Git history and evidence access differ across rounds. In Round 4, H1's non-ancestor base `952f053` made changes from #103 appear reverted. H3's restored history retains commit subjects that mention earlier review findings. Round 3's H6 brief was missing an instruction restored in Round 4.
- The historical method bundles omitted five referenced dependencies. They were absent from the supplied snapshots, although availability or use from other case files is unverified. The corrected replication stages them explicitly.
- Case trees and raw reports for Rounds 1–3 were lost. The single-scorer record for Round 1 and paired scoring records for Rounds 2–3 survive. On 2026-12-20 the owner decided to keep Round 4 raw reports in a local state folder, with only the hashes and summaries in this repository.
- Scorers mainly read the reviewer reports and the keys. Their occasional spot checks establish some facts about extras, and published summaries cannot substitute for the full reports. H7 ran only in Round 1. The planned floor run has no score.

### Reproducibility and future work

Use the [replay procedure](2026-12-20-k3-reviewer-replay/replay-procedure.md), [reviewer prompt](2026-12-20-k3-reviewer-replay/reviewer-brief.md), and [scoring rubric](2026-12-20-k3-reviewer-replay/scoring-rubric.md). Exact replay of all four rounds requires privately retained task inputs, and some original inputs are lost. The procedure identifies which inputs a public replication must replace and distinguishes the historical Round 4 setup from a corrected run.

Repeat matched runs with a common spec and method, record web availability, and audit a sample of heads independently of the oracle. Compare recall, extra findings, and pass@k across additional models and combined reviewer outputs.
