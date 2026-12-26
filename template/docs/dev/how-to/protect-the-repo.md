---
title: Protect the repository
type: how-to
status: active
summary: Apply the shipped branch and tag rulesets on GitHub and turn on the security settings that no file in the repo can set.
related_code: [.github/rulesets/protect-default-branch.json, .github/rulesets/protect-release-tags.json, tools/merge_guarded.py]
---
# Protect the repository

Goal: the default branch cannot be deleted, rewritten or merged without a pull request and the statuses your project requires (`check` when CI must be green, `agent-review` when agents merge), release tags stay put, and the security features GitHub keeps outside the repo are on.

Before you start: the repo is on GitHub, you are an admin of it, and you kept the `github` module (it ships the files below). `check.yml` has run at least once, so GitHub knows the status `check`. Rulesets are available on public repositories with GitHub Free; a private repository needs GitHub Pro, Team or Enterprise Cloud.

## Apply the shipped rulesets

`.github/rulesets/` holds two rulesets in the format GitHub imports. Nothing applies them for you.

1. Open the repository **Settings**, then under "Code, planning, and automation" click **Rulesets** and **Rulesets** again.
2. Open the **New ruleset** dropdown, choose **Import a ruleset**, pick `.github/rulesets/protect-default-branch.json`, review it and click **Create**.
3. Repeat with `.github/rulesets/protect-release-tags.json`.
4. From a command line instead: `gh api repos/{owner}/{repo}/rulesets --input .github/rulesets/protect-default-branch.json`, then the same for the tag file. `gh` fills in `{owner}` and `{repo}` when you run it inside the repository.

| Ruleset | Does |
|---|---|
| `protect-default-branch.json` | The default branch cannot be deleted or force-pushed; changes arrive by pull request, merged with a merge commit; a push to the pull request dismisses stale approvals; the status `check` must pass when CI must be green, and `agent-review` when agents merge. **0 approvals required** |
| `protect-release-tags.json` | Tags matching `v*` cannot be moved or deleted. Creating one is still allowed |

Neither ruleset names a bypass actor, so while a ruleset is active even an administrator goes through it. An administrator can still edit or disable the ruleset; that is the escape hatch below. To cut a release tag you do not need a bypass. To fix a wrong tag, set the ruleset to **Disabled**, fix the tag, set it back to **Active**. The same holds when you decide to merge a pull request that a required status blocks. The script's `--accept-red` does not get past it: switch the ruleset off, merge, and set it back to **Active** right after.

The default-branch ruleset allows merge commits only. Keep **Allow merge commits** enabled under **Settings → General → Pull Requests**. If the project squashes or rebases, change `allowed_merge_methods` in the JSON before importing, or edit the ruleset after. The merge script makes merge commits only: with another method, merge as below "Without the guard", and name the method (`--squash` or `--rebase`).

Why 0 approvals: a repository with one human cannot approve its own pull request, so a required approval would block every merge. The required statuses are the gate, plus the review that `agents/skills/merge-work/SKILL.md` describes.

### The merge policy and the ruleset

The shipped `protect-default-branch.json` follows two of the lines under the limits in `AGENTS.md`, as they were when the project was created. [Merge policy](../explanation/merge-policy.md) says what they mean.

- `Who may merge: agents`: the ruleset requires the status `agent-review`, which stands on the reviewed commit after the review (`agents/components/finish-review.md`). So a pull request cannot merge without one, a Dependabot pull request included. A push leaves the status on the old commit, and GitHub blocks the merge until a new one is posted; for an unchanged change the old verdict can be posted again. GitHub cannot prove who posted a status: any token that can write commit statuses can. The ruleset makes the review visible, not independent.
- `Who may merge: the user`: no status for the review. The yes is given in the session, and no script can check it.
- `Red CI: must be green`: the ruleset requires `check`. With `may be merged with a reason` it does not; whoever wants that lock adds `check` to the required statuses.

When agents merge, a pull request is text that an agent reads. Keep forks out, and choose it only when you accept the risks named on the merge policy page.

To change a choice, change the line in `AGENTS.md`, make the same change in the JSON file and import the ruleset again: the live one does not change by itself. The steps are in `agents/cases/how-careful.md`.

### A stricter variant

For a team (at least two accounts that can approve), edit the imported ruleset, or the JSON before importing, in the `pull_request` rule:

- `required_approving_review_count`: `1`
- `require_code_owner_review`: `true` (needs real owners in `.github/CODEOWNERS`)
- `require_last_push_approval`: `true` (the approval must come after the last push, so nobody approves and then adds code)
- `required_review_thread_resolution`: `true`

In the rule on required statuses, `strict_required_status_checks_policy: true` makes a branch take in the default branch before it merges. Every merge then makes the other branches wait for CI again.

