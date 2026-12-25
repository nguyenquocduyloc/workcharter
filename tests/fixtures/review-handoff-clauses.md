# Review and handoff rules

## template/agents/protocols/lifecycle.md

An item is a note for the next session.
Create one when the work outlives this session, passes through several agents, or the user wants it tracked.
Any state can follow any other.
Four lines at the top of the file say the rest: `status`, `next`, `who` (a person, a role or an agent, never a private session id) and `pull_request`.
Check old claims before you rely on them.
**`done`** comes after the merge.
Work without a merge is done when it is there and was checked.
Say in the item what shows it, or link the pull request that does.
A fault that the user accepted at the merge is named there too.
Before asking for review, the builder updates the docs and the changelog that the change makes wrong, on the same branch, and says so in one line in the pull request description:
otherwise `Docs to update: <the docs updated on this branch, and any CHANGELOG.md line>`.
The reviewer checks the line, the docs and the changelog against the diff.

## template/agents/skills/second-opinion/SKILL.md

description: Gives a second, independent opinion in a fresh session on a decision the main advisor is weighing or the user brings directly. Take the question and neutral facts first, judge options revealed in the same session after a blind answer, and diverge on request.


## docs/maintainers/runbook.md

1. Pin each historical base and blocked head. Build a private answer key from the original findings on that exact head. Give each expected finding an ID, mechanism, evidence and severity. Freeze the scoring rubric before dispatch.
2. Create independent seeded cases with a private seed key and a clean control from a comparable base. Pin their heads. Score historical, seeded and control results separately. Use the clean control to measure unsupported findings.
3. Reconstruct each round's brief from inputs known at that head. Remove later edits, prior verdicts and clues supplied by fixes. Check that the snapshot has the history, files, tools and permitted source access the brief needs. Give each fresh, read-only reviewer the pinned diff, sanitized brief and selected method revision. Withhold the keys, seed labels, other reviewers' outputs and repository review history. Run the strict reviewer on the same inputs as a control when comparing models.
4. Freeze anonymized review outputs. Give two independent scorers those outputs, the pinned cases and the keys. Keep both scorers blind to reviewer identity and each other's scores. Score each keyed finding by mechanism and severity. Count full matches, partial matches, matches reported below the keyed severity and misses separately. Preserve both scores and reconcile disagreements against the evidence.
5. Classify misses as web when source access prevented a check, setup when the snapshot, brief or tooling prevented it, and method when the reviewer had the needed inputs and still missed it. Record the evidence for each classification, the pinned inputs, model and effort, method revision, tool access, denominators and scorer agreement. Report catch rates by severity along with seed and control outcomes. Treat the answer key as bounded by what the original reviews found.

## template/agents/skills/case-breakdown/references/method-cold-reader.md

**Trigger:** Follow [review method selection](selection.md#review-methods) and the trusted project's review policy. Run once per pull request, before the first review or Tier 0 finish, and after a fix repeat only what the fix could affect.
