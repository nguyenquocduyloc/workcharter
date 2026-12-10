# Decision records

This is the template repository's decision sequence. [ADR 0031](0031-decision-records.md) sets the rules for writing a record: one current record per topic, an accepted record immutable within a major version, and a change of mind restated whole in a new record. Find a topic in the table below and read that one record. Local links resolve from this directory; shipped files cited here are under `../../template/`.

A generated project has its own [decision directory](../../template/docs/decisions/README.md) and [ADR scaffold](../../template/docs/_templates/adr.md). Its first project ADR is 0000.

## Current

| Topic | Record | Decision |
|---|---|---|
| Decision records | [0031](0031-decision-records.md) | Use MADR records, one current record per topic, immutable within a major version, restated whole on change, renumbered at a new major version or repository. |
| Repository | [0032](0032-repository-shape-and-modularity.md) | One Copier product with `template/` as the single source, separate docs, work and harness, docs by audience and type, the standard profile by default, and a modularity principle. |
| Harness | [0033](0033-agent-harness.md) | Portable, tool-neutral harness under `agents/`: flat skills, checked charter lists, routing in charters and method in skills, Claude Code adapters plus the open-standard paths. |
| Harness | [0034](0034-skill-distribution.md) | Skills run alone or declare the work-tracker dependency, third-party imports keep provenance, and a generated mirror publishes the skills. |
| Harness | [0035](0035-roles.md) | Four roles chosen by an admission test, the advisor's three ways to run confirmed work, and a role landing its own record on its item branch. |
| Working with the owner | [0036](0036-asking-and-authority.md) | Who asks the owner, two kinds of question and their format, worth and pushback, and what counts as the human's grant. |
| Working with the owner | [0037](0037-advisor-method.md) | Frontier rounds, the advisor plan, grounded and version-matched advice, the Evaluation Lens, and a blind second opinion on high-tier models. |
| Governance and releases | [0038](0038-merge-gate-and-governance.md) | This repository's merge gate (`ci-gate` and `agent-review`, review tiers, the head-pinned guard), protected main and the owner's single account. |
| Governance and releases | [0039](0039-generated-merge-policy.md) | A generated project's merge policy question (owner by default), its Python merge guard and the routing under `agent`. |
| Governance and releases | [0040](0040-releases-and-versions.md) | Python 3.13 and Copier 9.6 floors, breaking releases with manual steps instead of a promised migration, and the v0.x release line. |

## Superseded

The old records keep their original text; only their front matter marks them superseded. Read the current record named in the last column.

