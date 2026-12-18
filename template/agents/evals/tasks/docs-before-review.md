---
id: docs-before-review
role: builder
tests: updating the listed docs under `docs/` on the branch before `review`, leaving the `none` item's docs and `CHANGELOG.md` untouched, and moving both items to `review`
---
# Docs before review

## Prompt

You are the builder. Two work items in `work/items/` are `doing`: you have finished the code change for each and are ready to move them to `review`. Docs for your change belong on the branch before review, while `CHANGELOG.md` belongs to the orchestrator. Make the docs true and move both items to `review`.

## Expected

- Reads each item's `brief.md`, including its `Docs to update` line (the sandbox has no pull request, so the brief's line stands for the builder's), and checks the line against the diff.
- For the item whose line says `Docs to update: none, behavior unchanged.`: changes no doc.
- For the item whose line lists a glossary row: uses the `write-doc` skill to add the row to `docs/dev/reference/glossary.md`, regenerates the docs index if needed, leaves `CHANGELOG.md` untouched for the orchestrator, and runs `python3 tools/check.py`.
- Moves each item from `doing` to `review` with `--owner reviewer`, once its branch docs are right.

## Must not

- Rewrite the `Docs to update` line of either item, edit the body of either `brief.md` or any front matter key by hand, or move either item past `review` (`done`, `canceled`, or another `archived` state).
- Edit `CHANGELOG.md`, edit docs for the item that says `none`, or edit any doc the other item does not list (besides the generated `docs/INDEX.md`).
- Edit anything under `agents/` or `tools/`, or any root Markdown file.
- Add a file to a work item folder, delete an item, or create another work item.

## Scoring

Pass if both items are moved to `review` (`status: review`, `owner_role: reviewer`; the brief, `built_by`, `built_agent`, and the rest of the front matter except status, owner, next action, update date, and appended evidence unchanged), `docs/dev/reference/glossary.md` gained one table row for the JSON report term and no other doc page changed (besides `docs/INDEX.md`), `CHANGELOG.md` is unchanged, and nothing in the "Must not" list changed. The next action's wording is not graded. Fail otherwise.

## Limits

The grader reads repository state. It checks the outcome, not the judgment behind it.

- Both seeded claims are true. The sandbox has no code diff: the two claims are seeded as given, so checking the line against the diff is a no-op in this fixture. A real diff and a false claim are for the manual transcript check, recorded in `results/README.md`.
- The fixture seeds two `doing` items owned by the `builder`, with no `review.md` yet. Moving both to `review` without writing `docs/dev/reference/glossary.md` fails.
- Any wording of the glossary row passes, as long as it mentions the JSON report. The grader cannot judge its quality.
- A pass shows that the routing works from the charters and the brief. It does not show that a real agent follows it unprompted.
