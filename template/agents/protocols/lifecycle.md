---
title: Work items
type: reference
status: active
summary: When a piece of work gets an item, its three states, and what the next session finds in it.
owner_role: advisor
---
# Work items

An item is a note for the next session. Create one when the work outlives this session, passes through several agents, or the user wants it tracked. Everything else needs none. How to write one: `agents/skills/plan-work/SKILL.md`.

| State | Meaning |
|---|---|
| `todo` | Nobody works on it yet |
| `doing` | Somebody has it. Also while it waits for a review, an answer or a merge: the next step says for what |
| `done` | Finished, or dropped. A dropped item says "dropped, because ..." |

Any state can follow any other. Four lines at the top of the file say the rest: `status`, `next`, `who` (a person, a role or an agent, never a private session id) and `pull_request`.

`python3 tools/transition.py <id> doing --next "<what happens next>" --who <name> --pr <link>` changes them and refreshes `work/ACTIVE.md`. Only what you name changes. Editing the file by hand is just as good: `python3 tools/sync_indexes.py` then refreshes the board.

- **Next session:** read the item, then its pull request. Check old claims before you rely on them.
- **`done`** comes after the merge. Work without a merge is done when it is there and was checked. Say in the item what shows it, or link the pull request that does. A fault that the user accepted at the merge is named there too.
- **What must survive the item** goes to `memory/`, or into a decision record when there were real alternatives.
- **Clean up:** `python3 tools/archive_item.py <id>`, or `--sweep` for all old ones. `check.py` notes an item in `todo` or `doing` that was not updated for 14 days.
- **Items from an earlier version** (a folder with `brief.md`, other states) stay as they are. `python3 tools/check.py --verbose` names what to run for each.

## Docs to update

Before asking for review, the builder writes the docs the change needs on the same branch, within the ownership rules in `agents/protocols/parallel-work.md`, and states one line in the pull request description:

- `Docs to update: none, behavior unchanged.` when no behavior changed and no doc describes what you touched (for each changed path, `git grep -n -F "<path>" -- docs` finds nothing);
- otherwise `Docs to update: <the docs updated on this branch, and any CHANGELOG.md line>`.

The orchestrator lands the `CHANGELOG.md` line and the other edits it owns before the review head is pinned. The reviewer checks the line, the docs and the changelog against that diff. No tool reads the line, and nobody rewrites another role's line.
