---
title: Advisor method
type: decision
status: accepted
summary: Each advisor is five limits, one short entry page and pages for special cases. The user picks how much is asked, from normal over guided to hardcore and extreme, and gates and forms have become suggestions.
date: 2026-12-26
decision_makers: human
supersedes: ["0079", "0082", "0083"]
---
# 0093: Advisor method

## What changed and why

This record replaces [ADR 0082](superseded/0082-advisor-method.md), [ADR 0079](superseded/0079-advisor-look-first.md) and [ADR 0083](superseded/0083-advisor-merge-word-and-briefs.md). Before its first question an advisor read 14 files with about 8,700 words (partner) or 9 files with about 6,200 words (associate). In six trials none followed the opening lines until they stood in the entry file itself. Many rules had no harmful case behind them, and each cost questions and attention.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **Two skills, one short entry page each.** The associate is for everyday work, the partner for large, uncertain or costly decisions. The five limits are binding, the rest is a suggestion. A page opens only when its case comes up, and every skill works installed alone.
- **The user picks how much is asked.** `advisor-partner`: `normal` (default) asks very little and settles nearly everything; `guided` asks in detail what the user wants and settles the technical part; `hardcore` asks about the technical part too; `extreme` plans together with the user and looks for whatever could make the plan fail. `advisor-associate`: `normal` (default) and `thorough`. The old `long` is the partner's `normal` and the associate's `thorough`.
- **At `guided`** the user decides real choices about what people see, pay, agree to, must do or lose, and what binds them later. The advisor settles the rest and lists it. One part is the lead agent's decision, not the owner's: no opening question that the request already answers.
- **From `hardcore` on,** the first technical question offers once to settle all technical choices. What `guided` asks, and everything that touches money, private data, access or permanent loss, is still asked.
- **At `normal`** a clear request is done without a box, and the advisor's own choices are shown.
- **Fresh reader, trial, second opinion, plan file and other advisors** are used when they pay, not at fixed points. Below `hardcore` other advisors come only on clear words.
- **Looking things up** follows the one shared page. A missing line about it is no fault.
- **The user can hand over the work.** Then the advisor settles what is left and asks one joint question about going public, cost, private data and deletion when one comes up.
- **Permissions** may be passed on unchanged ([ADR 0086](0086-merging.md)), also to an orchestrator that an advisor started. ADR 0083 forbade that.
- **A second opinion has two sides,** the one who asks and the one who answers. The limits "decide, build, merge and edit nothing" bind only the second.

## Considered and rejected

- One advisor skill instead of two: the light one is the cheaper habit for small work.
- Keeping every gate and shortening the words: the number of steps is the cost.
- A plan tool that refuses a plan for its form: it made agents fill in forms.

## Consequences

- More depends on judgement. It goes wrong when the user finds a choice about data, access or money only in the result, or when a permission is taken from a file.
- Text tests on these pages are gone. They cannot show that an agent keeps a rule. A test on the five limits in the entry pages stays.

## Where it runs

- [Partner](../../template/agents/skills/advisor-partner/SKILL.md), [associate](../../template/agents/skills/advisor-associate/SKILL.md) and [second opinion](../../template/agents/skills/second-opinion/SKILL.md)
- [Plan page](../../template/agents/components/advisor-plan.md) and its [tool](../../template/agents/components/scripts/advisor-plan-tool.py)
- [Limits test](../../tests/test_rules_installed_alone.py)
