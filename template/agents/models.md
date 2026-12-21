---
title: Model mapping
type: reference
status: active
summary: The default model, effort and start method for each agent slot, described by capability, for the advisor skills and the agents they spawn.
owner_role: advisor
---
# Model mapping

The Model column describes the capability required for each unassigned slot. Effort is a separate setting for running the chosen model. For model assignments, use the owner's personal `~/.agents/models.md` if it exists, otherwise this file, otherwise judge by the capability tiers in `skills/advisor-partner/references/models.md`. Fill in model assignments here or copy the table to `~/.agents/models.md` for use across projects. For reviewers, follow [Reviewer strength](#reviewer-strength). If another slot's model falls below its minimum capability, use a stronger model. In your own advisor session, follow the soft check in `skills/advisor-partner/references/models.md`.

| Slot | Model | Effort | How to start |
|---|---|---|---|
| advisor-associate | At least medium-high | medium-high | A session of your agent tool that you start |
| advisor-partner | Strongest generally available model, at least high | high | A session of your agent tool that you start |
| second-opinion | A model at least high | high | A fresh session that runs the second-opinion skill |
| orchestrator | A strong planning model, at least medium-high | high | A subagent or separate session of your agent tool |
| orchestrator (dispatch) | A model following a confirmed plan under permitted dispatch operations only, at least medium | medium | A subagent or separate session of your agent tool |
| builder | A capable coding model, at least medium | high | A subagent or separate session of your agent tool |
| reviewer | See Reviewer strength | See Reviewer strength | A fresh reviewer session |
| strict-reviewer | Undeclared | See Reviewer strength for the effort required when using the builder's model at Tier 2 | Use for Tier 2 reviews |

## Reviewer strength

Tier 1 defaults to a reviewer model at least as strong as the builder's and at least at the `medium` floor. Tier 1 and Tier 2 reviewers use a fresh session (a new session with no memory of the build).

The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md`. The personal mapping can supply model assignments but cannot declare or override that class. For reviewer strength and recorded user choices at both tiers, including the Tier 2 no-class fallback and same-model conditions, see `orchestrate-work/references/review-tiers.md` on the trusted default branch or in the `orchestrate-work` sibling skill of a trusted installation.

In the committed table, set the strict-reviewer row to the models the owner declares. Leave the row undeclared until the owner makes that choice.
