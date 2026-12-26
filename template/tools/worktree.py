#!/usr/bin/env python3
"""Manage isolated sibling git worktrees for parallel agent work items.

Usage:
  python3 tools/worktree.py create <item-id-or-unique-fragment> [--path DIR]
  python3 tools/worktree.py remove <item-id-or-unique-fragment> [--force]
  python3 tools/worktree.py list

Creates a sibling worktree at ../<repo>-<item-id> on branch item/<item-id> so parallel
building agents never share a working directory or step on each other's index. When the
first worktree is created and the folder that holds the clone also holds other git repos, it
prints one warning (it never blocks): the owner should keep the project in its own folder,
<name>/<name>, so its worktrees stay together.

`remove` first moves what is private and worth keeping to the main checkout: the questions that wait in
that worktree's work/HUMAN.md, and the files in its work/plans/. A plan that has the name of another one
is kept under a second name. When it cannot, or when a symbolic link stands at or inside work/plans/ on
either side, it removes nothing, also with --force.
It also removes nothing when the worktree holds uncommitted changes, or other files that Git does not
hold, ignored ones included, and names them. --force deletes those and says which. Caches and installed
packages that can be made again (REMADE_DIRS, *.pyc, .DS_Store) and the tools' work/.locks/ do not count.
"""
from __future__ import annotations

import argparse
import contextlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import question  # noqa: E402
from _lib import find_item, private_file, read_fm, repo_root, worktree_entries  # noqa: E402

PLANS = "work/plans"
# What `remove` deletes without asking: what can plainly be made again, and the tools' own lock and record files.
REMADE_DIRS = {"__pycache__", "node_modules", ".venv", ".pytest_cache"}
REMADE_FILES = {".DS_Store"}  # and *.pyc
OWN_DIR = "work/.locks"


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, timeout=60,
    )


def default_wt_path(root: Path, item_id: str) -> Path:
    return root.parent / f"{root.name}-{item_id}"


def branch_name(item_id: str) -> str:
    return f"item/{item_id}"


def branch_exists(root: Path, item_id: str) -> bool:
    return _git(root, "rev-parse", "--verify", f"refs/heads/{branch_name(item_id)}").returncode == 0


def registered_worktree(root: Path, item_id: str) -> Path | None:
    """Return the worktree currently checked out on item/<id>, wherever it lives."""
    wanted = f"refs/heads/{branch_name(item_id)}"
    for entry in worktree_entries(root):
        if entry.get("branch") == wanted:
            return Path(entry["worktree"]).resolve()
    return None


def crowded_parent(root: Path) -> int:
    """Count the other git repos in the folder that holds the clone, until the clone has a worktree.

    Returns 0 once the clone has any worktree: moving the clone then breaks it, so the advice would be
    wrong, and repeating it on every create would only cost the agent tokens. The clone itself does not
    count. Any trouble reading the folder counts as none: the warning is a courtesy and must never stop
    a worktree from being created."""
    try:
        me = root.resolve()
        if {Path(e["worktree"]).resolve() for e in worktree_entries(root)} - {me}:
            return 0
        count = 0
        for child in root.parent.iterdir():
            if child.is_dir() and (child / ".git").exists() and child.resolve() != me:
                count += 1
        return count
    except (OSError, RuntimeError):
        return 0


def _warn_if_crowded(root: Path) -> None:
    others = crowded_parent(root)
    if others:
        print(
            f"warning: {root.parent} also holds {others} other git repo{'' if others == 1 else 's'}, "
            f"so this worktree will sit among them. Tell the owner: the project belongs in a folder of its own "
            f"({root.name}/{root.name}); do not move the clone yourself",
            file=sys.stderr,
        )


