"""Shared helpers for the repo tooling. Standard library only (Python 3.13+).

Design rules for everything in tools/:
- No third-party dependencies, so an agent can always just run `python3 tools/<x>.py`.
- Deterministic output, quiet on success, non-zero exit code on failure.
- Functions take `root` explicitly so tests can run against temporary trees.
"""
from __future__ import annotations

import bisect
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

# Where the minimum Python is declared. Every other tool imports this module before it does anything else, so a too-old
# interpreter stops there with one clear line. review_tier.py repeats the value and the check
# instead, so that it runs on its own; a test ties its number to this one.
# tests/test_supported_versions.py checks the CI matrix and the
# docs against this value; tool-tests/test_tools.py checks that every tool stops.
MIN_PYTHON = (3, 13)
if sys.version_info < MIN_PYTHON:
    sys.stderr.write(
        f"error: these tools need Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer; this is Python "
        f"{sys.version.split()[0]} ({sys.executable}). Run them with a newer Python, for example: "
        f"uv run --python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} python {sys.argv[0] or 'tools/check.py'}. "
        f"If this appeared during `copier copy`, start Copier with that Python: "
        f"uvx --python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} copier copy <template> <folder>\n")
    raise SystemExit(2)

TOOLS_DIR = Path(__file__).resolve().parent

# --- work-item state machine (single source of truth; agents/protocols/lifecycle.md mirrors it) ---
STATUSES = ("todo", "doing", "review", "done", "blocked", "canceled")
TRANSITIONS: dict[str, set[str]] = {
    "todo": {"doing", "blocked", "canceled"},
    "doing": {"review", "todo", "blocked", "canceled"},
    "review": {"done", "doing", "todo", "blocked", "canceled"},
    "blocked": {"todo", "doing", "canceled"},
    "done": set(),
    "canceled": set(),
}
# An item in one of these is still in flight. `done` and `canceled` are final and wait to be archived.
ACTIVE_STATUSES = ("todo", "doing", "review", "blocked")
NEEDS_EVIDENCE = {"review", "done"}
# Who acts next by default after a transition (mirrored in agents/README.md and agents/protocols/lifecycle.md).
DEFAULT_OWNER = {
    "todo": "orchestrator", "doing": "builder", "review": "reviewer", "done": "orchestrator",
    "blocked": "orchestrator", "canceled": "orchestrator",
}
# The review tier recorded on `done` (tools/review_tier.py names the files the project's list puts at Tier 2).
REVIEW_TIERS = (0, 1, 2)
# A tier at or above this needs a reviewer who is not the builder (by role, and by session when both record one).
INDEPENDENT_TIER = 1
# Stale is computed, never stored: an active item whose `updated` is older than this gets a note from check.py.
STALE_DAYS = 14
DONE_ARCHIVE_DAYS = 7
# memory/: one fact per file. `type` is one of these (memory/README.md says what each is for).
MEMORY_TYPES = ("project", "decision", "reference", "feedback")
MEMORY_DIR = "memory"
MEMORY_INDEX = "MEMORY.md"
FACT_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# What `--agent` records: "<provider>/<model>", no spaces.
AGENT_RE = re.compile(r"[^\s/]+/\S+")  # use fullmatch: `$` would let a trailing newline through
# What `--session` records: an optional public random alias.
SESSION_ALIAS_RE = re.compile(r"alias-[0-9a-f]{32}")
SESSION_ALIAS_FIELDS = ("built_session", "reviewed_session")
SESSION_ALIAS_FORMAT = "must be a public alias: alias- followed by 32 lowercase hexadecimal digits"

DOC_TYPES = ("tutorial", "how-to", "reference", "explanation", "decision", "index", "meta")
DOC_STATUSES = ("placeholder", "draft", "active", "deprecated", "generated")
ADR_STATUSES = ("proposed", "accepted", "rejected", "deprecated", "superseded")
DIATAXIS_DIRS = {
    "tutorials": "tutorial",
    "how-to": "how-to",
    "reference": "reference",
    "explanation": "explanation",
    "decisions": "decision",
}
# Docs are grouped by audience first, then by Diataxis type:
#   docs/dev/<type>/ and docs/user/<type>/  hold the four type folders (TYPE_FOLDERS),
#   docs/decisions/                         is shared by every audience,
#   docs/product, operations, release, security are optional modules, one audience each.
TYPE_FOLDERS = ("tutorials", "how-to", "reference", "explanation")
TYPED_AUDIENCE_DIRS = ("dev", "user")
AUDIENCES = ("dev", "user", "product", "ops", "security")
# Top-level docs folder -> the audience it implies when a doc has no `audience:` key.
DOCS_FOLDER_AUDIENCE = {
    "dev": "dev", "user": "user", "product": "product",
    "operations": "ops", "release": "ops", "security": "security",
}

SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".claude", ".cursor", ".gemini", ".idea", ".vscode"}


def repo_root() -> Path:
    env = os.environ.get("REPO_ROOT")
    return Path(env).resolve() if env else TOOLS_DIR.parent


def today() -> dt.date:
    return dt.date.today()


