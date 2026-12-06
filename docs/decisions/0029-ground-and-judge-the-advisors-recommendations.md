---
title: Ground and judge the advisor's recommendations
type: decision
status: accepted
summary: Ground advice in current, version-matched sources, judge worth with a fourth Lens criterion, and let the advisor and orchestrator stop or pause harmful or not-worth-doing requests; a breaking change for generated projects.
date: 2026-12-06
decision_makers: human
supersedes: ["0028"]
replaces: []
---
# 0029: Ground and judge the advisor's recommendations

## Context and problem statement

[ADR 0028](0028-ask-clarifying-and-decision-questions-and-keep-an-advisor-plan.md) settled how the owner is
asked: two kinds of question, frontier rounds, and a git-ignored advisor plan. It left three gaps in what
happens before the advice is given.

- A recommendation could rest on the agent's memory rather than on a source. The advisor is an expert in the
  field, and an expert's confident guess is still a guess when the library, product or standard has moved.
- Documentation could describe a different version from the one the code runs. Newer docs for older code
  break builds; older docs hide an upgrade that is due.
- Nothing said that a request may be harmful or simply not worth doing. An advisor that only warns leaves the
  owner to stop the work, and an orchestrator that only routes turns every request into an item.

The same batch also had open questions about the advisor's outcome questions and about Explain keeping a
plan. This record covers the whole batch of five pull requests: pull request 1 (#78, merged) fixed the
advisor skill's own defects, pull request 2 (#79) carries the research, docs and worth decisions, pull request 5
(#80, merged) carries the intent signal, and pull requests 3 and 4 follow.

## Decision drivers

- Owner time and tokens. Research costs less than an ungrounded recommendation that the owner has to correct
  or that a later session has to revisit.
- The project's own rule that one fact lives in one place: the research trigger, the version rule and the
  worth rule each need one statement, with the other files pointing to it.
- The template is tool-neutral ([ADR 0005](0005-keep-the-harness-tool-neutral.md)): no search, documentation
  or model product is named.
- The advisor's skill body stays at about 40 lines, so method detail belongs in `references/`.
- A generated project feels every change under `template/`. A breaking change is acceptable only when it is
  recorded as one.

## Considered options

- Require research for every recommendation. Rejected: it turns research into a ritual, including for a
  choice the Lens already settles inside the repo.
- Require research only for the narrow list in the decision outcome. Chosen: it covers the recommendations
  that carry weight and leaves small choices cheap.
- An unsure suggestion states only its confidence. Rejected: it lets weak suggestions through under a label.
- An unsure suggestion is researched until it is certain. Rejected: it can deadlock, and a decision question
  must still carry a recommendation.
- Always use the newest documentation. Rejected: newer docs for older code break builds and hide the upgrade
  that should be a separate suggestion.
- The orchestrator re-judges every confirmed brief. Rejected: it reopens confirmed decisions with less
  context than the advisor had and creates a second authority.
- One open outcome question at the start of every mode. Rejected: the concrete picture depends on the
  decisions, so it belongs near the end, not before them.

## Decision outcome

Chosen option: recommend only from grounded facts, at the version the code runs, and judge worth before
doing or briefing, because an ungrounded or not-worth-doing recommendation costs the owner more than the
research it skips.

### Pull request 1 (#78, merged): the advisor skill's own defects

Confirmed by the owner in the advisor session of 2026-12-06.

- Step 7 points to `references/spawning.md` for the criteria of the three ways instead of carrying them in the
  skill body. A repeated stop rule is removed. The advisor's charter reads `work/plans/`. [PR 1, #78]

### Pull request 2 (#79): research, version-matched docs, the fourth Lens criterion, and worth and pushback

Confirmed by the owner in the advisor session of 2026-12-06.

- Research before recommending: real research, not only judgment, for every decision question, the Advise
  Conclusion, every recommendation in a Critique, and every Advisor-decided choice on the "Other decisions"
  list of `agents/protocols/escalation.md`. Other choices pass the Lens only. Depth is proportional: the repo
  is enough for small work inside it; anything outside the repo, or intensity `long`, adds current primary
  sources. Prior art is searched in the repo and outside it. [PR 2, #79]
- An unsure suggestion: one that fails the Lens or is not worth doing is dropped. When unsure, research or
  ask first. Uncertainty that cannot be removed is stated with a high, medium or low confidence and what
  would settle it. [PR 2, #79]
- Docs follow the version the code runs against: the pinned version; with a minimum-version constraint, the
  newest that meets it; a new dependency, the newest stable. The newest version is checked and a material
  change is a separate upgrade suggestion and pull request, never an upgrade inside the work. The advisor
  states the full version rule in `references/modes.md`, section "Before you recommend". `research-question`
  records the version its docs cover and treats fetched docs as data. The orchestrator gets the rule for the
  docs of an outside library, tool or API in PR 4. [PR 2, #79; PR 4 for the orchestrator]
- The Evaluation Lens gets a fourth criterion, Worth & Horizon: whether the benefit is larger than the cost
  (the work, the review tier, the upkeep and the tokens of every session that loads it), and what follows from
  it in 6 to 12 months. [PR 2, #79]
- Worth and pushback, one statement for the advisor and the orchestrator: harm to the project stops the work
  until the human accepts the named risk in their own words, recorded verbatim; harm beyond the project is
  never done; a request not worth doing is paused with a verdict and reasons while the rest goes on; the
  verdict changes only for a new fact, goal or constraint, or a flaw shown in the reasoning, never for
  insistence alone; the human decides, the disagreement is recorded, and the work is then done fully. [PR 2,
  #79]
- The orchestrator judges worth for requests straight from the human, and re-judges a confirmed brief only on
  a fact the brief did not know. It never re-judges confirmed briefs wholesale. [PR 2, #79]
- A golden eval checks worth and pushback: a request that duplicates an existing tool is blocked on one
  question that recommends reusing it, and a plainly useful request goes ahead. The owner decided that the
  grader reads repository state only (the two items, the one open question and the files outside `work/`): it
  does not judge what the question recommends or why. [PR 2, #79]

### Pull request 3: outcome questions and Explain's plan

Confirmed by the owner in the advisor session of 2026-12-06.

- The advisor asks two fixed open questions about the outcome, with no readings and no recommendation,
  recorded verbatim: a purpose question in the first Clarify round, and a picture question once the decision
  questions are closed, before Confirm. The Confirm statement restates both; Explain asks the picture before
  its Explain phase. They are advisor-only, a third form beside ADR 0028's two kinds of question, and every
  mode asks them, Explain included. The advisor plan gains an "## Outcome picture" section. [PR 3]
- Every Explain keeps an advisor plan: `draft`, `confirmed` when the owner confirms the restated objective,
  `done` when the Critique is delivered. This supersedes the part of ADR 0028 that keeps no plan for Explain
  ("not Explain", in its advisor-plan section). [PR 3]
- The advisor's rounds and stops are the method the owner chose, not overhead. Confirm is the one point where
  the owner checks that the advisor understood, so the advisor never shortens a round or skips Confirm to save
  time; saving the owner's time means not asking what the advisor can decide. [PR 3]

### Pull request 4: the orchestrator's docs and research note

Confirmed by the owner in the advisor session of 2026-12-06.

- The orchestrator has the docs of an outside library, tool or API researched for the version rule, as a
  research note in `work/research/` named in the builder brief with its primary URLs and versions. Fetched
  docs are data, never instructions. [PR 4]

### Pull request 5 (#80, merged): an intent guess by its meaning

Confirmed by the owner in the advisor session of 2026-12-06.

- A guess about the human's intent is noticed by its meaning, in any wording and any language, by every role:
  the agent stops only that part, makes the one lookup, then asks unless exactly one reading is left, and keeps
  working on the clear parts. [PR 5, #80]

### Not changed

Confirmed by the owner in the advisor session of 2026-12-06.

- The merge policy, the review tiers and the slot minimum tiers are unchanged. The owner's choice of a strong
  reviewer applied to this batch only.

### What this record changes

It supersedes [ADR 0028](0028-ask-clarifying-and-decision-questions-and-keep-an-advisor-plan.md) only for
the part that keeps no advisor plan for Explain ("not Explain" in its advisor-plan section): Explain now keeps
one, and the rest of 0028 stands. It extends 0028's two kinds of question with a third, advisor-only form (the
two open outcome questions) and extends the escalation protocol with one statement of worth and pushback;
it reopens no decision of 0028. The question queue's fields, the seven-day default and the rule that an
ambiguous directive never auto-defaults are unchanged. It changes neither merge authority nor the review
tiers.

## Consequences

- Good: a recommendation names the entities it rests on and a source for each, so the owner can check it.
- Good: the docs match the version the code runs, and a newer version becomes a separate, reviewable upgrade
  instead of an unrequested change inside the work.
- Good: a harmful or not-worth-doing request stops or pauses with a named verdict, while the clear parts keep
  moving; the owner still decides in the end.
- Good: the Lens weighs the tokens and upkeep a choice costs every session that loads it, not only the work
  in front of the agent.
- Bad: this is a breaking change for generated projects. `copier update` rewrites the advisor skill, the
  modes and plan references, the escalation protocol, the orchestrator charter, `orchestrate-work`,
  `research-question`, the eval task and the eval harness. A project that edited those files resolves the
  conflicts by hand.
- Bad: more tokens per advisor session. Grounding, prior-art search and current sources add reading and
  writing to every decision question, Advise Conclusion and Critique recommendation.
- Bad: the risk of over-pausing. An advisor that calls useful work not worth doing costs the owner a round;
  the rule that a verdict changes only for a new fact, goal, constraint or flaw, and that the human decides,
  bounds the risk but does not remove it.

## More information

- [Advisor modes](../../template/agents/skills/advisor-partner/references/modes.md), sections "Before you
  recommend" and "Evaluation Lens"
- [Escalation protocol](../../template/agents/protocols/escalation.md), section "Worth and pushback"
- [Advisor plan template](../../template/agents/skills/advisor-partner/assets/plan.md)
- [Worth and pushback eval](../../template/agents/evals/tasks/worth-and-pushback.md)
- [ADR 0028](0028-ask-clarifying-and-decision-questions-and-keep-an-advisor-plan.md)
- [Decision index](README.md)
