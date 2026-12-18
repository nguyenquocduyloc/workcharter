---
title: Parallel work
type: how-to
status: active
summary: How several agents work at the same time without overwriting each other, using worktrees, ownership and locked tools.
owner_role: advisor
---
# Parallel work

Many agents at once is the normal case. Collisions are prevented by structure, not by hoping.

## Three mechanisms

1. **One writer per path.** Folder ownership (`owner_role` in folder READMEs), per-role `writes_files` and per-role `item_files` mean two roles never write the same file. The one exception is `memory/`, where any role adds a fact as its own file (one fact per file, so the writers never meet). If you need a change in a path you do not own, say so in the pull request description for the owner.
2. **One worktree per agent.** Each building agent works in its own `git worktree` on its own branch (`item/<item-id>`), created in a sibling folder outside the repository root:
   ```
   python3 tools/worktree.py create <item-id>
   ```
   Or create the item and its worktree in one step with `python3 tools/new_item.py <slug> --worktree`. The item is written inside the new worktree, so it stays off the main checkout until you commit and merge the item branch. Agents never share a working directory.

   Worktrees land beside the clone, so the owner should keep the project in a folder of its own, for example `projects/my-app/my-app`. If `worktree.py` warns that the clone's folder also holds other git repos, tell the owner; do not move the clone yourself.
3. **Locked shared tools.** Creating items, allocating ADR numbers, and editing the human queue go through `tools/`, which take a file lock under `work/.locks/` so two agents cannot allocate the same number or corrupt a file.

## Delivery shape and boundaries

- **Vertical pull requests in waves.** Default to vertical pull requests (code, tests, and docs together in one pull request), delivered in waves. Contracts (interfaces, schemas) and shared files (shared indexes, manifests, and serialized decision-record restatements) land in an earlier wave before work that depends on them; disjoint work may run beside them.
- **One integrating builder per multi-contributor pull request.** Several contributors inside one pull request are allowed only under one integrating builder who holds the work item (when tracked) and the pull request's branch. Each contributor works in its own worktree on its own contributor branch or returns a patch; only the integrating builder commits to the pull request's branch, only the integrating builder writes shared or overlapping files (contributors supply changes to them as patches), integrates the contributions, and runs the full self-check before handing off to review.
- **One author per normative rule across all files.** Each normative rule has one home, written by one author in one pull request so two builders never write competing versions of the same rule; other files point to that home instead of restating it, while path ownership still decides who commits each file.
- **Split by declared boundary; sequence overlaps.** Only work that depends on a contract or shared file waits for it to merge; disjoint work may run beside it (up to the maximum independent agents allowed by the user's declared quota limits in `agents/models.md` and `agents/skills/orchestrate-work/SKILL.md`). Never overlap edits on the same file and hope to resolve conflicts at merge: overlapping files are sequenced, and hard or blocked work runs sequentially.
- **Decision-record restatements and shared indexes.** Pull requests that restate decision records or edit the same shared index file never run at once: each starts after the previous one merges. Allocate record numbers only when each pull request is built, after checking open pull requests and existing records.

For the decomposition procedure, worked examples, and dispatch table, see `agents/skills/orchestrate-work/references/split-work.md`.

## What can run in parallel

- Vertical pull requests in the same wave whose file sets and normative rules do not overlap.
- Non-overlapping code, test, and doc contributions inside one pull request under one integrating builder.
- Research and planning for different items.
- Review of one pull request while another independent pull request is built, within declared quota limits (one strict reviewer at a time).

## What must not

- Two items or pull requests that edit the same files, unless sequenced: with work items, set the later one to `blocked` with `--next "wait for <item-id> to merge"`.
- Two contributors editing the same file inside one pull request: only the integrating builder writes shared or overlapping files, taking other contributors' changes as patches.
- Hard or blocked work run in parallel with dependent work, or speculative parallel edits resolved at merge.
- Anything touching generated files by hand. They are rebuilt from sources; run the sync tools after merging.
- Two agents editing `AGENTS.md` or `agents/` in parallel. Harness changes are serialized through the advisor and the human.

## Merging

- Merge as the project's merge policy allows (`AGENTS.md` rule 8): the `agent` gate or the owner's grant. Follow `agents/skills/merge-work/SKILL.md`: it checks that the item is `done`, audits the branch, syncs with main and runs the checks before it merges.
- After merging, regenerate: `python3 tools/sync_indexes.py && python3 tools/sync_agents.py`, then `python3 tools/check.py`. Generated files conflict often and are never merged by hand; regenerate them instead.
- Remove the sibling worktree when the item is `done` or `canceled`: `python3 tools/worktree.py remove <item-id>`. Under a `grant` or `grant-authority` run, keep it and list it in the run's report instead. The tool finds the worktree by its `item/<item-id>` branch, so it also works after `create --path`. It deletes the branch only when it is already merged; otherwise it prints the exact command to remove it after merging.
