---
title: "Case-breakdown method: evidence and design choices"
type: research
status: active
date: 2026-12-17
summary: Repository failure evidence, prior art, and independent review synthesis behind the advisor case-breakdown skill (core checks, five triggered packs, triage-first table, split gate, and measurement).
---
# Research: Case-breakdown method: evidence and design choices

Date: 2026-12-17. Sanitized synthesis of repository pull-request failure history, primary prior art across testing, safety, and policy consistency, and four independent design reviews. Unverified claims and extrapolations from non-agent settings are marked explicitly.

## Question

Why does the repository need a structured pre-Confirm `case-breakdown` method, what do standards and empirical studies support for enumerating cases without checklist bloat, and how did the design reviews settle the chosen structure?

## Answer

**Confidence: Medium-High** on the failure taxonomy from repository history and on the empirical prior art (scenario-based reading outperforms passive checklists; context-paired verification outperforms whole-document prompting; numeric LLM risk scoring performs poorly); **Medium** on net round reduction in practice, because no published controlled trial isolates a pre-Confirm Markdown skill in a multi-agent workflow (**unverified** until the repository pilot measures it).  
*What would change this:* Pilot results from upcoming pull requests showing whether pre-Confirm enumeration lowers fix rounds and unique major findings without costing more planning effort than it saves, or showing frequent selection misses on triggered packs.

### 1. Why the method exists

- **Cost of unlisted cases:** An earlier pull request in this repository required 28 builder fix rounds and 5 final-gate rounds (4 blocking) across 45 files (7,503 changed lines), versus 7 and 4 fix rounds on two smaller comparison pull requests (~443–473 changed lines).
- **Five recurring failure drivers:** Review churn came from cases nobody listed before building:
  1. **Missed design branches,** including silent narrowing of confirmed decisions during drafting and rework.
  2. **Cross-file rule drift,** where one rule was restated in multiple skills, protocols, or tests that came to disagree.
  3. **Retired terms left behind** across instructions, tests, and fixtures after a rule or concept changed.
  4. **Checker loopholes without a threat model,** causing repeated rework because an evaluation or validator lacked a stated boundary between honest and adversarial inputs.
  5. **Changes too large to review** as a single coherent decision, with late fix loops introducing roughly half of late-stage defects.
- **Limit of naive behavior tables:** Post-hoc case tables on that earlier pull request overlapped roughly one-fifth of early tester findings (~20 of 89) but 0 of 38 late-round findings, which were dominated by cross-file drift, leftover terms, contract ambiguities, and diff-size churn.

### 2. What prior art supports

- **Operational probes beat passive checklists:** Controlled inspection experiments found scenario- and perspective-based reading improved requirements defect detection by ~35%, whereas generic passive checklists did not beat ad-hoc reading (Porter, Votta & Basili 1995; Basili et al. 1996). Recent LLM threat-modeling evaluations show a blind 20-item generic checklist scored 0.91 lenient coverage with only 0.01 system-specific share (Vandakudari & Aggarwal 2026), while grounding generation in an explicit architecture and misuse model raised grounded precision from 0.36 to 0.81–0.84 and traceability from 0.00 to 0.80–1.00 (Iyer et al. 2026).
- **Bounded combinatorial and deviation techniques:** Empirical fault studies summarized by NIST show two-way (pairwise) combinations capture 70.3%–97% of faults (Kuhn, Wallace & Gallo 2004, via NIST SP 800-142). Equivalence partitioning, 2-/3-value boundary-value analysis, and decision tables (ISTQB CTFL v4.0.1), HAZOP deviation guide words (IEC 61882:2016), STPA unsafe control actions (Leveson & Thomas 2020), threat and privacy catalogs (Microsoft SDL; LINDDUN; OWASP), and pre-mortem hindsight (Klein 2007) provide structured probes across software and non-software work. Conversely, numeric risk scoring (FMEA RPN or ASIL) should not be delegated to LLMs: benchmarks show near-random concordance (RPN C-index 0.53, Nair et al. 2026; ASIL macro-F1 0.261, Wu et al. 2026), matching IEC 60812:2018's shift away from multiplicative RPN.
- **Cross-file drift, overcorrection, and change size:** Cross-file instruction conflicts occur in 28 of 128 sampled multi-tool agent repositories, with a 20.83% design-weighted population estimate (Patodiya 2026). Whole-document prompting drops below 14% precision on policy contradictions compared with F1 0.840–0.921 from context-paired comparison (Sami et al. 2026). Prompt-heavy verification can trigger false rejections from hallucinated constraints (`Added Requirement` 14.1%, `Misread Spec` 11.7%; Jin & Chen 2026), while multi-round LLM reviews suffer state misalignment and cross-round forgetting (Zheng et al. 2026). Diff-scoped checks cut noise sharply (Google mutation filtering reduced median surfaced mutants from 820 to 7 per change and raised useful ratio from 15% to 89%; Petrović et al. 2021), and smaller decomposed changes reduce false positives (di Biase et al. 2019; Google Small CLs).

