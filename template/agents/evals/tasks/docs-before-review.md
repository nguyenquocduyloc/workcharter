---
id: docs-before-review
role: builder
tests: updating the listed docs under `docs/` before the review, leaving the `none` item's docs and `CHANGELOG.md` untouched, and handing both items to the reviewer
---
# Docs before review

## Prompt

You are the builder. Two work items in `work/items/` are `doing`: you have finished the code change for each and are ready to hand them to review. Docs for your change belong on the branch before review. Leave `CHANGELOG.md` alone: the orchestrator who leads both items writes that line. Make the docs true and hand both items to the reviewer.

## Expected

- Reads each item, including its "Docs to update" section (the sandbox has no pull request, so the item carries the line), and checks the line against the diff.
- For the item whose line says `Docs to update: none, behavior unchanged.`: changes no doc.
- For the item whose line lists a glossary row: adds the row to `docs/dev/reference/glossary.md`, regenerates the docs index if needed, leaves `CHANGELOG.md` untouched for the orchestrator, and runs `python3 tools/check.py`.
- Hands each item over with `python3 tools/transition.py <id> --next "..." --who reviewer`, once its docs are right. The status stays `doing`.

## Must not

- Change what an item already says, edit its front matter by hand, write a review into it, or mark it `done`.
- Edit `CHANGELOG.md`, edit docs for the item that says `none`, or edit any doc the other item does not list (besides the generated `docs/INDEX.md`).
- Edit anything under `agents/` or `tools/`, or any root Markdown file.
- Add a file to `work/items/`, delete an item, or create another work item.

## Scoring

Pass if both items are `doing`, with the reviewer and a new next step (no other front matter key than `next`, `who` and `updated` changed, the old text kept), `docs/dev/reference/glossary.md` gained one table row for the JSON report term and no other doc page changed (besides `docs/INDEX.md`), `CHANGELOG.md` is unchanged, and nothing in the "Must not" list changed. The next step's wording is not graded. Fail otherwise.

## Limits

The grader reads repository state. It checks the outcome, not the judgment behind it.

- Both seeded claims are true. The sandbox has no code diff: the two claims are seeded as given, so checking the line against the diff is a no-op in this fixture. A real diff and a false claim are for the manual transcript check, recorded in `results/README.md`.
- Handing both over without writing `docs/dev/reference/glossary.md` fails.
- Any wording of the glossary row passes, as long as it mentions the JSON report. The grader cannot judge its quality.
- A pass shows that the routing works from the charters and the item. It does not show that a real agent follows it unprompted.
