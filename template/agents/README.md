---
title: Agents
type: meta
status: active
summary: What lies in agents/, and what to know before you change it or tools/.
---
# agents/

| Folder or file | What it is |
|---|---|
| `cases/` | One page for each case in the table of the root `AGENTS.md` |
| `skills/` | Procedures, one folder with a `SKILL.md` each |
| `components/` | Text that several skills share. A tool copies it into them |
| `roles/` | What the advisor, orchestrator, builder and reviewer do. A plain session needs no role |
| `protocols/` | How work items and waiting questions are kept |
| `adapters/` | How the files in `.claude/` are made from these, and how another agent tool uses them |
| `models.md` | Which model does which work |
| `sensitive-paths.txt` | Files whose change gets a closer review |

## Before you change something here or in `tools/`
- **A better wording or a new page:** propose it with the case that led to it. First try to change a line that is there. It goes in when the user agrees or merges it. How to write one: `agents/skills/write-skill/SKILL.md`.
- **The guidance is wrong or old:** say so in the pull request, and do what fits the project.
- **Copies:** `.claude/`, the copies of `components/` inside the skills and the index files are made by tools, and an edit there is not carried over. Change the source, then run `python3 tools/check.py`.
- **`tools/` comes from the template:** a change here can conflict with the next `copier update`. A fault there is best repaired in the template. Your own tools go into another folder, such as `scripts/`, and their tests under `tests/`.
- **Where agents merge,** some of these files get one look by a second agent, however small the change: `agents/skills/merge-work/SKILL.md`.
