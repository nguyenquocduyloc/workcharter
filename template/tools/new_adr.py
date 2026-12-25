#!/usr/bin/env python3
"""Create the next decision record in docs/decisions/, or restate an old one.

Usage:
  python3 tools/new_adr.py "Use PostgreSQL for storage" [--status proposed|accepted] [--decider NAME]
  python3 tools/new_adr.py ["New title"] --supersedes 0003 [--status proposed|accepted] [--decider NAME]

The number is allocated under a lock, so parallel agents never collide.
--supersedes starts the new record as a copy of the old one, with a "What changed and why" section to fill
in, and moves the old one to docs/decisions/superseded/. Links to the old record then open the new one. Links
in other records, changelogs, release notes and work items tell history, so they follow the old file.
The command ends with the places that still name the old number: read those yourself.
A command that fails leaves every file as it was.
"""
from __future__ import annotations

import argparse
import contextlib
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_indexes  # noqa: E402
from _lib import (  # noqa: E402
    FM_RE, FrontMatterError, apply_tokens, file_lock, iter_markdown, markdown_prose, md_link_places, parse_front_matter,
    read_text, repo_root, resolve_link, set_fm_value, slugify, today, write_bytes, write_text, yaml_list,
    yaml_scalar,
)

NUM_RE = re.compile(r"^(\d{4})-.+\.md$")
HISTORY = ("CHANGELOG.md", "release-notes")  # with work/: files and folders that tell what was true at the time
CHANGED = "## What changed and why"
# A hand-kept table of superseded records in docs/decisions/README.md, up to its last row.
OLD_TABLE_RE = re.compile(r"^\| Record \| Title \| Superseded by \|\n\|[-:| ]+\|\n(?:\|.*(?:\n|\Z))*", re.M)
# `[name]: path`, but no footnote.
REF_LINK_RE = re.compile(r"[ \t>]*\[(?!\^)[^\]]+\]:[ \t]*(?:\n[ \t>]*)?(<[^>\n]+>|[^\s<]\S*)")

ADR_REF_RE = re.compile(r"(?:adr-?)?(\d{1,4})", re.I)


def _parse_adr_num(raw: str) -> str:
    """Accept 3, 0003, ADR-0003 or adr3; reject anything else instead of guessing."""
    m = ADR_REF_RE.fullmatch(str(raw).strip())
    if not m:
        raise ValueError(f"invalid ADR number '{raw}'; use 3, 0003 or ADR-0003")
    return f"{int(m.group(1)):04d}"


def _records(d: Path) -> list[Path]:
    return [p for folder in (d, d / "superseded") if folder.is_dir() for p in folder.iterdir() if NUM_RE.match(p.name)]


def _relink(text: str, src: Path, at: Path, root: Path, old: Path, new: Path, relabel: bool) -> str:
    """`text` of the file `src` as it must read at `at`, with every link to `old` opening `new`.

    `relabel` also puts the new number in the text of those links."""
    line_starts = [0] + [m.end() for m in re.finditer("\n", text)]
    spans: dict[int, tuple[int, str]] = {}  # start -> (end, replacement)

    def moved(dest: str, hit: Path | None) -> str:
        angle = dest.startswith("<")
        path, tail = re.fullmatch(r"([^?#]*)(.*)", dest[1:-1] if angle else dest, re.S).groups()
        if hit == old.resolve():
            goal = new.relative_to(root).as_posix()
        elif hit is None or src.parent == at.parent or path.startswith("/"):
            return dest
        else:
            goal = posixpath.normpath(posixpath.join(src.parent.relative_to(root).as_posix(), path))
        if path.startswith("/"):
            fixed = "/" + goal
        else:
            fixed = posixpath.relpath(goal, at.parent.relative_to(root).as_posix())
            fixed += "/" if path.endswith("/") else ""
        return f"<{fixed}{tail}>" if angle else fixed + tail

    for start in (line_starts[n - 1] for n, _ in markdown_prose(text)):
        m = REF_LINK_RE.match(text, start)
        hit = resolve_link(src, m[1], root) if m else None
        if hit and hit.exists():
            spans[m.start(1)] = (m.end(1), moved(m[1], hit))
    links = [(opener, at, dest, resolve_link(src, dest, root)) for opener, at, dest in md_link_places(text)]
    expected = [moved(dest, hit) for _, _, dest, hit in links]
    for (opener, start, dest, hit), fixed in zip(links, expected):
        spans[start] = (start + len(dest), fixed)
        if relabel and hit == old.resolve():
            for m in re.compile(rf"(?<!\d){old.name[:4]}(?!\d)").finditer(text, opener, start):
                if not any(at <= m.start() < at + len(inner) for _, at, inner, _ in links):  # an image in the label
                    spans[m.start()] = (m.end(), new.name[:4])
    for start, (end, replacement) in sorted(spans.items(), reverse=True):
        text = text[:start] + replacement + text[end:]
    if [dest for _, _, dest in md_link_places(text)] != expected:
        raise ValueError(f"{src.relative_to(root)}: cannot rewrite its links to {old.name}; change them by hand first")
    return text


