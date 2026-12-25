#!/usr/bin/env python3
"""Generate tool-specific adapters from the tool-neutral harness in agents/.

Source of truth:  agents/roles/<role>/ROLE.md (its `skills:` list), agents/skills/*/ (one flat folder), every AGENTS.md
Generated for Claude Code (when enabled in agents/adapters/targets.json):
  .claude/agents/<role>.md        subagent definitions (name + description + charter; plus `model` and
                                  `disallowedTools` when targets.json maps them, and `skills` listing the
                                  skills only that role lists, see adapters/README.md)
  .claude/skills/<name>/...       copies of the open-standard skill folders (flat)
  <dir>/CLAUDE.md                 one-line shim importing the sibling AGENTS.md
                                  (Claude Code reads CLAUDE.md instead of AGENTS.md
                                  when both exist, so each AGENTS.md needs a shim)
Everything generated is recorded in agents/adapters/manifest.json. Never edit
generated files by hand; edit the source and re-run this tool. A generated file that somebody edited
all the same is kept and named, never overwritten, unless --force is given.
What the sync keeps or skips: agents/adapters/README.md, the manifest paragraph.

Other agent tools read AGENTS.md and the plain files in agents/ directly. This sync
supports Claude Code only; use a dedicated compiler for other tools' native files.

Usage: python3 tools/sync_agents.py [--check | --force]
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _generated  # noqa: E402
import sync_components  # noqa: E402
from _lib import (  # noqa: E402
    RESTRICTING_LEVELS, SKIP_DIRS, TOOL_NAME_RE, TargetsError, inside_root, load_roles, load_targets, read_fm, read_text,
    claude_skill_text, read_skill_fm, repo_root, sha256_bytes, skill_folders, skill_listers, write_bytes, write_text, yaml_scalar,
)

MANIFEST = "agents/adapters/manifest.json"
SHIM = "@AGENTS.md\n"


def _is_claude_output(rel: str, cfg: dict) -> bool:
    """Whether a stale manifest path is in a location owned by the Claude adapter."""
    output_dirs = {".claude/agents", ".claude/skills"}
    for key, default in (("agents_dir", ".claude/agents"), ("skills_dir", ".claude/skills")):
        configured = cfg.get(key, default)
        if isinstance(configured, str) and configured.strip("/"):
            output_dirs.add(configured.rstrip("/"))
    return (
        rel == "CLAUDE.md"
        or rel.endswith("/CLAUDE.md")
        or any(rel.startswith(f"{directory}/") for directory in output_dirs)
    )


def _agents_md_dirs(root: Path) -> list[Path]:
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not (
            Path(dirpath).relative_to(root).parts[:1] == ("work",) and d in ("archive", ".locks")))
        if "AGENTS.md" in filenames:
            found.append(Path(dirpath))
    return found


def _role_description(role: str, fm: dict) -> str:
    """The mission plus when to pick this role. A charter's `use_when` says it; without one the role is
    picked for a work item. A role that is called, not handed an item, sets `use_when`."""
    mission = " ".join(str(fm.get("mission", "")).split())
    when = fm.get("use_when")
    if isinstance(when, str) and when.strip():
        return f"{mission} Use when {' '.join(when.split()).rstrip('. ')}."
    return f"{mission} Use when the next step of a work item is for the {role}."


def _preloadable_skills(root: Path) -> dict[str, list[str]]:
    """Role -> the skills that only that role lists, in name order. A Claude subagent preloads only the skills
    it lists (it may find others itself, but only if it decides to). Claude Code does not preload a skill that
    sets `disable-model-invocation`, so a skill with `metadata.invocation: user` is left out. A skill that
    several roles list is not preloaded: its full text would be added to each of them. A SKILL.md whose front
    matter cannot be read is still listed: check.py reports it."""
    out: dict[str, list[str]] = {}
    for skill, roles in sorted(skill_listers(load_roles(root)).items()):
        sk = root / "agents" / "skills" / skill / "SKILL.md"
        if len(roles) != 1 or not sk.is_file():
            continue
        meta = read_skill_fm(sk).get("metadata")
        if isinstance(meta, dict) and meta.get("invocation") == "user":
            continue
        out.setdefault(roles[0], []).append(skill)
    return out


def _invalid_skill_metadata(root: Path) -> list[str]:
    """SKILL.md files whose `metadata` is present but not a one-level map. check.py reports the shape in
    detail; the sync refuses them so a malformed source is never copied into every adapter silently."""
    out: list[str] = []
    for sk in skill_folders(root):
        md = sk / "SKILL.md"
        if not md.is_file():
            continue
        fm = read_skill_fm(md)
        if "metadata" in fm and not isinstance(fm["metadata"], dict):
            out.append(f"agents/skills/{sk.name}/SKILL.md")
    return out


def _claude_extra_head(role: str, fm: dict, cfg: dict, skills: list[str] | None = None) -> list[str]:
    """Optional subagent front matter lines: `model` (from `models` in targets.json), `disallowedTools`
    (the charter's `access` looked up in `disallowed_tools`) and `skills` (the role's own skills, preloaded
    in full at startup). Config that check.py would reject adds nothing, so a bad targets.json never
    crashes the sync."""
    lines: list[str] = []
    models = cfg.get("models")
    model = models.get(role) if isinstance(models, dict) else None
    if isinstance(model, str) and model.strip():
        try:
            lines.append(f"model: {yaml_scalar(model.strip())}")
        except ValueError:  # a line break or control character; check.py reports it too
            raise ValueError(
                f"agents/adapters/targets.json: claude.models['{role}'] must be one line without control characters"
            ) from None
    level = fm.get("access")
    table = cfg.get("disallowed_tools")
    tools = table.get(level) if isinstance(table, dict) and level in RESTRICTING_LEVELS else None
    if isinstance(tools, list) and tools and all(isinstance(t, str) and TOOL_NAME_RE.fullmatch(t) for t in tools):
        lines.append("disallowedTools: " + ", ".join(tools))  # the comma-separated form Claude Code documents
    if skills:
        lines.append("skills:")  # the block-list form from Claude Code's subagent docs
        lines.extend(f"  - {yaml_scalar(name)}" for name in skills)
    return lines


def _role_brief(role: str, fm: dict, body: str) -> list[str]:
    """Lines of a role adapter after its front matter; every tool-specific adapter shares them."""

    def lst(key: str) -> str:
        v = fm.get(key) or []
        return ", ".join(str(x) for x in v) if isinstance(v, list) and v else "(none)"

    return [
        f"You are the **{role}** role for this repository.",
        "",
        f"Before acting, read `AGENTS.md` and your charter `agents/roles/{role}/ROLE.md`. For a tracked item, also read `agents/protocols/lifecycle.md`.",
        "",
        f"- Reads: {lst('reads')}",
        f"- Never: {lst('never')}",
        f"- Done when: {fm.get('done_when', '')}",
        f"- Escalate when: {fm.get('escalate_when', '')}",
        "",
        body.strip(),
        "",
        f"> Generated from `agents/roles/{role}/ROLE.md` by `tools/sync_agents.py`. Do not edit.",
        "",
    ]


def render_subagent(role: str, fm: dict, body: str, extra_head: list[str] | None = None) -> str:
    head = ["---", f"name: {role}", f"description: {yaml_scalar(_role_description(role, fm))}",
            *(extra_head or []), "---"]
    return "\n".join(head + _role_brief(role, fm, body))


def _role_files(root: Path) -> list[tuple[str, dict, str]]:
    return [(role, r["fm"], r["body"]) for role, r in load_roles(root).items() if r["fm"]]


def _claude_outputs(root: Path, cfg: dict) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    agents_dir = cfg.get("agents_dir", ".claude/agents")
    skills_dir = cfg.get("skills_dir", ".claude/skills")
    preload = _preloadable_skills(root)
    for role, fm, body in _role_files(root):
        out[f"{agents_dir}/{role}.md"] = render_subagent(
            role, fm, body, _claude_extra_head(role, fm, cfg, preload.get(role))).encode("utf-8")
    # Every skill folder of agents/skills/ lands flat in `.claude/skills/<name>/`.
    for sk in skill_folders(root):
        if (sk / "SKILL.md").exists():
            for f in sorted(sk.rglob("*")):
                if f.is_file() and "__pycache__" not in f.parts:
                    source = f.relative_to(root).as_posix()
                    if not inside_root(root, source, resolve=True):
                        problem = "must resolve inside the repository"
                    elif f.resolve().relative_to(root.resolve()).parts[:1] == (".git",):
                        problem = "must not resolve into .git/"  # git metadata can hold credentials
                    else:
                        problem = ""
                    if problem:
                        print(f"warning: skipped skill source {source!r}: {problem}", file=sys.stderr)
                        continue
                    data = f.read_bytes()
                    if f == sk / "SKILL.md":
                        data = claude_skill_text(data.decode("utf-8")).encode("utf-8")
                    out[f"{skills_dir}/{sk.name}/{f.relative_to(sk).as_posix()}"] = data
    if cfg.get("claude_md_shims", True):
        for d in _agents_md_dirs(root):
            rel = (d / "CLAUDE.md").relative_to(root).as_posix()
            out[rel] = SHIM.encode("utf-8")
    return out


def expected_outputs(root: Path) -> dict[str, bytes]:
    """Map of repo-relative POSIX path -> bytes that the adapters should contain."""
    targets = load_targets(root)
    out: dict[str, bytes] = {}
    for name, build in (("claude", _claude_outputs),):
        cfg = targets.get(name, {})
        if cfg.get("enabled"):
            out.update(build(root, cfg))
    return out


def manifest_for(files: dict[str, bytes], held: dict[str, str] | None = None) -> str:
    """`held`: files that somebody edited keep the hash of what this tool wrote last."""
    hashes = {k: sha256_bytes(v) for k, v in files.items()} | (held or {})
    data = {"generated_by": "tools/sync_agents.py", "files": dict(sorted(hashes.items()))}
    return json.dumps(data, indent=2) + "\n"


def _through_link(root: Path, rel: str) -> bool:
    """Whether a folder above `rel` is a symlink."""
    return any((root / folder).is_symlink() for folder in Path(rel).parents[:-1])


def _in_source(root: Path, p: Path) -> bool:
    """Whether the existing file `p` really lies in a folder of role, skill or component sources."""
    folder = p.parent.resolve()
    sources = [root / d for d in ("agents/roles", "agents/skills", "agents/components") if (root / d).is_dir()]
    return any(f.samefile(d) for f in (folder, *folder.parents) for d in sources)


def _foreign_manifest(root: Path) -> bool:
    """Whether a linked folder leads to a manifest that is not this tool's."""
    p = root / MANIFEST
    if not p.exists() or not _through_link(root, MANIFEST):
        return False
    return b'"generated_by": "tools/sync_agents.py"' not in p.read_bytes()  # also true of a conflicted one


