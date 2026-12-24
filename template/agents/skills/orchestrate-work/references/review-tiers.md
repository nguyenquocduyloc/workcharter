# Review tiers

A review tier says how much independent review a pull request needs before it can merge. It is not a model tier. Compute it from the diff against the base branch with the project's review-tier tool; if the project has a merge guard, the guard computes its own floor from the same diff, so never post a tier below it.

## Compute it

```
python3 tools/review_tier.py --base <base> [--head <ref>] [--json]
```

The tool reads `git diff --numstat` and `git diff --name-status` of `<base>...<head>` (default `origin/main` and `HEAD`) and prints the tier and its reasons. It exits 0 with a tier, or 2 when git or its arguments fail. It reads the project's list of sensitive paths from `.github/sensitive-paths.txt` (optional integration: sensitive-list) when the repository has one, else from `agents/sensitive-paths.txt` (optional integration: sensitive-list); `--sensitive FILE` names another. Where the project lacks the tool or the list, take them as [Running on its own](standalone.md#tools) says. With neither copy, compute the same thing by hand from the inputs below.

Who runs it, and when: the builder, on the head it hands over for review, after it commits and pushes its `review` hand-off (report the result with the evidence); the orchestrator in `orchestrate-work` step 5; the reviewer on the head it reviews, then after landing tracked records, as "Land the record, then post the status" in [Finish a review](finish-review.md#land-the-record-then-post-the-status) says.

A tier that decides how a change is reviewed (the orchestrator's decision, the reviewer's) must not come from the checkout under review: a change to `tools/` (optional integration: review-tier-tool) or to the sensitive list would set its own floor. Pin the head and run the default branch's copy of the tool with its list:

```
git fetch origin <default>; tmp=$(mktemp -d); git archive origin/<default> tools agents | tar -x -C "$tmp"
python3 "$tmp/tools/review_tier.py" --base origin/<default> --head <reviewed-sha> --sensitive "$tmp/agents/sensitive-paths.txt"
```

If the default branch has a `.github/sensitive-paths.txt` (optional integration: sensitive-list), use it instead (`git show origin/<default>:.github/sensitive-paths.txt > "$tmp/list"`). If the default branch lacks the tool or the list, follow [Running on its own](standalone.md#tools): the project's from the default branch, else this skill's copy, only from a trusted installation, else by hand with doubt treated as Tier 2; never from the checkout under review. The merge guard computes its own floor independently.

## What it computes

- Changed lines: added plus deleted, from `git diff --numstat <base>...HEAD`. A binary file shows `-` in numstat. The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
- File list: `git diff --name-status <base>...HEAD`. Markdown means every changed file ends in `.md`. A renamed or copied file is judged by its old path too, so renaming `x.py` to `x.md` is not Markdown-only.
- Deletions: a deleted file. Every rename is Tier 2 because it counts as a deletion plus an addition, with or without edits.
- Sensitive paths: the lines of the sensitive-path list; both the old and the new path of a rename are matched. One pattern per line; blank lines and `#` comments are ignored. A name ending in a slash is a directory prefix and a name without `*` is an exact path. `*` matches within one path segment, `**` crosses directories, and a pattern with `*` that ends in a slash is a prefix as well. Other regex characters are literal. The shipped default list covers agent instructions and the harness, CI, the project's tools, `justfile` (optional integration: project-tooling), the Copier answers file, memory facts, ADRs, dependency manifests and lockfiles. Edit it to fit the project: it lives under `agents/` (optional integration: sensitive-list), so a change to it is Tier 2 itself. If a project has no list, treat as sensitive: agent instructions and the agent harness, memory facts and ADRs, CI and workflows, the merge policy and its tooling, dependency manifests, project tooling and generator configuration.

## Tiers

| Tier | When | Review | Who posts `agent-review` |
|---|---|---|---|
| 0 | At most 50 changed lines, every changed file Markdown, no sensitive path, no deleted or renamed file, no binary file | Builder self-check and CI | The builder |
| 1 | At most 300 changed lines, no sensitive path, no deleted or renamed file, no binary file, and either a non-Markdown file or more than 50 changed lines | Independent reviewer (different role from builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default | The reviewer |
| 2 | More than 300 changed lines, any sensitive path, any deleted or renamed file, or any binary file | Fresh session (a new session with no memory of the build) in the reviewer role, with the security lens and mechanical evidence. Apply reviewer strength below | The reviewer |

At tier 2 the security lens always applies, whatever the item's Security review line says, and the reviewer applies it before its verdict. Where the work tracker and the reviewer charter are installed, that is `security-review.md` in the folder of a full item, as the reviewer's `ROLE.md` says (a light item has no folder: the charter's block-and-ask rule applies); elsewhere, record it where the project keeps review notes. The pass itself is never optional.

Authority-bearing rule text sets who may act, merge, approve or use credentials, and under what conditions. Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may do one of those things or on what terms?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator may also raise the tier for other risks. Never lower the computed tier. Apply this content check before reviewing and at the two landing tier checks in [Finish a review](finish-review.md#land-the-record-then-post-the-status).

## Reviewer strength

Tier 1 defaults to a reviewer model at least as strong as the builder's and at least at the `medium` floor. Apply the recorded user-choice rule below.

The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md` (optional integration: model-mapping). The personal mapping can supply model assignments but cannot declare or override that class.

With a declared class, use a model the review tool can start from that class. Prefer a different model at least as strong as the builder's. Otherwise use the builder's model if it is in the class and can be started. If neither is possible, stop and ask unless the user-choice rule supplies a reviewer.

With no declared class, use the strongest model the review tool can start. Prefer a different model if tied with the builder's. If the only startable model is weaker than the builder's, use it under this fallback and record reduced assurance. If no model can be started, stop and ask.

At Tier 2 only, using the builder's model requires its highest available effort plus the cold reader. Apply the ordinary cold-reader triggers at other tiers. For a same-model Tier 2 review, follow `case-breakdown/references/method-cold-reader.md` before the first review, even for code-only changes. Read it from the trusted default branch or the `case-breakdown` sibling skill in a trusted installation. If neither source is available, stop and ask for the trusted reference before review. Reuse that comparison on fixes.

If the user chooses a reviewer who would not meet the tier's default model requirements, use that choice only with recorded acceptance. The review record and pull request text both name the model as the user's choice and carry a one-line dated English paraphrase of the user's acceptance. Keep the verbatim words private. Without recorded acceptance, apply the default model requirements. A Tier 1 choice is documented under the user's reviewer choice.

Reduced assurance labels a Tier 2 review in exactly three cases: the project has no declared strict-reviewer class, the reviewer uses the builder's model, or the user chooses a reviewer below the default Tier 2 model requirement with recorded acceptance. Record the label and every applicable reason in the review record and pull request text. The Tier 2 review still requires a fresh reviewer-role session, security lens and mechanical evidence. Use `review.md`, a light item's `## Review`, or the project's review notes when it has no tracker. Hand the wording to the orchestrator, who puts it in the PR text.

The owner's confirmation before a merge is in [Merge](merge.md#owner-confirmation).

## Land the record, then post the status

This section is now in [Finish a review](finish-review.md#land-the-record-then-post-the-status).

Read what to record, and the target check, there before you read the diff, at any tier. When that check stops a review or a merge, what the dispatcher and the builder do next is there too. Read that file from the same source as step 3 of [the skill](../SKILL.md) says; hold if it is missing.

## The status

This section is now in [Finish a review](finish-review.md#the-status).

For the orchestrator, about the `agent-review` status:

- You never post it for a reviewer.
- For the invoker's consent of a `grant-authority` run to the pass-status write, and for which pull requests you may state it, see the first bullet of [The status](finish-review.md#the-status).
- For what a push to the branch does to the status, see the last bullet of [The status](finish-review.md#the-status).
