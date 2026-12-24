#!/usr/bin/env python3
"""Cut an optional module out of the repo cleanly.

Usage:
  python3 tools/remove_module.py                 list modules (installed / not)
  python3 tools/remove_module.py <name>          preview what would be removed (dry run)
  python3 tools/remove_module.py <name> --apply  remove it, then re-sync indexes/adapters and run the checks

Afterwards, if the repo came from the Copier template, .copier-answers.yml is updated
(profile: custom, custom_modules: what remains) so `copier update` does not bring the module back.

The preview and --apply refuse alike (exit 2, nothing changed) when:
  - another installed module requires this one,
  - something under the module's paths is not in the last commit as it is now (this covers another repository
    inside a module, and a project that the last commit does not hold),
  - a parent folder of a path it would remove or edit is a link,
  - there is a commit, and not everything could be compared with it (it says what).
With no commit to read (before the first one, without Git, or when Git refuses the repository) it says so and
does not compare. What to do then: docs/dev/how-to/cut-a-module.md.
"""
from __future__ import annotations

import argparse
import errno
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_agents  # noqa: E402
import sync_indexes  # noqa: E402
from _lib import load_catalog, load_modules, module_present, read_text, repo_root, write_text  # noqa: E402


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


def linked_parent(root: Path, rel: str) -> str | None:
    """The first parent folder of `rel` that is a link, or None."""
    for parent in reversed(Path(rel).parents[:-1]):
        if (root / parent).is_symlink():
            return parent.as_posix()
    return None


