---
title: Agent harness
type: decision
status: accepted
summary: Keep the harness portable and tool-neutral under agents/, with one flat skill namespace, a checked skills list per charter, routing in charters and method in skills, and generated adapters for Claude Code plus the open-standard paths.
date: 2026-12-10
decision_makers: human
supersedes: ["0005", "0007", "0008", "0026"]
---
# 0033: Agent harness

## Context

The owner uses more than one agent tool. Building each tool's instructions by hand duplicates the harness, and putting one tool's invocation syntax in the source ties every project to it. Role bundles made a skill's location depend on who used it. When routing and procedure share a file, or repeat across files, each flow correction costs several edits and every session reads methods it may never use. Adapters with no tests against their real tools break silently as those tools change.

## Decision

- **Portable source.** Canonical charters, protocols and skills live under `agents/` in portable Markdown. Skill sources use the open Agent Skills fields. Local metadata belongs under `metadata`, and tool-specific behavior belongs to generated adapters; for example, `metadata.invocation: user` maps to Claude Code's `disable-model-invocation: true` where supported. A change starts in the canonical source, followed by regeneration and a drift check.
- **Supported tools.** Claude Code has generated files. The portable `AGENTS.md` and `.agents/skills` path serves Codex and OpenCode, which are supported through the same sources. The Cursor, GitHub Copilot and Gemini CLI adapters are removed. A user who wants tool-specific configuration for another tool generates it from `AGENTS.md` with a dedicated compiler. `.cursor/` and `.gemini/` stay in the sensitive-path list, because projects may still hold agent instructions there and edits to those paths need Tier 2 review. A project that enabled a removed adapter keeps its generated files, which the sync tool no longer updates.
- **Flat skills.** Store every skill as `agents/skills/<name>/SKILL.md` with a unique name; its references, scripts and assets live in its folder. Every charter has a checked `skills:` list, `[]` when the role uses none. A skill may be listed by more than one charter, and a role's grouping places no restriction on which skills it lists. The generated roster is the charter-to-skill catalog.
- **Charter and skill.** A charter holds role ownership, routing, trigger conditions, limits and the quality bar. A skill holds the reusable method for a task: its read order, checks, templates, commands and evidence. Give each rule one home and link to it from the other file. The work tracker and the protocols provide the shared lifecycle and handoff rules; a skill may use the tracker when it declares that dependency.
- **Preload.** The Claude adapter preloads a skill into a subagent only when exactly one charter lists it, the skill file exists and its metadata does not set `invocation: user`. Shared skills stay discoverable without being preloaded into every charter that lists them.

## Considered and rejected

- Hand-built instructions for each tool: they duplicate the harness and drift.
- One tool's invocation syntax in the canonical source: it ties every project to that tool.
- Role bundles and a separate skill library: a skill's location would depend on who uses it, and a shared method would lose its identity when a second charter adopts it.
- Routing and procedure in one file, or repeated across files: each flow fix costs several edits.
- Keeping the three untested adapters disabled: they can break silently, and only adapter output the maintainers actively support should ship.

## Consequences

- Each role still needs to find and load the skill for a task; a small preload set keeps startup reads bounded.
- A project that wants another tool's native files generates them itself from `AGENTS.md`.
- Adding a role or skill follows the flat namespace and the checked list; the project checks fail otherwise.

## Where it runs

- [Adapter configuration](../../template/agents/adapters/targets.json.jinja), the [sync tool](../../template/tools/sync_agents.py) (it owns the preload rule) and the [front-matter reference](../../template/docs/dev/reference/front-matter.md).
- [Project checks](../../template/tools/check.py) validate the charter-to-skill relationship and the flat namespace; [index sync](../../template/tools/sync_indexes.py) generates the roster.
- [Dispatch and charters](../../template/agents/README.md); the [context budget](../design/context-budget.md); [using the repo with other agent tools](../../template/docs/dev/how-to/use-with-other-agents.md); the [sensitive-path list](../../template/agents/sensitive-paths.txt).