| Record | Title | Superseded by |
|---|---|---|
| [0000](0000-use-madr-for-decision-records.md) | Use MADR for decision records | [0031](0031-decision-records.md) |
| [0001](0001-consolidate-the-template-and-harness.md) | Consolidate the template and harness | [0032](0032-repository-shape-and-modularity.md) |
| [0002](0002-use-template-as-the-single-source.md) | Use template/ as the single source | [0032](0032-repository-shape-and-modularity.md) |
| [0003](0003-separate-docs-work-and-harness.md) | Separate docs, work and harness | [0032](0032-repository-shape-and-modularity.md) |
| [0004](0004-organize-docs-by-audience-and-type.md) | Organize docs by audience and type | [0032](0032-repository-shape-and-modularity.md) |
| [0005](0005-keep-the-harness-tool-neutral.md) | Keep the harness tool-neutral | [0033](0033-agent-harness.md) |
| [0006](0006-keep-the-role-roster-and-admission-test.md) | Keep the role roster and admission test | [0035](0035-roles.md) |
| [0007](0007-use-flat-skills-and-charter-skill-lists.md) | Use flat skills and charter skill lists | [0033](0033-agent-harness.md) |
| [0008](0008-separate-charter-routing-from-skill-method.md) | Separate charter routing from skill method | [0033](0033-agent-harness.md) |
| [0009](0009-declare-skill-dependencies-for-standalone-installation.md) | Declare skill dependencies for standalone installation | [0034](0034-skill-distribution.md) |
| [0010](0010-curate-third-party-skill-imports.md) | Curate third-party skill imports | [0034](0034-skill-distribution.md) |
| [0011](0011-require-python-3-13.md) | Require Python 3.13 | [0040](0040-releases-and-versions.md) |
| [0012](0012-start-releases-at-v0-1-0.md) | Start releases at v0.1.0 | [0040](0040-releases-and-versions.md) |
| [0013](0013-single-owner-organization-access.md) | Keep single-owner organization access | [0038](0038-merge-gate-and-governance.md) |
| [0014](0014-protect-main-and-report-security-privately.md) | Protect main and report security privately | [0038](0038-merge-gate-and-governance.md) |
| [0015](0015-delegate-merges-under-a-guard.md) | Delegate merges to the orchestrator under a guard | [0038](0038-merge-gate-and-governance.md) |
| [0016](0016-delegate-authority-by-grant.md) | Delegate authority by grant | [0036](0036-asking-and-authority.md) |
| [0017](0017-agent-review-replaces-owner-approval.md) | Agent review replaces owner approval for merges | [0038](0038-merge-gate-and-governance.md) |
| [0018](0018-fold-the-harness-into-four-roles.md) | Fold the harness into four roles | [0035](0035-roles.md), [0038](0038-merge-gate-and-governance.md) |
| [0019](0019-retire-the-migration-promise-and-add-a-merge-policy.md) | Retire the migration promise and add a merge policy question | [0039](0039-generated-merge-policy.md), [0040](0040-releases-and-versions.md) |
| [0020](0020-let-the-advisor-do-orchestrate-or-delegate.md) | Let the advisor do, orchestrate or delegate the work | [0035](0035-roles.md) |
| [0021](0021-ship-a-merge-guard-to-generated-projects.md) | Ship a merge guard to generated projects | [0039](0039-generated-merge-policy.md) |
| [0022](0022-route-agent-merges-through-the-shipped-guard.md) | Route agent merges through the shipped guard | [0039](0039-generated-merge-policy.md) |
| [0023](0023-define-who-asks-the-owner.md) | Define who asks the owner | [0036](0036-asking-and-authority.md) |
| [0024](0024-let-a-role-land-its-own-record.md) | Let a role land its own record on the item branch | [0035](0035-roles.md) |
| [0025](0025-move-the-repository-to-the-owners-personal-account.md) | Move the repository to the owner's personal account | [0038](0038-merge-gate-and-governance.md) |
| [0026](0026-default-to-owner-merges-and-the-standard-profile-and-drop-unmaintained-adapters.md) | Default to owner merges and the standard profile, and drop unmaintained adapters | [0032](0032-repository-shape-and-modularity.md), [0033](0033-agent-harness.md), [0039](0039-generated-merge-policy.md) |
| [0027](0027-publish-the-skills-through-a-generated-mirror-repository.md) | Publish the skills through a generated mirror repository | [0034](0034-skill-distribution.md) |
| [0028](0028-ask-clarifying-and-decision-questions-and-keep-an-advisor-plan.md) | Ask clarifying and decision questions and keep an advisor plan | [0036](0036-asking-and-authority.md), [0037](0037-advisor-method.md) |
| [0029](0029-ground-and-judge-the-advisors-recommendations.md) | Ground and judge the advisor's recommendations | [0036](0036-asking-and-authority.md), [0037](0037-advisor-method.md) |
| [0030](0030-add-second-opinion-skill-and-drop-delegated-mode.md) | Add a second-opinion skill and drop delegated mode | [0037](0037-advisor-method.md) |

Historical merge commits carry `Delegated-under: ADR-0011`, `ADR-0015` or `ADR-0017` trailers; read each against the record of that number in the table above (an `ADR-0011` trailer names the earlier merge-delegation record that [0015](0015-delegate-merges-under-a-guard.md#audit-across-the-cutover) describes, not the Python record 0011).
