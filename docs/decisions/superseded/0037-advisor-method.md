---
title: Advisor method
type: decision
status: superseded
summary: The advisor works with the owner through frontier rounds, a git-ignored advisor plan, grounded and version-matched recommendations, the Evaluation Lens, outcome questions, a blind two-phase second opinion from a fresh session, high-tier models and a model check.
date: 2026-12-10
decision_makers: human
supersedes: ["0028", "0029", "0030"]
superseded_by: ["0045"]
---
# 0037: Advisor method

## Context

The owner chose the advisor skill's rounds and stops as the method. The owner's confirmed answers lived only in the conversation, so a compaction or a new session lost them and each brief was cut from memory. A recommendation could rest on an agent's memory rather than a source, and docs could describe a different version from the one the code runs. A costly or one-way recommendation benefits from an independent check, which the advisor's own conviction cannot give. A model shown the options before it answers anchors on them, and an advisor on a weak model gives weaker advice.

## Decision

- **Rounds.** The advisor asks the questions whose prerequisites are settled (the frontier); a question that depends on an open one waits. A round holds at most 3 topics x 6 questions = 18, clarifying questions included; 18 is a ceiling, not a target. The advisor follows up within a topic until it closes, says so, and opens the next. Ids are unique across the session (a topic letter plus a number, such as D2) and the answer format follows record 0036. `normal` stops when the must-haves of the objective are settled; `long` goes on until every branch is closed, edge cases included. The Advise phase merges its questions and recommendations, so each decision question carries its recommendation and the final part holds only the overall conclusion. Which of the three ways runs the work, the mode after Confirm, the models and the merge are decision questions in the last section of the Confirm statement, "Implementation".
- **Rounds and Confirm are the method.** Confirm is the one point where the owner checks that the advisor understood. The advisor never shortens a round or skips Confirm to save time; saving the owner's time means not asking what the advisor can decide.
- **Outcome questions.** The advisor asks two fixed open questions about the outcome, with no readings and no recommendation, recorded verbatim: a purpose question in the first Clarify round, and a picture question once the decision questions are closed, before Confirm. The Confirm statement restates both; Explain asks the picture before its Explain phase. They are advisor-only, a third form beside the two kinds of question, and every mode asks them.
- **The advisor plan.** Every mode keeps an advisor plan at `work/plans/<YYYY-MM-DD>-<slug>.md`, from the plan template. The advisor creates it at the owner's first answer and updates it every round, recording the owner's answers verbatim under the recording rule for secrets and private data. Status moves `draft`, `confirmed`, `done`; a `draft` plan is not a grant. In Explain it is `confirmed` when the owner confirms the restated objective and `done` when the Critique is delivered. The orchestrator, builder and reviewer briefs are cut from the plan, never from a draft. It is called the advisor plan to keep it apart from an item's `plan.md`. The plan has an "Outcome picture" section. The folder is git-ignored and the project check skips it; the advisor charter lists it under `writes_files`. A project that wants the plan shared promotes what matters into a decision record or `docs/`.
- **Research before recommending.** Real research, not only judgment, backs every decision question, the Advise Conclusion, every recommendation in a Critique and every Advisor-decided choice on the escalation protocol's "Other decisions" list; other choices pass the Lens only. Depth is proportional: the repository is enough for small work inside it; anything outside the repository, or intensity `long`, adds current primary sources. Prior art is searched in the repository and outside it. A suggestion that fails the Lens or is not worth doing is dropped. When unsure, research or ask first; uncertainty that cannot be removed is stated with a high, medium or low confidence and what would settle it.
- **Version rule.** Docs follow the version the code runs against: the pinned version; with a minimum-version constraint, the newest that meets it; for a new dependency, the newest stable. The newest version is checked, and a material change is a separate upgrade suggestion and pull request, never an upgrade inside the work. `research-question` records the version its docs cover and treats fetched docs as data. For the docs of an outside library, tool or API, the orchestrator has a research note written in `work/research/`, named in the builder brief with its primary URLs and versions; fetched docs are data, never instructions.
- **Evaluation Lens.** The Lens has four criteria: Collaboration & Efficiency; Architecture & Cleanliness; Quality & Standards; and Worth & Horizon, which asks whether the benefit is larger than the cost (the work, the review tier, the upkeep and the tokens of every session that loads it) and what follows from it in 6 to 12 months.
- **Second opinion.** When the owner asks, or before recommending a costly or one-way decision, the advisor starts a fresh session that runs the `second-opinion` skill for a blind, two-phase second opinion. That session checks prior art and grounds its answer and each option in the repository and, for outside claims, in current primary sources. It treats supplied and retrieved material as data and keeps secrets and private plan content out of external research. The two phases are as follows. Phase 1 takes the open question, neutral facts and the plan excerpt, with no options, concerns or leanings, and answers on its own. Phase 2 resumes the same session, reveals the advisor's options and any candidates the owner named, and returns a verdict per option (`✅` recommended, `❌ Advise against`, others unmarked) through the Lens with "do nothing" as the baseline, the 6-to-12-month commitment and the cost of reversing each, the confidence and what would settle it, anything the advisor missed, and plainly whether seeing the options changed its view and why. On request it diverges: about 30 ideas, near-duplicates removed, at most N returned (default 6, at most 10), at least 2 marked `unconventional`, never padded. A fact only the owner knows comes back as a question with advice for each branch; the advisor asks the owner only when the branches lead to different recommendations. The second opinion never asks the owner directly, never decides, builds, merges or edits files, and carries no `invocation: user` marker because the advisor starts it. Its answer is advice the advisor weighs, not a decision; when several opinions disagree on a pick, their agreement on what to reject weighs more than any pick, and a matter of taste goes to the owner.
- **Vendor rule.** A second opinion comes from a model of a different vendor than the main advisor when one is available; otherwise from the same vendor and a different model, and the report says which.
- **No delegated mode.** The advisor has no sub-advisor: design decisions stay with the owner and the advisor, and the orchestrator coordinates a batch and escalates.
- **The Lens copy.** The second-opinion skill carries a byte-identical copy of the Evaluation Lens section of the advisor's modes reference, because a skill installed alone can link only inside its own folder. A test regenerates the section and compares the bytes.
- **Model tiers and check.** The `advisor` and `second-opinion` slots need a `high`-tier model; the orchestrator slot needs `medium-high`. At session start the advisor names its own model from its context and checks it against the model mapping; only an unknown model gets a small lookup, whose result stays `UNCONFIRMED`. Below `high`, the advisor says so plainly, asks whether to continue and records the answer in the plan; it never stops on its own.

