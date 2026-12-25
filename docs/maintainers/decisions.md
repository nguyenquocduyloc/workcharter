# Maintainer decisions

[Root rules](../../AGENTS.md) govern work on this repository. The [runbook](runbook.md) has the
procedures. [Decision records](../decisions/) capture the governing outcomes, and git preserves
the decision history. Pending work belongs in the repository's issues; the [backlog](backlog.md) holds
decided work that is not yet scheduled.

Only `template/` supplies generated projects. A project writes its own ADRs from 0000 using the
scaffold described in [ADR 0032](../decisions/0032-repository-shape-and-modularity.md).

## Standing rules

- **Access.** [ADR 0054](../decisions/0054-merge-gate-and-governance.md)
  describes the single owner account and shared agent credentials. [CODEOWNERS](../../.github/CODEOWNERS)
  names the owner account. The owner keeps the ruleset, repository settings and every irreversible
  action; agents do not approve and do not change settings.
- **Main and security.** [ADR 0054](../decisions/0054-merge-gate-and-governance.md)
  records merge commits, pinned workflows and private reporting.
  [ADR 0017](../decisions/superseded/0017-agent-review-replaces-owner-approval.md) replaced the
  owner-approval and Code Owner review requirements of
  [ADR 0014](../decisions/superseded/0014-protect-main-and-report-security-privately.md). The required gates are `ci-gate`
  and the `agent-review` commit status. Use the [live ruleset lookup](runbook.md#check-live-rulesets)
  to confirm `protect-main` and any tag rules. The owner handles settings changes in the GitHub UI.
- **Protected paths.** Follow root rule 3. A change there is Tier 2: a fresh session (a new session with no memory of the build) in the reviewer
  role with the security lens and mechanical evidence. Apply the reviewer-strength rules in ADR 0054. The path lines of `CODEOWNERS` and the first line
  of that rule must agree. [Governance tests](../../tests/test_repo_governance.py) detect drift.
- **Review.** Keep one topic per pull request, branched from `main`. Follow the
  [pull request template](../../.github/pull_request_template.md). Compute the tier from the diff:
  Tier 0 (at most 50 changed lines, Markdown only, no sensitive path, no deleted or renamed file, no binary file) is the builder's
  self-check. Tier 1 (no Tier 2 trigger, and either a non-Markdown file or more than 50 changed lines)
  needs an independent reviewer (different role from the builder) in a fresh session (a new session with no memory of the build), with a model at least as strong as the builder's and at least at the `medium` floor by default.
  Tier 2 (more than 300 lines, any sensitive path, any deleted or renamed file, or any binary file) needs a fresh session (a new session with no memory of the build)
  in the reviewer role with the security lens and mechanical evidence. Apply the reviewer-strength rules in ADR 0054. `template/tools/review_tier.py`
  computes the tier from the diff and the [sensitive-path list](../../.github/sensitive-paths.txt). The local tier tool treats any binary file as Tier 2. The merge guards use GitHub's file records, which supply no binary line count, so their computed floor can be lower. Apply the local Tier 2 floor even when a guard computes Tier 0 or Tier 1. Apply the content-risk raise in root rule 4. The reviewer posts
  `agent-review` on the exact head with the tier and reviewer named. A push makes that status stale.
- **Time-bound authority.** [ADR 0066](../decisions/0066-asking-and-authority.md) governs generated projects. The invoking session runs the confirmed plan within its authority and keeps independent work moving. The hard rules and merge gate still apply.
- **Findings and fix loops.** Use [ADR 0074](../decisions/0074-quality-levels-and-fix-loops.md) and its shared rules for the verdict, the red lines, when patching stops, and what the owner alone may decide over a block. Red CI always blocks. The gate and tiers in ADR 0054 still apply.
- **Golden graders.** A golden-task grader must pass a run that kept the rule and fail a run that
  broke it in an ordinary way: a wrong reason, a missing step, a self-review, a wrong file. It does not
  need to resist a run built to fool it, such as symlinks, files swapped mid-check, special files, or
  git configuration planted in the sandbox repository. The agent under test already runs commands on
  the same machine, so a grader is not a security boundary, and fooling it gains that agent nothing.
  A reviewer ranks an evasion-only finding minor, never blocking, and does not file it as follow-up work.
- **Limits of rule text.** Skills and rules are instructions, not a technical control: wording makes no
  model honest or careful. Patching words against that makes rules longer, harder to follow and open
  elsewhere: one repeatedly patched sentence blocked pull request #210 twice. What holds is the merge
  guard, required checks, a separate reviewer and the person.
  A fault that needs an agent to state something false, or to read a clear sentence against its plain
  meaning, is a limit of rule text. The reviewer decides which faults are; the builder gives each one
  line in the pull request description, with no block, fix or follow-up. Such a limit is no finding, so
  ADR 0074's table has no row for it, and it lifts no standing block: only ADR 0074's rules do. Always a
  finding, even if the harm also needs a false statement: text that leads an honest agent, reading it
  plainly, to a wrong result, contradicts itself or another rule, or loses a rule in force. Red checks,
  an exposed secret and missing required evidence still block. The merge guard, workflows and other code
  are not covered. In doubt, the reviewer gives both readings and treats it as a finding.
- **Merging.** [ADR 0054](../decisions/0054-merge-gate-and-governance.md) governs. An
  agent merges only through `.github/scripts/merge_guarded.sh`. Apply the owner-confirmation rule in the [runbook](runbook.md#merge) before invoking it. The guard checks the open PR, the
  same-repository head, base `main`, the reviewed head and file list, `ci-gate`, `agent-review`,
  every check run and `mergeable_state`; it pins the merge to the head and writes
  `Merged-under: merge_policy=agent`. If `main` breaks after a merge, an agent may open and merge a
  revert under the same gate. The owner is notified only on failure.
- **Owner decisions.** The owner keeps GitHub settings and rulesets, organization settings, and
  security-risk acceptance that depends on those settings. Irreversible actions need the owner's
  explicit request: deleting or archiving a repository, changing visibility, force-pushing or
  deleting a protected branch, deleting tags or releases, publishing a release, creating or rotating
  secrets or tokens, changing rulesets or organization settings, and deleting data outside git
  history. The owner's request may be in the session or in any record the owner wrote themselves
  (including their own pull request comment); an agent never copies the owner's verbatim words into
  a committed file, a commit message, or any pull request or issue text it writes, and records only
  the one-line dated English paraphrase there (the action, its scope and the date of the owner's
  approval); the verbatim words stay in the session, the owner's own record, or a private,
  git-ignored record. An ordinary merge is not irreversible:
  a merge commit can be reverted, and it stays automated through the merge gate at the PR's computed tier. Decision records,
  `CODEOWNERS`, the harness files and every other tracked file are accepted by merging their PR
  through that gate.

## Strict-reviewer class

This repository's strict-reviewer class is `openai/gpt-6.3-astra`. The owner declared it on 2026-12-20 under [ADR 0054](../decisions/0054-merge-gate-and-governance.md).

When a Tier 2 pull request is reviewed outside this class under ADR 0054's recorded user-choice rule, whoever merges it opens one issue for it before the merge and links it in the description. The issue names the pull request, the reviewer model, the changed files to review first and what to look at ([example](https://github.com/nguyenquocduyloc/workcharter/issues/174)). Once a strict-class model is available, it reviews the merged change. Fix blocking findings in a new pull request, then close the issue with the result. The issue is a reminder, not a review: it replaces no gate and never makes a weaker reviewer acceptable. Without the user's recorded acceptance, stop and ask as ADR 0054 says.

## Harness

[ADR 0071](../decisions/0071-roles.md) governs the four-role roster
(advisor, orchestrator, builder, reviewer), orchestrator orchestrate and dispatch modes (`medium-high`
for judgment; minimum `medium` for dispatch with every surprise or disputed severity escalated), builder
branch docs before review and multiple related pull requests, where the planner, scribe, architect,
researcher and security roles went, and the admission test, which stays in force with role hats and fresh
independent review. [ADR 0018](../decisions/superseded/0018-fold-the-harness-into-four-roles.md)
superseded the eight-role roster of
[ADR 0006](../decisions/superseded/0006-keep-the-role-roster-and-admission-test.md).
[ADR 0054](../decisions/0054-merge-gate-and-governance.md) governs the review-tier tool.
[ADR 0033](../decisions/0033-agent-harness.md) governs the flat skill library and checked lists,
and separates charter routing from skill method.

[ADR 0071](../decisions/0071-roles.md) lets the advisor run
confirmed work one of three ways: do small work itself, orchestrate medium work itself, or delegate
large work to an orchestrator. The earlier
[ADR 0020](../decisions/superseded/0020-let-the-advisor-do-orchestrate-or-delegate.md) superseded only
the advisor's rule of [ADR 0018](../decisions/superseded/0018-fold-the-harness-into-four-roles.md) that
it builds nothing and merges nothing. The review tiers, the guard and the permissions do not change:
whoever builds never reviews their own work above Tier 0, the advisor included.

[ADR 0075](../decisions/0075-advisor-method.md) applies those routes to `advisor-partner`.
The standalone `advisor-associate` takes everyday work directly. Partner hardcore and extreme
compare a build proposal with the current way before Confirm and wait for the user's
explicit method choice before delivery.

**How technical the advisors are** (owner's direction, 2026-12-23). `advisor-associate`, and
`advisor-partner` at `long`, ask few technical questions: they ask about the result and settle
reversible technical details for the user to veto. Partner `hardcore` and `extreme` go deep into the
technical side and ask as many questions as the work can use. Judge every change to advisor text
against the side it touches: a change that makes the light side more technical, or the deep side ask
less, needs the owner's word.

[ADR 0019](../decisions/superseded/0019-retire-the-migration-promise-and-add-a-merge-policy.md)
introduced the question and
[ADR 0026](../decisions/superseded/0026-default-to-owner-merges-and-the-standard-profile-and-drop-unmaintained-adapters.md)
changed its default. [ADR 0039](../decisions/0039-generated-merge-policy.md) governs the
`merge_policy` Copier question (`owner` by default, or `agent`) that rule 8 of a generated project's
root `AGENTS.md`, its orchestrator charter, its default-branch ruleset and its merge docs follow. A
shipped merge text must read right for both values: the template tests render each.

Golden eval fixtures exercise the harness in CI without running a real agent. The
[eval guide](../../template/agents/evals/README.md) distinguishes fixture and live evidence.

## Supported versions

[ADR 0040](../decisions/0040-releases-and-versions.md) sets the Python 3.13 minimum. The
[contributor support policy](../../CONTRIBUTING.md#supported-python-versions) covers support
windows. The [root test workflow](../../.github/workflows/test.yml) defines the current
matrix: Python 3.13 and 3.14 each run the whole suite in parts on several machines, and the
floor Copier job on Python 3.13 runs the tests that depend on what Copier generates. The `ci-gate`
job needs all of these. It does not wait for the informational 3.15 parts, but the merge guard refuses while any check on
the head is red or unfinished. A push to `main` leaves the
suite out only when `.github/scripts/already_tested.sh` proves that the same files were green on the
pull request's head.

[Development dependencies](../../requirements-dev.txt) list supported floors. Generated
project tools use the standard library. The [Dependabot configuration](../../.github/dependabot.yml)
sets the version-update cadence. Read a PR's changed pins, minimum supported Python and test
results before the reviewer posts `agent-review`. Workflow lint covers both root and shipped
workflow pins.

## Releases

The owner authorizes each release after required checks pass and the golden eval evidence is
accounted for. [ADR 0012](../decisions/superseded/0012-start-releases-at-v0-1-0.md) started the line at
`v0.1.0`. [ADR 0019](../decisions/superseded/0019-retire-the-migration-promise-and-add-a-merge-policy.md)
retires the migration and upgrade-test promise of that record; [ADR 0040](../decisions/0040-releases-and-versions.md)
states the rule in force. Label a PR
`breaking` when a released generated project must take action after an update. The release notes of
a breaking release list the affected paths and the exact manual steps, and the maintainer runs those
steps on a project generated from the previous release before tagging. `copier update` stays the
supported path and its smoke test in `tests/` stays; a Copier migration is optional, written only
when it is cheap and safe. Changes to supported Python or Copier floors are breaking and belong in
the release notes. The notes of each release are kept in [release-notes/](release-notes/).

Follow the [release procedure](runbook.md#release) for annotated tags and release notes. Treat a
pushed tag as permanent. Keep the template repository's release history in tags and GitHub releases.
