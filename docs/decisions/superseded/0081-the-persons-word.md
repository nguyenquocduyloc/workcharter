---
title: The person's word
type: decision
status: superseded
superseded_by: ["0086"]
summary: Without a merge policy an agent merges on the direct word of the person who decides, after one warning and never a blocked or red version; one file says what such a word can do, and a table sets how often the person is asked.
date: 2026-12-25
decision_makers: human
---
# 0081: The person's word

## Context

In a repository whose rules name no merge policy, `orchestrate-work` merged nothing, even when its owner said "merge it" in the session. Without the skill any agent would have done it. A rule that is stricter than working without the skill, and protects nobody else, drives people away from the review that comes with it.

What a person may decide stood in several places: who the owner is, who removes a lens, who chooses a weaker reviewer, who confirms a merge. And a lead had no agreed answer to how often it should ask.

## Decision

The owner confirmed the points below by 2026-12-24.

- **A direct word merges where no policy exists.** The README, the guides and the rule files on the default branch were read and name none. The person who decides says it themselves, in the session that acts, for this pull request or branch and this version. The agent never merges unasked.
- **A word given beforehand is enough at `long` and below.** "Fix it and merge it", said before the version exists, covers the work the person named and the finished version of it, in one pull request, nothing more and nothing less. At `hardcore` and `extreme` the agent names the finished version and asks once. The merge message and the report say that the word came first.
- **One warning.** The agent first says once what the person may not know: no review, no CI, open majors, a release to users. Then it waits for a clear yes to that message, and without one it hands back. It leaves out only what they said themselves or had been told before they said to merge: news in a later progress report still waits for an answer. Two things are told, not asked, when they are all there is: a missing CI, when the project's own tests cover the change and are green or only documents change, and reduced assurance in a project that declares no strict-reviewer class. Rule text under the owner's confirmation is asked about all the same. The answer replaces the review and the missing CI, never a red check or a block, and is no pass.
- **What stays shut.** No agent merges a version that is blocked or red, whoever says so ([ADR 0074](0074-quality-levels-and-fix-loops.md)), nor one with a security, data-loss or authority fault that somebody found and no reviewer has ranked. A policy that exists holds, and one that cannot be read stops the merge. A fork, a conflict, a relayed word, a comment or a refusal by the forge ends in a hand-back. Branch protection is never bypassed, whatever the account could do. The target check and the owner's confirmation of rule text hold as they do under a policy.
- **A local merge spares the person's files.** Git overwrites ignored files in a merge without a word. So the merge is made in a new worktree, and the person's folder only moves forward to it, in a way that git refuses when a file lies in the way.
- **The merge is pinned and says what it is.** It names the exact head. Its message says that an agent merged on a direct word, and whether the version was reviewed.
- **Who decides** is the person the root rules name, else the owner of the repository by the logged-in account, in an organization an admin of the repository who says that they answer for it, and in a local repository or a folder the person who opened the session. Signs that disagree give no permission.
- **One place for the word.** [The person's word](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/persons-word.md) says what it can do for a merge, a reviewer, a lens or check, and a blocked version. Somebody who does not decide may use a weaker reviewer for a labelled hand-back only.
- **Control levels.** A person may choose once between "Ask me", "Middle" and "Agent decides", row by row. Merging, deleting, spending, publishing, security and grants have no row. During the work the level gets stricter at any time and looser only on the person's own word.

Other records keep their text. Read these places in them as follows:

- Where [ADR 0077](0077-orchestrating-in-four-places.md) says "No merge gate, no merge", this record adds the one route above, on GitHub and in Git without a forge. In a folder and on another forge the work still ends in a hand-back.

A project made from the template always has a policy, so nothing changes there, and `merge-work` still stops when it finds none.

## Considered and rejected

- Never merging without a policy: the person then does by hand what they just asked for, or drops the skill.
- Merging only when every condition of the merge guard holds: a person may take a risk in their own repository once they know of it.
- Warning and merging in the same step: the warning would come too late to matter.
- An acceptance that turns a blocked version into a pass: whoever reads the status would take it for a good one.
- Asking again for every finished version: the person has already said what they want, and step by step approval is what the two highest intensities are for.
- A standing word for all later merges: that is a merge policy, and it belongs in the root rules.
- A control level for merging or spending: a default would then stand in for a permission.

## Consequences

- An unreviewed version can reach the default branch by an agent's hand, when the person who decides wants that. The merge message shows it.
- An agent cannot prove who types. A person with access to the owner's session and account counts as the owner, as they would without the skill.
- An empty list of checks counts as "no CI" only where nothing would run and ten minutes have passed. The ten minutes are a margin, not a documented limit.
- Where a repository wants a squash or a rebase, the person merges: the agent's merge message and the revert rely on a merge commit. With a merge queue or auto-merge they merge too, because the command would only queue there.
- At `long` and below, a person who asked for the merge beforehand may not see the finished version before it is on the default branch. The warning still comes first when the version has no review, an open major or a release to users.
- The skill grows by the merge route and the table. A lead reads neither before the first builder.
- The advisor skills do not show the control levels yet. Until they do, a lead uses the middle column, unless the person names another.

## Where it runs

- [The person's word](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/persons-word.md), [Merge](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/merge.md#without-a-merge-policy) and the [control levels](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/components/control-levels.md)
- [Tests of the person's word](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/tests/test_persons_word.py)
