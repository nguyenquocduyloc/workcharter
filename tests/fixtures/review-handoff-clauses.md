# Review and handoff rules

## template/agents/protocols/lifecycle.md

| `built_agent` | the same move, with `--agent` | `<provider>/<model>` (audit field) |
| `built_session` | the same move, with `--session` | optional public session alias |
| `reviewed_agent` | `done`, with `--agent` | `<provider>/<model>` (audit field) |
| `reviewed_session` | `done`, with `--session` | optional public session alias |
`done` comes only from `review` and needs `--tier` and evidence.
At Tier 1 and Tier 2, both `built_by` and `reviewed_by` must be recorded and must differ.
The tools refuse a missing role.
They compare `built_session` and `reviewed_session` only when both are recorded and refuse matching session aliases.
A full item needs `review.md`.
Older records without session fields stay valid.
An agent records only the role it actually holds and the alias generated for its own session.
A false attestation is a security finding.
At Tier 0 the builder may mark its own item `done` after a self-check, and `review.md` is optional.
Generate one public random alias per session and reuse it for every move in that session.
Follow the [work item record reference](../../docs/dev/reference/front-matter.md) for the format and generator.
Never supply a private session ID.
The record is an audit aid, like the `agent-review` status: `--by`, `--agent` and `--session` are self-declared, so it shows who claimed to build and review at which tier, not proof of identity.
The builder states one line in the pull request description every time (a light item: in its `## Docs to update` section).
otherwise `Docs to update: <the docs updated on this branch, and any CHANGELOG.md line>`.
The reviewer verifies the `Docs to update:` line, docs and changelog against that diff, and sends the item back to `doing` when they are missing or wrong.

## template/agents/skills/second-opinion/SKILL.md

description: Gives a second, independent opinion in a fresh session on a decision the main advisor is weighing or the user brings directly. Take the question and neutral facts first, judge options revealed in the same session after a blind answer, and diverge on request.

## template/docs/dev/reference/front-matter.md

A model id is the full `<provider>/<model>` pair. The provider is the namespace the runner reports for the model, and the model is its name within that namespace.

## docs/maintainers/runbook.md

1. Pin each historical base and blocked head. Build a private answer key from the original findings on that exact head. Give each expected finding an ID, mechanism, evidence and severity. Freeze the scoring rubric before dispatch.
2. Create independent seeded cases with a private seed key and a clean control from a comparable base. Pin their heads. Score historical, seeded and control results separately. Use the clean control to measure unsupported findings.
3. Reconstruct each round's brief from inputs known at that head. Remove later edits, prior verdicts and clues supplied by fixes. Check that the snapshot has the history, files, tools and permitted source access the brief needs. Give each fresh, read-only reviewer the pinned diff, sanitized brief and selected method revision. Withhold the keys, seed labels, other reviewers' outputs and repository review history. Run the strict reviewer on the same inputs as a control when comparing models.
4. Freeze anonymized review outputs. Give two independent scorers those outputs, the pinned cases and the keys. Keep both scorers blind to reviewer identity and each other's scores. Score each keyed finding by mechanism and severity. Count full matches, partial matches, matches reported below the keyed severity and misses separately. Preserve both scores and reconcile disagreements against the evidence.
5. Classify misses as web when source access prevented a check, setup when the snapshot, brief or tooling prevented it, and method when the reviewer had the needed inputs and still missed it. Record the evidence for each classification, the pinned inputs, model and effort, method revision, tool access, denominators and scorer agreement. Report catch rates by severity along with seed and control outcomes. Treat the answer key as bounded by what the original reviews found.

## template/agents/skills/case-breakdown/references/method-cold-reader.md

**Trigger:** Follow [review method selection](selection.md#review-methods) and the trusted project's review policy. Run once per pull request, before the first review or Tier 0 finish, and after a fix repeat only what the fix could affect.
