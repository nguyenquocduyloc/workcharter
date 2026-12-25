---
title: Update from the template
type: how-to
status: active
summary: Update a released Copier project, resolve conflicts, and verify that deliberate module cuts stay in place.
related_code: [tools/template_status.py, tools/remove_module.py, tools/sync_indexes.py, tools/sync_agents.py, tools/check.py]
---
# Update from the template

Use this procedure for a Git project generated from a released version, with `.copier-answers.yml` present. Run Copier and the project tools with Python 3.13 or newer. Install Copier into that interpreter's environment and check `python3 -V` and `python3 -m copier --version` before updating.

To pin a release or preview an unreleased ref, see [how to choose a template ref](bootstrap-from-template.md#choose-a-template-ref).

## Steps

1. Optionally run `python3 tools/template_status.py` to look for a newer release. With the `github` module installed, the weekly `.github/workflows/template-update.yml` notifier runs the check and keeps at most one open update issue. The maintainer runs the update.
2. Read the release notes for the versions you will cross. A breaking release is labelled `breaking`, and its notes list the affected paths and the exact manual steps. Copier does not promise a migration for it: the update brings the new template files, and you do the manual steps by hand. Some releases carry a migration when one is cheap and safe.
3. Commit or stash local changes and check that `git status` is clean.
4. Run `python3 -m copier update --trust`. Use `--vcs-ref <tag>` to choose a specific release. Copier compares the old and new template versions with your project changes. Pass `--trust` for a trusted template so Copier can run the sync tasks and any migration a release ships. Copier asks the questions added since your version once (for example `merge_policy`); `--defaults` takes their defaults. These answers only fill lines in `AGENTS.md`. To change who merges or how much is checked later, edit the line there (`agents/cases/how-careful.md`), not the answer.
5. Resolve conflict markers in source files; the generated copies follow by themselves. If you chose `--conflict rej` at the update step, review the `.rej` files and apply the relevant changes. `check.py` reports remaining conflict markers. Recover project edits from Git if a move or replacement obscures them.
6. Run the check after Copier and any conflict resolution. It also writes the generated copies.

   ```bash
   python3 tools/check.py
   ```

7. Review the diff, including renamed files, then `git add -A` and commit. Run the project's tests for any behavior affected by the update.

## If something goes wrong

- `copier update` writes the generated copies again, also one that you edited by hand: `git diff` shows what was there. Only an edited copy that Git ignores stays, and the check names it until you delete it. Move an edit you want to keep to the source under `agents/`. If the adapter sync names a file that it does not own, look at it, then move it away or remove it, and run the check again.
- If Git ignores `.claude/`, another clone keeps the copies of skills that are gone. Delete `.claude/skills/` there after the pull, unless it holds something of your own, and run the check: it writes the current ones.
- If a module you cut came back, check that `.copier-answers.yml` has `profile: custom` and lists the modules you kept. Use the [module cut procedure](cut-a-module.md) to record the cut and regenerate, then rerun the checks above.
- If `copier update` ends with an error at the adapter sync and names skipped or conflicting files, the update itself is already applied and your open questions are kept: do not run it again. Resolve the conflicts (step 5) and go on with step 6.
- If `copier update` stops at the adapter sync on a file behind a symlinked folder: only if you committed before the update and `git status` was clean then, run `git reset --hard && git clean -fd` to go back. Then remove the folder link or move the named file away, run `python3 tools/sync_agents.py`, commit, and update again. If that update, or the sync after it, names a file behind the link, keep your own edits, move the file away, run the sync, and do step 6 again.
