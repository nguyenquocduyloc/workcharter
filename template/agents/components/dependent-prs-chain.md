# Plain chain

The child pull request targets the parent's branch. If the project uses an integration branch, read "default branch" as that branch.

1. Never retarget the child while it carries unmerged parent code: it could reach the default branch. When the parent merges:
   - With automatic deletion of merged branches (the shipped guard needs it), do nothing: GitHub retargets the child.
   - Without it, retarget the child after the merge and before anyone deletes the parent's branch. Deleting it through the API, `git push --delete` or `gh pr merge --delete-branch` closes the child. To recover, restore the branch at its old head, reopen and retarget the child.
2. After the retarget, whatever the merge method, merge the default branch into the child and push. If there is nothing to merge, close and reopen the child: a base change alone starts no CI run. Run CI and the final review once. An earlier review does not count: it covered another target.
3. When the parent gets a fix, merge its branch into the child.
4. When the parent is rejected, never revert it on the child: its commits would stay in history. Rebuild each open child and what builds on it:
   - On a fresh branch from the default branch, cherry-pick only the child's own commits (`git rev-list --reverse --no-merges <parent>..<child>`).
   - `git merge-base --is-ancestor <rejected head> HEAD` must exit 1.
   - Open a new pull request with its own review, then close the old child. Only then may the parent's branch go.
   - A parent that comes back is like any other pull request.
5. Merge the child and post its final review status only when it targets the default branch and its diff holds only its own change.

**Tried** on GitHub, 2026-12-22, one parent, one child: merge commit, squash, automatic deletion, a parent fix. Rule 4 only in local git.

**Not tried:** two children of one parent, a rebase merge, a rewritten parent branch, rulesets, required checks, merge queues, forks, website buttons, other forges.
