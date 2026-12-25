#!/usr/bin/env python3
"""Change a work item and refresh work/ACTIVE.md.

Usage:
  python3 tools/transition.py <item-id-or-unique-fragment> [todo|doing|done]
        [--next "what happens next"] [--who NAME] [--pr LINK]

Only what you name changes, and `updated` is set. Any state may follow any other
(agents/protocols/lifecycle.md). --who is a person, a role or an agent, never a private session id.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_indexes  # noqa: E402
from _lib import (  # noqa: E402
    STATUSES, FrontMatterError, file_lock, find_item, parse_front_matter, read_text, repo_root, require_one_line,
    set_fm_value, today, write_text, yaml_scalar,
)


def transition(root: Path, query: str, status: str | None = None, next_step: str | None = None,
               who: str | None = None, pr: str | None = None) -> str:
    if status is not None and status not in STATUSES:
        raise ValueError(f"unknown status '{status}'; use one of: {', '.join(STATUSES)}")
    values = {}
    for key, flag, value in (("next", "--next", next_step), ("who", "--who", who), ("pull_request", "--pr", pr)):
        if value is not None:
            require_one_line(value, flag)
            values[key] = yaml_scalar(value.strip())
    if status is None and not values:
        raise ValueError("nothing to change: pass a status, or at least one of --next, --who, --pr")
    item = find_item(root, query)
    if not item.record.exists():
        raise FileNotFoundError(f"{item.id} has no brief.md")
    with file_lock(root, f"item-{item.id}"):
        try:
            text = read_text(item.record)
            fm, _ = parse_front_matter(text)
        except (FrontMatterError, UnicodeDecodeError) as exc:
            raise ValueError(f"{item.id}: cannot read the front matter: {exc}") from exc
        if not fm:
            raise ValueError(f"{item.id}: {item.record.name} has no front matter")
        if status is not None:
            text = set_fm_value(text, "status", status)
        for key, value in values.items():
            text = set_fm_value(text, key, value)
        text = set_fm_value(text, "updated", today().isoformat())
        write_text(item.record, text)
        sync_indexes.write_outputs(root)
    return f"{item.id}: {status or fm.get('status') or '?'}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("item")
    ap.add_argument("status", nargs="?", help="todo, doing or done; omit to keep it")
    ap.add_argument("--next", dest="next_step", help="what happens next")
    ap.add_argument("--who", help="a person, a role or an agent")
    ap.add_argument("--pr", help="link to the pull request")
    args = ap.parse_args(argv)
    try:
        print(transition(repo_root(), args.item, args.status, args.next_step, args.who, args.pr))
    except (LookupError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
