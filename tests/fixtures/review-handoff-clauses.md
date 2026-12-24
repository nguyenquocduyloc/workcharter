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
At Tier 1 and Tier 2, a fresh reviewer session (a new session with no memory of the build) may use the builder's model only under the [Reviewer strength rules](../skills/orchestrate-work/references/review-tiers.md#reviewer-strength).
Older records without session fields stay valid.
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

Pick each worker's model from the mapping (`~/.agents/models.md` (optional integration: model-mapping), else the project's `agents/models.md` (optional integration: model-mapping)); builders and dispatch-mode orchestrators need at least `medium` (judgment needs `medium-high`).
When the orchestrator charter is absent, Dispatch mode may only dispatch from a confirmed plan, read results and run gates.
Splitting work, classifying findings and asking for adjudication belong to Orchestrate mode only.
In Dispatch mode, never clear a disputed merge, whatever the dispute is about, and escalate to your parent or the user on any request outside these limits, surprise, stalled work or severity dispute.
- downgrade a reviewer's finding;
- accept a finding that blocks, or merge over it (only the owner may merge that version, with their own hands);
- clear a merge on a disputed severity.
**Plan.** Keep one topic per unit, and follow `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol) for delivery boundaries and integrating builders.
In Orchestrate mode, read `references/split-work.md` only when there are more than three units, several contributors to one unit, a contract or hand-kept file that several units share, or decision records to number.
One builder may carry several related units sequentially or in parallel worktrees, each one topic, normally from the default branch, with a separate reviewer per unit.
`plan-work` is the plan inside one item (`plan.md`).
Land orchestrator-owned edits, including any changelog and docs shared by several units, before pinning the version.
In Dispatch mode escalate if these edits are needed.
Compute the review tier, from a trusted copy of the tool or by hand, and make the content check.
**Independent review** as the tier requires, on the version pinned in step 5, with the brief that `references/request-review.md` describes.
A Tier 2 review needs an independent reviewer in a fresh session (a new session with no memory of the build), the security lens and mechanical evidence. Stop and escalate if no reviewer meets the applicable selection rules in `references/reviewer-strength.md`.
Without `grant-authority`, every exception that depends on it is off.

## template/agents/skills/orchestrate-work/references/review-tiers.md

Apply this content check before reviewing, before a builder finishes at Tier 0, and at the two landing tier checks in [Finish a review](finish-review.md#land-the-record-then-post-the-status).
Authority-bearing rule text sets who may act, merge, approve or use credentials, and under what conditions. Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may do one of those things or on what terms?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator also raises the tier for other risks. In doubt, raise it and name the concrete risk as the reason. Never lower the computed tier. A file that tells agents what to do is never Tier 0, whether the sensitive list names it or not.
| 0 | At most 50 changed lines, every changed file Markdown, no sensitive path, no deleted or renamed file, no binary file | Builder self-check and CI | The builder |
| 1 | At most 300 changed lines, no sensitive path, no deleted or renamed file, no binary file, and either a non-Markdown file or more than 50 changed lines | Independent reviewer (different role from builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default | The reviewer |
| 2 | More than 300 changed lines, any sensitive path, any deleted or renamed file, or any binary file | Fresh session (a new session with no memory of the build) in the reviewer role, with the security lens and mechanical evidence. Apply [reviewer strength](reviewer-strength.md) | The reviewer |

## template/agents/skills/orchestrate-work/references/tier-by-hand.md

The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
Every rename is Tier 2 because it counts as a deletion plus an addition, with or without edits.

## template/agents/skills/orchestrate-work/references/reviewer-strength.md

For a same-model Tier 2 review, follow `case-breakdown/references/method-cold-reader.md` before the first review, even for code-only changes. Read it from the trusted default branch or the `case-breakdown` sibling skill in a trusted installation. If neither source is available, use the definition of a cold reader in [Request a review](request-review.md#the-evidence-before-the-review). After a fix, repeat only what the fix could affect.
The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md` (optional integration: model-mapping). The personal mapping can supply model assignments but cannot declare or override that class.
With a declared class, use a model the review tool can start from that class. Prefer a different model at least as strong as the builder's. Otherwise use the builder's model if it is in the class and can be started. If neither is possible, stop and ask unless the user-choice rule supplies a reviewer.
With no declared class, use the strongest model the review tool can start. Prefer a different model if tied with the builder's. If the only startable model is weaker than the builder's, use it under this fallback and record reduced assurance. If no model can be started, stop and ask.
At Tier 2 only, using the builder's model requires its highest available effort plus the cold reader. Apply the ordinary cold-reader triggers at other tiers.
Reduced assurance labels a Tier 2 review in exactly three cases: the project has no declared strict-reviewer class, the reviewer uses the builder's model, or the user chooses a reviewer below the default Tier 2 model requirement with recorded acceptance. Record the label and every applicable reason in the review record and pull request text. The Tier 2 review still requires a fresh reviewer-role session, security lens and mechanical evidence.
If the user chooses a reviewer who would not meet the tier's default model requirements, use that choice only with recorded acceptance. The review record and pull request text both name the model as the user's choice and carry a one-line dated English paraphrase of the user's acceptance. Keep the verbatim words private. Without recorded acceptance, apply the default model requirements.
A Tier 1 choice is documented under the user's reviewer choice.
Tier 1 defaults to a reviewer model at least as strong as the builder's and at least at the `medium` floor. Apply the recorded user-choice rule below.

