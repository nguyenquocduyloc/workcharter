---
title: Model mapping
type: reference
status: active
summary: The default model, effort and start method for each agent slot, described by capability, for the `advisor-partner` skill and the agents it spawns.
owner_role: advisor
---
# Model mapping

Which model each agent slot uses. Lookup order: the owner's personal `~/.agents/models.md` if it exists, otherwise this file, otherwise judge by the model tiers in `skills/advisor-partner/references/models.md`, which also gives each slot's minimum tier. This default names no model: replace the Model column with real names here, or copy this table to `~/.agents/models.md` to change models in every project. For a model below the slot's minimum tier, apply the review rules below for reviewers and use a stronger model for other slots; in your own advisor session, follow the soft check in `skills/advisor-partner/references/models.md`.

| Slot | Model | Effort | How to start |
|---|---|---|---|
| advisor | Your vendor's strongest generally available model, at least high | high | A session of your agent tool that you start |
| second-opinion | A model from a different vendor than the advisor's, at least high; with no other vendor, a different model from the advisor's vendor | high | A fresh session that runs the second-opinion skill |
| orchestrator | A strong planning model from your vendor, at least medium-high | high | A subagent or separate session of your agent tool |
| orchestrator (dispatch) | A model following a confirmed plan under permitted dispatch operations only, at least medium | medium | A subagent or separate session of your agent tool |
| builder | A capable coding model from your vendor, at least medium | high | A subagent or separate session of your agent tool |
| reviewer | See the review tier requirements below | See the review tier requirements below | A fresh reviewer session |
| strict-reviewer | Undeclared | Highest available effort for same-model Tier 2 | Use for Tier 2 reviews |

Tier 1 uses a reviewer model at least as strong as the builder's and at least at the `medium` floor. Tier 1 and Tier 2 reviewers use a fresh session (a new session with no memory of the build).

The owner declares a strict-reviewer class in the project's model mapping. Tier 2 uses that class. If the project has no declared class, use its best available model and record reduced assurance. At Tier 2, prefer an eligible different model at least as strong as the builder's. If none is available, use the builder's model if eligible. Whenever the review uses the builder's model, use its highest available effort plus the cold reader and record reduced assurance. See `agents/skills/orchestrate-work/references/review-tiers.md` for the reviewer-strength rules and recorded user choices.

Set the strict-reviewer row to the models the project owner declares eligible. Leave the row undeclared until the owner makes that choice. The personal mapping can supply model assignments. Read the project's declaration for Tier 2 eligibility.

A second opinion uses a different vendor than the main advisor when available; otherwise it uses the same vendor and a different model, and the report says which.
