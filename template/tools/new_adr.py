#!/usr/bin/env python3
"""Create the next decision record in docs/decisions/, or restate an old one.

Usage:
  python3 tools/new_adr.py "Use PostgreSQL for storage" [--status proposed|accepted] [--decider NAME]
  python3 tools/new_adr.py ["New title"] --supersedes 0003 [--status proposed|accepted] [--decider NAME]

The number is allocated under a lock, so parallel agents never collide.
--supersedes starts the new record as a copy of the old one, with a new "What changed and why" section to fill
in instead of an old one, and moves the old record to docs/decisions/superseded/. Links to it then open the new
record. Links in other records, changelogs, release notes and work items tell history, so they follow the old
file. Only Markdown links are repaired, no HTML and no web addresses, and none in work/archive/ or work/HUMAN.md.
The command ends with the places that still name the old number: read those yourself.
A command that fails leaves every file as it was.
"""
from __future__ import annotations

import argparse
import contextlib
import os
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_indexes  # noqa: E402
from _lib import (  # noqa: E402
    FM_RE, FrontMatterError, _code_spans, apply_tokens, file_lock, iter_markdown, markdown_prose, md_link_places,
    parse_front_matter, read_text, repo_root, resolve_link, set_fm_value, slugify, today, write_bytes, write_text,
    yaml_list, yaml_scalar,
)

NUM_RE = re.compile(r"^(\d{4})-.+\.md$")
HISTORY = ("CHANGELOG.md", "release-notes")  # with work/: files and folders that tell what was true at the time
CHANGED = "## What changed and why"
# A hand-kept table of superseded records in docs/decisions/README.md, up to its last row.
OLD_TABLE_RE = re.compile(r"^\| Record \| Title \| Superseded by \|\n\|[-:| ]+\|\n(?:\|.*(?:\n|\Z))*", re.M)
HEADING_RE = re.compile(r" {0,3}(##?)(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*")
# A line that may underline a heading, open HTML or define a link or a footnote.
UNCLEAR_RE = re.compile(r" {0,3}(?:(?:=+|-+)[ \t]*$|<)|.*\]:")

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


def _without_reason(text: str, name: str) -> tuple[str, str, str]:
    """The record's front matter, its text after the title without an old "What changed and why" section, and a note
    on what happened to that section. It stays when a line in it makes its end unclear or defines a link."""
    lines = text.split("\n")
    prose = {n - 1: content for n, content in markdown_prose(text)}
    begin, heads = text.count("\n", 0, FM_RE.match(text).end()), []
    for i in range(begin, len(lines)):
        if HEADING_RE.fullmatch(prose.get(i, "")) and (head := HEADING_RE.fullmatch(lines[i])):
            heads.append((i, f"{head[1]} {head[2]}"))
    first = next((i for i, head in heads if head.startswith("# ")), None)
    if first is None:
        raise ValueError(f"{name}: no '# ' heading to put the new title in")
    if "".join(lines[begin:first]).strip():
        raise ValueError(f"{name}: text stands above its '# ' title; move it below first")
    top, rest, note = "".join(f"{line}\n" for line in lines[:first]), lines[first + 1:], ""
    cut = next((i for i, head in heads if i > first and head == CHANGED), None)
    if cut is not None:
        after = next((i for i, _ in heads if i > cut), len(lines))
        old = lines[cut:after]
        open_code = after == len(lines) and re.search("```|~~~", "\n".join(old))
        if open_code or any(UNCLEAR_RE.match(line) for line in old):
            note = (" The old section of this name is still below, because its end is unclear or it defines a link. "
                    "Delete what is out of date.")
        else:
            rest = lines[first + 1:cut] + lines[after:]
            end = f"`{lines[after].strip().replace('`', '')}`" if after < len(lines) else "the end of the file"
            note = f" The old section of this name, up to {end}, is left out."
    return top, "\n".join(rest).lstrip("\n"), note


def _with_line_ends(text: str, before: bytes) -> str:
    """`text` with the line ends of the file it comes from. When lines were added, all get the first one."""
    ends = re.findall(r"\r\n|\r|\n", before.decode("utf-8"))
    lines = text.split("\n")
    if len(ends) != len(lines) - 1:
        ends = ends[:1] * (len(lines) - 1) or ["\n"] * (len(lines) - 1)
    return "".join(map("".join, zip(lines, [*ends, ""])))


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
    top, rest, note = _without_reason(text, old.name)
    if note:
        print(f"{new.name}, What changed and why:{note}", file=sys.stderr)
    out = {
        new: f"{top}# {new.name[:4]}: {title}\n\n{CHANGED}\n\n"
             f"This record restates [ADR {old.name[:4]}](superseded/{old.name}) whole. "
             "_TODO: what changed, why, and who decided it when. Then bring the summary and the text below up to date."
             f"{note}_\n\n{rest}",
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
                write_text(p, _with_line_ends(text, before.get(p, before.get(old, b""))))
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
            except BaseException as exc:  # a second Ctrl-C too
                fix = f"put back {', '.join(p.name for p in before)}, " if before else ""
                raise OSError(f"could not undo the change: {str(exc) or type(exc).__name__}; {fix}delete "
                              f"{' and '.join(map(str, added))}, then run python3 tools/sync_indexes.py") from exc
            if not had_folder:
                with contextlib.suppress(OSError):
                    (d / "superseded").rmdir()
            raise
    return target


def _still_named(root: Path, supersedes: str) -> Iterator[str]:
    """`path:line` of each line outside the records and history that still names the old number."""
    num = _parse_adr_num(supersedes)
    skip = [f":(exclude){p}" for p in ("docs/decisions/[0-9]*", "docs/decisions/superseded", "work")]
    skip += [f":(exclude,glob)**/{p}" for p in ("CHANGELOG.md", "release-notes/**")]
    name = rf"((^|[^0-9A-Za-z_]){num}|adr[-_ ]?0*{int(num)})([^0-9A-Za-z_]|$)"  # 0003, ADR 3, adr_0003
    found = None
    with contextlib.suppress(OSError):  # LC_ALL=C, else Git skips lines that are not UTF-8
        r = subprocess.run(["git", "grep", "--untracked", "-nIiE", name, "--", ".", *skip], cwd=root,
                           env={**os.environ, "LC_ALL": "C"}, capture_output=True)
        found = r.stdout.decode("utf-8", "replace").split("\n")[:-1] if r.returncode < 2 else None
    if found is None:  # no Git: the Markdown files only
        found = []
        for p in iter_markdown(root, include_templates=True):
            if p.is_file() and not _is_history(root, p):
                with contextlib.suppress(OSError):  # a file nobody may read
                    found += [f"{p.relative_to(root).as_posix()}:{n}:{line}"
                              for n, line in enumerate(p.read_bytes().decode("utf-8", "replace").split("\n"), 1)]
    moved = rf"superseded/{num}-"  # a link to the moved record, or its path, is right
    right = re.compile(rf"\[[^\[\]]*\]\((?=[^\s()]*{moved})|(?<![^\s(])[^\s(]*{moved}[^\s)]*")
    for path, n, line in (hit.split(":", 2) for hit in found):
        if re.search(name, right.sub("", line) if moved in line else line, re.I):
            yield f"{path}:{n}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("title", nargs="?", help="may be left out with --supersedes, to keep the old title")
    ap.add_argument("--status", default="proposed")
    ap.add_argument("--supersedes")
    ap.add_argument("--decider", default="agent", help="who really chose; leave it out when you did")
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