## template/agents/skills/orchestrate-work/references/finish-review.md

Before reading the diff at any tier, record the target branch, remote tip and head in review notes or Tier 0 evidence. Report these and the landed head. Review, tier and reconcile against that base with trusted default-branch tools and rules. Keep any higher default-branch floor.
**Target check.** Verify the branch name against any brief. Match the live name to the record immediately before the move, push, status and merge. For a child, verify the parent merged into that branch before review and require `git merge-base --is-ancestor <parent-merge-sha> <reviewed-sha>` to exit 0. Use the commit that landed the parent. If the pull request does not target the default or an existing integration branch the gate accepts, carries other work or fails verification, stop: no `done`, no `success`, no merge.
If the live target name differs from the record, the review, any acceptance, the status and any `done` are void. Stop landing and merging under either policy. Only a pushed `done` needs a linked replacement item on a new branch and pull request. The builder syncs the new target, including the landed parent for a child. If HEAD is unchanged, make an empty commit or stop. Push the new head for fresh CI and review. An empty commit lifts no block, and neither does a new target. A switch away and back between checks preserves the diff if the head and merge base are unchanged. If the recorded branch advances, even during the switch, follow `merge-work` step 5 or the project's guard. The recorded tip is evidence only. Its movement alone never stops landing, voids review or replaces the item.
On a stop, push nothing. Replace success with failure only under step 7. Undo only your own verified unpushed records. Never reset a dirty tree. If unsure, isolate the checkout. Return findings privately to the dispatcher. For items still in `review`, it leaves passes there and returns blocks to `doing` (`todo` for rejection). It forwards notes to the builder and next reviewer for `review.md` or a light item's `## Review`.
At either tier check, if any floor (the trusted tool's, the builder's when its evidence reports one, as at Tier 0 or where its charter asks for it, the [content-risk check](review-tiers.md#tiers), or the briefed tier) is above that review, push nothing, post nothing and report that a higher-tier review is needed.
**Initial tier check, with or without a tracker.** Compute the floor on `<reviewed-sha>` with the trusted tool and list ("Compute it" in [review tiers](review-tiers.md#compute-it)). Apply the tier rule above before a verdict or any move.
**Final tier check.** Compute the floor on the resulting head with the same trusted tool, base and sensitive list, and apply the tier rule above again before any push.
The tier you record is the tier of the review you performed: Tier 0 is the builder's own check; Tier 1 an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build); Tier 2 a fresh session (a new session with no memory of the build) in the reviewer role with the security lens and mechanical evidence. Apply the reviewer-strength rules in [Reviewer strength](reviewer-strength.md) at both Tier 1 and Tier 2.
The builder stops at `review` above Tier 0; when orchestrated it finishes at Tier 0 only after the orchestrator confirms Tier 0 for the prepared head or, without a work item, when its brief allowed that in advance.
Pin `<reviewed-sha>` with `git rev-parse HEAD` and verify it matches the exact head in your brief.
At Tier 0, pin the prepared SHA the orchestrator confirmed, or the exact head you self-checked when nobody had to confirm one.
Use `<reviewed-sha>` as `<record-base-sha>`, including at Tier 0.
**Whole-range check.** At Tier 0, start at the prepared `<reviewed-sha>` you self-checked.
`git merge-base --is-ancestor <record-base-sha> HEAD` succeeds and `git rev-list --merges <record-base-sha>..HEAD` prints nothing.
Inspect each commit's patch with `git show --no-renames <sha>`: in `brief.md`, only the tool-written fields `status`, `owner_role`, `next_action`, `evidence`, `updated`, `reviewed_by`, `reviewed_agent`, `reviewed_session` and `review_tier` may change.
The work item keeps its own: the `done` move writes `review_tier`, `reviewed_by`, `reviewed_agent` and optional `reviewed_session` into the item's front matter (`agents/protocols/lifecycle.md` (optional integration: lifecycle-protocol)), and the tool refuses a tier-1 or tier-2 `done` by the role that built the item, and (when both `built_session` and `reviewed_session` are recorded) the same session.
The `agent-review` description is `tier=<n> reviewer=<provider>/<model> verdict=<pass|blocking>` (maximum 140 characters). A pass uses `state=success` and `verdict=pass`. A failure status uses `state=failure` and `verdict=blocking` for the same tier and reviewer fields.
The dispatching session states it only for an eligible pull request.
A push to the branch makes the status stale. Recompute the tier on the new diff, have the delta re-reviewed and have the status posted again on the new head.

## template/agents/skills/orchestrate-work/references/merge.md

**Merge** after checking the owner-confirmation rule in "Owner confirmation" above.
Immediately before any merge in step 8 of [the skill](../SKILL.md), even through a guard alone, match the live branch name and landed head to the reviewer's report and apply the target check in [Finish a review](finish-review.md#land-the-record-then-post-the-status), read from the same source as step 3 of the skill says; hold if it is missing. Hold if unverified.
Apply this under both merge policies, including a user-chosen reviewer or a `grant-authority` run. Choosing a reviewer does not confirm the merge.
Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, obtain the owner's confirmation for the exact reviewed head.
Read the owner's confirmation in your own session or in a record the owner wrote. Record a one-line dated English paraphrase in the pull request text naming the reviewed head. Keep the verbatim words private.
A change confined to a grader, evaluator or security code is outside this confirmation rule unless the diff also changes authority-bearing rule text.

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

never: [write product code, answer a question that is meant for the human, mark an item done, merge outside this project's `{{ merge_policy }}` merge policy (AGENTS.md rule 8 and merge-work), change an accepted ADR's decision, document something unverified, downgrade a reviewer's finding, "accept a finding that blocks, or merge over it (only the owner may merge that version, with their own hands)", clear a merge on a disputed severity]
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

## AGENTS.md

Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may act, merge, approve, or use credentials, or the conditions on that authority?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator may also raise the tier for other risks. Never lower the computed tier.
Follow ADR 0054 for model selection, recorded user choices and owner confirmation.
The `agent-review` description is `tier=<n> reviewer=<provider>/<model> verdict=<pass|blocking>` (maximum 140 characters). A pass uses `state=success` and `verdict=pass`. A failure status uses `state=failure` and `verdict=blocking` for the same tier and reviewer fields.
The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
Every rename is Tier 2 because it counts as a deletion plus an addition, with or without edits.
using a model at least as strong as the builder's and at least at the `medium` floor, unless the user chooses a reviewer under ADR 0054's recorded-acceptance rule.

## docs/decisions/0054-merge-gate-and-governance.md

Authority-bearing rule text sets who may act, merge, approve or use credentials, and under what conditions. Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may do one of those things or on what terms?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator may also raise the tier for other risks. Never lower the computed tier.
The `agent-review` description is `tier=<n> reviewer=<provider>/<model> verdict=<pass|blocking>` (maximum 140 characters). A pass uses `state=success` and `verdict=pass`. A failure status uses `state=failure` and `verdict=blocking` for the same tier and reviewer fields.
The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
Every rename is Tier 2 because it counts as a deletion plus an addition, with or without edits.
The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md`. The personal mapping can supply model assignments but cannot declare or override that class.
With a declared class, use a model the review tool can start from that class. Prefer a different model at least as strong as the builder's. Otherwise use the builder's model if it is in the class and can be started. If neither is possible, stop and ask unless the user-choice rule supplies a reviewer.
With no declared class, use the strongest model the review tool can start. Prefer a different model if tied with the builder's. If the only startable model is weaker than the builder's, use it under this fallback and record reduced assurance. If no model can be started, stop and ask.
At Tier 2 only, using the builder's model requires its highest available effort plus the cold reader. Apply the ordinary cold-reader triggers at other tiers.
Reduced assurance labels a Tier 2 review in exactly three cases: the project has no declared strict-reviewer class, the reviewer uses the builder's model, or the user chooses a reviewer below the default Tier 2 model requirement with recorded acceptance. Record the label and every applicable reason in the review record and pull request text. The Tier 2 review still requires a fresh reviewer-role session, security lens and mechanical evidence.
Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, obtain the owner's confirmation for the exact reviewed head.
Read the owner's confirmation in your own session or in a record the owner wrote. Record a one-line dated English paraphrase in the pull request text naming the reviewed head. Keep the verbatim words private.
If the user chooses a reviewer who would not meet the tier's default model requirements, use that choice only with recorded acceptance. The review record and pull request text both name the model as the user's choice and carry a one-line dated English paraphrase of the user's acceptance. Keep the verbatim words private. Without recorded acceptance, apply the default model requirements.
| 0 | At most 50 changed lines, Markdown only, no sensitive path, no deleted or renamed file, no binary file | Builder self-check and CI; the builder posts `tier=0` |
| 1 | At most 300 changed lines, no sensitive path, no deleted or renamed file, no binary file, and either a non-Markdown file or more than 50 changed lines | Independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default |
| 2 | More than 300 changed lines, any sensitive path, any deleted or renamed file, or any binary file | Fresh session (a new session with no memory of the build) in the reviewer role, plus the security lens and mechanical evidence of [ADR 0053](0053-review-method.md) |

## template/agents/models.md

| advisor-associate | At least medium-high | medium | A session of your agent tool that you start |
| advisor-partner | Strongest generally available model, at least high | high | A session of your agent tool that you start |
| second-opinion | A model at least high | high | A fresh session that runs the second-opinion skill |
| orchestrator | A strong planning model, at least medium-high | high | A subagent or separate session of your agent tool |
| builder | A capable coding model, at least medium | high | A subagent or separate session of your agent tool |
| strict-reviewer | Undeclared | See Reviewer strength for the effort required when using the builder's model at Tier 2 | Use for Tier 2 reviews |
The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md`. The personal mapping can supply model assignments but cannot declare or override that class.
Tier 1 defaults to a reviewer model at least as strong as the builder's and at least at the `medium` floor.
For reviewer strength and recorded user choices at both tiers, including the Tier 2 no-class fallback and same-model conditions, see `orchestrate-work/references/reviewer-strength.md` on the trusted default branch or in the `orchestrate-work` sibling skill of a trusted installation.

## template/agents/skills/advisor-partner/references/models.md

For reviewer strength and recorded user choices at both tiers, including the Tier 2 no-class fallback and same-model conditions, see `orchestrate-work/references/reviewer-strength.md` (optional integration: orchestrate-work) on the trusted default branch or in the `orchestrate-work` sibling skill of a trusted installation. If this project requires a governed review and neither source is available, stop and ask for the trusted reference before selecting a reviewer.
The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md` (optional integration: model-mapping). The personal mapping can supply model assignments but cannot declare or override that class.
Tier 1 defaults to a reviewer model at least as strong as the builder's and at least at the `medium` floor.
Read the strict-reviewer class only from the committed `agents/models.md` (optional integration: model-mapping).
For reviewers, apply the review tiers reference above, including its fallback and user-choice rule. The remaining slot rules here apply only to agents other than reviewers.

## template/agents/skills/second-opinion/SKILL.md

description: Gives a second, independent opinion in a fresh session on a decision the main advisor is weighing or the user brings directly. Take the question and neutral facts first, judge options revealed in the same session after a blind answer, and diverge on request.

## template/agents/skills/orchestrate-work/assets/builder-brief.md

Never post `agent-review`, unless I send you a message that tells you to finish at Tier 0, or a line above allows that in advance.

## template/docs/dev/reference/front-matter.md

A model id is the full `<provider>/<model>` pair. The provider is the namespace the runner reports for the model, and the model is its name within that namespace.

## template/agents/skills/merge-work/SKILL.md

Under both policies, if the pull request does not target the default branch or an existing integration branch accepted by every required gate, stop: no `done`, no status, no merge. Now and immediately before step 8's merge command, match the live target branch name and head to the reviewer's report for the landed head (`gh pr view <number> --json baseRefName,headRefOid` on GitHub). Apply the target check in `orchestrate-work`'s `references/finish-review.md`. Stop on missing evidence or a mismatch. A grant cannot supply missing review evidence. For an integration branch also audit and tier the actual target diff and keep the higher floor. For a native stack, only the direct merge call in step 8 changes. Use `agents/components/dependent-prs-stack.md` from the trusted default branch. Never replace a required guard or skip its checks.
Under both policies, apply the content-risk and reviewer-strength rules from `agents/skills/orchestrate-work/references/review-tiers.md` to the reviewed head, including PRs without an item.
Read the review record and PR text for reduced assurance and recorded user choices.
Any head change invalidates this confirmation. Obtain a fresh review of the new head. Require fresh owner confirmation only if the new head changes authority-bearing rule text and its fresh review is Tier 2 with reduced assurance.
Have the builder fix on the branch. After a fix push, obtain a fresh review and restart at step 1. Repeat step 2's owner-confirmation check for the new head.
Merging main changes the head. Recompute the tier, obtain a fresh review and restart at step 1. Repeat step 2's owner-confirmation check for the new head. Under `agent`, the reviewer posts a new status on that head.
Quote an ordinary grant in the pull request description, following the sensitive-content rule in `agents/protocols/escalation.md`. For a grant containing either decision in step 2's paraphrase-only rule, record a one-line dated English paraphrase of the whole grant and keep the verbatim words private.
`owner`: verify the pull request description records the grant's date and exact PR number or branch for either route, in the format from step 1.
Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, obtain the owner's confirmation for the exact reviewed head.
For how to read it, see "Owner confirmation" in `orchestrate-work`'s `references/merge.md` on the trusted default branch.
Record the owner's confirmation and any below-strength reviewer acceptance as one-line dated English paraphrases, including when a merge grant contains either decision. Keep verbatim words private and apply the recording rule in `agents/protocols/escalation.md` to all tracked and forge text, including queue entries.

## template/agents/skills/merge-work/references/github.md

Complete the review checks in `merge-work` step 2 before either merge route.

## template/agents/skills/review-work/SKILL.md

settle the tier and apply reviewer strength and its cold-reader requirement in `agents/skills/orchestrate-work/references/review-tiers.md`, then sweep

## template/agents/skills/orchestrate-work/assets/reviewer-brief.md

You were chosen as <provider>/<model>. If you are another model, stop and say so.
If you are the builder's model, start a cold reader too, before your first review and even when only code changed.

## docs/maintainers/decisions.md

Apply the content-risk raise in root rule 4.
The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
needs an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default.
When a Tier 2 pull request is reviewed outside this class under ADR 0054's recorded user-choice rule, whoever merges it opens one issue for it before the merge and links it in the description.
The issue names the pull request, the reviewer model, the changed files to review first and what to look at ([example](https://github.com/nguyenquocduyloc/workcharter/issues/174)).
Once a strict-class model is available, it reviews the merged change. Fix blocking findings in a new pull request, then close the issue with the result.
The issue is a reminder, not a review: it replaces no gate and never makes a weaker reviewer acceptable. Without the user's recorded acceptance, stop and ask as ADR 0054 says.

## docs/maintainers/runbook.md

1. Pin each historical base and blocked head. Build a private answer key from the original findings on that exact head. Give each expected finding an ID, mechanism, evidence and severity. Freeze the scoring rubric before dispatch.
2. Create independent seeded cases with a private seed key and a clean control from a comparable base. Pin their heads. Score historical, seeded and control results separately. Use the clean control to measure unsupported findings.
3. Reconstruct each round's brief from inputs known at that head. Remove later edits, prior verdicts and clues supplied by fixes. Check that the snapshot has the history, files, tools and permitted source access the brief needs. Give each fresh, read-only reviewer the pinned diff, sanitized brief and selected method revision. Withhold the keys, seed labels, other reviewers' outputs and repository review history. Run the strict reviewer on the same inputs as a control when comparing models.
4. Freeze anonymized review outputs. Give two independent scorers those outputs, the pinned cases and the keys. Keep both scorers blind to reviewer identity and each other's scores. Score each keyed finding by mechanism and severity. Count full matches, partial matches, matches reported below the keyed severity and misses separately. Preserve both scores and reconcile disagreements against the evidence.
5. Classify misses as web when source access prevented a check, setup when the snapshot, brief or tooling prevented it, and method when the reviewer had the needed inputs and still missed it. Record the evidence for each classification, the pinned inputs, model and effort, method revision, tool access, denominators and scorer agreement. Report catch rates by severity along with seed and control outcomes. Treat the answer key as bounded by what the original reviews found.
Ask the owner and stop before invoking the guard until it is recorded.
The `agent-review` description is `tier=<n> reviewer=<provider>/<model> verdict=<pass|blocking>` (maximum 140 characters). A pass uses `state=success` and `verdict=pass`. A failure status uses `state=failure` and `verdict=blocking` for the same tier and reviewer fields.
The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
Every rename is Tier 2 because it counts as a deletion plus an addition, with or without edits.
Before merging changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, obtain the owner's confirmation for the exact reviewed head.
Read the owner's confirmation in your own session or in a record the owner wrote. Record a one-line dated English paraphrase in the pull request text naming the reviewed head. Keep the verbatim words private.
Before merging a Tier 2 pull request reviewed outside the strict-reviewer class by the user's recorded choice, open the [strict re-review issue](decisions.md#strict-reviewer-class).

## .github/pull_request_template.md

Reduced assurance: <!-- If applicable, record the reason here and in the review record. -->
User's reviewer choice: <!-- For a below-strength choice, name the model as the user's choice and record a one-line dated English paraphrase of acceptance here and in the review record. Keep the verbatim words private. -->

## template/.github/pull_request_template.md

Reduced assurance: <!-- If applicable, record the reason here and in the review record. -->
User's reviewer choice: <!-- For a below-strength choice, name the model as the user's choice and record a one-line dated English paraphrase of acceptance here and in the review record. Keep the verbatim words private. -->

## template/work/_templates/review.md

Reduced assurance: _if applicable, record the reason and carry it into the PR text_.
User's reviewer choice: _if below the tier's required strength, name the model as the user's choice and enter a one-line dated English paraphrase of the acceptance here and in the PR text. Keep the verbatim words private_.

## template/agents/skills/case-breakdown/references/method-cold-reader.md

**Trigger:** Follow [review method selection](selection.md#review-methods) and the trusted project's review policy. Run once per pull request, before the first review or Tier 0 finish, and after a fix repeat only what the fix could affect.

## template/agents/protocols/escalation.md

Record answers verbatim in the PR. Link lasting decisions from memory.
Quote ordinary grants with dates in the PR, subject to recording exceptions.
Use dated one-line English paraphrases in tracked and forge text, including queue entries, for decisions over blocks, run approvals, risk acceptances, below-strength reviewer acceptance, reduced-assurance Tier 2 authority-text merge confirmation, and any grant containing either review decision.
Keep exact words in the original session, owner-written record or private git-ignored record. Run approvals and risk acceptances stay verbatim only in that private record.

## template/work/HUMAN.md

Outside those runs, use that paraphrase format for a decision over a block, the owner's confirmation to merge changes to authority-bearing rule text reviewed at Tier 2 with reduced assurance, the user's acceptance of a below-strength reviewer, or a whole grant containing either decision. Otherwise record the human's words, subject to the sensitive-content rule in `agents/protocols/escalation.md`.

## template/agents/skills/advisor-partner/references/extreme.md

Choose models as in [model offers](model-offers.md), within [the model floors](models.md). For reviewers, follow its recorded user-choice rule.

## template/agents/skills/orchestrate-work/references/request-review.md

Choose the reviewer's model by [reviewer strength](reviewer-strength.md). The reviewer is a fresh session that edited nothing in this unit.
Name the target branch and the head at every tier.
In a Git repository, compute it from the resulting diff against the base with the review-tier tool, as [review tiers](review-tiers.md#compute-it) says: from a trusted copy of the tool, or by hand with doubt as Tier 2.
Fill `assets/reviewer-brief.md`, read as `SKILL.md` step 3 says.

## template/agents/skills/orchestrate-work/references/tier-0.md

send its exact SHA and the target branch to the builder, with the message in `assets/tier-0-finish.md`.
The message says when it confirms Tier 0 itself and when the builder needs a new confirmation from you.
A confirmation includes the `done` move when there is an item.

## template/agents/skills/orchestrate-work/references/places/github.md

when a pull request depends on one that is not merged yet, follow "Dependent pull requests" in `agents/protocols/parallel-work.md` (optional integration: parallel-work-protocol).
use the [GitHub stack](../components/dependent-prs-stack.md) where the project already uses stacks or its merge gate supports them, but never where merges must go through the shipped `merge_guarded.py`; else the [plain chain](../components/dependent-prs-chain.md). With a head on a fork, or where pull requests land by squash or rebase, always wait. Edits that overlap the parent's, hand-maintained shared files and decision-record restatements always wait too.

## template/agents/skills/orchestrate-work/references/places/git.md

A unit that is right only on top of another always waits: deliver the first and report the second as blocked, with what unblocks it: the first one in the default branch.

## template/agents/skills/orchestrate-work/assets/tier-0-finish.md

finish only after a new message from me confirms Tier 0 for that exact SHA.
once Tier 0 is confirmed for the prepared SHA, use "Land the record, then post the status" in `<orchestrate-work>/references/finish-review.md`, under either policy (`agent` or `owner`), naming your own provider and model in any status.
