#!/usr/bin/env python3
"""Create a work item: one file, work/items/<date>-<slug>.md, made from work/_templates/item.md.

Usage:
  python3 tools/new_item.py <slug words...> [--title "Human title"] [--who NAME] [--status STATUS] [--worktree]

--who is a person, a role or an agent (default: the orchestrator). --status is todo (default), doing or done.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_indexes  # noqa: E402
import worktree  # noqa: E402
from _lib import (  # noqa: E402
    DEFAULT_OWNER, STATUSES, apply_tokens, file_lock, iter_items, read_text, repo_root,
    require_one_line, slugify, today, write_text, yaml_scalar,
)


def _prepare(root: Path, slug: str, who: str | None, status: str) -> tuple[str, str, Path]:
    slug = slugify(slug)
    if not slug:
        raise ValueError("slug is empty after cleaning; use letters and digits")
    if status not in STATUSES:
        raise ValueError(f"unknown status '{status}'; use one of: {', '.join(STATUSES)}")
    who = who or DEFAULT_OWNER[status]
    require_one_line(who, "--who")
    tpl = root / "work" / "_templates" / "item.md"
    if not tpl.exists():
        raise FileNotFoundError(f"missing template {tpl.relative_to(root)}")
    return slug, who, tpl


def allocate_id(root: Path, slug: str) -> str:
    """Reserve the next item id without writing files, so a worktree can be created first."""
    slug = slugify(slug)
    if not slug:
        raise ValueError("slug is empty after cleaning; use letters and digits")
    with file_lock(root, "items"):
        existing = {i.id for i in iter_items(root)}
        base = f"{today().isoformat()}-{slug}"
        item_id, n = base, 2
        while item_id in existing:
            item_id, n = f"{base}-{n}", n + 1
        return item_id


def create(root: Path, slug: str, title: str | None, who: str | None = None, status: str = "todo",
           item_id: str | None = None) -> Path:
    slug, who, tpl = _prepare(root, slug, who, status)
    with file_lock(root, "items"):
        existing = {i.id for i in iter_items(root)}
        if item_id is None:
            base = f"{today().isoformat()}-{slug}"
            item_id, n = base, 2
            while item_id in existing:
                item_id, n = f"{base}-{n}", n + 1
        elif item_id in existing:
            raise ValueError(f"item '{item_id}' already exists")
        shown = title or slug.replace("-", " ").capitalize()
        tokens = {
            "__ID__": item_id,
            "__TITLE_YAML__": yaml_scalar(shown),
            "__TITLE__": shown,
            "__DATE__": today().isoformat(),
            "__WHO__": yaml_scalar(who),
            "__STATUS__": status,
        }
        target = root / "work" / "items" / f"{item_id}.md"
        write_text(target, apply_tokens(read_text(tpl), tokens))
        sync_indexes.write_outputs(root)
    return target


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("slug", nargs="+", help="short words describing the work")
    ap.add_argument("--title")
    ap.add_argument("--who", help="who has it: a person, a role or an agent")
    ap.add_argument("--status", default="todo", help="initial status: todo (default), doing or done")
    ap.add_argument("--worktree", action="store_true", help="also create a sibling git worktree on branch item/<id>")
    args = ap.parse_args(argv)
    root = repo_root()
    slug = " ".join(args.slug)
    try:
        if args.title:
            require_one_line(args.title, "--title")
        if args.worktree:
            _prepare(root, slug, args.who, args.status)
            item_id = allocate_id(root, slug)
            if worktree.branch_exists(root, item_id):
                raise ValueError(f"branch {worktree.branch_name(item_id)} already exists")
            wt_path = worktree.create_for_id(root, item_id)
            try:
                target = create(wt_path, slug, args.title, args.who, args.status, item_id=item_id)
            except Exception:
                worktree.discard(root, item_id)
                raise
            print(target)
            return 0
        target = create(root, slug, args.title, args.who, args.status)
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(target.relative_to(root).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