def _resolve_item(root: Path, query: str) -> tuple[str, Path]:
    """Find an item in the main checkout or, failing that, in a registered worktree."""
    try:
        item = find_item(root, query)
        return item.id, item.record
    except LookupError as original:
        prefix = "refs/heads/item/"
        matches: list[tuple[str, Path]] = []
        for entry in worktree_entries(root):
            ref = entry.get("branch", "")
            if not ref.startswith(prefix):
                continue
            item_id = ref[len(prefix):]
            if item_id == query or query in item_id:
                matches.append((item_id, Path(entry["worktree"]).resolve()))
        exact = [m for m in matches if m[0] == query]
        candidates = exact or matches
        if len(candidates) > 1:
            raise LookupError("'" + query + "' is ambiguous: " + ", ".join(i for i, _ in candidates)) from original
        if not candidates:
            raise original
        item_id, wt_path = candidates[0]
        items = wt_path / "work" / "items"
        record = items / item_id / "brief.md"
        if not record.exists() and (items / f"{item_id}.md").exists():
            record = items / f"{item_id}.md"
        return item_id, record


def create_for_id(root: Path, item_id: str, custom_path: str | None = None) -> Path:
    wt_path = Path(custom_path).resolve() if custom_path else default_wt_path(root, item_id)
    if wt_path == root or root in wt_path.parents:
        raise ValueError("worktree path must be outside the repository root (prefer a sibling folder)")
    if custom_path is None:  # an explicit --path is the person's own choice of place
        _warn_if_crowded(root)
    branch = branch_name(item_id)
    if branch_exists(root, item_id):
        res = _git(root, "worktree", "add", str(wt_path), branch)
    else:
        res = _git(root, "worktree", "add", str(wt_path), "-b", branch)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip() or "git worktree add failed")
    return wt_path


def create(root: Path, query: str, custom_path: str | None = None) -> Path:
    item = find_item(root, query)
    return create_for_id(root, item.id, custom_path)


def discard(root: Path, item_id: str) -> None:
    """Remove a worktree and branch created for an item that was never written. Best effort."""
    wt_path = registered_worktree(root, item_id)
    if wt_path is not None:
        _git(root, "worktree", "remove", "--force", str(wt_path))
    if branch_exists(root, item_id):
        _git(root, "branch", "-D", branch_name(item_id))


def _remade(rel: str) -> bool:
    path = Path(rel)
    return bool(REMADE_DIRS & set(path.parts)) or path.name in REMADE_FILES or path.suffix == ".pyc"


def _tree(top: Path) -> Iterator[Path]:
    """Every file and link below `top`. No link is followed, and a folder that cannot be read raises."""
    def fail(exc: OSError) -> None:
        raise exc

    for folder, dirs, files in os.walk(top, onerror=fail):
        for name in sorted(dirs + files):
            path = Path(folder, name)
            if path.is_symlink() or not path.is_dir():
                yield path


def _refuse_link(folder: Path, rel: str) -> None:
    """Raise when `rel` or a folder on the way to it is a symbolic link below `folder`."""
    for part in [*reversed(Path(rel).parents), Path(rel)]:
        if (folder / part).is_symlink():
            raise ValueError(f"nothing removed: {folder / part} is a symbolic link, and remove follows none there")


def _refuse_links_in_plans(folder: Path) -> None:
    _refuse_link(folder, PLANS)
    if (folder / PLANS).is_dir():
        for path in _tree(folder / PLANS):
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"nothing removed: {path} is a symbolic link or no regular file, and remove follows none there")


def _inspect(wt_path: Path, prefix: str) -> tuple[list[str], list[str], bool]:
    """What would go with the worktree: uncommitted changes, other files Git does not hold, and whether
    Git itself would refuse only for untracked files that can be made again. Plans and questions are not listed."""
    res = _git(wt_path, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all",
               "--ignored=matching", "--ignore-submodules=none")
    if res.returncode != 0:
        raise RuntimeError(f"nothing removed: git status failed in {wt_path}: {res.stderr.strip()}")
    changed: list[str] = []
    others: list[str] = []
    untracked_remade = False
    for entry in filter(None, res.stdout.split("\0")):
        code, rel = entry[:2], entry[3:]
        if code not in ("??", "!!"):
            changed.append(rel)
        elif rel.startswith((f"{prefix}{PLANS}/", f"{prefix}{OWN_DIR}/")) or _remade(rel):
            untracked_remade = untracked_remade or code == "??"
        elif rel == prefix + question.QUEUE_FILE:
            if question.keeps_text(wt_path / prefix):
                others.append(f"{rel} (text besides the waiting questions)")
        elif not rel.endswith("/") or any(  # an ignored folder is one entry, even when it is empty
                not _remade(str(p.relative_to(wt_path))) for p in _tree(wt_path / rel)):
            others.append(rel)
    return changed, others, untracked_remade


