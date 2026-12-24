"""One digest per text file the two advisors load, so that no instruction changes without a line in the diff.

After rereading the whole change, regenerate from the repository root: python3 -B tests/_advisor_texts.py
"""
import hashlib
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "template/agents/skills"
PINNED = ROOT / "tests/fixtures/advisor-text-digests.txt"
COMMAND = "python3 -B tests/_advisor_texts.py"


def read_regular_markdown(root, path):
    """Read a regular file through directory descriptors, refusing symlink components."""
    parts = path.relative_to(root).parts
    assert parts and ".." not in parts, path
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = child
        if not stat.S_ISREG(os.stat(parts[-1], dir_fd=directory, follow_symlinks=False).st_mode):
            return None
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        with os.fdopen(fd, "r", encoding="utf-8") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                return None
            return handle.read()
    finally:
        os.close(directory)


def texts() -> dict[str, str]:
    """Read regular Markdown files of both advisors, including copies and plan templates."""
    files = {}
    for name in ("advisor-associate", "advisor-partner"):
        folder = SKILLS / name
        if folder.is_symlink():
            continue
        for path in sorted(folder.rglob("*.md")):
            text = read_regular_markdown(ROOT, path)
            if text is not None:
                files[path.relative_to(SKILLS).as_posix()] = text
    return files


def digests(files: dict[str, str]) -> str:
    return "".join(f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  {name}\n" for name, text in sorted(files.items()))


def changed(files: dict[str, str], pinned: str) -> list[str]:
    """Name each file that was added, changed or dropped since the digests were written."""
    return sorted({line.split("  ", 1)[1] for line in set(digests(files).splitlines()) ^ set(pinned.splitlines())})


if __name__ == "__main__":
    PINNED.write_text(digests(texts()), encoding="utf-8")
    print(f"wrote {PINNED.relative_to(ROOT)}")
