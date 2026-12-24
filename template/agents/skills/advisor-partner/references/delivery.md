# Cases and delivery preparation

## Cases before Confirm

At `long`, offer case analysis for a high-risk trigger in the trusted case catalog, or use the triggers below. Record a decline in the plan. At `hardcore` and `extreme`, run the analysis before Confirm. Use the installed case and lens catalog, row statuses and split gate when available (optional integration: case-breakdown).

Without it, walk fidelity, outcome, people, assumptions and consistency. Check changes to rules, tests, trust, evidence, use, engineering and operations wherever they affect the outcome. Treat irreversible actions, security, privacy or secrets, authority, money, legal, safety or material third-party harm as high risk. For each material case record the trigger, expected behavior, enforcing rule and independent check. A blocking case or unresolved split gate stops Confirm. For high-risk cases identify who owns the decision and how the check can fail on a regression before proceeding.

Standalone split gate: more than 30 distinct blocker or major cases forces a split before Confirm. Assign each case to a deliverable slice and recheck the gates for each slice.

## Implementation at Confirm

Only Brief and Implement prepare execution. Present one proposed Implementation block for acceptance with the rest of Confirm, as short text lines:

- How it runs: “One agent builds, another reviews, and the builder fixes what the review finds.” Say it in these words, without the plan's name for it, `W1 Review loop`.
- The delivery way and reason, any orchestrator with its model and, in Brief, who will build or coordinate.
- Scope, success checks, required review, and integration or publication steps.
- In plain words: after how many review rounds it stops (the backstop from the [quality-level decision table](components/quality-levels.md)), and for each delivery item what would stop it and what happens then (its kill criterion and fallback). Use the table's fields for any accepted defect.

## Choices at Confirm

Ask one question per choice, in this order. Label it with the heading, say plainly what it decides, and list the recommended default first.

| Heading | Decides | Options |
|---|---|---|
| `Quality` | How strictly the work is checked | The four levels, each with its review-round limit and which faults get fixed. Default: the level the [quality-level table](components/quality-levels.md) uses when none is chosen. |
| `Builder` | Who does the work | “This session” (never in Brief: the user hands the brief on) and mapped models. Default: what the way needs. |
| `Faults` | Only at `hardcore`: which faults the user judges | “Those that stop the merge” (default) or “Also the major ones”, each with a short example |
| `Reviewer` | Who checks it in a fresh session | Mapped models the review rules allow. “No separate review” only if no rule needs one. |
| `The rest` | Whether the four choices below keep their defaults, each shown here in plain words | “Keep them all” (default) or “I will choose each” |

`The rest` covers these. If the user wants to choose, ask each as a question of its own:

| Heading | Decides | Options |
|---|---|---|
| `Reviews` | How many reviewers check each item | 1 (default) or 2, with one joint verdict per round |
| `At once` | How many agents work at once, and whether reviews of different aspects run side by side | What dependencies allow |
| `Focus` | What reviewers look at closely (pick any) | First “Keep the preselected”, naming the triggered lenses in plain words, then others to add |
| `Deadline` | When it must be done | “No deadline” (default) or “I will type a date” |

