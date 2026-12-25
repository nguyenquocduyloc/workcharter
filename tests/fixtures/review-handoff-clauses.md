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
Before asking for review, the builder writes the docs the change needs on the same branch, within the ownership rules in `agents/protocols/parallel-work.md`, and states one line in the pull request description:
otherwise `Docs to update: <the docs updated on this branch, and any CHANGELOG.md line>`.
The orchestrator lands the `CHANGELOG.md` line and the other edits it owns before the review head is pinned.
The reviewer checks the line, the docs and the changelog against that diff.
No tool reads the line, and nobody rewrites another role's line.

## template/agents/skills/orchestrate-work/SKILL.md

Pick each worker's model from the mapping (`~/.agents/models.md` (optional integration: model-mapping), else the project's `agents/models.md` (optional integration: model-mapping)); builders and dispatch-mode orchestrators need at least `medium` (judgment needs `medium-high`).
When the orchestrator charter is absent, Dispatch mode may only dispatch from a confirmed plan, read results and run gates.
Splitting work, classifying findings and asking for adjudication belong to Orchestrate mode only.
In Dispatch mode, never clear a disputed merge, whatever the dispute is about, and escalate to your parent or the user on any request outside these limits, surprise, stalled work or severity dispute.
- downgrade a reviewer's finding;
- accept a fault in the user's place, or merge with a fault that the user did not accept by name;
- clear a merge on a disputed severity.
**Plan.** Keep one topic per unit, and follow `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol) for delivery boundaries and integrating builders.
In Orchestrate mode, read `references/split-work.md` only when there are more than three units, several contributors to one unit, a contract or hand-kept file that several units share, or decision records to number.
One builder may carry several related units sequentially or in parallel worktrees, each one topic, normally from the default branch, with a separate reviewer per unit.
`plan-work` is the plan inside one item (`plan.md`).
Land orchestrator-owned edits, including any changelog and docs shared by several units, before pinning the version.
In Dispatch mode escalate if these edits are needed.
A Tier 2 review needs an independent reviewer in a fresh session (a new session with no memory of the build), the security lens and mechanical evidence. Which model reviews, and what to do when it is not available: `references/components/review-tiers.md`.
Without `grant-authority`, every exception that depends on it is off.

## template/agents/roles/builder/ROLE.md

One builder may carry several related pull requests sequentially or in parallel worktrees: keep each one topic, normally from the default branch, and get a separate reviewer per pull request.
When a pull request depends on one that is not merged yet, choose how to go on under "Dependent pull requests" in `agents/protocols/parallel-work.md`.
Pick the item up: `python3 tools/transition.py <id> doing --by builder --agent <provider>/<model> [--session <alias>] --next "<current step>"`.
Write the item-specific docs on this branch under the ownership rules in `agents/protocols/parallel-work.md`.
Write the `Docs to update:` line in the pull request description (naming the updated docs and any needed `CHANGELOG.md` line, or `none, behavior unchanged.`, `agents/protocols/lifecycle.md`), never edited afterwards.
Move directly to review (`python3 tools/transition.py <id> review --by builder --next "verify criteria 1-N" --evidence "<command you ran>"`), commit and push the record, then run `python3 tools/review_tier.py --base <base>` and report its result, or the higher one as "Tools" in `agents/skills/orchestrate-work/references/review-tiers.md` says.
At Tier 0 your own check is the review.
When orchestrated, sync a clean tree to the prepared SHA, repeat your self-check if it changed, and wait for Tier 0 confirmation on that SHA.

## template/agents/roles/orchestrator/ROLE.md.jinja

You do not build, except a Tier 0 unit where `orchestrate-work` allows it; you make sure the right role is working on the right item, and that what was built is briefed before, documented by its builder on its branch, and recorded cleanly across `CHANGELOG.md` and `docs/`.
You own `CHANGELOG.md` and cross-PR coherence across `docs/` (`docs/decisions/` belongs to the advisor).
**Orchestrate mode** (minimum `medium-high` model tier): planning, judgment calls, cross-PR coherence, and resolving ambiguous requests.
It may split under the [fix-loop rules](../../skills/orchestrate-work/references/fix-loop.md) and may request blind adjudication only for a genuinely disputed finding.
The never-list still holds.
**Dispatch mode** (at least the `medium` model tier): permitted operations are only to dispatch from a confirmed plan, read results, and run the gates.
On top of the never-list, never classify findings and never split.
Escalate to your parent (or the human when there is none) when a request hits any of these restrictions or when you encounter a surprise or disputed severity.
For each item, check that the status and `owner_role` match the dispatch table in `agents/README.md`.
Before pinning the review head, read `Docs to update:` and land your edits on the item branch, including the user-visible `CHANGELOG.md` line under `[Unreleased]` and any cross-PR docs.
Use `write-doc` to promote research worth keeping from `work/research/` into `docs/`.
Run `python3 tools/sync_indexes.py && python3 tools/check.py` before committing.
Follow `agents/protocols/lifecycle.md` for ownership and handoff.
For a `done` item, verify docs and changelog on the reviewed head without editing them.
If anything is missing, stop and report it for a fix and fresh review.
Otherwise merge under this project's `{{ merge_policy }}` policy (`merge-work`), then archive with `python3 tools/archive_item.py <id>`.

## template/agents/roles/reviewer/ROLE.md

At Tier 1 and Tier 2, review in a separate reviewer role in a fresh session (a new session with no memory of the build). Tier 2 also requires the security lens and mechanical evidence.
For model selection, including when the builder's model can be used, and for review records, follow `agents/skills/orchestrate-work/references/review-tiers.md`.
Verdict `approve`: the item is `done`, and the default next owner is the orchestrator, who verifies the reviewed head, merges as the merge policy allows and archives it.
Before you approve, read the builder's `Docs to update:` line (the pull request description; for a light item, its `## Docs to update` section) and verify it, the docs and the changelog against the pinned review diff (apply the test in `agents/protocols/lifecycle.md` to every changed path).
The move is `python3 tools/transition.py <id> done --by reviewer --agent <provider>/<model> [--session <alias>] --tier <n> --evidence "<what you ran>" --next "Orchestrator: verify the reviewed head, merge as the policy allows, then archive"`, with the tier of the review performed as the landing procedure defines it.
The tool refuses `done` at Tier 1 and 2 when you are the role or session that built the item.
When the diff contradicts a `none`, or a named doc or changelog line is missing from the pinned diff, the verdict is `changes requested`: say what in `review.md`.