def _plans_to_move(wt_path: Path, prefix: str, changed: list[str]) -> list[Path]:
    """The files in the worktree's work/plans/ that Git does not hold as they are."""
    top = wt_path / prefix / PLANS
    if not top.is_dir():
        return []
    res = _git(wt_path, "ls-files", "-z", "--", prefix + PLANS)
    if res.returncode != 0:
        raise RuntimeError(f"nothing removed: git ls-files failed in {wt_path}: {res.stderr.strip()}")
    held = set(res.stdout.split("\0")) - set(changed)
    return [p for p in _tree(top)
            if p.relative_to(wt_path).as_posix() not in held and not _remade(str(p.relative_to(top)))]


def _undo(created: list[Path]) -> None:
    for path in reversed(created):
        with contextlib.suppress(OSError):
            path.rmdir() if path.is_dir() else path.unlink()


def _copy_plan(source: Path, home: Path, rel: Path, item_id: str, created: list[Path]) -> str:
    """Copy one plan into the main checkout and never over anything. Says where it now is."""
    data = source.read_bytes()
    number = 1
    target = home / rel
    while target.exists() or target.is_symlink():
        if target.is_file() and not target.is_symlink() and target.read_bytes() == data:
            return f"{rel.as_posix()} was already there as {target.relative_to(home).as_posix()}"
        tail = f"-{number}" if number > 1 else ""
        target = home / rel.with_name(f"{rel.stem}.from-{item_id}{tail}{rel.suffix}")
        number += 1
    if not private_file(home, target.relative_to(home).as_posix()):
        raise ValueError(f"Git could commit {target}: ignore {PLANS}/ there")
    for folder in reversed(target.relative_to(home).parents[:-1]):
        if not (home / folder).is_dir():
            (home / folder).mkdir()
            created.append(home / folder)
    with open(target, "xb") as fh:
        created.append(target)
        fh.write(data)
    with contextlib.suppress(OSError):  # some file systems refuse chmod
        shutil.copystat(source, target)
    name = target.relative_to(home).as_posix()
    return name if name == rel.as_posix() else f"{rel.as_posix()} as {name}, because another {rel.name} was there"


def _rescue_questions(root: Path, wt_path: Path, folder: Path) -> str:
    """question.rescue, and say what it moved: '' for nothing. It raises when a question would be lost."""
    before = [q["title"] for q in question._read(folder)]
    try:
        question.rescue(root, wt_path)  # Git deletes ignored files with the worktree and says nothing
    except (ValueError, OSError) as exc:
        left = [q["title"] for q in question._read(folder)]
        moved = [t for t in before if t not in left]
        note = f"; already moved to the main checkout: {'; '.join(moved)}" if moved else ""
        raise ValueError(f"{exc}{note}" if str(exc).startswith("nothing removed") else f"nothing removed: {exc}{note}") from exc
    return f"moved {len(before)} waiting question(s) to the main checkout" if before else ""


