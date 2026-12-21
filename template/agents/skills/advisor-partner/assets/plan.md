---
title: <short title of the objective>
status: draft
mode: <advise|brief|implement|explain>
skill: advisor-partner
intensity: <long|hardcore|extreme>
created: <YYYY-MM-DD>
updated: <YYYY-MM-DD>
items: []
---
# Advisor plan: <short title>

Use [plan storage](../references/components/advisor-plan.md) for privacy, updates and status.

## Objective
<The user's words, quoted.>

## Outcome picture
The user's answers to the two open outcome questions, recorded verbatim.
Purpose: <what they will use it for, and what tells them it succeeded>
Picture: <what the finished result looks like>

## Clarifications
| Id | Question | User's answer (verbatim) |
|---|---|---|
| <A1> | <question and its readings a), b), c)> | <the user's words> |

## Terms
Settled terms to carry to the orchestrator, who owns the glossary. One row per term; meanings only, no implementation detail.
| Term | Meaning | Source answer id |
|---|---|---|
| <canonical term> | <what it means in this project> | <A1> |

## Decisions
| Id | Question | Choice | Rejected (why) | Reasons | Lens | Confidence | Consequence |
|---|---|---|---|---|---|---|---|
| <B1> | <question> | <the user's choice> | <the options not chosen, and why> | <why> | <Evaluation Lens in one line> | <high, medium or low, and what would settle it> | <what it commits the project to> |

## Advisor-decided
Record discretionary choices and any explicitly delegated blueprint detail, naming the delegation. The user may veto them at Confirm. Method picks at hardcore and extreme belong in Decisions.
- <choice and reason>

## Sources
| Entity | Source | Date | Version |
|---|---|---|---|
| <library, tool, standard, product or named idea> | <link or file> | <YYYY-MM-DD> | <version the source covers> |

## Scope
- <what the work covers>

## Non-goals
- <what it does not cover>

## Success criteria
1. <criterion>. Check: `<command>`. Expected: <result>.

## Cases
<Material cases or declined offer at long. Follow [cases and delivery](../references/delivery.md).>

## Grill evidence
<At hardcore or extreme: family or question ID → user answer; candidate methods and explanations; baseline, comparative check and results; each item's kill criterion and fallback; explicit Method Confirm picks. At extreme add the blueprint and adversarial stress-test result.>

## Implementation
<Brief or Implement only.>
- <choice>
- Agent or model per role: <slot>: <agent or model (tier); or UNCONFIRMED>
- Review-round backstop: <from the quality-level decision table>
- By delivery item: <kill criterion, fallback and evidence that triggers it>
- Quality: <prototype | usable | solid (or "default, not chosen") | polished>; deadline: <YYYY-MM-DD or "no deadline">
- Parallelism level: <confirmed level and whether per-lens reviews run in parallel>
- Lenses: <confirmed lens slugs>
- Added lenses: <lens slugs explicitly added at Confirm, or none>

## Resume
Point to files, never copy; no secrets; mark any omission `[omitted: <kind>]`.
- Phase and round: <phase, round n>
- Topic letters used: <A, B>
- Open questions: <id, date asked, wording; or "none">
- Next question or step: <what comes next>
- In flight: <pointers only: pull requests, branches, agents, briefs>
- If/then: <if the user answers X, then do Y>

## Todo
Weights sum to 100, set at Confirm, and a line counts toward completion only with evidence; the `progress-report` skill reads this section.
- [ ] <weight>% <task> (<item id or pull request link>) — evidence: <merged pull request with green CI, or delivered file>

## UNCONFIRMED points
- <point, its evidence and who must confirm it; or "none">

## Risks accepted and disagreements
Each risk the user accepted, or verdict they overrode, in their words.
| Id | Risk or disagreement | The user's words (verbatim) |
|---|---|---|
| <R1> | <the named risk or the disagreement> | <the user's words, or `[omitted: <kind>]`> |

## Accepted defects
Use the [quality-level decision table](../references/components/quality-levels.md) to decide which findings to record.
| What | Severity | Why accepted | Workaround | Paydown |
|---|---|---|---|---|
| <what the defect is> | <severity> | <why it is accepted> | <workaround or none> | <when or how it will be fixed> |
