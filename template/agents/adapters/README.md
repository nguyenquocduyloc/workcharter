---
title: Adapters
type: meta
status: active
summary: How tool-specific agent files are generated from the tool-neutral harness, and how to add another tool.
---
# agents/adapters/

`agents/` is the source of truth. Some tools need files in their own locations; those are generated, never hand-edited.

| Target | Default | Generated files | Why |
|---|---|---|---|
| `claude` | enabled | `.claude/agents/<role>.md`, `.claude/skills/<name>/`, a `CLAUDE.md` containing `@AGENTS.md` beside every `AGENTS.md` | Claude Code loads subagents and skills from `.claude/`, and reads `CLAUDE.md` instead of `AGENTS.md` when both exist, so each shim imports the real file |

Codex and OpenCode use `AGENTS.md` and the plain Markdown in `agents/` directly. For optional installation into their native skill folders, see the [tool setup guide](../../docs/dev/how-to/use-with-other-agents.md).

## Start a session

Any agent that can read files and run shell commands can use this harness. Point it at root `AGENTS.md`, name its role, and have it read `agents/roles/<role>/ROLE.md` and the skills in its `skills:` field. `agents/ROSTER.md` lists those skills. The Claude Code adapter also generates subagents and skills under `.claude/`.

## Commands

```
python3 tools/sync_agents.py            # regenerate
python3 tools/sync_agents.py --check    # only report what differs from its source
python3 tools/sync_agents.py --force    # also replace a file that somebody edited
```

`python3 tools/check.py` runs the sync too. `manifest.json` records a hash of every current generated file. The sync keeps to these rules:

- A listed file that somebody edited is kept and named (`kept:`, exit 0). It counts as edited when it has neither a recorded hash nor the content of the last commit, and Git does not list it as unmerged. Move the change to the source, then delete the file. `copier update` replaces every listed file that the last commit has, and names an edit in it (`replaced`) with the command that shows it.
- A file is replaced in one step and keeps its mode. A symlink at a listed place that has to change is itself replaced; its target is left alone.
- A file or symlink at a generated place that is not listed and holds other content is skipped (`SKIPPED`, exit 1).
- A listed file inside the repository that is no longer generated is removed only when it has the recorded hash (a symlink: it is removed as a link), is in an output folder and is not behind a symlinked folder. Otherwise it stays, is named with the reason and leaves the manifest; this is no error. While the target is on, an edited one stays listed and is named at each run until you delete it.
- Behind a symlinked folder, an existing file that would change is skipped when it does not have the recorded hash, or when it lies in `agents/roles`, `agents/skills` or `agents/components`. A missing file is written.
- A manifest behind a symlinked folder whose text does not hold this tool's `generated_by` line is skipped, and nothing counts as listed.
- A UTF-8 manifest that Python's JSON reader cannot parse, or that has no `files` object, lists nothing and is rebuilt, unless the rule above skips it.

## Claude Code: tool limits, models, skills and descriptions

Four inputs shape the generated `.claude/agents/<role>.md` front matter; the first three are optional.

| Input | Where | Effect |
|---|---|---|
| `access: read-only` | a role's `ROLE.md` | Adds `disallowedTools` from the `claude.disallowed_tools` table in `targets.json` (shipped: `Edit` and `NotebookEdit`). No `access`, or `full`, adds nothing |
| `claude.models` | `targets.json` | Maps a role name to a model alias or id and adds `model:` for that role only. Shipped empty: every role inherits the session's model. Model names live here, never in `ROLE.md` |
| `use_when` | a role's `ROLE.md` | Completes "Use when ..." in the subagent description. Without it the description says "Use when the next step of a work item is for the `<role>`", which fits a role that is handed items and never fits a role that is only called |
| skills list (generated, nothing to set) | the role's `skills:` field | Writes `skills:` with the names of the skills that only this role lists, so Claude Code preloads them in full into the subagent at startup. A subagent preloads only the skills it lists. It can still find other project skills through the Skill tool, but only if it decides to, so without this line the method a charter hands to a skill might never reach it. A skill that several roles list is not preloaded. A skill whose `metadata.invocation` is `user` is left out, because Claude Code does not preload those; its generated copy gets `disable-model-invocation: true` |

`disallowedTools` guards against accidents: it stops a read-only role from editing in place. It is not a security boundary. These roles still need `Write` for their verdict and for work items, and a shell can change files anyway. Command-level limits belong in Claude Code permission rules or hooks, which this tool does not generate. `check.py` notes an unknown `access` value and fails on an unknown role in `models`, a tool name that is not a plain name such as `Edit`, and a `disallowed_tools` entry for `full` (the default level cannot restrict).

## Turn a target on or off

Set `"enabled"` to `true` or `false` for `claude` in `targets.json`, then run `python3 tools/check.py`. Turning it off removes the unchanged files it generated that are not behind a symlinked folder (and any folder left empty).

To manage Claude Code files yourself: keep a copy of the files you want outside `.claude/`, set `enabled` to `false`, run the sync, then put your copies back. The manifest then lists none of them, so the sync leaves them alone.

A file that was kept when the target went off (edited, or behind a symlinked folder) is skipped when you turn the target on again, if it differs from what the sync would write then. Move the named files away, run the sync, then carry over what you want into the source under `agents/`.

Custom `claude.agents_dir` and `claude.skills_dir` values must be non-empty strings naming relative paths inside the repository, without backslashes or `..` segments. While the Claude target is enabled, symlinks must resolve inside the repository too. Both sync modes and `check.py` reject unsafe paths with a `targets.json` error; the sync also checks each generated destination before writing.

Skill source files must resolve inside the repository too. A source symlink that resolves outside the repository or into `.git/` is skipped with a one-line warning naming its path; other in-repository source symlinks are still copied. Both sync modes and `check.py` use the same source selection, so a skipped file does not cause generated-file drift.

Older projects may have target entries for tools that this release no longer generates. Remove those entries from
`targets.json` before running the sync tool; it reports each unsupported target name in one actionable line and leaves
existing files untouched. The old files are not maintained by this tool. Use a dedicated compiler such as rulesync or
ruler if you still need native configuration for another tool.

## Add another target

1. Record the support decision in an ADR (`python3 tools/new_adr.py "Support <tool> adapter"`).
2. Add an entry to `targets.json` (name, `enabled`, output paths), disabled by default.
3. In `tools/sync_agents.py`, add an `_<tool>_outputs()` builder and list it in `expected_outputs()`. Reuse `_role_brief()` for role text and prefer a short pointer to `AGENTS.md` over a copy of it.
4. Add a unit test in `tools/tests/`.
