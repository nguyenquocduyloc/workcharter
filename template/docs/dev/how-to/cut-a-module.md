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
2. Commit your work. In a new project, make the first commit (`git init` first if there is no repository): without it there is no way back through Git.
3. Preview the cut (a dry run): `python3 tools/remove_module.py <name>`. It prints what it would remove and edit, and any removal note, or why it will not cut (below).
4. Apply it: `python3 tools/remove_module.py <name> --apply`. The tool then:
   - edits the files the module lists, if it lists any,
   - sets `profile: custom` in `.copier-answers.yml` with the remaining modules, so `copier update` will not resurrect the module,
   - deletes the module's paths,
   - regenerates the indexes and adapters,
   - runs `python3 tools/check.py` and reports problems.
5. Fix anything `check.py` reports (usually a stray mention in a file you wrote), then commit, before you cut the next module.

## When the tool stops

The preview and `--apply` stop alike, with exit 2 and nothing changed:

- **Another module requires this one.** It names the dependants; cut those first.
- **Something here is not in the last commit as it is now.** It names what it found under the module's paths: a file added, changed or staged but not committed, an ignored file (`.DS_Store` or `.terraform/` too), or one marked `skip-worktree` or `assume-unchanged` (remove the mark and run again). A folder Git does not track is one line; past 20 lines, the rest is only counted. Move it out or delete it, or commit it unless it is ignored on purpose.
- **A whole module path is not in the last commit.** Commit it, then run again. If a larger repository ignores the project, run `git init` in the project and commit there; the tool then names what the project itself ignores. If you ignore a module folder on purpose, move what is in it away, leave the empty folder and run again. Moving or deleting the whole path can leave the rest of the cut undone.
- **A folder inside a module is another repository.** Move it away. For a submodule, `git submodule deinit <path>` empties it, ignored files included, so look first.
- **A module path is itself a repository.** For a submodule, deinit it as above. Otherwise move only its `.git` away (it stays yours), commit what is left and run again. If the commit holds the folder as a submodule link, run `git rm --cached <path>` before that commit.
- **Not everything could be compared with the last commit,** for example a folder that cannot be read, a Git setting that points to another working tree, or a Git command that fails. It says what, with Git's error where there is one. Repair that and run again.
- **A parent folder of a path it would remove or edit is a link.** It names the link. Put a real folder in its place and commit that.

The files the tool edits are not checked: commit your changes to them first. With no commit to read (before the first one, without Git, or when Git refuses the repository), it says so and `--apply` cuts.

If `--apply` is interrupted, run it again. If it then says the module is not installed, run `python3 tools/sync_indexes.py`, `python3 tools/sync_agents.py` and `python3 tools/check.py`.

## Undo a cut

`git revert` the cut's commit (commit the cut first if you have not), then run `python3 tools/sync_indexes.py`, `python3 tools/sync_agents.py` and `python3 tools/check.py`. To undo only an older cut, revert the cuts newest first down to that one, run the same three, cut the newer modules again and commit.

## If something goes wrong

- `module-coupling` errors from `check.py` mean a core file links into a module. Replace the link with a backticked path (core must not depend on optional modules).

Which modules exist and their paths: `python3 tools/remove_module.py`, or the generated `docs/dev/reference/modules.md`.
