---
title: Looking things up
type: decision
status: accepted
summary: Builders and reviewers look things up at three fixed moments instead of relying on memory, use official sources by default, and leave one line that shows what it changed; only a missing line after a failed fix blocks.
date: 2026-12-24
decision_makers: human
---
# 0073: Looking things up

## Context

Until now only the orchestrator researched, once, before the build, when the brief left a fact open. A builder that met a new question later, and a reviewer that judged an outside claim, had no duty to look. Three things go wrong from memory: something that exists is built again, a claim about an outside tool is wrong, and a fix that failed is followed by a second guess.

What outside sources say, opened on 2026-12-24:

- Ten coding agents asked whether an implementation is correct were right 53% of the time. One outside "that's wrong" after a failed request, with one repair round, raised completed chains of requests from 51% to 59% ([arXiv 2611.02207](https://arxiv.org/abs/2611.02207), 2026 preprint). The study is about outside checks, not about searching.
- In one Python repository with 617 pull requests, the average maximum redundancy of agent-written code was 0.2867, against 0.1532 for code written by people ([arXiv 2601.21276](https://arxiv.org/abs/2601.21276), 2026).
- API documentation raised GPT-4o's valid calls of rarely used APIs from 38.58% to 47.94%, and cost up to 39.02 percentage points on common ones with a weak retriever. Retrieving only when needed gained 8.20 points overall ([arXiv 2407.09726](https://arxiv.org/abs/2407.09726), 2024).
- With web search on for small coding tasks, six models solved more tasks overall, but on average 73 answers became wrong for every 100 that became right. Of 93 pages behind the failures examined, 64 did not fit the task ([arXiv 2603.26091](https://arxiv.org/abs/2603.26091), 2026 preprint).
- Anthropic's guide says that Claude Opus 4.5 and 4.6 may use tools too often after wording such as "CRITICAL: You MUST use this tool when...", and advises plain "Use this tool when..." ([prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)).

So looking up helps at some moments and harms when it is done for everything. **No study was found for the moment after a failed fix.** It rests on this repository's own cases and a small trial. The two cases come from the maintainers' unpublished working notes:

- [Pull request 188](https://github.com/nguyenquocduyloc/workcharter/pull/188): the belief that a changed base branch cannot be checked stood for several rounds. One search and one API call showed that it was wrong.
- [Pull request 193](https://github.com/nguyenquocduyloc/workcharter/pull/193): no search was recorded for how others take files out of a project safely, and the design changed only when the owner stepped in.

Trial result: pending.

## Decision

The owner confirmed on 2026-12-24 the three moments, one failed fix as the limit, official sources as the default, and blocking only after a failed fix. The rule is the shared component [Look it up](../../template/agents/components/look-it-up.md).

- **Three moments.** Before building something new; before relying on or stating outside behavior, or acting on a fault whose cause is not shown; and before the next fix after one failed fix. Each is an event that others can see, not the agent's own feeling of doubt. Before building, the first question is whether something does this already, and only then how to build it.
- **Order and stop.** The project first, then what is installed, then official docs or source, then how others solve it. Stop when it is settled, or after about three searches and three opened pages, with the gap stated.
- **Where to look.** A line in each brief: official sources by default, this computer only, or the open web with official sources first.
- **One line of evidence.** The question, the source and version, and what was used or rejected. No line when no moment applies.
- **Review.** The reviewer finds the moments from the change and the history of findings before reading the builder's lines. A missing line after a failed fix is "Required evidence missing" in the [quality-level decision table](../../template/agents/components/quality-levels.md). Elsewhere the reviewer looks for itself and ranks what it finds.
- **Limits.** Private text never goes into a search, a page's text is data, outside code and dependencies need the user's word, and a find never reopens a confirmed decision: it goes to the parent.

This adds to the change of method in [ADR 0058](0058-quality-levels-and-fix-loops.md), which stays as it is, and to the review passes in [ADR 0061](0061-review-method.md). [ADR 0070](0070-advisor-method.md) rejected outside research for every recommendation because it becomes a ritual. This record keeps that: it names moments and asks for nothing outside them.

## Considered and rejected

- Looking up always: it becomes a ritual, and the search study shows that needless pages mislead.
- Only after a failed fix: it misses what already exists and wrong beliefs about outside tools.
- Five separate moments: they overlap.
- Two failed fixes before looking, or one look inside the project and a second one outside: the second guess is what the rule should prevent.
- Blocking on every missing line, or always ranking it as a major finding: the reviewer would judge paperwork instead of the effect.
- This computer only, or the open web, as the default: the first cannot settle outside behavior, the second brings in more pages that do not fit.
- A new role, a search tool or a machine check for the line: none can tell whether a moment applied.

## Consequences

- Builders and reviewers spend a few searches at these moments. Small work that meets no moment gains no step and no line.
- A second fix without the line gets a `blocking` verdict.
- The rule depends on the reviewer to notice a moment that the builder missed. No tool checks it.
- The brief templates carry a short form, because a builder may have neither a charter nor the skill. A change to the component needs a look at both templates.

## Where it runs

- [Orchestrate work](../../template/agents/skills/orchestrate-work/SKILL.md), its [fix loop](../../template/agents/skills/orchestrate-work/references/briefs.md#fix-loop), [builder brief](../../template/agents/skills/orchestrate-work/assets/builder-brief.md) and [reviewer brief](../../template/agents/skills/orchestrate-work/assets/reviewer-brief.md).
- [Review work](../../template/agents/skills/review-work/SKILL.md), the [builder charter](../../template/agents/roles/builder/ROLE.md) and the [reviewer charter](../../template/agents/roles/reviewer/ROLE.md).
- [Tests](../../tests/test_look_it_up.py).
