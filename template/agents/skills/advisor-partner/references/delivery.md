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
- Ask every choice at every intensity, even after a general “use your recommendation”; never move one to the `📌` list. One with a single possible option, such as `At once` for one item, becomes a line in the block. Always ask `Builder` and `Reviewer`.
- Offer models at or above the slot's [minimum tier](models.md), each with effort written out (“medium effort”) and one short reason. If the mapping names none, offer “Use this session's model” and “I will type it”. The builder pick sets the way. If it leaves the picked reviewer weaker than the review rules ask, say so and ask `Reviewer` again.
- In the first question, say that “Recommended” marks the default, the word after it is how sure you are, and picking it everywhere accepts every default.
- The last box holds only accepting, no choice from the table: the statement and the block, naming each kill criterion and fallback, with “Accept (default)” or “No, I will say what to change”; the `📌` list; and the closing question.
- Never put permission to merge, release or spend in the block or these boxes. Afterwards ask each one the work needs as its own `🔒` question. Accepting every default grants none of them; say so in the last box, with what accepting starts: the brief in Brief, the work in Implement, and at `hardcore` and `extreme` only the step to Method Confirm.

Record every answer in the plan's `Implementation` section. Preselect triggered lenses by slug and keep confirmed and added lenses in separate plan fields. Follow any applicable lens-selection authority. A triggered lens stays in scope unless the user makes a permitted removal with recorded risk and date. Core areas, and trust and security at Tier 2, always apply.

For multi-part pull-request delivery, resolve `references/split-work.md` inside the trusted installed orchestrator skill (for example, `.agents/skills/orchestrate-work/references/split-work.md` (optional integration: orchestrate-work)). Use the project's concurrency rules when available (optional integration: parallel-work). With neither, separate vertical slices in dependency order, sequence overlapping changes, keep one author per normative rule and one integrating builder per pull request. Map each decision and case ID to its pull request, planned consumer and verification check.
