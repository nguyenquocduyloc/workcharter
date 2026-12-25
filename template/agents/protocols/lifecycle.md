---
title: Lifecycle protocol
type: reference
status: active
summary: The six-state work-item machine, what each move requires, and the machine record that transition.py writes into the item's front matter.
owner_role: advisor
---
# Lifecycle protocol

A session ends and a fresh one starts with no memory. What it needs is in three places: the brief (goal, acceptance criteria, `do_not`), the machine record in the same file's front matter, and the pull request description. `tools/transition.py` enforces the moves below and writes the record.

## States and allowed moves

| From | Can move to |
|---|---|
| `todo` | `doing`, `blocked`, `canceled` |
| `doing` | `review`, `todo`, `blocked`, `canceled` |
| `review` | `done`, `doing`, `todo`, `blocked`, `canceled` |
| `blocked` | `todo`, `doing`, `canceled` |
| `done` | (final; archive it) |
| `canceled` | (final; archive it) |

An item is created in `todo`, owned by the orchestrator, who writes the brief and then hands it on in place (`--owner builder`). The builder picks it up by moving it to `doing`. `review` goes back to `doing` for fixes, or to `todo` to re-plan. `done` means reviewed and accepted, docs included: its owner, the orchestrator, merges as the project's merge policy allows and archives it. `canceled` is for work dropped without shipping; give the reason in `--next`.

**After the human's own merge over a block,** the item ends as `done` too, though the review did not accept it. Only after the human says that they merged it, and the merged pull request or `git merge-base --is-ancestor <head> origin/<default>` shows it, does the reviewer move the item through `review` to `done` (from `blocked` by way of `doing`), in the change that archives it, with the tier of the review performed and `--evidence "merged by the human over <fault>, <head>"`. The verdict in the review record stays `blocking`, and nobody posts `agent-review`. If the version had no verdict yet (a red check had sent it back before the review), nobody invents one: the review record says that none existed. The review and the security evidence that the tier requires are then done on the merged `<head>`, still without a status, before the move to `done`; until then the item stays open. A fault that this review finds goes into a new item, or without a tracker back to the person; it does not reopen the merged one. This way does not exist for a version that nobody merged: that item stays `blocked` or goes back to `doing`.

If the brief calls for a design or ADR, the advisor provides it before the builder starts.

The orchestrator resolves a `blocked` item or asks the human as `agents/protocols/escalation.md` directs.

Idle is not a state. The health check includes an `item-stale` note for every active item (`todo`, `doing`, `review`, `blocked`) not updated for 14 days. Run `python3 tools/check.py --verbose` to see each idle item. The notes never fail the check. Treat an idle item's claims as untrusted: re-verify them before acting, then continue, re-plan or cancel it.

## Rules enforced on every move

1. Every status change needs `--by <role>`. Every status except `done` needs `--next`: one sentence saying what the next role does, or why the item is `blocked` or `canceled`. If several roles must act, name the first.
2. `review` and `done` need evidence in the record (commands run, links), not assertions.
3. The next owner defaults to the role in the dispatch table in `agents/README.md`. Override it with `--owner`.
4. `done` is refused when the brief's Security review section says `required` and the item folder has no `security-review.md`. The template placeholder is not a decision, and a brief with no section does not block. Full items only.

## The machine record

`transition.py` writes these keys into the item's front matter. Nobody edits them by hand, and `check.py` validates them. The [work item record reference](../../docs/dev/reference/front-matter.md) defines the `<provider>/<model>` audit model id.

| Key | Written when | Value |
|---|---|---|
| `built_by` | the item first enters `doing` | `--by`; never overwritten |
| `built_agent` | the same move, with `--agent` | `<provider>/<model>` (audit field) |
| `built_session` | the same move, with `--session` | optional public session alias |
| `reviewed_by` | `done` | `--by` |
| `reviewed_agent` | `done`, with `--agent` | `<provider>/<model>` (audit field) |
| `reviewed_session` | `done`, with `--session` | optional public session alias |
| `review_tier` | `done` | `--tier` 0, 1 or 2 for the review actually performed, subject to the floor in [Review tiers](../skills/orchestrate-work/references/review-tiers.md) |