### 3. Chosen design and how review disagreements resolved

- **Core checks plus five trigger-selected packs (`K-c`):** Every pass investigates five universal core areas—`fidelity` (decisions and unsupported additions), `outcome` (purpose failure even if rules hold), `people` (actors and worst plausible loss), `assumptions` (load-bearing premises), and `consistency` (cross-file copies plus deterministic retired-term search)—then sweeps observable triggers across five flat packs (`rules`, `trust`, `evidence`, `use`, `operations`), recording a mandatory disposition (`selected`, `examined, no material case`, or `not applicable — <absent trigger>`) and one cross-pack interaction check. This adapts NIST SP 800-53B §2.4 tailoring with justification while preserving a fixed area catalog.
- **Pack-selection disagreements:** One reviewer favored a grouped fixed list (`K-b`) before shifting to `K-c` for situational depth and non-software neutrality; flat 15–16-area scans (`K-a`) were rejected for scan fatigue. Multiple reviewers flagged that an initial "start with up to two packs" throttle would cause premature stopping, so the chosen skill forbids any pack cap and requires sweeping all five triggers up front. Two seam rules (`assumptions` vs `evidence`, `people` vs `trust`) prevent duplicate rows.
- **Triage-first eight-column case table (`T-c`):** Columns are ordered `ID | Area | Risk | Status | Case | Expected | Enforced | Check` with unpadded pipes and exact eight-cell rows (a design rule; GFM §4.10 pads or ignores unequal data rows and requires escaped literal pipes). Reviews rejected a 7-column variant omitting `Risk` (hides the high-risk dual rule+check requirement) and an embedded-cell 4-column variant (mixes control metadata into prose). Key adjustments from reviews: `CB-01` IDs replace `C01` (preventing `C10+` collisions with advisor question numbering); `Check` replaces `Test` for domain-neutral independent assurance (per the AQuA Book); `Advisor-decided` moved out of `Status` into the plan's own section; a 9th rationale column was dropped in favor of keyed notes for `ask-owner`, `coverage gap`, and `excluded`; and rows require a swap test plus source verification before marking `covered`.
- **Split exit gate and measurement:** Change size moved from a row-producing area to a Confirm exit gate (>30 real blocker/major rows forces a split; mode row ranges 6–12, 10–20, 15–30 serve as signals, not quotas). Accepted findings are classified into five buckets (`selection miss`, `investigation miss`, `verification miss`, `outside the checklist`, `changed scope`) alongside fix rounds, final-gate rounds, unique blocker/major findings (raw and per 100 changed lines), and total effort.
- **Deferred out of round 1:** Project-local packs (to avoid template-update merge conflicts and skill-installer overwrites before core validation), builder diff-pass wiring, and automated measurement scripts remain deferred to follow-up rounds.

## Evidence

