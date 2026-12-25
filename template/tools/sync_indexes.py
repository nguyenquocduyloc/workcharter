#!/usr/bin/env python3
"""Regenerate every derived index in the repo from its source of truth.

Outputs (deterministic, so `--check` can detect drift):
  docs/INDEX.md              one line per doc, grouped by audience then type, from front-matter `summary`
  docs/<folder>/INDEX.md     only when one folder (docs/dev/reference, docs/decisions, ...) has more than
                             SPLIT_THRESHOLD docs; it then lists every doc of that folder
  docs/dev/reference/repo-map.md top-level folders and workspace components, from each folder README `summary`
  docs/dev/reference/modules.md  installed modules and how to cut them
  work/ACTIVE.md             board of work items, from the front matter of each item
  agents/ROSTER.md           roles, the skills each lists, ownership and item files, from agents/roles/<role>/ROLE.md
  memory/MEMORY.md           one line per fact file in memory/, from each fact's front matter

A docs/<folder>/INDEX.md that this tool did not generate is kept as it is.
Such a folder is not split: its docs are listed in docs/INDEX.md.
A generated file that somebody edited by hand is kept and named, never overwritten.

Usage: python3 tools/sync_indexes.py [--check | --force]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _generated  # noqa: E402
from _lib import (  # noqa: E402
    DOCS_FOLDER_AUDIENCE, FM_RE, GENERATED_BANNER, MEMORY_DIR, MEMORY_INDEX, MEMORY_TYPES, SKIP_DIRS, TYPE_FOLDERS,
    TYPED_AUDIENCE_DIRS, FrontMatterError, doc_audience, doc_type_dir, folder_owners, iter_docs, iter_items,
    load_modules, load_roles, parse_front_matter, read_fm, read_text, repo_root, write_bytes,
)

SPLIT_THRESHOLD = 40
BOARD_LIMIT = 60
STATUS_ORDER = ["doing", "todo", None, "done"]  # None: a status an earlier version had, or an unknown one
AUDIENCE_ORDER = ["dev", "user", "product", "ops", "security"]
AUDIENCE_TITLES = {
    "dev": "Contributors (dev)",
    "user": "End users (user)",
    "product": "Product and design (product)",
    "ops": "Operations (ops)",
    "security": "Security (security)",
}
GROUP_ORDER = ["tutorials", "how-to", "reference", "explanation", "decisions"]
GROUP_TITLES = {
    "tutorials": "Tutorials (learn)",
    "how-to": "How-to guides (do)",
    "reference": "Reference (look up)",
    "explanation": "Explanation (understand)",
    "decisions": "Decisions (ADRs)",
}
TAGGED = ("placeholder", "draft", "deprecated", "proposed", "superseded", "rejected")
FALLBACK_SUMMARY = {
    ".github": "CI workflow, Dependabot config, pull-request template, CODEOWNERS and repository rulesets.",
}


def _front(title: str, type_: str, summary: str, owner: str) -> str:
    return (
        "---\n"
        f"title: {title}\n"
        f"type: {type_}\n"
        "status: generated\n"
        f"summary: {summary}\n"
        f"owner_role: {owner}\n"
        "---\n"
        f"{GENERATED_BANNER}\n"
    )


# ------------------------------------------------------------------ docs index
def _is_generated(path: Path) -> bool:
    """A regular file, not a link, that is UTF-8 and has the banner as a whole line."""
    if path.is_symlink() or not path.is_file():
        return False
    try:
        text = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return GENERATED_BANNER in text.replace("\r\n", "\n").split("\n")


def _fm_of(text: str) -> dict:
    try:
        fm, _ = parse_front_matter(text)
    except FrontMatterError:
        return {}
    return fm or {}


def _opening(path: Path) -> tuple[str, str]:
    """The first heading and the first sentence of a page: what an index shows when the top lines do not say it."""
    try:
        text = read_text(path)
        try:
            text = parse_front_matter(text)[1]
        except FrontMatterError:
            text = FM_RE.sub("", text, count=1)
    except (OSError, UnicodeDecodeError):
        return "", ""
    heading = ""
    for block in re.split(r"\n[ \t]*\n", re.sub(r"<!--.*?-->|^(`{3,}|~{3,}).*?^\1", "", text, flags=re.S | re.M)):
        lines = [line.strip() for line in block.strip().splitlines()]
        if lines and (m := re.match(r"#{1,6}\s+(.+?)\s*#*$", lines[0])):
            heading = heading or m[1]
            lines = lines[1:]
        words = " ".join(lines)
        # A link is written for the page itself: in the index it would point somewhere else.
        words = re.sub(r"(?<!!)\[([^\[\]]*)\]\([^)]*\)", r"\1", words)
        if not words or words[0] in "|>#-*+![=<" or re.match(r"\d+[.)] ", words):
            continue
        sentence = re.split(r"(?<=[.!?])\s", words, maxsplit=1)[0]
        return heading, sentence if len(sentence) <= 240 else sentence[:239].rstrip() + "…"
    return heading, ""


@dataclass
class Entry:
    title: str
    rel: str  # path relative to docs/
    summary: str
    status: str
    group: str  # the folder the doc sits in: "dev/reference", "decisions", "operations", "(top level)"
    audience: str | None  # the `audience:` key, else the audience the top-level folder implies, else None (shared)
    implied: str | None  # the audience the folder alone implies

    @property
    def section(self) -> str:
        return self.group.rsplit("/", 1)[-1]


def _group_of(parts: tuple[str, ...]) -> str:
    if len(parts) == 1:
        return "(top level)"
    type_dir = doc_type_dir(parts)
    if type_dir and type_dir != "decisions":
        return f"{parts[0]}/{type_dir}"
    return parts[0]


def _is_folder_guide(parts: tuple[str, ...]) -> bool:
    """The README.md of docs/<folder>/ or of a type folder under an audience: it guides, it is not listed."""
    if parts[-1] != "README.md":
        return False
    return len(parts) <= 2 or (len(parts) == 3 and parts[0] in TYPED_AUDIENCE_DIRS and parts[1] in TYPE_FOLDERS)


def _doc_entries(root: Path, virtual: dict[Path, str]) -> list[Entry]:
    """Every doc the index lists.

    `virtual` holds other generated docs about to be written (repo-map, modules), so the index
    is already correct after a single sync pass instead of changing on the second one.
    """
    entries: list[Entry] = []
    docs = root / "docs"
    paths = set(iter_docs(root)) | {p for p in virtual if docs in p.parents and not p.name.startswith("_")}
    for p in sorted(paths):
        rel = p.relative_to(docs)
        if rel.name == "INDEX.md" or _is_folder_guide(rel.parts):
            continue
        fm = _fm_of(virtual[p]) if p in virtual else read_fm(p)
        heading, sentence = ("", "") if fm.get("title") and fm.get("summary") else _opening(p)
        entries.append(Entry(
            title=str(fm.get("title") or heading or rel.stem.replace("-", " ").title()),
            rel=rel.as_posix(),
            summary=str(fm.get("summary") or sentence or "(no summary)"),
            status=str(fm.get("status") or ""),
            group=_group_of(rel.parts),
            audience=doc_audience(rel.parts, fm),
            implied=DOCS_FOLDER_AUDIENCE.get(rel.parts[0]) if len(rel.parts) > 1 else None,
        ))
    return entries


def _line(title: str, path: str, summary: str, status: str) -> str:
    tag = f" _({status})_" if status in TAGGED else ""
    return f"- [{title}]({path}) — {summary}{tag}"


def _section_title(section: str) -> str:
    return GROUP_TITLES.get(section, section.replace("-", " ").title())


def _section_key(section: str) -> tuple[int, int, str]:
    """Type folders and decisions in teaching order, then other folders A-Z, then top-level files."""
    if section in GROUP_ORDER:
        return (0, GROUP_ORDER.index(section), section)
    return (2, 0, section) if section == "(top level)" else (1, 0, section)


def _guide(root: Path, groups: set[str]) -> str:
    """' — [folder guide](...)' when a section comes from exactly one folder that has a README."""
    if len(groups) == 1:
        g = next(iter(groups))
        if g != "(top level)" and (root / "docs" / g / "README.md").exists():
            return f" — [folder guide]({g}/README.md)"
    return ""


def _audience_folders(root: Path, audience: str) -> list[str]:
    return [f for f, a in DOCS_FOLDER_AUDIENCE.items() if a == audience and (root / "docs" / f).is_dir()]


def build_docs_indexes(root: Path, virtual: dict[Path, str]) -> dict[Path, str]:
    by_group: dict[str, list[Entry]] = {}
    for e in _doc_entries(root, virtual):
        by_group.setdefault(e.group, []).append(e)

    out: dict[Path, str] = {}
    placed: dict[tuple[str | None, str], list[tuple[str, str]]] = {}  # (audience, section) -> [(sort key, line)]
    feeders: dict[tuple[str | None, str], set[str]] = {}  # (audience, section) -> folders that feed it
    for group, items in sorted(by_group.items()):
        items = sorted(items, key=lambda e: e.rel)
        section = items[0].section
        index = root / "docs" / group / "INDEX.md"
        own_index = os.path.lexists(index) and not _is_generated(index)
        if len(items) > SPLIT_THRESHOLD and group != "(top level)" and not own_index:
            # A big folder keeps its own index listing all of its docs; the main index points to it under the
            # audience the folder implies (an `audience:` key only regroups docs that the main index lists).
            key = (items[0].implied, section)
            pointer = f"- [{len(items)} documents — see the section index]({group}/INDEX.md)"
            placed.setdefault(key, []).append((group, pointer))
            feeders.setdefault(key, set()).add(group)
            title = f"{_section_title(section)} index ({group})"
            sub = [
                _front(title, "index", f"Generated one-line-per-doc map of docs/{group}/.", "orchestrator"),
                f"# {title}",
                "",
            ]
            sub += [_line(e.title, Path(e.rel).relative_to(group).as_posix(), e.summary, e.status) for e in items]
            out[index] = "\n".join(sub) + "\n"
            continue
        for e in items:
            key = (e.audience, section)
            placed.setdefault(key, []).append((e.rel, _line(e.title, e.rel, e.summary, e.status)))
            feeders.setdefault(key, set()).add(group)

    lines = [
        _front("Docs index", "index",
               "Generated one-line-per-doc map of docs/. Read this first, then open only what the task needs.",
               "orchestrator"),
        "# Docs index",
        "",
        "Pick your audience, then what you need: learn, do a task, look up a fact, or understand why.",
        "Placeholders are empty on purpose: fill them or delete them (`python3 tools/check.py --stubs` lists them).",
        "",
    ]
    known = [a for a in AUDIENCE_ORDER if any(k[0] == a for k in placed) or _audience_folders(root, a)]
    other = sorted({k[0] for k in placed if k[0] is not None and k[0] not in AUDIENCE_ORDER})
    for a in known + other:
        sections = sorted({k[1] for k in placed if k[0] == a}, key=_section_key)
        folders = _audience_folders(root, a)
        home = (f" — [folder guide]({folders[0]}/README.md)"
                if len(folders) == 1 and (root / "docs" / folders[0] / "README.md").exists() else "")
        lines += [f"## {AUDIENCE_TITLES.get(a, a.title())}{home}", ""]
        if not sections:
            lines += ["_No documents yet._", ""]
            continue
        show_sections = len(sections) > 1 or sections[0] in GROUP_ORDER
        for s in sections:
            if show_sections:
                lines += [f"### {_section_title(s)}{_guide(root, feeders[(a, s)])}", ""]
            lines += [line for _, line in sorted(placed[(a, s)])]
            lines.append("")
    for s in sorted({k[1] for k in placed if k[0] is None}, key=_section_key):  # shared docs: decisions, top level
        lines += [f"## {_section_title(s)}{_guide(root, feeders[(None, s)])}", ""]
        lines += [line for _, line in sorted(placed[(None, s)])]
        lines.append("")
    out[root / "docs" / "INDEX.md"] = "\n".join(lines).rstrip() + "\n"
    return out


# ------------------------------------------------------------------- repo map
def build_repo_map(root: Path) -> str:
    modules = load_modules(root)
    mod_of: dict[str, str] = {}
    for name, m in modules.items():
        for path in m.get("paths", []):
            top = path.strip("/").split("/")[0]
            # a whole top-level folder is "a module folder"; so is a hidden tool folder (.github) the module's files live in
            if top == path.strip("/") or top.startswith("."):
                mod_of[top] = name
    rows = []
    for d in sorted(root.iterdir()):
        # .github is listed only while its module is installed.
        if not d.is_dir() or d.name in SKIP_DIRS or (d.name.startswith(".") and d.name not in mod_of):
            continue
        readme = d / "README.md"
        summary = read_fm(readme).get("summary") if readme.exists() else None
        summary = summary or FALLBACK_SUMMARY.get(d.name) or "(no README.md: add one with a `summary`)"
        mod = f" `[module: {mod_of[d.name]}]`" if d.name in mod_of else ""
        rows.append(f"| `{d.name}/` | {summary}{mod} |")
    ws_rows = []
    for folder in ("apps", "packages"):
        base = root / folder
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            if not child.is_dir() or child.name.startswith((".", "_")) or child.name in SKIP_DIRS:
                continue
            fm = read_fm(child / "README.md") if (child / "README.md").exists() else {}
            summary = fm.get("summary") or "(no README.md: add one with a `summary`)"
            raw_deps = fm.get("depends_on") or []
            deps = [str(x).strip() for x in (raw_deps if isinstance(raw_deps, list) else [raw_deps]) if str(x).strip()]
            dep_str = ", ".join(f"`{x}`" for x in deps) if deps else "—"
            ws_rows.append(f"| `{folder}/{child.name}/` | {summary} | {dep_str} |")
    ws_section = ""
    if ws_rows:
        ws_section = (
            "\n## Workspace components\n\n"
            "| Component | Purpose | Depends on |\n|---|---|---|\n"
            + "\n".join(ws_rows) + "\n"
        )
    return (
        _front("Repo map", "reference", "Generated table of top-level folders, workspace components, and what each is for.", "orchestrator")
        + "# Repo map\n\n| Folder | Purpose |\n|---|---|\n" + "\n".join(rows) + "\n" + ws_section
    )


def build_modules_doc(root: Path) -> str:
    modules = load_modules(root)
    lines = [
        _front("Modules", "reference",
               "Generated registry of the optional modules installed here and how to cut each one.", "orchestrator"),
        "# Modules",
        "",
        "Optional capabilities live in self-contained paths. Core never links into them (`check.py` enforces it).",
        "Preview a cut with `python3 tools/remove_module.py <name>`; apply it with `--apply`.",
        "",
    ]
    if not modules:
        lines.append("_No optional modules are installed in this repo (profile: lean)._")
    else:
        lines += ["| Module | What it is | Paths |", "|---|---|---|"]
        for name, m in sorted(modules.items()):
            paths = ", ".join(f"`{p}`" for p in m.get("paths", []))
            lines.append(f"| `{name}` | {m.get('summary', '')} | {paths} |")
        notes = [(n, m["removal_notes"]) for n, m in sorted(modules.items()) if m.get("removal_notes")]
        if notes:
            lines += ["", "## Removal notes", ""]
            lines += [f"- **{n}**: {note}" for n, note in notes]
    return "\n".join(lines) + "\n"


# ----------------------------------------------------------------- work board
def _cell(value: object) -> str:
    """One table cell: a pipe or a backslash must not end it, and a missing value shows as a dash."""
    text = "" if value is None else str(value).strip()
    return text.replace("\\", "\\\\").replace("|", "\\|") or "-"


def build_board(root: Path) -> str:
    rows = []
    for item in iter_items(root):
        fm, unreadable = None, ""
        if item.record.exists():
            try:
                fm, _ = parse_front_matter(read_text(item.record))
            except FrontMatterError:
                pass
            except (OSError, UnicodeDecodeError):
                unreadable = "unreadable"
        fm = fm or {}
        rows.append({
            "id": item.id,
            "status": unreadable or str(fm.get("status") or "?"),
            "title": fm.get("title") or item.id,
            # an item from an earlier version has owner_role and next_action
            "who": fm.get("who") or fm.get("owner_role"),
            "next": fm.get("next") or fm.get("next_action"),
            "pull_request": fm.get("pull_request"),
            # a folder without brief.md is linked as a folder: the board must never hold a broken link
            "link": (f"items/{item.record.name}" if item.light else
                     f"items/{item.id}/brief.md" if item.record.exists() else f"items/{item.id}/"),
        })
    other = STATUS_ORDER.index(None)
    rows.sort(key=lambda r: (STATUS_ORDER.index(r["status"]) if r["status"] in STATUS_ORDER else other,
                             r["status"], r["id"]))
    lines = [
        _front("Active work board", "index",
               "Generated board of in-flight work items. The orchestrator dispatches from this.", "orchestrator"),
        "# Active work board",
        "",
        "Dispatch rule: `agents/README.md`; states: `agents/protocols/lifecycle.md`. Change an item with `python3 tools/transition.py`.",
        "",
    ]
    if not rows:
        lines.append("_No work items yet. Create one with `python3 tools/new_item.py <slug>`._")
    else:
        lines += ["| State | Title | Who | Next step | Pull request |", "|---|---|---|---|---|"]
        for r in rows[:BOARD_LIMIT]:
            title = _cell(r["title"]).replace("[", "\\[").replace("]", "\\]")
            lines.append(f"| {_cell(r['status'])} | [{title}]({r['link']}) | {_cell(r['who'])} | {_cell(r['next'])} "
                         f"| {_cell(r['pull_request'])} |")
        if len(rows) > BOARD_LIMIT:
            lines.append(f"\n_{len(rows) - BOARD_LIMIT} more not shown. Archive finished work: `python3 tools/archive_item.py --sweep`._")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- roster
def build_roster(root: Path) -> str:
    roles = load_roles(root)
    owners = folder_owners(root)
    owned: dict[str, list[str]] = {}
    for folder, role in sorted(owners.items()):
        owned.setdefault(role, []).append(f"`{folder}/`" if folder else "`/`")
    lines = [
        _front("Agent roster", "reference",
               "Generated table of agent roles, the skills each lists, what each looks after, and which work-item files each writes.",
               "advisor"),
        "# Agent roster",
        "",
        "Who looks after a folder comes from its README's `owner_role` (nearest ancestor wins) plus each role's `ROLE.md` in `roles/<role>/`; a role's explicit `writes_files` claim takes precedence over an inherited folder owner. It keeps nobody else from changing the folder.",
        "A role's skills are the ones its charter lists in `skills:`; every skill lives in `skills/<name>/`.",
        "Dispatch rule: `README.md`; states and moves: `protocols/lifecycle.md`.",
        "",
        "| Role | Mission | Looks after | Item files | Skills |",
        "|---|---|---|---|---|",
    ]
    for name, r in sorted(roles.items()):
        fm = r["fm"] or {}
        own = list(owned.get(name, []))
        own += [f"`{f}`" for f in (fm.get("writes_files") or [])]
        items = ", ".join(f"`{f}`" for f in (fm.get("item_files") or [])) or "—"
        listed = fm.get("skills")
        skills = ", ".join(f"[`{s}`](skills/{s}/SKILL.md)" for s in (listed if isinstance(listed, list) else [])) or "—"
        lines.append(f"| [`{name}`](roles/{name}/ROLE.md) | {fm.get('mission', '(missing)')} | {', '.join(own) or '—'} | {items} | {skills} |")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------- memory
def build_memory_index(root: Path) -> str:
    """memory/MEMORY.md: one line per fact file, from its front matter. A malformed fact is listed as such, so the
    index never hides it (check.py reports the reason)."""
    facts: list[tuple[str, str, str]] = []
    for p in sorted((root / MEMORY_DIR).glob("*.md")):
        if p.name in ("README.md", MEMORY_INDEX):
            continue
        fm = read_fm(p)
        kind = str(fm.get("type") or "").strip()
        facts.append((p.stem, str(fm.get("description") or "").strip() or _opening(p)[1] or "(no description)", kind if kind in MEMORY_TYPES else "?"))
    lines = [
        "# Memory index",
        "",
        GENERATED_BANNER,
        "",
        "One line per fact, from each fact file's front matter. Read this at the start of a session, open only the facts the task needs."
        " What belongs here and how to add or retire a fact: [README.md](README.md).",
        "",
    ]
    if not facts:
        lines.append("_No facts yet._")
    else:
        lines += [f"- [{name}]({name}.md) ({kind}): {description}" for name, description, kind in facts]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- orchestration
def build_outputs(root: Path) -> dict[Path, str]:
    out: dict[Path, str] = {}
    if (root / "docs").is_dir():
        other: dict[Path, str] = {}
        reference = root / "docs" / "dev" / "reference"
        if reference.is_dir():
            other[reference / "repo-map.md"] = build_repo_map(root)
            other[reference / "modules.md"] = build_modules_doc(root)
        out.update(build_docs_indexes(root, other))
        out.update(other)
    if (root / "work").is_dir():
        out[root / "work" / "ACTIVE.md"] = build_board(root)
    if (root / "agents" / "roles").is_dir():
        out[root / "agents" / "ROSTER.md"] = build_roster(root)
    if (root / MEMORY_DIR).is_dir():
        out[root / MEMORY_DIR / MEMORY_INDEX] = build_memory_index(root)
    return out


def orphan_indexes(root: Path, outputs: dict[Path, str]) -> list[Path]:
    """Generated per-group indexes that no longer have a reason to exist."""
    docs = root / "docs"
    if not docs.is_dir():
        return []
    return [p for p in sorted(docs.rglob("INDEX.md")) if p not in outputs and _is_generated(p)]


def stale_outputs(root: Path) -> tuple[list[Path], list[Path]]:
    outputs = build_outputs(root)
    stale = [p for p, c in outputs.items() if not p.exists() or read_text(p) != c]
    return stale, orphan_indexes(root, outputs)


def _source_of(rel: str) -> str:
    """Where the text of a generated file comes from."""
    name = rel.rsplit("/", 1)[-1]
    return {
        "ACTIVE.md": "the item in work/items/", "ROSTER.md": "the charter in agents/roles/",
        MEMORY_INDEX: "the top lines of the fact in memory/", "modules.md": "tools/modules.json",
        "repo-map.md": "the README.md of the folder",
    }.get(name, "the top lines of the page in docs/")


def write_outputs(root: Path, force: bool = False) -> list[str]:
    """Bring every generated file up to date. Returns a log of what changed and of what was kept."""
    outputs = build_outputs(root)
    stale = {p.relative_to(root).as_posix(): c.encode("utf-8") for p, c in outputs.items()
             if not p.exists() or read_text(p) != c}
    orphans = [p.relative_to(root).as_posix() for p in orphan_indexes(root, outputs)]
    kept = set() if force else _generated.edited(root, [*stale, *orphans])
    log = [_generated.kept_line(rel, _source_of(rel)) for rel in sorted(kept)]
    for rel in kept:
        stale.pop(rel, None)
    for rel, data in stale.items():
        write_bytes(root / rel, data)
        log.append(f"updated {rel}")
    for rel in orphans:
        if rel not in kept:
            (root / rel).unlink()
            log.append(f"removed {rel}")
    _generated.note_written(root, stale)
    return log


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if any generated file is out of date")
    ap.add_argument("--force", action="store_true", help="also replace a generated file that somebody edited")
    args = ap.parse_args(argv)
    root = repo_root()
    if args.check:
        stale, orphans = stale_outputs(root)
        for p in stale:
            print(f"out of date: {p.relative_to(root).as_posix()}")
        for p in orphans:
            print(f"orphan generated index: {p.relative_to(root).as_posix()}")
        return 1 if (stale or orphans) else 0
    log = write_outputs(root, args.force)
    print("\n".join(log) if log else "indexes already up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
