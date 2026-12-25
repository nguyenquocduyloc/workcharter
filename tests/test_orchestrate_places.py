"""orchestrate-work: every file of the skill is reached from its entry page."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "template/agents/skills/orchestrate-work"


def read(name):
    return (SKILL / name).read_text(encoding="utf-8")


def named_files(name):
    """The skill files that one file sends its reader to."""
    text, folder = read(name), (SKILL / name).parent
    links = [os.path.relpath((folder / link).resolve(), SKILL.resolve())
             for link in re.findall(r"\]\(([^)#\s]+\.\w+)(?:#[^)]*)?\)", text) if "://" not in link]
    plain = re.findall(r"(?:`|<orchestrate-work>/)((?:references|assets)/[\w./-]+\.\w+)`", text)
    return {found for found in [*links, *plain] if (SKILL / found).is_file()}


def test_every_file_is_reached_from_the_skill():
    reached, queue = {"SKILL.md"}, ["SKILL.md"]
    while queue:
        for name in named_files(queue.pop()) - reached:
            reached.add(name)
            if name.endswith(".md"):
                queue.append(name)
    everything = {path.relative_to(SKILL).as_posix() for folder in ("references", "assets")
                  for path in (SKILL / folder).rglob("*") if path.is_file()
                  and not path.read_bytes().startswith(b"# Moved\n")}  # kept for a link from elsewhere, not to be read
    assert everything - reached == set()
