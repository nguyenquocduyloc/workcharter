<!-- Follow AGENTS.md and agents/skills/merge-work/SKILL.md. At most one work item per PR. -->
## Work item

Item id: `<!-- e.g. 2026-11-01-add-login; with no work item, write "none" and give the acceptance criteria here -->`

## What changed and why

<!-- Short summary of files and behavior changed. Mention the ADR if a decision was recorded, and note anything intentionally out of scope. A small diagram, tree or diff sketch is welcome when it explains the change faster than prose. -->

## Decisions made and dead ends

<!-- What was decided and why, and what was tried and dropped, so nobody repeats it. A fact that outlives the item belongs in `memory/`. -->

Docs to update: <!-- none, behavior unchanged. | the docs to update, and the CHANGELOG.md line -->

## Decisions only the human can make

<!-- Numbered open questions or trade-offs, asked as `agents/cases/ask-the-user.md` says; a private matter only as “a private matter waits”, or write "None." -->
1.

## Evidence

<!-- Paste exact commands and results from the current head commit. -->
- [ ] `python3 tools/check.py` passes, and the copies it made are in this pull request
- [ ] Project tests pass (tool tests are template-owned and do not ship here)
- [ ] Docs and `CHANGELOG.md` updated where behavior changed

## Merge danger
<!-- Door type: `two-way` when a revert undoes it cleanly; `one-way` when it migrates data, publishes, deletes, or changes external state. Blast radius in one word, e.g. `low`, `medium`, `high`, or a one-word scope. -->
Door type:
Blast radius:

Tier: <!-- 0, 1 or 2, and in one line what a mistake here could cost: agents/components/review-tiers.md -->

## Merge checklist

- [ ] Says what it had to do and who checked it: the work item, or here. A fault the user accepted is named
- [ ] Lets agents do more, or checks less than before? Name it and the user's yes (`agents/components/merge.md`), or write `none`:
- [ ] Description and evidence match the final head (`<short-sha>`)
