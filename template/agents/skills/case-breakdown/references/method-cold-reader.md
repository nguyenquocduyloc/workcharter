# Method: cold-reader

**Trigger:** Runs once per pull request, before the first review (never repeated on fix rounds), whenever a change modifies rule text, documentation, or skill text.

## Procedure

1. Start a fresh session with no shared conversation history, no brief, and no plan summary.
2. Provide only the changed files (or rendered rule/doc/skill files on the head) and ask the reader to paraphrase what the rules require into concrete decisions and actions.
3. Ask the cold reader to flag any ambiguous conditional, undefined term, missing prerequisite, or unclear stop/escalation path.
4. Compare the cold reader's concrete paraphrase against the confirmed plan and intended rules.
5. Classify every mismatch between the cold reader's reading and the intended plan as a finding before the main review begins.

## Evidence

Cold-reader decision paraphrase and explicit comparison noting matches and mismatches against the plan.

## Failure signal

Any mismatch where a fresh reader infers a different obligation, threshold, or routing step than the plan intended, or cannot execute a step without hidden context.
