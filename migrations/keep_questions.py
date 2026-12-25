"""Bring the open questions in work/HUMAN.md through an update from v0.16.0 or earlier.

Copier deletes the file there, because the template no longer has it. copier.yml runs this script in the project
twice: `before` puts a copy into the project's own Git folder, where nothing can be committed, and `after` brings it
back as a file that Git ignores. The copy goes away only when the file is back. No question is ever printed.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "template" / "tools"))
from _lib import QUEUE_FILE, parse_queue, private_file, read_text  # noqa: E402

QUEUE = Path(QUEUE_FILE)


def git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], capture_output=True, text=True, timeout=60)


def git_line(*args: str) -> str:
    res = git(*args)
    if res.returncode != 0:
        raise OSError(res.stderr.strip() or f"git {args[0]} failed")
    return res.stdout.rstrip("\n")


def aside() -> Path:
    """The place of the copy: per worktree, and per project when one repository holds several."""
    return Path(git_line("rev-parse", "--absolute-git-dir"), "workcharter", git_line("rev-parse", "--show-prefix"), "HUMAN.md")


def same(a: Path, b: Path) -> bool:
    if a.is_symlink() or b.is_symlink():
        return a.is_symlink() and b.is_symlink() and os.readlink(a) == os.readlink(b)
    return a.read_bytes() == b.read_bytes()


def copy(source: Path, target: Path) -> None:
    """A complete copy at a free place, or none. A symlink is copied as a symlink."""
    if source.is_symlink():
        os.symlink(os.readlink(source), target)
        return
    with open(target, "xb") as out:  # never over a file that is there
        try:
            out.write(source.read_bytes())
            out.flush()
            shutil.copymode(source, target)
        except BaseException:
            target.unlink()
            raise


def say(text: str) -> None:
    print(f"{QUEUE}: {text}", file=sys.stderr)


def set_away(path: Path) -> Path:
    return path.with_name(f"HUMAN.{time.time_ns()}.md")


def before() -> None:
    if not QUEUE.is_file():
        return
    waiting = parse_queue(read_text(QUEUE))
    kept = aside()
    if os.path.lexists(kept) and not same(kept, QUEUE):  # an earlier update stopped half way
        older = kept.rename(set_away(kept))
        say(f"an earlier update left another copy, now at {older}")
    if not waiting and (QUEUE.is_symlink() or git_line("ls-files", "--", QUEUE_FILE)):
        return  # nothing waits, and the text stays in Git or behind the symlink
    target = kept if waiting else set_away(kept)
    if not os.path.lexists(target):
        target.parent.mkdir(parents=True, exist_ok=True)
        copy(QUEUE, target)
    say(f"open questions are set aside at {target} until the update is done" if waiting else
        f"no question waits, so the update removes the file; a copy is at {target}")


def after() -> None:
    kept = aside()
    if not os.path.lexists(kept):
        return
    stays = f"your open questions are not back. They are at {kept}: "
    try:
        if os.path.lexists(QUEUE) and not same(kept, QUEUE):
            return say(f"{stays}another file has taken the place, so join the two by hand")
        if git("check-ignore", "-q", "--no-index", "--", QUEUE_FILE).returncode != 0:
            return say(f"{stays}Git does not ignore {QUEUE_FILE} here. Ignore it, then move them back")
        tracked = git_line("ls-files", "--", QUEUE_FILE)
        if tracked:
            git_line("rm", "--cached", "--quiet", "--", QUEUE_FILE)
        if not os.path.lexists(QUEUE):
            QUEUE.parent.mkdir(parents=True, exist_ok=True)
            copy(kept, QUEUE)
        if not (private_file(Path.cwd(), QUEUE_FILE) and same(kept, QUEUE)):
            return say(f"{stays}check {QUEUE_FILE} by hand")
        kept.unlink()
    except (OSError, subprocess.SubprocessError) as exc:
        return say(f"{stays}{exc}")
    say("your open questions are kept, and Git now ignores the file." +
        (" Git tracked it until now: its removal from Git is staged, and nothing else. Commit it with the update; "
         "old commits keep their copies." if tracked else ""))


if __name__ == "__main__":
    {"before": before, "after": after}[sys.argv[1]]()
