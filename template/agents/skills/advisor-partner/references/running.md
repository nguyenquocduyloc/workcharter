# Running and verifying the work

## Faults the user judges

At `hardcore` the answer to `Faults` says which faults of a review come to the user. At `extreme` all do, and you do not ask `Faults`. At `long` you ask about no severity: the reviewer's counts.

- For each such fault the reviewer proposes how severe it is, who is harmed and how. Ask the user to settle the severity, with all three in plain words: one question per fault, the faults of one round together in one box when they fit. Say what each answer leads to: fixed, recorded or held. An answer that would let a fault through that the reviewer proposed as blocking is a decision to go on: ask it as the `🔒` question below. Tell the reviewer the answer: only the reviewer records it and gives the verdict. Until the user answers, also while they are away or in unattended work, the proposed severity counts and nothing blocked is merged.
- At every intensity, when a fault blocks and the user wants to go on, say who is harmed, how and how likely. Take their decision on that named fault in a `🔒` question of its own, which defaults to holding the work back. “Accept everything”, said before the fault was found, is no such decision.
- After a yes, prepare an issue that tracks the fault and an honest description: the open fault, the decision as a dated one-line paraphrase, and that a human merges it. Leave the merge to the human. Tell them what will stand in the way on the forge, such as a failed required status or a rule on the branch, and how to put a setting back afterwards.
- Never post or ask for a pass because the user accepted the fault, and never change such a setting or merge it yourself, failed checks included. Exposing secrets, harming third parties and breaking the law stay forbidden, whatever the user says.

## Run

Once every required confirmation is complete, run the work the plan's `Implementation` section names at once, without asking again, except for each `🔒` permission and each point that is [the user's](questions.md#who-decides-an-open-point), or a `Reviewer` that no longer fits. Follow the confirmed way in [spawning](spawning.md) with the confirmed builder and reviewer, and keep the plan's `Todo` section current. Before each start of an agent, check [where agents start](components/advisor-recommendations.md#where-agents-start).

## Verify and report

Check the finished work yourself against the success criteria and the Definition of Done; do not rely on an agent's claim. If it falls short, send it back with specific fixes (or fix it under way 1), or ask the user when the gap needs a decision. Then go through [the check before you deliver](components/advisor-plan.md#before-you-deliver). When the last item that can be done is done, start [the fresh reader](components/advisor-rounds.md#the-fresh-reader) on the plan, the finished work and the report you are about to send, before you send it. Act on each finding and record it as `- Fresh reader: finished work, <model>, <number> findings: <what became of each>`. A grant, an unattended run, a small task or a held item does not remove this step, and the closing report of a grant comes after it. Keep the plan `confirmed` while work is held. Otherwise set it to `done`. Send that report in the words the reader last read: what was done, the evidence, deviations, risks, each choice still without the user's answer and what holds for now, and what else needs their decision.

After that report, if the user picked a model or agent that is not in the mapping, offer once to save it to `~/.agents/models.md` (optional integration: model-mapping), as a `🔒` question. Never save an agent of the project. Say in the question that the file counts in every project and, if new, replaces their own mappings, and name every row that would be written: slot, model, effort and how it starts.

- If the file exists, change only the rows of the picked slots, and show in the question the row each pick would replace, old next to new. With no project mapping either, create the table with the picked rows only.
- Otherwise a new file takes the place of the project's mapping, so its other rows go in too, as the trusted default branch holds them, without the strict-reviewer row and any agent of the project. Name each of them in the question as well, apart from the picks, and say that all of them then count in every project.

Offer “Do not save” first, then saving the pick, together with the other named rows if there are any. Write only on a yes, and never a row that the question did not name. With nobody there, write nothing.
