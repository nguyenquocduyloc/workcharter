"""One default quality level, the same in every shipped place that names one."""

import re
from pathlib import Path

import pytest

from _text_oracles import flat

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "template/agents"
COMPONENT = AGENTS / "components/quality-levels.md"
COPIES = [COMPONENT, *sorted(AGENTS.glob("skills/*/references/components/quality-levels.md"))]
LEVEL = r"`?(prototype|usable|solid|polished)`?"
# Each way in which a shipped text names the default.
DEFAULT = re.compile(
    rf"(?i)If the level is omitted, use {LEVEL}|<confirmed level or {LEVEL} by default>|Default {LEVEL}\.|"
    rf"Default to {LEVEL} quality|{LEVEL} \(or \"default, not chosen\"\)")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def named_defaults() -> dict[str, str]:
    return {f"{path.relative_to(ROOT)}:{match.start()}": next(filter(None, match.groups()))
            for path in sorted((ROOT / "template").rglob("*"))
            if path.is_file() and path.suffix in {".md", ".jinja"}
            for match in DEFAULT.finditer(read(path))}


def test_every_place_that_names_a_default_names_usable():
    found = named_defaults()
    files = {key.rsplit(":", 1)[0] for key in found}
    # The advisors name no level themselves: tests/test_advisor_method.py checks that they point to the table.
    for path in (*COPIES, *(AGENTS / f"skills/orchestrate-work/assets/{role}-brief.md" for role in ("builder", "reviewer"))):
        assert path.relative_to(ROOT).as_posix() in files, f"{path.name} names no default"
    assert set(found.values()) == {"usable"}, found


@pytest.mark.parametrize("copy", COPIES, ids=lambda path: path.relative_to(AGENTS).parts[1])
def test_rule_text_keeps_its_cold_reader_at_the_default_level(copy):
    row = next(line for line in read(copy).splitlines() if line.startswith("| usable | The "))
    assert "Cold reader for changes to rules, documentation or skill text." in row
    assert "The hand-back and the pull request name every open ordinary major first, in plain words." in flat(read(copy))