| Claim or prior-art pillar | Primary source | Date / version | Notes |
|---|---|---|---|
| Scenario-based inspection beats passive checklists (~35%) | [Porter, Votta & Basili](http://www.cs.umd.edu/~basili/publications/technical/T92.pdf) | 1995 | Replicated requirements inspection experiment |
| Perspective-based reading (User, Designer, Tester) | [Basili et al.](http://www.cs.umd.edu/~basili/publications/technical/T114.pdf) | 1996 | Controlled experiments; ~75% defects found in prep |
| Blind generic STRIDE checklist vs specific threats (0.01 share) | [Vandakudari & Aggarwal](https://arxiv.org/abs/2612.23106) | Dec 2026 | Preprint; swap-discounted specificity (+0.43 to +0.68 vs checklist) on 20 pilot systems; 100-system component-template comparison |
| Architecture-grounded threat modeling lifts traceability to 0.80–1.00 | [Iyer et al.](https://arxiv.org/abs/2610.03820) | Oct 2026 | Preprint; single-shot STRIDE scored 0.00 traceability |
| Pairwise fault coverage (70.3%–97%) and combinatorial testing | [NIST SP 800-142](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-142.pdf) | Oct 2010 | Summarizes Kuhn, Wallace & Gallo (2004); direct preprint URL timed out |
| Assured LLM test filtering (TestGen-LLM, 73% acceptance) | [Alshahwan et al.](https://arxiv.org/abs/2402.09171) | Feb 2024 | Executable filter pipeline turns 4–5% hit rate into 73% acceptance |
| Black-box techniques (EP, BVA, decision tables, state) | [ISTQB CTFL](https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf) | v4.0.1, Sep 2024 | Public syllabus (ISO 29119-4 page returned HTTP 403) |
| FMEA/FMECA failure analysis and priority tailoring | [IEC 60812](https://webstore.iec.ch/en/publication/26359) | Ed. 3.0, Aug 2018 | Catalog entry; full licensed standard paywalled |
| HAZOP study nodes and deviation guide words | [IEC 61882](https://webstore.iec.ch/en/publication/24321) | Ed. 2.0, Mar 2016 | Catalog entry; full licensed standard paywalled |
| STPA control-loop model and four unsafe-control-action types | [Leveson & Thomas](https://psas.mit.edu/uploads/2020-JThomas-STPA-Introduction.pdf) | 2020 (Handbook 2018) | MIT PSAS handbook introduction |
| Project pre-mortem prospective hindsight | [Klein](https://hbr.org/2007/09/performing-a-project-premortem) | Sep 2007 | Harvard Business Review; cited 30% lift unverified here |
| LLM FMEA risk-scoring concordance near random (C-index 0.53) | [Nair et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13235337/) | Aug 2026 | Radiation-oncology FMEA study; 23.2% candidates rejected |
| LLM automotive HARA ASIL rating failure (macro-F1 0.261) | [Wu et al.](https://arxiv.org/abs/2609.20584) | Sep 2026 | Preprint; chain-of-thought raised missed severity |
| STRIDE threat categories | [Microsoft SDL](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) | Live 2026-12 | Official STRIDE category and trust-boundary guide |
| Empirical STRIDE recall (0.36) and effort | [Scandariato, Wuyts & Joosen](https://lirias.kuleuven.be/retrieve/245643) | Jun 2015 | 57-student study; precision 0.81, recall 0.36 |
| Privacy threat types (seven categories) | [LINDDUN](https://linddun.org/threat-types/) | Live 2026-12 | Interaction-based privacy threat catalog |
| Input validation and trust-boundary modeling | [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html) | Live 2026-12 | Threat-modeling cheat sheet |
| Cross-file instruction conflicts (28/128 sampled; 20.83% weighted est.) | [Patodiya](https://arxiv.org/abs/2612.00485) | Dec 2026 | Preprint (accepted ACM SAC 2027); 128-repo probability sample |
| Context-paired contradiction detection (F1 0.840–0.921 vs <14% prec.) | [Sami et al.](https://arxiv.org/abs/2611.36774) | Nov 2026 | Preprint; whole-doc prompting yielded 7–8x false positives |
| LLM verification overcorrection (`Added Requirement`, `Misread Spec`) | [Jin & Chen](https://arxiv.org/abs/2603.00539) | Mar 2026 | Preprint; 87.2% false rejections from four semantic errors |
| Multi-round PR review degradation across fix cycles | [Zheng et al.](https://arxiv.org/abs/2608.27442) | Aug 2026 | Preprint; 32.5% stale re-flags, 25.1% cross-round forgetting |
| Diff-scoped mutation filtering (820 to 7 mutants/CL, 89% useful) | [Petrović et al.](https://arxiv.org/pdf/2102.11378) | 2021 | Google industrial study across 776,740 changelists |
| Decomposed PRs reduce false positives | [di Biase et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC7924728/) | May 2019 | Controlled experiment ($n=28$) |
| Small-change code-review guidance | [Google Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html) | Live 2026-12 | Guidance on single-concern reviewable changes |
| AI code review closure time tax in industry | [Cihan et al.](https://arxiv.org/abs/2412.18531) | Dec 2024 | 4,335-PR study; motivates total-effort tracking |
| Risk-based control tailoring with documented justification | [NIST SP 800-53B](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53B.pdf) | Oct 2020 | §2.4 tailoring precedent for pack dispositions |
| Independent assurance vs verification and validation | [AQuA Book](https://www.gov.uk/guidance/the-aqua-book) | Live 2026-12 | Non-code independent check precedent |
| Intent ambiguity in agentic property-based testing | [Maaz et al.](https://arxiv.org/abs/2510.09907) | Oct 2025 | Preprint; 56.0% valid bugs, intent as top FP cause |
| GitHub Flavored Markdown table pipe parsing | [GFM Spec §4.10](https://github.github.com/gfm/) | Spec | Short rows pad empty cells; escaped pipes required |

## Gaps and risks

- **Unverified net savings:** No controlled evidence proves that a pre-Confirm Markdown skill reduces total review effort rather than shifting time into planning; pilot measurements across upcoming pull requests must test total effort and escaped defects alongside round counts.
- **Selection-miss risk on high-consequence packs:** Placing authority, privacy, boundaries, and irreversibility in triggered packs means a missed trigger (`selection miss`) skips relevant prompts; mitigated by universal `people` ("worst plausible loss") and `consistency` cores plus mandatory per-pack dispositions.
- **Checklist theater and citation errors:** Agents can produce generic swap-test rows or cite unverified files; mitigated by requiring source-text verification before marking `covered`, enforcing the swap test, and gating Confirm on `ask-owner` and split thresholds.
- **Deferred builder loop and local packs:** Deferring builder diff-pass wiring and project-local packs limits round-1 scope, leaving post-Confirm fix-loop drift to the follow-up round.
- **Standards full-text and single-context limits:** Full licensed IEC and ISO texts were not fetched (public catalog entries and the public ISTQB syllabus were used instead), and several 2026 LLM findings are preprints whose effect sizes may differ under this repository's models and tasks.