def parse_date(value: Any) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------- io
def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_bytes(path: Path, data: bytes) -> None:
    """Replace `path` in one step and keep its mode. A link at `path` is replaced, not followed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".tmp-{os.urandom(8).hex()}")
    try:
        with open(tmp, "xb") as fh:
            fh.write(data)
        if path.is_file():
            mode = path.stat().st_mode & 0o7777
            if tmp.stat().st_mode & 0o7777 != mode:  # some file systems refuse chmod
                tmp.chmod(mode)
        os.replace(tmp, path)
    except FileExistsError:  # a name that exists is not ours to remove
        raise
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def write_text(path: Path, content: str) -> None:
    """Atomic write with LF newlines."""
    write_bytes(path, content.encode("utf-8"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inside_root(root: Path, rel: str, resolve: bool = True) -> bool:
    """A plain relative path that resolves inside the repository (no `..`, no symlink out)."""
    if not rel or "\\" in rel or Path(rel).is_absolute() or ".." in rel.split("/"):
        return False
    if not resolve:  # a disabled target writes nothing, so only its lexical shape matters
        return True
    try:
        try:
            resolved = (root / rel).resolve(strict=True)
        except (FileNotFoundError, NotADirectoryError):  # a missing tail resolves lexically; a loop fails
            resolved = (root / rel).resolve()
        resolved.relative_to(root.resolve())
    except (OSError, RuntimeError, ValueError):
        return False
    return True


@contextlib.contextmanager
def file_lock(root: Path, name: str, timeout: float = 15.0) -> Iterator[None]:
    """Cross-process lock via O_EXCL file; stale locks (>60s) are reclaimed."""
    lock_dir = root / "work" / ".locks"
    lock_dir.mkdir(parents=True, exist_ok=True)
    path = lock_dir / f"{name}.lock"
    deadline = time.time() + timeout
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            break
        except FileExistsError:
            try:
                if time.time() - path.stat().st_mtime > 60:
                    path.unlink()
                    continue
            except FileNotFoundError:
                continue
            if time.time() > deadline:
                raise TimeoutError(f"lock '{name}' is busy")
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd)
        with contextlib.suppress(FileNotFoundError):
            path.unlink()


def slugify(text: str, max_len: int = 60) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:max_len].strip("-")


# ------------------------------------------------------------- front matter
FM_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.S)
KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(.*)$")


class FrontMatterError(ValueError):
    pass


def has_control_chars(text: str) -> bool:
    """True when text holds a line break or another control character (a tab is allowed). Such a character in a value
    would start a new line in a file that is read line by line, and let one tool argument write a key of its own."""
    return any(unicodedata.category(c) in ("Zl", "Zp") or (unicodedata.category(c) == "Cc" and c != "\t") for c in text)


def require_one_line(text: str, what: str) -> None:
    """Refuse a value that is not one line of plain characters (see has_control_chars)."""
    if has_control_chars(text):
        raise ValueError(f"{what} must be one line without control characters or line breaks, got {text[:40]!r}")


def _strip_comment(s: str) -> str:
    """Drop a trailing ' # comment'. A quote only opens a quoted scalar at the start of a
    value or right after '[' or ',' (YAML rules), so an apostrophe inside a word is literal."""
    out: list[str] = []
    quote = None
    token_start = True
    for i, ch in enumerate(s):
        if quote:
            if ch == quote:
                quote = None
            token_start = False
        elif ch in "\"'" and token_start:
            quote = ch
            token_start = False
        elif ch == "#" and (i == 0 or s[i - 1] in " \t"):
            break
        else:
            token_start = ch in "[," or (ch in " \t" and token_start)
        out.append(ch)
    return "".join(out).rstrip()


_PLAIN_BAD_START = "[]{}*&!|>%@`"


def _guard_plain(s: str) -> None:
    """Reject plain scalars that real YAML parsers reject, so a file that passes our check
    also renders on GitHub and opens in other tools. Quote the value to fix."""
    if s[0] in _PLAIN_BAD_START or ": " in s or s.endswith(":"):
        raise FrontMatterError(f"plain value {s[:40]!r} is not valid YAML; wrap it in double quotes")


def _scalar(s: str) -> Any:
    s = s.strip()
    if s == "":
        return ""
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        inner = s[1:-1]
        if s[0] == '"':
            return inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner.replace("''", "'")
    _guard_plain(s)
    low = s.lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("null", "~"):
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def _split_inline(s: str) -> list[Any]:
    parts: list[str] = []
    buf: list[str] = []
    quote = None
    token_start = True
    for ch in s:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            token_start = False
        elif ch in "\"'" and token_start:
            quote = ch
            buf.append(ch)
            token_start = False
        elif ch == ",":
            parts.append("".join(buf))
            buf = []
            token_start = True
        else:
            buf.append(ch)
            token_start = token_start and ch in " \t"
    parts.append("".join(buf))
    return [_scalar(p) for p in parts if p.strip() != ""]


def parse_front_matter(text: str, map_keys: tuple[str, ...] = ()) -> tuple[dict[str, Any] | None, str]:
    """Parse a small YAML subset: scalars, inline lists, block lists. No nesting, with one exception.

    A key named in `map_keys` (skills pass `SKILL_MAP_KEYS`) may hold a one-level map of string values:
    `metadata:` followed by indented `name: value` lines. Charters pass nothing, so they stay strict.
    Mapping-shaped `allowed-tools` values are retained only as maps so the skill check can report
    that the field requires a space-separated string rather than a generic nesting error.

    Returns (None, text) when the file has no front matter. Raises FrontMatterError
    when the block exists but cannot be parsed.
    """
    m = FM_RE.match(text[1:] if text.startswith("\ufeff") else text)
    if not m:
        return None, text
    prefix = 1 if text.startswith("\ufeff") else 0
    data: dict[str, Any] = {}
    key: str | None = None
    for offset, raw in enumerate(m.group(1).split("\n"), start=2):
        if has_control_chars(raw):  # a lone CR, NEL or U+2028 is a line break to other YAML readers, not to this one
            raise FrontMatterError(f"line {offset}: control character or line break inside a line")
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        stripped = raw.strip()
        if raw[0] in " \t" or stripped.startswith("- ") or stripped == "-":
            if stripped.startswith("- ") or stripped == "-":
                if key is None:
                    raise FrontMatterError(f"line {offset}: list item without a key")
                if key in SESSION_ALIAS_FIELDS:
                    raise FrontMatterError(f"line {offset}: {key} {SESSION_ALIAS_FORMAT}")
                if data.get(key) is None:
                    data[key] = []
                if not isinstance(data[key], list):
                    raise FrontMatterError(f"line {offset}: list item under scalar key '{key}'")
                data[key].append(_scalar(_strip_comment(stripped[1:].strip())))
                continue
            if key == "allowed-tools" and key in map_keys and KEY_RE.match(stripped):
                if data.get(key) is not None and not isinstance(data.get(key), dict):
                    raise FrontMatterError(f"line {offset}: nested structures are not supported")
                # Preserve every mapping entry's shape so check_skills can give field-specific guidance.
                # Parse scalar values strictly so malformed YAML still fails normally.
                data[key] = {}
                _, rest = stripped.split(":", 1)
                _scalar(rest.strip())
                continue
            if key in map_keys and (data.get(key) in (None, {}) or isinstance(data.get(key), dict)):
                sub = KEY_RE.match(stripped)
                if not sub:
                    raise FrontMatterError(f"line {offset}: cannot parse {raw!r}")
                name, value = sub.group(1), _strip_comment(sub.group(2)).strip()
                if data.get(key) is None:
                    data[key] = {}
                if name in data[key]:
                    raise FrontMatterError(f"line {offset}: duplicate key '{key}.{name}'")
                parsed = _scalar(value) if value else None
                if not isinstance(parsed, str):
                    raise FrontMatterError(f"line {offset}: '{key}.{name}' must be a plain string (one level, no lists)")
                data[key][name] = parsed
                continue
            raise FrontMatterError(f"line {offset}: nested structures are not supported")
        km = KEY_RE.match(raw)
        if not km:
            raise FrontMatterError(f"line {offset}: cannot parse {raw!r}")
        key, rest = km.group(1), _strip_comment(km.group(2)).strip()
        if key in data:
            raise FrontMatterError(f"line {offset}: duplicate key '{key}'")
        if key in SESSION_ALIAS_FIELDS:
            try:
                data[key] = _scalar(rest) if rest else None
            except FrontMatterError:
                # Scalar-parse errors can quote raw input. Session fields may contain private IDs.
                raise FrontMatterError(f"line {offset}: {key} {SESSION_ALIAS_FORMAT}") from None
            continue
        if rest in ("|", ">", "|-", ">-"):
            raise FrontMatterError(f"line {offset}: block scalars are not supported")
        if rest == "":
            data[key] = None
        elif rest.startswith("{") and rest.endswith("}"):
            if key == "allowed-tools" and key in map_keys:
                data[key] = {}  # a mapping, so the skill check can give the field-specific fix
            else:
                _guard_plain(rest)
        elif rest.startswith("[") and rest.endswith("]"):
            data[key] = _split_inline(rest[1:-1])
        else:
            data[key] = _scalar(rest)
    return data, text[m.end() + prefix:]


_RESERVED = {"true", "false", "null", "~", "yes", "no", "on", "off"}


def yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    s = str(value)
    require_one_line(s, "a front matter value")
    needs_quote = (
        s == ""
        or s != s.strip()
        or s.lower() in _RESERVED
        or re.fullmatch(r"-?\d+", s) is not None
        or re.search(r"[:#\[\]{},&*!|>'\"%@`]", s) is not None
        or s.startswith(("-", "?"))
    )
    if not needs_quote:
        return s
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def yaml_list(items: list[Any]) -> str:
    return "[" + ", ".join(yaml_scalar(i) for i in items) + "]"


def set_fm_value(text: str, key: str, value: str) -> str:
    """Set a top-level key to an already-formatted YAML value. Inserts it if missing."""
    require_one_line(value, f"the front matter value of '{key}'")
    m = FM_RE.match(text)
    if not m:
        raise FrontMatterError("file has no front matter")
    lines = m.group(1).split("\n")
    out: list[str] = []
    replaced = False
    i = 0
    while i < len(lines):
        line = lines[i]
        km = KEY_RE.match(line)
        if km and km.group(1) == key and not line.startswith((" ", "\t")):
            out.append(f"{key}: {value}")
            replaced = True
            i += 1
            for at in range(i, len(lines)):  # its list, with the comments and empty lines between the entries
                if lines[at].strip().startswith("-") and lines[at].startswith((" ", "\t", "- ")):
                    i = at + 1
                elif lines[at].strip() and not lines[at].strip().startswith("#"):
                    break
            continue
        out.append(line)
        i += 1
    if not replaced:
        out.append(f"{key}: {value}")
    return text[: m.start(1)] + "\n".join(out) + text[m.end(1):]


def replace_block(text: str, name: str, content: str) -> str:
    begin = f"<!-- BEGIN GENERATED: {name} -->"
    end = f"<!-- END GENERATED: {name} -->"
    pattern = re.compile(re.escape(begin) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise KeyError(f"generated block '{name}' not found")
    return pattern.sub(lambda _m: f"{begin}\n{content.rstrip()}\n{end}", text, count=1)


GENERATED_BANNER = "<!-- GENERATED by tools/sync_indexes.py. Do not edit by hand; run `python3 tools/sync_indexes.py`. -->"


# --------------------------------------------------------------- file walking
def _skip(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).parts
    if any(p in SKIP_DIRS for p in rel):
        return True
    if rel[:2] == ("work", "archive") or rel[:2] == ("work", ".locks"):
        return True
    if "scratch" in rel and rel[:2] == ("work", "items"):
        return True
    if rel[:2] == ("work", "plans") or rel == ("work", "HUMAN.md"):  # private, git-ignored files
        return True
    return False


def iter_markdown(root: Path, include_templates: bool = False) -> Iterator[Path]:
    for p in sorted(root.rglob("*.md")):
        if _skip(p, root):
            continue
        if not include_templates and any(part == "_templates" for part in p.relative_to(root).parts):
            continue
        yield p


def iter_docs(root: Path) -> Iterator[Path]:
    docs = root / "docs"
    if not docs.is_dir():
        return
    for p in sorted(docs.rglob("*.md")):
        rel = p.relative_to(root).parts
        if any(part.startswith("_") for part in rel):
            continue
        if p.name in ("AGENTS.md", "CLAUDE.md"):  # instruction files, not documentation pages
            continue
        yield p


def doc_type_dir(parts: tuple[str, ...]) -> str | None:
    """The type folder a doc sits in, from its path parts relative to docs/.

    Returns one of TYPE_FOLDERS (for docs/<dev|user>/<type>/...), "decisions", or None.
    """
    if len(parts) > 1 and parts[0] == "decisions":
        return "decisions"
    if len(parts) > 2 and parts[0] in TYPED_AUDIENCE_DIRS and parts[1] in TYPE_FOLDERS:
        return parts[1]
    return None


def doc_audience(parts: tuple[str, ...], fm: dict[str, Any]) -> str | None:
    """Audience of a doc: its `audience:` key if set, else the one its top-level folder implies, else None
    (shared docs such as decisions have none)."""
    explicit = str(fm.get("audience") or "").strip()
    if explicit:
        return explicit
    return DOCS_FOLDER_AUDIENCE.get(parts[0]) if len(parts) > 1 else None


# ------------------------------------------------------------------- links
# A small Markdown scanner shaped on CommonMark. Pass 1 walks the lines once and splits prose into blocks
# (paragraphs and headings), tracking block quotes, list items, fenced code and indented code. Pass 2 reads
# one block at a time: code spans first, then inline links by a bracket and parenthesis scan. Each pass is
# linear in the input (plus binary searches), so no length cap is needed and none drops a valid link.
_LIST_MARKER_RE = re.compile(r"[-+*]|\d{1,9}[.)]")
# A thematic break (`***`, `- - -`, `___`) or a setext underline (`===`, `---`, `--`) ends a paragraph.
_BLOCK_RULE_RE = re.compile(r"(?:([-*_])(?:[ \t]*\1){2,}|=+|-+)[ \t]*")
_LINK_DEF_RE = re.compile(
    r""" {0,3}\[(?!\^|\s*\])(?:[^\[\]\\]|\\.)+\]:[ ]*(?:\n[ ]*)?(<[^<>\n]*>|[^\s<]\S*)"""
    r"""(?:[ \n]+(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\((?:[^()\\]|\\.)*\)))?[ ]*(?:\n|\Z)""", re.S)
_ESCAPE_RE = re.compile(r"\\[!-/:-@\[-`{-~]")
_TICK_OR_ESCAPE_RE = re.compile(r"\\[!-/:-@\[-`{-~]|`+")
_BRACKET_RE = re.compile(r"!?\[|\]")
_DEST_BREAK_RE = re.compile(r"[\s\x00-\x1f\x7f]")
_ANGLE_DEST_RE = re.compile(r"(?:[^<>\n\\]|\\.)*>")
_TITLE_END_RE = {
    '"': re.compile(r'(?:[^"\\]|\\.)*"', re.S),
    "'": re.compile(r"(?:[^'\\]|\\.)*'", re.S),
    "(": re.compile(r"(?:[^()\\]|\\.)*\)", re.S),
}


def _spaces(line: str, pos: int, limit: int) -> int:
    """Count spaces at `pos`, stopping at `limit`."""
    count = 0
    while count < limit and pos + count < len(line) and line[pos + count] == " ":
        count += 1
    return count


def _fence_opener(line: str, pos: int) -> tuple[str, int] | None:
    marker = line[pos:pos + 1]
    if marker not in ("`", "~"):
        return None
    end = pos
    while end < len(line) and line[end] == marker:
        end += 1
    if end - pos < 3 or marker == "`" and "`" in line[end:]:
        return None
    return marker, end - pos


def _thematic_breaks(line: str, last: int) -> dict[str, tuple[int, int]]:
    """For each break character c, (low, high): line[at:last] is a thematic break of c exactly when
    line[at] is c and low < at <= high. One backward pass per character (tabs are already expanded),
    so a line of many list markers costs linear time, not one scan per marker."""
    spans = {}
    for c in "-*_":
        i, seen, high = last - 1, 0, -1
        while i >= 0 and line[i] in (c, " "):
            if line[i] == c:
                seen += 1
                if seen == 3:
                    high = i
            i -= 1
        spans[c] = (i, high)
    return spans


def _markdown_blocks(text: str) -> list[list[tuple[int, str]]]:
    """Prose blocks as lists of (line number, content) with container prefixes removed.

    A block is a paragraph or a heading. Fenced and indented code never appears. A blank line, a new list
    item, a block-quote boundary, a heading or a fence always ends a block.
    """
    blocks: list[list[tuple[int, str]]] = []
    stack: list[int] = []  # open containers: 0 is a block quote, n > 0 a list item whose content starts n columns in
    quotes: list[int] = []  # stack indexes of the block quotes
    fence: tuple[str, int] | None = None  # marker character and length of the open fence
    indented = False
    para: list[tuple[int, str]] | None = None
    for number, raw in enumerate(text.split("\n"), 1):
        line = raw.removesuffix("\r").expandtabs(4)
        last = len(line.rstrip())  # the rest of the line is blank from `last` on
        pos = matched = 0
        if last == 0:
            # A blank line continues every list item but ends every block quote: the outermost one and all it holds.
            matched = quotes[0] if quotes else len(stack)
        else:
            while matched < len(stack):
                if pos >= last:
                    # Nothing left: list items continue, the next block quote does not.
                    nxt = bisect.bisect_left(quotes, matched)
                    matched = quotes[nxt] if nxt < len(quotes) else len(stack)
                    break
                width = stack[matched]
                if width == 0:
                    indent = _spaces(line, pos, 3)
                    if line[pos + indent:pos + indent + 1] != ">":
                        break
                    pos += indent + 1
                    pos += line[pos:pos + 1] == " "
                elif line.startswith(" " * width, pos):
                    pos += width
                else:
                    break
                matched += 1
        if fence is not None:
            if matched == len(stack):
                indent = _spaces(line, pos, 4)
                close = pos + indent
                run = close
                while run < len(line) and line[run] == fence[0]:
                    run += 1
                if indent < 4 and run - close >= fence[1] and run >= last:
                    fence = None
                continue
            fence = None  # the container holding the fence has ended
        if indented:
            if matched == len(stack) and (pos >= last or _spaces(line, pos, 4) == 4):
                continue
            indented = False
        # Open new block quotes and list items.
        new: list[int] = []
        breaks: dict[str, tuple[int, int]] = {}
        start = pos
        while start < last:
            indent = _spaces(line, start, 3)
            at = start + indent
            if line[at:at + 1] == ">":
                new.append(0)
                start = at + 1
                start += line[start:start + 1] == " "
                continue
            if line[at:at + 1] in ("-", "*", "_"):
                breaks = breaks or _thematic_breaks(line, last)
                low, high = breaks[line[at]]
                if low < at <= high:
                    break  # a thematic break wins over a list item
            marker = _LIST_MARKER_RE.match(line, at)
            if marker is None or marker.end() < len(line) and line[marker.end()] != " ":
                break
            gap = _spaces(line, marker.end(), 5)
            if marker.end() + gap >= last or gap == 5:
                gap = 1  # an empty item, or content that starts with indented code
            new.append(marker.end() + gap - start)
            start = min(marker.end() + gap, len(line))
        indent = _spaces(line, start, 4)
        opens_block = indent < 4 and (_fence_opener(line, start + indent) is not None
                                      or re.match(r"#{1,6}(?: |$)", line[start + indent:start + indent + 7])
                                      or _BLOCK_RULE_RE.fullmatch(line, start + indent, last))
        if matched < len(stack) and not new and para is not None and start < last and not opens_block:
            para.append((number, line[start:]))  # a lazy continuation line keeps its containers
            continue
        if matched < len(stack) or new:
            del stack[matched:]
            while quotes and quotes[-1] >= matched:
                quotes.pop()
            for width in new:
                if width == 0:
                    quotes.append(len(stack))
                stack.append(width)
            para = None
        if start >= last:
            para = None
        elif indent == 4 and para is None:
            indented = True
        elif opens_block:
            para = None
            opener = _fence_opener(line, start + indent)
            if opener is not None:
                fence = opener
            else:
                blocks.append([(number, line[start:])])
        else:
            if para is None:
                para = []
                blocks.append(para)
            para.append((number, line[start:]))
    return blocks


def _code_spans(text: str) -> list[tuple[int, int]]:
    """Code spans in one block as (start, end) offsets; a run of n backticks closes at the next run of n."""
    runs: dict[int, list[int]] = {}
    for match in re.finditer(r"`+", text):
        runs.setdefault(len(match[0]), []).append(match.start())
    spans: list[tuple[int, int]] = []
    if not runs:
        return spans
    pos = 0
    while (match := _TICK_OR_ESCAPE_RE.search(text, pos)) is not None:
        pos = match.end()
        if match[0][0] == "\\":
            continue
        width = len(match[0])
        starts = runs.get(width, [])
        index = bisect.bisect_left(starts, match.end())
        if index < len(starts):
            pos = starts[index] + width
            spans.append((match.start(), pos))
    return spans


class _LinkScanner:
    """Inline links in one block. Code spans bind first; escapes, angle destinations and titles follow CommonMark."""

    def __init__(self, text: str, code: list[tuple[int, int]]):
        self.text = text
        self.code = code
        self.code_starts = [start for start, _ in code]
        self.escaped = {match.end() - 1 for match in _ESCAPE_RE.finditer(text)}
        self.breaks = [match.start() for match in _DEST_BREAK_RE.finditer(text)]
        # Unescaped parentheses and the nesting depth before each, for finding a destination's unbalanced ")".
        self.parens = [m.start() for m in re.finditer(r"[()]", text) if m.start() not in self.escaped]
        depth = [0]
        for i in self.parens:
            depth.append(depth[-1] + (1 if text[i] == "(" else -1))
        self.depth = depth
        self.next_lower = [len(depth)] * len(depth)  # next index with a smaller depth (a monotonic stack)
        pending: list[int] = []
        for index, value in enumerate(depth):
            while pending and depth[pending[-1]] > value:
                self.next_lower[pending.pop()] = index
            pending.append(index)
        self.titles: dict[int, int | None] = {}
        self.dest_at: dict[int, int] = {}  # end of a link -> where its destination starts

    def _after(self, positions: list[int], pos: int) -> int:
        index = bisect.bisect_left(positions, pos)
        return positions[index] if index < len(positions) else len(self.text)

    def _skip_space(self, pos: int) -> int:
        # A block holds no blank line, so this crosses at most one line ending, as CommonMark allows.
        while pos < len(self.text) and self.text[pos] in " \t\n":
            pos += 1
        return pos

    def _destination(self, pos: int) -> tuple[str, int] | None:
        text, limit = self.text, self._after(self.code_starts, pos)
        if text[pos:pos + 1] == "<":
            match = _ANGLE_DEST_RE.match(text, pos + 1, limit)
            return None if match is None else (text[pos:match.end()], match.end())
        end = min(limit, self._after(self.breaks, pos))
        first = bisect.bisect_left(self.parens, pos)
        lower = self.next_lower[first]
        if lower < len(self.depth):
            end = min(end, self.parens[lower - 1])
        if self.depth[bisect.bisect_left(self.parens, end)] != self.depth[first]:
            return None  # an unbalanced "(" inside the destination
        return text[pos:end], end

    def _title(self, pos: int) -> int | None:
        if pos not in self.titles:
            pattern = _TITLE_END_RE[self.text[pos]]
            match = pattern.match(self.text, pos + 1, self._after(self.code_starts, pos))
            self.titles[pos] = None if match is None else match.end()
        return self.titles[pos]

    def _tail(self, pos: int) -> tuple[str, int] | None:
        """Parse `(destination "title")` after "](", returning the destination and the end offset."""
        text = self.text
        found = self._destination(self._skip_space(pos))
        if found is None:
            return None
        dest, end = found
        after = self._skip_space(end)
        if dest and after > end and after < len(text) and text[after] in "\"'(":
            title = self._title(after)
            if title is None:
                return None
            after = self._skip_space(title)
        if after < len(text) and text[after] == ")":
            return dest, after + 1
        return None

    def links(self) -> list[tuple[int, str, int]]:
        """Return each link as (offset of its "[", destination as written, offset after its ")")."""
        found: list[tuple[int, str, int]] = []
        openers: list[tuple[int, bool]] = []
        inactive = 0  # plain "[" openers below this stack height sit inside a finished link
        pos = 0
        while (match := _BRACKET_RE.search(self.text, pos)) is not None:
            bracket = match.end() - 1
            pos = match.end()
            index = bisect.bisect_right(self.code_starts, bracket) - 1
            if index >= 0 and self.code[index][1] > bracket:
                pos = self.code[index][1]
                continue
            if bracket in self.escaped:
                continue
            if self.text[bracket] == "[":
                openers.append((bracket, match[0][0] == "!"))
                continue
            if not openers:
                continue
            opener, image = openers.pop()
            closed_link = not image and len(openers) < inactive
            inactive = min(inactive, len(openers))
            if closed_link:
                continue  # links do not nest: this "[" sat inside a finished link
            if self.text[pos:pos + 1] != "(":
                continue
            tail = self._tail(pos + 1)
            if tail is None:
                continue
            found.append((opener, tail[0], tail[1]))
            self.dest_at[tail[1]] = self._skip_space(pos + 1)
            if not image:
                inactive = len(openers)
            pos = tail[1]
        return found


def _line_of(block: list[tuple[int, str]], offsets: list[int], pos: int) -> int:
    return block[bisect.bisect_right(offsets, pos) - 1][0]


def _block_offsets(block: list[tuple[int, str]]) -> list[int]:
    offsets, at = [], 0
    for _, content in block:
        offsets.append(at)
        at += len(content) + 1
    return offsets


def md_links(text: str) -> list[tuple[int, str]]:
    """Inline Markdown links outside code as (line number, destination as written)."""
    found: list[tuple[int, str]] = []
    for block in _markdown_blocks(text):
        joined = "\n".join(content for _, content in block)
        if "](" not in joined:
            continue
        offsets = _block_offsets(block)
        for opener, dest, _ in _LinkScanner(joined, _code_spans(joined)).links():
            found.append((_line_of(block, offsets, opener), dest))
    return found


def _is_destination(dest: str) -> bool:
    """Whether the path of a link definition is one: outside <...> its parentheses must be in pairs."""
    depth = 0
    for char in "" if dest.startswith("<") else _ESCAPE_RE.sub("", dest):
        depth += (char == "(") - (char == ")")
        if depth < 0 or _DEST_BREAK_RE.match(char):
            return False
    return depth == 0


def md_link_places(text: str) -> list[tuple[int, int, int]]:
    """Inline links and link definitions (`[name]: path`) outside code, as offsets in `text`: where the visible
    text starts (for a definition, the destination), then where the destination starts and ends."""
    raw = text.split("\n")
    starts = [0]
    for line in raw:
        starts.append(starts[-1] + len(line) + 1)
    found: list[tuple[int, int, int]] = []
    columns: dict[int, list[int]] = {}  # line number -> column of each character, a tab filling up to the next 4
    for block in _markdown_blocks(text):
        joined = "\n".join(content for _, content in block)
        if "](" not in joined and "]:" not in joined:
            continue
        offsets = _block_offsets(block)

        def source(pos: int) -> int:
            index = bisect.bisect_right(offsets, pos) - 1
            number, content = block[index]
            if number not in columns:
                columns[number] = [0]
                for char in raw[number - 1].removesuffix("\r"):
                    last = columns[number][-1]
                    columns[number].append(last + (4 - last % 4 if char == "\t" else 1))
            column = columns[number][-1] - len(content) + pos - offsets[index]
            return starts[number - 1] + bisect.bisect_left(columns[number], column)

        at = 0
        # Only the first lines of a paragraph define links.
        while (match := _LINK_DEF_RE.match(joined, at)) is not None and _is_destination(match[1]):
            found.append((source(match.start(1)), source(match.start(1)), source(match.end(1) - 1) + 1))
            at = match.end()
        scanner = _LinkScanner(joined[at:], _code_spans(joined[at:]))
        for opener, dest, end in scanner.links():
            start = at + scanner.dest_at[end]
            if dest:
                found.append((source(at + opener), source(start), source(start + len(dest) - 1) + 1))
    return found


def markdown_prose(text: str) -> list[tuple[int, str]]:
    """Prose lines as (line number, text) with code and inline links replaced by NUL characters.

    Fenced and indented code lines are left out. Container prefixes are removed.
    """
    lines: list[tuple[int, str]] = []
    for block in _markdown_blocks(text):
        joined = "\n".join(content for _, content in block)
        code = _code_spans(joined)
        masked = list(code)
        if "](" in joined:
            masked += [(opener, end) for opener, _, end in _LinkScanner(joined, code).links()]
        pieces, at = [], 0
        for start, end in sorted(masked):
            if end <= at:
                continue
            start = max(start, at)
            pieces.append(joined[at:start])
            pieces.append(re.sub(r"[^\n]", "\0", joined[start:end]))
            at = end
        pieces.append(joined[at:])
        for (number, _), content in zip(block, "".join(pieces).split("\n")):
            lines.append((number, content))
    return lines


def resolve_link(src: Path, target: str, root: Path, *, placeholders: bool = True) -> Path | None:
    """Return the filesystem path a link points to, or None if it is external/skippable.

    With `placeholders` (the default, for existence checks) a path holding `{ } < > $ *` is skipped as a
    template placeholder. Without it the path is resolved as written, so a boundary check never skips it.
    """
    t = target.strip()
    if t.startswith("<") and t.endswith(">"):
        t = t[1:-1]
    # The query and fragment never name a file, so drop them before any test on the path itself.
    t = re.split(r"[?#]", t, maxsplit=1)[0]
    if not t or t.startswith("//"):
        return None
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", t):
        return None
    if placeholders and any(c in t for c in "{}<>$*"):
        return None
    t = _ESCAPE_RE.sub(lambda m: m[0][1], t)
    base = root if t.startswith("/") else src.parent
    return (base / t.lstrip("/")).resolve()


def git_last_change(root: Path, rel: str) -> str | None:
    try:
        r = subprocess.run(
            ["git", "-C", str(root), "log", "-1", "--format=%cs", "--", rel],
            capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    out = r.stdout.strip()
    return (out or None) if r.returncode == 0 else None


# ------------------------------------------------------- roles / modules / items
ROLE_FILE = "ROLE.md"
# Optional `access` in a charter, a tool-neutral hint. `read-only`: the role changes only the item files it
# declares and the folders it owns. An adapter may turn it into a tool limit, which is coarser than this rule
# and guards against accidents only (a shell can still change files). Leaving it out means `full`.
ACCESS_LEVELS = ("full", "read-only")
# Levels an adapter can map to a restriction. `full` is the default and cannot restrict.
RESTRICTING_LEVELS = tuple(level for level in ACCESS_LEVELS if level != "full")
# A tool name an adapter writes unquoted into a subagent file (`Edit`, `NotebookEdit`, `mcp__github__*`).
TOOL_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_*]*")


def load_roles(root: Path) -> dict[str, dict[str, Any]]:
    """Role charters: `agents/roles/<role>/ROLE.md`. The role name is the folder name."""
    roles: dict[str, dict[str, Any]] = {}
    d = root / "agents" / "roles"
    if not d.is_dir():
        return roles
    for folder in sorted(p for p in d.iterdir() if p.is_dir()):
        p = folder / ROLE_FILE
        if not p.is_file():
            continue
        try:
            fm, body = parse_front_matter(read_text(p))
            err = None
        except FrontMatterError as exc:
            fm, body, err = None, "", str(exc)
        roles[folder.name] = {"path": p, "fm": fm, "body": body, "error": err}
    return roles


SKILLS_DIR = "agents/skills"
SKILL_MAP_KEYS = ("metadata", "allowed-tools")
# `metadata` keys a skill may carry, with the values each may take (Agent Skills spec: metadata is a string map).
SKILL_METADATA = {"invocation": ("user",), "requires": ("work-tracker",)}


def skill_folders(root: Path) -> list[Path]:
    """Every skill folder: `agents/skills/<name>/`. One flat lane; a role never owns a skill folder."""
    base = root / SKILLS_DIR
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def read_skill_fm(path: Path) -> dict[str, Any]:
    """Front matter of a SKILL.md, `metadata` map included, or {} when absent/unreadable."""
    try:
        fm, _ = parse_front_matter(read_text(path), SKILL_MAP_KEYS)
    except (FrontMatterError, OSError, UnicodeDecodeError):
        return {}
    return fm or {}


def skill_listers(roles: dict[str, dict[str, Any]]) -> dict[str, list[str]]:
    """Skill name -> the roles whose charter lists it in `skills:` (role order). Unreadable charters and
    malformed `skills:` values are skipped; check.py reports them."""
    out: dict[str, list[str]] = {}
    for role, r in sorted(roles.items()):
        listed = (r["fm"] or {}).get("skills")
        for name in listed if isinstance(listed, list) else []:
            if isinstance(name, str) and role not in out.setdefault(name, []):
                out[name].append(role)
    return out


_FM_CRLF_RE = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)


def claude_skill_text(text: str) -> str:
    """The Claude Code copy of a SKILL.md: a skill with `metadata.invocation: user` gets one extra top-level
    front matter line, `disable-model-invocation: true`, last in the block. Every other byte is unchanged.
    CRLF line endings are read as line breaks for detection and the new line uses the file's own ending."""
    if not user_only_skill(text):
        return text
    bom = 1 if text.startswith("\ufeff") else 0
    m = _FM_CRLF_RE.match(text[bom:])
    if not m:
        return text
    end = bom + m.end(1)
    nl = "\r\n" if text[end:end + 1] == "\r" else "\n"
    return text[:end] + nl + "disable-model-invocation: true" + text[end:]


