# Review and handoff rules

## template/agents/protocols/lifecycle.md

| `built_agent` | the same move, with `--agent` | `<vendor>/<model>` (audit field) |
| `built_session` | the same move, with `--session` | optional public session alias |
| `reviewed_agent` | `done`, with `--agent` | `<vendor>/<model>` (audit field) |
| `reviewed_session` | `done`, with `--session` | optional public session alias |
`done` comes only from `review` and needs `--tier` and evidence.
At Tier 1 and Tier 2, both `built_by` and `reviewed_by` must be recorded and must differ.
The tools refuse a missing role.
They compare `built_session` and `reviewed_session` only when both are recorded and refuse matching session aliases.
A full item needs `review.md`.
The same `<vendor>/<model>` in a fresh session (a new session with no memory of the build) is allowed, and older records without session fields stay valid.
An agent records only the role it actually holds and the alias generated for its own session.
A false attestation is a security finding.
At Tier 0 the builder may mark its own item `done` after a self-check, and `review.md` is optional.
Generate one public random alias per session and reuse it for every move in that session.
Follow the [work item record reference](../../docs/dev/reference/front-matter.md) for the format and generator.
Never supply a private session ID.
The record is an audit aid, like the `agent-review` status: `--by`, `--agent` and `--session` are self-declared, so it shows who claimed to build and review at which tier, not proof of identity.
Before moving to `review`, the builder writes the item-specific docs on the item branch within the ownership rules in `agents/protocols/parallel-work.md`.
The builder states one line in the pull request description every time (a light item: in its `## Docs to update` section).
otherwise `Docs to update: <the docs updated on this branch, and any CHANGELOG.md line>`.
Once code and item docs are ready, the builder moves the item directly to `review` (`python3 tools/transition.py <id> review --by builder ...`), committed and pushed with its record change; the builder need not wait for orchestrator edits to move the item to `review`.
Before pinning the review head, the orchestrator lands the `CHANGELOG.md` line and any other edits it owns, including cross-PR docs.
Route separately owned edits to their owners before pinning the head.
The reviewer verifies the `Docs to update:` line, docs and changelog against that diff, and sends the item back to `doing` when they are missing or wrong.

## template/agents/skills/orchestrate-work/SKILL.md

**Merge** after checking the owner-confirmation rule in `references/review-tiers.md`.
Pick each worker's model from the mapping (`~/.agents/models.md`, else the project's `agents/models.md`); builders and dispatch-mode orchestrators need at least `medium` (judgment needs `medium-high`). Select reviewers using `references/review-tiers.md`.
When the orchestrator charter is absent, Dispatch mode may only dispatch from a confirmed plan, read results and run gates.
In Dispatch mode, never classify findings, downgrade findings, split work, accept a major or clear a disputed merge.
Escalate to your parent or the user on any request outside these limits, surprise or severity dispute.
**Plan.** Keep one topic per pull request, follow `agents/protocols/parallel-work.md` for delivery boundaries and integrating builders, and in Orchestrate mode read `references/split-work.md` on demand to split into pull requests and waves.
One builder may carry several related pull requests sequentially or in parallel worktrees, each one topic from `main` with a separate reviewer per pull request.
Branch a dependent pull request from `main` only after the pull request it depends on has merged (no stacking).
`plan-work` is the plan inside one item (`plan.md`); this step splits the brief only in Orchestrate mode.
**Prepare and pin the review head.** Land orchestrator-owned edits, including any changelog and cross-PR docs, before pinning the head.
In Dispatch mode escalate if these edits are needed.
Compute the review tier from the resulting diff against the base with the project's review-tier tool (`references/review-tiers.md` says how, from a trusted copy of the tool, and what it computes).
**Independent review** as the tier requires, on the head pinned in step 5, with a brief filled from `assets/reviewer-brief.md`, read as step 3 says.
At Tier 0, send the builder the prepared SHA and confirm its tier as "Using the templates" in `references/briefs.md` says.
A Tier 2 review needs an independent reviewer in a fresh session (a new session with no memory of the build), the security lens and mechanical evidence. Stop and escalate if no reviewer meets the applicable selection rules in `references/review-tiers.md` or a dispatch-mode orchestrator meets a surprise or disputed severity. Never downgrade a finding.

