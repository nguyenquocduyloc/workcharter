# Plain chain

The child pull request targets the parent's branch and is kept in sync by merging.

1. Never retarget the child before the parent merges: it could then reach the default branch with unmerged parent code. Rule 5 is the only exception. At the parent's merge:
   - The repository deletes merged branches automatically (the shipped guard needs this): do nothing before the merge. GitHub retargets the child.
   - It does not: retarget the child after the merge and before anyone deletes the parent's branch. Deleting it through the API, `git push --delete` or `gh pr merge --delete-branch` closes the child, and a closed child cannot be retargeted. To recover, restore the branch at its old head, reopen the child, retarget it.
2. A base change alone starts no CI run. A push does. So does closing and reopening the child, which keeps its head.
3. After the retarget, whatever the merge method, merge the default branch into the child, resolve conflicts and push. Then run CI and the final review once: the merge gate needs the default branch's head in the child, so an earlier review does not count.
4. When the parent gets a fix, merge the parent's branch into the child. An earlier review of the child does not cover the new head.
5. When the parent is rejected, retarget the child, revert the parent's commits on it, push and review again. Only then may the parent's branch be deleted. If the parent comes back after that revert reached the default branch, merge the default branch into the parent's branch and revert that revert there first. Otherwise its own files are missing from its diff.
6. Merge the child and post its final review status only when it targets the default branch and its diff holds only its own change.

**Tried** on GitHub, 2026-12-22, one parent and one child: merge commit, squash, automatic deletion, a parent fix, a rejected parent with one commit.

**Not tried:** two children of one parent, a rejected parent that comes back (only in a local repository), a rebase merge or rewritten parent branch, rulesets, required checks, merge queues, forks, the website's buttons, other forges.
