---
title: Review method
type: decision
status: accepted
summary: Canonical lens catalog and trigger-gated method modules in case-breakdown, three ordered review passes in one session, evidence bar with refute-or-promote, explicit security pass, cold reader, and bounded builder self-review.
date: 2026-12-18
decision_makers: human
---
# 0047: Review method

## Context

Users working with a single model from one vendor cannot rely on cross-vendor diversity for strong reviews. Without a structured method and mechanical evidence, single-model reviews miss cross-file inconsistencies, report unverified or false-positive blockers, miss edge-case tests, and trigger unbounded builder fix churn on minor style issues. Earlier work in [ADR 0046](0046-advisor-method.md) added planning-time case tables and deferred builder self-review and the broader review method until the advisor and reviewer checks settled. This record settles that design for single-model and multi-model projects alike.

## Decision

- **Canonical lens catalog.** Extend `case-breakdown` (`template/agents/skills/case-breakdown/`) into the single canonical lens catalog used at planning time, builder self-review, and independent review, unifying the earlier case groups under `lens-*.md`.
  - `references/selection.md` is the self-sufficient trigger index for all five core areas (`fidelity`, `outcome` explicitly checking benefit and advantage, `people`, `assumptions`, `consistency`) and seven triggered lenses: `rules`, `tests` (oracles, fail-on-base, destructive tests, graders), `trust` (security and trust, pointing to `review-security`), `evidence` (provenance, claims, traceability), `use` (comprehension, unambiguous wording, sentence logic, accessibility, exclusion), `engineering` (structure, modularity, no duplication, ease of future change, and developer experience: easy to run, debug, and set up), and `operations` (dependencies, timing, performance, cost, latency, resource use, transitions, irreversibility, recovery).
  - Each lens file (`references/lens-<slug>.md`) holds four sections (`Plan-time cases`, `Builder self-check`, `Reviewer verification`, `Mechanical checks`), names the method modules it triggers, and targets at most 35 lines (splitting `engineering` and `maintainability` if a combined file exceeds that limit).
  - Keep `case-breakdown` listed only in the advisor charter's `skills:` list so single-role adapter preloading ([ADR 0033](0033-agent-harness.md)) stays intact while builders and reviewers load `selection.md` and triggered lenses directly by path.
- **Trigger-gated method modules.** Store 18 small, flat method modules (`references/method-<slug>.md`), each stating its trigger, a 5–10 line procedure, the evidence it produces, and its failure signal: `rule-consistency-audit`, `decision-table-bva`, `traceability-matrix`, `refute-or-promote`, `diff-base-vs-head`, `fault-injection-io`, `stride-trust-boundary`, `hazop-deviation`, `premortem-plan`, `property-based-testing`, `metamorphic-testing`, `pairwise` (optional, triggered by multi-option config or Copier question changes), `mutation`, `adversarial-inputs` (with a threat model first), `scenario-tracing`, `fail-on-base`, `trusted-branch-reading`, and `cold-reader`. Modules load only when a triggered lens or review step invokes them; `mutation` and `property-based-testing` never block a docs-only change or a project without a test suite.
- **Ordered review passes in one session.** One capable reviewer session runs `review-work` in three ordered passes rather than three separate sessions or parallel per-lens reviewers by default (parallel per-lens reviewers run only if the owner selects them at Confirm):
  1. **Pass 1 — Task slice and repo-wide consistency:** Run checks and tests locally, audit the task slice against the orchestrator's task coverage map when present (with a full plan-vs-all-PRs check on the final PR or closeout sweep), check repo-wide consistency, retired-term grep, ownership, and `Docs to update:`.
  2. **Pass 2 — PR logic and triggered lenses:** Verify acceptance criteria with runnable evidence and apply all triggered lenses and their methods (`fail-on-base`, `mutation`, `adversarial-inputs`, `scenario-tracing`, `decision-table-bva`, `fault-injection-io`, `diff-base-vs-head`).
  3. **Pass 3 — Claim tracing and case-table audit:** Trace factual claims, citations, file paths, symbols, and outputs back to primary sources, and compare independent lens selection against any recorded case-breakdown table.