## template/agents/skills/orchestrate-work/references/review-tiers.md

Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may act, merge, approve, or use credentials?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator may also raise the tier for other risks. Never lower the computed tier.
The owner declares a strict-reviewer class in the project's model mapping. Tier 2 uses that class. If the project has no declared class, use its best available model and record reduced assurance.
At Tier 2, prefer an eligible different model at least as strong as the builder's. If none is available, use the builder's model if eligible. Whenever the review uses the builder's model, use its highest available effort plus the cold reader and record reduced assurance.
Before merging a reduced-assurance Tier 2 review of an authority-rule change, obtain the owner's confirmation.
If the user chooses a reviewer below the tier's strength requirement, use that choice only with recorded acceptance. The review record and pull request text both name the model as the user's choice and carry a one-line dated English paraphrase of the user's acceptance. Keep the verbatim words private. Without recorded acceptance, apply the default strength rule. A below-strength choice at Tier 2 is reduced assurance.
For a same-model Tier 2 review, follow `agents/skills/case-breakdown/references/method-cold-reader.md` before the first review, even for code-only changes. Reuse that comparison on fixes.
Record reduced assurance and its reason in both the review record and pull request text.
Apply this under both merge policies, including a user-chosen reviewer or a grant run. Choosing a reviewer does not confirm the merge.
| 0 | At most 50 changed lines, every changed file Markdown, no sensitive path, no deleted file | Builder self-check and CI | The builder |
| 1 | At most 300 changed lines, no sensitive path, no deleted file. Any short non-Markdown change is at least tier 1 | Independent reviewer (different role from builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor | The reviewer |
| 2 | More than 300 changed lines, or any sensitive path, or any deleted or renamed file | Fresh session (a new session with no memory of the build) in the reviewer role, with the security lens and mechanical evidence. Apply reviewer strength below | The reviewer |
The tier you record is the tier of the review you performed: Tier 0 is the builder's own check; Tier 1 an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build); Tier 2 a fresh session (a new session with no memory of the build) in the reviewer role with the security lens and mechanical evidence. Apply the reviewer-strength rules above at both Tier 1 and Tier 2.
The builder stops at `review` above Tier 0; when orchestrated it finishes at Tier 0 only after the orchestrator confirms Tier 0 for the prepared head.
Pin `<reviewed-sha>` with `git rev-parse HEAD` and verify it matches the exact head in your brief.
At Tier 0, pin the prepared SHA the orchestrator confirmed when orchestrated, or the exact head you self-checked otherwise.
Use `<reviewed-sha>` as `<record-base-sha>`, including at Tier 0.
**Whole-range check.** At Tier 0, start at the prepared `<reviewed-sha>` you self-checked.
`git merge-base --is-ancestor <record-base-sha> HEAD` succeeds and `git rev-list --merges <record-base-sha>..HEAD` prints nothing.
Inspect each commit's patch with `git show --no-renames <sha>`: in `brief.md`, only the tool-written fields `status`, `owner_role`, `next_action`, `evidence`, `updated`, `reviewed_by`, `reviewed_agent`, `reviewed_session` and `review_tier` may change.
The work item keeps its own: the `done` move writes `review_tier`, `reviewed_by`, `reviewed_agent` and optional `reviewed_session` into the item's front matter (`agents/protocols/lifecycle.md`), and the tool refuses a tier-1 or tier-2 `done` by the role that built the item, and (when both `built_session` and `reviewed_session` are recorded) the same session.

## template/agents/roles/builder/ROLE.md

One builder may carry several related pull requests sequentially or in parallel worktrees: keep each one topic from `main` and get a separate reviewer per pull request.
Branch a dependent pull request from `main` only after the pull request it depends on has merged (no stacking).
Pick the item up: `python3 tools/transition.py <id> doing --by builder --agent <vendor>/<model> [--session <alias>] --next "<current step>"`.
Write the item-specific docs on this branch under the ownership rules in `agents/protocols/parallel-work.md`.
Write the `Docs to update:` line in the pull request description (naming the updated docs and any needed `CHANGELOG.md` line, or `none, behavior unchanged.`, `agents/protocols/lifecycle.md`), never edited afterwards.
Move directly to review (`python3 tools/transition.py <id> review --by builder --next "verify criteria 1-N" --evidence "<command you ran>"`), commit and push the record, then run `python3 tools/review_tier.py --base <base>` and report its result.
At Tier 0 your own check is the review.
When orchestrated, sync a clean tree to the prepared SHA, repeat your self-check if it changed, and wait for Tier 0 confirmation on that SHA.

## template/agents/roles/orchestrator/ROLE.md.jinja

never: [write product code, answer a question that is meant for the human, mark an item done, merge outside this project's `{{ merge_policy }}` merge policy (AGENTS.md rule 8 and merge-work), change an accepted ADR's decision, document something unverified, downgrade a reviewer's finding, "accept a major (only the owner does, in their own words or through a grant that explicitly covers it)", clear a merge on a disputed severity]
You do not build; you make sure the right role is working on the right item, and that what was built is briefed before, documented by its builder on its branch, and recorded cleanly across `CHANGELOG.md` and `docs/`.
You own `CHANGELOG.md` and cross-PR coherence across `docs/` (`docs/decisions/` belongs to the advisor).
**Orchestrate mode** (minimum `medium-high` model tier): planning, judgment calls, cross-PR coherence, and resolving ambiguous requests.
It may split under the [fix-loop rules](../../skills/orchestrate-work/references/briefs.md#fix-loop) and run one blind adjudication if majors remain after the PR round budget set at Confirm is spent.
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

That is the point: you run in a fresh session, never in the role or session that built the item.
Tier 1 and Tier 2 independence comes from a separate reviewer role in a fresh session (a new session with no memory of the build), with the security lens and mechanical evidence at Tier 2. For model selection and review records, follow `agents/skills/orchestrate-work/references/review-tiers.md`.
Verdict `approve`: the item is `done`, and the default next owner is the orchestrator, who verifies the reviewed head, merges as the merge policy allows and archives it.
Before you approve, read the builder's `Docs to update:` line (the pull request description; for a light item, its `## Docs to update` section) and verify it, the docs and the changelog against the pinned review diff (apply the test in `agents/protocols/lifecycle.md` to every changed path).
The move is `python3 tools/transition.py <id> done --by reviewer --agent <vendor>/<model> [--session <alias>] --tier <n> --evidence "<what you ran>" --next "Orchestrator: verify the reviewed head, merge as the policy allows, then archive"`, with the tier of the review performed as the landing procedure defines it.
The tool refuses `done` at Tier 1 and 2 when you are the role or session that built the item.
When the diff contradicts a `none`, or a named doc or changelog line is missing from the pinned diff, the verdict is `changes requested`: say what in `review.md`.

## AGENTS.md

Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may act, merge, approve, or use credentials?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator may also raise the tier for other risks. Never lower the computed tier.
using a model at least as strong as the builder's. Tier 0 is everything else
Follow ADR 0054 for model selection, recorded user choices and owner confirmation.

## docs/decisions/0054-merge-gate-and-governance.md

Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may act, merge, approve, or use credentials?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator may also raise the tier for other risks. Never lower the computed tier.
The owner declares a strict-reviewer class in the project's model mapping. Tier 2 uses that class. If the project has no declared class, use its best available model and record reduced assurance.
At Tier 2, prefer an eligible different model at least as strong as the builder's. If none is available, use the builder's model if eligible. Whenever the review uses the builder's model, use its highest available effort plus the cold reader and record reduced assurance.
Before merging a reduced-assurance Tier 2 review of an authority-rule change, obtain the owner's confirmation.
If the user chooses a reviewer below the tier's strength requirement, use that choice only with recorded acceptance. The review record and pull request text both name the model as the user's choice and carry a one-line dated English paraphrase of the user's acceptance. Keep the verbatim words private. Without recorded acceptance, apply the default strength rule. A below-strength choice at Tier 2 is reduced assurance.
with a model at least as strong as the builder's |
Record reduced assurance in both the review record and the pull request text. Keep these details out of the commit status.

## template/agents/models.md

Tier 1 uses a reviewer model at least as strong as the builder's and at least at the `medium` floor.
The owner declares a strict-reviewer class in the project's model mapping. Tier 2 uses that class. If the project has no declared class, use its best available model and record reduced assurance.
At Tier 2, prefer an eligible different model at least as strong as the builder's. If none is available, use the builder's model if eligible. Whenever the review uses the builder's model, use its highest available effort plus the cold reader and record reduced assurance.
See `agents/skills/orchestrate-work/references/review-tiers.md` for the reviewer-strength rules and recorded user choices.

## template/agents/skills/advisor-partner/references/models.md

Tier 1 uses a reviewer model at least as strong as the builder's and at least at the `medium` floor.
The owner declares a strict-reviewer class in the project's model mapping. Tier 2 uses that class. If the project has no declared class, use its best available model and record reduced assurance.
At Tier 2, prefer an eligible different model at least as strong as the builder's. If none is available, use the builder's model if eligible. Whenever the review uses the builder's model, use its highest available effort plus the cold reader and record reduced assurance.
See `agents/skills/orchestrate-work/references/review-tiers.md` for the reviewer-strength rules and recorded user choices.

## template/agents/skills/merge-work/SKILL.md

Before merging a reduced-assurance Tier 2 review of an authority-rule change, obtain the owner's confirmation.
If it is missing, stop at step 7 and ask the owner before invoking the guard or merging by another route. A grant run follows the same confirmation rule.

## template/agents/skills/review-work/SKILL.md

settle the tier and apply reviewer strength and its cold-reader requirement in `agents/skills/orchestrate-work/references/review-tiers.md`, then sweep

## template/agents/skills/orchestrate-work/assets/reviewer-brief.md

Apply the reviewer-strength rules in `agents/skills/orchestrate-work/references/review-tiers.md` for <builder provider>/<builder model>. Record any reduced assurance and user choice as those rules require.

## docs/maintainers/decisions.md

needs an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's.
Apply the content-risk raise in root rule 4.

## docs/maintainers/runbook.md

Before merging a reduced-assurance Tier 2 review of an authority-rule change, obtain the owner's confirmation.
Ask the owner and stop before invoking the guard until it is recorded.

## .github/pull_request_template.md

Reduced assurance: <!-- If applicable, record the reason here and in the review record. -->
User's reviewer choice: <!-- For a below-strength choice, name the model as the user's choice and record a one-line dated English paraphrase of acceptance here and in the review record. Keep the verbatim words private. -->

## template/.github/pull_request_template.md

Reduced assurance: <!-- If applicable, record the reason here and in the review record. -->
User's reviewer choice: <!-- For a below-strength choice, name the model as the user's choice and record a one-line dated English paraphrase of acceptance here and in the review record. Keep the verbatim words private. -->

## template/work/_templates/review.md

Reduced assurance: _if applicable, record the reason and carry it into the PR text_.
User's reviewer choice: _if below the tier's required strength, name the model as the user's choice and enter a one-line dated English paraphrase of the acceptance here and in the PR text. Keep the verbatim words private_.
