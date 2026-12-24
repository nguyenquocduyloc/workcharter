# Cases and delivery preparation

## Cases before Confirm

At `long`, offer case analysis for a high-risk trigger in the trusted case catalog, or use the triggers below. Record a decline in the plan. At `hardcore` and `extreme`, run the analysis before Confirm. Use the installed case and lens catalog, row statuses and split gate when available (optional integration: case-breakdown).

Without it, walk fidelity, outcome, people, assumptions and consistency. Check changes to rules, tests, trust, evidence, use, engineering and operations wherever they affect the outcome. Treat irreversible actions, security, privacy or secrets, authority, money, legal, safety or material third-party harm as high risk. For each material case record the trigger, expected behavior, enforcing rule and independent check. A blocking case or unresolved split gate stops Confirm. For high-risk cases identify who owns the decision and how the check can fail on a regression before proceeding.

Standalone split gate: more than 30 distinct blocker or major cases forces a split before Confirm. Assign each case to a deliverable slice and recheck the gates for each slice.

## Implementation at Confirm

Only Brief and Implement prepare execution. Present one proposed Implementation block for acceptance with the rest of Confirm, as short text lines:

- `Workflow`: `W1 Review loop`. One agent builds, another reviews, and the builder fixes what the review finds.
- The delivery way and reason, any orchestrator with its model and, in Brief, who will build or coordinate.
- Scope, success checks, required review, and integration or publication steps.
- The review-round backstop from the [quality-level decision table](components/quality-levels.md), and each delivery item's kill criterion and fallback, in plain words. Use the table's fields for any accepted defect.

## Choices at Confirm

Ask one question per choice, in this order. Label it with the heading, say plainly what it decides, and list the recommended default first.

| Heading | Decides | Options |
|---|---|---|
| `Quality` | How strictly the work is checked | The four levels, each with its review-round limit and which faults get fixed. Default `solid`. |
| `Builder` | Who does the work | “This session” and mapped models. Default: what the way needs. |
| `Reviewer` | Who checks it in a fresh session | Mapped models the review rules allow. “No separate review” only if no rule needs one. |
| `Reviews` | How many reviewers check each item | 1 (default) or 2, with one joint verdict per round |
| `At once` | How many agents work at once, and whether lens reviews run side by side | What dependencies allow |
| `Lenses` | What reviewers look at closely (pick any) | First “Keep the preselected”, naming the triggered ones, then others to add |
| `Deadline` | When it must be done | “No deadline” (default) or “I will type a date” |

- First box: `Quality`, `Builder`, `Reviewer` and the closing question. The rest follow, each box with its closing question.
- Always keep one slot of a box for the closing question. When a box cannot hold its group, or a question its options, keep the order, the ids and every option, and go on in the next box.
- Ask every choice at every intensity, even after a general “use your recommendation”; never move one to the `📌` list. One with a single possible option, such as `At once` for one item, becomes a line in the block. Always ask `Builder` and `Reviewer`.
- Offer models at or above the slot's [minimum tier](models.md), each with effort written out (“medium effort”) and one short reason. If the mapping names none, offer “Use this session's model” and “I will type it”. The builder pick sets the way. Check the picked builder and reviewer as a pair against the review rules, including same model, effort and cold reader. Whenever the pair does not fit or no longer fits, say so and ask `Reviewer` again.
- When the user chooses one or two independent reviews, the effective review tier is at least Tier 1, however small the change. Set it before dispatch and write it into every builder, reviewer and orchestrator brief. It holds for every pull request of the work, replacements included. The builder, this session included, stops at `review` and never finishes at Tier 0.
- With 2 `Reviews`, name one landing reviewer, who meets the tier's reviewer rules. Dispatch only that one in the reviewer role, with the reviewer brief and the landing procedure. Give the second, in its own fresh session, a brief of its own without them: the same head, the checks to make, and “Return evidence and findings only; change no file, commit no record, move no item, post no comment or status.” Tell the landing reviewer to commit the record, move the item and post the joint verdict only after that report has arrived. Every unresolved blocking finding blocks. “No separate review” records zero reviews, and `Reviews` becomes a line in the block.
- In the first question, say that “Recommended” marks the default, the word after it is how sure you are, and picking it everywhere accepts every default.
- The last box holds only accepting, no choice from the table: the statement and the block, naming each kill criterion and fallback, with “Accept (default)” or “No, I will say what to change”; the `📌` list; and the closing question. “Accept” answers for the statement and the block only; [the shared rule](components/advisor-rounds.md#when-confirm-is-complete) says when Confirm is complete. A preselected value without a submitted answer is no “Accept”.
- Never put permission to merge, release or spend in the block or these boxes. Afterwards ask each one the work needs as its own `🔒` question. Accepting every default grants none of them; say so in the last box, with what accepting starts: the brief in Brief, the work in Implement, and at `hardcore` and `extreme` only the step to Method Confirm.

Record every answer in the plan's `Implementation` section. Preselect triggered lenses by slug and keep confirmed and added lenses in separate plan fields. Follow any applicable lens-selection authority. A triggered lens stays in scope unless the user makes a permitted removal with recorded risk and date. Core areas, and trust and security at Tier 2, always apply.

For multi-part pull-request delivery, resolve `references/split-work.md` inside the trusted installed orchestrator skill (for example, `.agents/skills/orchestrate-work/references/split-work.md` (optional integration: orchestrate-work)). Use the project's concurrency rules when available (optional integration: parallel-work). With neither, separate vertical slices in dependency order, sequence overlapping changes, keep one author per normative rule and one integrating builder per pull request. Map each decision and case ID to its pull request, planned consumer and verification check.
