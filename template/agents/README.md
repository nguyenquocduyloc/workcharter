---
title: Agents
type: meta
status: active
summary: The tool-neutral agent harness (roles, protocols and skills) and the dispatch table that routes work items to roles.
owner_role: advisor
---
# agents/

| Folder | What it is |
|---|---|
| `roles/` | Role charters (`ROLE.md`) |
| `protocols/` | Lifecycle, escalation, review and parallel work |
| `skills/` | Open Agent Skills, one `SKILL.md` per skill |
| `adapters/` | Config for generating Claude Code files from the above |
| `ROSTER.md` | Generated table of roles, the skills each uses and what each owns |
| `models.md` | The default model, effort and start method for each agent slot, by capability. A personal `~/.agents/models.md` overrides it |
| `sensitive-paths.txt` | Paths whose change needs Tier 2 review; read by `tools/review_tier.py` |

## Roles and sessions

Chain of command: owner, advisor, orchestrator, then builder and reviewer. The owner confirms the work. The charters assign the duties and the merge policy governs merges.

The session holding an item follows its role charter. Use an isolated session when needed. Above Tier 0, review uses a fresh session (a new session with no memory of the build). Model and evidence requirements are in `skills/orchestrate-work/references/review-tiers.md`.

## Dispatch table

The orchestrator routes items on `work/ACTIVE.md` by status. `tools/transition.py` sets the default owner below. Override it with `--owner`.

| Status | Meaning | Default next owner |
|---|---|---|
| `todo` | Waiting to be built | orchestrator |
| `doing` | Builder writes permitted item-specific docs on the branch and records `Docs to update:`. | builder |
| `review` | Orchestrator lands its edits (including `CHANGELOG.md`) before pinning the head. Reviewer verifies `Docs to update:`, docs, and changelog on the pinned head. | reviewer |
| `done` | Reviewed and accepted, or merged with a fault that the user accepted (`protocols/lifecycle.md`) | orchestrator |
| `canceled` | Dropped | orchestrator |
| `blocked` | Waiting on something | orchestrator |

Idle for 14 days is a `check.py` note, not a status. See `protocols/lifecycle.md` for moves, the machine record and docs before review. See the role charters for each role's steps.

## Working with non-Claude agents

Read `adapters/README.md` to start a session, enable an adapter or add support for a tool.