def _previous_manifest(root: Path) -> dict[str, str]:
    p = root / MANIFEST
    if not p.exists() or _foreign_manifest(root):
        return {}
    try:
        text = read_text(p)
    except (ValueError, OSError):
        return {}
    if re.search(r"^<{7} ", text, re.M):  # an update or merge left both sides in it: together they name every file
        return dict(re.findall(r'^\s*"([^"\\]+)": "([0-9a-f]{64})",?$', text, re.M))
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return {}
    files = data.get("files") if isinstance(data, dict) else None
    return files if isinstance(files, dict) else {}


def _validate_destinations(root: Path, files: dict[str, bytes]) -> None:
    """Check full destinations too: a safe output directory may contain a symlink out."""
    for rel in (*files, MANIFEST):
        if not inside_root(root, rel):
            raise TargetsError(f"generated destination {rel!r} must be a relative path inside the repository")


def _source_of(rel: str, cfg: dict) -> str:
    """The file that a generated file is made from."""
    for key, default, source in (("skills_dir", ".claude/skills", "agents/skills/"),
                                 ("agents_dir", ".claude/agents", "agents/roles/")):
        folder = str(cfg.get(key, default)).rstrip("/") + "/"
        if rel.startswith(folder):
            rest = rel[len(folder):]
            return source + (rest if source == "agents/skills/" else f"{rest.removesuffix('.md')}/ROLE.md")
    return f"{rel.removesuffix('CLAUDE.md')}AGENTS.md"


