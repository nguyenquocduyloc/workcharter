# Contributing

One workflow for humans and agents.

## The loop

1. **Intake.** A request lands in `work/inbox/` or is stated directly. The orchestrator turns it into a work item:
   `python3 tools/new_item.py <slug>`.
2. **Plan.** The orchestrator writes the body of `brief.md` (goal, acceptance criteria). Its front matter is the item's record: `new_item.py` creates it and `transition.py` updates it; the key you replace yourself is `do_not`, when you hand on (`agents/protocols/lifecycle.md`). If needed, the orchestrator also writes `plan.md` and `tasks.md`.
3. **Build.** The builder implements on a branch named `item/<item-id>`, in small commits, updates item-specific `docs/` files that inherit orchestrator ownership on that branch (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners), and writes its `Docs to update:` line in the pull request description. `Docs to update: none, behavior unchanged.` needs no doc change. Before pinning the review head, the orchestrator lands any `CHANGELOG.md` line and cross-PR `docs/` edits it owns.
4. **Review.** A different role runs `python3 tools/check.py`, verifies each acceptance criterion, checks the `Docs to update:` line, docs, and `CHANGELOG.md` against the pinned review head diff, and writes `review.md`, then marks the item `done` with the review tier. At Tier 0 the builder's own check is the review. Use the [review tiers](agents/skills/orchestrate-work/references/review-tiers.md) for content risk and reviewer selection.
5. **Close.** Code and docs merge together as the merge policy allows, and the orchestrator archives the item.

Every status change goes through `python3 tools/transition.py`, which enforces the rules in
`agents/protocols/lifecycle.md`. Small tasks (under about an hour) use a single-file item: `new_item.py --light`.

## Git

- Branch per work item: `item/<item-id>`, created when building starts. Parallel agents each use their own `git worktree`
  (see `agents/protocols/parallel-work.md`).
- Commit messages: imperative mood, one logical change, mention the item id.
- Never commit secrets. `.env` files are ignored; keep real values out of the repo.
- Merge only after the item is `done`; with no item, after an independent review at the computed tier. Only the human's own
  merge over a block comes before `done` (see `agents/protocols/lifecycle.md`).
- With the `github` module, `.github/workflows/check.yml` runs two jobs: `check` (the health check and the tooling tests) and `workflow-lint` (actionlint and zizmor on the workflows). A newer push to a pull request cancels its older run. Dependabot waits 7 days before it proposes a new release. Bump the two pinned linters by hand.

## Before you hand off

```
python3 tools/sync_indexes.py && python3 tools/sync_agents.py
python3 tools/check.py
```

The tools in `tools/` are template-owned: their tests live in the template repository, not in this project.
Put tests for your project's own tools under this project's `tests/`.

Optional: `just hooks` (or `git config core.hooksPath .githooks`) runs the health check before every commit, in every worktree of the clone. It is never on by default, and `git commit --no-verify` skips it once; with the `github` module, CI is the gate.

## Changing the harness itself

Edits anywhere under `agents/` — roles, skills, protocols, adapters — and to `AGENTS.md` change how every agent behaves.
They are Tier 2 by default and merge as the project's merge policy says. The human owns `AGENTS.md`: agents change it only when asked, or propose the change as `agents/protocols/escalation.md` says. If the `evals` module is installed, also run its golden tasks before and after.
