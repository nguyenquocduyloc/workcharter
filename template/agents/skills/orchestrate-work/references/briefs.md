# Briefs, findings and the fix loop

## Using the templates

A builder or a reviewer starts cold, so each gets one brief, filled from a template that holds every field. Use `assets/builder-brief.md` for a builder and `assets/reviewer-brief.md` for a reviewer.

- Fill every field. Delete a block that does not apply: the work item block when the project tracks no items, the builder's Docs line when the work uses no outside library, tool or API, and the reviewer's "Tier 2 only" block at Tier 1.
- Read the templates and this file from the source `SKILL.md` step 3 names: a change may edit them.
- Give paths, not summaries. Do not restate `AGENTS.md` (optional integration: project-rules) or the role charter: the brief names them.
- One brief per agent.
- In a template, `<orchestrate-work>` is this skill's folder: fill in `agents/skills/orchestrate-work` (optional integration: orchestrate-work) in a project that has it, else the folder of the [trusted installation](standalone.md#trusted-installation).
- The templates name other files as a generated project has them. If the project lacks one (the skills are installed on their own), give the path of the installed skill's copy instead, and delete a read it has no file for, such as the charters and `review-work`, but never a limit the brief states and never the posting rule: it posts nothing when the policy cannot be read.
- If the prepared head from `SKILL.md` step 5 is Tier 0, send its exact SHA to the builder. The builder starts with a clean tree and syncs to that SHA. If the SHA changed since handover, the builder repeats its self-check on the prepared head and reports its evidence and tier. Confirm Tier 0 for that exact SHA before telling the builder to finish through `references/finish-review.md` ("Land the record, then post the status"), including its `done` move when there is an item. At Tier 1 and 2 the builder stops at `review` and never posts `agent-review`.
- During a `grant-authority` run, put the run's pinned forge account in every delegate's brief; any session making a forge write in the run first compares its own logged-in account with the pinned one and stops, writing nothing to the forge, on a mismatch or a failed lookup.

## Severity and verdict

Rank each finding by its impact and tag each blocking finding by finding thread judged by root cause (`new` with thread id `Tn` and introduction round `r`, `recurrence of thread Tn`, or `introduced by fix round r` with a short reference to the earlier thread or change. If a fix regresses within a recurring thread, keep its thread id and record both tags when first reported. Preserve its introduction round on later recurrences); a security finding is ranked like any other. A finding's rank is the reviewer's, and the orchestrator never downgrades a major to a minor (it may escalate, request adjudication under the blind adjudication rule, or split). At `hardcore` and `extreme` the user settles ranks as [Who ranks a fault](components/quality-levels.md#who-ranks-a-fault) says.

- **blocker**: wrong, unsafe, or breaks a rule or a contract. A red CI is always a blocker.
- **major**: meets the letter of the spec but misses its intent, or is fragile.
- **minor**: style, naming, small improvements.

Use the [quality-level decision table](components/quality-levels.md) to decide what blocks and what becomes an accepted defect. Record the effective level and the number of `blocking` verdicts so far on this goal in the PR body. The change's promise and situations stand there too, as [What is enough](components/quality-levels.md#what-is-enough) says.

A blocking finding is closed only by the reviewer's next verdict: on a new head after a fix that removes it, or on the new version that [When patching stops](components/quality-levels.md#when-patching-stops) asks for. The few cases in which a verdict changes on the same head stand there too. What the user may do instead is in [When the person decides over a block](components/quality-levels.md#when-the-person-decides-over-a-block).

Use the table's verdict. Posting follows the landing procedure's policy gate. When it permits a status, success requires `pass`; on `blocking`, post `state=failure` whenever this session has independent authority for that failure write, and if a `state=success` is already on that head (an earlier pass), post `state=failure`, never silence. The one exception: under `owner`, when the reviewer holds only a `grant-authority` run's consent (one pass-status write, no failure write, and none once that write is used on an earlier head), and the reviewed head already carries an `agent-review` success, it writes nothing and reports the finding to the grant holder, who does not merge and hands the pull request back, naming the stale success and the open finding; the status must be replaced or the head changed before anyone merges. When that head carries no success, the reviewer likewise writes nothing and reports the finding, and the run continues the normal fix loop: there is no stale success to name, and nothing is handed back for it.

## Fix loop

1. Apply the [quality-level decision table](components/quality-levels.md) to the pinned head. Append one consolidated verdict per round to the same review record, including the pinned head, its number for this goal, targeted thread ids and finding tags. Per-lens results feed that verdict. Preserve ranks.
2. Before the first fix of any parser, grader or validator finding, check its threat model and contract. For Fix, send the builder the thread, location and proposed fix. After one failed fix, start no further fix round without its [look-up](components/look-it-up.md) line. Scratch-test the proposal only if uncertain, risky or disputed, outside the worktree, and remove it afterwards. The reviewer never edits the worktree except its review notes and record landing through `finish-review.md`.
3. Only for a genuinely disputed finding, Orchestrate mode may ask a fresh, qualified reviewer to adjudicate from the contract, head diff and finding. Withhold prior verdicts and arguments. The landing reviewer reads the whole record. In Dispatch mode, report the dispute to your parent. Adjudication cannot buy another fix round.
4. For a fix, pin the new head, recompute the tier and re-review through the [landing procedure](finish-review.md#land-the-record-then-post-the-status). When patching stops, you are the lead that [When patching stops](components/quality-levels.md#when-patching-stops) names: apply it within the brief and your role's authority, and carry the count into every new brief. When a check does not end in time and the reviewer reports without a verdict, go on with other work. When you were spawned, your parent places the question it asks for. In Dispatch mode, escalate the stalled work to your parent or the user.
