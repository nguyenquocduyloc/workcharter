---
title: Orchestrating in four places
type: decision
status: superseded
summary: orchestrate-work runs in a workcharter project, a plain GitHub repository, local Git and a folder without Git; the lead reads one core and one place file, later steps name their own files, and a missing merge gate ends in a hand-back.
date: 2026-12-24
decision_makers: human
superseded_by: ["0089"]
---
# 0077: Orchestrating in four places

## Context

`orchestrate-work` was written for a workcharter project on GitHub. Installed alone it carried a list of what to do without this or that file. The lead read about 7,760 words before the first builder started, or about 8,790 with that list, and most of them concerned reviewing and merging. In a repository without a forge, or in a folder of documents, words such as pull request, head and status had no meaning.

Twelve trial runs used an earlier state of this text, three in each place. All twelve finished, gave the right result in hidden checks and merged nothing, and each had a separate tester and a record. Nine runs used the old skill with the same new rules, three in each of three places. Seven finished; one delivered half of the job and one ended before a review. The runs have not been repeated on the text of this record.

A whole run cost more with the new text. The table gives the median in thousand tokens, new input plus output over all sessions of a run, against the finished runs of the old text. With two or three runs behind each number it shows no more than a rough size.

| Place | Old text | New text | More |
|---|---:|---:|---:|
| Folder | 155 | 176 | 14% |
| Local Git | 287 | 352 | 23% |
| Plain GitHub repository | 227 | 275 | 21% |

## Decision

The owner confirmed the points below by 2026-12-24.

- **One core and one place file.** The [core](../../../template/agents/skills/orchestrate-work/SKILL.md) holds the steps, the limits and the never-list. The lead opens one file for its place: [GitHub](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/places/github.md), [Git without a forge](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/places/git.md) or [a folder without Git](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/places/folder.md). It says what a unit, a version, a comparison, a check and a record are there.
- **A file opens at its step.** Before the first builder the lead reads the core, its place file, how to fill a brief, and the builder's template, together at most 5,900 words. A test holds that number. How to ask for a review, the findings, finishing and merging each open when their step comes.
- **Every missing gate has an answer.** A place file names each gate its place lacks and what stands in for it, or that the work stops. A gate that nobody named ends in a finished review and a hand-back. A missing gate never widens what an agent may do.
- **No merge gate, no merge.** Outside GitHub an agent merges only where today's rules already allow it, through `merge-work` in a session that holds the owner's grant. Everywhere else the work ends in a hand-back with the exact version.
- **The version in a folder is a SHA-256.** For a folder of files it is the hash of a sorted list of hashes, made by a recipe that stops at links, special files and anything it cannot read.
- **The brief carries what the reviewer needs.** The lead copies it from the place file and the review tiers. In Git the reviewer always makes the target check before the diff. It reads the rest of the finishing procedure only with a work item or with a merge policy on GitHub, and computes the tier again only then or when the version changed. The builder reports no tier, unless its charter asks for one or it finishes at Tier 0.
- **The manifest belongs to a gate that reads it.** The reviewer makes the reviewed-files manifest where a merge guard or `merge-work` will ask for it. Elsewhere the exact SHA is the record.
- **Smaller changes, decided by the owner on 2026-12-23.** The first review of this change made two of them narrower, as marked.
  - When the builder's model reviews at Tier 2 and the method file for the cold reader is missing, the review goes on with the definition that the skill carries.
  - The lead checks the quota before the first launch, and again only near the limit: before a launch when the last reading was at 60% or more. Narrower since the review: also when that reading is older than an hour.
  - Outside a `grant-authority` run, the lead may remove a temporary branch or folder that its own run created and that holds no unsaved work, ignored files included. Narrower since the review: a builder or reviewer removes only its own scratch copies.
  - Docs are looked up before the build only for what the repository does not use yet, with a note only where the project keeps notes.
  - One unit needs no coverage map. Agent and session IDs are reported only when they matter.
  - A builder hears of tier, status and merging only for a Tier 0 finish. Outside a tracker its brief asks for plain words instead of fixed lines, except the `Docs to update:` line where `merge-work` reads it.
- **A lower tier for four small cases outside template projects.** With `--plain-repository` the review-tier tool counts a rename without changed lines as an ordinary change, a deleted Markdown file by its lines, an image as Tier 1, and Markdown alone as Tier 1 however long it is. One sensitive path cancels all four. The tool refuses the option when the default branch has a sensitive list, a tier tool, a merge guard or Copier answers in any folder, and prints both tiers and the ref it took as the default branch. The tiers of [ADR 0054](0054-merge-gate-and-governance.md) and both merge guards stay as they are.

Other records keep their text. Read these places in them as follows:

- Where [ADR 0073](../0073-looking-things-up.md) and [ADR 0074](0074-quality-levels-and-fix-loops.md) link the fix loop in `briefs.md`, it now stands in [Findings and the fix loop](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/findings.md). The old heading points there.
- Where [ADR 0039](0039-generated-merge-policy.md) and [ADR 0071](0071-roles.md) say that the reviewer records the reviewed-files manifest, it does so only where a merge gate reads it, as step 7 of [Finish a review](https://github.com/nguyenquocduyloc/workcharter/blob/94045fa0/template/agents/skills/orchestrate-work/references/finish-review.md) says.
- Where [ADR 0068](../0068-shared-skill-components-and-explicit-paths.md) speaks of the reads a skill always needs, a read that belongs to a later step is named in that step and left out of the estimate.

## Considered and rejected

- A full text for each place: the steps, the limits and the never-list would stand three times and drift apart.
- The text as it was, with a list of fallbacks: in an earlier trial of that text no run in a folder named the version it handed back.
- Only moving parts into other files: leads opened the moved files anyway. The core has to say who reads what, and when.
- A place file for another forge, such as GitLab: nobody has tested one. Such a project uses the Git file and ends in a hand-back.
- One fixed review tier in a folder: the tier follows the harm if the result is wrong.
- Building units one after the other wherever nothing merges: units that are each right alone go side by side, are put together in a scratch copy, and are handed back with their order.

## Consequences

- A lead reads 27 to 36 percent fewer words before the first builder. A run that also reviews and merges reads the rest later, and in the trial a whole run used more tokens than before, not fewer. What is read around a review is the next thing to shorten. `merge.md` costs a run that merges about 1,060 tokens by the estimate of the skill check. Step 8 names the file, and the estimate for the skill leaves it out.
- The reviewer's template grew, because it now carries what its reader had to look up before.
- A lead that opens files early gains nothing. The core asks it to wait, and no tool checks that.
- Rules moved between files. Links to old headings in `briefs.md` and `review-tiers.md` still work, but copies of the brief templates need a new look.

## Where it runs

- [Orchestrate work](../../../template/agents/skills/orchestrate-work/SKILL.md) and its references and templates
- [Tests of the four places](../../../tests/test_orchestrate_places.py) and [of the skill installed alone](../../../tests/test_orchestrate_standalone.py)
