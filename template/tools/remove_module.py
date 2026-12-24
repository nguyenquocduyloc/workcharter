#!/usr/bin/env python3
"""Cut an optional module out of the repo cleanly.

Usage:
  python3 tools/remove_module.py                 list modules (installed / not)
  python3 tools/remove_module.py <name>          preview the cut (dry run)
  python3 tools/remove_module.py <name> --apply  move it out, then re-sync indexes/adapters and run the checks

The module is moved, not deleted: it goes to a new folder in <project folder>-removed-modules/ beside the
project, or in the folder given with --keep-in. docs/dev/how-to/cut-a-module.md says how to undo a cut.

Afterwards, if the repo came from the Copier template, .copier-answers.yml is updated
(profile: custom, custom_modules: what remains) so `copier update` does not bring the module back.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_agents  # noqa: E402
import sync_indexes  # noqa: E402
from _lib import load_catalog, load_modules, module_present, read_text, repo_root, write_bytes, write_text  # noqa: E402

ANSWERS = ".copier-answers.yml"
SYNCS = "python3 tools/sync_agents.py, python3 tools/sync_indexes.py, python3 tools/check.py --strict"


class Refused(Exception):
    """The cut did not happen; the message says why."""


def present(root: Path, rel: str) -> bool:
    """Whether something is at `rel`, a dangling link included. A path that cannot be examined is not "absent"."""
    try:
        (root / rel).lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as e:
        raise Refused(f"cannot examine {rel}: {e}") from e
    return True


def check_places(root: Path, targets: list[str], edited: list[str], base: Path) -> None:
    for rel in [*targets, *edited]:
        for part in [*([Path(rel)] if rel in edited else []), *list(Path(rel).parents)[:-1]]:
            if (root / part).is_symlink():
                raise Refused(f"{part.as_posix()} is a link; {rel} is not moved or edited through a link")
    try:
        real = base.resolve()
        inside = any(p.exists() and p.samefile(root) for p in (real, *real.parents))  # samefile: letter case may differ
        if inside or base.is_symlink() or (base.exists() and not base.is_dir()):
            raise Refused(f"the holding place {base} is {'inside the project' if inside else 'a link or not a folder'}; "
                          "choose another with --keep-in DIR")
    except OSError as e:
        raise Refused(f"cannot examine the holding place {base}: {e}") from e


def _same(a: Path, b: Path) -> bool:
    try:
        return a.read_bytes() == b.read_bytes()
    except OSError:
        return False


def move_out(root: Path, name: str, targets: list[str], edits: list[dict], edited: list[str],
             remaining: list[str], base: Path) -> Path:
    """Copy the files to edit, edit them, then move the module's paths. A stop on the way puts things back."""
    try:
        base.mkdir(exist_ok=True)
        hold = Path(tempfile.mkdtemp(prefix=f"{name}-{dt.datetime.now():%Y%m%d-%H%M%S}-", dir=base))
    except OSError as e:
        raise Refused(f"cannot make a holding folder: {e}; choose another place with --keep-in DIR") from e
    copied: list[str] = []
    moving: list[str] = []
    try:
        print(f"  holding folder: {hold}", flush=True)
        write_text(hold / ".gitignore", "*\n")
        for rel in edited:
            (hold / "edited" / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / rel, hold / "edited" / rel)
            copied.append(rel)
        for e in edits:
            if not apply_text_edit(root / e["path"], e):
                print(f"  note: {e['path']} no longer contains the marker; skipped")
        update_answers(root, remaining)
        for rel in targets:
            for parent in reversed(Path(rel).parents):  # same modes, so that copying moved/ back keeps the project's
                (hold / "moved" / parent).mkdir(exist_ok=True)
                shutil.copymode(root / parent, hold / "moved" / parent)
            moving.append(rel)  # recorded first: a stop right after the move must find it
            try:
                os.rename(root / rel, hold / "moved" / rel)
            except OSError as e:
                raise OSError(f"cannot move {rel}: {e}; a holding folder on the same disk may help: --keep-in DIR") from e
    except BaseException as e:
        why = str(e) or type(e).__name__
        for rel in reversed(moving):
            with contextlib.suppress(OSError, KeyboardInterrupt):
                if os.path.lexists(hold / "moved" / rel) and not os.path.lexists(root / rel):
                    os.rename(hold / "moved" / rel, root / rel)
        for rel in copied:
            with contextlib.suppress(OSError, KeyboardInterrupt):
                if not _same(hold / "edited" / rel, root / rel):
                    write_bytes(root / rel, (hold / "edited" / rel).read_bytes())
                    shutil.copystat(hold / "edited" / rel, root / rel)
        left = [f"moved/{rel}" for rel in moving if os.path.lexists(hold / "moved" / rel)]
        left += [f"edited/{rel}" for rel in copied if not _same(hold / "edited" / rel, root / rel)]
        if left:
            raise Refused(f"{why}\nnot put back (a path that exists again is left alone), still in {hold}: {', '.join(left)}") from e
        shutil.rmtree(hold, ignore_errors=True)
        raise Refused(f"{why}\nthe module's paths and the edited files are back in place") from e
    return hold


