# GitHub stack

Each pull request (a layer) targets the one below. If the project uses an integration branch, read "default branch" as that branch.

1. Use it only when every branch is in the same repository (no forks) and the project already uses stacks or its merge gate supports them. Never where merges must go through the shipped `merge_guarded.py`: it cannot merge one.
2. The normal merge endpoint answers 403. Use `PUT /repos/{owner}/{repo}/pulls/{number}/merge-async` with the reviewed head as `sha`, never with `bypass_rules`, and poll its result. Never go around a required gate.
3. Merging a layer also merges every open layer below it, so merge the bottom layer alone. GitHub then points the next layer at the default branch. A squash, or a layer that does not contain the whole layer below, also gives the layers above new heads.
4. Whatever the merge method, merge the default branch into that next layer unless already contained, and push. Before you merge that layer, merge it upward through every layer above. Run CI and the final review once: an earlier review does not count.
5. After any push to a lower layer, merge it upward too, or rebase where the project allows a force-push. Until then upper layers look mergeable but fail to merge.
6. Closing the bottom layer blocks the rest. Reopen it, or dissolve the stack, revert the closed layer's commits on the next layer, push and retarget it to the default branch. Keep its branch until then: deleting it closes the next layer.
7. Merge a layer and post its final review status only when it targets the default branch and its diff holds only its own change.

**Tried**, 2026-12-22, three layers: merge commit, squash, a push to the bottom layer, a closed bottom layer.

**Not tried:** `sha` (documented), rule 4's merges, GitHub rebasing upper layers with merge commits or conflicts, rule 6's revert, squashing a merge-synced stack, two children of one parent, rulesets, required checks, merge queues, forks, website buttons.
