# Decision records

This is the template repository's decision sequence. [ADR 0031](0031-decision-records.md) sets the rules for writing a record: one current record per topic, an accepted record immutable within a major version, and a change of mind restated whole in a new record. Find a topic in the table below and read that one record. Local links resolve from this directory; shipped files cited here are under `../../template/`.

Records before 2026-12-25 name the owner by default. Treat them as suggestions, except where the owner says otherwise.

A generated project has its own [decision directory](../../template/docs/decisions/README.md) and [ADR scaffold](../../template/docs/_templates/adr.md). Its first project ADR is 0000.

## Current

| Topic | Record | Decision |
|---|---|---|
| Decision records | [0031](0031-decision-records.md) | Use MADR records, one current record per topic, immutable within a major version, restated whole on change, renumbered at a new major version or repository. |
| Repository | [0032](0032-repository-shape-and-modularity.md) | One Copier product with `template/` as the single source, separate docs, work and harness, docs by audience and type, the standard profile by default, and a modularity principle. |
| Harness | [0033](0033-agent-harness.md) | Portable, tool-neutral harness under `agents/`: flat skills, checked charter lists, routing in charters and method in skills, Claude Code adapters plus the open-standard paths. |
| Harness | [0034](0034-skill-distribution.md) | Skills run alone or declare the work-tracker dependency, third-party imports keep provenance, and a generated mirror publishes the skills. |
| Skill components | [0091](0091-shared-skill-components-and-explicit-paths.md) | Each skill carries its own copies of shared rules and works when installed alone, and only this repository's tests check the paths that a skill names. |
| Project checks | [0090](0090-project-checks.md) | The project check turns red only for a real fault, makes generated copies again by itself without touching what a person wrote, and looks for clear forms of secrets before each push. |
| Work items and records | [0092](0092-work-items-questions-and-records.md) | A work item is one note for the next session with three states and no gate, and a decision record names the user only when the user chose. |
| Harness | [0071](0071-roles.md) | Four roles chosen by an admission test, orchestrator dispatch and orchestrate modes, builder branch docs and multiple related pull requests, a plain chain or GitHub stack for dependent ones when waiting would stall the work, independence by role and fresh session (different vendor optional), and a role landing its own record on its item branch. |
| Orchestrating | [0077](0077-orchestrating-in-four-places.md) | One core and one place file for GitHub, local Git and a folder without Git, files that open at their step, an answer for every missing gate, and a hand-back where no merge gate exists. |
| Review method | [0061](0061-review-method.md) | Canonical lens catalog and trigger-gated method modules in `case-breakdown` (with owner-only lens removal by recorded risk acceptance), three ordered review passes in one session, evidence bar with `refute-or-promote`, explicit security pass, cold reader, and bounded builder self-review. |
| Who checks a change | [0084](0084-who-checks-a-change.md) | Three tiers by what a mistake could cost, with a short list of files as a floor, small tested code changes without a second reader where the project allows it, one strong reviewer at the top, and one look at files that steer agents. |
| Faults | [0085](0085-faults.md) | Only a real fault stops a merge, two rounds of fixing are followed by a second opinion on the approach, and the user may accept a known fault, a serious one with a yes that names it. |
| Merging | [0086](0086-merging.md) | The user merges unless the project says otherwise, one sentence at the start is enough, permissions may be passed on unchanged, five lines in the root file hold the project's choices, and the merge script reads two of them from the default branch. |
| Governance and releases | [0087](0087-this-repositorys-gate.md) | This repository merges through its own script with green ci-gate and agent-review, every code change gets a second reader, only the owner changes settings, and agents work with the owner's account. |
| Looking things up | [0073](0073-looking-things-up.md) | Builders and reviewers look things up at three fixed moments, use official sources by default and leave one line; only a missing line after a failed fix blocks. |
| Looking things up | [0079](0079-advisor-look-first.md) | Adds to 0082: both advisors look for existing solutions and current sources before they advise and leave one checked line per investigation, and a choice that is hard to undo or reaches outside becomes a question when sources did not settle it. |
| Working with the owner | [0082](0082-advisor-method.md) | Standalone associate and partner, private plans, frontier rounds, advisors for single topics with the main advisor's rights after the user's yes, delivery Confirm, and explicit method selection after a baseline check at deeper intensities. |
| Working with the owner | [0083](0083-advisor-merge-word-and-briefs.md) | Adds to 0082: the user's earlier word on merging covers the repaired version up to `long`, for merging only and under the merge policy, a merge by a topic's advisor needs a yes that names it and the pull request, and a brief is checked against the rules and the confirmed decisions before it goes out. |
| Governance and releases | [0040](0040-releases-and-versions.md) | Python 3.13 and Copier 9.6 floors, breaking releases with manual steps instead of a promised migration, and the v0.x release line. |
| Working with the owner | [0076](0076-asking-and-authority.md) | Asking, question format and escalation, private questions for an absent human that the next session shows, worth and pushback, and time-bound authority for confirmed plans. |