def user_only_skill(text: str) -> bool:
    """True when a SKILL.md declares `metadata.invocation: user` (readable front matter only). CRLF is read as LF."""
    try:
        fm, _ = parse_front_matter(text.replace("\r\n", "\n"), SKILL_MAP_KEYS)
    except FrontMatterError:
        return False
    meta = (fm or {}).get("metadata")
    return isinstance(meta, dict) and meta.get("invocation") == "user"


# The per-skill adapter file of the harness that reads `.agents/skills/`, written for a user-only skill.
AGENTS_ADAPTER_PATH = "agents/openai.yaml"
AGENTS_ADAPTER_TEXT = "policy:\n  allow_implicit_invocation: false\n"
_ADAPTER_KEY = "allow_implicit_invocation"


class AdapterConflict(ValueError):
    """An existing adapter file has a shape the installer will not rewrite."""


_ADAPTER_UNQUOTED_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_.-]*)[ \t]*:(?:[ \t]+(.*)|[ \t]*)$")
_ADAPTER_DQUOTED_KEY_RE = re.compile(r'^"([^"\\]*)"[ \t]*:[ \t]*(.*)$')
_ADAPTER_SQUOTED_KEY_RE = re.compile(r"^'((?:[^']|'')*)'[ \t]*:[ \t]*(.*)$")