def compare_with_head(root: Path, paths: list[str]) -> tuple[dict[str, str], list[str]] | None:
    """What lies under `paths` that Git cannot bring back from HEAD, and what could not be compared.

    None: there is no commit to read (no Git, no repository, Git refuses the repository, or no HEAD commit).
    Otherwise an answer that is missing counts as a reason to stop, never as "nothing found". Each thing found is
    "" or "whole" (a whole module path), "repository" or "at path" (a repository of its own, the latter at a
    module path itself) or "marked" (Git is told not to look at it).
    """
    # inherited pathspec settings would change what the paths below match
    env = {k: v for k, v in os.environ.items() if not (k.startswith("GIT_") and k.endswith("_PATHSPECS"))}

    def git(*args: str) -> subprocess.CompletedProcess:
        # core.fsmonitor: a monitor's word that nothing changed is not a comparison
        return subprocess.run(["git", "-C", str(root), "-c", "core.fileMode=false", "-c", "core.fsmonitor=false",
                               *args], capture_output=True, env=env)

    def why(done: subprocess.CompletedProcess) -> str:
        lines = done.stderr.decode(errors="replace").splitlines()
        first = next((line for line in lines if line.startswith(("fatal:", "error:"))), None)
        return first or (lines[0] if lines else f"git exited {done.returncode}")

    try:
        if git("rev-parse", "-q", "--verify", "HEAD").returncode != 0:
            return None
    except OSError:
        return None
    top = git("rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return {}, [f"the working tree: {why(top)}"]
    tree = Path(os.fsdecode(top.stdout.rstrip(b"\n")))
    if not any(tree.is_dir() and os.path.samefile(folder, tree) for folder in [root, *root.parents]):
        return {}, [f"this project is not inside the working tree Git reads: {tree}"]

    problems: list[str] = []

    def ask(what: str, *args: str) -> list[str]:
        # icase: on a disk that ignores case, another spelling of a name is the same file
        done = git(*args, "--", *[f":(icase){p}" for p in paths])
        if done.returncode != 0:
            problems.append(f"{what}: {why(done)}")
            return []
        return [os.fsdecode(x) for x in done.stdout.split(b"\0") if x]

    tracked = ask("tracked files", "ls-files", "-z", "-v", "--stage")
    # --killed: what stands where the commit has a file or a folder of another kind
    others = ask("files Git does not track", "ls-files", "-z", "--others", "--killed", "--directory",
                 "--no-empty-directory")
    changed = ask("changes", "diff", "--name-only", "-z", "--relative", "--diff-filter=d", "HEAD")
    answered = not problems
    found = dict.fromkeys(changed + others, "")
    known = [rel.rstrip("/").casefold() for rel in others]
    for entry in tracked:
        meta, rel = entry.split("\t", 1)
        known.append(rel.casefold())
        tag, mode = meta.split()[:2]
        if mode == "160000":  # the commit holds only the number of that repository's commit
            # a folder that cannot be read is reported by the walk below
            if (root / rel).is_dir() and os.access(root / rel, os.R_OK) and os.listdir(root / rel):
                found[rel + "/"] = "repository"
        elif (tag.islower() or tag == "S") and os.path.lexists(root / rel):
            found[rel] = "marked"

    def unreadable(error: OSError) -> None:
        problems.append(f"{Path(error.filename).relative_to(root).as_posix()}: {error.strerror}")

    for p in paths:
        holds_files = not (root / p).is_dir() or (root / p).is_symlink()
        if not holds_files:  # Git does not list a `.git` that sits in a folder whose files are committed here
            for folder, dirs, files in os.walk(root / p, onerror=unreadable):
                if not os.access(folder, os.X_OK):  # Git takes a file it cannot reach there for a deleted one
                    unreadable(PermissionError(errno.EACCES, "files in it cannot be reached", folder))
                holds_files = holds_files or bool(files) or any(Path(folder, d).is_symlink() for d in dirs)
                if ".git" in dirs or ".git" in files:
                    found[Path(folder).relative_to(root).as_posix() + "/"] = "repository"
                    dirs.clear()
        name = p.casefold()
        if answered and holds_files and not any(k == name or k.startswith(name + "/") for k in known):
            problems.append(f"{p}: Git says nothing about it (a folder above it may be recorded as a submodule)")
    for p in paths:
        for rel in (p, p + "/"):
            if rel in found and found[rel] != "marked":
                found[rel] = "at path" if found[rel] == "repository" else "whole"
    return {rel: kind for rel, kind in sorted(found.items()) if rel + "/" not in found}, problems


def refusal(links: list[str], lost: dict[str, str], problems: list[str]) -> list[str]:
    """The lines that say why nothing was changed, or none."""
    if links:
        return [f"error: nothing changed. These folders are links: {', '.join(links)}",
                "Put a real folder in place of each link, commit that, then run again"]
    out: list[str] = []
    if lost:
        out.append("error: nothing changed. Git cannot bring these back from the last commit:")
        notes = {"marked": " (marked skip-worktree or assume-unchanged)", "whole": " (a whole module path)",
                 "at path": " (a repository at a module path itself)"}
        out += [f"  {rel}{notes.get(kind, '')}" for rel, kind in list(lost.items())[:20]]
        if len(lost) > 20:
            out.append(f"  and {len(lost) - 20} more")
        advice = {
            "": "Commit them, move them away or delete them, then run again",
            "whole": "A whole module path: commit it, then run again. If a larger repository ignores the project, "
                     "run `git init` in the project and commit there. If you ignore a folder on purpose, move what "
                     "is in it away and leave it empty. Moving or deleting the whole path can leave the rest of the "
                     "cut undone",
            "marked": "A marked file: `git update-index --no-skip-worktree <path>` (or `--no-assume-unchanged`) "
                      "shows its changes again; then run again",
            "repository": "A folder that is a repository of its own: move it away. For a submodule, "
                          "`git submodule deinit <path>` empties it, ignored files included: look first",
            "at path": "A repository at a module path itself: for a submodule, `git submodule deinit <path>` (ignored "
                       "files go too: look first). Otherwise move only its `.git` away (it stays yours), commit what "
                       "is left and run again; if the commit holds the folder as a bare link, run "
                       "`git rm --cached <path>` before that commit",
        }
        out += [line for kind, line in advice.items() if kind in lost.values()]
    if problems:
        out.append("error: nothing changed. Not everything could be compared with the last commit:")
        out += [f"  {line}" for line in problems]
        out.append("Repair that, then run again")
    return out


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
    links = sorted({link for p in targets + [e["path"] for e in edits] if (link := linked_parent(root, p))})
    compared = None if links else compare_with_head(root, targets)
    stop = refusal(links, *(compared or ({}, [])))
    if stop:
        print("\n".join(stop), file=sys.stderr)
        return 2
    print(f"module '{args.name}': {mod.get('summary', '')}")
    for p in targets:
        print(f"  {'remove' if args.apply else 'would remove'}: {p}")
    for e in edits:
        print(f"  {'edit' if args.apply else 'would edit'}: {e['path']}")
    if mod.get("removal_notes"):
        print(f"  note: {mod['removal_notes']}")
    if compared is None:
        print("  note: not compared with a commit (none yet, no Git, or Git refuses the repository); "
              "what is removed may not come back")
    if not args.apply:
        print("dry run. Re-run with --apply to remove.")
        return 0
    for e in edits:
        full = root / e["path"]
        if not apply_text_edit(full, e):
            print(f"  note: {e['path']} no longer contains the marker; skipped")
    remaining = [n for n in installed if n != args.name]
    if update_answers(root, remaining):
        print("  updated .copier-answers.yml (profile: custom)")
    for p in targets:  # last: while one is left, the module counts as installed and the run can be repeated
        full = root / p
        shutil.rmtree(full) if full.is_dir() and not full.is_symlink() else full.unlink()
        _prune_empty_parents(root, full)
    for line in sync_agents.sync(root):  # first: adapters can create or delete files the indexes describe
        if line.startswith(("SKIPPED", "kept")):
            print(f"  {line}")
    sync_indexes.write_outputs(root)
    check = root / "tools" / "check.py"
    result = subprocess.run([sys.executable, str(check)], cwd=root, env={**os.environ, "REPO_ROOT": str(root)})
    print("module removed." + ("" if result.returncode == 0 else " check.py reports problems: fix them (usually dangling mentions)."))
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
