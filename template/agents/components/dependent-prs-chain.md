# Plain chain

The child pull request targets the parent's branch and is kept in sync by merging.

1. Point the child at the default branch before anyone deletes the parent's branch. Deleting it through the API, `git push --delete` or `gh pr merge --delete-branch` closes the child, and a closed child cannot be retargeted. To recover, restore the branch at its old head, reopen the child, then retarget it.
2. A base change alone starts no CI run. Close and reopen the child: it keeps its head and its review. A push also starts CI, but makes a new head that needs review again.
3. After the parent merges, retarget the child, then:
   - Merge commit: the child keeps its head. A review of that head still holds if the head contains the parent's last commit.
   - Squash: merge the default branch into the child, resolve conflicts, then run CI and review again. Until then the diff also shows the parent's change.
   - Rebase merge, or a rewritten parent branch: treat it as a squash.
4. When the parent gets a fix, merge the parent's branch into the child. The child has a new head, so run CI and review again.
5. When the parent is rejected, retarget the child, revert the parent's commits on it, push and review again. Only then may the parent's branch be deleted. Without the revert, the child would merge the rejected change.
6. Post the final review status only when the child targets the default branch and its diff holds only its own change. An earlier status vouches for a different diff.

**Tried** on GitHub, 2026-12-22, with one parent and one child: merge commit, squash, a parent fix, and a rejected parent with one commit. The one deletion that retargeted the child was the repository setting that deletes branches on merge.

**Not tried:** a rebase merge or rewritten parent branch, rulesets, required checks, merge queues, forks, the website's buttons, other forges. Check the pull request's state, base, head and files after each step there.
