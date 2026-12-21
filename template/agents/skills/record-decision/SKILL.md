---
name: record-decision
description: Records a significant technical or process decision as a numbered decision record with options, outcome and consequences. Use when choosing between real alternatives, reversing a past decision, or when asked why something is the way it is and no record exists.
---
# Record a decision

Use this when a choice has real alternatives and a future reader will need the reason. Put small reversible choices inside your remit in the work notes or pull request. Write for a reader six months from now in active voice: "We will use X because Y."

1. Read the existing records first. Accepted decisions are binding: if the new choice conflicts, propose a superseding record. Never edit an accepted outcome, and never work around one.
2. Check the bar: hard to reverse, costly, security-relevant, affects several parts, or likely to be questioned later. If it falls below the bar, put the choice in the work notes or pull request and stop.
3. Allocate the number and create the file with the project's decision-record tool if available (optional integration: decision-record-tooling). Otherwise use the existing records folder or create a **decisions** folder in the working directory. Use one greater than the largest number across current, archived and superseded records (start at 0001). Create a numbered Markdown file and check the number is unused immediately before saving. Report manual allocation if tooling was unavailable.
4. Write the record:
   - **Context and problem:** the forces and the question.
   - **Decision drivers:** what matters and why.
   - **Considered options:** at least two, with their real trade-offs.
   - **Outcome:** the chosen option and the reason.
   - **Consequences:** what gets better, what gets worse, what stays neutral.
   - **Confirmation:** how the decision will be checked.
5. Set the status. A significant, costly or irreversible decision starts as `proposed` unless the human already made it. Only the human may accept a pending decision of that kind. Follow "Who asks the human" in `agents/protocols/escalation.md` (optional integration: escalation-protocol) if available. Otherwise, for a pending decision, return the proposal to your caller if delegated, or ask the human in your chat. A small reversible decision inside your remit may start as `accepted`.
6. Include a one-sentence summary, the date and status, using front matter if the project requires it. Link affected material.
7. Run the project check if available. Otherwise read back the file and check the links, number, date and status manually.

## Verify

- The record has context, at least two options, an outcome and consequences.
- The number is unique and the status matches who approved it.
- A reader six months from now understands why without asking anyone.
- The project check or manual review passes.

## Stop and ask

- Before accepting or acting on a proposed irreversible, costly or security-relevant decision, or one that reverses an accepted record, stop and route the proposal for human approval as in step 5.
- Two accepted records conflict.
- The record would include a secret or a personal path.