def _parse_adapter_key_line(entry: str) -> tuple[str, bool, str]:
    """Parse one `key: value` line of a block mapping; raise AdapterConflict if ambiguous or unsupported."""
    if entry.startswith('"'):
        m = _ADAPTER_DQUOTED_KEY_RE.match(entry)
        if not m:
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a quoted key the installer will not rewrite")
        return m.group(1), True, m.group(2)
    if entry.startswith("'"):
        m = _ADAPTER_SQUOTED_KEY_RE.match(entry)
        if not m:
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a quoted key the installer will not rewrite")
        return m.group(1).replace("''", "'"), True, m.group(2)
    m = _ADAPTER_UNQUOTED_KEY_RE.match(entry)
    if not m:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has an entry the installer will not rewrite")
    return m.group(1), False, m.group(2) or ""


def _check_adapter_value(rest: str) -> None:
    """Refuse quoted scalars that do not close on one line, block scalars, flow collections, and YAML indicators."""
    v = rest.lstrip(" \t")
    if not v or v.startswith("#"):
        return
    if v[0] in "{[":
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a flow collection the installer will not rewrite")
    if v[0] in "|>":
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a block scalar the installer will not rewrite")
    if v[0] in "*&!%@`?," or v == "-" or v.startswith(("- ", "-\t")):
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a value the installer will not rewrite")
    if v[0] == '"':
        i = 1
        while i < len(v):
            if v[i] == "\\":
                if i + 1 >= len(v):
                    raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a multi-line or unclosed quoted scalar")
                i += 2
                continue
            if v[i] == '"':
                tail = v[i + 1:].lstrip(" \t")
                if tail and not tail.startswith("#"):
                    raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has trailing content after a quoted scalar")
                return
            i += 1
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a multi-line or unclosed quoted scalar")
    if v[0] == "'":
        i = 1
        while i < len(v):
            if v[i] == "'":
                if i + 1 < len(v) and v[i + 1] == "'":
                    i += 2
                    continue
                tail = v[i + 1:].lstrip(" \t")
                if tail and not tail.startswith("#"):
                    raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has trailing content after a quoted scalar")
                return
            i += 1
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a multi-line or unclosed quoted scalar")


