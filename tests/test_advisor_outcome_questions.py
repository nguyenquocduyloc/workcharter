"""The outcome questions: the advisor charter and the rounds reference must agree.

Reads the template directly; generates nothing. See ADR 0072. The helpers follow `tests/test_advisor_plan.py`.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = "template/agents/skills/advisor-partner/"
ROLE = "template/agents/roles/advisor/ROLE.md"
MODES = "template/agents/components/advisor-rounds.md"
SPAWNING = SKILL + "references/spawning.md"


def flat(path):
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


def has(text, pattern):
    assert re.search(pattern, text, re.I), pattern


def test_the_rounds_define_the_outcome_questions():
    modes = flat(MODES)
    has(modes, r"the `⭐` outcome questions, without readings or a recommendation")
    has(modes, r"Record the answers verbatim")
    has(modes, r"`O1a` For whom, \"Whom is it for, and when do they use it\?\"; `O1b` Pain, \"What bothers you now\?\".*`O1c` Success, \"How will you see that it worked\?\"")
    has(modes, r"`O2` Picture, .*\"What does a normal day look like once it works\?\"")
    has(modes, r"Every session in every mode asks all three, but outside `hardcore` and `extreme`,")


def test_the_advisor_charter_points_to_the_same_rounds():
    role = flat(ROLE)
    assert "The owner starts `advisor-associate`" in role
    assert "Follow the selected skill for the rounds, Confirm, delivery and private plan location." in role
    for name in ("advisor-associate", "advisor-partner"):
        entry = ROOT / f"template/agents/skills/{name}/SKILL.md"
        assert (entry.parent / "references/components/advisor-rounds.md").read_bytes() == (ROOT / MODES).read_bytes()
        assert "references/components/advisor-rounds.md" in entry.read_text()


def test_the_brief_cut_from_the_plan_carries_the_outcome_picture_to_both_briefs():
    text = flat(SPAWNING)
    assert "In the project templates, put the outcome picture under Objective in a builder brief and under What to review in a reviewer brief." in text
    assert "Cite the plan and give decision-bearing excerpts only when safe and necessary for the recipient." in text


def test_the_named_destinations_exist_in_the_brief_templates():
    assets = ROOT / "template/agents/skills/orchestrate-work/assets"
    has((assets / "builder-brief.md").read_text(encoding="utf-8"), r"(?m)^## Objective$")
    has((assets / "reviewer-brief.md").read_text(encoding="utf-8"), r"(?m)^## What to review$")
