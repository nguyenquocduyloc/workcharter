#!/usr/bin/env python3
"""Copy canonical components and the two review tools into skills, or report drift with --check."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from _lib import SKILLS_DIR, file_lock, repo_root

COMPONENTS = Path("agents/components")
MANIFEST = COMPONENTS / "manifest.json"
COPY_DIR = Path("references/components")
KEBAB = r"[a-z0-9]+(?:-[a-z0-9]+)*"
COMPONENT_NAME = re.compile(rf"(?:{KEBAB}\.md|assets/{KEBAB}\.md|scripts/{KEBAB}\.py)")
# Tools a skill ships so it also runs on its own. This list is fixed: no manifest entry adds a source.
TOOL_SKILL = "orchestrate-work"
TOOL_COPIES = {
    "tools/review_tier.py": "scripts/review_tier.py",
    "tools/reviewed_files.py": "scripts/reviewed_files.py",
}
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


def pending_copy(root: Path, source: Path, destination: Path, data: bytes) -> list[tuple[Path, bytes, str]]:
    """The copy to write when `destination` is missing or differs from `data`."""
    target = plain_path(root, destination)
    try:
        existing = target.read_bytes() if target.is_file() else None
    except FileNotFoundError:
        existing = None
    if existing is None and target.exists():
        raise ValueError(f"{destination.as_posix()}: expected a regular file")
    return [(destination, data, source.as_posix())] if existing != data else []


def pending_tool_copies(root: Path) -> list[tuple[Path, bytes, str]]:
    folder = Path(SKILLS_DIR) / TOOL_SKILL
    if not plain_path(root, folder / "SKILL.md").is_file():
        return []  # no skill folder (a manifest entry that names the skill still fails)
    pending = []
    for name, local_path in TOOL_COPIES.items():
        source = Path(name)
        canonical = plain_path(root, source)
        if not canonical.is_file():
            raise ValueError(f"{name}: expected a regular tool file")
        pending += pending_copy(root, source, folder / local_path, canonical.read_bytes())
    return pending


def pending_copies(root: Path) -> list[tuple[Path, bytes, str]]:
    """Validate all inputs and return the missing or divergent copies."""
    manifest_path = plain_path(root, MANIFEST)
    if not manifest_path.is_file():
        raise ValueError("manifest must be a regular file")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(manifest, dict):
        raise ValueError("expected an object mapping component filenames to lists of skills")

    pending = []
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
            pending += pending_copy(root, source, folder / local_path, data)
    return pending + pending_tool_copies(root)


def sync(root: Path) -> None:
    plain_path(root, Path("work/.locks/sync-components.lock"))
    with file_lock(root, "sync-components"):
        for destination, data, _ in pending_copies(root):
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report missing or changed copies")
    args = parser.parse_args(argv)
    root = repo_root()
    try:
        if args.check:
            changes = pending_copies(root)
            for path, _, source in changes:
                print(f"{path.as_posix()}: differs from {source}; run tools/sync_components.py", file=sys.stderr)
            return int(bool(changes))
        sync(root)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"{MANIFEST.as_posix()}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
