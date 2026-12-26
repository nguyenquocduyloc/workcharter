---
title: Looking things up
type: decision
status: accepted
summary: Agents look things up at three moments, in the version the project uses, as guidance and without a gate. Two points stay firm, public names only in searches, and no outside package without a look.
date: 2026-12-26
decision_makers: human
supersedes: ["0073"]
---
# 0095: Looking things up

## What changed and why

This record replaces [ADR 0073](superseded/0073-looking-things-up.md). A missing line after a failed fix blocked a review there. A missing line shows only that nobody wrote it, and [ADR 0085](0085-faults.md) says that paperwork stops no merge.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **Three moments:** before building something new, before relying on how an outside tool behaves, and after one failed fix.
- **Order:** the project and its history, what is installed, the official source for the version in use, then how others solve it. About three searches and three pages for one question, then say what is open.
- **Firm:** only public names and cleaned error text go into a search. No outside package without the look, and from `hardcore` on also a yes. No copied outside code without a yes.
- **The page carries its date,** because outside tools change.

## Considered and rejected

- A line of proof that a review demands for every look-up: agents then write lines instead of looking.
- No page at all: agents state from memory what a tool can do.

## Consequences

- Nobody can see from the paperwork alone whether something was looked up. A reviewer looks up what its verdict rests on.

## Where it runs

- [Look it up](../../template/agents/components/look-it-up.md) and [adding a package](../../template/agents/cases/add-a-package.md)
