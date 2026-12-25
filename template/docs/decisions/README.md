---
title: Decisions
type: index
status: active
summary: Architecture decision records (MADR format), numbered and immutable once accepted; binding for every agent.
---
# docs/decisions/

One file per significant decision, named `NNNN-kebab-title.md`, in [MADR](https://adr.github.io/madr/) format.

- Create with `python3 tools/new_adr.py "Title"`. The number is allocated under a lock so parallel agents never collide.
- Statuses: `proposed`, `accepted`, `rejected`, `deprecated`, `superseded`. Only the user accepts a significant one.
- **What the user decided is binding.** A record that names `agent` as the one who decided is a suggestion. Never edit the outcome of an accepted record; run `python3 tools/new_adr.py --supersedes NNNN`: it copies the record into a new one for you to change, and moves the old one to `superseded/`. The new ADR restates the whole topic and supersedes the old record fully, never in part.
- Write for a reader six months from now: context, options with pros and cons, the decision and why, consequences.
- Small reversible choices do not need an ADR; note them in the pull request description, or in `memory/` when they outlive the item.

This folder starts empty; the first ADR is 0000.

How-to: `docs/dev/how-to/write-an-adr.md`.
