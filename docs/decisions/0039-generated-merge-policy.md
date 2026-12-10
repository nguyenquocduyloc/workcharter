---
title: Generated projects' merge policy and guard
type: decision
status: accepted
summary: A generated project chooses its merge policy with a Copier question (owner by default, or agent), gets a Python merge guard with the github module, and under agent merges through that guard routed from the default branch.
date: 2026-12-10
decision_makers: human
supersedes: ["0019", "0021", "0022", "0026"]
---
# 0039: Generated projects' merge policy and guard

## Context

This repository removed the owner from the per-pull-request path (see the merge gate record), and a generated project needs its own answer to who merges, with the risk of that choice written down. A project's ruleset can require a status named `agent-review` on the head, but it does not read the status description, so nothing machine-checks that the tier is not below the floor, that the changed files are the ones the reviewer saw, or that the pull request is not from a fork. A shipped guard that no instruction tells an agent to run is not a gate. The pull request being merged must not decide how it is merged: not the policy, not whether the guard exists, not the instructions or commands that run it.

## Decision

- **The `merge_policy` question.** `copier.yml` asks `merge_policy` after `enable_claude_adapter`: `owner` (the default) or `agent`, stored in `.copier-answers.yml`. A user opts into `agent` with `--data merge_policy=agent` at `copier copy`, or with `python -m copier update --trust --data merge_policy=agent` for an existing project. Copier keeps recorded answers, so an existing project does not change policy because the default changed.
- **The policy is plain text in the generated files.** Rule 8 of the root `AGENTS.md` and the orchestrator charter name the policy; both are rendered. The `merge-work` and `orchestrate-work` skills stay policy-neutral text that points to rule 8, so a skill installed on its own still works.
- **Under `agent`**, the orchestrator merges, through `merge-work`, when the required checks and an `agent-review` commit status from the reviewer are green on the exact head, the status names a tier not below the floor that `tools/review_tier.py` computes, and the pull request is from the same repository. The merge is a merge commit pinned to that head. Anything irreversible, costly or risky still goes to the owner. **Under `owner`**, a merge needs the owner's grant in their own words.
- **Ruleset.** The default-branch ruleset requires the status `check`, and under `agent` also `agent-review`. Both keep zero required approvals, because a repository with one human cannot approve its own pull request; one approval stays the documented variant for a team.
- **Explanation page.** `docs/dev/explanation/merge-policy.md` says what `agent` trades away (no human reads each change; a status GitHub cannot attribute; pull request text as input for agents; the reach of a bad merge), when to choose `owner`, and how to change the policy. Root `AGENTS.md` links to it.
- **The guard ships with the `github` module.** `tools/merge_guarded.py` is standard-library Python plus the `gh` CLI, with no `jq`. It imports the tier computation and the pattern parsing from `review_tier.py`, so the floor logic exists once, and every `gh` call goes through one wrapper so tests drive it with a fake. It is a `github` path in `modules.json`, a Copier exclusion when `github` is not enabled, and a row in the tools and commands docs; `remove_module.py github --apply` removes it with its rows.
- **This repository keeps its bash guard** unchanged. A parity test feeds the same changed files to the shipped guard, `review_tier.py` and the bash guard and requires the same tier floor; the shipped guard is never the looser one.
- **What the guard is.** Running the guard grants no authority; the merge procedure still decides whether a merge may happen and who authorizes it. The guard reads `merge_policy` from the default branch only to apply its own conditions: under `owner` it requires `--owner-granted` and under `agent` it refuses that flag, and the flag only records a grant the caller already has, which the guard cannot check. It checks the same machine conditions under both policies: the pull request is open, not a draft and from a branch of the same repository; its base is the default branch and its head is the reviewed commit; its changed files equal the reviewed-files manifest; the merge policy and the sensitive-path list come from the default branch's head, never from the pull request; every check run is green and the required `check` is green from GitHub Actions; the newest `agent-review` status on that head names a tier and a reviewer and is not below the computed floor; and `mergeable_state` is `clean`. It then merges with a merge commit pinned to the head, with a message ending `Merged-under: merge_policy=<policy>`, and verifies the result. It runs from a clean, trusted checkout of the default branch's head, never from the item branch. It never approves, posts a status or reads a secret.
- **Routing under `agent`.** Rule 8 sends the orchestrator through the merge-guard recipe in the `merge-work` skill's GitHub reference, taken from the default branch, when the default branch has `tools/merge_guarded.py`, and through `merge-work` otherwise. Under `owner` a merge needs the owner's own grant, and the recipe is optional after it. The default branch decides the route, never the item branch: the policy is read from the default branch's commit with git alone, a short bootstrap is the only executable part not taken from that trusted commit, and the route holds only for that commit's sha. If the default branch moves, the route and the authority are void and the procedure restarts.
- **Manifest and manual gate.** The reviewer records the reviewed-files manifest from the diff it reviewed and reconciles it with the pull request's live file list before posting `agent-review`; the manifest is never made at merge time. A project without the guard keeps the manual gate of `merge-work`, with the tier floor computed by the default branch's own tool and sensitive-path list, never the checkout's. Only the newest `agent-review` status counts.

## Considered and rejected

- `agent` as the default policy: a first-time user would meet autonomous merges before choosing them.
- Only one policy, or a settings file that tools read: one policy fails the other kind of project, and a settings file is a second source that nothing reads but prose.
- Shipping a copy of the bash guard with `jq`: a project's tools may not assume `jq`, and a second copy of the tier floor would drift.
- Leaving the guard unrouted: under `agent` the gate would stay an agent reading a skill.
- Running the guard from the checkout the agent works in: the item branch carries the instructions, the guard and the policy file, so a pull request could choose its own route.

## Consequences

- A project chooses who merges once, sees the default's risk, and can change the answer later.
- Under `agent` the merge goes through a script that refuses a moved head, a changed file list, a fork, a red check, a missing status or a tier below the floor, and a pull request cannot loosen the policy, the sensitive paths or the instructions it is merged by.
- The guard needs `gh`, a clone whose remote names the repository, a clean checkout of the default branch, automatic deletion of head branches and the default branch named `main`; the supported host is github.com. It cannot tell who posted `agent-review` or whether the review was honest, cannot see the owner's grant, and does not stop a token with admin rights from merging around it.
- The routing adds instruction text and two executable blocks that a reader must trust by reading; the policy parser in the recipe is a copy that tests keep identical to the guard's.

## Where it runs

- [Copier questions](../../copier.yml); [merge policy page](../../template/docs/dev/explanation/merge-policy.md).
- [Guard](../../template/tools/merge_guarded.py) (its help and header hold the checks, the manifest format, the policy grammar and the exit codes) and its shipped tests, [`tool-tests/test_merge_guarded.py`](../../tool-tests/test_merge_guarded.py).
- [`merge-work`](../../template/agents/skills/merge-work/SKILL.md) and its [GitHub reference](../../template/agents/skills/merge-work/references/github.md) (bootstrap, policy check, recipe, manifest and reconcile blocks); [review tiers](../../template/agents/skills/orchestrate-work/references/review-tiers.md).
- [Template-level guard tests](../../tests/test_generated_merge_guard.py) and [template tests](../../tests/test_template.py); [module manifest](../../template/tools/modules.json).
