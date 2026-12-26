---
title: Faults and when patching stops
type: decision
status: accepted
summary: Only a real fault stops a merge, two rounds of fixing are followed by a second opinion on the approach, and the user may accept a known fault, a serious one with a yes that names it.
date: 2026-12-26
decision_makers: human
supersedes: ["0074"]
---
# 0085: Faults and when patching stops

## What changed and why

This record replaces [ADR 0074](superseded/0074-quality-levels-and-fix-loops.md). There a block could only be merged by the owner's own hands, and missing paperwork could block. 21 of 58 faults found in later rounds came from a fix, and a third of the rounds after the second still found something new: more rounds alone do not help.

## Decision

The owner decided these points by 2026-12-25 (paraphrase).

- **Only a real fault stops a merge.** Missing paperwork, wording and length do not.
- **A finding that rests on a wilful misreading** counts as nothing, once its reviewer withdraws it or a second reader agrees (owner's decision of 2026-12-26). It never covers a limit or something shown with a run.
- **A quality level** moves the line between fixing and noting. It never moves a limit.
- **After two rounds** with a real fault, a fresh session gives a second opinion on the approach. Then another approach, one more review, and then the user decides.
- **The user may accept a known fault.** The agent stops, says it once and merges on the user's word. The status says that the user accepted it. Before leaving, the user can tick in a grant that a part with a fault that could not be repaired goes in (owner's decision of 2026-12-26). The tick never covers possible data loss, a security hole, a fault that breaks what worked before, or a part that goes public with the merge. A serious fault needs a yes of its own that names it. In a project that chose so, the user merges that one by hand.
- **No yes covers** a leaked secret, a false report, deliberate harm to others or breaking the law.

## Considered and rejected

- A block that stays a block for good, and only the owner's hands for ordinary faults: the owner then does by hand what they just asked for.
- Ten situations agreed before the first review, and a third verdict of the same kind: more paper, same faults.

## Consequences

- A green status can mean "accepted with a fault". The description and the merge message say so.

## Where it runs

- [Faults](../../template/agents/components/faults.md) and [finishing a review](../../template/agents/components/finish-review.md)
