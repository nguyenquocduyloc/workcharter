---
title: Cut a module
type: how-to
status: active
summary: Remove an optional module (docs, infra, evals, CI...) cleanly, and make sure template updates do not bring it back.
---
# Cut a module

Goal: remove a part of the repo you do not need without leaving dangling references.

## Steps

1. List modules and what is installed: `python3 tools/remove_module.py`.
2. Commit your work, so that the cut can be a commit of its own that you can undo.
3. Preview the cut (a dry run): `python3 tools/remove_module.py <name>`. It prints what it would remove and edit, and any removal note, or why it will not cut (below).
4. Apply it: `python3 tools/remove_module.py <name> --apply`. The tool then:
   - edits the files the module lists, if it lists any,
   - sets `profile: custom` in `.copier-answers.yml` with the remaining modules, so `copier update` will not resurrect the module,
   - deletes the module's paths,
   - regenerates the indexes and adapters,
   - runs `python3 tools/check.py` and reports problems.
5. Fix anything `check.py` reports (usually a stray mention in a file you wrote), then commit, before you cut the next module.

## When the tool stops

It exits 2 and changes nothing, in the dry run too:

- **Another module requires this one.** It names the dependants; cut those first.
- **Git cannot bring something back from the last commit.** It names what it found under the module's paths: a file you added, changed or only staged, an ignored file (`.DS_Store` and `.terraform/` count), or a file marked `skip-worktree` or `assume-unchanged`. A folder Git does not know is one line, and after 20 lines it gives a number. Commit what you want to keep, or move it away, or delete it. For a marked file, remove the mark first.
- **A module folder holds another repository.** Move it away. For a submodule, `git submodule deinit <path>` empties it; that deletes its ignored files too, so look first.
- **Your Git repository has commits, but this project is not in the last one.** Commit the project. If the repository ignores the project's folder, run `git init` in the project and commit there.
- **A parent folder of a path it would remove or edit is a link.** It names the link. Put a real folder in its place.

The tool does not compare the files it edits: commit your own changes to them first. Before the first commit, without Git, or when Git cannot read the repository, it cannot compare at all: it says so and cuts.

If a cut is interrupted, run it again. If it then says the module is not installed, run `python3 tools/sync_indexes.py`, `python3 tools/sync_agents.py` and `python3 tools/check.py`.

## Undo a cut

`git revert` the commit of the cut, then run `python3 tools/sync_indexes.py`, `python3 tools/sync_agents.py` and `python3 tools/check.py`. To undo several cuts, revert the newest first. A cut you have not committed yet: commit it first. Without a commit from before the cut, there is nothing to revert to.

## If something goes wrong

- `module-coupling` errors from `check.py` mean a core file links into a module. Replace the link with a backticked path (core must not depend on optional modules).

Which modules exist and their paths: `python3 tools/remove_module.py`, or the generated `docs/dev/reference/modules.md`.