def _check_adapter_lines(lines: list[str]) -> None:
    """Validate every non-empty, non-comment line is a single-line block mapping or sequence entry."""
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" in re.match(r"[ \t]*", line).group():
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} indents with a tab")
        if line[0] != " ":
            if re.match(r"(---|\.\.\.)(\s|$)|[{\[\-\?]", line):
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} is not a plain block mapping")
            _, _, rest = _parse_adapter_key_line(line)
            _check_adapter_value(rest)
            continue
        stripped = line.lstrip(" ")
        if stripped.rstrip(" \t") == "-":
            continue
        if stripped.startswith("- "):
            item = stripped[2:].lstrip(" \t")
            if not item or item.startswith("#"):
                continue
            if (
                _ADAPTER_UNQUOTED_KEY_RE.match(item)
                or _ADAPTER_DQUOTED_KEY_RE.match(item)
                or _ADAPTER_SQUOTED_KEY_RE.match(item)
            ):
                _, _, rest = _parse_adapter_key_line(item)
                _check_adapter_value(rest)
            else:
                _check_adapter_value(item)
            continue
        if stripped[0] in "{[?":
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} is not a plain block mapping")
        _, _, rest = _parse_adapter_key_line(stripped)
        _check_adapter_value(rest)


def _verify_agents_adapter(data: bytes) -> None:
    """Verify the produced adapter bytes parse as a plain block mapping with `policy.allow_implicit_invocation: false` once."""
    try:
        raw = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} is not valid UTF-8") from exc
    text = raw[1:] if raw.startswith("\ufeff") else raw
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if any(has_control_chars(line) for line in lines):
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} contains control characters")
    _check_adapter_lines(lines)
    content = [(i, line) for i, line in enumerate(lines) if line.strip() and not line.lstrip().startswith("#")]
    if not content or content[0][1][0] in " \t":
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} top-level keys must start at column 0")
    top_indices = [i for i, line in content if line[0] not in " \t"]
    policy_indices: list[int] = []
    seen_top: set[str] = set()
    for idx in top_indices:
        line = lines[idx]
        if re.match(r"(---|\.\.\.)(\s|$)|[{\[\-\?]", line):
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} is not a plain block mapping")
        key, quoted, rest = _parse_adapter_key_line(line)
        if key in seen_top:
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} repeats top-level key `{key}`")
        seen_top.add(key)
        if key == "policy":
            if quoted or _strip_comment(rest).strip() != "":
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a `policy` entry the installer will not rewrite")
            policy_indices.append(idx)
    if len(policy_indices) != 1:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} must have exactly one `policy` section")
    start = policy_indices[0] + 1
    next_top = next((i for i in top_indices if i > policy_indices[0]), len(lines))
    block = [(i, lines[i]) for i in range(start, next_top) if lines[i].strip() and not lines[i].lstrip().startswith("#")]
    if not block:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has an empty `policy` section")
    for _, line in block:
        if "\t" in re.match(r"[ \t]*", line).group():
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} indents with a tab")
    indent_len = min(len(line) - len(line.lstrip(" ")) for _, line in block)
    if indent_len <= 0:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has an unindented entry under `policy`")
    seen_policy: set[str] = set()
    flag_count = 0
    for pos, (_, line) in enumerate(block):
        if len(line) - len(line.lstrip(" ")) != indent_len:
            continue
        entry = line[indent_len:]
        if entry.startswith(("- ", "-")) or entry == "-" or entry[0] in "{[":
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a non-mapping entry under `policy`")
        key, _, rest = _parse_adapter_key_line(entry)
        if key in seen_policy:
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} repeats `{key}` under `policy`")
        seen_policy.add(key)
        if key == _ADAPTER_KEY:
            if pos + 1 < len(block) and len(block[pos + 1][1]) - len(block[pos + 1][1].lstrip(" ")) > indent_len:
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a multi-line `{_ADAPTER_KEY}` value")
            val_text = _strip_comment(rest).strip()
            if val_text == "" or val_text in ("|", ">", "|-", ">-"):
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a non-scalar `{_ADAPTER_KEY}` value")
            try:
                val = _scalar(val_text)
            except FrontMatterError as exc:
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has an invalid `{_ADAPTER_KEY}` value") from exc
            if val is not False:
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} `{_ADAPTER_KEY}` must be false")
            flag_count += 1
    if flag_count != 1:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} must set `{_ADAPTER_KEY}: false` once under `policy`")


