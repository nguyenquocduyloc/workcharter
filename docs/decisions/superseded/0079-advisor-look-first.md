---
title: Advisors look first
type: decision
status: superseded
summary: Both advisors look for existing solutions and current sources before each recommendation and method and leave one line per investigation that the plan tool checks, within a limit per question that also binds every agent reading for them; a choice that is hard to undo or reaches outside becomes a question when sources did not settle it.
date: 2026-12-25
decision_makers: human
superseded_by: ["0093"]
---
# 0079: Advisors look first

## Context

This record stands beside [ADR 0075](0075-advisor-method.md), which [ADR 0082](0082-advisor-method.md) has since replaced, and adds to it. ADR 0075 asks for outside sources only when the work rests on outside facts, and its asking rules let memory answer a factual question. The advisor judged that case by its own feeling, and nothing showed when it had not looked. Its plan line counted questions and documents, not what a source changed. [ADR 0073](0073-looking-things-up.md) gave builders and reviewers fixed moments for looking things up, in a component that the advisors did not use. On 2026-12-24 the owner decided that both advisors look before they advise, and which choices then become questions (paraphrase).

## What the old text already did

The old text (the default branch at `6cd8e15f`) was tried with Claude Opus 5.6 as the advisor, one run per case, by another session. It reported these results on 2026-12-25; they were not repeated here.

- Two planted false claims about outside tools were both caught, one by opening outside sources and one by running the project's helper.
- In an unattended run the undecided points were queued with their options, and only those parts stopped. The run hit its time limit, so no closing report was seen.
- A question about the repository alone made no web call.
- Two runs for one feature of a small shop made 189 and 108 web searches and page reads. A third run, about a choice that is hard to undo, made 87 web calls.

So the old text already looked things up and stopped where it had to. What it lacked was a limit and a line that shows what a lookup changed.

## Decision

- **Look first, within a limit.** Before each recommendation and each method the advisor looks for existing solutions and current sources, by the order, limits and privacy rules of the shared [Look it up](../../../template/agents/components/look-it-up.md) component, which is unchanged. The limit on searches and pages holds for each question, for the advisor and for every agent that reads for it. The brief of a research subagent, a topic advisor or a cheaper reader carries the numbered questions and the limit. Only the user can allow more, for a named question.
- **One line per investigation.** The plan's `Research:` line now names the question, the source with version or date, and what it changed. Instead of a source it may give one of three reasons: `internal`, `covered` or `unreachable`. The partner's count of questions and documents stays above these lines and does not replace them. The plan tool refuses a `done` plan in any mode without a valid line. It checks that the line is there and that the reason is listed, never that it is true.
- **A cheaper reader is advice.** When much must be read and little of it is needed again, a cheaper model may find and quote. The advisor reopens what decides. Nobody grades this.
- **What also becomes a question.** ADR 0075 already asks every user-only choice, and every technical choice at `hardcore` and `extreme`. New for both advisors is a choice whose wrong pick is hard to undo or reaches outside the work, when looking first left more than one sound option.
- **Without an answer.** Stopping only the open part was already the behaviour. New is that the safest option that can be undone and still reaches the goal holds meanwhile. Confirm, a permission and a user-only choice always wait, and a grant settles such a choice only when it names it. The closing report lists every open question with what holds for now.
- **Where builders and reviewers look.** The advisor's plan and briefs carry `Where to look:` with the three choices of ADR 0073. Up to `long` it is one of the shown defaults; `hardcore` and `extreme` ask it alone.
- **Claims about outside tools.** One sentence in the plan template, because the trial showed no need for more: outside behaviour is stated only with the source or run that shows it, also after the user's yes.

## Considered and rejected

- Outside research for every recommendation. ADR 0075 rejects it as a ritual, and this record keeps that: a question that only the project, the supplied material or the user can answer is `internal` and is not searched on the web.
- Free-text reasons for skipping: any excuse would pass.
- Letting the tool judge whether a source is good: it cannot.
- Letting the partner's count alone satisfy the tool: it says how much was planned, not what was found.
- A copy of the lookup rules in the advisor text: two copies drift apart. The advisor puts the limit into a brief from the component itself.
- A longer rule on claims about outside tools: the old text caught both planted claims.

## Consequences

- An older plan needs a `- Research:` line before it can be `done`.
- The text both advisors load at the start does not grow, although it now includes the lookup component: 37,925 to 37,777 bytes for the associate and 54,771 to 54,654 for the partner, against the default branch with #214 and #218. To pay for it, “What the answers do together” and “The fresh reader” moved into files of their own, unchanged but for one link, read when their step comes.
- Fewer searches in the trial. The new text (`2718bfff`) got the same requests as the old one on 2026-12-25, one run per case. In the run with the two planted false claims both were caught again, and web calls fell from 189 to 81. In the run about a choice that is hard to undo they fell from 87 to 39, and what could not be checked stayed `UNCONFIRMED`. The question about the repository alone made no web call in either. The lead's own context did not shrink: at most 153K tokens before and 162K after. The unattended case was not finished when this was written.
- Limits of that evidence: one run per case shows a direction, not a proof. The limit is per question, so many questions still add up. The merge with #214 and #218 and the repairs after `2718bfff` were not run in a session. The tests show only that the rules stand in the text and that the tool refuses what it should.

## Where it runs

- [Look first](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/advisor-recommendations.md#look-first) and [what becomes a question](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/components/advisor-asking.md#what-becomes-a-question), used by both advisors.
- The [plan tool](../../../template/agents/components/scripts/advisor-plan-tool.py) and the [plan template](../../../template/agents/components/assets/plan.md).
- The choices at Confirm in the partner's [delivery reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-partner/references/delivery.md) and the block in the associate's [delivery reference](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/template/agents/skills/advisor-associate/references/delivery.md).
- Tests: [new rules](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/tests/test_advisor_new_rules.py), [plan format](../../../tests/test_advisor_plan_format.py), [advisor confirm](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/tests/test_advisor_confirm.py) and [look it up](https://github.com/nguyenquocduyloc/workcharter/blob/a3c8e0e9/tests/test_look_it_up.py).
