#!/usr/bin/env python3
"""Print the lowest review tier that the project's path list allows for a change.

Usage, from inside the repository under review, naming this file by its own path:

    python3 -I -B PATH/review_tier.py [--base REF] [--head REF] [--sensitive FILE] [--json]

Reads the changed files of `<base>...<head>` (the changes on the head since it left the base) from git. Defaults:
`--base origin/main`, `--head HEAD`, and the list in `.github/sensitive-paths.txt` when the repository has one,
else `agents/sensitive-paths.txt`. Exit code 0 prints the result; 2 means a usage, list or git error.

A listed file gives the floor Tier 2. A renamed file is judged by its old and its new name. Nothing else counts: not
the size, not the kind of file, not a deletion. Without a listed file there is no floor: what a mistake could cost
decides (`agents/components/review-tiers.md`). An empty list means that no file has a floor.

The list has one pattern per line; `#` starts a comment. A pattern without `*` that ends in `/` covers the folder;
one without `*` is an exact path. `*` stays inside one folder, `**` crosses folders, and a pattern with `*` that ends
in `/` covers the folder too. A line that starts with `!` takes a path out again: within a part, the last line that fits
decides. The line `[one look]` starts the second part, the files that steer agents: where agents merge they need at
least Tier 1. The merge script applies that part, and for `AGENTS.md` it compares only the limits. Any other part is
an error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# The minimum Python of the project tools' _lib module, repeated so this file runs on its own. A test ties the two numbers.
MIN_PYTHON = (3, 13)
if sys.version_info < MIN_PYTHON:
    sys.stderr.write(
        f"error: these tools need Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer; this is Python "
        f"{sys.version.split()[0]} ({sys.executable}). Run them with a newer Python, for example: "
        f"uv run --python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} python {sys.argv[0] or __file__}. "
        f"If this appeared during `copier copy`, start Copier with that Python: "
        f"uvx --python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} copier copy <template> <folder>\n")
    raise SystemExit(2)

DEFAULT_SENSITIVE = (".github/sensitive-paths.txt", "agents/sensitive-paths.txt")
GIT_TIMEOUT = 120
TOP, ONE_LOOK = "top", "one look"  # the two parts of a list


class ReviewTierError(ValueError):
    """A usage, list or git error: the floor cannot be computed."""


# ----------------------------------------------------------------- patterns
def parse_patterns(text: str) -> list[str]:
    """The lines of a path list: comments and blank lines dropped, whitespace trimmed."""
    lines = (line.split("#", 1)[0].strip() for line in text.removeprefix("\ufeff").splitlines())
    return [line for line in lines if line]


def parse_list(text: str) -> dict[str, list[str]]:
    """The patterns of both parts. An unknown part is an error, so a mistyped one cannot switch its lines off."""
    parts: dict[str, list[str]] = {TOP: [], ONE_LOOK: []}
    part = TOP
    for line in parse_patterns(text):
        if line.startswith("[") and line.endswith("]"):
            part = " ".join(line[1:-1].lower().split())
            if part != ONE_LOOK:
                raise ReviewTierError(f"the path list has the unknown part {line}; possible: [{ONE_LOOK}]")
        else:
            parts[part].append(line)
    return parts


def matches(pattern: str, path: str) -> bool:
    """Does one pattern, without its `!`, fit the path? Walks the pattern once, so no list makes it slow."""
    if "*" not in pattern:
        return path.startswith(pattern) if pattern.endswith("/") else path == pattern
    ends = {0}  # every place in the path that the pattern read so far can reach
    for token in re.split(r"(\*\*|\*)", pattern):
        if token == "**":
            ends = set(range(min(ends), len(path) + 1))
        elif token == "*":
            reached: set[int] = set()
            for start in sorted(ends):
                if start not in reached:
                    slash = path.find("/", start)
                    reached.update(range(start, (len(path) if slash < 0 else slash) + 1))
            ends = reached
        else:
            ends = {start + len(token) for start in ends if path.startswith(token, start)}
        if not ends:
            return False
    return pattern.endswith("/") or len(path) in ends


def listed(patterns: list[str], path: str) -> bool:
    """Is the path on this part of the list? The last pattern that fits decides."""
    for pattern in reversed(patterns):
        if matches(pattern.removeprefix("!"), path):
            return not pattern.startswith("!")
    return False


# --------------------------------------------------------------------- floor
def compute_floor(paths, parts: dict[str, list[str]]) -> dict:
    """The floor of a set of changed paths, old names included, and the files behind it. Pure: no git, no files."""
    names = sorted(set(paths))
    top = [path for path in names if listed(parts[TOP], path)]
    return {"tier": 2 if top else None, "sensitive": top,
            "one_look": [path for path in names if listed(parts[ONE_LOOK], path)]}


def shown(names: list[str], limit: int = 6) -> str:
    """The first few names, then a count. File names are untrusted: one with control characters is quoted."""
    text = ", ".join(name if name.isprintable() else ascii(name) for name in names[:limit])
    return text + (f" and {len(names) - limit} more" if len(names) > limit else "")


def render(result: dict) -> str:
    """The human-readable report."""
    if result["tier"] is None:
        out = ["No floor. Name the tier by what a mistake could cost."]
    else:
        out = [f"At least Tier {result['tier']}, listed: {shown(result['sensitive'])}"]
    if result["one_look"]:
        out.append(f"Steer agents: {shown(result['one_look'])}. Where agents merge, at least Tier 1; for AGENTS.md "
                   "only when its limits changed.")
    out.append(f"Deleted files: {len(result['deleted'])} of {result['files']} changed")
    return "\n".join(out)


# ---------------------------------------------------------------------- git
def _git(root: Path, *args: str) -> bytes:
    try:
        proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=GIT_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReviewTierError(f"cannot run git: {exc}") from exc
    if proc.returncode != 0:
        detail = proc.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ReviewTierError(f"git {' '.join(args[:2])} failed: {detail[0] if detail else 'no message'}")
    return proc.stdout


def _fields(raw: bytes) -> list[str]:
    parts = raw.decode("utf-8", "surrogateescape").split("\0")
    return parts[:-1] if parts and parts[-1] == "" else parts


def parse_name_status(raw: bytes) -> list[tuple[str, str, str | None]]:
    """(status letter, path, previous path) from `git diff --name-status -z`."""
    out: list[tuple[str, str, str | None]] = []
    fields = _fields(raw)
    index = 0
    while index < len(fields):
        code = fields[index]
        index += 1
        width = 2 if code[:1] in ("R", "C") else 1
        if index + width > len(fields):
            raise ReviewTierError(f"cannot parse the name-status record {code!r}")
        if width == 2:
            out.append((code[0], fields[index + 1], fields[index]))
        else:
            out.append((code[0], fields[index], None))
        index += width
    return out


def changed_files(root: Path, base: str, head: str) -> list[tuple[str, str, str | None]]:
    for ref in (base, head):
        if ref.startswith("-") or not ref:
            raise ReviewTierError(f"{ref!r} is not a git revision")
    # Two branches that took in each other's work have several best common commits, and a file can equal the one and
    # still change the base branch. So the change is compared with each of them.
    common = _git(root, "merge-base", "--all", base, head).decode("ascii").split()
    return sorted({change for commit in common for change in parse_name_status(
        _git(root, "diff", "--name-status", "-z", "-M", commit, head, "--"))}, key=lambda change: (change[1], change[0], change[2] or ""))


def _toplevel(start: Path) -> Path:
    return Path(_git(start, "rev-parse", "--show-toplevel").decode("utf-8", "surrogateescape").strip())


def _sensitive_file(root: Path, given: str | None) -> Path:
    if given:
        path = Path(given)
        path = path if path.is_absolute() else Path.cwd() / path
        if not path.is_file():
            raise ReviewTierError(f"the sensitive-path list {given} does not exist")
        return path
    for name in DEFAULT_SENSITIVE:
        if (root / name).is_file():
            return root / name
    raise ReviewTierError(f"no sensitive-path list: pass --sensitive FILE, or add {' or '.join(DEFAULT_SENSITIVE)}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="origin/main", help="the branch the change is compared with (default origin/main)")
    ap.add_argument("--head", default="HEAD", help="the commit holding the change (default HEAD)")
    ap.add_argument("--sensitive", help="file listing sensitive paths (default .github/sensitive-paths.txt, "
                                        "else agents/sensitive-paths.txt)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args(argv)
    try:
        root = _toplevel(Path(os.environ.get("REPO_ROOT") or Path.cwd()))
        parts = parse_list(_sensitive_file(root, args.sensitive).read_text(encoding="utf-8"))
        changes = changed_files(root, args.base, args.head)
    except (ReviewTierError, OSError, UnicodeDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result = compute_floor([name for _, path, old in changes for name in (path, old) if name], parts)
    result.update(files=len(changes), deleted=[path for status, path, _ in changes if status == "D"],
                  base=args.base, head=args.head)
    print(json.dumps(result, indent=2) if args.json else render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
