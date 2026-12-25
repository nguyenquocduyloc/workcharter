---
title: Leading several agents
type: decision
status: accepted
summary: orchestrate-work is one entry page for the normal case, GitHub, with pages that open when a case comes up. A brief keeps apart what the user said, what the lead decided and what is only suggested.
date: 2026-12-26
decision_makers: human
supersedes: ["0077"]
---
# 0089: Leading several agents

## What changed and why

This record replaces [ADR 0077](superseded/0077-orchestrating-in-four-places.md). That record gave each of four places its own file and set the reading before the first builder at 5,900 words. In its trials a whole run then used 14 to 23 percent more tokens than with the text before it. The two brief templates held about 5,200 words. The hash recipe for a folder was used only in trial runs.

## Decision

The owner decided these points by 2026-12-26 (paraphrase).

- **One entry page for GitHub.** Several parts, waiting changes and work without GitHub have a page each, opened from a table when the case comes up. No test counts words any more.
- **The way is a suggestion.** Binding are the project's limits and what the pages on merging and on review tiers demand before a merge. A better way may be taken, with one line why.
- **A brief has 150 to 400 words** for ordinary work, with an add-on for long and one for risky work. It keeps three things apart: what the user said, in the user's words; what the lead decided so that the parts fit; what is only suggested. The reviewer questions the second like the rest.
- **Without Git, numbered copies** replace the hash: one from before, one for each review, and one comparison before the hand-over.
- **Without GitHub** the steps are the same. Agents merge there only where the project lets them, after the same review. Else the work is handed over.
- **A folder with the user's unfinished edits is left alone.** The branch is handed over, with the places where the edits touch. The one exception: the user asked for a change in that very folder and the edits do not touch. Then the agent first keeps a copy of the user's file.
- **A missing page** stops nothing, with one exception: without the page on merging there is no merge and no posted result.
- **Fixed numbers become advice:** the quota at which to stop, one strong review at a time.
- **The skill works when installed alone.** It carries the pages it needs, and a short paragraph of limits for a project that has none.

## Considered and rejected

- A page for each place: the steps are the same, and one table holds what differs.
- One line "The user chose" with a warning in it: in both trials of a small model a choice of the lead's still stood there. After the split into "The user said" and "I decided, not the user" it no longer did in five more runs. These were plans and briefs only, without Git; nothing was built in them.
- Deleting stacks and integration branches: rare, but costly to find out again. They are two short sections.

## Consequences

- More is left to the lead's judgement, and no tool sees a badly split job.
- In trials, leads that did a job alone never opened this skill. What must hold there stands in the project's root file.

## Where it runs

- [Orchestrate work](../../template/agents/skills/orchestrate-work/SKILL.md) with its templates and references
- [Tests of the skill installed alone](../../tests/test_orchestrate_standalone.py)
