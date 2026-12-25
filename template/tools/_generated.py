"""Which generated files a tool may write over: never one that holds somebody's edit. Standard library only.

A tool replaces a file of its own when it is missing, when Git holds exactly this version (the last commit, or the
index while a merge is open), when a tool wrote exactly this version last, or when Git lists it as not merged yet: then it holds both sides.
Everything else stays as it is, and the tool names it. `force` skips the question: Copier uses it in the clean
folder that it updates.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from _lib import file_lock, sha256_bytes, write_text

RECORD = "work/.locks/written.json"  # ignored by Git: what the tools wrote last in this folder, path -> hash
_CONFLICT = re.compile(rb"^<{7} .*^>{7} ", re.M | re.S)


def kept_line(rel: str, source: str) -> str:
    return f"kept: {rel} was edited by hand. Move the change to {source}, then delete the copy."


def _record(root: Path) -> dict[str, str]:
    try:
        data = json.loads((root / RECORD).read_bytes())
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _git(root: Path, *args: str, stdin: bytes = b"") -> bytes | None:
    try:
        r = subprocess.run(["git", "-C", str(root), *args], input=stdin, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def _lines(data: bytes) -> bytes:
    """Git on Windows may write other line ends into the folder than it holds: that is nobody's edit."""
    return data.replace(b"\r\n", b"\n")


def _in_git(root: Path, prefix: str, rels: list[str]) -> dict[str, bytes]:
    """The content Git holds for each path at `prefix` (`HEAD`, or empty for the index)."""
    rels = [r for r in rels if "\n" not in r]
    out = _git(root, "cat-file", "--batch", stdin="".join(f"{prefix}:./{r}\n" for r in rels).encode())
    found: dict[str, bytes] = {}
    pos = 0
    for rel in rels if out else []:
        end = out.index(b"\n", pos)
        head = out[pos:end].split(b" ")
        pos = end + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            found[rel] = out[pos:pos + size]
            pos += size + 1
    return found


def conflicted(root: Path, rel: str) -> bool:
    """Whether the file holds both sides of a merge, and Git holds them too, so that a tool may write over it."""
    path = root / rel
    if not path.is_file() or not _CONFLICT.search(data := path.read_bytes()):
        return False
    return bool(_git(root, "ls-files", "-u", "--", f":(literal){rel}")) or _in_git(root, "HEAD", [rel]).get(rel) == data


def edited(root: Path, rels: list[str], known: dict[str, str] | None = None) -> set[str]:
    """Those of the existing files `rels` that hold somebody's edit. `known` is one more list of written hashes."""
    record = _record(root)
    open_: dict[str, bytes] = {}
    for rel in rels:
        try:
            data = (root / rel).read_bytes()
        except FileNotFoundError:
            continue
        hashes = {sha256_bytes(data), sha256_bytes(_lines(data))}
        if not hashes & {record.get(rel), (known or {}).get(rel)} and not conflicted(root, rel):
            open_[rel] = data
    if not open_:
        return set()
    if _git(root, "rev-parse", "--git-dir") is None:
        return {rel for rel in open_ if rel in record or rel in (known or {})}  # else nobody can tell: write it
    versions = ["HEAD"]
    if _git(root, "rev-parse", "-q", "--verify", "MERGE_HEAD") is not None:
        versions.append("")
    for version in versions:
        held = _in_git(root, version, list(open_))
        open_ = {rel: data for rel, data in open_.items() if rel not in held or _lines(held[rel]) != _lines(data)}
    return set(open_)


def commit(root: Path) -> str:
    """The name of the last commit, which stays right after the next one."""
    return (_git(root, "rev-parse", "--short", "HEAD") or b"HEAD").decode().strip()


def edited_in_head(root: Path, rels: list[str], manifest: str) -> set[str]:
    """Those of `rels` that the last commit holds with an edit: not as its own `manifest` records them."""
    held = _in_git(root, "HEAD", [manifest, *rels])
    try:
        hashes = json.loads(held.pop(manifest))["files"]
        return {rel for rel, data in held.items() if hashes.get(rel, "") not in ("", sha256_bytes(data), sha256_bytes(_lines(data)))}
    except (KeyError, ValueError, AttributeError, TypeError, RecursionError):
        return set()


def note_written(root: Path, files: dict[str, bytes]) -> None:
    """Remember what was just written, so that the next run knows its own files again."""
    if not files:
        return
    with file_lock(root, "written"):
        record = _record(root) | {rel: sha256_bytes(data) for rel, data in files.items()}
        write_text(root / RECORD, json.dumps(record, indent=1, sort_keys=True) + "\n")
