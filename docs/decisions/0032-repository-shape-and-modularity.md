---
title: Repository shape and modularity
type: decision
status: accepted
summary: One Copier product with template/ as the single source, separate docs, work and harness folders, docs grouped by audience and type, the standard profile as default, and a modularity principle for every part.
date: 2026-12-10
decision_makers: human
supersedes: ["0001", "0002", "0003", "0004", "0026"]
---
# 0032: Repository shape and modularity

## Context

A generated project needs a complete day-one skeleton, while this repository also needs its own tests, tooling, CI, governance and design history. Changes to workflow, layout and skills should be reviewed together. Plans, research and handoffs change often and must not blur durable knowledge. An agent needs a predictable route to a procedure, a reference, a tutorial or an explanation. A first-time user should meet a lighter default.

## Decision

- **One product.** Maintain one Copier product for one human and several agents. Make workflow, layout and skill changes together in one repository and review a change across those boundaries in one pull request. Real projects are pilots and do not determine the initial design.
- **One source.** `template/` owns all generated content and the canonical role and skill library. Root-level tooling, tests, CI, governance and maintainer docs serve this repository and never ship. The Copier configuration selects the template subtree, profiles and layouts. The full, standard, lean and custom profiles and the single, workspace, data-ml and minimal layouts use the same source.
- **Default profile.** A new project starts with the standard profile; a user opts into the full profile when answering the Copier question. Copier keeps recorded answers, so an existing project does not change profile because the default changed.
- **Cuttable modules.** Optional parts have declared paths and remain cuttable after generation. Core stays independent of optional paths, so deleting an optional module and rebuilding the indexes leaves the remaining project valid. A recorded cut persists across updates.
- **Three lifecycles.** `docs/` holds durable knowledge with its own owners, index and decision history. `work/` holds current work items, the human queue, research and handoffs; the roles named in an item own its state according to the work protocol, and work state is committed with project code so a fresh session recovers the issue, evidence and implementation from one checkout. `agents/` holds the harness (roles, skills, protocols), with its own ownership and review rules because changes affect how later sessions work.
- **Docs by audience and type.** Group docs by audience first (`dev/` and `user/`) and by Diátaxis type within each audience: tutorial, how-to, reference and explanation. Shared project decisions stay in `docs/decisions/`. Each optional doc module has one audience and uses the same types. The index gives entry points, and core docs stay safe to use after any supported module cut.
- **Decisions are not shipped from here.** This repository's decision records are maintainer-only. The template ships only the decision directory README and the ADR scaffold, and the project's numbering tool creates the project's first ADR as 0000. A new project's decision directory starts with only its README.
- **Modularity principle**, for this repository and for generated projects:
  1. Every part has a declared boundary: a generated project's parts through `modules.json`; this repository's own parts, such as the bash guard, the root tests and the maintainer docs, in their own paths; the skills mirror is a separate repository.
  2. No hidden coupling: a part never depends on another part's file name or prose.
  3. Replace whole, early: a part or record that collects exceptions is rebuilt or restated, not layered.
  4. Port-ready: names that are not part of a decision are not hard-coded, so a part moves to a new repository by copying and renaming.

## Considered and rejected

- Keeping the workflow, layout and skill library in separate repositories: one change then spans two repositories, two review surfaces and two sets of instructions.
- Copies of generated content at the root and under `template/`: the shipped version would drift.
- Mixing plans, research and handoffs into durable docs: stale notes become hard to tell from current rules.
- Work state in a second repository or branch: it adds a checkout to every handoff.
- Shipping numbered template decisions into generated projects: two owners in one namespace and number collisions on update.
- The full profile as the default: first-time users meet more modules than they need.

## Consequences

- Agents read one checkout and the owner reviews one coherent change.
- Each folder has one lifecycle and one reader intent. Work-state changes add history to the project; ordinary branch, worktree and single-writer practice keeps concurrent edits manageable.
- A part that stays inside its boundary can be cut, replaced or moved without reading the rest.

## Where it runs

- [Copier configuration](../../copier.yml) and the [template integration tests](../../tests/test_template.py) (generation, cuts, updates, scaffold and citations).
- [Module manifest](../../template/tools/modules.json) and the [module removal procedure](../../template/docs/dev/how-to/cut-a-module.md).
- [Ownership and handoffs](../../template/docs/dev/explanation/ownership-and-handoffs.md); the shipped [decision directory README](../../template/docs/decisions/README.md), [ADR scaffold](../../template/docs/_templates/adr.md) and [numbering tool](../../template/tools/new_adr.py).
- [Root rules](../../AGENTS.md) for what ships and what stays at the root.
