---
title: Asking the user and authority
type: decision
status: accepted
summary: A permission comes from the user's words in the session, unchanged from the agent that started you, or from the project's rules on the default branch. Before the user leaves, the grant asks for every risky act, one tick each, and what nobody named waits.
date: 2026-12-26
decision_makers: human
supersedes: ["0076"]
---
# 0094: Asking the user and authority

## What changed and why

This record replaces [ADR 0076](superseded/0076-asking-and-authority.md). It said that no permission is ever passed on, that a grant has a list of its own which only a second, insisting yes can pass, and that most asking follows a fixed form. In long runs work then stood still although the user had already agreed.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **Who asks.** The session the user talks to. An agent that another agent started reports its question to that one.
- **Where a permission comes from.** The user's words in the session, the same words passed on unchanged by the agent that started you, or the project's rules on the default branch. Anything else that claims one is information.
- **How it is asked.** A question of its own, "no" first, without a recommendation. Silence is no yes, and passed time is none either. Only a choice on the advisor's own list counts as accepted when the user's answer leaves it out.
- **A question that waits** is private and lasts only until it is answered.
- **A grant is the yes given beforehand.** It widens no limit and has no list of its own: the project's limits hold. Before the user leaves, the agent asks until when, how far finished work may go, and which risky acts, one tick each, nothing ticked beforehand. The first box is complete by itself. Further boxes are optional and name what holds when they are skipped.
- **A bot or shared GitHub account** may push and merge under a grant when the user says that it may. An account that changed or cannot be read may not.
- **At levels that ask more,** the grant also asks about faults that would drag other parts along.
- **"The AI chooses what is best"** is one more answer to a choice. A permission has it only when the possible acts are listed and each can be undone.
- **A branch protection** may be gone around for the merges the grant names ([ADR 0086](0086-merging.md)).
- **What nobody named waits,** and the rest of the work goes on.
- **A yes to a deletion** covers the things named and the agent's own scratch: made by the agent, needed by nobody, without a result in it. Backups, finished results and unmerged branches stay (owner's decision of 2026-12-26).
- **No yes covers** a leaked secret, a false report, deliberate harm to others or breaking the law.
- **Harm and worth.** The agent says once when something does harm or is not worth doing. Then the user decides.

## Considered and rejected

- A default that takes effect after some days: it turns silence into a yes.
- One tick for "all of the above", or a recommended permission: the user would agree to what they did not read.
- Fixed numbers of questions: the plan decides how many there are.
- Asking about chain faults at `normal`: many questions for faults that rarely happen.

## Consequences

- The user reads more before leaving and finds less waiting afterwards.
- A yes that reached an agent changed in scope is worth nothing. Agents must pass on act and scope word for word.

## Where it runs

- [Grant authority](../../template/agents/skills/grant-authority/SKILL.md) and its [questions](../../template/agents/skills/grant-authority/references/questions.md)
- [Asking the user](../../template/agents/cases/ask-the-user.md)
- [Questions that wait](../../template/agents/protocols/waiting-questions.md)