def sources(root: Path) -> dict[str, str]:
    """Generated file -> the file it is made from, for all that the manifest names."""
    try:
        cfg = load_targets(root).get("claude", {})
    except TargetsError:
        cfg = {}
    return {rel: _source_of(rel, cfg) for rel in _previous_manifest(root)}


def _waiting(root: Path, cfg: dict, prev: dict[str, str], want: dict[str, bytes]) -> dict[str, str]:
    """Copies whose charter is there and cannot be read now, for example with a conflict in it: copy -> charter."""
    if not cfg.get("enabled"):
        return {}
    broken = {f"agents/roles/{role}/ROLE.md" for role, r in load_roles(root).items() if not r["fm"]}
    return {rel: source for rel in prev if rel not in want and (source := _source_of(rel, cfg)) in broken}


def drift(root: Path) -> list[str]:
    """Human-readable list of differences between disk and what sync would write."""
    want = expected_outputs(root)
    _validate_destinations(root, want)
    problems = []
    prev = _previous_manifest(root)
    cfg = load_targets(root).get("claude", {})
    waiting = _waiting(root, cfg, prev, want)
    held = {rel: prev[rel] for rel in waiting}
    for rel, data in sorted(want.items()):
        p = root / rel
        if not p.exists():
            problems.append(f"missing generated file: {rel}")
        elif p.read_bytes() != data:
            problems.append(f"generated file differs from its source: {rel}")
            if rel in prev:
                held[rel] = prev[rel]
    for rel in sorted(set(prev) - set(want) - set(waiting)):
        if (root / rel).exists():
            problems.append(f"stale generated file (source removed): {rel}")
            if cfg.get("enabled") and (root / rel).is_file() and sha256_bytes((root / rel).read_bytes()) != prev[rel]:
                held[rel] = prev[rel]
    mp = root / MANIFEST
    if want or mp.exists():
        if not mp.exists() or read_text(mp) not in (manifest_for(want), manifest_for(
                {k: v for k, v in want.items() if k not in held}, held)):
            problems.append(f"manifest out of date: {MANIFEST}")
    return problems


