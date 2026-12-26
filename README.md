# workcharter

Skills and a project template for one person who works with AI agents. They tell the agent to find out what you really want before it builds, to have risky work checked by a second agent, and to ask you before anything that cannot be undone. They are instructions: a good model follows them, but nothing forces it to.

**For whom:** you give an agent one sentence, it guesses the rest, and you notice at the end.

[![CI](https://github.com/nguyenquocduyloc/workcharter/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/nguyenquocduyloc/workcharter/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/nguyenquocduyloc/workcharter?sort=semver&label=release)](https://github.com/nguyenquocduyloc/workcharter/releases)
[![License: MIT](https://img.shields.io/github/license/nguyenquocduyloc/workcharter)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue)](#quick-start)
[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-orange.json)](https://github.com/copier-org/copier)

## You want this, type that

| You want | Type |
|---|---|
| A small everyday thing, such as a notice or a changed text | `/advisor-associate` and your wish |
| Something new built, such as a booking page, with few questions | `/advisor-partner normal` and your wish |
| A say in everything people see, pay or agree to, without technical questions | `/advisor-partner guided` and your wish |
| A big decision thought through, technical part included | `/advisor-partner hardcore` and the question |
| Another view on a choice | `/second-opinion` and the choice |
| Agreed work finished while you are away | `/grant-authority`, the plan, and when you are back |
| Several parts built and checked by more than one agent | In plain words: "Use orchestrate-work for", and the parts |
| A finished change checked, then merged | In plain words: "Use merge-work for", and the branch |

Two more levels: `/advisor-associate thorough` asks until your wish is clear, and `/advisor-partner extreme` plans the work with you and tries to break the plan.

This is how it looks in Claude Code. In Codex, type `$` instead of `/`; the author also uses `@` there. In OpenCode, type `@`, as in `@advisor-partner`. [Eight whole situations](docs/situations.md) show what you see, what you decide and what you hold at the end.

You can write in your own language. Tested in Arabic, Bengali, Chinese, English, French, German, Hindi, Indonesian, Italian, Japanese, Korean, Portuguese, Russian, Spanish, Thai, Turkish and Vietnamese, and with typing errors, missing accents and mixed languages: short messages in all of them; whole conversations have been tried only in English. [What was tested](docs/situations.md#what-was-tested-and-what-was-not).

## Only the skills, or the whole template?

- **Only the skills:** you already have a project, or a folder without any code. `npx skills add nguyenquocduyloc/workcharter-skills`, then choose. To undo it, delete the skill folders and `skills-lock.json`. The installer is not ours and sends anonymous usage data; on macOS and Linux, `DISABLE_TELEMETRY=1` in front of the command turns that off. All the skills in the table come with it. The command needs Git and Node.js 22.20 or newer.
- **The whole template:** a new project in which several agents will work for weeks. It adds rules, records of decisions, a work list, and tools that check the project. The files are yours, and you can delete parts: [quick start](#quick-start).

This page describes v0.19.0. The template comes from the latest [release](https://github.com/nguyenquocduyloc/workcharter/releases). The skills command brings the version named in [mirror.json](https://github.com/nguyenquocduyloc/workcharter-skills/blob/main/mirror.json), which follows a release a little later. While it names an older one, `/advisor-partner` has no `normal` and no `guided`: for few questions take `/advisor-associate`. `orchestrate-work` and `merge-work` then work only with the template.

You need Claude Code, Codex or OpenCode, and a strong model. A second agent uses your normal AI allowance. The new skills also work without GitHub.

## When not to use it

- You have one quick question. Ask it without a skill.
- Your team already has its own way to review and merge.
- You do not want to type a command in a terminal. Installing needs one.
- You only have a small model. The smallest one we tried started a small job without waiting for the yes.

## Why

For about a month, the author led builder and reviewer agents by hand. By the author's account, of over 60 pull requests only 3 implemented the actual idea; most went to workflow, review, fixes and folder structure. This project exists so that the structure is built once. The advisor exists because the author wanted an agent that stops to ask when a request is unclear, instead of guessing: [the story](docs/story.md).

It expects work that is professional and also warm. Agents are collaborators, not tools, with honest judgement and care for the people involved, and that is how this project was built. The advisor's rounds of questions draw on [Matt Pocock's skills](https://github.com/mattpocock/skills), recorded in [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md#inspiration).

## Direction

- **Your direction counts most on the big choices:** what to use, how to do it, and what the result should be like. You choose how much the advisors ask. What they settled themselves they list, so that you can change it.
- **Parts can be replaced.** Modules have declared boundaries and no hidden coupling ([ADR 0032](docs/decisions/0032-repository-shape-and-modularity.md)). A part that collects exceptions is rebuilt whole, not patched.
- **Usable without technical background** is where this is going, not where it is today.

## Quick start

**Requires** Python 3.13+, Git and Copier 9.6+.

This is the way in for the whole template: a new repository.

The command below uses the latest release tag. To pin a release, add `--vcs-ref <tag>`; the tags are on the [releases page](https://github.com/nguyenquocduyloc/workcharter/releases). To try an unreleased branch, see the [maintainer runbook](docs/maintainers/runbook.md).

From an active Python 3.13+ virtual environment, run:

```bash
python -m pip install 'copier>=9.6.0'
python -m copier copy --trust gh:nguyenquocduyloc/workcharter projects/my-app/my-app
cd projects/my-app/my-app
git init && git add -A && git commit -m "Initial commit from workcharter"
python -B tools/check.py
python -B tools/check.py --stubs
```

Copier asks a few questions: the project name and description, the profile, layout, Claude adapter, who merges, how much is checked and the license. `--trust` lets Copier run the trusted template's tasks to build the indexes and agent adapters. Use the same environment's Python for Copier and the project tools. The initial commit gives Copier a pristine baseline. `--stubs` lists placeholders to fill or remove. You can start right away: open your agent in the new folder and say what you want; the [bootstrap guide](template/docs/dev/how-to/bootstrap-from-template.md) is for later, when you want to tailor the project.

## What you get

| Layer | Folder | Purpose |
|---|---|---|
| Documentation | `docs/` | Docs by audience and Diátaxis type, plus project decision records numbered from `0000` |
| Work tracker | `work/` | Work items, one file each with its state (`todo`, `doing` or `done`) and the next step, a generated board, and a private list of questions that wait for you. Who checked a change stands in its pull request |
| Repo memory | `memory/` | Durable facts that outlive a session or an item, one per file with a generated index |
| Agent harness | `agents/` | Shared protocols, pages for single cases such as a red check, four role charters (advisor, orchestrator, builder, reviewer) and one flat skill library |
| Tooling | `tools/` | Standard-library Python (3.13+) for health checks, a look for secrets, sync, work tracking and other project tasks |
| Code | Layout-dependent | Placeholder directories for your own stack |

Projects are generated from `template/`. This repository maintains that source, the tests and the upstream decision records. See the [design rationale](docs/design/design-rationale.md).

## Profiles and layouts

| Profile | Optional modules |
|---|---|
| `full` | product, operations, security, release, infra, evals, github |
| `standard` (default) | product, operations, github |
| `lean` | None |
| `custom` | Choose the modules |

| Layout | Code directories |
|---|---|
| `single` (default) | `src/`, `tests/` |
| `workspace` | `apps/`, `packages/`, `tests/` |
| `data-ml` | `src/`, `data/`, `notebooks/`, `tests/` |
| `minimal` | None |

The [module cut guide](template/docs/dev/how-to/cut-a-module.md) shows how to remove a module and record the cut in `.copier-answers.yml` so later updates preserve it.

## Merge policy

Two questions at creation fill five lines in the project's `AGENTS.md`: who merges, whether a red check may pass with a reason, which changes get a second reader, who merges over a serious known fault, and when agents may get more authority.

- `merge_policy`: `owner` (the default) means that you say yes to a merge, also beforehand; at the levels that ask more, you are asked before each merge, and after v0.19.0 you choose once which changes you see first; `agent` lets agents merge once the review that the change needs has passed.
- `strictness`: "Just me" (the default) stops you rarely; "Real people use it" wants green CI and a second reader for all code.

Afterwards change the lines, not the answers. The [merge policy page](template/docs/dev/explanation/merge-policy.md) says what each choice trades.

## Supported tools

- **Claude Code** uses generated `.claude/` adapters and `CLAUDE.md` shims, enabled by default.
- **OpenCode** follows `AGENTS.md` and its pointers into the Markdown harness. The skill installer can copy portable skills to `.opencode/skills/`.
- **Codex** discovers `AGENTS.md` and can load project skills from `.agents/skills/`. See [Use Codex](template/docs/dev/how-to/use-with-other-agents.md#use-codex).
- Install skills for Claude Code, Codex, OpenCode and other tools from the [generated workcharter-skills mirror](https://github.com/nguyenquocduyloc/workcharter-skills); see [ADR 0034](docs/decisions/0034-skill-distribution.md).

Other tools can compile `AGENTS.md` into native configuration with a dedicated compiler such as rulesync or ruler. Golden task fixtures verify the scenario setup and grading against reference outcomes. Live agent evaluations run separately with an agent CLI.

## Update a released project

Read the [release notes](https://github.com/nguyenquocduyloc/workcharter/releases) first. A breaking release says so at the top and lists the affected paths and the exact manual steps; an automated migration is not promised ([ADR 0040](docs/decisions/0040-releases-and-versions.md)). Then start with a clean Git project and run `python -m copier update --trust` from its root: the update asks the questions added since your version once, and recorded module cuts stay cut. Review the merged changes, resolve conflicts, do the manual steps, resync and run the project checks. See the [update guide](template/docs/dev/how-to/update-from-template.md).

## Built with

[ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md) names each of the models and harnesses and the part they played.

## Maintain or contribute

[AGENTS.md](AGENTS.md) holds the limits and says where to look. The [maintainer runbook](docs/maintainers/runbook.md) covers branch testing and releases. Read [CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md), the [security policy](SECURITY.md) for private vulnerability reports and the [MIT License](LICENSE).

## Releasing

Follow the [maintainer release procedure](docs/maintainers/runbook.md#release).
