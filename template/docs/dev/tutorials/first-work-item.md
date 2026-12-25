---
title: Run your first work item
type: tutorial
status: active
summary: Create one small work item, change its state, and archive it.
---
# Run your first work item

By the end you will have created a work item, moved it to `done` and archived it. It takes a few minutes. The item is one file under `work/`; the check may also refresh generated copies and, once, add its hook for secrets.

You need: Python 3.13+ and a checkout of this repo.

## 1. Confirm the repo is healthy

```
python3 tools/check.py
```

You should see a line starting with `ok`. If not, fix the reported errors first.

## 2. Create the item

```
python3 tools/new_item.py hello-world --title "Say hello"
```

The tool prints the path to the new file, for example `work/items/2026-11-01-hello-world.md`. Use your own item id (the file name without `.md`) wherever this tutorial says `<id>`. Look at `work/ACTIVE.md`: the item is listed as `todo`.

## 3. Fill it in

Open the file and replace the placeholders: a goal and at least one line under "Done when". This is what a session that saw nothing of yours reads.

## 4. Start it

```
python3 tools/transition.py <id> doing --next "Create the greeting file" --who builder
```

The top of the file and the board now show the state, the next step and who has it. Only what you name changes.

## 5. Wait for a review

Nothing needs to be built for this tutorial. In real use the work goes into a pull request, and the item stays `doing` while it waits: the next step says for what.

```
python3 tools/transition.py <id> --next "Review of the pull request" --who reviewer
```

With a real pull request, add `--pr <link>`.

## 6. Finish and archive

```
python3 tools/transition.py <id> done --next "Nothing: the greeting file is there and was checked"
python3 tools/archive_item.py <id>
python3 tools/check.py
```

The item moves to `work/archive/<year>/`, disappears from the board, and the check still passes.

## What you did

You used the same commands every agent uses. When to create an item and what the states mean: `agents/protocols/lifecycle.md`. To understand how work passes between roles, read `docs/dev/explanation/ownership-and-handoffs.md`. To make real work, see `docs/dev/how-to/bootstrap-from-template.md`.
