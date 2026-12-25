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
    _BLOCK_RULE_RE, _LINK_DEF_RE, FM_RE, FrontMatterError, _code_spans, apply_tokens, file_lock, iter_markdown,
    markdown_prose, md_link_places, parse_front_matter, read_text, repo_root, resolve_link, set_fm_value, slugify,
    today, write_bytes, write_text, yaml_list, yaml_scalar,
)

NUM_RE = re.compile(r"^(\d{4})-.+\.md$")
HISTORY = ("CHANGELOG.md", "release-notes")  # with work/: files and folders that tell what was true at the time
CHANGED = "## What changed and why"
# A hand-kept table of superseded records in docs/decisions/README.md, up to its last row.
OLD_TABLE_RE = re.compile(r"^\| Record \| Title \| Superseded by \|\n\|[-:| ]+\|\n(?:\|.*(?:\n|\Z))*", re.M)
HEADING_RE = re.compile(r" {0,3}(##?)(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*")

ADR_REF_RE = re.compile(r"(?:adr-?)?(\d{1,4})", re.I)


def _parse_adr_num(raw: str) -> str:
    """Accept 3, 0003, ADR-0003 or adr3; reject anything else instead of guessing."""
    m = ADR_REF_RE.fullmatch(str(raw).strip())
    if not m:
        raise ValueError(f"invalid ADR number '{raw}'; use 3, 0003 or ADR-0003")
    return f"{int(m.group(1)):04d}"


def _records(d: Path) -> list[Path]:
    return [p for folder in (d, d / "superseded") if folder.is_dir() for p in folder.iterdir() if NUM_RE.match(p.name)]


def _is_history(root: Path, p: Path) -> bool:
    """Records, changelogs, release notes and work/ tell what was true then, so they keep the old number."""
    parts = p.relative_to(root).parts
    return p in _records(root / "docs" / "decisions") or parts[0] == "work" or any(part in HISTORY for part in parts)


def _relink(text: str, src: Path, at: Path, root: Path, old: Path, new: Path, relabel: bool) -> str:
    """`text` of the file `src` as it must read at `at`, with every link to `old` opening `new`.

    `relabel` also puts the new number in the visible text of those links, but not in code there."""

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

    links = md_link_places(text)
    spans: dict[int, tuple[int, str]] = {}  # start of a destination -> (end, replacement)
    names: dict[int, tuple[int, str]] = {}  # the same for numbers in visible text, and for code there, which stays
    for label, start, end in links:
        hit = resolve_link(src, text[start:end], root)
        spans[start] = (end, moved(text[start:end], hit))
        if relabel and hit == old.resolve():
            names |= {m.start(): (m.end(), new.name[:4])
                      for m in re.compile(rf"(?<!\d){old.name[:4]}(?!\d)").finditer(text, label, start)}
            names |= {label + a: (label + b, text[label + a:label + b]) for a, b in _code_spans(text[label:start])}
    expected = [spans[start][1] for _, start, _ in links]
    pieces, done = [], 0
    for start, (end, replacement) in sorted((names | spans).items()):
        if start >= done:  # else a number inside code or inside the path of an image
            pieces += [text[done:start], replacement]
            done = end
    text = "".join(pieces) + text[done:]
    if [text[start:end] for _, start, end in md_link_places(text)] != expected:
        raise ValueError(f"{src.relative_to(root)}: cannot rewrite its links to {old.name}; change them by hand first")
    return text


def _underlined(lines: list[str], prose: dict[int, str], i: int) -> int | None:
    """First line of the heading that line `i` underlines with --- or ===, or None when it is a rule or plain text."""
    if not re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", lines[i]):
        return None
    top = i
    while top - 1 in prose and not re.match(r" {0,3}#{1,6}(?:[ \t]|$)", lines[top - 1]) \
            and not _BLOCK_RULE_RE.fullmatch(lines[top - 1].strip()):
        top -= 1
        if len(prose[top]) != len(lines[top].expandtabs(4)):  # inside a list or a quote
            return None
    text = "".join(f"{line}\n" for line in lines[top:i])
    at = 0
    while (definition := _LINK_DEF_RE.match(text, at)) is not None:  # `[name]: path` lines are no heading
        at = definition.end()
    top += text.count("\n", 0, at)
    return top if top < i else None


