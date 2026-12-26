---
when: The user wants a limit added, changed or removed
checked: 2026-12-25
---
# Add, change or remove a limit

The list in `AGENTS.md` is the only place. The user may change or delete any line, and a deleted line is gone everywhere: other files only point to the list. Even without a line, never let a secret out and never report what does not exist. When the user asks for a change, make it. On your own idea, only propose it.

## Usual way
1. Write the line as: what it covers, then what to do. One or two sentences. Keep the list short enough to read in one look.
2. **Add:** put it at the end. **Remove:** delete the line and tell the user once what is no longer guarded.
3. Merge it before you rely on it. A change that is still in a pull request does not count for that pull request.
4. Where agents merge, a second agent looks once at a change to the section "Limits", however small it is. The user's own edits need no such look, nor does a template update that equals the published release. Does the change let agents do more, or check less? The user says yes to it first, and your last message names it with the way back.

## Examples
| The user wants | Line |
|---|---|
| Nothing leaves the machine | **Going out:** ask before anything leaves this machine, such as a push, a pull request, a comment, a status or a message. Also leave only your own scratch copies and the login in the sentence "Allowed without asking" |
| Freedom on a throwaway project | Delete the line "Security holes" |
| The website may be updated without asking, in every session | Under "Allowed without asking": "update `<site>` with changes merged to `main`, unless a note in `memory/` stops it". More: `agents/cases/ask-the-user.md`, "Going public, and later sessions" |

## Other cases
- **Red CI, who merges, a second reader, known faults:** these have their own lines under the list. Change the line: `agents/cases/how-careful.md`.
- **Only this once:** no change to the list. A yes in the chat covers what it names.
- **A limit only for you, in every project:** put it in your own file, such as `~/.claude/CLAUDE.md` or `~/.codex/AGENTS.md`.
- **It has to hold even if an agent forgets it:** text cannot promise that. Where the project uses GitHub, let GitHub refuse: `docs/dev/how-to/protect-the-repo.md` (module `github`).
