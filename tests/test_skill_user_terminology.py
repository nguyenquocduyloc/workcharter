"""The shipped skills speak of the user, not the owner, except for named policy terms.

Reads the template directly; generates nothing. The helpers follow `tests/test_advisor_plan.py`.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADVISOR = "template/agents/skills/advisor-partner/"
BRIDGE = "the user (in a workcharter project, the owner)"
DESCRIPTION = "Senior advisor for substantial decisions and complex work in any field. Clarifies in rounds, then advises, explains and critiques, writes a handoff brief, or delivers and verifies the work. The user can choose deeper co-design. Runs only when you start it."
ASSOCIATE = "template/agents/skills/advisor-associate/"
ALLOWED = (BRIDGE, "owner-decision filter", "owner-filter", "project's ambitious owner", "`owner`",
           "<owner>", "--owner-granted")  # GitHub's placeholder and the merge script's flag
FILES = [
    *sorted((ROOT / ADVISOR).rglob("*.md")),
    *sorted((ROOT / ASSOCIATE).rglob("*.md")),
    ROOT / "template/agents/skills/research-question/SKILL.md",
    *sorted((ROOT / "template/agents/skills/write-skill").rglob("*.md")),
    ROOT / "template/agents/skills/orchestrate-work/assets/builder-brief.md",
    ROOT / "template/agents/skills/orchestrate-work/assets/reviewer-brief.md",
]


def test_the_advisor_description_is_the_new_user_facing_one():
    front = (ROOT / ADVISOR / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
    description = next(line for line in front.splitlines() if line.startswith("description: "))
    assert description == "description: " + DESCRIPTION


def test_the_advisor_first_paragraph_carries_the_vocabulary_bridge():
    body = (ROOT / ADVISOR / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[2].strip()
    opening = next(paragraph for paragraph in body.split("\n\n") if not paragraph.startswith("#"))
    assert BRIDGE in " ".join(opening.split())
    assert BRIDGE in (ROOT / ASSOCIATE / "SKILL.md").read_text()


def test_every_remaining_owner_mention_is_an_allowed_term():
    # The project owner declares reviewer eligibility. The user can separately choose a reviewer.
    owner_declaration = "The owner declares the strict-reviewer class in the committed project mapping, `agents/models.md` (optional integration: model-mapping)."
    hits = []
    for path in FILES:
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.splitlines(), 1):
            stripped = line
            if path == ROOT / ADVISOR / "references/models.md":
                stripped = stripped.removeprefix(owner_declaration)
            for allowed in ALLOWED:
                stripped = stripped.replace(allowed, "")
            if re.search(r"owner", stripped, re.I):
                hits.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {line.strip()}")
    assert not hits, "\n".join(hits)
