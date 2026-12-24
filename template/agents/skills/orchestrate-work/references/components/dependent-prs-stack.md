# GitHub stack

Each pull request (a layer) targets the one below. If the project uses an integration branch, read "default branch" as that branch. Paths follow `gh api repos/{owner}/{repo}`.

1. Use it only when every branch is in the same repository (no forks) and the project already uses stacks or its merge gate supports them. Never where merges must go through the shipped `merge_guarded.py`: it cannot merge one.
2. Targeting alone makes a plain chain. Create the stack: `POST /stacks` with `pull_requests`, bottom first. Go on only when `GET /stacks/{number}` lists every layer in that order.
3. Merge the bottom layer alone: a merge takes every open layer below with it. The normal endpoint answers 403. Use `PUT /pulls/{number}/merge-async` with the reviewed head as `sha`, never with `bypass_rules`. Never go around a required gate.
4. Poll `GET /pulls/{number}/merge-async/{uuid}` while `status` is `pending`. `enqueued` is not merged: go on only when the bottom pull request has `merged: true` and the next layer targets the default branch.
5. Fetch (upper layers may have new heads), merge the default branch into that next layer and push. Run CI and the final review once: an earlier review does not count.
6. After any push to a lower layer, merge it upward through every layer above, or rebase if force-push is allowed. Until then upper layers look mergeable but fail to merge.
7. Closing the bottom layer blocks the rest: reopen it. If rejected, dissolve the stack (`POST /stacks/{number}/unstack`) and rebuild the layers above by rule 4 of the [plain chain](dependent-prs-chain.md).
8. Merge a layer and post its final review status only when it targets the default branch and its diff holds only its own change.

**Tried**, 2026-12-22, three layers: merge commit, squash, a push to the bottom, a closed bottom.

**Not tried:** `sha` (documented), rule 5's merge, rule 7's rebuild, squashing a merge-synced stack, rulesets, required checks, merge queues, forks, website buttons.
