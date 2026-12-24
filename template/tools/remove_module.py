#!/usr/bin/env python3
"""Cut an optional module out of the repo cleanly, or put it back.

Usage:
  python3 tools/remove_module.py                         list modules (installed / not)
  python3 tools/remove_module.py <name>                  preview the cut (dry run)
  python3 tools/remove_module.py <name> --apply          move it out, then re-sync indexes/adapters and run the checks
  python3 tools/remove_module.py <name> --undo <folder>  preview the way back from a holding folder; --apply does it

The module is moved, not deleted: it goes to a new holding folder in <project folder>-removed-modules/ beside the
project, or in the folder given with --keep-in. See docs/dev/how-to/cut-a-module.md.

Afterwards, if the repo came from the Copier template, .copier-answers.yml is updated
(profile: custom, custom_modules: what is installed) so `copier update` does not bring the module back.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_agents  # noqa: E402
import sync_indexes  # noqa: E402
from _lib import load_catalog, load_modules, module_present, read_text, repo_root, write_bytes, write_text  # noqa: E402

ANSWERS = ".copier-answers.yml"
SYNCS = "python3 tools/sync_agents.py, python3 tools/sync_indexes.py, python3 tools/check.py --strict"


class Refused(Exception):
    """Nothing was moved, or not all of it; the message says why."""


def present(base: Path, rel: str) -> bool:
    """Whether something is at `rel`, a dangling link included. A path that cannot be examined is not "absent"."""
    try:
        (base / rel).lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as e:
        raise Refused(f"cannot examine {rel}: {e}") from e
    return True


def refuse_links(base: Path, rels: list[str], files: list[str]) -> None:
    for rel in [*rels, *files]:
        for part in [*([Path(rel)] if rel in files else []), *list(Path(rel).parents)[:-1]]:
            if (base / part).is_symlink():
                raise Refused(f"{part.as_posix()} is a link; {rel} is not moved or edited through a link")


def refuse_place(root: Path, base: Path) -> None:
    try:
        real = base.resolve()
        inside = any(p.exists() and p.samefile(root) for p in (real, *real.parents))  # samefile: letter case may differ
        if inside or base.is_symlink() or (base.exists() and not base.is_dir()):
            raise Refused(f"the holding place {base} is {'inside the project' if inside else 'a link or not a folder'}; "
                          "choose another with --keep-in DIR")
    except OSError as e:
        raise Refused(f"cannot examine the holding place {base}: {e}") from e


def transfer(root: Path, hold: Path, out: bool, rels: list[str], files: list[str], edit: Callable[[], None]) -> None:
    """Call `edit`, which changes `files`, then move each path out to `hold` or back. A stop on the way puts things back."""
    source, target = (root, hold / "moved") if out else (hold / "moved", root)
    before: dict[str, bytes] = {}
    made: list[Path] = []
    moving: list[str] = []
    try:
        for rel in files:
            before[rel] = (root / rel).read_bytes()
        edit()
        for rel in rels:
            for parent in reversed(Path(rel).parents):
                if not (target / parent).is_dir():
                    made.append(target / parent)
                    (target / parent).mkdir()
                    shutil.copymode(source / parent, target / parent)
            if os.path.lexists(target / rel):
                raise OSError(f"{target / rel} exists")
            moving.append(rel)  # recorded first: a stop right after the move must find it
            try:
                os.rename(source / rel, target / rel)
            except OSError as e:
                raise OSError(f"cannot move {rel}: {e}; the holding folder must be on the project's disk (for a cut: --keep-in DIR)") from e
    except BaseException as e:
        stop = (OSError, KeyboardInterrupt)
        for rel in reversed(moving):
            with contextlib.suppress(*stop):
                if os.path.lexists(target / rel) and not os.path.lexists(source / rel):
                    os.rename(target / rel, source / rel)
        left = [str(target / rel) for rel in moving if os.path.lexists(target / rel)]
        for rel, data in before.items():
            with contextlib.suppress(*stop):
                if (root / rel).read_bytes() != data:
                    write_bytes(root / rel, data)
                continue
            left.append(str(root / rel))
        for folder in reversed(made):
            with contextlib.suppress(*stop):
                folder.rmdir()
        why = str(e) or type(e).__name__
        if left:
            raise Refused(f"{why}\nnot put back (a path that exists again is left alone): {', '.join(left)}\nholding folder: {hold}") from e
        if out:
            shutil.rmtree(hold, ignore_errors=True)
        raise Refused(f"{why}\nwhat was moved or edited is back in place") from e


def settle(root: Path, hold: Path, out: bool, rels: list[str]) -> int | None:
    """After the move: empty parents, syncs, check. Returns the check's exit code, or None after a stop."""
    try:
        for rel in rels:
            _prune_empty_parents(root if out else hold, (root if out else hold / "moved") / rel)
        for line in sync_agents.sync(root):  # first: adapters can create or delete files the indexes describe
            if line.startswith(("SKIPPED", "kept")):
                print(f"  {line}")
        sync_indexes.write_outputs(root)
        sys.stdout.flush()
        return subprocess.run([sys.executable, str(root / "tools" / "check.py")], cwd=root,
                              env={**os.environ, "REPO_ROOT": str(root)}).returncode
    except BaseException as e:
        print(f"error: {str(e) or type(e).__name__}\nthe module is {'out, in' if out else 'back from'} {hold}; "
              f"still to run: {SYNCS}", file=sys.stderr)
        return None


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
    ap.add_argument("--undo", metavar="FOLDER", help="put the module back from this holding folder; a dry run without --apply")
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
        # every module's paths, not only this one's: the answers file lists all that are installed
        here = {p for m in catalog.values() for p in m["paths"] if present(root, p)}
        if args.undo is not None:
            return undo(root, args.name, catalog[args.name], here, args.apply, Path(args.undo).resolve())
        return cut(root, args.name, catalog[args.name], here, args.apply, args.keep_in)
    except Refused as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


