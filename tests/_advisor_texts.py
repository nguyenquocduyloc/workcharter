"""One digest per text file the two advisors load, so that no instruction changes without a line in the diff.

After rereading the whole change, regenerate from the repository root: python3 -B tests/_advisor_texts.py
"""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "template/agents/skills"
PINNED = ROOT / "tests/fixtures/advisor-text-digests.txt"
COMMAND = "python3 -B tests/_advisor_texts.py"


def texts() -> dict[str, str]:
    """Every Markdown file of both advisors, copied components and plan templates included."""
    return {path.relative_to(SKILLS).as_posix(): path.read_text(encoding="utf-8")
            for name in ("advisor-associate", "advisor-partner") for path in sorted((SKILLS / name).rglob("*.md"))}


def digests(files: dict[str, str]) -> str:
    return "".join(f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  {name}\n" for name, text in sorted(files.items()))


def changed(files: dict[str, str], pinned: str) -> list[str]:
    """Name each file that was added, changed or dropped since the digests were written."""
    return sorted({line.split("  ", 1)[1] for line in set(digests(files).splitlines()) ^ set(pinned.splitlines())})


if __name__ == "__main__":
    PINNED.write_text(digests(texts()), encoding="utf-8")
    print(f"wrote {PINNED.relative_to(ROOT)}")