def agents_adapter_bytes(existing: bytes | None) -> bytes:
    """The adapter file with `policy.allow_implicit_invocation: false` set and every other key kept as written.

    No existing file gives the two-line default. A plain block-style file gets the one line set or added under
    `policy:` (or a new `policy:` block at the end); a shape that cannot be edited line by line (a document marker,
    flow style, block or multi-line quoted scalars, indented root keys, a quoted or repeated `policy` key, or a
    `policy` with an inline value) raises AdapterConflict, so the caller refuses before it replaces anything.
    """
    if existing is None:
        out = AGENTS_ADAPTER_TEXT.encode("utf-8")
        _verify_agents_adapter(out)
        return out
    try:
        raw = existing.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} is not valid UTF-8") from exc
    bom = "\ufeff" if raw.startswith("\ufeff") else ""
    text = raw[len(bom):]
    if not text.strip():
        out = (bom + AGENTS_ADAPTER_TEXT).encode("utf-8")
        _verify_agents_adapter(out)
        return out
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if any(has_control_chars(line) for line in lines):
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} contains control characters")
    _check_adapter_lines(lines)
    first_content = next((line for line in lines if line.strip() and not line.lstrip().startswith("#")), None)
    if first_content is not None and first_content[0] in " \t":
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} top-level keys must start at column 0")
    top = [line for line in lines if line and line[0] not in " \t#"]
    if any(re.match(r"(---|\.\.\.)(\s|$)|[{\[\-\?]", line) for line in top):
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} is not a plain block mapping")
    policy: list[int] = []
    for i, line in enumerate(lines):
        if line and line[0] not in " \t#":
            key, quoted, rest = _parse_adapter_key_line(line)
            if key == "policy":
                if quoted or _strip_comment(rest).strip() != "":
                    raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a `policy` entry the installer will not rewrite")
                policy.append(i)
    if len(policy) > 1:
        raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a `policy` entry the installer will not rewrite")
    flag = f"{_ADAPTER_KEY}: false"
    if not policy:
        lines += ["policy:", f"  {flag}"]
    else:
        start = policy[0] + 1
        end = start
        while end < len(lines) and (not lines[end].strip() or lines[end][0] in " \t#"):
            end += 1
        while end > start and not lines[end - 1].strip():
            end -= 1
        content_indices = [i for i in range(start, end) if lines[i].strip() and lines[i].lstrip()[0] != "#"]
        for i in content_indices:
            if "\t" in re.match(r"[ \t]*", lines[i]).group():
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} indents with a tab")
        indent = re.match(r" *", lines[content_indices[0]]).group() if content_indices else "  "
        if any(len(lines[i]) - len(lines[i].lstrip(" ")) < len(indent) for i in content_indices):
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has inconsistent indentation under `policy`")
        current: list[int] = []
        for pos, i in enumerate(content_indices):
            if len(lines[i]) - len(lines[i].lstrip(" ")) != len(indent):
                continue
            entry = lines[i][len(indent):]
            if entry.startswith(("- ", "-")) or entry == "-" or entry[0] in "{[":
                raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a non-mapping entry under `policy`")
            key, _, rest = _parse_adapter_key_line(entry)
            if key == _ADAPTER_KEY:
                rest_clean = _strip_comment(rest).strip()
                if rest_clean in ("|", ">", "|-", ">-") or (
                    pos + 1 < len(content_indices)
                    and len(lines[content_indices[pos + 1]]) - len(lines[content_indices[pos + 1]].lstrip(" ")) > len(indent)
                ):
                    raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} has a multi-line `{_ADAPTER_KEY}` value")
                current.append(i)
        if len(current) > 1:
            raise AdapterConflict(f"{AGENTS_ADAPTER_PATH} repeats `{_ADAPTER_KEY}`")
        if current:
            lines[current[0]] = f"{indent}{flag}"
        else:
            lines.insert(start, f"{indent}{flag}")
    out = (bom + newline.join(lines) + newline).encode("utf-8")
    _verify_agents_adapter(out)
    return out


