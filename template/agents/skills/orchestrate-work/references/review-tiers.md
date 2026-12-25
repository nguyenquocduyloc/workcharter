# Review tiers

A review tier says how much independent review a pull request needs before it can merge. It is not a model tier. Compute it from the diff against the base branch with the project's review-tier tool, or in a folder without Git as [its place file](places/folder.md) says; if the project has a merge guard, the guard computes its own floor from the same diff, so never post a tier below it.

## Compute it

```
python3 tools/review_tier.py --base <base> [--head <ref>] [--plain-repository] [--json]
```

The tool reads `git diff --numstat` and `git diff --name-status` of `<base>...<head>` (default `origin/main` and `HEAD`) and prints the tier and its reasons. It exits 0 with a tier, or 2 when git or its arguments fail. It reads the project's list of sensitive paths from `.github/sensitive-paths.txt` (optional integration: sensitive-list) when the repository has one, else from `agents/sensitive-paths.txt` (optional integration: sensitive-list); `--sensitive FILE` names another. Where the project lacks the tool or the list, take them as [Tools](#tools) says. With neither copy, compute the same thing by hand from the inputs below.

Who runs it, and when: the builder, only when it finishes at Tier 0 or its charter asks for it (report the result with the evidence); the orchestrator in `orchestrate-work` step 5; the reviewer only when the version changed, or when it finishes by "Land the record, then post the status" in [Finish a review](finish-review.md#land-the-record-then-post-the-status), which is every review with a work item or with a merge policy on GitHub, whether it posts or not: on the head it reviews, then after landing tracked records, as that procedure says. Otherwise the reviewer takes the tier from its brief and makes only the content check, which stands there.

A tier that decides how a change is reviewed (the orchestrator's decision, the reviewer's) must not come from the checkout under review: a change to `tools/` (optional integration: review-tier-tool) or to the sensitive list would set its own floor. Pin the head and run the default branch's copy of the tool with its list:

```
git fetch origin <default>; tmp=$(mktemp -d); git archive origin/<default> tools agents | tar -x -C "$tmp"
python3 "$tmp/tools/review_tier.py" --base origin/<default> --head <reviewed-sha> --sensitive "$tmp/agents/sensitive-paths.txt"
```

In a repository that is not a template project, add `--plain-repository`, as [A plain repository](#a-plain-repository) says. Without a remote, write `<default>` for `origin/<default>` and skip the fetch. If the default branch has a `.github/sensitive-paths.txt` (optional integration: sensitive-list), use it instead (`git show origin/<default>:.github/sensitive-paths.txt > "$tmp/list"`). If the default branch lacks the tool or the list, follow [Tools](#tools). The merge guard computes its own floor independently.

## Tools

For the review-tier tool and the reviewed-files tool, use the first that exists, and never one from the checkout under review:

1. The project's `tools/` (optional integration: review-tier-tool), from the default branch.
2. Else this skill's `scripts/` copy, only from a [trusted installation](standalone.md#trusted-installation).
3. Else compute the tier by hand, as "What it computes" below says, and treat doubt as Tier 2. The reviewed-files manifest has no by-hand route: step 7 in [Finish a review](finish-review.md#land-the-record-then-post-the-status) says when it is needed and what to do then.

This holds for the tier the builder reports too, with one exception that can only raise it: where a builder charter names the checkout's own tool, the builder also runs that one and reports the higher of the two tiers.

Run `git fetch origin <default>` first, when there is a remote; without one, write `<default>` for `origin/<default>` here too. `git cat-file -e origin/<default>:tools/review_tier.py` then shows whether the project has the first. From a copy inside the repository, take each script and the list out with `git show origin/<default>:<path>` into a fresh folder. The scripts need Python 3.13 or newer; run them with `python3 -I -B` from the reviewed checkout, with the arguments the commands here and in [Finish a review](finish-review.md#the-status) show. A tool that stops because Python is too old still counts as existing: run it with a newer Python, and with none, compute the tier by hand and treat doubt as Tier 2.

The sensitive list is the project's from the default branch: `.github/sensitive-paths.txt` (optional integration: sensitive-list), else `agents/sensitive-paths.txt` (optional integration: sensitive-list). With neither, pass this skill's [default list](../assets/sensitive-paths.txt) from a trusted installation with `--sensitive`. That list holds common paths only: a change to any other file of a kind named under "What it computes" (CI of another forge, another dependency manifest, another agent's instruction file) is Tier 2 as well.

## What it computes

- Changed lines: added plus deleted, from `git diff --numstat <base>...HEAD`. A binary file shows `-` in numstat. The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1.
- File list: `git diff --name-status <base>...HEAD`. Markdown means every changed file ends in `.md`. A renamed or copied file is judged by its old path too, so renaming `x.py` to `x.md` is not Markdown-only.
- Deletions: a deleted file. Every rename is Tier 2 because it counts as a deletion plus an addition, with or without edits.
- Sensitive paths: the lines of the sensitive-path list; both the old and the new path of a rename are matched. One pattern per line; blank lines and `#` comments are ignored. A name ending in a slash is a directory prefix and a name without `*` is an exact path. `*` matches within one path segment, `**` crosses directories, and a pattern with `*` that ends in a slash is a prefix as well. Other regex characters are literal. The shipped default list covers agent instructions and the harness, CI, the project's tools, `justfile` (optional integration: project-tooling), the Copier answers file, memory facts, ADRs, dependency manifests and lockfiles. Edit it to fit the project: it lives under `agents/` (optional integration: sensitive-list), so a change to it is Tier 2 itself. If a project has no list, treat as sensitive: agent instructions and the agent harness, memory facts and ADRs, CI and workflows, the merge policy and its tooling, dependency manifests, project tooling and generator configuration.

## A plain repository

A **template project** has on its default branch, at the top or in any folder, a review-tier tool, a sensitive list of its own, a merge guard or `.copier-answers.yml` (optional integration: copier). A repository whose root rules name another merge guard counts as one too, and so does one with such a project in a submodule or with these files under other names, although the tool cannot see that. If you cannot tell, treat the repository as one. In a template project the tool's result stands as it is.

In any other repository, run the tool with `--plain-repository` and with the default branch as `--base`. It refuses the option when that branch shows a template project; then run it without. When no changed path is sensitive, old and new paths both, the option counts four cases differently from "What it computes" above and from the table below:

- A rename without changed lines counts as an ordinary change with no lines, judged by both paths.
- A deleted Markdown file counts as ordinary changed lines.
- An added or changed image (`.png`, `.jpg`, `.jpeg`, `.gif`, `.webp`) is Tier 1.
- Size alone does not make a Markdown-only change Tier 2. Above 50 changed lines it is Tier 1.

A deleted file that is not Markdown, any other binary file, a renamed image included, and any sensitive path stay Tier 2. By hand, compute the same. Report both tiers, with and without the option, and the case that made the difference. Then make the content check under the table: it still raises the tier.

## Tiers

| Tier | When | Review | Who posts `agent-review` |
|---|---|---|---|
| 0 | At most 50 changed lines, every changed file Markdown, no sensitive path, no deleted or renamed file, no binary file | Builder self-check and CI | The builder |
| 1 | At most 300 changed lines, no sensitive path, no deleted or renamed file, no binary file, and either a non-Markdown file or more than 50 changed lines | Independent reviewer (different role from builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default | The reviewer |
| 2 | More than 300 changed lines, any sensitive path, any deleted or renamed file, or any binary file | Fresh session (a new session with no memory of the build) in the reviewer role, with the security lens and mechanical evidence. Apply reviewer strength below | The reviewer |

At tier 2 the security lens always applies, whatever the item's Security review line says, and the reviewer applies it before its verdict. Where the work tracker and the reviewer charter are installed, that is `security-review.md` in the folder of a full item, as the reviewer's `ROLE.md` says (a light item has no folder: the charter's block-and-ask rule applies); elsewhere, record it where the project keeps review notes. The pass itself is never optional.

Authority-bearing rule text sets who may act, merge, approve or use credentials, and under what conditions. Raise to Tier 2 at any size for a change to authority-bearing rule text (does it change who may do one of those things or on what terms?), a grader or evaluator (can it change how a result is scored or accepted?), or security code (can it change how a security control enforces its boundary?). Use sensitive-path patterns where paths identify these files. Otherwise raise from the diff. The reviewer or orchestrator also raises the tier for other risks. In doubt, raise it and name the concrete risk as the reason. Never lower the computed tier. A file that tells agents what to do is never Tier 0, whether the sensitive list names it or not. Apply this content check before reviewing, before a builder finishes at Tier 0, and at the two landing tier checks in [Finish a review](finish-review.md#land-the-record-then-post-the-status).

## Reviewer strength

Tier 1 defaults to a reviewer model at least as strong as the builder's and at least at the `medium` floor. Apply the recorded user-choice rule below.

The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md` (optional integration: model-mapping). The personal mapping can supply model assignments but cannot declare or override that class.

With a declared class, use a model the review tool can start from that class. Prefer a different model at least as strong as the builder's. Otherwise use the builder's model if it is in the class and can be started. If neither is possible, stop and ask unless the user-choice rule supplies a reviewer.

With no declared class, use the strongest model the review tool can start. Prefer a different model if tied with the builder's. If the only startable model is weaker than the builder's, use it under this fallback and record reduced assurance. If no model can be started, stop and ask.

At Tier 2 only, using the builder's model requires its highest available effort plus the cold reader. Apply the ordinary cold-reader triggers at other tiers. For a same-model Tier 2 review, follow `case-breakdown/references/method-cold-reader.md` before the first review, even for code-only changes. Read it from the trusted default branch or the `case-breakdown` sibling skill in a trusted installation. If neither source is available, use the definition of a cold reader in [Request a review](request-review.md#the-evidence-before-the-review). Reuse that comparison on fixes.

If the user chooses a reviewer who would not meet the tier's default model requirements, use that choice only with recorded acceptance. The review record and pull request text both name the model as the user's choice and carry a one-line dated English paraphrase of the user's acceptance. Keep the verbatim words private. Without recorded acceptance, apply the default model requirements. A Tier 1 choice is documented under the user's reviewer choice.

Reduced assurance labels a Tier 2 review in exactly three cases: the project has no declared strict-reviewer class, the reviewer uses the builder's model, or the user chooses a reviewer below the default Tier 2 model requirement with recorded acceptance. Record the label and every applicable reason in the review record and pull request text. The Tier 2 review still requires a fresh reviewer-role session, security lens and mechanical evidence. Use `review.md`, a light item's `## Review`, or the record that the place file names when the project has no tracker. Hand the wording to the orchestrator, who puts it in the PR text.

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
