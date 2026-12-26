---
title: Add a second-opinion skill and drop delegated mode
type: decision
status: superseded
summary: The advisor can ask a fresh, cross-vendor session for an independent second opinion judged through the Evaluation Lens, and delegated mode is removed; a breaking change for generated projects.
date: 2026-12-07
decision_makers: human
supersedes: []
superseded_by: ["0037"]
replaces: []
---
# 0030: Add a second-opinion skill and drop delegated mode

## Context and problem statement

[ADR 0020](0020-let-the-advisor-do-orchestrate-or-delegate.md) settled that the advisor runs confirmed work
one of three ways. Its `spawning.md` reference also carried a fourth path that no record had decided: delegated
mode, where a sub-advisor took an already-confirmed brief, made the batch's own design decisions and ran it.
That path blurred two things the owner keeps: the design decisions in a batch, and the single point where the
owner confirms the shared understanding. The orchestrator already coordinates a batch and escalates; a second
advisor in the middle adds a second authority without adding independence.

At the same time, a recommendation on a one-way or costly decision can benefit from an independent check. The
advisor's own conviction is not that check: a fresh session that grounds the options and judges them through
the Evaluation Lens, ideally with a model from a different vendor, adds a perspective the advisor cannot give
itself. No shipped skill offered it.

## Decision drivers

- Design decisions stay with the user and the advisor. A batch does not need its own advisor to run.
- Independence: a second opinion is worth more from a different vendor, and still useful from a different
  model of the same vendor when no other vendor is available.
- One fact lives in one place. The advisor's method stays in `advisor-partner`; the second opinion gets its
  own skill; the Evaluation Lens has one source and one byte-identical copy where portability requires it.
- A skill installed alone must work: it can link only inside its own folder, and it names outside files in
  backticks ([ADR 0009](0009-declare-skill-dependencies-for-standalone-installation.md)).
- The template is tool-neutral ([ADR 0005](0005-keep-the-harness-tool-neutral.md)). No skill under `template/`
  names a tool, a vendor or a model.
- The advisor's always-loaded set pays for every word in every session; the skill body stays near 30 lines
  and the method detail lives in the skill's `references/`.

## Considered options

- Keep delegated mode: a sub-advisor runs a confirmed batch with its own design decisions. Rejected: it adds
  a second authority between the advisor and the orchestrator, and the orchestrator already coordinates and
  escalates.
- Fold the second opinion into `advisor-partner`. Rejected: the advisor then judges its own conclusion, and
  the second opinion must run in a fresh session with its own instructions.
- A new `second-opinion` skill started by the main advisor. Chosen: it keeps the independence and the single
  owner-facing advisor separate.
- Copy only the four Lens criteria into the new skill. Rejected: two paraphrases drift; a byte-identical copy
  of the whole section with a test keeps them equal.
- Require a different vendor with no fallback. Rejected: a project with one vendor would lose the second
  opinion entirely; the fallback keeps it and makes the weaker basis visible in the report.

## Decision outcome

Chosen option: add a `second-opinion` skill that a fresh session runs for the main advisor, and remove
delegated mode, because the advisor's design authority and the owner's confirmation point stay intact while
the decision gains an independent check.

### The second-opinion skill

`agents/skills/second-opinion/SKILL.md` takes the question, the options, the relevant excerpt of the advisor
plan and the facts already verified. It grounds the options in the repository and, outside it, in current
primary sources; it checks prior art; it judges every option, with "do nothing" as the baseline, through
the Evaluation Lens; and it states the 6-to-12-month commitment and the cost of reversing each choice. It
returns a verdict per option (`✅` recommended, `❌` advise against, others unmarked), the Lens reasons, the
confidence (`high`, `medium` or `low`) and what would settle it, and anything the main advisor missed. A fact only the user knows
comes back as a question with advice for each branch; the main advisor asks the user only when the branches
lead to different recommendations. The skill never asks the user directly and never decides, builds, merges or
edits files. It carries no `metadata.invocation: user`, because the main advisor starts it.

### Delegated mode is removed

The `advisor-partner` skill loses its sub-advisor step and description clause, its `spawning.md` reference
loses the `## Delegated mode` section and the sub-advisor sentence in `## Briefs`, and the advisor charter no
longer says a sub-advisor asks its parent. A new `## Second opinion` section in `spawning.md` says when the
advisor asks for one and that the answer is advice it weighs, not a decision. The orchestrator already
coordinates a batch and escalates; design decisions stay with the user and the advisor.

### The vendor rule

A second opinion comes from a model of a different vendor than the main advisor when one is available.
Otherwise it comes from the same vendor and a different model, and the report says which. The
`second-opinion` slot has a minimum tier of `medium-high` in `agents/models.md` and in the advisor skill's
`references/models.md`, which replaces the `sub-advisor` slot.

### The Evaluation Lens copy

`agents/skills/second-opinion/references/lens.md` is a byte-identical copy of the `## Evaluation Lens`
section of `agents/skills/advisor-partner/references/modes.md`, from its heading through the last bullet.
The copy exists because a skill installed alone can link only inside its own folder. A test regenerates the
section from `modes.md` and compares the bytes, so an edit to one without the other fails.

### Tests

`tests/test_second_opinion.py` pins the skill's front matter, its body limit, its return format, the
untrusted-data and secret boundary, the Lens copy, the absence of delegated mode and the sub-advisor across
`template/agents/`, the slot in both model tables, the advisor charter's skill list, and this record's index
row.

### What this record changes

It records the removal of a path that no accepted record introduced and adds no decision on the three ways
of ADR 0020. It supersedes no record and replaces none. The review tiers, the merge policy and who may ask
the user are unchanged.

## Consequences

- Good: a costly or one-way decision gets an independent check grounded in sources and judged through the
  Lens, from a different vendor when one is available.
- Good: one advisor speaks to the user; the design decisions in a batch and the confirmation point stay
  where the owner put them.
- Good: the Lens has one source and one tested copy, so the advisor and the second opinion judge by the same
  criteria.
- Bad: this is a breaking change for generated projects. `copier update` rewrites the advisor skill,
  `references/spawning.md` and `references/models.md`, the advisor charter and `agents/models.md`, and adds the
  `second-opinion` skill folder. A project that edited those files resolves the conflicts by hand.
- Bad: a second opinion costs a separate session and its tokens when requested. Adapters that preload the
  advisor's listed skills also load this skill at advisor startup.
- Bad: the same-vendor fallback is weaker than a cross-vendor check; the report must say when it was used,
  and the user decides whether to wait for another vendor.

## More information

- [Second-opinion skill](../../../template/agents/skills/second-opinion/SKILL.md), its
  [Evaluation Lens copy](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/second-opinion/references/lens.md) and the
  [advisor modes](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/modes.md), section "Evaluation Lens"
- [Advisor spawning reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/spawning.md), section
  "Second opinion", and the [model slots](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/models.md)
- [ADR 0020](0020-let-the-advisor-do-orchestrate-or-delegate.md) for the three ways, and
  [ADR 0029](0029-ground-and-judge-the-advisors-recommendations.md) for grounding and the fourth Lens criterion
- [Decision index](../README.md)