def read_fm(path: Path) -> dict[str, Any]:
    """Front matter of a file, or {} when absent/unreadable (use parse_front_matter to see errors)."""
    try:
        fm, _ = parse_front_matter(read_text(path))
    except (FrontMatterError, OSError, UnicodeDecodeError):
        return {}
    return fm or {}


def load_catalog(root: Path) -> dict[str, dict[str, Any]]:
    """Every module the template knows about, installed or not (tools/modules.json)."""
    p = root / "tools" / "modules.json"
    if not p.exists():
        return {}
    return json.loads(read_text(p)).get("modules", {})


def module_present(root: Path, module: dict[str, Any]) -> bool:
    return any((root / p).exists() for p in module.get("paths", []))


def load_modules(root: Path) -> dict[str, dict[str, Any]]:
    """Installed modules only: a module is installed while any of its paths exists."""
    return {n: m for n, m in load_catalog(root).items() if module_present(root, m)}


def module_of(rel: str, modules: dict[str, dict[str, Any]]) -> str | None:
    rel = rel.strip("/")
    for name, m in modules.items():
        for p in m.get("paths", []):
            p = p.strip("/")
            if rel == p or rel.startswith(p + "/"):
                return name
    return None


def check_task_role(root: Path, role: Any, task: str) -> None:
    """Raise ValueError when a task's declared `needs_role` is not an installed role.

    The message names the task and is shared by the checker and the harness. Omitted, null or empty is
    compatible: the task needs no particular role.
    """
    if role is None or (isinstance(role, str) and not role.strip()):
        return
    if not isinstance(role, str):
        raise ValueError(
            f"eval task '{task}': needs_role {role!r} is not a role name ({type(role).__name__}); "
            "omit it or use a role name"
        )
    name = role.strip()
    if name in (".", "..") or "/" in name or "\\" in name:
        raise ValueError(f"eval task '{task}': needs_role '{name}' is not a valid role name")
    if not (root / "agents" / "roles" / name).is_dir():
        raise ValueError(f"eval task '{task}': needs_role '{name}' is not an installed role; fix the task or add the role")


def folder_owners(root: Path) -> dict[str, str]:
    """Folder (posix, no trailing slash) -> role, from `owner_role` in that folder's README.md."""
    owners: dict[str, str] = {}
    for p in iter_markdown(root):
        if p.name != "README.md":
            continue
        role = read_fm(p).get("owner_role")
        if role:
            folder = p.parent.relative_to(root).as_posix()
            owners["" if folder == "." else folder] = str(role)
    return owners


def owner_of(rel: str, owners: dict[str, str]) -> str | None:
    """Nearest-ancestor owner of a path (a deeper README overrides a shallower one)."""
    parts = rel.strip("/").split("/")
    for n in range(len(parts), -1, -1):
        key = "/".join(parts[:n])
        if key in owners:
            return owners[key]
    return None


def apply_tokens(text: str, mapping: dict[str, str]) -> str:
    for k, v in mapping.items():
        text = text.replace(k, v)
    return text


class TargetsError(ValueError):
    """agents/adapters/targets.json is invalid or would generate files outside the repository."""


def targets_shape_problem(targets: Any) -> str | None:
    """One-line problem with a parsed targets.json, or None when its shape is valid.

    The single shape rule shared by check.py and sync_agents.py: the document is an object
    mapping each adapter name to its own config object.
    """
    if not isinstance(targets, dict) or any(not isinstance(cfg, dict) for cfg in targets.values()):
        return "must be an object mapping target names to config objects"
    return None


def load_targets(root: Path) -> dict[str, dict[str, Any]]:
    p = root / "agents" / "adapters" / "targets.json"
    if not p.exists():
        return {}
    try:
        targets = json.loads(read_text(p))
    except (ValueError, RecursionError) as exc:
        raise TargetsError(f"invalid JSON: {exc}") from exc
    except OSError as exc:
        raise TargetsError(f"cannot read configuration: {exc}") from exc
    problem = targets_shape_problem(targets)
    if problem:
        raise TargetsError(problem)
    extra = sorted(n for n in targets if n != "claude")
    if extra:
        raise TargetsError(
            f"unsupported targets {', '.join(map(repr, extra))}: remove them; sync_agents.py supports only 'claude'"
        )
    claude = targets.get("claude", {})
    for key, default in (("agents_dir", ".claude/agents"), ("skills_dir", ".claude/skills")):
        value = claude.get(key, default)
        if not isinstance(value, str) or not inside_root(root, value, resolve=bool(claude.get("enabled"))):
            raise TargetsError(
                f"claude.{key} must be a non-empty relative path inside the repository "
                f"(no backslashes or '..' segments), got {value!r}"
            )
    return targets


def valid_session_alias(value: object) -> bool:
    return isinstance(value, str) and SESSION_ALIAS_RE.fullmatch(value) is not None


def agent_independence_problem(
    built_by: str,
    reviewed_by: str,
    tier: int,
    built_session: str = "",
    reviewed_session: str = "",
) -> str | None:
    """Why builder and reviewer records fail the independence rule at this tier, or None.

    Tier 0 has no independence rule. At tier 1 and above: both roles must be recorded,
    built_by must differ from reviewed_by. When both records carry a session alias,
    the aliases must differ. The same model in a fresh session is allowed and older
    records without session fields stay valid.
    """
    if tier < INDEPENDENT_TIER:
        return None
    b_role = built_by.strip().lower()
    r_role = reviewed_by.strip().lower()
    if not b_role or not r_role:
        return f"both built_by and reviewed_by must be recorded at tier {tier}"
    if b_role == r_role:
        return f"role '{reviewed_by.strip()}' built this item and cannot review it at tier {tier}"
    b_sess = built_session.strip()
    r_sess = reviewed_session.strip()
    if b_sess and r_sess and b_sess == r_sess:
        return f"the same session alias was recorded for the build and review at tier {tier}"
    return None


ITEM_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass
class Item:
    id: str
    path: Path
    record: Path  # the file whose front matter is the item's record: brief.md in a folder, the item file when light
    light: bool


def iter_items(root: Path) -> Iterator[Item]:
    items = root / "work" / "items"
    if not items.is_dir():
        return
    for p in sorted(items.iterdir()):
        if p.name.startswith((".", "_")) or p.name.lower() == "readme.md":
            continue
        if p.is_dir():
            yield Item(p.name, p, p / "brief.md", False)
        elif p.suffix == ".md":
            yield Item(p.stem, p, p, True)