`done` comes only from `review` and needs `--tier` and evidence. At Tier 1 and Tier 2, both `built_by` and `reviewed_by` must be recorded and must differ. The tools refuse a missing role. They compare `built_session` and `reviewed_session` only when both are recorded and refuse matching session aliases. A full item needs `review.md`. At Tier 1 and Tier 2, a fresh reviewer session (a new session with no memory of the build) may use the builder's model only under the [Reviewer strength rules](../skills/orchestrate-work/references/review-tiers.md#reviewer-strength). Older records without session fields stay valid. An agent records only the role it actually holds and the alias generated for its own session. A false attestation is a security finding. At Tier 0 the builder may mark its own item `done` after a self-check, and `review.md` is optional.

Generate one public random alias per session and reuse it for every move in that session. Follow the [work item record reference](../../docs/dev/reference/front-matter.md) for the format and generator. Never supply a private session ID.

The record is an audit aid, like the `agent-review` status: `--by`, `--agent` and `--session` are self-declared, so it shows who claimed to build and review at which tier, not proof of identity. Compare it with the sessions' own records when it matters.

## Front matter

```yaml
id: 2026-11-01-add-login        # must equal the folder name
title: Add login
status: review
owner_role: reviewer            # who must act next
next_action: Verify criteria 1-4 against branch item/2026-11-01-add-login
do_not: [re-open the storage decision, touch infra/]
evidence: [python3 tools/check.py, python3 -m unittest]
created: 2026-11-01
updated: 2026-11-02
built_by: builder               # the keys of the machine record follow
```

A full item holds it at the top of `brief.md`; a light item at the top of its single file. `do_not` binds the next role: replace it with your own list when you hand on.

## Who writes what

The body of `brief.md` is the orchestrator's. Every other item file belongs to the roles that list it in `item_files`. Decisions made and dead ends go in the pull request description, not in the item: one that outlives the item goes to `memory/` (or an ADR when it has real alternatives). The record travels with the item: if the work moves to another branch or worktree, `brief.md` moves with it.

To change only the next step, owner or evidence without moving the status: `python3 tools/transition.py <id> --next "..." [--owner ROLE] [--evidence "..."]`.

## Docs to update

Before moving to `review`, the builder writes the item-specific docs on the item branch within the ownership rules in `agents/protocols/parallel-work.md`. The builder states one line in the pull request description every time (a light item: in its `## Docs to update` section). The brief's section holds the orchestrator's expectation; the builder's line is the claim:

- `Docs to update: none, behavior unchanged.` when no behavior changed and no doc describes what you touched (for each changed path, `git grep -n -F "<path>" -- docs` finds nothing);
- otherwise `Docs to update: <the docs updated on this branch, and any CHANGELOG.md line>`.

Once code and item docs are ready, the builder moves the item directly to `review` (`python3 tools/transition.py <id> review --by builder ...`), committed and pushed with its record change; the builder need not wait for orchestrator edits to move the item to `review`. Before pinning the review head, the orchestrator lands the `CHANGELOG.md` line and any other edits it owns, including cross-PR docs. Route separately owned edits to their owners before pinning the head. The reviewer verifies the `Docs to update:` line, docs and changelog against that diff, and sends the item back to `doing` when they are missing or wrong. There is no docs step after `done`. The tools do not read the line: a missing line costs a look at the diff, never a skipped doc. Nobody rewrites another role's line.

## Asking another role for a change

Need a file you do not own changed? If it belongs to the same work, name the owner and the change in the pull request description. If it does not, create a light item for the owner: `python3 tools/new_item.py <slug> --light --owner <role>`.

## Light items

A task under about an hour can be a single file, `work/items/<id>.md`, with the same front matter and a short body. It skips `review.md` but not the evidence rule. Create one with `python3 tools/new_item.py <slug> --light`. The reviewer writes the verdict in its `## Review` section.

## Starting a session

1. Read `AGENTS.md` and `memory/MEMORY.md`, then find your item on `work/ACTIVE.md`.
2. Read its `brief.md` (a light item's single file): goal, criteria, `do_not`, `next_action`, and the pull request description. If the item is idle, re-verify before trusting it.
3. Do the `next_action`. Move the status when you are done.