def _without_reason(text: str, name: str) -> tuple[str, str]:
    """The record's front matter, and its text after the title without an old "What changed and why" section."""
    lines = text.split("\n")
    prose = {n - 1: content for n, content in markdown_prose(text)}
    first, cut, after = None, None, len(lines)
    for i in range(text.count("\n", 0, FM_RE.match(text).end()), len(lines)):
        head = HEADING_RE.fullmatch(lines[i]) if HEADING_RE.fullmatch(prose.get(i, "")) else None
        if first is None:
            first = i if head and head[1] == "#" else None
        elif cut is None:
            cut = i if head and f"{head[1]} {head[2]}" == CHANGED else None
        elif (top := i if head else _underlined(lines, prose, i)) is not None:
            after = top
            break
    if first is None:
        raise ValueError(f"{name}: no '# ' heading to put the new title in")
    rest = lines[first + 1:] if cut is None else lines[first + 1:cut] + lines[after:]
    return "".join(f"{line}\n" for line in lines[:first]), "\n".join(rest).lstrip("\n")


def _restate(root: Path, old: Path, new: Path, title: str, status: str, decider: str) -> dict[Path, str]:
    """The text of every file that changes when `new` restates `old`, the new and the moved record included."""
    moved = old.parent / "superseded" / old.name
    for p in (moved.parent, moved):
        if p.is_symlink():
            raise ValueError(f"{p.relative_to(root)} is a symlink; use the real file or folder")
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
             f"\n\n{rest}",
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
        history = _is_history(root, p)
        fixed = _relink(text, p, p, root, old, moved if history else new, not history)
        if index and (table := OLD_TABLE_RE.search(fixed)):
            name = str(fm.get("title") or "").replace("|", "\\|")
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
    if d.resolve() != root.resolve() / "docs" / "decisions":
        raise ValueError("docs/decisions is behind a symlink; use the real folder")
    with file_lock(root, "adr"):
        old, slug = None, None
        if supersedes:
            num = _parse_adr_num(supersedes)
            matches = list(d.glob(f"{num}-*.md"))
            if len(matches) != 1:
                raise ValueError(f"cannot find exactly one ADR numbered {num} in docs/decisions/")
            old = matches[0]
            if old.is_symlink():
                raise ValueError(f"{old.relative_to(root)} is a symlink; use the real file or folder")
            if not re.fullmatch(r"\d{4}(?:-[a-z0-9]+)+", old.stem):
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
        had_folder = (d / "superseded").exists()
        try:
            for p, text in texts.items():
                if p not in before:
                    added.append(p)
                crlf = b"\r\n" in before.get(p, before.get(old, b""))  # keep the line ends of the file
                write_text(p, text.replace("\n", "\r\n") if crlf else text)
            if old:
                old.unlink()
            if (root / "tools").is_dir():  # a repository without its own tools keeps its index by hand
                stale, orphans = sync_indexes.stale_outputs(root)
                added += [p for p in stale if not p.exists()]
                before |= {p: p.read_bytes() for p in (*stale, *orphans) if p not in before and p.exists()}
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
            raise
    return target


def _still_named(root: Path, supersedes: str) -> Iterator[str]:
    """`path:line` of each line outside the records and history that still names the old number."""
    num = _parse_adr_num(supersedes)
    skip = [f":(exclude){p}" for p in ("docs/decisions/[0-9]*", "docs/decisions/superseded", "CHANGELOG.md", "work")]
    skip.append(":(exclude,glob)**/release-notes/**")
    found = None
    with contextlib.suppress(OSError):
        r = subprocess.run(["git", "grep", "--untracked", "-nIwF", num, "--", ".", *skip], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        found = r.stdout.splitlines() if r.returncode < 2 else None
    if found is None:  # no Git: the Markdown files only
        found = [f"{p.relative_to(root).as_posix()}:{n}:{line}" for p in iter_markdown(root, include_templates=True)
                 if p.is_file() and not _is_history(root, p)
                 for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1)]
    moved = rf"superseded/{num}-"  # a link to the moved record, or its path, is right
    right = re.compile(rf"\[[^\[\]]*\]\((?=[^\s()]*{moved})|(?<![^\s(])[^\s(]*{moved}[^\s)]*")
    for path, n, line in (hit.split(":", 2) for hit in found if num in hit):
        if re.search(rf"\b{num}\b", right.sub("", line) if moved in line else line):
            yield f"{path}:{n}"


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
