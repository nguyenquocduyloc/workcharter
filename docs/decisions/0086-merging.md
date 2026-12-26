---
title: Merging, and the merge script
type: decision
status: accepted
summary: The user merges unless the project says otherwise, one sentence at the start is enough, permissions may be passed on unchanged, five lines in the root file hold the project's choices, and the merge script reads two of them from the default branch.
date: 2026-12-26
decision_makers: human
supersedes: ["0039", "0081"]
---
# 0086: Merging, and the merge script

## What changed and why

This record replaces [ADR 0039](superseded/0039-generated-merge-policy.md) and [ADR 0081](superseded/0081-the-persons-word.md), and the merge rules of [ADR 0054](superseded/0054-merge-gate-and-governance.md). A second confirmation once held a pull request up for more than four hours. The script compared a pull request's recorded base with the default branch: of 17 merges that were behind `main`, it would have refused 16 without a fault in any of them.

Every permission of the user may be passed on, not only the yes to one merge. [ADR 0093](0093-advisor-method.md) and [ADR 0094](0094-asking-the-user-and-authority.md) say the same.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **The user merges unless the project says otherwise.** One sentence is enough, also at the start of the work. At the levels where the user chose to be asked more, one question before the building settles which finished changes they see first: each, only named ones, or none (owner's decision of 2026-12-26). It covers no known fault, no failed or missing check, no part that was not on the list, nothing that goes public, costs or deletes, and no more power for agents. Where the project lets agents merge, it is not asked.
- **A permission may be passed on** by the agent that started another one, with act and scope unchanged. Nothing written in a file, a comment or a report gives one.
- **Going around a protection of the default branch** is possible only for a pull request the user named for it, under a grant that covers merging it, or when the decisions were handed over, after one warning. Changing the rule itself, a forced push and a program's own permission system each need their own yes. So does a pull request from a fork.
- **A yes to a merge covers no deployment.**
- **Five lines in the root file** hold the project's choices: who merges, red CI, second reader, serious known fault, more authority for agents. Two questions at creation fill them: who merges, and one with two presets. Afterwards only the lines count.
- **The merge script** reads the first two lines from the default branch. It takes a red check with a stated reason where the project allows it, and an exact revert without a yes. It no longer asks for a list of reviewed files, because the commit id fixes every file, nor for a branch that is up to date. It takes the changed files from that commit and not from GitHub's list, which follows the branch: a push there and back during the run could hide a file.

## Considered and rejected

- Three presets: nobody has asked for the third. The [guide](../../template/agents/cases/how-careful.md) describes it.
- The name of the preset stored beside the lines, or the policy read from `.copier-answers.yml`: two places can disagree.
- A manual gate of nine steps beside the script.

## Consequences

- A wrong reason for a red check is found only afterwards. It stands in the merge message.
- Three of the five lines are held by nothing but agents reading them.
- An agent takes back only its own merge without a yes, but the script cannot tell whose merge it was. A revert it lets through is exact, recorded, and undone by one more revert.

## Where it runs

- [Merge](../../template/agents/components/merge.md), [take back a merge](../../template/agents/components/take-back-a-merge.md), the [merge script](../../template/tools/merge_guarded.py), [how careful](../../template/agents/cases/how-careful.md) and the [root file](../../template/AGENTS.md.jinja)
