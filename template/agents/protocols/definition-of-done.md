---
title: Definition of done
type: reference
status: active
summary: The checklist every work item must satisfy before it can be marked done.
owner_role: advisor
---
# Definition of done

An item is done only when all of these are true. The tools check the mechanical ones; roles check the rest.

## For every item

- [ ] Every acceptance criterion in `brief.md` is met, and each has evidence (a command run, a file, a link).
- [ ] `python3 tools/check.py` passes with no errors.
- [ ] The tests the project defines pass; new behavior has tests.
- [ ] The record is current: status, `next_action` and `evidence` in the item's front matter, and the pull request description holds the decisions and dead ends.
- [ ] Status changes used `transition.py --by <role>`, and `done` carries its `review_tier`; at Tier 1 and 2 `built_by` and `reviewed_by` are different roles.
- [ ] Each edit follows `agents/protocols/parallel-work.md`, including the builder's item-specific branch docs exception. Changes elsewhere went to the path owner.
- [ ] No accepted ADR was contradicted. If one had to change, a superseding ADR exists.
- [ ] Generated files were regenerated, not hand-edited: `python3 tools/sync_indexes.py && python3 tools/sync_agents.py`.
- [ ] The reviewer checked `Docs to update:` and its docs and changelog against the diff on the pinned review head.

The format of the line is in `agents/protocols/lifecycle.md`. A missing line is a builder miss, not a blocked item: the orchestrator reads the diff to decide what to update, before review.

## For items that change behavior, or whose builder listed docs

- [ ] The builder updates item-specific docs on the item branch within the ownership rules. Before pinning the review head, the orchestrator lands any edits it owns and adds a `CHANGELOG.md` line under `[Unreleased]` for behavior changes.

An item whose builder wrote `Docs to update: none, behavior unchanged.` and whose review agreed needs no docs and no changelog line: nobody changes either (`agents/protocols/lifecycle.md`). A light item's line in its `## Docs to update` section has the same effect.

## For full items

- [ ] At Tier 1 and 2, `review.md` exists, written by a role other than the builder, with a verdict and per-criterion evidence. At Tier 0 the builder's self-check stands in, and no `review.md` is required.
- [ ] The review meets the quality-level decision table in `review-work`, or the human merged the version over a block and the item ends as `agents/protocols/lifecycle.md` says.
- [ ] A required security review exists and its findings are routed by that table.

A light item has no `review.md`: the reviewer writes the verdict and evidence in its `## Review` section.

## Not done if

- You cannot show evidence for a claim.
- A check was skipped "because it is unrelated".
- Placeholders or `TODO` markers were introduced and not tracked in a new item.
- The docs decision was guessed instead of checked against the diff.
