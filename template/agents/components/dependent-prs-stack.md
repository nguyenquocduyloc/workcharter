# GitHub stack

GitHub links the pull requests as layers, each targeting the one below. Read this only after choosing the stack.

1. Use it only when every branch is in the same repository (no forks), and the project already uses stacks or its merge gate supports them.
2. Merge through the asynchronous endpoint (`PUT /repos/{owner}/{repo}/pulls/{number}/merge-async`) and poll its result. The normal endpoint answers 403, so the shipped `merge_guarded.py` cannot merge a stack. Never go around a gate that the project requires: use the plain chain.
3. Merge the bottom layer first, one layer at a time. GitHub then points the next layer at the default branch.
   - Merge commit with linear layers (each contains the whole layer below): the next heads and their review status stay, so a review of them still holds.
   - Squash, or any layer that is not linear: heads change, the status is lost and CI runs again. Review the new heads.
4. After a push to a lower layer, merge it upward layer by layer, or rebase where the project allows a force-push. Until then the upper layers look mergeable, but their merge fails. The new heads need CI and review.
5. Closing the bottom layer blocks the rest. Reopen it, or dissolve the stack, retarget the next layer to the default branch and revert the closed layer's commits there. Keep the closed layer's branch until then: deleting it closes the next layer.

Post the final review status on a layer only when it targets the default branch and its diff holds only its own change.

**Tried** on GitHub, 2026-12-22, with three layers: both merge methods, a push to the bottom layer, a closed bottom layer. The revert in rule 5 was tried only in a plain chain.

**Not tried:** rulesets, required checks, merge queues, forks, the website's buttons.
