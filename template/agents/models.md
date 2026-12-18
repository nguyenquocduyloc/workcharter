---
title: Model mapping
type: reference
status: active
summary: The default model, effort and start method for each agent slot, described by capability, for the `advisor-partner` skill and the agents it spawns.
owner_role: advisor
---
# Model mapping

Which model each agent slot uses. Lookup order: the owner's personal `~/.agents/models.md` if it exists, otherwise this file, otherwise judge by the model tiers in `skills/advisor-partner/references/models.md`, which also gives each slot's minimum tier. This default names no model: replace the Model column with real names here, or copy this table to `~/.agents/models.md` to change models in every project. When you start an agent whose model is below its slot's minimum tier, use a stronger one and say so in the report; in your own advisor session, follow the soft check in `skills/advisor-partner/references/models.md`.

| Slot | Model | Effort | How to start |
|---|---|---|---|
| advisor | Your vendor's strongest generally available model, at least high | high | A session of your agent tool that you start |
| second-opinion | A model from a different vendor than the advisor's, at least high; with no other vendor, a different model from the advisor's vendor | high | A fresh session that runs the second-opinion skill |
| orchestrator | A strong planning model from your vendor, at least medium-high | high | A subagent or separate session of your agent tool |
| orchestrator (dispatch) | A model following a confirmed plan under permitted dispatch operations only, at least medium | medium | A subagent or separate session of your agent tool |
| builder | A capable coding model from your vendor, at least medium | high | A subagent or separate session of your agent tool |
| reviewer | See the review tier requirements below | high | A subagent or separate session of your agent tool, never the builder's session |

Tier 1 reviewers may use any model at the `medium` floor or above in a fresh session (a new session with no memory of the build). Tier 2 reviewers use the strongest review model available and at least as strong as the builder's. They review in a fresh session (a new session with no memory of the build). A different vendor is optional.

A second opinion uses a different vendor than the main advisor when available; otherwise it uses the same vendor and a different model, and the report says which.
