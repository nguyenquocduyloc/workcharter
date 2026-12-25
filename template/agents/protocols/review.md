---
title: Review protocol
type: reference
status: active
summary: How the reviewer verifies a work item independently and how findings are reported and ranked.
owner_role: advisor
---
# Review protocol

Independent review is the main quality gate in a repo with no human in the loop for every change.

## Independence

- The reviewer is never the role that built the item. Read the brief before the builder's summary.
- The reviewer does not fix findings. Fixing makes the reviewer a second builder and removes the second pair of eyes.
- How much independent review a change needs is its review tier, computed from the diff: Tier 1 and Tier 2 both use a fresh session (a new session with no memory of the build) in the reviewer role. Tier 2 also needs the security lens and mechanical evidence. Apply the reviewer-strength rules in `agents/skills/orchestrate-work/references/review-tiers.md`.
- The author of an item's brief is not its only independent reviewer. An important item (one that changes tools, workflows, the agent harness or root rules) is also reviewed by a fresh session that did not write or shape the brief. That reviewer recomputes every count and file list in the brief and the pull request description from the repository.

## Procedure

1. Read `brief.md`, then the pull request description, then the diff. Note anything the diff changes that the brief did not ask for. If the brief's Security review section says `required`, or the tier is 2, apply the security lens before any verdict ("The security lens" in `roles/reviewer/ROLE.md`, method in `review-security`).
2. Run the checks yourself: `python3 tools/check.py` and the project's tests.
3. For each acceptance criterion: verify it, and record the evidence. "Looks right" is not evidence.
4. Check the rules: ADRs respected, ownership respected, generated files in sync, and the builder's `Docs to update:` line holds against the diff with the docs and changelog on the pinned review head. Missing or wrong docs or changelog are a reason for `changes requested`.
5. Write `review.md` (template: `work/_templates/review.md`).

## Findings

The severity scale (blocker, major, minor), which findings block and the `pass` / `blocking` verdict names are defined once, in "Severity and verdict" in `agents/skills/orchestrate-work/references/findings.md`; what closes a blocking one, in `agents/components/what-lifts-a-block.md`. Use the quality-level decision table linked there for each finding.

Each finding states: what, where (file and line), why it matters, and a recommended fix. Do not inflate a style preference into a blocker, and do not soften a data-loss risk into a minor.

## Verdicts

- **approve**: move to `done` with evidence and the review tier.
- **changes requested**: move back to `doing` with the builder as owner and `--next "fix findings in review.md"`.
- **reject**: the approach is wrong; move to `blocked`, `todo` (to re-plan), or `canceled` (to drop it) with an explanation in `--next`.

Re-review each fix batch on its new head until patching stops. That point, what is enough, who ranks a fault and what the human may decide over a block are in the quality-level decision table's file.

## Routing

Where the item goes after the verdict (the orchestrator after `approve`, the builder after `changes requested`, re-planning after `reject`) and when the security lens applies are in the reviewer's `ROLE.md`. The `review-work` skill is the method.
