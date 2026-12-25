---
title: Write an ADR
type: how-to
status: active
summary: Record a significant decision, or supersede an earlier one, with the ADR tool.
---
# Write an ADR

Goal: a decision record a future reader can trust without asking anyone.

Write one when a decision has real alternatives, is costly to reverse, or will surprise a future reader. Skip it for small reversible choices; note those in the pull request description, or in `memory/` when they outlive the item.

## Steps

1. Skim `docs/INDEX.md` (section Decisions) for related ADRs. What the user decided is binding. A record that names `agent` as the one who decided is a suggestion, and a new record may replace it.
2. Create it: `python3 tools/new_adr.py "Use PostgreSQL for storage"`. The file lands in `docs/decisions/` with the next number.
3. Fill the template: context and problem, decision drivers, at least two options with pros and cons, the outcome with its reason, consequences (good and bad), and a one-sentence `summary` in the front matter.
4. Say who decided and whether it holds:
   - **The user chose it:** `--status accepted --decider user`, or the name that this project uses for them, and say where, for example in the pull request.
   - **You chose it, and it is small and easy to change:** `--status accepted`. Without `--decider` the record names `agent`.
   - **Nobody has decided yet, and it is significant, costly or hard to undo:** leave it `proposed` and ask the user, as `agents/cases/ask-the-user.md` says. After a yes set `status: accepted` and the name.
5. List docs the decision makes stale in the pull request description for the orchestrator, or under Consequences in the ADR when there is no item.
6. Run `python3 tools/check.py`.

## Changing a decision

Never edit an accepted ADR's outcome. Supersede it:

1. Run `python3 tools/new_adr.py --supersedes 0007`, with a new title in front if the decision has a new name. The new record starts as a copy of the old one, without its old "What changed and why" section. The old one moves to `docs/decisions/superseded/`, and both name each other. Links to it now open the new record, except in other records, changelogs, release notes and work items, where they follow the old file. HTML links, web addresses and links in `work/archive/` stay as they are.
2. Fill in "What changed and why", then bring the summary and the rest of the text up to date.
3. Read the places the command lists: they still name the old number, for example in code. Change those that mean the current decision.
