---
title: Cut a module
type: how-to
status: active
summary: Move an optional module (docs, infra, evals, CI...) out of the project, undo a cut, and make sure template updates do not bring it back.
related_code: [tools/remove_module.py]
---
# Cut a module

Goal: take a part you do not need out of the project without leaving dangling references. The tool moves the module to a holding folder outside the project. Run every command from the project folder, in bash or zsh.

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

3. Cut. This also takes the module's lines out of shared files, sets `profile: custom` with the remaining modules in `.copier-answers.yml` (so `copier update` leaves the module out), writes the indexes and adapters again, and runs the check.

   ```bash
   python3 tools/remove_module.py "$MODULE" --apply
   ```

4. Fix what the check reports (usually a mention in a file you wrote), look at `git status`, and commit. Keep the path the tool printed after `holding folder:` in the commit message or in a note: an undo needs it.

The holding folder is `<checkout folder>-removed-modules/<module>-<date>-<time>-<random>/`, beside the checkout where you ran the cut and only on that computer. `moved/` has the module's paths, `edited/` the shared files as they were before the cut. To choose another place outside the project, add `--keep-in DIR`.

## Undo

The module comes back as it was at the cut. This works before and after a commit, and with other modules cut since. After a template update it works too, but the module is then older than the rest of the project.

1. Find the holding folder of the cut:

   ```bash
   MODULE=infra
   ls -d ../*-removed-modules/"$MODULE"-2*
   ```

   Its parent has the name of the checkout where the cut ran, which can be a worktree or an old name of this folder. If it is not listed, use the path you kept, or look on that computer beside the place where that checkout was. Then set `HELD` to the one you want:

   ```bash
   HELD="paste the path here"
   ls -A "$HELD"
   ```

2. Copy the module back, record it as installed, write the generated files again, and check:

   ```bash
   if [ -z "$(find "$HELD/moved" ! -type d 2>/dev/null)" ] || [ "${HELD#*/$MODULE-2}" = "$HELD" ]; then
     echo "STOP: HELD is not a holding folder with the files of $MODULE. Go back to step 1."
   elif ! python3 tools/remove_module.py | grep "^$MODULE  *not installed" >/dev/null; then
     echo "STOP: some paths of $MODULE exist in the project. Move them away, then repeat this step."
   else
     cp -Rp "$HELD/moved/." . &&
     python3 -I -c 'import sys; sys.path.insert(0, "tools"); import _lib, remove_module; root = _lib.repo_root(); remove_module.update_answers(root, list(_lib.load_modules(root)))' &&
     python3 tools/sync_agents.py &&
     python3 tools/sync_indexes.py &&
     python3 tools/check.py --strict
   fi
   ```

3. Only for a module that changes shared files (now `evals` and `github`; `edited/` then has more than `.copier-answers.yml`): the check does not notice that its lines are missing. Show them:

   ```bash
   if [ -d "$HELD/edited" ]; then
     (cd "$HELD/edited" && find . -type f ! -name .copier-answers.yml) | while read -r f; do
       diff -u "$f" "$HELD/edited/$f"
     done
   else
     echo "STOP: HELD is not a holding folder. Go back to step 1."
   fi
   ```

   `+` lines were in the file at the cut and are not there now. If all differences belong to this module, copy that file back from `edited/`. If not, put back by hand only what `text_edits` in `tools/modules.json` names for this module; where a `-` and a `+` line are two versions of one line, add only its entry. The rest are later changes or another cut. Then run the last three commands of step 2 again.

4. Look at `git status` and commit.

`.copier-answers.yml` now says `profile: custom` and lists your modules. Do not copy the old file back: it also holds the old template version. With `custom`, a module that the template adds later does not come with an update by itself.

If the cut was killed and run again, it has two holding folders. Before step 2, set `HELD` to the older one, which has the original `edited/`, and `NEWER` to the other, and bring the two parts together:

```bash
cp -Rp "$NEWER/moved" "$HELD/"
```

## Delete the holding folder

When you no longer need it, also after an undo. It can hold private or uncommitted files, so look through the whole list first:

```bash
find "$HELD" ! -type d
```

The first command deletes the folder for good, the second its parent if that is empty:

```bash
if [ -d "$HELD/moved" ]; then rm -rf "$HELD"; else echo "STOP: HELD is not a holding folder."; fi
rmdir "$(dirname "$HELD")"
```

## What stops the tool

It exits with code 2 and says why:

| Reason | What to do |
|---|---|
| Another installed module requires this one | Cut that one first |
| A parent folder of a path, or a file to edit, is a link | Replace the link with the real folder or file |
| A path cannot be examined | Fix its permissions |
| The holding place is a link, not a folder, or inside the project | Choose another with `--keep-in DIR` |
| A path cannot be moved, often because the holding place is on another disk | Use `--keep-in DIR` with a folder on the project's own disk. If only the project folder is on that disk (a container with the project mounted), cut where the parent folder is on it too, for example outside the container |

An error or Ctrl-C until the last move: the tool puts back what it moved and edited, and names whatever it could not put back. After the last move the module stays out, and the message names the holding folder and the commands still to run. If the tool was killed, run the cut again; if it then says the module is not installed, run the commands it names.

## Good to know

- A relative link inside the holding folder can point nowhere until it is back. A submodule may not work there either, and Git still lists it until you commit.
- What was staged under the module's paths stays in Git's index; the holding folder has only the files as they were on disk.
- The syncs overwrite hand edits in generated files.
- Cut one module at a time.
- `module-coupling` errors from `check.py` mean a core file links into a module. Replace the link with a backticked path (core must not depend on optional modules).

Which modules exist and their paths: `python3 tools/remove_module.py`, or the generated `docs/dev/reference/modules.md`.
