# workcharter

Start a repository where you and your AI agents know who does what. The advisor asks what you mean when your intent is unclear, builders and reviewers have separate roles, and the project keeps a written record of decisions.

It is a project template that gives one person and their team of AI agents a shared workflow: clear roles for planning, building and reviewing, with work tracking and memory in plain files.

workcharter manages the workflow between you and your agents. It is built from modules and components, so agents load only what is relevant.

[![CI](https://github.com/nguyenquocduyloc/workcharter/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/nguyenquocduyloc/workcharter/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/nguyenquocduyloc/workcharter?sort=semver&label=release)](https://github.com/nguyenquocduyloc/workcharter/releases)
[![License: MIT](https://img.shields.io/github/license/nguyenquocduyloc/workcharter)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue)](#quick-start)
[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-orange.json)](https://github.com/copier-org/copier)

## Why

workcharter is for one human working with several AI agents in one repository. It expects work that is professional and also warm: agents are collaborators, not tools, with honest judgement and care for the people involved. This project was built by one human working with AI models and agent harnesses as collaborators, not tools.

In the author's earlier project, the author spent about a month orchestrating builder and reviewer agents by hand: by the author's account, of about 67 pull requests only 3 implemented the actual idea, and the rest fixed workflow and structure. This template exists so that structure is built once. The advisor exists because agents kept guessing intent instead of stopping to ask; the full [origin story](docs/story.md) is in the docs. The advisor's rounds of questions and the glossary discipline draw on [Matt Pocock's skills](https://github.com/mattpocock/skills), recorded in [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md#inspiration).

## Who it is for

workcharter is built for people who work alone with a team of AI agents. Today you need to be comfortable running commands in a terminal: Python, Git and Copier. Making it usable for people with ideas but little technical background is the direction, not something it does today.

The advisor gives its best advice on a strong model.

## Direction

You choose how much the advisors ask. `advisor-associate` is for everyday work: `normal` asks almost nothing, `thorough` asks until your wish is clear. `advisor-partner` is for large or costly decisions: `normal` (the default) asks very little and settles nearly everything, `guided` asks in detail what you want and settles the technical part, `hardcore` asks about the technical part too, and `extreme` plans the work with you and tries to break the plan. What an advisor settled itself, it lists, so that you can change it.

AI needs your direction most on the big choices: what to use, how to do it, and what the result should be like.

workcharter is built from replaceable modules with declared boundaries and no hidden coupling ([ADR 0032](docs/decisions/0032-repository-shape-and-modularity.md)). A part that collects exceptions is rebuilt whole rather than patched. Parts are kept port-ready, so they can move to a new repository. The decision records follow the same rule: one current record per topic, restated whole when a decision changes ([ADR 0031](docs/decisions/0031-decision-records.md)).

## Quick start

**Requires** Python 3.13+, Git and Copier 9.6+.

The main way in is a new repository from this template. If you already have a repository, you can install the skills on their own from the [workcharter-skills mirror](https://github.com/nguyenquocduyloc/workcharter-skills).

The command below uses the latest release tag. To pin a release, add `--vcs-ref <tag>`; the tags are on the [releases page](https://github.com/nguyenquocduyloc/workcharter/releases). To try an unreleased branch, see the [maintainer runbook](docs/maintainers/runbook.md).

From an active Python 3.13+ virtual environment, run:

```bash
python -m pip install 'copier>=9.6.0'
python -m copier copy --trust gh:nguyenquocduyloc/workcharter projects/my-app/my-app
cd projects/my-app/my-app
git init && git add -A && git commit -m "Initial commit from workcharter"
python -B tools/check.py --strict
python -B tools/check.py --stubs
```

Copier asks a few questions: the project name and description, the profile, layout, Claude adapter, who merges, how much is checked and the license. `--trust` lets Copier run the trusted template's tasks to build the indexes and agent adapters. Use the same environment's Python for Copier and the project tools. The initial commit gives Copier a pristine baseline. `--stubs` lists placeholders to fill or remove. Follow the [bootstrap guide](template/docs/dev/how-to/bootstrap-from-template.md) in your generated project.

## What you get

| Layer | Folder | Purpose |
|---|---|---|
| Documentation | `docs/` | Docs by audience and Diátaxis type, plus project decision records numbered from `0000` |
| Work tracker | `work/` | Work items with a six-state lifecycle and a record of who says they built and reviewed, at which tier, with what evidence (self-declared by the agents: an audit aid, not proof), a generated board and a private list of questions that wait for you |
| Repo memory | `memory/` | Durable facts that outlive a session or an item, one per file with a generated index |
| Agent harness | `agents/` | Shared protocols, four role charters (advisor, orchestrator, builder, reviewer) and one flat skill library |
| Tooling | `tools/` | Standard-library Python (3.13+) for health checks, sync, work tracking and other project tasks |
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

- `merge_policy`: `owner` (the default) means that you say yes to a merge, once and also beforehand; `agent` lets agents merge once the review that the change needs has passed.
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
