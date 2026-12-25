# Maintainer decisions

The limits are in the [root file](../../AGENTS.md); everything here is guidance or the owner's wish. The [runbook](runbook.md) has the
procedures. [Decision records](../decisions/) capture the governing outcomes, and git preserves
the decision history. Pending work belongs in the repository's issues; the [backlog](backlog.md) holds
decided work that is not yet scheduled.

Only `template/` supplies generated projects. A project writes its own ADRs from 0000 using the
scaffold described in [ADR 0032](../decisions/0032-repository-shape-and-modularity.md).

## What the owner prefers
These are the owner's choices. They hold until the owner changes them. The limits stand in the root `AGENTS.md`.

- **Nothing stops a change without a real harm to match.** Wording, length, missing paperwork and a different way of working are no reason. Say what could go wrong, for whom.
- **Agents merge here.** The owner hears about it when something failed or a merge was taken back.
- **The strongest review** goes to the merge script, CI and the rules on who may do what. Tests, decision records and maintainer notes are ordinary changes.
- **Rule text has a limit.** Words make no model honest or careful. A fault that needs an agent to lie, or to read a clear sentence against its meaning, is not worth another sentence. Text that leads an honest reader to a wrong result is a real fault.
- **Test graders** must tell an honest run from an ordinarily wrong one. They need not withstand a run built to fool them.
- **One account:** agents work with the owner's account, so GitHub cannot tell them apart. Before a second person gets access, agents get an account of their own.
- **The owner's own words stay private.** Public text gets one line in your words, with the date.

## Model order for reviews
First `openai/gpt-6.3-astra`, named by the owner on 2026-12-20. If it is not available, the next strongest, without asking. No later review is owed for that.

## Harness

[ADR 0071](../decisions/0071-roles.md) governs the four-role roster
(advisor, orchestrator, builder, reviewer), orchestrator orchestrate and dispatch modes (`medium-high`
for judgment; minimum `medium` for dispatch with every surprise or disputed severity escalated), builder
branch docs before review and multiple related pull requests, where the planner, scribe, architect,
researcher and security roles went, and the admission test, which stays in force with role hats and fresh
independent review. [ADR 0018](../decisions/superseded/0018-fold-the-harness-into-four-roles.md)
superseded the eight-role roster of
[ADR 0006](../decisions/superseded/0006-keep-the-role-roster-and-admission-test.md).
[ADR 0084](../decisions/0084-who-checks-a-change.md) governs the tiers and their tool.
[ADR 0033](../decisions/0033-agent-harness.md) governs the flat skill library and checked lists,
and separates charter routing from skill method.

[ADR 0071](../decisions/0071-roles.md) lets the advisor run
confirmed work one of three ways: do small work itself, orchestrate medium work itself, or delegate
large work to an orchestrator. The earlier
[ADR 0020](../decisions/superseded/0020-let-the-advisor-do-orchestrate-or-delegate.md) superseded only
the advisor's rule of [ADR 0018](../decisions/superseded/0018-fold-the-harness-into-four-roles.md) that
it builds nothing and merges nothing. The review tiers, the guard and the permissions do not change.

[ADR 0082](../decisions/0082-advisor-method.md) applies those routes to `advisor-partner`.
The standalone `advisor-associate` takes everyday work directly. Partner hardcore and extreme
compare a build proposal with the current way before Confirm and wait for the user's
explicit method choice before delivery.

**How technical the advisors are** (owner's direction, 2026-12-23, levels of 2026-12-25). `advisor-associate`,
and `advisor-partner` at `normal`, ask very little and settle the technical part themselves, listed for the user
to veto. `advisor-partner` at `guided` asks in detail what the user wants, and still nothing technical. `hardcore`
and `extreme` go deep into the technical side and ask as many questions as the work can use. Judge every change
to advisor text against the level it touches: a change that makes `normal` or `guided` more technical, or the
deep side ask less, needs the owner's word.

[ADR 0019](../decisions/superseded/0019-retire-the-migration-promise-and-add-a-merge-policy.md)
introduced the question and
[ADR 0026](../decisions/superseded/0026-default-to-owner-merges-and-the-standard-profile-and-drop-unmaintained-adapters.md)
changed its default. [ADR 0086](../decisions/0086-merging.md) governs the
`merge_policy` Copier question (`owner` by default, or `agent`) and `strictness`. They fill five lines in a generated
project's root `AGENTS.md` and its default-branch ruleset. A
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