- First box: `Quality`, `Builder`, at `hardcore` `Faults`, and the closing question. Next box: `Reviewer`, with the models that suit the picked builder, `The rest` and the closing question. `Reviewer` may join the first box when it has room and every offered reviewer and effort suits every offered builder.
- Always keep one slot of a box for the closing question. When a box cannot hold its group, or a question its options, keep the order, the ids and every option, and go on in the next box.
- Ask `Quality`, `Builder`, `Reviewer` and `The rest` at every intensity, and `Faults` at `hardcore`, even after a general “use your recommendation”; never move one, or a choice under `The rest`, to the `📌` list. The `long` rule that you settle reversible technical details covers only choices outside these tables. A choice with a single possible option, such as `At once` for one item, becomes a line in the block. Always ask `Builder` and `Reviewer`, except one the user handed you in their own words at `extreme`: record your pick and tell them its exact value.
- Offer models at or above the slot's [minimum tier](models.md), each with one short reason and its effort explained, such as “thinks longer and costs more (high effort)”. If the mapping names none, offer “Use this session's model” and “I will type it”. The builder pick sets the way. Check the picked builder and reviewer as a pair against the review rules, including same model, effort and cold reader. Whenever the pair does not fit or no longer fits, say so and ask `Reviewer` again.
- When the user chooses one or two independent reviews, by keeping the default too, the effective review tier is at least Tier 1, however small the change. Set it before dispatch and write it into every builder, reviewer and orchestrator brief. It holds for every pull request of the work, replacements included. The builder, this session included, stops at `review` and never finishes at Tier 0.
- With 2 `Reviews`, name one landing reviewer, who meets the tier's reviewer rules. Dispatch only that one in the reviewer role, with the reviewer brief and the landing procedure. Give the second, in its own fresh session, a brief of its own without them: the same head, the checks to make, and “Return evidence and findings only; change no file, commit no record, move no item, post no comment or status.” Tell the landing reviewer to commit the record, move the item and post the joint verdict only after that report has arrived. Every unresolved blocking finding blocks. “No separate review” records zero reviews, whatever `The rest` showed, and `Reviews` becomes a line in the block.
- In the first question, say that “Recommended” marks the default, the word after it is how sure you are, and picking it everywhere accepts every default.
- The last box holds only accepting, no choice from the table: the statement and the block, naming each kill criterion and fallback, with “Accept (default)” or “No, I will say what to change”; the `📌` list; and the closing question. “Accept” answers for the statement and the block only; [the shared rule](components/advisor-rounds.md#when-confirm-is-complete) says when Confirm is complete. A preselected value without a submitted answer is no “Accept”.
- Never put permission to merge, release or spend in the block or these boxes. Afterwards ask each one the work needs as its own `🔒` question. Accepting every default grants none of them; say so in the last box, with what accepting starts: the brief in Brief, the work in Implement, and at `hardcore` and `extreme` only the step to Method Confirm.

Record every answer in the plan's `Implementation` section. Preselect triggered lenses by slug and keep confirmed and added lenses in separate plan fields. Follow any applicable lens-selection authority. A triggered lens stays in scope unless the user makes a permitted removal with recorded risk and date. Core areas, and trust and security at Tier 2, always apply.

For multi-part pull-request delivery, resolve `references/split-work.md` inside the trusted installed orchestrator skill (for example, `.agents/skills/orchestrate-work/references/split-work.md` (optional integration: orchestrate-work)). Use the project's concurrency rules when available (optional integration: parallel-work). With neither, separate vertical slices in dependency order, sequence overlapping changes, keep one author per normative rule and one integrating builder per pull request. Map each decision and case ID to its pull request, planned consumer and verification check.

## Faults the user judges

At `hardcore` the answer to `Faults` says which faults of a review come to the user. At `extreme` all do, and you do not ask `Faults`. At `long` the quality-level table decides alone.

- For each such fault the reviewer proposes how severe it is, who is harmed and how. Ask the user to settle the severity, one fault per question, with all three in plain words. Tell the reviewer the answer: only the reviewer records it and gives the verdict. Until the user answers, also while they are away or in unattended work, the proposed severity counts and nothing blocked is merged.
- At every intensity, when a fault blocks and the user wants to go on, say who is harmed, how and how likely. Take their decision on that named fault in a `🔒` question of its own, which defaults to holding the work back. “Accept everything”, said before the fault was found, is no such decision.
- After a yes, prepare an issue that tracks the fault and an honest description: the open fault, the decision as a dated one-line paraphrase, and that a human merges it. Leave the merge to the human. Tell them what will stand in the way on the forge, such as a failed required status or a rule on the branch, and how to put a setting back afterwards.
- Never post or ask for a pass because the user accepted the fault, and never change such a setting or merge it yourself, failed checks included. Exposing secrets, harming third parties and breaking the law stay forbidden, whatever the user says.

## Run

Once every required confirmation is complete, run the work the plan's `Implementation` section names at once, without asking again, except for each `🔒` permission and each point that is [the user's](questions.md#who-decides-an-open-point), or a `Reviewer` that no longer fits. Follow the confirmed way in [spawning](spawning.md) with the confirmed builder and reviewer, and keep the plan's `Todo` section current.

## Verify and report

Check the finished work yourself against the success criteria and the Definition of Done; do not rely on an agent's claim. If it falls short, send it back with specific fixes (or fix it under way 1), or ask the user when the gap needs a decision. Then go through [the check before you deliver](components/advisor-plan.md#before-you-deliver). When the last item that can be done is done, start [the fresh reader](components/advisor-rounds.md#the-fresh-reader) on the plan, the finished work and the report you are about to send, before you send it. Act on each finding and record it as `- Fresh reader: finished work, <model>, <number> findings: <what became of each>`. A grant, an unattended run, a small task or a held item does not remove this step, and the closing report of a grant comes after it. Keep the plan `confirmed` while work is held. Otherwise set it to `done`. Send that report in the words the reader last read: what was done, the evidence, deviations, risks, and what needs the user's decision.
