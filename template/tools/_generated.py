"""Which generated files a tool may write over: never one that holds somebody's edit. Standard library only.

A tool replaces a file of its own when it is missing, when Git holds exactly this version (the last commit, or the
index while a merge is open), when a tool wrote exactly this version last, or when Git lists it as not merged yet: then it holds both sides.
Everything else stays as it is, and the tool names it. Copier asks for a clean folder and then puts files together
itself, so in an update (`--update`) every file that the last commit has is replaced. `--force` skips the question.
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
    held = _blobs(root, [f"{prefix}:./{rel}" for rel in rels])
    return {name.removeprefix(f"{prefix}:./"): data for name, data in held.items()}


def _versions(root: Path, rel: str) -> list[bytes]:
    """What the file held in each commit that changed it, the newest 200."""
    log = _git(root, "log", "-200", "--full-history", "--format=%H", "--", f":(literal){rel}") or b""
    return list(_blobs(root, [f"{commit}:./{rel}" for commit in log.decode().split()]).values())


def _blobs(root: Path, names: list[str]) -> dict[str, bytes]:
    names = [name for name in names if "\n" not in name]
    out = _git(root, "cat-file", "--batch", stdin="".join(f"{name}\n" for name in names).encode())
    found: dict[str, bytes] = {}
    pos = 0
    for name in names if out else []:
        end = out.index(b"\n", pos)
        head = out[pos:end].split(b" ")
        pos = end + 1
        if len(head) == 3 and head[1] == b"blob":
            size = int(head[2])
            found[name] = out[pos:pos + size]
            pos += size + 1
    return found


def conflicted(root: Path, rel: str) -> bool:
    """Whether the file holds both sides of a merge, and Git holds them too, so that a tool may write over it."""
    path = root / rel
    if not path.is_file() or not _CONFLICT.search(data := path.read_bytes()):
        return False
    return bool(_git(root, "ls-files", "-u", "--", f":(literal){rel}")) or _in_git(root, "HEAD", [rel]).get(rel) == data


def edited(root: Path, rels: list[str], *known: dict[str, str], update: bool = False) -> set[str]:
    """Those of the existing files `rels` that hold somebody's edit. `known`: more lists of written hashes."""
    known = (_record(root), *known)
    if update:
        held = _in_git(root, "HEAD", rels)
        rels = [rel for rel in rels if rel not in held]
    open_: dict[str, bytes] = {}
    for rel in rels:
        try:
            data = (root / rel).read_bytes()
        except FileNotFoundError:
            continue
        hashes = {sha256_bytes(data), sha256_bytes(_lines(data))}
        if not hashes & {written.get(rel) for written in known} and not conflicted(root, rel):
            open_[rel] = data
    if not open_:
        return set()
    if _git(root, "rev-parse", "--git-dir") is None:
        return set(open_)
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


def _files_of(manifest: bytes) -> dict[str, str]:
    try:
        files = json.loads(manifest)["files"]
        return files if isinstance(files, dict) else {}
    except (KeyError, ValueError, TypeError, RecursionError):
        return {}


def manifest_in_head(root: Path, manifest: str) -> dict[str, str]:
    """What the last commit's `manifest` records: path -> hash."""
    return _files_of(_in_git(root, "HEAD", [manifest]).get(manifest, b""))


def earlier_manifests(root: Path, manifest: str) -> list[dict[str, str]]:
    """The same for the commits before. A clone where Git ignores the copies pulls a new manifest and keeps old copies."""
    return [_files_of(data) for data in _versions(root, manifest)]


def edited_in_head(root: Path, rels: list[str], hashes: dict[str, str]) -> set[str]:
    """Those of `rels` that the last commit holds with an edit: not as `hashes`, its own manifest, records them."""
    return {rel for rel, data in _in_git(root, "HEAD", rels).items()
            if hashes.get(rel, "") not in ("", sha256_bytes(data), sha256_bytes(_lines(data)))}


def unlike_source_in_head(root: Path, sources: dict[str, str]) -> set[str]:
    """Those of the copies (copy -> source) that the last commit holds with a text that their source never had."""
    held = _in_git(root, "HEAD", [*sources, *sorted(set(sources.values()))])
    unlike = {rel for rel, source in sources.items() if rel in held and _lines(held[rel]) != _lines(held.get(source, b""))}
    had = {source: {_lines(data) for data in _versions(root, source)} for source in {sources[rel] for rel in unlike}}
    return {rel for rel in unlike if _lines(held[rel]) not in had[sources[rel]]}


def as_in_head(root: Path, rels: list[str]) -> list[str]:
    """Those of `rels` whose file holds what the last commit holds, or that together with the other side of a merge."""
    return [rel for rel, data in _in_git(root, "HEAD", rels).items() if (root / rel).is_file()
            and (_lines((root / rel).read_bytes()) == _lines(data) or conflicted(root, rel))]


def replaced_line(rel: str, commit: str, source: str, why: str = "it held an edit of yours", what: str = "it") -> str:
    return f"replaced {rel}: {why}. See it with `git show {commit}:./{rel}`, and move {what} to {source}"


def note_written(root: Path, files: dict[str, bytes]) -> None:
    """Remember what was just written or found as the tool writes it, so that the next run knows its own files again."""
    hashes = {rel: sha256_bytes(data) for rel, data in files.items()}
    if hashes.items() <= _record(root).items():
        return
    with file_lock(root, "written"):
        record = _record(root) | hashes
        write_text(root / RECORD, json.dumps(record, indent=1, sort_keys=True) + "\n")
