---
title: Work items
type: meta
status: active
summary: One file per piece of work, a note for the next session, created and changed with the tools or by hand.
owner_role: orchestrator
---
# work/items/

One file per piece of work, `<date>-<slug>.md`: its state, next step, who has it and the pull request at the top, then the goal and what "done" means.

Create one with `python3 tools/new_item.py <slug>`, change it with `python3 tools/transition.py`. When to create one and what the states mean: `agents/protocols/lifecycle.md`.

A folder with `brief.md` is an item from an earlier version. It is still listed and can still be changed and archived.
