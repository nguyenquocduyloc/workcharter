#!/usr/bin/env python3
"""Archive finished work items: the done and canceled ones.

Usage:
  python3 tools/archive_item.py <item-id>          archive one item (must be `done` or `canceled`)
  python3 tools/archive_item.py --sweep [--dry-run]
        archive every `done` or `canceled` item last updated more than DONE_ARCHIVE_DAYS ago

A sweep never rewrites an item. Idle items are not a status: check.py notes every active item that has not been
updated for STALE_DAYS.

Archived items move to work/archive/<year>/ (moved, never deleted; git keeps history).
"""
from __future__ import annotations

import argparse
import contextlib
import errno
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_indexes  # noqa: E402
from _lib import (  # noqa: E402
    DONE_ARCHIVE_DAYS, FrontMatterError, file_lock, find_item, iter_items, legacy_handoff, legacy_handoff_fix,
    parse_date, parse_front_matter, read_text, repo_root, today,
)

ARCHIVABLE = {"done", "canceled"}


def _fm(item):
    try:
        fm, _ = parse_front_matter(read_text(item.record)) if item.record.exists() else (None, "")
    except FrontMatterError:
        return {}
    return fm or {}


def _remove(path: Path) -> None:
    shutil.rmtree(path) if path.is_dir() else path.unlink()


def _move(src: Path, dest: Path) -> None:
    """Move in one step. Across file systems, delete the source only once the copy is whole."""
    try:
        os.rename(src, dest)
        return
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
    try:
        shutil.copytree(src, dest, symlinks=True) if src.is_dir() else shutil.copy2(src, dest)
    except BaseException:
        with contextlib.suppress(OSError):
            _remove(dest)
        raise
    try:
        _remove(src)
    except OSError as exc:
        raise OSError(f"{dest} is a whole copy, but {src} could not be removed ({exc.strerror or exc}); "
                      "delete what is left of it, then run python3 tools/sync_indexes.py") from exc


def archive(root: Path, item) -> str:
    year = (parse_date(_fm(item).get("created")) or today()).year
    dest_dir = root / "work" / "archive" / str(year)
    dest = dest_dir / item.path.name
    if os.path.lexists(dest):
        raise FileExistsError(f"{dest.relative_to(root)} already exists")
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
        _move(item.path, dest)
    except OSError as exc:
        with contextlib.suppress(OSError):
            dest_dir.rmdir()  # only an empty year folder goes
        raise OSError(f"could not archive {item.id}: {exc}") from exc
    return f"archived {item.id} -> {dest.relative_to(root).as_posix()}"


def _refuse_legacy(items) -> None:
    """An item folder from the earlier lifecycle has its record in handoff.md: say how to move it, never skip it."""
    problems = [legacy_handoff_fix(i) for i in items if legacy_handoff(i) and not _fm(i)]
    if problems:
        raise ValueError("\n".join(problems))


def sweep(root: Path, dry: bool, log: list[str]) -> None:
    """Add one line to `log` per archived item, so the caller still has them when a later item fails."""
    items = list(iter_items(root))
    _refuse_legacy(items)
    for item in items:
        fm = _fm(item)
        status, updated = str(fm.get("status", "")), parse_date(fm.get("updated"))
        if updated is None:
            continue
        if status in ARCHIVABLE and (today() - updated).days > DONE_ARCHIVE_DAYS:
            log.append(f"would archive {item.id}" if dry else archive(root, item))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("item", nargs="?")
    ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    root = repo_root()
    log: list[str] = []
    errors: list[str] = []
    try:
        with file_lock(root, "items"):
            try:
                if args.sweep:
                    sweep(root, args.dry_run, log)
                elif args.item:
                    item = find_item(root, args.item)
                    _refuse_legacy([item])
                    status = _fm(item).get("status")
                    if status not in ARCHIVABLE:
                        print(f"error: {item.id} is '{status}', only done or canceled items can be archived", file=sys.stderr)
                        return 2
                    log.append(f"would archive {item.id}" if args.dry_run else archive(root, item))
                else:
                    ap.error("give an item id or --sweep")
            except OSError as exc:
                errors.append(str(exc))
            if not args.dry_run and (log or not errors):  # what a stopped sweep archived stays archived
                try:
                    sync_indexes.write_outputs(root)
                except (OSError, ValueError) as exc:
                    errors.append(f"could not update the indexes: {exc}; fix that, then run python3 tools/sync_indexes.py")
    except (LookupError, OSError, ValueError) as exc:
        errors.append(str(exc))
    if log or not errors:
        print("\n".join(log) if log else "nothing to do")
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
