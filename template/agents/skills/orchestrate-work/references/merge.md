# Merge

Whoever merges under this skill, or holds the grant for it, reads this before any merge, and when a merge broke the default branch.

## Authority fails closed

- A route that cannot run where you work is not available. Never merge by hand instead.
- Without `grant-authority`, every exception that depends on it is off: no posting on the invoker's consent, no merge under `owner` through a run and no accepted risk item.
- Without a forge, or on another forge, the [Git place file](places/git.md) says what is left.

## Owner confirmation

Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, obtain the owner's confirmation for the exact reviewed head. Read the owner's confirmation in your own session or in a record the owner wrote. Record a one-line dated English paraphrase in the pull request text naming the reviewed head. Keep the verbatim words private. Apply this under both merge policies, including a user-chosen reviewer or a `grant-authority` run. Choosing a reviewer does not confirm the merge. Until the owner confirms, stop before invoking the guard or merging by another route. Any head change invalidates this confirmation. Obtain a fresh review of the new head. Require fresh owner confirmation only if the new head changes authority-bearing rule text and its fresh review is Tier 2 with reduced assurance. A change confined to a grader, evaluator or security code is outside this confirmation rule unless the diff also changes authority-bearing rule text.

## Merge the pull request

Immediately before any merge in step 8 of [the skill](../SKILL.md), even through a guard alone, match the live branch name and landed head to the reviewer's report and apply the target check in [Finish a review](finish-review.md#land-the-record-then-post-the-status), read from the same source as step 3 of the skill says; hold if it is missing. Hold if unverified.

**Merge** after checking the owner-confirmation rule in "Owner confirmation" above. Never merge a version that is blocked or red, under any policy or grant: [When the person merges over a block](components/merge-over-a-block.md) says what you prepare instead and what follows the user's own merge. In an unattended `grant-authority` run, hold a merge awaiting exact-head confirmation and continue independent work. Follow the project's merge policy; its root rules on the default branch name the policy (`agent` or `owner`). Under either policy, if neither the project's merge guard nor `merge-work` is available, merge nothing and hand back. If no policy can be read there, post no status, merge nothing and hand back the verdict and head. If it delegates merges to agents, require the project's required checks and `agent-review` green on the exact head and merge through the project's merge guard, or through `merge-work` when the project has none. The guard replaces none of the review checks of `merge-work`: where that skill is available, complete its step 2 before either route, under both policies. If it needs the owner's grant, merge only in a session that holds it (the owner spoke to it): a grant is never relayed (`agents/protocols/escalation.md` (optional integration: escalation-protocol)), so an orchestrator an agent spawned stops at `done` and hands back, and the session that holds the grant runs `merge-work`. The one exception is a confirmed `grant-authority` run: its invoking session wears the orchestrator's role to merge plan-covered pull requests authored by the invoker's own account, including those the run opened, through the guard and with `agent-review` (`merge-work`); a risk item the invoker accepted (a merge where workflows deploy on merge, say) counts as accepted. Never bypass branch protection, force-push or approve. If a permission system blocks the merge, stop and report.

## Revert a broken merge

**If a merge breaks the default branch,** revert it: `git revert -m 1 <merge-sha>` on a new branch, then take the revert through steps 5 to 8 of [the skill](../SKILL.md). A revert is an ordinary change. During a granted run, apply its scope rules first; ask or queue an uncovered revert. After the person's own merge over a block, prepare the revert and tell the person, who merges it.
