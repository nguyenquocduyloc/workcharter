---
title: Bootstrap a repo from the template
type: how-to
status: active
summary: Tailor a repo generated from the template, now or later - make the first commit, fill placeholders, and cut what you do not need.
related_code: [tools/check.py, tools/new_adr.py, tools/remove_module.py, tools/sync_agents.py, tools/sync_indexes.py]
---
# Bootstrap a repo from the template

**Role:** the agent that sets the repo up, acting for the human. It edits harness files, so the human approves the result.

You can start working in the new project right away. This page is for tailoring it, once, when you want to. Use Python 3.13 or newer both for Copier and for the project tools. With Copier installed in the selected interpreter's environment, check `python3 -V` and start it with `python3 -m copier copy --trust <template> <destination>`. Use `--trust` with a trusted source because the template runs its sync tools during generation.

## Choose a template ref

Use a released template for a project you plan to keep. Copier builds from the latest release tag unless you pass `--vcs-ref <tag>` to pin a release. Use `--vcs-ref <ref>` with a branch or a commit only to preview unreleased changes in a disposable directory, and generate again from a release to start a project on the release line.

## Steps

1. Create the git repo and commit the pristine state (so `copier update` and `git diff` have a baseline):
   ```
   git init && git add -A && git commit -m "Initial commit from workcharter"
   ```
2. Confirm it is healthy with `python3 tools/check.py`. A fresh copy reports placeholders.
3. See what is unfilled: `python3 tools/check.py --stubs`. Every line is a placeholder to fill or delete, except the code-folder placeholders that step 8 leaves until the first code lands.
   With the `github` module, replace the commented entries in `.github/CODEOWNERS` with real users or teams. If you do not want GitHub's files at all, cut the whole `github` module (step 4).
4. Cut modules you do not need: `python3 tools/remove_module.py` lists them; preview with `python3 tools/remove_module.py <name>`; apply with `--apply`. See `docs/dev/how-to/cut-a-module.md`.
5. Fill `AGENTS.md`: replace both `TODO`s — the project description and the build, test and run line. Keep the file short (`check.py` notes when it passes 1,000 words) and add only what an agent cannot discover from the repo. The five lines at the end of "Limits" hold what you chose about merging and checking, and you can change each one; `docs/dev/explanation/merge-policy.md` says what each trades and how to change it.
6. Describe the project in `README.md` (one paragraph) and fill the module pages the stubs list, `docs/user/README.md`, and `SECURITY.md` only if you kept the `security` module.
7. Record the first project decision. Run `python3 tools/new_adr.py "Choose the tech stack"`, then fill the sections it creates and the front-matter `summary`. See [the project decision procedure](write-an-adr.md) for owner acceptance.
8. Code-folder READMEs start as placeholders. Until the first code lands, leave them as placeholders; `--stubs` keeps listing them, which is expected. When the first code lands, fill in the code-folder READMEs your layout generated (`docs/dev/reference/repo-map.md` lists them) and set their `status` to `active`. With the `minimal` layout there are none: give every folder you add a `README.md` with `summary`.
   Do not delete the README of a folder you keep: it carries the `summary` the tools read. If one is gone, restore it.
9. Run the check. It also writes the generated copies.
   ```bash
   python3 tools/check.py
   ```
10. Run `python3 tools/check.py --stubs` again. Treat each remaining entry as a page to fill or delete, except the code-folder placeholders from step 8.
11. Commit. From now on CI (if you kept the `github` module) runs `check.py`.
12. The first `check.py` in a clone with Git adds a check for secrets before each push: see [secrets](../reference/commands.md#secrets). Each new clone gets it the same way.

## If something goes wrong

- `check.py` names a `kept-file`: somebody edited a generated file by hand. Move the change to the source it names, then delete the file and run the check again.
