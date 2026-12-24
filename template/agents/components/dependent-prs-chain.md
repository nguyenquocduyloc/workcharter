# Plain chain

The child pull request targets the parent's branch. If the project uses an integration branch, read "default branch" as that branch.

1. Never retarget the child while it carries unmerged parent code: it could reach the default branch. When the parent merges:
   - With automatic deletion of merged branches (the shipped guard needs it), do nothing: GitHub retargets the child.
   - Without it, retarget the child after the merge and before anyone deletes the parent's branch. Deleting it through the API, `git push --delete` or `gh pr merge --delete-branch` closes the child, which then cannot be retargeted. To recover, restore the branch at its old head, reopen the child, retarget it.
2. After the retarget, whatever the merge method, merge the default branch into the child and push. If there is nothing to merge, close and reopen the child: a base change alone starts no CI run. Run CI and the final review once. An earlier review does not count: `merge-work` step 5 requires the default branch's head in the child.
3. When the parent gets a fix, merge the parent's branch into the child.
4. When the parent is rejected, revert its commits on the child, push, retarget the child, then follow rule 2. Only then may the parent's branch be deleted. If the parent comes back, avoid losing its files:
   - Every open child that reverted it reverts that revert.
   - If a revert reached the default branch, first merge the default branch into the parent's branch and revert that revert there.
5. Merge the child and post its final review status only when it targets the default branch and its diff holds only its own change.

**Tried** on GitHub, 2026-12-22, one parent and one child: merge commit, squash, automatic deletion, a parent fix, a rejected parent with one commit.

**Not tried:** rule 4's order, a returning parent, two children of one parent, a rebase merge, a rewritten parent branch, rulesets, required checks, merge queues, forks, website buttons, other forges.
