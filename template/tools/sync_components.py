#!/usr/bin/env python3
"""Copy canonical components into skills, or report drift with --check.

A copy that somebody edited by hand is kept and named, never overwritten, unless --force is given.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import _generated
from _lib import SKILLS_DIR, file_lock, repo_root

COMPONENTS = Path("agents/components")
MANIFEST = COMPONENTS / "manifest.json"
COPY_DIR = Path("references/components")
KEBAB = r"[a-z0-9]+(?:-[a-z0-9]+)*"
COMPONENT_NAME = re.compile(rf"(?:{KEBAB}\.md|assets/{KEBAB}\.md|scripts/{KEBAB}\.py)")
SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def unique_keys(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate manifest key {key!r}")
        result[key] = value
    return result


def plain_path(root: Path, path: Path) -> Path:
    """Manifest paths must never follow symlinks, including directory aliases."""
    current = root
    for part in path.parts:
        current /= part
        if current.is_symlink():
            raise ValueError(f"{path.as_posix()} uses a symlink")
        if current != root / path and current.exists() and not current.is_dir():
            raise ValueError(f"{path.as_posix()}: a parent is not a directory")
    return current


def differs(root: Path, destination: Path, data: bytes) -> bool:
    """Whether `destination` is missing or differs from `data`."""
    target = plain_path(root, destination)
    try:
        existing = target.read_bytes() if target.is_file() else None
    except FileNotFoundError:
        existing = None
    if existing is None and target.exists():
        raise ValueError(f"{destination.as_posix()}: expected a regular file")
    return existing != data


def pending_copies(root: Path) -> list[tuple[Path, bytes, str]]:
    """The missing or divergent copies."""
    return [copy for copy in all_copies(root) if differs(root, copy[0], copy[1])]


def all_copies(root: Path) -> list[tuple[Path, bytes, str]]:
    """Validate all inputs and return every copy: its path, its bytes and its source."""
    if not (root / COMPONENTS).exists():  # a project may delete what it does not need
        return []
    manifest_path = plain_path(root, MANIFEST)
    if not manifest_path.is_file():
        raise ValueError("manifest must be a regular file")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(manifest, dict):
        raise ValueError("expected an object mapping component filenames to lists of skills")

    copies = []
    for name, consumers in sorted(manifest.items()):
        if not COMPONENT_NAME.fullmatch(name):
            raise ValueError(f"invalid component filename {name!r}; expected <name>.md, assets/<name>.md or scripts/<name>.py")
        if not isinstance(consumers, list) or not consumers:
            raise ValueError(f"{name}: expected a non-empty list of skill names")
        source = COMPONENTS / name
        canonical = plain_path(root, source)
        if not canonical.is_file():
            raise ValueError(f"{source.as_posix()}: expected a regular component file")
        data = canonical.read_bytes()
        seen = set()
        for skill in consumers:
            if not isinstance(skill, str) or len(skill) > 64 or not SKILL_NAME.fullmatch(skill):
                raise ValueError(f"{name}: invalid skill name {skill!r}")
            if skill in seen:
                raise ValueError(f"{name}: duplicate consumer {skill!r}")
            seen.add(skill)
            folder = Path(SKILLS_DIR) / skill
            if not plain_path(root, folder / "SKILL.md").is_file():
                raise ValueError(f"{name}: {folder.as_posix()}/SKILL.md is missing")
            local_path = Path(name) if "/" in name else COPY_DIR / name
            copies.append((folder / local_path, data, source.as_posix()))
    return copies


def note(root: Path) -> None:
    """Remember the copies that are like their source."""
    _generated.note_written(root, {path.as_posix(): data for path, data, _ in all_copies(root) if not differs(root, path, data)})


def sync(root: Path, force: bool = False) -> list[str]:
    """Write the missing and outdated copies. Returns a log of what was written and of what was kept."""
    plain_path(root, Path("work/.locks/sync-components.lock"))
    with file_lock(root, "sync-components"):
        copies = pending_copies(root)
        kept = set() if force else _generated.edited(root, [path.as_posix() for path, _, _ in copies])
        log = [_generated.kept_line(path.as_posix(), source) for path, _, source in copies if path.as_posix() in kept]
        sources = {path.as_posix(): source for path, _, source in copies if path.as_posix() not in kept}
        lost = _generated.unlike_source_in_head(root, {rel: sources[rel] for rel in _generated.as_in_head(root, list(sources))})
        commit = _generated.commit(root) if lost else ""
        for destination, data, source in copies:
            if destination.as_posix() in kept:
                continue
            target = plain_path(root, destination)
            target.parent.mkdir(parents=True, exist_ok=True)
            # Replacing preserves the exact source bytes and avoids partial writes.
            with NamedTemporaryFile(dir=target.parent, delete=False) as handle:
                tmp = Path(handle.name)
                try:
                    handle.write(data)
                    handle.close()
                    tmp.replace(target)
                finally:
                    tmp.unlink(missing_ok=True)
            log.append(_generated.replaced_line(destination.as_posix(), commit, source,
                                                 "in the last commit it differed from its source", "an edit of yours") if destination.as_posix() in lost else
                       f"wrote {destination.as_posix()}")
        note(root)
    return log


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report missing or changed copies")
    parser.add_argument("--force", action="store_true", help="also replace a copy that somebody edited")
    args = parser.parse_args(argv)
    root = repo_root()
    try:
        if args.check:
            changes = pending_copies(root)
            for path, _, source in changes:
                print(f"{path.as_posix()}: differs from {source}; run tools/sync_components.py", file=sys.stderr)
            return int(bool(changes))
        print("\n".join(sync(root, args.force)) or "copies already up to date")
    except (OSError, ValueError, RecursionError) as exc:
        print(f"{MANIFEST.as_posix()}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