def _without_reason(text: str, title: str) -> tuple[str, str]:
    """The record's front matter, and its text after the title without an old "What changed and why" section."""
    start = text.count("\n", 0, FM_RE.match(text).end())
    lines = re.findall(r"[^\n]*\n|[^\n]+", text)
    heads = [n - 1 for n, _ in markdown_prose(text) if n > start and re.match(r"##? ", lines[n - 1])]
    first = next((n for n in heads if lines[n].startswith("# ")), None)
    if first is None:
        raise ValueError(f"{title}: no '# ' heading to put the new title in")
    cut = next((n for n in heads if n > first and lines[n].rstrip() == CHANGED), len(lines))
    after = next((n for n in heads if n > cut), len(lines))
    return "".join(lines[:first]), "".join(lines[first + 1:cut] + lines[after:])


def _restate(root: Path, old: Path, new: Path, title: str, status: str, decider: str) -> dict[Path, str]:
    """The text of every file that changes when `new` restates `old`, the new and the moved record included."""
    moved = old.parent / "superseded" / old.name
    for p in (old.parent, old, moved.parent, moved):
        if p.is_symlink():
            raise ValueError(f"{p.relative_to(root)} is a symlink; restate the record where the file really is")
    if moved.exists() or (moved.parent.exists() and not moved.parent.is_dir()):
        raise ValueError(f"{(moved if moved.exists() else moved.parent).relative_to(root)} already exists")
    try:
        text = read_text(old)
        fm, _ = parse_front_matter(text)
        past = set_fm_value(set_fm_value(text, "status", "superseded"), "superseded_by", yaml_list([new.name[:4]]))
    except (FrontMatterError, UnicodeDecodeError) as exc:
        raise ValueError(f"{old.name}: {exc}") from exc
    if fm.get("superseded_by") or fm.get("status") == "superseded":
        raise ValueError(f"{old.name} is already superseded by {fm.get('superseded_by') or '?'}; restate that record")
    if fm.get("status") not in ("accepted", "proposed"):
        print(f"warning: {old.name} was '{fm.get('status')}', not accepted", file=sys.stderr)
    for key, value in (("title", yaml_scalar(title)), ("status", status), ("date", today().isoformat()),
                       ("decision_makers", yaml_scalar(decider)), ("supersedes", yaml_list([old.name[:4]]))):
        text = set_fm_value(text, key, value)
    text = _relink(text, old, new, root, old, new, True)
    top, rest = _without_reason(text, old.name)
    out = {
        new: f"{top}# {new.name[:4]}: {title}\n\n{CHANGED}\n\n"
             f"This record restates [ADR {old.name[:4]}](superseded/{old.name}) whole. "
             "_TODO: what changed, why, and who decided it when. Then bring the summary and the text below up to date._"
             f"\n\n{rest.lstrip()}",
        moved: _relink(past, old, moved, root, old, moved, False),
    }
    for p in iter_markdown(root, include_templates=True):
        try:
            text = read_text(p)
        except (OSError, UnicodeDecodeError):
            continue
        index = p == old.parent / "README.md"
        if p == old or p.is_symlink() or not (index or old.name[:4] in text):
            continue
        parts = p.relative_to(root).parts
        history = p in _records(old.parent) or parts[0] == "work" or any(part in HISTORY for part in parts)
        fixed = _relink(text, p, p, root, old, moved if history else new, not history)
        if index and (table := OLD_TABLE_RE.search(fixed)):
            name = str(fm.get("title", "")).replace("|", "\\|")
            row = f"| [{old.name[:4]}](superseded/{old.name}) | {name} | [{new.name[:4]}]({new.name}) |\n"
            rows = re.compile(r"^\| \[(\d{4})\]", re.M).finditer(fixed, table.start(), table.end())
            at = next((m.start() for m in rows if m[1] > old.name[:4]), table.end())
            fixed = fixed[:at] + ("" if fixed[:at].endswith("\n") else "\n") + row + fixed[at:]
        if fixed != text:
            out[p] = fixed
    return out


