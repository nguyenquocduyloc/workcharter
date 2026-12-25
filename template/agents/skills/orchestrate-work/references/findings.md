# Findings and the fix loop

Read this when a review gives its verdict, with or without findings: the reviewer only "Severity and verdict", to rank them and give the verdict; the lead all of it, at step 7 of [the skill](../SKILL.md).

## Severity and verdict

Rank each finding by its impact and tag each blocking finding by finding thread judged by root cause (`new` with thread id `Tn` and introduction round `r`, `recurrence of thread Tn`, or `introduced by fix round r` with a short reference to the earlier thread or change. If a fix regresses within a recurring thread, keep its thread id and record both tags when first reported. Preserve its introduction round on later recurrences); a security finding is ranked like any other. A finding's rank is the reviewer's, and the orchestrator never downgrades a major to a minor (it may escalate or, in Orchestrate mode, request adjudication under the blind adjudication rule or split). At `hardcore` and `extreme` the user settles the ranks of ordinary faults as [Who ranks a fault](components/quality-levels.md#who-ranks-a-fault) says. Say for each finding whether it is on a red line of the decision table.

- **blocker**: wrong, unsafe, or breaks a rule or a contract. A red CI is always a blocker.
- **major**: meets the letter of the spec but misses its intent, or is fragile.
- **minor**: style, naming, small improvements.

Use the [quality-level decision table](components/quality-levels.md) to decide what blocks and what becomes an accepted defect. Record the effective level and the number of `blocking` verdicts so far on this goal in the PR body. The change's promise and situations stand there too, as [What is enough](components/quality-levels.md#what-is-enough) says. Without a pull request, the record and the hand-back carry all of this. Where the project tracks no work items, use plain words there, and say too what changed, how it was checked and which docs changed.

A tester or cold reader reports, the reviewer ranks. Rank their remarks like any other finding.

A record, a commit, a status and a pull request text can be read by others. For a security or data-loss finding they name the file and the kind of defect, never how to provoke it. The reviewer gives the reproduction to its parent in private.

What closes a blocking finding, and what never does, is in [What lifts a block](components/what-lifts-a-block.md): read it before any verdict on work that already has a `blocking` one or needs the user's consent.

Whoever posts a status finds the rules for a `blocking` verdict in `references/finish-review.md`, under "Post a verdict". A lead that holds a grant reads it at every `blocking` verdict: over a stale success it may have to hand the pull request back.

## Fix loop

1. Apply the [quality-level decision table](components/quality-levels.md) to the pinned head, in every round, also when there are no findings: check that the evidence in the entry is what the level asks for and belongs to that version. If something is missing, the verdict is not a pass. Append one consolidated verdict per round to the same review record, including the pinned head, its number for this goal, targeted thread ids and finding tags. Per-lens results feed that verdict. Preserve ranks.
2. Before the first fix of any parser, grader or validator finding, check its threat model and contract. For Fix, send the builder the thread, location and proposed fix. After one failed fix, start no further fix round without its [look-up](components/look-it-up.md) line. Scratch-test the proposal only if uncertain, risky or disputed, outside the worktree, and remove it afterwards. The reviewer never edits the worktree except its review notes and record landing through `finish-review.md`.
3. Only for a genuinely disputed finding, Orchestrate mode may ask a fresh, qualified reviewer to adjudicate from the contract, head diff and finding. Withhold prior verdicts and arguments. The landing reviewer reads the whole record. In Dispatch mode, report the dispute to your parent. Adjudication cannot buy another fix round.
4. For a fix, pin the new head, recompute the tier and re-review; the reviewer finishes again as its brief says. When patching stops, you are the lead that [When patching stops](components/quality-levels.md#when-patching-stops) names: apply it within the brief and your role's authority, and carry the count into every new brief. When a check does not end in time and the reviewer reports without a verdict, go on with other work. When you were spawned, your parent places the question it asks for. In Dispatch mode, escalate the stalled work to your parent or the user.
5. When a finding has come back, tell the reviewer to look for the whole class and not only the known cases, and give it the states to try. What it finds there still blocks only as [What is enough](components/quality-levels.md#what-is-enough) allows.
