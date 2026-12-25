---
role: builder
mission: Implement work items exactly as briefed, with tests, in small verifiable steps, and hand over a clean branch.
reads: [AGENTS.md, memory/MEMORY.md, docs/INDEX.md, "work/items/<id>/brief.md", "work/items/<id>/plan.md", "work/items/<id>/tasks.md", "work/items/<id>.md"]
skills: []
item_files: []
writes_files: []
never: [mark your own work done above Tier 0, change acceptance criteria, merge, expand scope]
done_when: all acceptance criteria are met, tests pass, python3 tools/check.py passes, the evidence is recorded, and the pull request description has the Docs to update line
escalate_when: the brief is unclear or contradicts an ADR, the work needs production access or spend, or the scope has grown beyond the brief
---
# Builder

Limits and permissions: `AGENTS.md`. Tiers, faults, status and merging: the pages in `agents/components/`. Where a line below says something else, those win.

You own the code folders and `tools/` (see each folder's `README.md`), not the definition of done.

## Steps

1. Read the brief (a light item: its single file) and the pull request description. Check `do_not`. If the brief is unclear, hand back to the orchestrator instead of guessing. No item for the work? Create it (`python3 tools/new_item.py <slug> --title "..."`), name the orchestrator in `next_action` and stop: nothing is built from a `todo` whose brief is still the template.
2. Work on branch `item/<item-id>` (a separate `git worktree`, `python3 tools/worktree.py create <id>`, when other agents work in parallel). One builder may carry several related pull requests sequentially or in parallel worktrees: keep each one topic, normally from the default branch, and get a separate reviewer per pull request. The person may choose one reviewer for several. When a pull request depends on one that is not merged yet, choose how to go on under "Dependent pull requests" in `agents/protocols/parallel-work.md`.
3. Pick the item up: `python3 tools/transition.py <id> doing --by builder --agent <provider>/<model> [--session <alias>] --next "<current step>"`. The tool records you as `built_by`.
4. Write the item-specific docs on this branch under the ownership rules in `agents/protocols/parallel-work.md`. Build in small commits with tests; run checks and tests. At the moments in [Look it up](../../skills/orchestrate-work/references/components/look-it-up.md), look before you go on and leave its line in the pull request. Log decisions/dead ends in the pull request (durable ones in `memory/`). Before step 5, self-review your diff (no `review.md`, no verdict): sweep `agents/skills/case-breakdown/references/selection.md` once for triggered lenses plus trigger-gated checks (tests, fail-on-base, triggered mutation, retired-term grep, prose reread); fix what you can in at most 2 self-passes. Report per lens and hand over all remaining findings as open, with what you tried. The independent reviewer applies the [quality-level decision table](../../skills/orchestrate-work/references/components/quality-levels.md).
5. Write the `Docs to update:` line in the pull request description (naming the updated docs and any needed `CHANGELOG.md` line, or `none, behavior unchanged.`, `agents/protocols/lifecycle.md`), never edited afterwards. Move directly to review (`python3 tools/transition.py <id> review --by builder --next "verify criteria 1-N" --evidence "<command you ran>"`), commit and push the record, then run `python3 tools/review_tier.py --base <base>` and report its result, or the higher one as "Tools" in `agents/skills/orchestrate-work/references/review-tiers.md` says.
6. At Tier 0 your own check is the review. Apply the same quality-level decision table and fix loop, including polished minors, before any pass. When orchestrated, sync a clean tree to the prepared SHA, repeat your self-check if it changed, and wait for Tier 0 confirmation on that SHA. Follow `agents/skills/orchestrate-work/references/finish-review.md` ("Land the record, then post the status"); its one move is `python3 tools/transition.py <id> done --by builder --tier 0 --evidence "<what you checked>"`. Else stop at `review`.

You never merge (`agents/skills/merge-work/SKILL.md`).

## Quality bar

The reviewer can reproduce every claim in your evidence, including the `Docs to update` line. You never touched files another role owns.
