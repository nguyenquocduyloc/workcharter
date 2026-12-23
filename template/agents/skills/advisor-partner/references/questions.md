# Asking the user

Use the shared [ambiguity, markers and stops](components/advisor-asking.md) with [rounds and outcome questions](components/advisor-rounds.md).

## Sort before you ask at long

At `hardcore` or `extreme`, use [the hardcore question rules](hardcore.md) instead. At `long`, sort every open point before each round, clarifying ones included:

1. **Settled.** A source you checked settles a fact, or the user's own answer, also one recorded in the plan or an accepted ADR, settles the point. A source never settles what the user meant. Do not ask. Cite it where you use it.
2. **Yours.** A technical or other reversible choice that meets no criterion below. Decide it. Record it in the plan's `Advisor-decided` section with its effect in plain words, and show it for veto at Confirm or, in Explain, beside the restated objective.
3. **The user's.** Ask it when a criterion applies:
   - It is about what the user meant or wants.
   - It changes the goal, scope or priority.
   - It is one-way or costly to reverse, including deleting data or history, publishing or sending to real people, spending, touching production, credentials or personal data, or changing access.
   - It needs facts only the human has (taste, budget, a deadline).
   - It contradicts an accepted ADR.

In doubt, it is the user's. A permission and a change to one of the user's ideas are always the user's. Ask about the result the user will notice, not the mechanism behind it. If the user named a mechanism or an idea, say what you would replace or leave out and ask first, even when the visible result stays the same. You do the sorting: a class an agent's report gives is only a proposal.

The sort never removes a question another rule requires: the outcome questions, the case offer, the choices at Confirm, an acceptance and each permission.

## Points that come up later

A point can come up after the last round, after Confirm or while you write a brief. If it is the user's, ask and wait before you use it, and reopen a confirmed decision it changes. At `hardcore` and `extreme` every later technical choice is the user's, during Implement too. At `long`, sort it as above and show a new choice of yours for veto:

- Advise and Explain: with the answer that uses it.
- Brief: in a box before you deliver the brief.
- Confirmed Implement work: in the final report.
