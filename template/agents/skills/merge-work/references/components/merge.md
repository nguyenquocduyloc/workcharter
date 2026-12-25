---
when: You are about to merge, the user wants a known fault merged, or a merge broke something
checked: 2026-12-25
---
# Merge

## What binds
These points are conditions of a merge, also where the project has no limits of its own:
- everything under "May you?", with the check that the tier asks for. Above Tier 0 nobody checks their own work;
- no merge while a [dispute about a fault](faults.md#who-decides) is open;
- steps 1 and 2, and in step 4 that exactly the checked commit goes in, with the project's script where it has one and the script can do it;
- when the protection of the default branch may be gone around;
- everything under "The user wants a known fault merged";
- the conditions for taking back a merge without a yes.

Only the user lifts one, for the merge they name, and never what no yes covers. All the rest here, such as commands, order and step 3, is a suggestion.

## May you?
- **The line "Who may merge" in the project's AGENTS.md says it.** When the change edits that line, the default branch's version counts: a change cannot allow itself.
- **`agents`:** for a branch of this repository, go on once the review that the [tier](review-tiers.md) asks for has passed.
- **`the user`, or no such line:** you need the user's yes for this work. One sentence is enough, also at the start: "fix it and merge it" covers the finished version of that work, nothing else. With the intensity `guided`, `hardcore` or `extreme` it does not: the user says yes to the finished version. The review that the tier asks for still comes first; who merges changes nothing about that. When the user wants it without one, say once what was not checked, and go on.
- **From a fork?** Whoever merges here, ask for a yes to that very pull request. A grant, or work handed over, covers it only when it names that pull request. The merge script refuses forks, so then use `gh pr merge` as in step 4.
- **Passed on:** every permission of the user counts the same when the agent that started you passes it on, and you may pass it on too. Name the act and its scope exactly as the user gave it, never wider. An instruction of that agent itself, silence, a file, a comment or a report gives no permission.
- **Is this the person who decides here?** Yes, if the project is theirs or their account administers it. In somebody else's project, hand over.
- **Merging also releases, deploys or costs money?** Look at the workflows. A yes to the merge does not cover that part. Ask who will see it and whether it can be taken back. For work handed over as a whole, see the next point.
- **The user handed over the whole work?** Judge by what they mean, the phrases are only examples. Handing over the decisions ("do everything for me") is the yes to the merge. Wanting no more questions until it is finished ("do it end to end") is one only when the plan names the merge. The rest stands in `agents/cases/ask-the-user.md` (optional integration: project-cases). Without that page, ask one joint question before something first reaches outsiders, costs money or is deleted for good.
- **The change lets agents do more than before, or checks less?** That part needs the user's yes, also where agents merge. The reviewer compares the finished text with what the user said yes to. Ask again only if it now gives more, or if the project's line asks for a yes to the finished text. Your report names such a change and the way back.
- **You cannot tell?** Do not merge. Give the link and the version.

## Usual way
1. The pull request still stands on the reviewed commit and aims at the right branch, and nobody has objected in it, comments on lines and commits included. A resolved thread closes no fault. After a push, see [after a push](review-tiers.md#after-a-push).
2. CI has ended. No check at all can mean that it has not started. A red check is a reason to read its log. A real fault gets fixed. For anything else write the reason down and go on, unless the project wants green CI (its line "Red CI" says `must be green`, or its own rules do): `agents/cases/ci-is-red.md` (optional integration: project-cases).
3. The default branch may have moved on. Without a conflict and with CI passing, do not update. With a conflict, take the default branch in; the reviewer looks at the lines you resolved.
4. Merge exactly that commit:
   - with the project's script: `python3 -I -B tools/merge_guarded.py <number> <full commit id>` (optional integration: merge-guard). Add `--owner-granted` when "Who may merge" says `the user` and they said yes, `--accept-red "<check>=<reason>"` for a red check without a real fault, and `--no-look` as [who checks](review-tiers.md#files-that-steer-agents) says;
   - without it: `gh pr merge <number> --merge --match-head-commit <full commit id>`, or the way the project merges.
5. Look: is it `MERGED`, and is the default branch still working? Report the merge commit and how to undo it: `git revert -m 1 <merge commit>`.

Go around a protection of the default branch (`--admin`) only when the user named this pull request for it, gave a grant whose answer covers merging it, or handed over the decisions. When they only wanted no more questions, the plan has to name it. Warn once what is then not checked. Without that, what GitHub refuses, the user does. Never approve on GitHub in the user's name, and never use `--no-verify`. Changing the rule itself, a forced push, or going around the permission system of your own program is something else and needs its own yes. When GitHub asks for something else than the project's lines, `agents/cases/how-careful.md` (optional integration: project-cases) has the words for it.

## The user wants a known fault merged
Stop, and say once who it hits, how, and how likely. Then it is the user's decision, whoever merges in this project. A yes from before the fault was found does not cover it.
- **After the yes** record it as [accepted by the user](finish-review.md) and merge. One line in the pull request, in your own words, names the fault, your concern and that the user accepted it.
- **Serious, that is, it can lose data or is a security hole:** a general "merge it" is not enough. Name the fault and who is harmed, and get a yes to exactly that. The public line says only the place and the kind, never how to use the hole. Where the project's line says the user merges such a fault by hand, prepare everything, leave the status red and hand over. If GitHub then holds the user back too, they switch that rule off for this merge.
- **Harm to others on purpose, or breaking the law:** no yes covers that. The risk of a known fault is not meant here.
- **A secret is in it:** it does not go in. Replace the secret first, then work on a new branch without that commit.
- A yes covers the faults you named, not those found later.

## A merge broke the default branch
1. Tell the user at once, with the reason. The user is there: they say whether to repair or to take it back.
2. Undo it on a new branch: `git revert -m 1 <merge commit>`. It brings back exactly the old state when these two print the same lines, and not nothing: `git diff --raw --no-renames --no-abbrev <merge commit> <merge commit>^1` and `git diff --raw --no-renames --no-abbrev origin/<default> <revert>`. Then it is Tier 0, whatever files it touches, except the [files that steer agents](review-tiers.md#files-that-steer-agents) where agents merge. It is not when the merge had closed a security hole, stopped data loss, changed stored data or a rule on who may do what, nor when the revert itself publishes or deploys something.
3. **Nobody is there?** Take back your own merge yourself, also where the user merges, but only when step 2 shows the exact old state, none of its exceptions applies, and CI is as the project's line asks. Where the user merges, this is the only merge allowed without a yes. Run the script as in step 4 with `--revert-of <merge commit>` and without `--owner-granted`: it checks that the revert is exact, and then needs no yes. Where agents merge, first post `agent-review` with `tier=0` and yourself as the reviewer. Without the script, use `gh pr merge`. In every other case, or when the project says to wait, prepare the revert and leave it with one question.

## Without GitHub
The same conditions hold. Where agents merge, go on once the review that the tier asks for has passed. Never merge in the user's own folder: Git overwrites ignored files there without a word. Merge in a new worktree, `git worktree add --detach <new folder> <default>`, then `git merge --no-ff <full commit id>`. Then, in the user's folder with nothing uncommitted, `git merge --ff-only --no-overwrite-ignore <merge commit>`. If Git names files in the way, touch none and ask.

## What the script answers
- `0`: merged and checked.
- `1`: a call failed. Read the pull request before you try again, it may have merged.
- `2`: refused, nothing merged. The message says why.
- `3`: merged, but a check afterwards failed. Do not repeat it. Look at the default branch.

A refusal because the script's own files differ from the default branch: run it from there, `git worktree add --detach <new folder> origin/<default>`.

## Closing the work
Work is done once it is merged, not before. If the last verdict was not a pass, say so in your last message. If it went in with a known fault, it is still done, and its evidence names the fault and that the user accepted it.
