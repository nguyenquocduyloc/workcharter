---
title: Work items, questions and records
type: decision
status: accepted
summary: A work item is one note for the next session with three states and no gate, and a decision record names the user only when the user chose.
date: 2026-12-26
decision_makers: human
---
# 0092: Work items, questions and records

## Context

A work item was a folder with a brief, a plan, tasks and a review, or one light file. It had five states, and a tool refused most moves between them. Going to `done` needed a builder, a reviewer, a tier and evidence in the item, although the pull request holds all of that. Small work paid for paper, and the record could still be wrong, because an agent wrote it about itself.

A decision record without a named decider said that a human had decided. An agent that read it later took its own suggestion for the owner's word. A plain session could not store a question, because the tool accepted only roles.

## Decision

The owner decided these points by 2026-12-25 (paraphrase). The details follow from them.

- **When:** an item is a note for the next session. It exists when work outlives the session, passes through several agents, or the user wants it tracked. Other work needs none.
- **One file, three states:** `todo`, `doing`, `done`. Any state can follow any other. The top of the file says the next step, who has it and which pull request it is.
- **No gate in the item.** The review of a change stands in its pull request, and what needs a second reader is decided there: [ADR 0084](0084-who-checks-a-change.md).
- **A plan is a section** of the item, and only when the order is unclear, parts wait for each other, or something could go badly wrong. It binds nobody.
- **By hand or by tool.** An edit in the file is as good as the command.
- **A record names who really chose.** Without a name it says `agent`, and is then a suggestion that a new record may replace. The user is named only when the user chose.
- **A session without a role may ask.** A stored question then names `agent`.
- **No fields for owners.** As no role owns files ([ADR 0088](0088-roles.md)), the tools no longer read `owner_role` in a folder's page, nor `item_files` and `writes_files` in a charter.
- **Nothing is converted.** Items from an earlier version stay as they are, and the check says what to run for each.

Where [ADR 0032](0032-repository-shape-and-modularity.md) says that the roles named in an item own its state, this record holds.

## Considered and rejected

- No items at all: work that waits for days then depends on somebody's memory.
- A state for "blocked" or "in review": the next step says it more exactly.
- Converting old items: they hold prose, and a tool that rewrites it can lose something quietly.

## Consequences

- An item can say `done` without proof. Whoever relies on it looks at the pull request.
- Records of this repository from before 2026-12-25 name the owner by default. Its [index](README.md) says how to read them.

## Where it runs

- [Work items](../../template/agents/protocols/lifecycle.md), [`plan-work`](../../template/agents/skills/plan-work/SKILL.md) and the [tools](../../template/docs/dev/reference/commands.md.jinja)
- [Write a decision record](../../template/docs/dev/how-to/write-an-adr.md) and [waiting questions](../../template/agents/protocols/waiting-questions.md)