def cut(root: Path, name: str, mod: dict, here: set[str], apply: bool, keep_in: str | None) -> int:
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
    refuse_links(root, targets, edited)
    refuse_place(root, base)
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
    try:
        base.mkdir(exist_ok=True)
        hold = Path(tempfile.mkdtemp(prefix=f"{name}-{dt.datetime.now():%Y%m%d-%H%M%S}-", dir=base))
    except OSError as e:
        raise Refused(f"cannot make a holding folder: {e}; choose another place with --keep-in DIR") from e

    def edit() -> None:
        print(f"  holding folder: {hold}", flush=True)
        write_text(hold / ".gitignore", "*\n")
        for rel in edited:
            (hold / "edited" / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / rel, hold / "edited" / rel)
        for e in edits:
            if not apply_text_edit(root / e["path"], e):
                print(f"  note: {e['path']} no longer contains the marker; skipped")
        update_answers(root, [n for n in installed if n != name])

    transfer(root, hold, True, targets, edited, edit)
    code = settle(root, hold, True, targets)
    if code is None:
        return 1
    print(f"module moved to {hold}." + ("" if code == 0 else " check.py reports problems: fix them (usually dangling mentions)."))
    return code


def undo(root: Path, name: str, mod: dict, here: set[str], apply: bool, hold: Path) -> int:
    moved = hold / "moved"
    rels = [p for p in mod["paths"] if present(moved, p)]
    if moved.is_symlink() or not rels:
        raise Refused(f"{hold} holds nothing of '{name}'. If a cut or an undo was stopped, run: {SYNCS}; "
                      "then compare its edited/ with the project's files")
    refuse_links(moved, rels, [])
    for folder, dirs, others in os.walk(moved):
        for entry in [*dirs, *others]:
            rel = (Path(folder) / entry).relative_to(moved).as_posix()
            if rel in rels:
                dirs[:] = [d for d in dirs if d != entry]  # the module's own; no need to look inside
            elif entry in others or not any(p.startswith(rel + "/") for p in mod["paths"]):
                raise Refused(f"{moved / rel} is not part of '{name}'; take it out of the holding folder first")
    absent = [m for m in mod.get("requires") or [] if m not in load_modules(root)]
    if absent:
        raise Refused(f"'{name}' requires module(s) {', '.join(absent)}; put those back first")
    if taken := [p for p in rels if p in here]:
        raise Refused(f"already in the project: {', '.join(taken)}; move that away first")
    answers = [ANSWERS] if present(root, ANSWERS) else []
    refuse_links(root, rels, answers)
    for p in rels:
        print(f"  {'move back' if apply else 'would move back'}: {p}")
    if not apply:
        print("dry run. Re-run with --apply to put the module back.")
        return 0
    transfer(root, hold, False, rels, answers, lambda: update_answers(root, [*{*load_modules(root), name}]))
    code = settle(root, hold, False, rels)
    for was in sorted(p for p in (hold / "edited").rglob("*") if p.is_file() and p != hold / "edited" / ANSWERS):
        rel = was.relative_to(hold / "edited")
        now = (root / rel).read_text(encoding="utf-8", errors="replace").splitlines() if (root / rel).is_file() else []
        diff = list(difflib.unified_diff(now, was.read_text(encoding="utf-8", errors="replace").splitlines(), n=0, lineterm=""))[2:]
        if lines := [line[1:] for line in diff if line.startswith("+")]:
            print(f"{rel} had these lines at the cut. Put back those that belong to '{name}', in a longer line only its entry:")
            print("\n".join(f"  | {line}" for line in lines))
    print(f"module put back. Look through {hold}, then you can delete it.")
    return 1 if code is None else code


if __name__ == "__main__":
    sys.exit(main())
