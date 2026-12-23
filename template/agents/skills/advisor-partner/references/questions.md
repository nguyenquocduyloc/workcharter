# Asking the user

Use the shared [ambiguity, markers and stops](components/advisor-asking.md) with [rounds and outcome questions](components/advisor-rounds.md). This file says, for every intensity and every phase, who decides an open point, whether you wait and where the user sees it. No other file repeats it, and the rules that go before it are named under [what goes first](#what-goes-first).

## Who decides an open point

Sort every open point before each round, clarifying ones included. Sort a point that comes up later the same way: after Confirm, while you write a brief and while the work runs.

1. **Settled.** A source you checked settles a fact, or the user's own answer, also one recorded in the plan or an accepted ADR, settles the point. A pick settles a detail only when it leaves no other choice for that detail. A source never settles what the user meant.
2. **The user's.** One of these criteria applies:
   - It is about what the user meant or wants.
   - It changes the goal, scope or priority.
   - It is one-way or costly to reverse, including deleting data or history, publishing or sending to real people, spending, touching production, credentials or personal data, or changing access.
   - It needs facts only the human has (taste, budget, a deadline).
   - It contradicts an accepted ADR.
   - At `hardcore` or `extreme`, it is a method or a technical choice, however small or easy to reverse.
3. **Yours.** A technical or other reversible choice inside your role that meets no criterion above.

In doubt, it is the user's. A permission and a change to one of the user's ideas are always the user's. If the user named a mechanism or an idea, say what you would replace or leave out and ask first, even when the visible result stays the same. You do the sorting: a class an agent's report gives is only a proposal.

## What goes first

These rules go before the sort, at every intensity:

- **A question another rule requires** is asked as that rule says, such as the outcome questions, a question family, the case offer, the second opinion, the choices at Confirm, an acceptance, Method Confirm and each permission.
- **A run under a grant** the user gave you in this session (optional integration: grant-authority): follow its rules. Decide a reversible detail yourself, a technical one included, log it, go on, and name it in the final report. These stay held for the user unless the grant names them: a change to the goal, the scope or anything the user picked or named, a new action, a permission, and whatever is one-way or costly. Go on with the work that does not depend on them.
- **One reading left.** When the [one lookup](components/advisor-asking.md#ambiguity) leaves exactly one reading of what the user meant, record it as `UNCONFIRMED` and show it at Confirm, or after Confirm where the table below shows your own choices.
- **A rule that says to act and tell the user**, such as moving up a way or replacing a model below its minimum tier: do that. A method the user picked still changes only with their answer.
- **A blueprint detail the user handed you** at `extreme`: [decide it](extreme.md#co-design-the-execution-blueprint).

## What you do with it

- **Settled:** do not ask. Cite it where you use it.
- **The user's:** ask, and wait for the answer before you use the point, in every phase, Run included. Reopen a confirmed decision it changes. At `long`, ask about the result the user will notice, not the mechanism behind it. At `hardcore` and `extreme`, also follow [the hardcore question rules](hardcore.md).
- **Yours:** decide it. Record it in the plan's `Advisor-decided` section with its effect in plain words and [where the user saw it](components/advisor-plan.md), and show it for veto:

| It comes up | The user sees it |
|---|---|
| Before the user accepts | In the `📌` list at Confirm or, in Explain, beside the restated objective |
| Later, in Advise or Explain | With the answer that uses it |
| Later, in Brief | In a box before you deliver the brief |
| Later, in Implement | In the final report |

## Before you deliver

Do this in every mode before you deliver the advice, the explanation, the critique, the brief or the final report, and again after each change to it. Go line by line through it and through the plan. Each choice, limit, check and step needs one of these:

- an answer of the user that names it or leaves no other choice,
- a checked fact, or
- an `Advisor-decided` line that says where the user saw it. It may name the message you are about to send only where the table above allows that message, and only when the choice itself stands in it.

Being in the plan is not enough. Sort what has none of these, then ask about it or show it as above, in as many boxes as it takes.
