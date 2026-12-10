"""The two fixed open outcome questions: the advisor charter and the modes reference must agree.

Reads the template directly; generates nothing. See ADR 0037. The helpers follow `tests/test_advisor_plan.py`.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = "template/agents/skills/advisor-partner/"
ROLE = "template/agents/roles/advisor/ROLE.md"
MODES = SKILL + "references/modes.md"
SPAWNING = SKILL + "references/spawning.md"


def flat(path):
    return " ".join((ROOT / path).read_text(encoding="utf-8").split())


def has(text, pattern):
    assert re.search(pattern, text, re.I), pattern


def test_modes_defines_the_two_fixed_open_outcome_questions():
    modes = flat(MODES)
    has(modes, r"two fixed questions about the outcome")
    has(modes, r"record the user's answers verbatim")
    has(modes, r"purpose question.*what will you use it for, and what tells you it succeeded\?")
    has(modes, r"picture question.*what does the finished result look like to you\?")
    has(modes, r"Every mode asks both, Explain included")


def test_the_advisor_charter_names_the_same_two_questions_and_points_to_modes():
    role = flat(ROLE)
    has(role, r"clarifying or decision, each in its format, or one of the two fixed open outcome questions "
              r"\(the purpose, the picture of the finished result\)")
    has(role, r"`advisor-partner/references/modes\.md` places in the rounds")
    assert (ROOT / SKILL / "references/modes.md").is_file(), "the charter's pointer resolves"


def test_the_brief_cut_from_the_plan_carries_the_outcome_picture():
    text = (ROOT / SPAWNING).read_text(encoding="utf-8")
    briefs = " ".join(re.search(r"^## Briefs\n(.*?)(?=^## )", text, re.M | re.S).group(1).split())
    has(briefs, r"the `## Terms` section.*, the `Outcome picture` \(the user's two answers to the open outcome "
                r"questions\), the Advisor-decided choices, Scope")
