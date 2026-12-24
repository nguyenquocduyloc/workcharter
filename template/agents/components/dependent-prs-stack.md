# GitHub stack

GitHub links the pull requests as layers, each targeting the one below.

1. Use it only when every branch is in the same repository (no forks), and the project already uses stacks or its merge gate supports them.
2. The normal merge endpoint answers 403, so the shipped `merge_guarded.py` cannot merge a stack. Use `PUT /repos/{owner}/{repo}/pulls/{number}/merge-async` with the reviewed head as `sha`, never with `bypass_rules`, and poll its result. Never go around a gate that the project requires: use the plain chain.
3. Merging a layer also merges every open layer below it. So merge the bottom layer alone, and never a layer above one that is not reviewed. GitHub then points the next layer at the default branch. A squash, or a layer that does not contain the whole layer below, also gives the layers above new heads.
4. Whatever the merge method, then merge the default branch into that next layer unless it already contains it, and push. Run CI and the final review once: an earlier review does not count.
5. After a push to a lower layer, merge it upward layer by layer, or rebase where the project allows a force-push. Until then the upper layers look mergeable, but their merge fails.
6. Closing the bottom layer blocks the rest. Reopen it, or dissolve the stack, retarget the next layer to the default branch and revert the closed layer's commits there. Keep the closed layer's branch until then: deleting it closes the next layer.
7. Merge a layer and post its final review status only when it targets the default branch and its diff holds only its own change.

**Tried** on GitHub, 2026-12-22, three layers: merge commit, squash, a push to the bottom layer, a closed bottom layer.

**Not tried:** the `sha` field (GitHub documents it), rule 4's merge of the default branch, rule 6's revert, squashing a stack that was synced by merging, two children of one parent, rulesets, required checks, merge queues, forks, the website's buttons.