def create(root: Path, title: str | None, status: str, supersedes: str | None, decider: str) -> Path:
    if status not in ("proposed", "accepted"):
        raise ValueError("--status must be proposed or accepted for a new ADR")
    d = root / "docs" / "decisions"
    tpl = root / "docs" / "_templates" / "adr.md"
    if not d.is_dir() or not (supersedes or tpl.exists()):
        raise FileNotFoundError("docs/decisions/ or docs/_templates/adr.md is missing")
    with file_lock(root, "adr"):
        old, slug = None, None
        if supersedes:
            num = _parse_adr_num(supersedes)
            matches = list(d.glob(f"{num}-*.md"))
            if len(matches) != 1:
                raise ValueError(f"cannot find exactly one ADR numbered {num} in docs/decisions/")
            old = matches[0]
            if not re.fullmatch(r"[a-z0-9-]+", old.stem):
                raise ValueError(f"{old.name}: rename the file to NNNN-kebab-title.md first")
            if title is None:
                try:
                    title = str((parse_front_matter(read_text(old))[0] or {}).get("title") or "")
                except (FrontMatterError, UnicodeDecodeError) as exc:
                    raise ValueError(f"{old.name}: {exc}") from exc
                slug = old.stem[5:]  # the same title keeps the same file name
        title = (title or "").strip()
        slug = slug or slugify(title)
        if not title or not slug:
            raise ValueError("title is empty after cleaning")
        number = f"{max((int(p.name[:4]) for p in _records(d)), default=-1) + 1:04d}"
        target = d / f"{number}-{slug}.md"
        if old:
            texts = _restate(root, old, target, title, status, decider)
        else:
            text = apply_tokens(read_text(tpl), {
                "__NUMBER__": number, "__TITLE_YAML__": yaml_scalar(title), "__TITLE__": title,
                "__DATE__": today().isoformat(), "__STATUS__": status, "__DECIDER__": yaml_scalar(decider),
            })
            texts = {target: set_fm_value(text, "supersedes", "[]")}
        before = {p: p.read_bytes() for p in (*texts, *([old] if old else [])) if p.exists()}
        added: list[Path] = []
        had_folder, synced = (d / "superseded").exists(), False
        try:
            for p, text in texts.items():
                if p not in before:
                    added.append(p)
                crlf = b"\r\n" in before.get(p, before.get(old, b""))  # keep the line ends of the file
                write_text(p, text.replace("\n", "\r\n") if crlf else text)
            if old:
                old.unlink()
            if (root / "tools").is_dir():  # a repository without its own tools keeps its index by hand
                synced = True
                sync_indexes.write_outputs(root)
        except BaseException:  # all or nothing, also on Ctrl-C
            try:
                for p, data in before.items():
                    if not p.exists() or p.read_bytes() != data:
                        write_bytes(p, data)
                for p in added:
                    p.unlink(missing_ok=True)
            except OSError as exc:
                fix = f"put back {', '.join(p.name for p in before)}, " if before else ""
                raise OSError(f"could not undo the change: {exc}; {fix}delete {' and '.join(map(str, added))}, "
                              "then run python3 tools/sync_indexes.py") from exc
            if not had_folder:
                with contextlib.suppress(OSError):
                    (d / "superseded").rmdir()
            if synced:
                with contextlib.suppress(OSError, ValueError):
                    sync_indexes.write_outputs(root)
            raise
    return target


def _still_named(root: Path, supersedes: str) -> Iterator[str]:
    """`path:line` of each tracked line outside the records and history that still names the old number."""
    num = _parse_adr_num(supersedes)
    skip = [f":(exclude){p}" for p in ("docs/decisions/[0-9]*", "docs/decisions/superseded", "CHANGELOG.md", "work")]
    skip.append(":(exclude,glob)**/release-notes/**")
    try:
        r = subprocess.run(["git", "grep", "-nIwF", num, "--", ".", *skip], cwd=root, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
    except OSError:  # no git
        return
    for line in r.stdout.splitlines():
        if f"superseded/{num}-" not in line:
            yield ":".join(line.split(":", 2)[:2])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("title", nargs="?", help="may be left out with --supersedes, to keep the old title")
    ap.add_argument("--status", default="proposed")
    ap.add_argument("--supersedes")
    ap.add_argument("--decider", default="human")
    args = ap.parse_args(argv)
    if args.title is None and not args.supersedes:
        ap.error("give a title")
    root = repo_root()
    try:
        print(create(root, args.title, args.status, args.supersedes, args.decider).relative_to(root).as_posix())
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.supersedes and (places := list(_still_named(root, args.supersedes))):
        print("still names the old record:\n  " + "\n  ".join(places), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