def update_answers(root: Path, remaining: list[str]) -> bool:
    path = root / ANSWERS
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
    ap.add_argument("--apply", action="store_true", help="actually move the module out (default is a dry run)")
    ap.add_argument("--keep-in", metavar="DIR", help="put the holding folder in DIR, a place outside the project")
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
    try:
        return cut(root, args.name, catalog, args.apply, args.keep_in)
    except Refused as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def cut(root: Path, name: str, catalog: dict[str, dict], apply: bool, keep_in: str | None) -> int:
    mod = catalog[name]
    here = {p for m in catalog.values() for p in m["paths"] if present(root, p)}  # all: the answers file lists the rest
    installed = load_modules(root)
    if name not in installed:
        print(f"{name} is not installed; nothing to move. After a cut that was stopped, run: {SYNCS}")
        return 0
    dependants = [n for n, m in installed.items() if name in (m.get("requires") or [])]
    if dependants:
        raise Refused(f"module(s) {', '.join(dependants)} require '{name}'; remove those first")
    targets = [p for p in mod["paths"] if p in here]
    edits = [e for e in mod.get("text_edits", []) if present(root, e["path"])]
    edited = [*dict.fromkeys(e["path"] for e in edits), *([ANSWERS] if present(root, ANSWERS) else [])]
    base = Path(keep_in).absolute() if keep_in else root.parent / f"{root.name}-removed-modules"
    check_places(root, targets, edited, base)
    print(f"module '{name}': {mod.get('summary', '')}")
    for p in targets:
        print(f"  {'move' if apply else 'would move'}: {p}")
    for p in edited:
        print(f"  {'edit' if apply else 'would edit'}: {p}{'' if p == ANSWERS else ' (if the text is still there)'}")
    if mod.get("removal_notes"):
        print(f"  note: {mod['removal_notes']}")
    if not apply:
        print("  would write the indexes and adapters again")
        print(f"  would move to: a new folder in {base}")
        print("dry run. Re-run with --apply to cut.")
        return 0
    hold = move_out(root, name, targets, edits, edited, [n for n in installed if n != name], base)
    try:
        for p in targets:
            _prune_empty_parents(root, root / p)
        for line in sync_agents.sync(root):  # first: adapters can create or delete files the indexes describe
            if line.startswith(("SKIPPED", "kept")):
                print(f"  {line}")
        sync_indexes.write_outputs(root)
        check = root / "tools" / "check.py"
        result = subprocess.run([sys.executable, str(check)], cwd=root, env={**os.environ, "REPO_ROOT": str(root)})
    except BaseException as e:
        print(f"error: {str(e) or type(e).__name__}\nthe module is out, in {hold}; still to run: {SYNCS}", file=sys.stderr)
        return 1
    print(f"module moved to {hold}." + ("" if result.returncode == 0 else " check.py reports problems: fix them (usually dangling mentions)."))
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
