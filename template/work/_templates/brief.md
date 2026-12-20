---
id: __ID__
title: __TITLE_YAML__
status: __STATUS__
owner_role: __OWNER__
next_action: Write the brief below, then hand the item to the builder
do_not: []
evidence: []
created: __DATE__
updated: __DATE__
---
# Brief: __TITLE__

Item `__ID__`. Written by the orchestrator. The front matter is the item's record: `tools/transition.py` writes it, never edit it by hand. Someone who was not in the room must be able to build and verify from this alone.

## Goal

_The outcome in one or two sentences, not the activity._

## Why now

_What this unblocks or what it costs to wait._

## Acceptance criteria

- [ ] _Observable and checkable: a command, a file, a behavior. No adjectives._

## Constraints

_Relevant ADRs (link them), deadlines, things that must not change. `do_not` in the front matter lists what the next role must avoid._

## Out of scope

_What this item deliberately does not do._

## Security review

_required or not needed, then the reason. Required when the work touches authentication or authorization, secrets or personal data, dependencies, infrastructure, or anything exposed to users. "Not needed" is a statement: say why._

## Docs to update

Docs to update: _none, behavior unchanged, or the docs to update and the CHANGELOG.md line._

_The brief's expectation. The builder updates item-specific `docs/` files that inherit orchestrator ownership on the branch before `review` (`docs/decisions/`, `docs/security/`, and separately owned paths stay with their owners) and states its own `Docs to update:` line in the pull request description; before pinning the review head, the orchestrator lands `CHANGELOG.md` and any other edits it owns; the reviewer verifies the line, docs, and changelog on the pinned review head._

## Open questions

_Anything unresolved. Decisions only the human can make follow `agents/protocols/escalation.md`, never this section._
