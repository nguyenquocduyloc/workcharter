#!/usr/bin/env python3
"""The check of this repository. Red only for a real fault: something stops working, a link leads nowhere, or
something private becomes public. Everything else is a note and stops nobody.

Usage:
  python3 tools/check.py            refresh the generated copies, then check; exit 1 on any error
  python3 tools/check.py --secrets  look only for secrets, in files and in commits that were not pushed yet
  python3 tools/check.py --verbose  print every note instead of one summary per note code
  python3 tools/check.py --json     machine-readable findings
  python3 tools/check.py --stubs    list unfilled placeholders (never fails)

Levels: error (must fix), note (worth a look, never fails), info (placeholders: fill or delete).
Findings look like:  ERROR  <code>  <path>[:line]  <message>
On your machine it also runs the three sync tools: a generated file that is out of date is written again, one that
somebody edited is kept and named. With the variable CI set it writes nothing and only notes what is out of date.
The first run in a clone puts a pre-push hook in place that looks for secrets (tools/secret_scan.py).
Standard library only.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scan  # noqa: E402
import sync_agents  # noqa: E402
import sync_components  # noqa: E402
import sync_indexes  # noqa: E402
from _lib import (  # noqa: E402
    ACCESS_LEVELS, ACTIVE_STATUSES, ADR_STATUSES, AGENT_RE, AUDIENCES, DIATAXIS_DIRS, DOC_STATUSES,
    DOC_TYPES, FACT_NAME_RE, INDEPENDENT_TIER, ITEM_ID_RE, MEMORY_DIR, MEMORY_INDEX, MEMORY_TYPES, NEEDS_EVIDENCE,
    Q_REQUIRED, QUEUE_FILE, RESTRICTING_LEVELS, REVIEW_TIERS, ROLE_FILE, SESSION_ALIAS_FIELDS, SESSION_ALIAS_FORMAT,
    SKIP_DIRS, STALE_DAYS, STATUSES, TOOL_NAME_RE, TYPE_FOLDERS, SKILL_MAP_KEYS, SKILL_METADATA, SKILLS_DIR, FrontMatterError, TargetsError,
    agent_independence_problem, doc_type_dir, iter_docs, iter_items,
    iter_markdown, legacy_handoff, legacy_handoff_fix, load_catalog, load_modules, load_roles, load_targets,
    md_links, module_present, parse_date, parse_front_matter, parse_queue, private_file,
    read_fm, read_text, repo_root, resolve_link, skill_folders, check_task_role, has_control_chars, today, valid_session_alias,
)

ROOT_AGENTS_MAX_WORDS = 1000
NESTED_AGENTS_MAX_WORDS = 300
DOC_MAX_WORDS = 4000
SKILL_BODY_MAX_TOKENS = 1000
SKILL_REFERENCE_MAX_TOKENS = 2000
SKILL_NORMAL_READ = re.compile(r"^(?:- )?Normal-path read: `([^`]+)`[ \t]*$", re.M)
SKILL_COMPATIBILITY_MAX_CHARS = 500
SKILL_STUB_RE = re.compile(r"^\s*(?:(?:[-+*]|\d+[.)])\s+)?TODO:")
# Top-level SKILL.md fields: the Agent Skills specification set. A tool-specific field belongs in a generated adapter.
SKILL_FIELDS = ("name", "description", "license", "compatibility", "metadata", "allowed-tools")
SUMMARY_MAX = 240
ROLE_REQUIRED = ("role", "mission", "reads", "never", "done_when", "escalate_when")
# `skills` is required but may be an empty list, so it gets a presence test of its own (ROLE_REQUIRED rejects empty values).
TREE_CHARS = ("├──", "└──", "│  ")


@dataclass
class Finding:
    level: str
    code: str
    where: str
    msg: str


class Report:
    def __init__(self) -> None:
        self.items: list[Finding] = []

    def add(self, level: str, code: str, where: str, msg: str) -> None:
        self.items.append(Finding(level, code, where, msg))

    def error(self, code: str, where: str, msg: str) -> None:
        self.add("error", code, where, msg)

    def note(self, code: str, where: str, msg: str) -> None:
        self.add("note", code, where, msg)

    def info(self, code: str, where: str, msg: str) -> None:
        self.add("info", code, where, msg)

    def count(self, level: str) -> int:
        return sum(1 for f in self.items if f.level == level)


def rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


# ----------------------------------------------------------------------- docs
def check_docs(root: Path, rep: Report) -> None:
    for p in iter_docs(root):
        r = rel(root, p)
        text = read_text(p)
        try:
            fm, _ = parse_front_matter(text)
        except FrontMatterError as exc:
            rep.note("front-matter", r, str(exc))
            continue
        if fm is None:
            rep.note("front-matter", r, "missing front matter (title, type, status, summary)")
            continue
        missing = [k for k in ("title", "type", "status", "summary") if not str(fm.get(k) or "").strip()]
        if missing:
            rep.note("front-matter", r, f"missing keys: {', '.join(missing)}")
            continue
        typ, status, summary = str(fm["type"]), str(fm["status"]), str(fm["summary"])
        if typ not in DOC_TYPES:
            rep.note("doc-type", r, f"type '{typ}' not in {', '.join(DOC_TYPES)}")
        allowed = set(DOC_STATUSES) | (set(ADR_STATUSES) if typ == "decision" else set())
        if status not in allowed:
            rep.note("doc-status", r, f"status '{status}' not in {', '.join(sorted(allowed))}")
        if len(summary) > SUMMARY_MAX:
            rep.note("summary-length", r, f"summary is {len(summary)} chars; keep it to one sentence (<= {SUMMARY_MAX})")
        parts = p.relative_to(root / "docs").parts
        if len(parts) > 1 and parts[0] in TYPE_FOLDERS:
            rep.note("docs-layout", r, f"type folders live under an audience folder: use docs/dev/{parts[0]}/ "
                      f"(for people building the project) or docs/user/{parts[0]}/ (for its end users)")
        type_dir = doc_type_dir(parts)
        if type_dir and typ not in ("index", "meta") and typ != DIATAXIS_DIRS[type_dir]:
            folder = type_dir if type_dir == "decisions" else f"{parts[0]}/{type_dir}"
            rep.note("diataxis", r, f"type '{typ}' does not belong in docs/{folder}/ (expects '{DIATAXIS_DIRS[type_dir]}')")
        audience = str(fm.get("audience") or "").strip()
        if audience and audience not in AUDIENCES:
            rep.note("doc-audience", r, f"audience '{audience}' not in {', '.join(AUDIENCES)}")
        if status == "placeholder":
            rep.info("placeholder", r, "unfilled placeholder: fill it or delete it")
        elif summary.upper().startswith("TODO"):
            rep.info("placeholder", r, "summary still says TODO: write the one-sentence summary")
        n_words = len(text.split())
        if status != "generated" and n_words > DOC_MAX_WORDS:
            rep.note("doc-size", r, f"{n_words} words; split by topic so agents can load only what they need")
        if "related_code" in fm:
            _check_related_code(root, p, fm, rep)


def _check_related_code(root: Path, p: Path, fm: dict, rep: Report) -> None:
    r = rel(root, p)
    paths = fm.get("related_code") or []
    paths = paths if isinstance(paths, list) else [paths]
    for code_path in map(str, paths):
        if any(c in code_path for c in "*?["):
            continue
        if not (root / code_path).exists():
            rep.note("related-code", r, f"related_code path does not exist: {code_path}")


def check_adrs(root: Path, rep: Report) -> None:
    d = root / "docs" / "decisions"
    if not d.is_dir():
        return
    numbers: dict[str, Path] = {}
    by_num: dict[str, dict] = {}
    for p in sorted([*d.glob("*.md"), *d.glob("superseded/*.md")]):
        if p.name in ("README.md", "INDEX.md"):
            continue
        r = rel(root, p)
        m = re.match(r"^(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$", p.name)
        if not m:
            rep.note("adr-name", r, "ADR files are named NNNN-kebab-title.md")
            continue
        if m.group(1) in numbers:
            rep.error("adr-number", r, f"number {m.group(1)} also used by {numbers[m.group(1)].name}; renumber with the latest first")
        numbers[m.group(1)] = p
        fm = read_fm(p)
        by_num[m.group(1)] = fm
        status = str(fm.get("status", ""))
        if status not in ADR_STATUSES:
            rep.note("adr-status", r, f"status '{status}' not in {', '.join(ADR_STATUSES)}")
        if status == "accepted" and not str(fm.get("date", "")).strip():
            rep.note("adr-date", r, "accepted ADRs need a date")
        if status == "superseded" and not fm.get("superseded_by"):
            rep.note("adr-supersede", r, "superseded ADRs need superseded_by")
    for num, fm in by_num.items():
        for key in ("supersedes", "superseded_by"):
            vals = fm.get(key) or []
            vals = vals if isinstance(vals, list) else [vals]
            for v in vals:
                if str(v).zfill(4) not in numbers:
                    rep.error("adr-supersede", rel(root, numbers[num]), f"{key} refers to missing ADR {v}")


# ---------------------------------------------------------------------- links
def check_links(root: Path, rep: Report) -> None:
    for p in iter_markdown(root):
        r = rel(root, p)
        for line, target in md_links(read_text(p)):
            dest = resolve_link(p, target, root)
            if dest is None:
                continue
            if not dest.exists():
                rep.error("broken-link", f"{r}:{line}", f"link target not found: {target}")
                continue
            if not dest.is_relative_to(root.resolve()):
                rep.error("link-outside-repo", f"{r}:{line}", f"link leaves the repo: {target}")


# --------------------------------------------------------------- agent files
def check_agents_md(root: Path, rep: Report) -> None:
    top = root / "AGENTS.md"
    if not top.exists():
        rep.error("agents-md", "AGENTS.md", "missing root AGENTS.md")
    for p in sorted(root.rglob("AGENTS.md")):
        if any(part in SKIP_DIRS for part in p.relative_to(root).parts):
            continue
        r = rel(root, p)
        text = read_text(p)
        n = len(text.split())
        limit = ROOT_AGENTS_MAX_WORDS if p == top else NESTED_AGENTS_MAX_WORDS
        if n > limit:
            rep.note("agents-md-size", r, f"{n} words, more than {limit}: move detail to a page and link to it; every session pays for each word here")
        if any(c in text for c in TREE_CHARS):
            rep.note("agents-md-tree", r, "contains a directory tree; agents discover structure themselves. Keep only facts they cannot discover.")
        if re.search(r"\bTODO\b|<fill", text):
            rep.info("placeholder", r, "contains TODO/<fill> markers: complete before relying on it")


def check_placeholders(root: Path, rep: Report) -> None:
    for name in ("README.md", "SECURITY.md"):
        p = root / name
        if p.exists() and re.search(r"\bTODO\b|<fill", read_text(p)):
            rep.info("placeholder", name, "contains TODO/<fill> markers: complete before publishing")
    p = root / ".github" / "CODEOWNERS"
    if p.exists():
        lines = [line.strip() for line in read_text(p).splitlines() if line.strip()]
        if lines and all(line.startswith("#") for line in lines):
            rep.info("placeholder", ".github/CODEOWNERS", "entirely commented out; replace the placeholders or delete it")


def check_roles(root: Path, rep: Report) -> None:
    roles = load_roles(root)
    base = root / "agents" / "roles"
    if base.is_dir():
        for entry in sorted(base.iterdir()):
            if entry.is_file() and entry.suffix == ".md" and entry.name.lower() != "readme.md":
                rep.note("role", rel(root, entry),
                          f"roles live in agents/roles/<role>/{ROLE_FILE}: move this file to agents/roles/{entry.stem}/{ROLE_FILE}")
            elif entry.is_dir():
                if not (entry / ROLE_FILE).is_file():
                    rep.note("role", rel(root, entry), f"role folder has no {ROLE_FILE}")
                    continue
                if (entry / "skills").exists():
                    rep.note("role", rel(root, entry / "skills"),
                              f"skills live in {SKILLS_DIR}/ (one flat folder); move this folder's skills there and list them in the charter's `skills:`")
    if not roles:
        return
    for name, r in roles.items():
        p = f"agents/roles/{name}/{ROLE_FILE}"
        if r["error"]:
            rep.note("role", p, r["error"])
            continue
        fm = r["fm"]
        if fm is None:
            rep.note("role", p, "missing front matter")
            continue
        for k in ROLE_REQUIRED:
            if not fm.get(k):
                rep.note("role", p, f"missing '{k}'")
        listed = fm.get("skills")
        if "skills" not in fm or listed is None:
            rep.note("role", p, "missing 'skills' (a list of skill names; use [] for none)")
        elif not isinstance(listed, list) or not all(isinstance(s, str) and s for s in listed):
            rep.note("role", p, "skills must be a list of skill names, for example [review-work]")
        else:
            for s in sorted(set(listed)):
                if listed.count(s) > 1:
                    rep.note("role", p, f"skills lists '{s}' more than once")
                if not (root / SKILLS_DIR / s / "SKILL.md").is_file():
                    rep.error("role", p, f"skills names '{s}', but {SKILLS_DIR}/{s}/SKILL.md does not exist")
        if fm.get("role") != name:
            rep.note("role", p, f"role '{fm.get('role')}' must equal the folder name '{name}'")
        if "access" in fm and fm["access"] not in ACCESS_LEVELS:
            rep.note("role", p, f"access '{fm['access']}' must be one of: {', '.join(ACCESS_LEVELS)} (or leave it out)")
        if "use_when" in fm and not (isinstance(fm["use_when"], str) and fm["use_when"].strip()):
            rep.note("role", p, "use_when must be a short phrase that completes 'Use when ...' (or leave it out)")


def _ignored(root: Path, names: list[str]) -> set[str]:
    """Those of the top-level folders `names` that Git ignores."""
    if not names or not (root / ".git").exists():
        return set()
    try:
        r = subprocess.run(["git", "-C", str(root), "check-ignore", "-z", "--stdin"], capture_output=True, timeout=30,
                           input=b"".join(os.fsencode(n) + b"/\0" for n in names))
    except (OSError, subprocess.SubprocessError):
        return set()
    return {os.fsdecode(n).rstrip("/") for n in r.stdout.split(b"\0") if n}


def check_top_level_readmes(root: Path, rep: Report) -> None:
    names = [d.name for d in sorted(root.iterdir())
             if d.is_dir() and not d.name.startswith(".") and d.name not in SKIP_DIRS]
    ignored = _ignored(root, names)
    for name in names:
        if name in ignored:
            continue
        readme = root / name / "README.md"
        r = f"{name}/README.md"
        if not readme.exists():
            rep.note("folder-readme", name + "/", "has no README.md that says what the folder is for")
            continue
        fm = read_fm(readme)
        if not str(fm.get("summary") or "").strip():
            rep.note("folder-readme", r, "the top lines have no 'summary': the repo map shows none")
        if fm.get("status") == "placeholder":
            rep.info("placeholder", r, "unfilled placeholder: fill it or delete the folder")


CONFLICT_MAX_BYTES = 1_000_000  # bigger files are data or builds, not something a person merges by hand
CONFLICT_OPEN, CONFLICT_CLOSE = "<" * 7, ">" * 7  # built here so this file never holds a marker itself
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def _scannable_files(root: Path) -> list[Path]:
    """Files worth reading for markers. In a git repo: tracked plus untracked-but-not-ignored (so .gitignore applies)."""
    if (root / ".git").exists():
        try:
            r = subprocess.run(
                ["git", "-c", "core.fsmonitor=false", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                capture_output=True, timeout=30,
            )
        except (OSError, subprocess.SubprocessError):
            r = None
        if r is not None and r.returncode == 0:
            # a set: git lists a conflicted file once per index stage
            names = sorted({n for n in r.stdout.decode("utf-8", "replace").split("\0") if n})
            return [root / n for n in names if not any(p in SKIP_DIRS for p in Path(n).parts)]
    return [p for p in sorted(root.rglob("*")) if not any(q in SKIP_DIRS for q in p.relative_to(root).parts)]


def _conflict_line(lines: list[str], fenced_md: bool) -> int | None:
    """1-based line of the first unresolved conflict: an opening marker with a closing one after it."""
    start: int | None = None
    fence = ""  # the opening fence run, e.g. "```"; empty outside a fence
    for n, line in enumerate(lines, 1):
        if fenced_md:
            m = FENCE_RE.match(line)
            if m:
                marker, rest = m.group(1), m.group(2)
                if not fence:
                    fence = marker
                elif marker[0] == fence[0] and len(marker) >= len(fence) and not rest.strip():
                    fence = ""
                continue
            if fence:
                continue
        if start is None:
            if line.startswith(CONFLICT_OPEN) and (len(line) == 7 or line[7] in " \t"):
                start = n
        elif line.startswith(CONFLICT_CLOSE) and (len(line) == 7 or line[7] in " \t"):
            return start
    return None


def check_conflict_markers(root: Path, rep: Report) -> None:
    """An update or a merge can leave conflict markers behind: fail loudly instead of waiting for a human search."""
    for p in _scannable_files(root):
        try:
            if not p.is_file() or p.is_symlink() or p.stat().st_size > CONFLICT_MAX_BYTES:
                continue
            raw = p.read_bytes()
            if b"\0" in raw[:8192]:
                continue
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if CONFLICT_OPEN not in text:  # cheap exit for nearly every file
            continue
        line = _conflict_line(text.splitlines(), p.suffix.lower() in (".md", ".markdown"))
        if line:
            rep.error("conflict-marker", f"{p.relative_to(root).as_posix()}:{line}",
                      "unresolved merge conflict: resolve it and remove the conflict markers")


def check_workspace_packages(root: Path, rep: Report) -> None:
    """Enforce README summaries and dependency boundaries in workspace folders (apps/*, packages/*)."""
    apps_dir = root / "apps"
    pkgs_dir = root / "packages"
    apps: dict[str, dict] = {}
    pkgs: dict[str, dict] = {}
    for kind, base, store in (("app", apps_dir, apps), ("package", pkgs_dir, pkgs)):
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if not d.is_dir() or d.name.startswith((".", "_")) or d.name in SKIP_DIRS:
                continue
            readme = d / "README.md"
            r = f"{base.name}/{d.name}/README.md"
            if not readme.exists():
                rep.note("workspace-readme", f"{base.name}/{d.name}/",
                          f"workspace {kind} '{d.name}' needs a README.md with a summary")
                continue
            try:
                fm, _ = parse_front_matter(read_text(readme))
            except FrontMatterError as exc:
                rep.note("front-matter", r, str(exc))
                continue
            fm = fm or {}
            if not str(fm.get("summary") or "").strip():
                rep.note("workspace-readme", r, "front matter is missing 'summary'")
            if fm.get("status") == "placeholder":
                rep.info("placeholder", r, "unfilled placeholder: fill it or delete the folder")
            store[d.name] = {"readme": r, "fm": fm}

    pkg_deps: dict[str, list[str]] = {}
    for kind, store in (("app", apps), ("package", pkgs)):
        for name, info in store.items():
            r = info["readme"]
            raw = info["fm"].get("depends_on") or []
            deps = [str(x).strip() for x in (raw if isinstance(raw, list) else [raw]) if str(x).strip()]
            norm_deps: list[str] = []
            for dep in deps:
                if dep.startswith("apps/") or dep in apps:
                    target_app = dep.split("/", 1)[1] if dep.startswith("apps/") else dep
                    msg = (f"package '{name}' depends on app '{target_app}'; packages must not depend on apps"
                           if kind == "package"
                           else f"app '{name}' depends on app '{target_app}'; apps may depend on packages, never on each other")
                    rep.error("workspace-boundary", r, msg)
                    continue
                pkg_name = dep.split("/", 1)[1] if dep.startswith("packages/") else dep
                if pkg_name == name and kind == "package":
                    rep.error("workspace-cycle", r, f"package '{name}' cannot depend on itself")
                    continue
                if pkg_name not in pkgs:
                    rep.error("workspace-boundary", r, f"depends_on package '{dep}' does not exist in packages/")
                    continue
                norm_deps.append(pkg_name)
            if kind == "package":
                pkg_deps[name] = norm_deps

    # Detect cycles across packages/*
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str, chain: list[str]) -> None:
        visiting.add(node)
        for nxt in pkg_deps.get(node, []):
            if nxt in visiting:
                cycle = " -> ".join(chain[chain.index(nxt):] + [nxt])
                rep.error("workspace-cycle", pkgs[node]["readme"], f"package dependency cycle: {cycle}")
            elif nxt not in visited and nxt in pkg_deps:
                dfs(nxt, chain + [nxt])
        visiting.remove(node)
        visited.add(node)

    for pkg_name in sorted(pkg_deps):
        if pkg_name not in visited:
            dfs(pkg_name, [pkg_name])


def skill_sources(root: Path, folder: Path) -> dict[Path, str]:
    """Read UTF-8 text anywhere in the bundle, without following files out of it."""
    resolved = folder.resolve()
    if not resolved.is_relative_to(root.resolve()):
        return {}
    sources = {}
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or not path.resolve().is_relative_to(resolved):
            continue
        try:
            text = read_text(path)
        except UnicodeDecodeError:
            continue
        # A NUL marks a binary asset, which is skipped. Markdown is skill text: scan it with the NUL replaced.
        if "\x00" not in text or path.suffix.lower() == ".md":
            sources[path] = text.replace("\x00", "\ufffd")
    return sources


def estimate_tokens(text: str) -> int:
    return max((4 * len(text.split()) + 2) // 3, (len(text.strip()) + 3) // 4)


def check_skill_size(root: Path, folder: Path, body: str, sources: dict[Path, str], rep: Report) -> None:
    entry = folder / "SKILL.md"
    body_tokens = estimate_tokens(body)
    if body_tokens > SKILL_BODY_MAX_TOKENS:
        rep.note("skill-size", rel(root, entry),
                 f"body ~{body_tokens} tokens > {SKILL_BODY_MAX_TOKENS}; move detail into references/")
    for path, text in sources.items():
        if path.is_relative_to(folder / "references"):
            tokens = estimate_tokens(text)
            if tokens > SKILL_REFERENCE_MAX_TOKENS:
                rep.note("skill-size", rel(root, path), f"reference ~{tokens} tokens > {SKILL_REFERENCE_MAX_TOKENS}; split it")

    local_text = {path.resolve(): text for path, text in sources.items()}
    loaded = {entry.resolve()}
    total = body_tokens
    for name in SKILL_NORMAL_READ.findall(body):
        relative = Path(name)
        path = (folder / relative).resolve()
        # A ".." component makes the declaration invalid. Only a path that resolves outside the folder leaves it.
        outside = relative.is_absolute() or not path.is_relative_to(folder.resolve())
        if outside or ".." in relative.parts or path not in local_text:
            rep.note("skill-normal-path", rel(root, entry), f"normal-path read must name a local text file: {name}")
            continue
        if path in loaded:
            continue
        loaded.add(path)
        total += estimate_tokens(local_text[path])
    rep.note("skill-tokens", rel(root, entry), f"normal path ~{total} tokens (body ~{body_tokens}, {len(loaded) - 1} declared reads)")


def check_skills(root: Path, rep: Report) -> None:
    # One flat lane: agents/skills/<name>/. `.claude/skills/` is generated from it.
    for d in skill_folders(root):
        sk = d / "SKILL.md"
        r = rel(root, sk)
        if not sk.exists():
            rep.error("skill", rel(root, d), "skill folder has no SKILL.md")
            continue
        text = read_text(sk)
        try:
            fm, body = parse_front_matter(text, SKILL_MAP_KEYS)
        except FrontMatterError as exc:
            rep.error("skill", r, str(exc))
            continue
        fm = fm or {}
        name, desc = str(fm.get("name", "")), str(fm.get("description", ""))
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) or len(name) > 64:
            rep.error("skill", r, "name must be 1-64 chars: lowercase letters, digits, single hyphens, no leading/trailing hyphen")
        if name != d.name:
            rep.error("skill", r, f"name '{name}' must match the folder '{d.name}'")
        if not desc.strip() or len(desc) > 1024:
            rep.error("skill", r, "description must be 1-1024 chars and say what the skill does and when to use it")
        if "compatibility" in fm and (
                not isinstance(fm["compatibility"], str) or not 1 <= len(fm["compatibility"]) <= SKILL_COMPATIBILITY_MAX_CHARS):
            rep.note("skill", r, f"compatibility must be a string of 1-{SKILL_COMPATIBILITY_MAX_CHARS} chars (or be left out)")
        allowed_tools = fm.get("allowed-tools")
        if "allowed-tools" in fm and not (
                isinstance(allowed_tools, str) and allowed_tools.strip() and not any(c.isspace() and c != " " for c in allowed_tools)):
            rep.note("skill", r, "allowed-tools must be a single-line string of space-separated tool names such as `Read Grep`, not a list or map")
        for field in sorted(set(fm) - set(SKILL_FIELDS)):
            rep.note("skill", r, f"field '{field}' is not in the Agent Skills specification; the source holds only "
                      f"{', '.join(SKILL_FIELDS)}. A tool-specific setting goes in metadata.invocation (value `user`) and is generated into the adapter copy")
        meta = fm.get("metadata")
        if "metadata" in fm and not isinstance(meta, dict):
            rep.error("skill", r, "metadata must hold indented `key: value` lines (invocation, requires), or be left out")
        for key, value in (meta or {}).items() if isinstance(meta, dict) else []:
            if key not in SKILL_METADATA:
                rep.note("skill", r, f"metadata key '{key}' is not allowed; use one of: {', '.join(SKILL_METADATA)}")
            elif value not in SKILL_METADATA[key]:
                rep.note("skill", r, f"metadata.{key} '{value}' is not allowed; use one of: {', '.join(SKILL_METADATA[key])}")
        sources = [sk, *sorted((d / "references").glob("*.md"))]
        for p in sources:
            source_text = read_text(p)
            for number, line in enumerate(source_text.splitlines(), start=1):
                if "<fill" in line or SKILL_STUB_RE.match(line):
                    rep.note("skill-stub", f"{rel(root, p)}:{number}",
                             "unfinished skill text; fill it in or delete the skill")
        all_sources = skill_sources(root, d)
        check_skill_size(root, d, body, all_sources, rep)


# ------------------------------------------------------------------ work state
def check_items(root: Path, rep: Report) -> None:
    roles = set(load_roles(root))
    for item in iter_items(root):
        r = rel(root, item.record if item.record.exists() else item.path)
        if not ITEM_ID_RE.match(item.id):
            rep.error("item-id", r, "item ids look like YYYY-MM-DD-kebab-slug")
        if legacy_handoff(item):
            rep.error("item-record", rel(root, item.path / "handoff.md"), legacy_handoff_fix(item))
        if not item.record.exists():
            rep.error("item", rel(root, item.path), "work item folder has no brief.md: it carries the item's record")
            continue
        try:
            fm, _ = parse_front_matter(read_text(item.record))
        except FrontMatterError as exc:
            rep.error("item-record", r, str(exc))
            continue
        if not fm:
            if not legacy_handoff(item):  # a legacy folder already has its one clear line above
                rep.error("item-record", r, "missing front matter: the record of a work item")
            continue
        for k in ("id", "title", "status", "owner_role", "created", "updated"):
            if not str(fm.get(k) or "").strip():
                rep.error("item-record", r, f"missing '{k}'")
        if fm.get("id") != item.id:
            rep.error("item-record", r, f"id '{fm.get('id')}' must equal the item name '{item.id}'")
        status = str(fm.get("status", ""))
        if status not in STATUSES:
            rep.error("item-record", r, f"status '{status}' not in {', '.join(STATUSES)}")
            continue
        if roles and str(fm.get("owner_role")) not in roles:
            rep.error("item-record", r, f"owner_role '{fm.get('owner_role')}' is not a role")
        _check_record(item, fm, status, roles, r, rep)
        if status != "done" and not str(fm.get("next_action") or "").strip():
            rep.error("item-record", r, "next_action is empty: say what the next role should do")
        evidence = fm.get("evidence") or []
        evidence = [e for e in (evidence if isinstance(evidence, list) else [evidence]) if str(e).strip()]
        if status in NEEDS_EVIDENCE and not evidence:
            rep.error("item-record", r, f"status {status} needs evidence (commands run, links)")
        updated = parse_date(fm.get("updated"))
        if updated is None:
            rep.error("item-record", r, "updated must be an ISO date")
        else:
            age = (today() - updated).days
            if status in ACTIVE_STATUSES and age > STALE_DAYS:
                # Stale is computed, never a status, and only a note: an idle item must not fail CI (--strict).
                rep.note("item-stale", r, f"{status} and not updated for {age} days: continue it, re-plan it or cancel it")
            elif status in ("done", "canceled") and age > 7:
                rep.note("item-archive", r, f"{status} for over a week; run tools/archive_item.py --sweep")


def _check_record(item, fm: dict, status: str, roles: set[str], r: str, rep: Report) -> None:
    """The machine record transition.py writes: who built it, who reviewed it, at which tier."""
    built_by = str(fm.get("built_by") or "").strip()
    reviewed_by = str(fm.get("reviewed_by") or "").strip()
    built_agent = str(fm.get("built_agent") or "").strip()
    reviewed_agent = str(fm.get("reviewed_agent") or "").strip()
    built_session = str(fm.get("built_session") or "").strip()
    reviewed_session = str(fm.get("reviewed_session") or "").strip()
    raw_tier = fm.get("review_tier")
    tier = raw_tier if isinstance(raw_tier, int) and not isinstance(raw_tier, bool) and raw_tier in REVIEW_TIERS else None
    if raw_tier not in (None, "") and tier is None:
        rep.error("item-record", r, f"review_tier '{raw_tier}' must be one of: {', '.join(map(str, REVIEW_TIERS))}")
    for key, value in (("built_by", built_by), ("reviewed_by", reviewed_by)):
        if roles and value and value not in roles:
            rep.error("item-record", r, f"{key} '{value}' is not a role")
    for key, value in (("built_agent", built_agent), ("reviewed_agent", reviewed_agent)):
        if value and not AGENT_RE.fullmatch(value):
            rep.error("item-record", r, f"{key} '{value}' must look like <provider>/<model>")
    for key in SESSION_ALIAS_FIELDS:
        if key in fm and not valid_session_alias(fm[key]):
            rep.error("item-record", r, f"{key} {SESSION_ALIAS_FORMAT}")
    if status in ("review", "done") and not built_by:
        rep.error("item-record", r, f"status {status} needs built_by; move the item through doing with transition.py --by <builder>")
    if status == "done":
        if not reviewed_by:
            rep.error("item-record", r, "status done needs reviewed_by; move the item from review with transition.py --by <reviewer> --tier <0|1|2>")
        if tier is None:
            rep.error("item-record", r, f"status done needs review_tier, one of: {', '.join(map(str, REVIEW_TIERS))}")
    if tier is not None and tier >= INDEPENDENT_TIER:
        problem = agent_independence_problem(built_by, reviewed_by, tier, built_session, reviewed_session)
        if problem:
            rep.error("self-review", r, problem)
        if status == "done" and not item.light and not (item.path / "review.md").exists():
            rep.error("item-record", r, f"status done at tier {tier} needs review.md in {item.id}/")


# ---------------------------------------------------------------------- memory
def check_memory(root: Path, rep: Report) -> None:
    """memory/<name>.md: one fact per file, with name (the file stem), description, type and updated."""
    base = root / MEMORY_DIR
    if not base.is_dir():
        return
    for p in sorted(base.glob("*.md")):
        if p.name in ("README.md", MEMORY_INDEX):
            continue
        r = rel(root, p)
        try:
            fm, _ = parse_front_matter(read_text(p))
        except FrontMatterError as exc:
            rep.note("memory", r, str(exc))
            continue
        if not fm:
            rep.note("memory", r, "missing front matter (name, description, type, updated)")
            continue
        missing = [k for k in ("name", "description", "type", "updated") if not str(fm.get(k) or "").strip()]
        if missing:
            rep.note("memory", r, f"missing keys: {', '.join(missing)}")
        if not FACT_NAME_RE.match(p.stem):
            rep.note("memory", r, "fact files are named in lowercase kebab-case")
        if fm.get("name") and str(fm["name"]) != p.stem:
            rep.note("memory", r, f"name '{fm['name']}' must equal the file name '{p.stem}'")
        if fm.get("type") and str(fm["type"]) not in MEMORY_TYPES:
            rep.note("memory", r, f"type '{fm['type']}' not in {', '.join(MEMORY_TYPES)}")
        if fm.get("updated") and parse_date(fm.get("updated")) is None:
            rep.note("memory", r, "updated must be an ISO date")
        if len(str(fm.get("description") or "")) > SUMMARY_MAX:
            rep.note("memory", r, f"description is over {SUMMARY_MAX} characters: one line, the index shows it")


def check_queue(root: Path, rep: Report) -> None:
    p = root / QUEUE_FILE
    if not p.exists():
        return
    if not private_file(root, QUEUE_FILE):  # tracked, or added by the next `git add`
        rep.error("human-queue", QUEUE_FILE, "is private but Git tracks it or does not ignore it: add it to .gitignore and run "
                  f"`git rm --cached {QUEUE_FILE}`")
    seen: set[str] = set()
    for q in parse_queue(read_text(p)):
        where = f"{QUEUE_FILE}:{q['line']}"
        if q["id"] is None:  # the text stays out of the finding: a log may be public
            rep.note("human-queue", where, "an entry must be headed '### <id>: title', with an id from `question.py ask`")
            continue
        if q["id"] in seen:
            rep.note("human-queue", where, f"duplicate id {q['id']}")
        seen.add(q["id"])
        for k in Q_REQUIRED:
            if not q["fields"].get(k):
                rep.note("human-queue", where, f"{q['id']} is missing '{k}': give a recommendation, the safe choice that holds, and the cost of guessing wrong")


# ------------------------------------------------------------ generated state
def refresh(root: Path) -> list[str]:
    """Bring the generated copies up to date, as the three sync tools do. Returns their log."""
    log: list[str] = []
    for tool, sync in ((sync_components, sync_components.sync), (sync_agents, sync_agents.sync),
                       (sync_indexes, sync_indexes.write_outputs)):
        if tool is sync_agents and sync_agents._invalid_skill_metadata(root):
            continue  # check_skills names the skill
        try:
            with contextlib.redirect_stderr(io.StringIO()):  # its warnings come once more from the checks below
                log += sync(root)
        except (ValueError, OSError, RecursionError) as exc:
            log.append(f"STOPPED tools/{tool.__name__}.py: {exc}")
    return log


def check_generated(root: Path, rep: Report, adapters_ok: bool = True) -> None:
    stale, orphans = sync_indexes.stale_outputs(root)
    for p in stale:
        rep.note("generated-drift", rel(root, p), "generated file is out of date: run `python3 tools/check.py` on your machine")
    for p in orphans:
        rep.note("generated-drift", rel(root, p), "generated index that is no longer needed: run `python3 tools/check.py` on your machine")
    if adapters_ok:
        try:
            problems = sync_agents.drift(root)
        except TargetsError as exc:
            rep.error("adapters", "agents/adapters/targets.json", str(exc))
            return
        except (ValueError, OSError, RecursionError) as exc:
            rep.error("adapters", "agents/adapters/", f"cannot check generated files: {exc}")
            return
        for problem in problems:
            rep.note("adapter-drift", "agents/adapters/", f"{problem}: run `python3 tools/check.py` on your machine")


def check_components(root: Path, rep: Report) -> None:
    try:
        copies = sync_components.pending_copies(root)
    except (OSError, ValueError, RecursionError) as exc:
        rep.error("component-manifest", sync_components.MANIFEST.as_posix(), str(exc))
        return
    for path, _, source in copies:
        rep.note("component-drift", path.as_posix(),
                 f"missing or differs from {source}: run `python3 tools/check.py` on your machine")


def check_secrets(root: Path, rep: Report) -> None:
    try:
        hits = secret_scan.scan(root)
    except OSError as exc:
        rep.note("secret", ".git", f"could not look for secrets: {exc}")
        return
    for hit in hits:
        rep.error("secret", f"{hit.where}:{hit.line}" if hit.line else hit.where, f"{hit.kind}. {secret_scan.ADVICE}")


def check_unlinked_pages(root: Path, rep: Report) -> None:
    """A page that no other page names is never opened. Inside a skill only the skill's own pages count: it is
    installed alone. A path in backticks counts like a link."""
    base = root / "agents"
    groups = [([p for f in ("cases", "protocols") for p in sorted((base / f).glob("*.md"))],
               [p for p in iter_markdown(root) if read_fm(p).get("status") != "generated"])]
    for folder in skill_folders(root):
        inside = sorted(folder.rglob("*.md"))
        groups.append(([p for p in inside if p.relative_to(folder).parts[0] in ("references", "assets")], inside))
    for pages, readers in groups:
        named: dict[str, set[Path]] = {}  # file name -> the files that write it, in a link or in backticks
        for reader in readers if pages else []:
            # One pass over the characters first: a single pattern for the whole path takes minutes on a very long line.
            words = (re.split(r"(?<=\.md)\b", word) for word in re.findall(r"[\w./-]+", read_text(reader)))
            for path in ("".join(parts[:-1]) for parts in words if len(parts) > 1):
                named.setdefault(path.rsplit("/", 1)[-1], set()).add(reader)
        for page in pages:
            if page.name.lower() != "readme.md" and not named.get(page.name, set()) - {page}:
                rep.note("unlinked-page", rel(root, page), "no other page here names it: name it where it is needed, for example in a table of cases, or delete it")


def check_modules(root: Path, rep: Report) -> None:
    for name, m in load_catalog(root).items():
        if not module_present(root, m):
            continue
        for dep in m.get("requires") or []:
            if dep not in load_modules(root):
                rep.note("module-requires", "tools/modules.json", f"module '{name}' requires '{dep}', which is not installed")


def check_eval_tasks(root: Path, rep: Report) -> None:
    tasks_dir = root / "agents" / "evals" / "tasks"
    if not tasks_dir.is_dir():
        return
    for p in sorted(tasks_dir.glob("*.md")):
        if p.name.lower() == "readme.md":
            continue  # the harness skips the folder README too
        where = rel(root, p)
        try:
            fm, _ = parse_front_matter(read_text(p))
        except FrontMatterError as exc:
            rep.note("eval-task-front-matter", where, f"malformed front matter: {exc}")
            continue
        try:
            check_task_role(root, (fm or {}).get("needs_role"), where)
        except ValueError as exc:
            rep.note("eval-task-role", where, str(exc))
        if "policy" in (fm or {}) and fm["policy"] not in ("agent", "owner"):
            rep.note("eval-task-policy", where, "policy must be agent or owner")


def check_adapters_config(root: Path, rep: Report) -> bool:
    p = root / "agents" / "adapters" / "targets.json"
    if not p.exists():
        return True
    try:
        targets = load_targets(root)
    except TargetsError as exc:
        rep.error("adapters", "agents/adapters/targets.json", str(exc))
        return False
    return _check_claude_extras(root, targets.get("claude", {}), rep)


def _check_claude_extras(root: Path, claude: dict, rep: Report) -> bool:
    """`models` (role -> model) and `disallowed_tools` (access level -> tool names) in the claude target."""
    where = "agents/adapters/targets.json"
    ok = True
    models = claude.get("models", {})
    if not isinstance(models, dict) or any(
            not isinstance(v, str) or not v.strip() or has_control_chars(v) for v in models.values()):
        rep.error("adapters", where, "claude.models must map a role name to a model alias or id (a non-empty one-line string)")
        ok = False
    else:
        roles = load_roles(root)
        for role in models:
            if roles and role not in roles:
                rep.error("adapters", where, f"claude.models names '{role}', which is not a role in agents/roles/")
                ok = False
    table = claude.get("disallowed_tools", {})
    if not isinstance(table, dict):
        rep.error("adapters", where, "claude.disallowed_tools must map an access level to a list of tool names")
        return False
    for level, tools in table.items():
        if level not in RESTRICTING_LEVELS:
            rep.error("adapters", where,
                      f"claude.disallowed_tools key '{level}' must be one of: {', '.join(RESTRICTING_LEVELS)} "
                      "('full' is the default and cannot restrict)")
            ok = False
        elif not isinstance(tools, list) or not all(isinstance(t, str) and TOOL_NAME_RE.fullmatch(t) for t in tools):
            rep.error("adapters", where, f"claude.disallowed_tools['{level}'] must be a list of plain tool names such as Edit")
            ok = False
    return ok


# ------------------------------------------------------------------------ main
def run_all(root: Path, refreshed: list[str] | None = None) -> Report:
    """`refreshed`: the log of `refresh`. The files it kept are then named one by one instead of the general drift."""
    rep = Report()
    check_docs(root, rep)
    check_adrs(root, rep)
    check_links(root, rep)
    check_agents_md(root, rep)
    check_placeholders(root, rep)
    check_roles(root, rep)
    check_top_level_readmes(root, rep)
    check_workspace_packages(root, rep)
    check_skills(root, rep)
    check_unlinked_pages(root, rep)
    check_components(root, rep)
    check_items(root, rep)
    check_memory(root, rep)
    check_queue(root, rep)
    check_modules(root, rep)
    check_eval_tasks(root, rep)
    adapters_ok = check_adapters_config(root, rep)
    check_generated(root, rep, adapters_ok)
    check_conflict_markers(root, rep)
    check_secrets(root, rep)
    left = [m for line in refreshed or []
            if (m := re.match(r"(?:kept: (?P<edited>.+?) (?=was edited)|(kept|SKIPPED|STOPPED) (?P<path>.+?): )(?P<why>.*)", line, re.S))]
    if left:
        rep.items = [f for f in rep.items if not f.code.endswith("-drift")]
    for m in left:
        if m[2] != "STOPPED":
            rep.note("kept-file", m["edited"] or m["path"], m["why"])
        elif not any(f.level == "error" and m["why"] in f.msg for f in rep.items):
            rep.error("refresh", m["path"], f"could not write its files: {m['why']}")
    return rep


def secrets_only(root: Path, remote: str | None) -> int:
    """`--secrets`. With `remote` as the pre-push hook: only the commits that Git names on standard input."""
    try:
        hits = secret_scan.scan(root) if remote is None else secret_scan.scan_push(root, remote, sys.stdin.read())
    except OSError as exc:
        print(f"could not look for secrets: {exc}")
        return 2
    for hit in hits:
        print(hit)
    print(secret_scan.ADVICE if hits else secret_scan.NOTHING)
    return (1 if remote is None else secret_scan.FOUND) if hits else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--strict", action="store_true", help=argparse.SUPPRESS)  # gone; an old call still runs the check
    ap.add_argument("--secrets", action="store_true", help="look only for secrets")
    ap.add_argument("--pre-push", metavar="REMOTE", help="with --secrets, for the hook: the commits named on standard input")
    ap.add_argument("--verbose", action="store_true", help="show every note; by default notes are grouped by code")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    ap.add_argument("--stubs", action="store_true", help="list placeholders and exit 0")
    args = ap.parse_args(argv)
    root = repo_root()
    if args.secrets or args.pre_push is not None:
        return secrets_only(root, args.pre_push)
    if args.stubs:
        stubs = [f for f in run_all(root).items if f.level == "info"]
        for f in stubs:
            print(f"{f.where}  {f.msg}")
        print(f"{len(stubs)} placeholder(s)")
        return 0
    local = not os.environ.get("CI")
    log = refresh(root) if local else None
    rep = run_all(root, log)
    done = [line for line in log or [] if line.startswith(("wrote ", "updated ", "removed "))]
    said = secret_scan.install_hook(root) if local else None
    if args.json:
        print(json.dumps([asdict(f) for f in rep.items], indent=2))
        print("\n".join([*done, *([said] if said else [])]), end="", file=sys.stderr)
        return 1 if rep.count("error") else 0
    if done:
        print(f"refreshed {len(done)} generated file(s): " + ", ".join(line.split(" ", 1)[1] for line in done[:5])
              + (f" and {len(done) - 5} more" if len(done) > 5 else ""))
    order = {"error": 0, "note": 1, "info": 2}
    findings = sorted(rep.items, key=lambda f: (order[f.level], f.code, f.where))
    for (level, code), group in groupby(findings, key=lambda f: (f.level, f.code)):
        if level == "info":
            continue
        if level == "note" and not args.verbose and code != "kept-file":
            example = next(group)
            count = 1 + sum(1 for _ in group)
            print(f"NOTE   {code:<16} {count} finding(s); example: {example.where} (use --verbose for detail)")
            continue
        for f in group:
            print(f"{f.level.upper():<5}  {f.code:<16} {f.where}  {f.msg}")
    if said:
        print(said)
    e, n, i = rep.count("error"), rep.count("note"), rep.count("info")
    if e:
        print(f"-- {e} error(s), {n} note(s), {i} placeholder(s)")
    else:
        print(f"ok ({i} placeholder(s); list them with: python3 tools/check.py --stubs)")
    return 1 if e else 0


if __name__ == "__main__":
    sys.exit(main())