def remove(root: Path, query: str, force: bool = False) -> str:
    item_id, record = _resolve_item(root, query)
    status = str(read_fm(record).get("status") or "") if record.exists() else ""
    if not force and status not in ("done", "canceled"):  # the second from an earlier version
        raise ValueError(f"{item_id} is '{status}'; only a done item should have its worktree removed (pass --force to override)")
    wt_path = registered_worktree(root, item_id)
    if wt_path is None:
        raise ValueError(f"no registered worktree for branch {branch_name(item_id)}")
    entries = worktree_entries(root)
    if Path(entries[0]["worktree"]).resolve() == wt_path:
        raise ValueError(f"nothing removed: {wt_path} is the main checkout")
    if any("locked" in e and Path(e["worktree"]).resolve() == wt_path for e in entries):
        raise ValueError(f"nothing removed: {wt_path} is locked (`git worktree unlock` lifts that)")
    prefix = _git(root, "rev-parse", "--show-prefix").stdout.strip()
    folder = wt_path / prefix
    home = question._checkouts(root)[1]

    # Everything that can stop the removal is looked at before anything is written.
    changed: list[str] = []
    others: list[str] = []
    plans: list[Path] = []
    untracked_remade = False
    if wt_path.is_dir():
        for side in filter(None, (folder, home)):
            _refuse_links_in_plans(side)
        if (folder / question.QUEUE_FILE).is_symlink() or (folder / question.QUEUE_FILE).exists():
            for side in filter(None, (folder, home)):
                _refuse_link(side, question.QUEUE_FILE)
        changed, others, untracked_remade = _inspect(wt_path, prefix)
        plans = _plans_to_move(wt_path, prefix, changed)
    if not force and (changed or others):
        found = [f"uncommitted changes: {', '.join(changed)}"] if changed else []
        found += [f"files that Git does not hold: {', '.join(others)}"] if others else []
        raise ValueError(f"nothing removed: {wt_path} holds " + "; and ".join(found) +
                         ". Commit or move out what somebody needs, or pass --force to delete it")
    if plans and home is None:
        raise ValueError(f"nothing removed: {folder / PLANS} holds plans and there is no main checkout to move them to")

    created: list[Path] = []
    done: list[str] = []
    try:
        moved = [_copy_plan(p, home, p.relative_to(folder), item_id, created) for p in plans]
        if moved:
            done.append(f"moved plans to {home}: {'; '.join(moved)}")
        questions = _rescue_questions(root, wt_path, folder.resolve())
        if questions:
            done.append(questions)
    except OSError as exc:
        _undo(created)
        raise ValueError(f"nothing removed: {exc}") from exc
    except BaseException:
        _undo(created)
        raise

    # Git refuses untracked caches too. After the look above that is safe to override, except with submodules.
    override = force or (untracked_remade and not changed and not others and not (wt_path / ".gitmodules").exists())
    try:
        res = _git(root, "worktree", "remove", *(["--force"] if override else []), str(wt_path))
        failure = (res.stderr.strip() or res.stdout.strip() or "git worktree remove failed") if res.returncode != 0 else ""
    except (OSError, subprocess.SubprocessError) as exc:
        failure = str(exc)
    if failure:
        kept = f". Already done, and the originals of the plans go only with the worktree: {'. '.join(done)}" if done else ""
        raise RuntimeError(f"{failure}{kept}")

    if changed:
        done.append(f"deleted uncommitted changes: {', '.join(changed)}")
    if others:
        done.append(f"deleted files that Git did not hold: {', '.join(others)}")
    branch = branch_name(item_id)
    if not branch_exists(root, item_id):
        result = f"removed worktree {wt_path}"
    elif _git(root, "branch", "-d", branch).returncode == 0:
        result = f"removed worktree {wt_path} and branch {branch}"
    else:
        result = (f"removed worktree {wt_path}; branch {branch} kept because it is not merged "
                  f"(merge it, then run: git branch -D {branch})")
    return "\n".join([result, *done])


def list_worktrees(root: Path) -> str:
    res = _git(root, "worktree", "list")
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "git worktree list failed")
    return res.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_create = sub.add_parser("create", help="create a sibling worktree for a work item")
    p_create.add_argument("item")
    p_create.add_argument("--path", help="custom worktree path (default: ../<repo>-<item-id>)")

    p_remove = sub.add_parser("remove", help="remove a work item's sibling worktree")
    p_remove.add_argument("item")
    p_remove.add_argument("--force", action="store_true", help="remove even if the item is not done, or delete uncommitted changes and files Git does not hold")

    sub.add_parser("list", help="list active git worktrees")

    args = ap.parse_args(argv)
    root = repo_root()
    try:
        if args.cmd == "create":
            print(create(root, args.item, args.path))
        elif args.cmd == "remove":
            print(remove(root, args.item, args.force))
        else:
            print(list_worktrees(root))
    except (ValueError, LookupError, OSError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
