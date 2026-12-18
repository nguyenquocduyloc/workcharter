# Method: scenario-tracing

**Trigger:** A change adds or edits rule text, charters, skills, workflows, or policy prose with branching conditions or multi-step handoffs.

## Procedure

1. Extract the actors, preconditions, triggers, and exit paths introduced or altered by the changed prose.
2. Trace 3–5 concrete execution scenarios end-to-end through the changed text: happy path, missing prerequisite, mid-flight failure/handoff, and boundary/edge case.
3. At each step, verify which file owns the action, what command or artifact proves completion, and what happens if the precondition fails.
4. Cross-check referenced files, roles, and statuses against neighboring rules on the default branch for hidden contradictions or dead ends.
5. Record any ambiguous branch, circular handoff, or missing failure path as a finding with the concrete trace.

## Evidence

Traced scenarios (inputs, step path, owning role/file, outcome) covering normal and failure paths.

## Failure signal

Any scenario reaching an undefined state, conflicting obligations between files, or an action with no clear owner or failure exit.
