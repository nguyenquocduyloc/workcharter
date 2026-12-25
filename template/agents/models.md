---
title: Model mapping
type: reference
status: active
summary: The default model, effort and start method for each agent slot, described by capability, for the advisor skills and the agents they spawn.
owner_role: advisor
---
# Model mapping

The Model column describes the capability required for each unassigned slot. Effort is a separate setting for running the chosen model. For model assignments, use the owner's personal `~/.agents/models.md` if it exists, otherwise this file, otherwise judge by the capability tiers in `skills/advisor-partner/references/models.md`. Fill in model assignments here or copy the table to `~/.agents/models.md` for use across projects. For reviewers, see [Reviewer](#reviewer). If another slot's model falls below its minimum capability, use a stronger model. In your own advisor session, follow the soft check in `skills/advisor-partner/references/models.md`.

| Slot | Model | Effort | How to start |
|---|---|---|---|
| advisor-associate | At least medium-high | medium | A session of your agent tool that you start |
| advisor-partner | Strongest generally available model, at least high | high | A session of your agent tool that you start |
| second-opinion | A model at least high | high | A fresh session that runs the second-opinion skill |
| orchestrator | A strong planning model, at least medium-high | high | A subagent or separate session of your agent tool |
| orchestrator (dispatch) | A model following a confirmed plan under permitted dispatch operations only, at least medium | medium | A subagent or separate session of your agent tool |
| builder | A capable coding model, at least medium | high | A subagent or separate session of your agent tool |
| reviewer | Tier 2: the strongest available. Tier 1: at least as strong as the builder | high | A fresh session of your agent tool |

## Reviewer

Put the model you want for reviews into the `reviewer` row. A review is a fresh session that did not build the change. [Which model reviews](components/review-tiers.md#which-model-reviews) says what to do when that model is not available.
