---
title: Advisors look first
type: decision
status: accepted
summary: Both advisors look for existing solutions and current sources before each recommendation and method and leave one line per investigation that the plan tool checks; a choice becomes a question when a wrong pick is hard to undo or reaches outside and sources did not settle it.
date: 2026-12-25
decision_makers: human
---
# 0079: Advisors look first

## Context

This record stands beside [ADR 0075](0075-advisor-method.md), which stays current and unedited, and adds to it. ADR 0075 asks for outside sources only when the work rests on outside facts, and its asking rules let memory answer a factual question. The advisor judged that case by its own feeling, and nothing showed when it had not looked. Its plan line counted questions and documents, not what a source changed. [ADR 0073](0073-looking-things-up.md) gave builders and reviewers fixed moments for looking things up, in a component that the advisors did not use. On 2026-12-24 the owner decided that both advisors look before they advise, and which choices then become questions (paraphrase).

## Decision

- **Look first.** Before each recommendation and each method the advisor looks for existing solutions and current sources, by the order, limits and privacy rules of the shared [Look it up](../../template/agents/components/look-it-up.md) component, which is unchanged. For an advisor every recommendation and method is a moment.
- **One line per investigation.** The plan's `Research:` line now names the question, the source with version or date, and what it changed. Instead of a source it may give one of three reasons: `internal`, `covered` or `unreachable`. The partner's count of questions and documents stays above these lines and does not replace them. The plan tool refuses a `done` plan in any mode without a valid line. It checks that the line is there and that the reason is listed, never that it is true.
- **A cheaper reader is advice.** When the place is unknown after one quick lookup, or much must be read and little of it is needed again, a cheaper model may find and quote. The advisor reopens what decides. Nobody grades this.
- **What becomes a question.** A choice whose wrong pick is hard to undo or reaches outside the work, and that sources did not settle. User-only choices are always asked, and `hardcore` and `extreme` ask every technical choice as before.
- **Without an answer.** The safest option that can be undone and still reaches the goal holds, within the scope and the user's own picks. If there is none, only that part stops and the user is told. Confirm, a permission and a user-only choice always wait. A grant settles a choice that is hard to undo, reaches outside or is user-only only when it names it. The closing report lists every choice still open.
- **Where builders and reviewers look.** The advisor's plan and briefs carry `Where to look:` with the three choices of ADR 0073. Up to `long` it is one of the shown defaults; `hardcore` and `extreme` ask it alone.
- **Claims about outside tools.** A plan states outside behaviour only from docs, source or a run for the version in use. Accepting a plan confirms choices, never an unchecked fact.

## Considered and rejected

- Outside research for every recommendation. ADR 0075 rejects it as a ritual, and this record keeps that: a question that only the project, the supplied material or the user can answer is `internal` and is not searched on the web.
- Free-text reasons for skipping: any excuse would pass.
- Letting the tool judge whether a source is good: it cannot.
- Letting the partner's count alone satisfy the tool: it says how much was planned, not what was found.
- A copy of the lookup rules in the advisor text: two copies drift apart.

## Consequences

- An older plan needs a `- Research:` line before it can be `done`.
- The text both advisors load at the start does not grow, although it now includes the lookup component: 37,888 to 37,823 bytes for the associate and 54,898 to 54,819 for the partner. To pay for it, “What the answers do together” and “The fresh reader” moved into files of their own, unchanged but for one link, read when their step comes.
- Not measured: no trial with real sessions has compared the old and the new text. The tests show only that the rules stand in the text and that the tool refuses what it should.

## Where it runs

- [Look first](../../template/agents/components/advisor-recommendations.md#look-first) and [what becomes a question](../../template/agents/components/advisor-asking.md#what-becomes-a-question), used by both advisors.
- The [plan tool](../../template/agents/components/scripts/advisor-plan-tool.py) and the [plan template](../../template/agents/components/assets/plan.md).
- The choices at Confirm in the partner's [delivery reference](../../template/agents/skills/advisor-partner/references/delivery.md) and the block in the associate's [delivery reference](../../template/agents/skills/advisor-associate/references/delivery.md).
- Tests: [new rules](../../tests/test_advisor_new_rules.py), [plan format](../../tests/test_advisor_plan_format.py), [advisor confirm](../../tests/test_advisor_confirm.py) and [look it up](../../tests/test_look_it_up.py).