def legacy_handoff(item: Item) -> bool:
    """True for a full item folder that still holds handoff.md, the record file of the earlier lifecycle."""
    return not item.light and (item.path / "handoff.md").is_file()


def legacy_handoff_fix(item: Item) -> str:
    """The one-line manual fix for an item folder left over from the earlier lifecycle (no automatic migration)."""
    return (
        f"{item.id}/handoff.md is the earlier item record: move its front matter (the block between the --- lines) to the "
        f"top of {item.id}/brief.md, use the statuses {', '.join(STATUSES)}, then delete handoff.md"
    )


def find_item(root: Path, query: str) -> Item:
    items = list(iter_items(root))
    exact = [i for i in items if i.id == query]
    if exact:
        return exact[0]
    partial = [i for i in items if query in i.id]
    if len(partial) == 1:
        return partial[0]
    if not partial:
        raise LookupError(f"no work item matches '{query}'")
    raise LookupError(f"'{query}' is ambiguous: " + ", ".join(i.id for i in partial))


# --------------------------------------------------------------- git worktrees
def worktree_entries(root: Path) -> list[dict[str, str]]:
    """The worktrees of this repository, the main one first, as `git worktree list --porcelain` names them."""
    res = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or "git worktree list failed")
    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in res.stdout.splitlines() + [""]:
        if not line.strip():
            if current:
                entries.append(current)
                current = {}
            continue
        key, _, value = line.partition(" ")
        current[key] = value
    return entries


def private_file(root: Path, rel: str) -> bool:
    """True when Git cannot commit `rel`: it is ignored and not tracked, or there is no repository at all."""
    try:
        res = subprocess.run(["git", "-C", str(root), "check-ignore", "-q", rel], capture_output=True, timeout=15)
        if res.returncode in (0, 1):
            return res.returncode == 0  # 1 also for a tracked file, whatever .gitignore says
    except (OSError, subprocess.SubprocessError):
        pass
    return not any((folder / ".git").exists() for folder in (root, *root.parents))


# --------------------------------------------------------- human queue parsing
QUEUE_FILE = "work/HUMAN.md"
Q_ID = r"Q-(?:\d{8}-[0-9a-f]{6}|\d{4})"  # the short form is from before 2026-12: older entries stay readable
Q_HEAD_RE = re.compile(rf"^### ({Q_ID}): (.+)$")
Q_FIELD_RE = re.compile(r"^- ([a-z_]+): (.*)$")
Q_REQUIRED = ("asked_by", "date", "recommended", "if_no_answer", "cost_of_wrong")


def parse_queue(text: str) -> list[dict[str, Any]]:
    """The waiting questions: every `### ` block that is not under the `## Answered` heading of an older file.

    `lines` is the block as written, `line` its first line number, `id` is None when the heading is malformed."""
    waiting = True
    cur: dict[str, Any] | None = None
    out: list[dict[str, Any]] = []
    for n, line in enumerate(text.split("\n"), start=1):
        if line.startswith("## "):
            waiting, cur = line.strip() != "## Answered", None
        elif waiting and line.startswith("### "):
            m = Q_HEAD_RE.match(line)
            cur = {"id": m.group(1) if m else None, "title": (m.group(2) if m else line[4:]).strip(),
                   "fields": {}, "line": n, "lines": [line]}
            out.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
            fm = Q_FIELD_RE.match(line)
            if fm:
                cur["fields"][fm.group(1)] = fm.group(2).strip()
    for q in out:
        while not q["lines"][-1].strip():
            q["lines"].pop()
    return out


# The two lines under "## Limits" in the root AGENTS.md that scripts read, with the values they know.
PROJECT_LINES = {
    "Who may merge": ("the user", "agents"),
    "Red CI": ("may be merged with a reason", "must be green"),
}
# value when the line is missing, value when it is there but cannot be read
_LINE_MISSING = {"Who may merge": "the user", "Red CI": "may be merged with a reason"}
_LINE_UNREADABLE = {"Who may merge": "the user", "Red CI": "must be green"}


def _code_fence(line: str, fence: tuple | None) -> tuple[tuple | None, bool]:
    """(the code fence open after this line or None, whether the line belongs to a fence); `fence` was open before it.
    A fence is (its signs, its column, whether it began in a list entry). It closes with at least as many of the same
    signs and nothing after them, at most three spaces deeper; one that begins on
    the line of a list sign also ends with that entry. Three backticks with more in the line are no fence."""
    line = line.expandtabs(4)
    if fence:
        mark, column, in_entry = fence
        if not in_entry or not line.strip() or len(line) - len(line.lstrip(" ")) >= column:
            end = re.fullmatch(r"( *)(`{3,}|~{3,}) *", line)
            closed = end and len(end[1]) <= column + 3 and end[2][0] == mark[0] and len(end[2]) >= len(mark)
            return None if closed else fence, True
    start = re.match(r"( *(?:(?:[-*+]|\d{1,9}[.)]) +)*)(`{3,}|~{3,})(.*)", line)
    if not start or (start[2][0] == "`" and "`" in start[3]):
        return None, False
    return (start[2], len(start[1]), bool(start[1].strip())), True


def limits_part(text: str, unclosed_counts: bool = False) -> str:
    """The lines from the heading `## Limits` up to the next line that starts with `## `. Without that heading the
    whole file counts as limits. A heading inside a code block or a comment is none. A second `## Limits` counts too.
    With `unclosed_counts` a code block or comment that never ends makes the whole file count: it may hide a heading."""
    kept, inside, fence, comment = [], False, None, False
    for line in text.splitlines():
        was_comment, in_code = comment, False
        if not comment:
            fence, in_code = _code_fence(line, fence)
        if not in_code:
            for token in re.findall(r"<!--|-->", line):
                comment = token == "<!--"
        if not was_comment and not in_code and re.match(r"##[ \t]", line):
            inside = re.fullmatch(r"##[ \t]+limits[ \t]*#*[ \t]*", line, re.I) is not None
        if inside:
            kept.append(line.rstrip())
    if unclosed_counts and (fence or comment):
        kept = []
    return "\n".join(kept or [line.rstrip() for line in text.splitlines()]).strip()


def limits_changed(before: str | None, after: str | None) -> bool:
    """Does a change to AGENTS.md need the one look by a second agent? None stands for a file that is not there."""
    return limits_part(before or "", True) != limits_part(after or "", True)


def project_lines(text: str) -> tuple[dict[str, str], list[str]]:
    """(values, notes), read from the limits part only: that part gets the second look. A line counts when it is
    a list entry `- <name>: <value>`; bold, capitals, spaces and one final full stop do not matter. Two entries with one
    name, or any other value, are unreadable."""
    values: dict[str, str] = {}
    notes: list[str] = []
    whole, text = text, limits_part(text)
    # An example or a line that somebody switched off gives no permission. An unclosed one runs to the end.
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
    kept, fence = [], None
    for line in text.splitlines():
        fence, in_code = _code_fence(line, fence)
        if not in_code:
            kept.append(line)
    text = "\n".join(kept)
    for name, allowed in PROJECT_LINES.items():
        entry = re.compile(r"[ \t]*[-*+][ \t]+" + re.escape(name) + r"[ \t]*:(.*)", re.I)
        found = [m.group(1) for line in text.splitlines() if (m := entry.fullmatch(re.sub(r"\*\*|__|`", "", line)))]
        cleaned = [" ".join(v.lower().split()).removesuffix(".") for v in found]
        if not found and re.search(r"^[ \t]*[-*+][ \t*_`]*" + re.escape(name) + r"[ \t*_`]*:", whole, re.I | re.M):
            values[name] = _LINE_UNREADABLE[name]
            notes.append(f'the line "{name}" stands outside "## Limits": using "{values[name]}"')
        elif not found:
            values[name] = _LINE_MISSING[name]
            notes.append(f'no line "{name}": using "{values[name]}"')
        elif len(found) == 1 and cleaned[0] in allowed:
            values[name] = cleaned[0]
        else:
            values[name] = _LINE_UNREADABLE[name]
            notes.append(f'cannot read the line "{name}" ({"; ".join(v.strip() for v in found)}): using '
                         f'"{values[name]}". Possible: ' + " / ".join(allowed))
    return values, notes