Keep `dismiss_stale_reviews_on_push` on. The shipped JSON sets `require_extra_approval_for_unattributed_changes` to `false`; GitHub's default is `true`, which would make an agent-authored pull request need one more approval when `required_approving_review_count` is non-zero. Set it to `true` if you want that.

If you add more required checks, use the name GitHub reports for the job: the `name:` value if set, otherwise the job id.

`check.yml` runs on a push only to `main`, and `tools/merge_guarded.py` waits for `check` on the merge commit. If the default branch has another name, the script merges and says that CI afterwards was not checked. To have it checked, change the workflow's `push` branches and `CI_PUSH_BRANCH` in `tools/merge_guarded.py` together. The guard cannot see a push workflow that is disabled or edited to skip `check`: that shows up only after the merge, as exit 3.

## Settings no file can set

Do each once per repository (or once per organization, where GitHub offers that). Availability depends on repository visibility and plan: if a setting is missing, your plan or visibility does not include it. The path is how GitHub's documentation names it; GitHub moves these pages around, so if a label is missing, search the settings page for the feature name.

| Setting | Where | Notes |
|---|---|---|
| Secret scanning and push protection | **Settings → Security and quality → Advanced Security**: enable **Secret Protection** if it is not already on (a private repository needs a plan that includes it), then enable **Push protection** | Verified. Public repositories are scanned automatically. Push protection is not enabled by default, even for public repositories. Private repositories need a plan that includes GitHub Secret Protection; if the setting is not shown, the plan or repository type is not eligible |
| Private vulnerability reporting | **Settings → Security and quality → Advanced Security → Private vulnerability reporting → Enable** | Verified. Public repositories only |
| Dependabot alerts and security updates | **Settings → Security and quality → Advanced Security**: enable **Dependabot alerts**, then **Dependabot security updates** | Verified. Neither is enabled by default, even for public repositories; alerts need the dependency graph |
| Code scanning | **Settings → Security and quality → Advanced Security → Code Security → CodeQL analysis → Set up → Default → Enable CodeQL** | Verified. Public repositories, or private repositories covered by GitHub Code Security; if the setting is not shown, the repository type or plan is not eligible |
| Workflow permissions read-only | **Settings → Actions → General → Workflow permissions**: choose **Read repository contents and packages permissions**, then **Save** | Verified for the repository page. New personal repositories already default to read-only; organization repositories inherit the organization setting. Every workflow here also sets `permissions:` itself |
| Automatically delete head branches | **Settings → General → Pull Requests → Automatically delete head branches** | Handy: without it `tools/merge_guarded.py` says after a merge that the branch still exists |
| Release immutability | **Settings**, scroll to the **Releases** section, select **Enable release immutability** | Verified. Applies only to releases published after you enable it |

Turn release immutability on once the project publishes releases: a release's tag and assets can then never be changed, which is the same promise `protect-release-tags.json` makes for the tag alone.

## Known limits

What this setup does not protect. Read it before you rely on it.

- The ruleset is the enforced gate, and it is the owner's to set up: nothing in the repository applies it. Without it no merge route below is enforced.
- Without the guard (no `github` module, or a default branch that lacks `tools/merge_guarded.py`) agents merge with `gh pr merge --match-head-commit`, as `merge-work` says. That still merges exactly the reviewed commit, but nothing checks the status or the list of high-risk files.
- The script knows only the listed files. It does not see that a tier was named too low.
- The guard does not detect a change of which branch is the default during its own run.
- `agent-review` is only as strong as the reviewer's independence: GitHub cannot prove who posted it.

## If something goes wrong

- The import fails: read the importer's message. GitHub rejects a file it cannot parse or validate. Compare with a ruleset exported from a working repository.
- The `check` status is not offered or never turns green: the ruleset waits for the status `check`. Run the workflow once on a pull request, and keep the job name that GitHub reports as `check` in `.github/workflows/check.yml`; if you rename the job, update the ruleset context and `REQUIRED_CHECK` in `tools/merge_guarded.py` too.
- A pull request waits for `agent-review` (agents merge): the reviewer has not posted it on the current head. It is a commit status, not an approval: a reviewer posts it with `gh api repos/{owner}/{repo}/statuses/<head sha> -f state=success -f context=agent-review -f description='tier=<n> reviewer=<provider>/<model> verdict=pass'`. The agent that started the reviewer may post its verdict word for word, with `posted-for=reviewer`.
- You are locked out of merging: change the ruleset's enforcement to **Disabled** while you fix it. Do not leave it disabled.
- These files follow the shape of a live ruleset. Import them on a scratch repository first; tell the template if the import fails.
