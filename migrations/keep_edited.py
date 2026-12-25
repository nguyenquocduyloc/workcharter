"""Bring generated files with somebody's edit through an update when Git ignores them.

Copier deletes a generated file whose source the new version no longer has. Git holds the others; an ignored one would
be gone. copier.yml runs this script in the project twice: `before` puts copies into the project's own Git folder, and
`after` brings back what is gone. The adapter sync, which runs next, then names each file until somebody deletes it.
"""
import os
import shutil
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "template" / "tools"))
import _generated  # noqa: E402
from _lib import inside_root  # noqa: E402
from keep_questions import aside, copy, git_line, same  # noqa: E402
from sync_agents import MANIFEST, _previous_manifest  # noqa: E402


def say(text: str) -> None:
    print(text, file=sys.stderr)


def folder() -> Path:
    return aside().with_name("edited")


def before() -> None:
    root, kept = Path.cwd(), folder()
    if kept.exists():  # an earlier update stopped half way
        older = kept.rename(kept.with_name(f"edited.{time.time_ns()}"))
        say(f"an earlier update left copies of edited files, now at {older}")
    listed = _previous_manifest(root)
    rels = [rel for rel in listed if inside_root(root, rel) and (root / rel).is_file() and not (root / rel).is_symlink()]
    for rel in sorted(_generated.edited(root, rels, listed, *_generated.earlier_manifests(root, MANIFEST), update=True)):
        (kept / rel).parent.mkdir(parents=True, exist_ok=True)
        copy(root / rel, kept / rel)


def after() -> None:
    root, kept = Path.cwd(), folder()
    for path in sorted(p for p in kept.rglob("*") if p.is_file()):
        rel = path.relative_to(kept).as_posix()
        target = root / rel
        try:
            if not os.path.lexists(target) and inside_root(root, rel):
                target.parent.mkdir(parents=True, exist_ok=True)
                copy(path, target)
                say(f"{rel}: this version has no source for it, and it stays, because Git does not hold your edit")
            if target.is_file() and same(path, target):
                path.unlink()
                continue
            why = "another file has taken the place"
        except OSError as exc:
            why = str(exc)
        say(f"{rel}: your edited copy is not back. It is at {path}: {why}")
    if kept.exists() and not any(p.is_file() for p in kept.rglob("*")):
        shutil.rmtree(kept)


if __name__ == "__main__":
    git_line("rev-parse", "--git-dir")
    try:
        {"before": before, "after": after}[sys.argv[1]]()
    except OSError as exc:  # before the update nothing is changed yet, so it is better to stop than to lose an edit
        sys.exit(f"could not set aside the edited generated files: {exc}")