## template/agents/models.md

| advisor-associate | At least medium-high | medium | A session of your agent tool that you start |
| advisor-partner | Strongest generally available model, at least high | high | A session of your agent tool that you start |
| second-opinion | A model at least high | high | A fresh session that runs the second-opinion skill |
| orchestrator | A strong planning model, at least medium-high | high | A subagent or separate session of your agent tool |
| builder | A capable coding model, at least medium | high | A subagent or separate session of your agent tool |

## template/agents/skills/second-opinion/SKILL.md

description: Gives a second, independent opinion in a fresh session on a decision the main advisor is weighing or the user brings directly. Take the question and neutral facts first, judge options revealed in the same session after a blind answer, and diverge on request.

## template/agents/skills/orchestrate-work/assets/builder-brief.md

Never post `agent-review`, unless I send you a message that tells you to finish at Tier 0, or a line above allows that in advance.

## template/agents/skills/orchestrate-work/assets/reviewer-brief.md

You were chosen as <provider>/<model>. If you are another model, stop and say so.
If you are the builder's model, start a cold reader too, before your first review and even when only code changed.

## docs/maintainers/runbook.md

1. Pin each historical base and blocked head. Build a private answer key from the original findings on that exact head. Give each expected finding an ID, mechanism, evidence and severity. Freeze the scoring rubric before dispatch.
2. Create independent seeded cases with a private seed key and a clean control from a comparable base. Pin their heads. Score historical, seeded and control results separately. Use the clean control to measure unsupported findings.
3. Reconstruct each round's brief from inputs known at that head. Remove later edits, prior verdicts and clues supplied by fixes. Check that the snapshot has the history, files, tools and permitted source access the brief needs. Give each fresh, read-only reviewer the pinned diff, sanitized brief and selected method revision. Withhold the keys, seed labels, other reviewers' outputs and repository review history. Run the strict reviewer on the same inputs as a control when comparing models.
4. Freeze anonymized review outputs. Give two independent scorers those outputs, the pinned cases and the keys. Keep both scorers blind to reviewer identity and each other's scores. Score each keyed finding by mechanism and severity. Count full matches, partial matches, matches reported below the keyed severity and misses separately. Preserve both scores and reconcile disagreements against the evidence.
5. Classify misses as web when source access prevented a check, setup when the snapshot, brief or tooling prevented it, and method when the reviewer had the needed inputs and still missed it. Record the evidence for each classification, the pinned inputs, model and effort, method revision, tool access, denominators and scorer agreement. Report catch rates by severity along with seed and control outcomes. Treat the answer key as bounded by what the original reviews found.

## template/agents/skills/case-breakdown/references/method-cold-reader.md

**Trigger:** Follow [review method selection](selection.md#review-methods) and the trusted project's review policy. Run once per pull request, before the first review or Tier 0 finish, and after a fix repeat only what the fix could affect.

## template/agents/skills/orchestrate-work/references/places/github.md

when a pull request depends on one that is not merged yet, follow "Dependent pull requests" in `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol).
use the [GitHub stack](../components/dependent-prs-stack.md) where the project already uses stacks or its merge gate supports them, but never where merges must go through the shipped `merge_guarded.py`; else the [plain chain](../components/dependent-prs-chain.md). With a head on a fork, or where pull requests land by squash or rebase, always wait. Edits that overlap the parent's, hand-maintained shared files and decision-record restatements always wait too.

## template/agents/skills/orchestrate-work/references/places/git.md

A unit that is right only on top of another always waits: deliver the first and report the second as blocked, with what unblocks it: the first one in the default branch.
