# Plain chain

The child pull request targets the parent's branch. Use the existing integration branch as default only if the gate accepts it. Keep all project gates. Get authority before changing shared state.

1. Never retarget the child before the parent merges.
   - With automatic branch deletion (required by the shipped guard), verify GitHub retargeted the child to the default branch.
   - Otherwise retarget every child after the merge and before manual deletion. API deletion, `git push --delete` and `gh pr merge --delete-branch` closed children in the trial. To recover, restore the branch at its old head, reopen and retarget the child.
2. After any retarget, fetch, merge the default branch into the child and push. If already current, request fresh CI (close and reopen only if safe). A base change alone started no run in the trial. Run CI and review again on the final diff.
3. When the parent gets a fix, merge its branch into the child and push.
4. If the parent is rejected, keep the branches. Never revert it on the child. Its commits would stay in history.
   - Rebuild each descendant from the default branch after its surviving dependencies merge. On a fresh branch replay only its own changes. Check the patch against the old child diff, including merge resolutions. Stop if unsure.
   - `git merge-base --is-ancestor <rejected-head> HEAD` must exit 1.
   - Open a new pull request for fresh review before closing the old child. Delete no branch with open children.
   - A parent that comes back is like any other pull request.
5. No `done`, success or merge until the child targets the default branch with only its own change.

**Tried** on GitHub, 2026-12-22, one parent and child: merge commit, squash, automatic deletion, a parent fix. One child rebuilt only in local git.

**Not tried:** deeper chains, siblings, integration branches, rebase, rewritten parents, rulesets, required checks, merge queues, forks, website buttons, other forges.