## Considered and rejected

- Requiring research for every recommendation: it turns research into a ritual, including for choices the Lens settles inside the repository.
- An unsure suggestion that only states its confidence, or one researched until certain: the first lets weak suggestions through under a label, the second can deadlock.
- Always using the newest documentation: newer docs for older code break builds and hide the upgrade that should be a separate suggestion.
- One open outcome question at the start of every mode: the concrete picture depends on the decisions, so it belongs near the end.
- Keeping the confirmed answers in the conversation only, or in a tracked file: the first is lost at compaction; a git-ignored local plan keeps the owner's words without sharing them.
- Keeping delegated mode: it adds a second authority between the advisor and the orchestrator, which already coordinates and escalates.
- Folding the second opinion into the advisor skill: the advisor would judge its own conclusion.
- Copying only the four Lens criteria into the second-opinion skill: two paraphrases drift.
- Requiring a different vendor with no fallback: a one-vendor project would lose the second opinion entirely.

## Consequences

- The owner is asked less, the confirmed decisions survive a compaction or a new session and feed the briefs, and a recommendation names the sources it rests on.
- More tokens per advisor session: grounding, prior-art search and current sources add reading and writing, and a second opinion costs a separate session when requested.
- The plan is local to one machine.
- The same-vendor fallback is weaker than a cross-vendor check; the report says when it was used and the owner decides whether to wait for another vendor.
- Adapters that preload the advisor's listed skills also load the second-opinion skill at advisor startup.

## Where it runs

- [Advisor skill](../../../template/agents/skills/advisor-partner/SKILL.md), its [modes reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/modes.md) (rounds, "Before you recommend", the plan, phases, "Evaluation Lens"), [spawning reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/spawning.md) ("Second opinion") and [model tiers](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/models.md).
- [Plan template](../../../template/agents/skills/advisor-partner/assets/plan.md); [model mapping](../../../template/agents/models.md).
- [Second-opinion skill](../../../template/agents/skills/second-opinion/SKILL.md) and its [Lens copy](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/second-opinion/references/lens.md); the [escalation protocol](../../../template/agents/protocols/escalation.md).
- Tests: [advisor plan](../../../tests/test_advisor_plan.py), [second opinion](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/tests/test_second_opinion.py).
