---
title: Cut a module
type: how-to
status: active
summary: Move an optional module (docs, infra, evals, CI...) out of the project, undo a cut, and make sure template updates do not bring it back.
related_code: [tools/remove_module.py]
---
# Cut a module

Goal: take a part you do not need out of the project without leaving dangling references. The tool moves the module to a holding folder beside the project. Run every command from the project folder, in bash or zsh.

## Cut

1. List the modules, then name the one to cut:

   ```bash
   python3 tools/remove_module.py
   MODULE=infra
   ```

2. Preview: the paths it would move, the files it may edit, and the holding place.

   ```bash
   python3 tools/remove_module.py "$MODULE"
   ```

3. Cut. This also takes the module's lines out of files that name it, sets `profile: custom` with the remaining modules in `.copier-answers.yml` (so `copier update` leaves the module out), writes the indexes and adapters again, and runs the check.

   ```bash
   python3 tools/remove_module.py "$MODULE" --apply
   ```

4. Fix what the check reports (usually a mention in a file you wrote), look at `git status`, and commit.

The module now lies in `<project folder>-removed-modules/<module>-<date>-<time>-<random>/`, outside the project: `moved/` holds its paths, `edited/` the files as they were before the tool edited them. To choose another place outside the project, add `--keep-in DIR`.

## Undo

This works before and after a commit, with other modules cut since, and after a template update.

1. Find the holding folder (this takes the newest one for the module; with `--keep-in`, set `HELD` to the path the tool printed):

   ```bash
   MODULE=infra
   HELD=$(ls -d "../$(basename "$(pwd -P)")-removed-modules/$MODULE"-2* | tail -n 1); echo "$HELD"
   ```

2. Copy the module back, only where nothing is in its place:

   ```bash
   if python3 tools/remove_module.py "$MODULE" | grep "is not installed"; then
     cp -Rp "$HELD/moved/." .
   else
     echo "STOP: some of the module's paths exist. Move them away, then repeat this step."
   fi
   ```

3. See which lines the tool took out of other files. No output means there are none.

   ```bash
   (cd "$HELD/edited" && find . -type f ! -name .copier-answers.yml) | while read -r f; do
     diff -u "$f" "$HELD/edited/$f"
   done
   ```

   Put back by hand the `+` lines that belong to this module (they name its files). In a line that only changed, put back only this module's entry. Leave all other differences: they are your later edits or another cut.

4. Record the module as installed, write the generated files again, and check. Do not copy the old `.copier-answers.yml` back: it also holds the old template version and the old list of modules.

   ```bash
   python3 -c 'import sys; sys.path.insert(0, "tools"); import _lib, remove_module; root = _lib.repo_root(); remove_module.update_answers(root, list(_lib.load_modules(root)))'
   python3 tools/sync_agents.py
   python3 tools/sync_indexes.py
   python3 tools/check.py --strict
   ```

## Delete the held folder

When you no longer need it. Look first: it can hold private or uncommitted files, and this deletes them.

```bash
find "$HELD" -type f | head -n 50
rm -rf "$HELD"
```

## What stops the tool

It exits with code 2 and says why:

| Reason | What to do |
|---|---|
| Another installed module requires this one | Cut that one first |
| A parent folder of a path, or a file to edit, is a link | Replace the link with the real folder or file |
| A path cannot be examined | Fix its permissions |
| The holding place is a link, not a folder, or inside the project | Choose another with `--keep-in DIR` |
| A path cannot be moved, for example to another disk | Read the message, then use `--keep-in DIR` with a folder on the project's disk |

If a move or edit fails, or you press Ctrl-C, the tool puts back what it moved and edited, and names whatever it could not put back. If it was killed instead, run the cut again. If the tool says that the module is out or not installed and commands are left, run the last three commands of [Undo](#undo). After a killed run there can be two holding folders for one cut: `moved/` is split between them, and the older `edited/` has the original files.

## Good to know

- The held files stay as they were at the cut. After a template update they are the old version.
- A relative link inside the held folder can point nowhere until it is back. A submodule may not work there either, and Git still lists it until you commit.
- What was staged under the module's paths stays in Git's index; the holding folder has only the files as they were on disk.
- The syncs overwrite hand edits in generated files.
- Cut one module at a time.
- `module-coupling` errors from `check.py` mean a core file links into a module. Replace the link with a backticked path (core must not depend on optional modules).

Which modules exist and their paths: `python3 tools/remove_module.py`, or the generated `docs/dev/reference/modules.md`.
