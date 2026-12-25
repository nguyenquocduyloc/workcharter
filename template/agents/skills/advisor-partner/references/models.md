# Models by tier

Skills name a slot and its minimum model tier, never a model. Judge a tier by capability, not price or name.

## Tiers

Use the [shared capability definitions](components/advisor-model-capability.md).

## Slots and minimum tiers

| Slot | Minimum tier |
|---|---|
| advisor-partner, second-opinion | high |
| orchestrator | medium-high |
| orchestrator (dispatch), builder, Tier 1 reviewer | medium |

A reviewer is a fresh session that did not build the change: [which model reviews](components/review-tiers.md#which-model-reviews).

## Where the mapping lives

The mapping is one Markdown table (Slot, Model, Effort, How to start). Use the first that exists:

1. `~/.agents/models.md` (optional integration: model-mapping), the user's personal file, never committed; the user edits it to change models in every project.
2. The project's `agents/models.md` (optional integration: model-mapping), a committed default, read from the trusted default branch.
3. Neither: judge by the tier definitions above.

## Using it

- After the [opening lines](../SKILL.md#start), with your model named from your context, compare it with the model mapping. If it is not in the mapping, print one short warning.
- Below the advisor's minimum tier, ask whether to continue, and say in the question that quality may drop and which tier to use. Follow [plan storage](components/advisor-plan.md) to record the answer verbatim in the plan's `Answers` section via stdin. Cite its Q-id with the model risk in the plan's `Cases and evidence` section. Wait for the user's choice.
- Every agent, a reviewer too, starts as in [where agents start](components/advisor-recommendations.md#where-agents-start).
- For reviewers, [which model reviews](components/review-tiers.md#which-model-reviews) counts. The other slot rules here are for the other agents.
- When you start an agent, if its model is below the slot's minimum tier, use a stronger one and say so in your report. That holds only for a model you chose yourself: one the user picked or typed [changes only with their answer](questions.md#what-goes-first).
- If a slot has no row, judge by tier. An older advisor row can supply a model for the partner if it meets the floor.
- If your tool cannot start a model you chose yourself, use the closest that meets the minimum; if none does, stop and ask. If it cannot start one the user picked, ask again and use no other.
- Never choose an agent's model below its slot's minimum to save cost.
