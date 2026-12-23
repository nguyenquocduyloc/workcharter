#!/usr/bin/env python3
"""Cut an optional module out of the repo cleanly.

Usage:
  python3 tools/remove_module.py                 list modules (installed / not)
  python3 tools/remove_module.py <name>          preview what would be removed (dry run)
  python3 tools/remove_module.py <name> --apply  remove it, then re-sync indexes/adapters and run the checks

Afterwards, if the repo came from the Copier template, .copier-answers.yml is updated
(profile: custom, custom_modules: what remains) so `copier update` does not bring the module back.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_agents  # noqa: E402
import sync_indexes  # noqa: E402
from _lib import (  # noqa: E402
    inside_root, load_catalog, load_modules, module_present, read_text, repo_root, write_text,
)


def update_answers(root: Path, remaining: list[str]) -> bool:
    path = root / ".copier-answers.yml"
    if not path.exists():
        return False
    lines = read_text(path).split("\n")
    out: list[str] = []
    skipping = False
    for line in lines:
        if re.match(r"^(profile|custom_modules):", line):
            skipping = line.startswith("custom_modules:")
            continue
        if skipping and re.match(r"^\s*-\s", line):
            continue
        skipping = False
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    out.append("profile: custom")
    if remaining:
        out.append("custom_modules:")
        out += [f"- {m}" for m in sorted(remaining)]
    else:
        out.append("custom_modules: []")
    write_text(path, "\n".join(out) + "\n")
    return True


def _prune_empty_parents(root: Path, path: Path) -> None:
    parent = path.parent
    while parent != root and parent.exists() and not any(parent.iterdir()):
        parent.rmdir()
        parent = parent.parent


def check_removal(root: Path, paths: list[str], edited: list[str]) -> None:
    """Refuse before the first change: the module's paths, the files to edit, the indexes and the adapter plan."""
    for rel in paths:
        full = root / rel
        if not inside_root(root, rel):
            raise ValueError(f"module path {rel!r} leads outside the repository: remove the link, then re-run")
        if full.is_symlink() and full.is_dir():
            raise ValueError(f"module path {rel!r} is a symlink: remove the link, then re-run")
    if (root / ".copier-answers.yml").exists():
        edited = [*edited, ".copier-answers.yml"]
    for rel in edited:
        full = root / rel
        if full.is_symlink() or not full.is_file() or not inside_root(root, rel):
            raise ValueError(f"cannot edit {rel!r}: it must be a regular file inside the repository, not a symlink")
        try:
            read_text(full)
        except (ValueError, OSError) as exc:
            raise ValueError(f"cannot edit {rel!r}: {exc}") from None
    # The indexes are rewritten after the removal: nothing may stand in their way either.
    outputs = sync_indexes.build_outputs(root)
    for index in [*outputs, *sync_indexes.orphan_indexes(root, outputs)]:
        rel = index.relative_to(root).as_posix()
        above = next(folder for folder in index.parents if os.path.lexists(folder))
        if not above.is_dir() or (index.exists() and not index.is_file()):
            raise ValueError(f"index {rel!r} has a file, folder or broken link in its way: move it, then re-run")
        if index.is_file():
            try:
                read_text(index)
            except (ValueError, OSError) as exc:
                raise ValueError(f"cannot rewrite index {rel!r}: {exc}") from None
    sync_agents.make_plan(root, removing=True)


def apply_text_edit(path: Path, edit: dict) -> bool:
    """Apply one module text edit. `old` is exact; `from_line`/`to_line` remove an inclusive block."""
    text = read_text(path)
    if "old" in edit:
        old = edit["old"]
        if old not in text:
            return False
        write_text(path, text.replace(old, edit.get("new", ""), 1))
        return True
    lines = text.splitlines(keepends=True)
    start = next((i for i, line in enumerate(lines) if line.rstrip("\n") == edit["from_line"]), None)
    if start is None:
        return False
    end = next((i for i in range(start, len(lines))
                if lines[i].rstrip("\n").startswith(edit["to_line"])), None)
    if end is None:
        return False
    write_text(path, "".join(lines[:start] + lines[end + 1:]))
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", nargs="?")
    ap.add_argument("--apply", action="store_true", help="actually remove (default is a dry run)")
    args = ap.parse_args(argv)
    root = repo_root()
    catalog = load_catalog(root)
    if not args.name:
        for n, m in sorted(catalog.items()):
            state = "installed" if module_present(root, m) else "not installed"
            print(f"{n:<12} {state:<14} {m.get('summary', '')}")
        return 0
    if args.name not in catalog:
        print(f"error: unknown module '{args.name}'. Known: {', '.join(sorted(catalog))}", file=sys.stderr)
        return 2
    mod = catalog[args.name]
    installed = load_modules(root)
    if args.name not in installed:
        print(f"{args.name} is not installed; nothing to do")
        return 0
    dependants = [n for n, m in installed.items() if args.name in (m.get("requires") or [])]
    if dependants:
        print(f"error: module(s) {', '.join(dependants)} require '{args.name}'; remove those first", file=sys.stderr)
        return 2
    targets = [p for p in mod["paths"] if (root / p).exists()]
    edits = [e for e in mod.get("text_edits", []) if (root / e["path"]).exists()]
    if args.apply:
        try:
            check_removal(root, targets, [e["path"] for e in edits])
        except (ValueError, OSError, RecursionError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    print(f"module '{args.name}': {mod.get('summary', '')}")
    for p in targets:
        print(f"  {'remove' if args.apply else 'would remove'}: {p}")
    for e in edits:
        print(f"  {'edit' if args.apply else 'would edit'}: {e['path']}")
    if mod.get("removal_notes"):
        print(f"  note: {mod['removal_notes']}")
    if not args.apply:
        print("dry run. Re-run with --apply to remove.")
        return 0
    for p in targets:
        full = root / p
        shutil.rmtree(full) if full.is_dir() else full.unlink()
        _prune_empty_parents(root, full)
    for e in edits:
        full = root / e["path"]
        if not apply_text_edit(full, e):
            print(f"  note: {e['path']} no longer contains the marker; skipped")
    remaining = [n for n in installed if n != args.name]
    if update_answers(root, remaining):
        print("  updated .copier-answers.yml (profile: custom)")
    sync_agents.sync(root)  # first: adapters can create or delete files the indexes describe
    sync_indexes.write_outputs(root)
    check = root / "tools" / "check.py"
    result = subprocess.run([sys.executable, str(check)], cwd=root, env={**os.environ, "REPO_ROOT": str(root)})
    print("module removed." + ("" if result.returncode == 0 else " check.py reports problems: fix them (usually dangling mentions)."))
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
