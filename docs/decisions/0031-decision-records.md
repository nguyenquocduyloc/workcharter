---
title: Decision records
type: decision
status: accepted
summary: Keep one current MADR record per topic in docs/decisions, immutable within a major version, restated whole when the decision changes, and renumbered at a new major version or a new repository.
date: 2026-12-10
decision_makers: human
supersedes: ["0000"]
---
# 0031: Decision records

## Context

Many agents and one human make decisions that outlive any session. Without a durable record, agents re-litigate settled choices or undo them unknowingly. The first 31 records grew by partial supersession: to know one rule an agent had to read a record, then the later records that override single sentences of it, then the index notes. This record sets how records are written so an agent finds the right record by its topic and reads one file.

## Decision

- Use MADR 4 records in `docs/decisions/`, named `NNNN-topic-slug.md`, one current record per topic. A record holds a decision, a short context, the rejected options, the consequences and pointers to where the detail runs. Specifications live where they run, not in the record.
- Numbers are identifiers and are never reused. The next number is the largest number in `docs/decisions/` and `docs/decisions/superseded/` plus one; check open pull requests for the same number first. Gaps in the current folder are expected; the index maps each topic to its current record.
- Within a major version, an accepted record is immutable. A change of mind restates the whole topic in a new record that opens with a short "What changed and why" section and supersedes the old record fully. Partial supersession is not used. The old record moves to `docs/decisions/superseded/`, and only its front matter (`status: superseded`, `superseded_by: [...]`) and its link paths change.
- A record is accepted when the owner has confirmed the decision and its pull request merges through the merge gate.
- At each new major version, and when the project moves to a new repository, the current set is renumbered from 0000, `superseded/` is emptied, and the index gets one line pointing to the last tag of the previous major (or to this repository at the port tag). Before such a move, the current set may be consolidated freely.
- Generated projects keep their own decision rules (the shipped decision directory README and ADR scaffold); this record does not change them.

## Considered and rejected

- Editing accepted records in place: it hides what was decided when.
- Partial supersession and `replaces` lists: they force a reader through several files to learn one rule.
- A separate number block for the current set: it breaks the rule that a number is an identifier and never reused.
- Topic folders: the index maps topics to records, and a flat folder keeps names and links stable.
- Keeping superseded records in the current folder across majors: the folder keeps growing and agents read dead records.
- No formal records (decisions left in chat and commit messages): agents then re-litigate settled choices.
- Nygard's original ADR template: MADR is also plain Markdown, and it lets short decisions stay short and weighty ones carry the trade-offs.

## Consequences

- An agent reads the index, finds the topic, and reads one record.
- A change of mind costs a whole new record, which keeps the set free of layered exceptions.
- Historical merge commits and old citations name old numbers; the index maps them to the current records.

## Where it runs

- [Decision index and numbering](README.md)
- [Root reference tests](../../tests/test_root_references.py) check record numbers, citations and front matter.
- A generated project's [decision directory README](../../template/docs/decisions/README.md), [ADR scaffold](../../template/docs/_templates/adr.md) and [numbering tool](../../template/tools/new_adr.py) operate in the project's own sequence.
- [MADR](https://adr.github.io/madr/)