- **Explicit security pass.** When the brief requires security review or the tier is 2 ([ADR 0043](0043-merge-gate-and-governance.md)), the reviewer runs `review-security` explicitly inside the same session alongside triggered `trust` methods (`stride-trust-boundary` and `adversarial-inputs`).
- **Evidence bar and `refute-or-promote`.** Before reporting any blocker or major finding, the reviewer applies `refute-or-promote`: verify exact head lines, confirm no existing guard already prevents the failure, and attach a concrete reproduction (input, failing mutation, or traced scenario) or a static proof when execution is unsafe. An unresolved credible safety or data-loss concern still holds approval rather than being downgraded.
- **Cold reader.** Once before review for rule, doc, or skill text changes, a fresh session with no brief and only the changed files paraphrases the rules into concrete decisions (`cold-reader` teach-back). Mismatches with the confirmed plan are findings.
- **Bounded builder self-review.** Before handing over for docs or review, the builder self-reviews using the triggered lenses' builder checks plus mandatory mechanical checks (tests, `fail-on-base`, rule mutation, retired-term grep, and rereading every sentence written). The builder fixes blockers and majors and stops when none remain, after at most 2 self-passes, reporting per lens with remaining minors listed (replacing unbounded self-review loops).
- **Template baseline and maintainer runbook.** The template ships one capable reviewer plus mechanical gates and the cold reader (no weak-reviewer cascade in the template). Full generated-project tree diffing stays in this repository's [maintainer runbook](../maintainers/runbook.md) rather than the shipped template.
- **Research grounding and local evidence.** External studies inform module selection and framing — including cross-model vs single-model review dynamics (Song et al., `arXiv:2610.01471`, 2026 preprint), marginal value of role-split personas over a single pass (Rajan, `arXiv:2511.16708`, 2025), fresh-context recall vs contamination (Farrag et al., `arXiv:2611.32668`, 2026 preprint), explicit security focus vs generic checklists (Braz et al., `arXiv:2202.04586`, 2022), mutation testing at scale (Petrovic et al., `arXiv:2102.11378`, 2021), adversarial refutation gates (Agarwal, `arXiv:2604.19049`, 2026 preprint), property-based testing scaffolding (Jing et al., `arXiv:2605.15229`, 2026 preprint), rule consistency checking (Xie et al., `arXiv:2610.01847`, 2026 preprint), and change-directed differential testing (Hu et al., `arXiv:2607.16024`, 2026 preprint). Local measurement on this repository's own benchmarks and seeded replays is the deciding evidence for loop caps, reviewer configuration, and module effectiveness.

## Considered and rejected

- Separate lens lists for planning, building, and reviewing: splits one contract across files and causes drift ([ADR 0032](0032-repository-shape-and-modularity.md)).
- A new standalone catalog skill: adds a second skill to maintain and increases startup context bytes.
- Three separate reviewer sessions or default per-lens parallel reviewers: multiplies token and subscription cost without commensurate information gain over one focused session with explicit lens framing.
- Unbounded builder self-review loops: induce unproductive minor-fix churn.
- Weak-reviewer cascade in the shipped template: adds orchestration complexity where one capable reviewer plus mechanical gates suffices.
- Generic checklists without triggers or evidence bars: yields noisy findings without verified reproductions.

## Consequences

- Single-vendor projects gain structured, evidence-backed review and bounded builder self-review without extra role slots or startup-budget growth.
- Reviewers pay a higher per-review execution cost when lenses trigger mechanical checks (such as base-commit failure checks and mutation checks), offset by triggering modules only when relevant and retracting unverified candidates via `refute-or-promote`.
- [ADR 0046](0046-advisor-method.md) remains untouched here and will be restated in a follow-up pull request to point to this record.

## Where it runs

- [Case-breakdown skill](../../template/agents/skills/case-breakdown/SKILL.md), [trigger index](../../template/agents/skills/case-breakdown/references/selection.md), [case table contract](../../template/agents/skills/case-breakdown/references/cases.md), and the `lens-*.md` and `method-*.md` references in that folder.
- [Review-work skill](../../template/agents/skills/review-work/SKILL.md) and [review-security skill](../../template/agents/skills/review-security/SKILL.md).
- [Builder charter](../../template/agents/roles/builder/ROLE.md), [builder brief template](../../template/agents/skills/orchestrate-work/assets/builder-brief.md), and [reviewer brief template](../../template/agents/skills/orchestrate-work/assets/reviewer-brief.md).
- Tests: [case breakdown](../../tests/test_case_breakdown.py), [builder self-review](../../tests/test_builder_self_review.py), [retired terms](../../tests/test_retired_terms.py), [review method](../../tests/test_review_method.py), [advisor method](../../tests/test_advisor_method.py), [root references](../../tests/test_root_references.py).
