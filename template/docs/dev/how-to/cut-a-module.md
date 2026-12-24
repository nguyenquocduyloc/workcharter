---
title: Cut a module
type: how-to
status: active
summary: Move an optional module (docs, infra, evals, CI...) out of the project, undo a cut, and make sure template updates do not bring it back.
related_code: [tools/remove_module.py]
---
# Cut a module

Goal: take a part you do not need out of the project without leaving dangling references. The tool moves it to a holding folder outside the project. Run the commands from the project folder; `infra` stands for your module.

## Cut

1. List the modules: `python3 tools/remove_module.py`.
2. Preview the cut: `python3 tools/remove_module.py infra`.
3. Cut: `python3 tools/remove_module.py infra --apply`. The tool moves the module's paths, takes its lines out of shared files, records the remaining modules in `.copier-answers.yml` (`profile: custom`, so `copier update` leaves the module out), writes the indexes and adapters again, and runs the check.
4. Fix what the check reports (usually a mention in a file you wrote), then commit. Keep the path printed after `holding folder:` in the commit message or a note: an undo needs it.

The holding folder is `<checkout folder>-removed-modules/<module>-<date>-<time>-<random>/`, beside the checkout where you ran the cut and only on that computer. To choose another place, add `--keep-in DIR`.

## Undo

This works before and after a commit, with other modules cut since, and in another checkout of the project than the one where you cut. After a template update it works too, but the module is then older than the rest of the project.

1. Find the holding folder: `ls -d ../*-removed-modules/infra-2*`. Not listed? Use the path you kept, or look beside the place where the cut ran: that can be a worktree that is gone, or an old name of this folder.
2. Put the module back: `python3 tools/remove_module.py infra --undo <holding folder> --apply`. Without `--apply` it is a preview.
3. If the tool prints text to put back into shared files (now for `evals` and `github`), do that by hand where it says. The files as they were at the cut are in `<holding folder>/edited/`. The check does not notice when this text is missing.
4. Run `python3 tools/check.py --strict`, then commit.

`.copier-answers.yml` keeps `profile: custom` and lists your modules: a module that the template adds later does not come with an update by itself.

## Delete the holding folder

The holding folder stays until you delete it, also after an undo. It can hold private or uncommitted files, so look through the whole list first: `find <holding folder> ! -type d`. Then `rm -rf <holding folder>`, and `rmdir` its parent if that is empty.

## If something goes wrong

- The tool refuses (exit code 2): it says why. Links in the way or missing permissions are yours to fix; then repeat the command.
- An undo finds something of yours in the module's place: move yours away, undo, then bring your files back by hand.
- A path cannot be moved: the holding folder must be on the project's own disk. For a cut, name one with `--keep-in DIR`; for an undo, copy the holding folder to that disk first (`cp -Rp`). If only the project folder is on that disk (a container with the project mounted), cut or undo outside the container.
- An error or Ctrl-C until the last move: the tool puts back what it moved and edited, and names what it could not put back. After the last move, the message names the holding folder and the commands still to run.
- The tool was killed: run the same command again. A cut that was run again has two holding folders: undo each of them, and compare the shared files with `edited/` in the older one.
- `module-coupling` errors from `check.py` mean a core file links into a module. Replace the link with a backticked path (core must not depend on optional modules).

## Good to know

- A relative link or a submodule may not work inside the holding folder until it is back. Git lists a submodule until you commit the cut.
- The holding folder has the files as they were on disk. What was only staged stays in Git's index.
- The syncs overwrite hand edits in generated files. Cut one module at a time.

Which modules exist and their paths: `python3 tools/remove_module.py`, or the generated `docs/dev/reference/modules.md`.