## Superseded

The old records keep their original text; only their front matter marks them superseded. Read the current record named in the last column.

| Record | Title | Superseded by |
|---|---|---|
| [0000](superseded/0000-use-madr-for-decision-records.md) | Use MADR for decision records | [0031](0031-decision-records.md) |
| [0001](superseded/0001-consolidate-the-template-and-harness.md) | Consolidate the template and harness | [0032](0032-repository-shape-and-modularity.md) |
| [0002](superseded/0002-use-template-as-the-single-source.md) | Use template/ as the single source | [0032](0032-repository-shape-and-modularity.md) |
| [0003](superseded/0003-separate-docs-work-and-harness.md) | Separate docs, work and harness | [0032](0032-repository-shape-and-modularity.md) |
| [0004](superseded/0004-organize-docs-by-audience-and-type.md) | Organize docs by audience and type | [0032](0032-repository-shape-and-modularity.md) |
| [0005](superseded/0005-keep-the-harness-tool-neutral.md) | Keep the harness tool-neutral | [0033](0033-agent-harness.md) |
| [0006](superseded/0006-keep-the-role-roster-and-admission-test.md) | Keep the role roster and admission test | [0071](0071-roles.md) |
| [0007](superseded/0007-use-flat-skills-and-charter-skill-lists.md) | Use flat skills and charter skill lists | [0033](0033-agent-harness.md) |
| [0008](superseded/0008-separate-charter-routing-from-skill-method.md) | Separate charter routing from skill method | [0033](0033-agent-harness.md) |
| [0009](superseded/0009-declare-skill-dependencies-for-standalone-installation.md) | Declare skill dependencies for standalone installation | [0034](0034-skill-distribution.md) |
| [0010](superseded/0010-curate-third-party-skill-imports.md) | Curate third-party skill imports | [0034](0034-skill-distribution.md) |
| [0011](superseded/0011-require-python-3-13.md) | Require Python 3.13 | [0040](0040-releases-and-versions.md) |
| [0012](superseded/0012-start-releases-at-v0-1-0.md) | Start releases at v0.1.0 | [0040](0040-releases-and-versions.md) |
| [0013](superseded/0013-single-owner-organization-access.md) | Keep single-owner organization access | [0087](0087-this-repositorys-gate.md) |
| [0014](superseded/0014-protect-main-and-report-security-privately.md) | Protect main and report security privately | [0087](0087-this-repositorys-gate.md) |
| [0015](superseded/0015-delegate-merges-under-a-guard.md) | Delegate merges to the orchestrator under a guard | [0087](0087-this-repositorys-gate.md) |
| [0016](superseded/0016-delegate-authority-by-grant.md) | Delegate authority by grant | [0076](0076-asking-and-authority.md) |
| [0017](superseded/0017-agent-review-replaces-owner-approval.md) | Agent review replaces owner approval for merges | [0087](0087-this-repositorys-gate.md) |
| [0018](superseded/0018-fold-the-harness-into-four-roles.md) | Fold the harness into four roles | [0071](0071-roles.md), [0087](0087-this-repositorys-gate.md) |
| [0019](superseded/0019-retire-the-migration-promise-and-add-a-merge-policy.md) | Retire the migration promise and add a merge policy question | [0086](0086-merging.md), [0040](0040-releases-and-versions.md) |
| [0020](superseded/0020-let-the-advisor-do-orchestrate-or-delegate.md) | Let the advisor do, orchestrate or delegate the work | [0071](0071-roles.md) |
| [0021](superseded/0021-ship-a-merge-guard-to-generated-projects.md) | Ship a merge guard to generated projects | [0086](0086-merging.md) |
| [0022](superseded/0022-route-agent-merges-through-the-shipped-guard.md) | Route agent merges through the shipped guard | [0086](0086-merging.md) |
| [0023](superseded/0023-define-who-asks-the-owner.md) | Define who asks the owner | [0076](0076-asking-and-authority.md) |
| [0024](superseded/0024-let-a-role-land-its-own-record.md) | Let a role land its own record on the item branch | [0071](0071-roles.md) |
| [0025](superseded/0025-move-the-repository-to-the-owners-personal-account.md) | Move the repository to the owner's personal account | [0087](0087-this-repositorys-gate.md) |
| [0026](superseded/0026-default-to-owner-merges-and-the-standard-profile-and-drop-unmaintained-adapters.md) | Default to owner merges and the standard profile, and drop unmaintained adapters | [0032](0032-repository-shape-and-modularity.md), [0033](0033-agent-harness.md), [0086](0086-merging.md) |
| [0027](superseded/0027-publish-the-skills-through-a-generated-mirror-repository.md) | Publish the skills through a generated mirror repository | [0034](0034-skill-distribution.md) |
| [0028](superseded/0028-ask-clarifying-and-decision-questions-and-keep-an-advisor-plan.md) | Ask clarifying and decision questions and keep an advisor plan | [0082](0082-advisor-method.md), [0076](0076-asking-and-authority.md) |
| [0029](superseded/0029-ground-and-judge-the-advisors-recommendations.md) | Ground and judge the advisor's recommendations | [0082](0082-advisor-method.md), [0076](0076-asking-and-authority.md) |
| [0030](superseded/0030-add-second-opinion-skill-and-drop-delegated-mode.md) | Add a second-opinion skill and drop delegated mode | [0082](0082-advisor-method.md) |
| [0035](superseded/0035-roles.md) | Roles | [0071](0071-roles.md) |
| [0036](superseded/0036-asking-and-authority.md) | Asking the owner and authority | [0076](0076-asking-and-authority.md) |
| [0037](superseded/0037-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0038](superseded/0038-merge-gate-and-governance.md) | This repository's merge gate and governance | [0084](0084-who-checks-a-change.md), [0086](0086-merging.md), [0087](0087-this-repositorys-gate.md) |
| [0039](superseded/0039-generated-merge-policy.md) | Generated projects' merge policy and guard | [0086](0086-merging.md) |
| [0041](superseded/0041-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0042](superseded/0042-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0043](superseded/0043-merge-gate-and-governance.md) | This repository's merge gate and governance | [0084](0084-who-checks-a-change.md), [0086](0086-merging.md), [0087](0087-this-repositorys-gate.md) |
| [0044](superseded/0044-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0045](superseded/0045-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0046](superseded/0046-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0047](superseded/0047-review-method.md) | Review method | [0061](0061-review-method.md) |
| [0048](superseded/0048-fix-loops.md) | Fix loops | [0085](0085-faults.md) |
| [0049](superseded/0049-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0050](superseded/0050-merge-gate-and-governance.md) | This repository's merge gate and governance | [0084](0084-who-checks-a-change.md), [0086](0086-merging.md), [0087](0087-this-repositorys-gate.md) |
| [0051](superseded/0051-roles.md) | Roles | [0071](0071-roles.md) |
| [0052](superseded/0052-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0053](superseded/0053-review-method.md) | Review method | [0061](0061-review-method.md) |
| [0054](superseded/0054-merge-gate-and-governance.md) | This repository's merge gate and governance | [0084](0084-who-checks-a-change.md), [0085](0085-faults.md), [0086](0086-merging.md), [0087](0087-this-repositorys-gate.md) |
| [0055](superseded/0055-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0056](superseded/0056-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0057](superseded/0057-shared-skill-components.md) | Shared skill components and skill load checks | [0091](0091-shared-skill-components-and-explicit-paths.md) |
| [0058](superseded/0058-quality-levels-and-fix-loops.md) | Quality levels and fix loops | [0085](0085-faults.md) |
| [0059](superseded/0059-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0060](superseded/0060-roles.md) | Roles | [0071](0071-roles.md) |
| [0062](superseded/0062-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0063](superseded/0063-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0064](superseded/0064-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0065](superseded/0065-shared-skill-components-and-explicit-paths.md) | Shared skill components and explicit paths | [0091](0091-shared-skill-components-and-explicit-paths.md) |
| [0066](superseded/0066-asking-and-authority.md) | Asking the human and authority | [0076](0076-asking-and-authority.md) |
| [0067](superseded/0067-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0068](superseded/0068-shared-skill-components-and-explicit-paths.md) | Shared skill components and explicit paths | [0091](0091-shared-skill-components-and-explicit-paths.md) |
| [0069](superseded/0069-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0070](superseded/0070-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0072](superseded/0072-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0074](superseded/0074-quality-levels-and-fix-loops.md) | Quality levels and fix loops | [0085](0085-faults.md) |
| [0075](superseded/0075-advisor-method.md) | Advisor method | [0082](0082-advisor-method.md) |
| [0078](superseded/0078-review-loop.md) | The review loop | [0084](0084-who-checks-a-change.md) |
| [0080](superseded/0080-advisor-merge-word-and-briefs.md) | The advisor's merge word and brief check | [0083](0083-advisor-merge-word-and-briefs.md) |
| [0081](superseded/0081-the-persons-word.md) | The person's word | [0086](0086-merging.md) |

Merges since pull request #97 carry `Merged-under: merge_policy=agent`; earlier merges carry `Delegated-under: ADR-0011`, `ADR-0015` or `ADR-0017`, read against the record named.