def sync(root: Path, force: bool = False, update: bool = False) -> list[str]:
    want = expected_outputs(root)
    _validate_destinations(root, want)  # Refuse every unsafe destination before writing or removing anything.
    prev = _previous_manifest(root)
    claude_cfg = load_targets(root).get("claude", {})
    log: list[str] = []
    emptied: list[Path] = []
    written: dict[str, bytes] = {}
    unchanged: dict[str, bytes] = {}
    waiting = _waiting(root, claude_cfg, prev, want)
    held = {rel: prev[rel] for rel in waiting}
    changed_files = [rel for rel, data in want.items()
                     if rel in prev and (root / rel).is_file() and (root / rel).read_bytes() != data]
    committed = _generated.manifest_in_head(root, MANIFEST)
    edited = set() if force else _generated.edited(root, changed_files, prev, committed, update=update)
    if edited:
        edited = _generated.edited(root, sorted(edited), *_generated.earlier_manifests(root, MANIFEST), update=update)
    # A normal run replaces only what is as in the last commit. Anything else was replaced and named before.
    lost = _generated.edited_in_head(
        root, changed_files if force or update else _generated.as_in_head(root, changed_files), committed)
    commit = _generated.commit(root) if lost else ""
    log += [f"kept {rel}: waits until {source} can be read again" for rel, source in sorted(waiting.items())]
    # First, so that a wanted file whose name reaches the same entry is written again below.
    for rel in sorted(set(prev) - set(want) - set(waiting)):
        p = root / rel
        if not inside_root(root, rel, resolve=False) or not os.path.lexists(p):
            continue
        if not _is_claude_output(rel, claude_cfg):
            why = "not in an output folder"
        elif _through_link(root, rel):
            why = "behind a linked folder"
        elif not p.is_symlink() and not p.is_file():
            why = "not a file any more"
        else:
            try:
                changed = not p.is_symlink() and sha256_bytes(p.read_bytes()) != prev[rel]
                why = "edited since the last sync" if changed else ""
            except OSError:
                why = "cannot be read"
        if why:
            if why.startswith("edited") and claude_cfg.get("enabled"):
                held[rel] = prev[rel]  # named again until somebody deletes it
                why += ". Delete it when nobody needs it"
            log.append(f"kept {rel}: no longer generated; {why}")
        else:
            p.unlink()
            log.append(f"removed {rel}")
            emptied.append(p.parent)
    for rel, data in sorted(want.items()):
        p = root / rel
        if p.exists() and p.read_bytes() == data:
            unchanged[rel] = data
            continue
        if os.path.lexists(p) and rel not in prev and (_through_link(root, rel) or not _generated.conflicted(root, rel)):
            fix = "remove the folder link, or move the file" if _through_link(root, rel) else "move or delete it"
            log.append(f"SKIPPED {rel}: exists and is not generated; {fix}, then re-run")
            continue
        if _through_link(root, rel) and p.exists() and (
                sha256_bytes(p.read_bytes()) != prev.get(rel) or _in_source(root, p)):
            why = "a source" if _in_source(root, p) else "not as the manifest records it"
            log.append(f"SKIPPED {rel}: behind a linked folder and {why}; remove the folder link, or move the file, then re-run")
            continue
        if rel in edited:
            log.append(_generated.kept_line(rel, _source_of(rel, claude_cfg)))
            held[rel] = prev[rel]
            continue
        write_bytes(p, data)
        written[rel] = data
        log.append(f"wrote {rel}" if rel not in lost else
                   _generated.replaced_line(rel, commit, _source_of(rel, claude_cfg)))
    _generated.note_written(root, unchanged | written)
    for parent in emptied:
        while parent != root:
            parent_rel = parent.relative_to(root).as_posix()
            if not inside_root(root, parent_rel) or parent.is_symlink():
                break
            try:
                if not parent.exists() or not parent.is_dir() or any(parent.iterdir()):
                    break
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    if want or (root / MANIFEST).exists():
        mp = root / MANIFEST
        if _foreign_manifest(root):
            log.append(f"SKIPPED {MANIFEST}: behind a linked folder and not this tool's; "
                       "remove the folder link, or move the file, then re-run")
            return log
        content = manifest_for({k: v for k, v in want.items() if (root / k).exists() and (root / k).read_bytes() == v}, held)
        if not mp.exists() or read_text(mp) != content:
            write_text(mp, content)
            log.append(f"wrote {MANIFEST}")
    return log


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if adapters are out of date")
    ap.add_argument("--force", action="store_true", help="also replace a generated file that somebody edited")
    ap.add_argument("--update", action="store_true", help=argparse.SUPPRESS)  # copier.yml
    args = ap.parse_args(argv)
    root = repo_root()
    bad = _invalid_skill_metadata(root)
    if bad:
        for p in bad:
            print(f"{p}: metadata must hold indented `key: value` lines (invocation, requires), or be left out; "
                  f"run `python3 tools/check.py`")
        return 1
    try:
        if args.check:
            problems = drift(root)
            for p in problems:
                print(p)
            return 1 if problems else 0
        log = sync(root, args.force, args.update)
        if args.update:  # also in a new project: so an untouched copy of a component is known before the first check
            with contextlib.suppress(ValueError, OSError, RecursionError):  # check.py reports it
                sync_components.note(root)
        print("\n".join(log) if log else "adapters already up to date")
        # An update of the template (--update) goes on with its next step; check.py names what was skipped.
        return 1 if not (args.force or args.update) and any(line.startswith("SKIPPED") for line in log) else 0
    except TargetsError as exc:
        print(f"agents/adapters/targets.json: {exc}")
        return 1
    except (ValueError, OSError, RecursionError) as exc:
        print(f"error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
